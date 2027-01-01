"""Repaint a Tripo model from its own 4-view turnaround: every vertex takes its colour from the turnaround
views that see it (front / his right / back / his left), weighted by how squarely each view faces it, with a
depth test so hidden parts don't pick up colour from whatever covers them. Replaces Tripo's texture when its
own projection went wrong (Cheeky's came out with the bandana knot on his face and a face on the back of his head).
Usage: python3 project_views.py in.glb front.png right.png back.png left.png out.glb
The model faces +x, screen right of the front view is +y, z is up (Tripo convention)."""
import sys, numpy as np, bpy
from PIL import Image
src, f_front, f_right, f_back, f_left, out = sys.argv[1:7]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
m = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = m; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = m.data; n = len(me.vertices)
co = np.empty(n * 3); me.vertices.foreach_get('co', co); P = co.reshape(-1, 3)
no = np.empty(n * 3); me.vertices.foreach_get('normal', no); N = no.reshape(-1, 3)
x, y, z = P.T
zmin, zmax = z.min(), z.max()
# view: (image, u coordinate, depth coordinate, view direction towards camera)
views = [
    (f_front, y, x, np.array([1, 0, 0.])),
    (f_right, -x, -y, np.array([0, -1, 0.])),   # he faces screen-left: camera on his right (-y)
    (f_back, -y, -x, np.array([-1, 0, 0.])),
    (f_left, x, y, np.array([0, 1, 0.])),       # he faces screen-right: camera on his left (+y)
]
acc = np.zeros((n, 3)); wsum = np.zeros(n)
G = 700
for fn, u, dep, d in views:
    im8 = np.asarray(Image.open(fn).convert('RGB')).copy()
    sil = im8.min(2) < 236
    # drop the cartoon ink lines (thin dark strokes) so misregistered outlines don't smear across the 3D surface;
    # keep solid dark shapes (pupils, nostrils) which survive a morphological opening
    import cv2
    luma = im8.astype(float) @ np.array([0.299, 0.587, 0.114])
    dark = ((luma < 75) & sil).astype(np.uint8)
    keep = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((13, 13), np.uint8))
    lines = (dark & (1 - keep)).astype(np.uint8)
    lines = cv2.dilate(lines, np.ones((3, 3), np.uint8))
    im8 = cv2.inpaint(im8, lines, 5, cv2.INPAINT_TELEA)
    # pull the silhouette edge in a little: colours right at the outline are unreliable
    sil = cv2.erode(sil.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) | (im8.min(2) < 236) & False
    im = im8.astype(float)
    im[~sil] = 255
    ys, xs = np.nonzero(sil)
    top, bot, left, right = ys.min(), ys.max(), xs.min(), xs.max()
    s = (bot - top) / (zmax - zmin)
    cu = (u.min() + u.max()) / 2; cx = (left + right) / 2
    px = np.clip(np.round(cx + (u - cu) * s).astype(int), 0, im.shape[1] - 1)
    py = np.clip(np.round(top + (zmax - z) * s).astype(int), 0, im.shape[0] - 1)
    # depth buffer on a coarse grid
    gx = np.clip(((u - u.min()) / (u.max() - u.min() + 1e-9) * (G - 1)).astype(int), 0, G - 1)
    gy = np.clip(((zmax - z) / (zmax - zmin) * (G - 1)).astype(int), 0, G - 1)
    zb = np.full(G * G, -1e9); np.maximum.at(zb, gy * G + gx, dep)
    vis = dep >= zb[gy * G + gx] - 0.012
    col = im[py, px]
    bg = col.min(1) > 236                              # sampled the white background (edge of the silhouette)
    w = np.clip(N @ d, 0, 1) ** 6 * vis * (~bg)
    acc += col * w[:, None]; wsum += w
    print(fn, 'visible', int(vis.sum()), 'used', int((w > 0).sum()))
miss = wsum < 1e-6
print('unpainted vertices', int(miss.sum()))
C = acc / np.maximum(wsum, 1e-6)[:, None]
# unpainted: nearest painted neighbour in space (coarse): use the mean of painted verts within a voxel
if miss.any():
    from scipy.spatial import cKDTree
    t = cKDTree(P[~miss]); _, ii = t.query(P[miss]); C[miss] = C[~miss][ii]
C = (C / 255.0).clip(0, 1) ** 2.2                      # to linear
attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
rgba = np.concatenate([C, np.ones((n, 1))], 1).astype(np.float32).ravel()
attr.data.foreach_set('color', rgba)
me.color_attributes.active_color = attr
mat = bpy.data.materials.new('painted'); mat.use_nodes = True; nt = mat.node_tree
bs = nt.nodes['Principled BSDF']; ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
nt.links.new(ca.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.6
me.materials.clear(); me.materials.append(mat)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_vertex_color='ACTIVE' if 'export_vertex_color' in bpy.ops.export_scene.gltf.get_rna_type().properties.keys() else None) if False else None
try:
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_vertex_color='ACTIVE')
except TypeError:
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_colors=True)
print('saved', out)
