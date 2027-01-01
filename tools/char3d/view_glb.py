"""Render a .glb from several sides on a light background. Usage: python3 view_glb.py model.glb outdir [res]"""
import math, os, sys
import bpy
from mathutils import Vector
glb, out = sys.argv[1], sys.argv[2]; res = int(sys.argv[3]) if len(sys.argv) > 3 else 600
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
objs = [o for o in sc.objects if o.type == 'MESH']
# mostly unlit: show the painted texture colours as they are, with a little light and shade on top
LIT = float(os.environ.get('LIT', 0.35))
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    outn = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not bs or not outn: continue
    em = nt.nodes.new('ShaderNodeEmission'); mix = nt.nodes.new('ShaderNodeMixShader')
    src = bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].links else None
    if src: nt.links.new(src, em.inputs['Color'])
    else: em.inputs['Color'].default_value = bs.inputs['Base Color'].default_value
    mix.inputs['Fac'].default_value = LIT
    nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(bs.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], outn.inputs['Surface'])
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
print('bounds', tuple(round(v, 3) for v in mn), tuple(round(v, 3) for v in mx), 'tris', sum(len(o.data.polygons) for o in objs))
ctr = (mn + mx) / 2; size = max(mx - mn)
# optional face decal (painted eyes) projected from the front onto the undeformed mesh (Generated coordinates)
DECAL = os.environ.get('DECAL')
if DECAL:
    import json
    meta = json.load(open(DECAL.replace('.png', '.json')))
    dimg = bpy.data.images.load(os.path.abspath(DECAL))
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bs or not bs.inputs['Base Color'].links: continue
        base = bs.inputs['Base Color'].links[0].from_socket
        tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        def lin(sock, a, b):           # (sock - a) / (b - a)
            m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'SUBTRACT'; nt.links.new(sock, m1.inputs[0]); m1.inputs[1].default_value = a
            m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'DIVIDE'; nt.links.new(m1.outputs[0], m2.inputs[0]); m2.inputs[1].default_value = b - a
            return m2.outputs[0]
        u = lin(sep.outputs['Y'], meta['U0'], meta['U1']); v = lin(sep.outputs['Z'], meta['Z0'], meta['Z1'])
        comb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(u, comb.inputs[0]); nt.links.new(v, comb.inputs[1])
        it = nt.nodes.new('ShaderNodeTexImage'); it.image = dimg; it.extension = 'CLIP'; it.interpolation = 'Cubic'
        nt.links.new(comb.outputs[0], it.inputs['Vector'])
        gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; nt.links.new(sep.outputs['X'], gt.inputs[0]); gt.inputs[1].default_value = meta['gxmin']
        fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'; nt.links.new(it.outputs['Alpha'], fac.inputs[0]); nt.links.new(gt.outputs[0], fac.inputs[1])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        nt.links.new(fac.outputs[0], mix.inputs['Factor']); nt.links.new(base, mix.inputs[6]); nt.links.new(it.outputs['Color'], mix.inputs[7])
        nt.links.new(mix.outputs[2], bs.inputs['Base Color'])
        for en in [n for n in nt.nodes if n.type == 'EMISSION']: nt.links.new(mix.outputs[2], en.inputs['Color'])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = size * 1.15; sc.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.5; sun.rotation_euler = (math.radians(50), math.radians(-30), math.radians(-25))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('AMB', 1.6))
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = res
sc.view_settings.view_transform = 'Standard'
if os.environ.get('FREESTYLE'):     # cartoon ink lines round the outline and main folds
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = float(os.environ.get('LINE', 2.2))
    ls = sc.view_layers[0].freestyle_settings.linesets[0]
    ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = True; ls.select_crease = False
    if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new('ink')
    ls.linestyle.color = (0.08, 0.04, 0.03)
up = 'Z'
FRONT = float(os.environ.get('FRONT', 90))
for name, az in (('front', FRONT), ('front34', FRONT - 40), ('side', FRONT - 90), ('back', FRONT + 180), ('other34', FRONT + 40)):
    a = math.radians(az); d = size * 4
    # glTF imports as z-up in Blender; the model's front is usually -y
    cam.location = ctr + Vector((math.sin(a) * d, -math.cos(a) * d, d * 0.25))
    cam.rotation_euler = (Vector(ctr) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
