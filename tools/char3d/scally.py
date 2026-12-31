"""Captain Scally as a 3D chibi, built from shapes in Blender, posed by code and rendered to pixel-art sprites.

Usage: python3 tools/char3d/scally.py OUTDIR [anim ...]
  anims: walk (12 frames), idle, sit, wave. Each anim renders 8 directions (s, se, e, ne, n, nw, w, sw).
Renders big with Cycles, then tools/char3d/pixelate.py shrinks them onto the game's pixel grid.
Blender: z up, the character faces -y (towards the camera)."""
import math, os, sys
import bpy
from mathutils import Vector

OUT = sys.argv[1]
ANIMS = sys.argv[2:] or ['walk']
os.makedirs(OUT, exist_ok=True)
RES = int(os.environ.get('RES', 360))          # render size in px (square)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- materials ----------
def mat(name, hexc, rough=0.8, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = tuple(int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4))
    c = tuple(x ** 2.2 for x in c)
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    return m
M = dict(
    skin=mat('skin', 'f0a678'), hair=mat('hair', '4e2a14'), red=mat('red', 'c92a26'), black=mat('black', '211c22', 0.6),
    coat=mat('coat', '2a242c', 0.7), gold=mat('gold', 'e0a52c', 0.35), cream=mat('cream', 'efe2c4'), navy=mat('navy', '2b2f45'),
    boot=mat('boot', '5a3418', 0.6), eye=mat('eye', '140c10', 0.3), white=mat('white', 'ffffff', 0.4, 0.6), mouth=mat('mouth', '7a2a22'),
    vest=mat('vest', 'b8261f'),
)

def put(obj, parent, loc, m, scale=(1, 1, 1), rot=(0, 0, 0)):
    obj.parent = parent; obj.location = loc; obj.scale = scale; obj.rotation_euler = rot
    obj.data.materials.append(M[m])
    for p in obj.data.polygons: p.use_smooth = True
    return obj

def sphere(parent, loc, r, m, scale=(1, 1, 1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r)
    return put(bpy.context.object, parent, loc, m, scale)

def cyl(parent, loc, r, depth, m, scale=(1, 1, 1), rot=(0, 0, 0), r2=None, seg=24):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=depth)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r2, depth=depth)
    return put(bpy.context.object, parent, loc, m, scale, rot)

def torus(parent, loc, R, r, m, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=24, minor_segments=8)
    return put(bpy.context.object, parent, loc, m, scale, rot)

def joint(name, parent, loc):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e)
    e.parent = parent; e.location = loc; e.rotation_mode = 'XYZ'
    return e

# ---------- the body ----------
root = joint('root', None, (0, 0, 0))          # turns to face a direction; moves for bob
hips = joint('hips', root, (0, 0, 0.62))
# legs: hip joint, leg hangs down -z
legs = {}
for s, x in (('L', 0.13), ('R', -0.13)):
    hj = joint('leg' + s, hips, (x, 0, 0))
    cyl(hj, (0, 0, -0.2), 0.095, 0.4, 'navy')
    kn = joint('knee' + s, hj, (0, 0, -0.36))
    cyl(kn, (0, 0, -0.08), 0.1, 0.2, 'boot', r2=0.115)
    sphere(kn, (0, -0.06, -0.2), 0.12, 'boot', (1, 1.5, 0.6))          # foot, toe forward (-y)
    torus(kn, (0.0, 0.0, -0.11), 0.112, 0.018, 'boot', scale=(1, 1, 1))    # boot cuff
    sphere(kn, (0.11 if s == 'L' else -0.11, -0.02, -0.15), 0.03, 'gold', (0.4, 1, 1))  # buckle, outside ankle
    legs[s] = (hj, kn)
torso = joint('torso', hips, (0, 0, 0.0))
# coat body + skirts, red vest, sash, shirt
cyl(torso, (0, 0, 0.2), 0.27, 0.42, 'coat', (1, 0.82, 1), r2=0.24)
cyl(torso, (0, 0, -0.06), 0.3, 0.22, 'coat', (1, 0.85, 1), r2=0.27)           # coat skirt
cyl(torso, (0, -0.135, 0.2), 0.15, 0.4, 'vest', (1, 0.6, 1), r2=0.12)          # vest showing in front
cyl(torso, (0, 0, 0.04), 0.28, 0.08, 'red', (1, 0.86, 1))                       # sash
sphere(torso, (0, -0.16, 0.39), 0.035, 'cream', (1.6, 0.5, 0.6))                   # shirt collar
for z in (0.3, 0.2, 0.1):
    for x in (0.14, -0.14):
        sphere(torso, (x, -0.21, z), 0.022, 'gold')
# lapels gold trim
for x in (0.12, -0.12):
    cyl(torso, (x, -0.2, 0.2), 0.012, 0.42, 'gold', rot=(0.1, 0, 0))
