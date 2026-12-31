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
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = size * 1.15; sc.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.5; sun.rotation_euler = (math.radians(50), math.radians(-30), math.radians(-25))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('AMB', 1.6))
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = res
sc.view_settings.view_transform = 'Standard'
up = 'Z'
FRONT = float(os.environ.get('FRONT', 90))
for name, az in (('front', FRONT), ('front34', FRONT - 40), ('side', FRONT - 90), ('back', FRONT + 180), ('other34', FRONT + 40)):
    a = math.radians(az); d = size * 4
    # glTF imports as z-up in Blender; the model's front is usually -y
    cam.location = ctr + Vector((math.sin(a) * d, -math.cos(a) * d, d * 0.25))
    cam.rotation_euler = (Vector(ctr) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
