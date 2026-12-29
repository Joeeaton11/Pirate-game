"""Light a raster.c mesh with Blender Cycles from the game's exact camera, as a light image that lines up
pixel for pixel with raster.c's output (multiply it with raster.c's R3D_UNLIT albedo).
The game world is x east, y south, z up (left-handed), so y is flipped going into Blender.
Usage: python3 blender_light.py mesh.bin out.hdr-from-raster out_light.png [samples]"""
import math, struct, sys
import numpy as np
import bpy

binf, hdrf, outf = sys.argv[1:4]
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 32
PA, PB = 1.0, 0.8
SUN = (-0.6, 0.3, 0.75)                       # towards the sun, game coords (as raster.c)

raw = open(binf, 'rb').read(); n = struct.unpack('i', raw[:4])[0]
rec = np.dtype([('v', '<f4', (3, 8)), ('mat', '<i4'), ('part', '<i4')])
T = np.frombuffer(raw, rec, n, 4)
P = T['v'][:, :, 0:3].reshape(-1, 3).copy(); N = T['v'][:, :, 3:6].reshape(-1, 3).copy()
P[:, 1] *= -1; N[:, 1] *= -1
# triangle winding also mirrors with the flip
faces = np.arange(n * 3, dtype=np.int64).reshape(n, 3)[:, ::-1]
N = N.reshape(n, 3, 3)[:, ::-1].reshape(-1, 3)
nl = np.linalg.norm(N, axis=1, keepdims=True); flat = nl[:, 0] < 1e-6
# triangles with no stored normal take their face normal
a, b, c = P[faces[:, 0]], P[faces[:, 1]], P[faces[:, 2]]
fn = np.cross(b - a, c - a); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
N[flat] = np.repeat(fn, 3, 0)[flat]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
me = bpy.data.meshes.new('terr')
me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel())
me.loops.add(len(P)); me.loops.foreach_set('vertex_index', faces.ravel().astype(np.int32))
me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
me.update(); me.validate()
# loops follow faces (already reversed), so normals in loop order
me.normals_split_custom_set(N[faces.ravel()].tolist())
ob = bpy.data.objects.new('terr', me); sc.collection.objects.link(ob)
mat = bpy.data.materials.new('white'); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (1, 1, 1, 1)
o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(d.outputs[0], o.inputs[0])
me.materials.append(mat)

# sky (cool) and sun (warm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.55, 0.66, 0.85, 1); bg.inputs['Strength'].default_value = 0.85
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 2.6; sun.color = (1.0, 0.93, 0.80); sun.angle = math.radians(2.0)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
L = np.array([SUN[0], -SUN[1], SUN[2]]); L /= np.linalg.norm(L)
z = L; x = np.cross((0, 0, 1) if abs(L[2]) < 0.99 else (0, 1, 0), z); x /= np.linalg.norm(x); y = np.cross(z, x)
from mathutils import Matrix
so.matrix_world = Matrix(((x[0], y[0], z[0], 0), (x[1], y[1], z[1], 0), (x[2], y[2], z[2], 0), (0, 0, 0, 1)))

# camera: raster.c draws sx = x, sy = PA*y - PB*z (game coords): a true orthographic view along (0,PB,PA)
# with the vertical axis stretched by |(PA,PB)|, i.e. non-square pixels
Wd, Hd, x0, y0, S = open(hdrf).read().split(); Wd, Hd = int(Wd), int(Hd); x0, y0, S = float(x0), float(y0), float(S)
nn = math.hypot(PA, PB)
sxc, syc = x0 + Wd / (2 * S), y0 + Hd / (2 * S)
gy, gz = PA * syc / nn ** 2, -PB * syc / nn ** 2         # centre point, game coords
back = np.array([0, -PB, PA]) / nn; up = np.array([0, PA, PB]) / nn; right = np.cross(up, back)
cen = np.array([sxc, -gy, gz]) + back * 500
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.sensor_fit = 'HORIZONTAL'; cam.ortho_scale = Wd / S
cam.clip_start = 1; cam.clip_end = 2000
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
co.matrix_world = Matrix(((right[0], up[0], back[0], cen[0]), (right[1], up[1], back[1], cen[1]),
                          (right[2], up[2], back[2], cen[2]), (0, 0, 0, 1)))
r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = Wd, Hd, 100
r.pixel_aspect_x, r.pixel_aspect_y = nn, 1.0
r.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2
sc.view_settings.view_transform = 'Raw' if 'Raw' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16'
sc.view_settings.exposure = -1.5   # keep lit ground under 1; undone when read
r.filepath = outf
bpy.ops.render.render(write_still=True)
print('view', sc.view_settings.view_transform)