arms = {}
for s, x in (('L', 0.3), ('R', -0.3)):
    sh = joint('arm' + s, torso, (x, 0, 0.36))
    cyl(sh, (0, 0, -0.14), 0.085, 0.3, 'coat', r2=0.095)
    torus(sh, (0, 0, -0.27), 0.09, 0.02, 'gold')                                 # cuff
    sphere(sh, (0, 0, -0.34), 0.075, 'skin')                                       # hand
    sphere(sh, (0, 0, -0.02), 0.1, 'coat')                                         # shoulder
    arms[s] = sh
neck = joint('neck', torso, (0, 0, 0.44))
head = joint('head', neck, (0, 0, 0.44))
head.scale = (1.22, 1.22, 1.22)               # chibi: big head (and hat)
sphere(head, (0, 0, 0), 0.4, 'skin', (1, 0.92, 0.95), 32)
# hair: back and sides
sphere(head, (0, 0.08, 0.06), 0.41, 'hair', (0.99, 0.84, 0.92), 32)
sphere(head, (0.33, 0.08, -0.04), 0.12, 'hair', (0.6, 1, 1.3))
sphere(head, (-0.33, 0.08, -0.04), 0.12, 'hair', (0.6, 1, 1.3))
sphere(head, (0, -0.3, 0.17), 0.22, 'hair', (1.3, 0.5, 0.45))                  # fringe
# bandana band under the hat + knot and tails at the back left
cyl(head, (0, 0, 0.17), 0.405, 0.1, 'red', (1, 0.93, 1))
sphere(head, (0.36, 0.18, 0.1), 0.08, 'red')
for i, a in enumerate((-0.6, -0.2)):
    sphere(head, (0.42 + 0.06 * i, 0.26, 0.0 - 0.1 * i), 0.07, 'red', (0.5, 1, 1.6))
# face
for x in (0.14, -0.14):
    ex = x * 1.15; ey = -math.sqrt(max(0.0, 0.37 ** 2 - ex ** 2)) - 0.005     # eyes sit on the curve of the face
    e_ = sphere(head, (ex, ey, -0.03), 0.09, 'eye', (0.85, 0.45, 1.2)); e_.rotation_euler = (0, 0, math.atan2(ex, -ey))
    sphere(head, (ex * 1.08 + 0.025, ey - 0.04, 0.02), 0.028, 'white')
    sphere(head, (x, -0.33, 0.12), 0.06, 'hair', (1.3, 0.4, 0.35))             # eyebrow
sphere(head, (0, -0.39, -0.08), 0.04, 'skin', (1, 0.8, 0.8))                   # nose
# smile: a short curved stroke sitting on the face
_pts = []
for i in range(9):
    a_ = math.pi * (0.15 + 0.7 * i / 8)
    x_ = 0.085 * math.cos(a_); z_ = -0.165 - 0.05 * math.sin(a_)
    _pts.append((x_, -math.sqrt(max(0.0, 0.372 ** 2 - x_ ** 2 - (z_ * 1.05) ** 2)) - 0.004, z_))
_cu = bpy.data.curves.new('smile', 'CURVE'); _cu.dimensions = '3D'; _cu.bevel_depth = 0.016
_sp = _cu.splines.new('POLY'); _sp.points.add(len(_pts) - 1)
for p_, c_ in zip(_sp.points, _pts): p_.co = (*c_, 1)
_sm = bpy.data.objects.new('smile', _cu); sc.collection.objects.link(_sm); _sm.parent = head; _cu.materials.append(M['mouth'])
sphere(head, (0.38, -0.02, -0.06), 0.06, 'skin', (0.5, 0.8, 1))                # ears
sphere(head, (-0.38, -0.02, -0.06), 0.06, 'skin', (0.5, 0.8, 1))
torus(head, (-0.39, -0.03, -0.15), 0.035, 0.012, 'gold', rot=(0, 1.57, 0))     # earring (his right)
# tricorn: crown + brim turned up between three points (one at the front)
hat = joint('hat', head, (0, 0, 0.25))
sphere(hat, (0, 0, 0.08), 0.37, 'black', (1, 0.95, 0.75), 32)
bpy.ops.mesh.primitive_circle_add(vertices=72, radius=0.66, fill_type='NGON')
brim = bpy.context.object
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.inset(thickness=0.3); bpy.ops.object.mode_set(mode='OBJECT')
import bmesh
bm = bmesh.new(); bm.from_mesh(brim.data)
for v in bm.verts:
    r = math.hypot(v.co.x, v.co.y)
    th = math.atan2(v.co.x, -v.co.y)                # 0 at the front
    up = (1 - math.cos(3 * th)) / 2                 # 0 at the three points, 1 between them
    v.co.z = (r - 0.36) / 0.3 * 0.34 * up if r > 0.36 else 0
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.03)
bm.to_mesh(brim.data); bm.free()
put(brim, hat, (0, 0, -0.02), 'black', (1, 0.92, 1))
# gold trim along the brim edge
pts = []
for i in range(73):
    th = i / 72 * 2 * math.pi; up = (1 - math.cos(3 * th)) / 2
    pts.append((math.sin(th) * 0.66, -math.cos(th) * 0.66 * 0.92, up * 0.34 - 0.02))
cu = bpy.data.curves.new('trim', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.022
sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
for p, c in zip(sp.points, pts): p.co = (*c, 1)
tr = bpy.data.objects.new('trim', cu); sc.collection.objects.link(tr); tr.parent = hat; cu.materials.append(M['gold'])
# skull and crossbones on the front of the crown
sk = sphere(hat, (0, -0.34, 0.14), 0.085, 'white', (1, 0.4, 0.95))
for _x in (0.03, -0.03): sphere(hat, (_x, -0.37, 0.15), 0.02, 'eye', (1, 0.5, 1))
for a in (0.8, -0.8):
    b_ = cyl(hat, (0, -0.335, 0.05), 0.016, 0.24, 'white'); b_.rotation_euler = (-0.25, a, 0)

# ---------- camera, light, render ----------
ELEV = math.radians(float(os.environ.get('ELEV', 20)))   # camera looks down this much
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 3.3
D = 10
cam.location = (0, -D * math.cos(ELEV), 1.45 + D * math.sin(ELEV))
cam.rotation_euler = (math.pi / 2 - ELEV, 0, 0); sc.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.2; sun.data.angle = 0.3
sun.rotation_euler = (math.radians(50), math.radians(-35), math.radians(-20))   # from the upper left, in front
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.55
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', 24)); sc.cycles.device = 'CPU'
sc.cycles.use_denoising = False
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = RES
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'

DIRS = dict(s=0, se=45, e=72, ne=135, n=180, nw=225, w=288, sw=315)   # e/w turned a little to the viewer so the face shows   # degrees the character turns (to his left = screen right)

def rest():
    for o in (hips, torso, neck, head, *arms.values(), *[j for p in legs.values() for j in p]):
        o.rotation_euler = (0, 0, 0)
    hips.location = (0, 0, 0.62)
    arms['L'].rotation_euler = (0, -0.12, 0); arms['R'].rotation_euler = (0, 0.12, 0)

def pose(anim, i, n):
    rest()
    ph = 2 * math.pi * i / n
    if anim == 'walk':
        sw = math.sin(ph)
        for s, sg in (('L', 1), ('R', -1)):
            hj, kn = legs[s]
            a = 0.55 * sw * sg                              # +x rotation swings the foot back (+y)
            hj.rotation_euler = (a, 0, 0)
            # bend the knee while that leg swings forward
            kn.rotation_euler = (max(0, -math.cos(ph + (0 if sg > 0 else math.pi))) * 0.7 * 0 + max(0, math.sin(ph + (0 if sg > 0 else math.pi) - 0.9)) * 0.6, 0, 0)
            arms[s].rotation_euler = (-0.6 * sw * sg, -0.12 * sg, 0)
        hips.location = (0, 0, 0.62 + 0.035 * abs(math.cos(ph)))
        torso.rotation_euler = (0.06, 0, 0.08 * sw)
        head.rotation_euler = (0, 0, -0.05 * sw)
    elif anim == 'idle':
        b = math.sin(ph)
        hips.location = (0, 0, 0.62 - 0.01 * (1 + b))
        torso.rotation_euler = (0.02 * b, 0, 0); head.rotation_euler = (-0.03 * b, 0, 0)
        arms['L'].rotation_euler = (0, -0.12 - 0.03 * b, 0); arms['R'].rotation_euler = (0, 0.12 + 0.03 * b, 0)
    elif anim == 'sit':
        hips.location = (0, 0, 0.36)
        for s in ('L', 'R'):
            hj, kn = legs[s]; hj.rotation_euler = (-1.45, 0, 0); kn.rotation_euler = (1.45, 0, 0)
        b = math.sin(ph)
        arms['L'].rotation_euler = (-0.5, -0.15, 0); arms['R'].rotation_euler = (-0.5, 0.15, 0)
        head.rotation_euler = (0, 0, 0.12 * b)
    elif anim == 'wave':
        arms['L'].rotation_euler = (0, -2.6 - 0.35 * math.sin(ph), 0)     # his left arm up, waving
        head.rotation_euler = (0, 0.06, 0)

FRAMES = dict(walk=12, idle=8, sit=6, wave=8)
dirs = os.environ.get('DIRS', 's,e,n,w,se,ne,nw,sw').split(',')
for anim in ANIMS:
    n = FRAMES[anim]
    for d in dirs:
        root.rotation_euler = (0, 0, math.radians(DIRS[d]))
        for i in range(n):
            pose(anim, i, n)
            sc.render.filepath = os.path.join(OUT, f'{anim}_{d}_{i}.png')
            bpy.ops.render.render(write_still=True)
print('done')
