"""Rig the 3D Scally (Tripo mesh), pose him by code and render animation frames with flat cartoon lighting.

Usage: python3 tools/char3d/rig_scally.py model.glb OUTDIR anim[,anim] [dirs]
  anims: walk (12 frames), idle (8), run (8), sit (1), wave (8)
  dirs:  comma list of s, se, e, ne, n, nw, w, sw (default s,e)
The model faces +x. Weights are set by body region (the mesh is one merged piece), so nothing depends on
Blender's automatic weighting. Every frame uses the same camera and scale, with the feet on the same spot."""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector, Euler

GLB, OUT = sys.argv[1], sys.argv[2]
ANIMS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['walk']
DIRS = sys.argv[4].split(',') if len(sys.argv) > 4 else ['s', 'e']
RES = int(os.environ.get('RES', 700)); SAMPLES = int(os.environ.get('SAMPLES', 8))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
mesh = [o for o in sc.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = mesh
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
co = np.empty(len(mesh.data.vertices) * 3); mesh.data.vertices.foreach_get('co', co); p = co.reshape(-1, 3)
x, y, z = p[:, 0], p[:, 1], p[:, 2]

# ---------- landmarks (this model: feet z=-0.5, coat hem -0.30, shoulders -0.06, neck 0.06) ----------
GROUND = z.min()
HIP_Z, KNEE_Z = float(os.environ.get('HIP_Z', -0.31)), float(os.environ.get('KNEE_Z', -0.42))
SHO_Z, ELB_Z, HAND_Z = -0.06, -0.17, -0.29
NECK_Z = float(os.environ.get('NECK_Z', 0.065))
ARM_Y = 0.155            # beyond this (either side) between hand and shoulder = arm
LEG_Y = 0.07             # leg centre lines
CX = float(np.median(x[(z > -0.3) & (z < 0)]))

def ss(a, b, v):         # smoothstep from a to b
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

W = {}
head = ss(NECK_Z - 0.025, NECK_Z + 0.025, z)
ay = np.abs(y)
arm = ss(ARM_Y - 0.012, ARM_Y + 0.012, ay) * ss(HAND_Z - 0.03, HAND_Z - 0.01, z) * (1 - ss(SHO_Z + 0.02, SHO_Z + 0.07, z))
arm *= (1 - head)
leg = (1 - ss(HIP_Z - 0.02, HIP_Z + 0.03, z))
leg *= (1 - arm)
body = 1 - head - arm - leg
body = np.clip(body, 0, 1)
# split sides
left = ss(-0.015, 0.015, y)                       # +y = his left
lower = 1 - ss(ELB_Z - 0.03, ELB_Z + 0.03, z)      # forearm part of the arm
shin = 1 - ss(KNEE_Z - 0.02, KNEE_Z + 0.02, z)
chest = ss(-0.22, -0.12, z)
W['head'] = head
W['chest'] = body * chest; W['hips'] = body * (1 - chest)
for s, f in (('L', left), ('R', 1 - left)):
    W['upperarm.' + s] = arm * f * (1 - lower); W['forearm.' + s] = arm * f * lower
    W['thigh.' + s] = leg * f * (1 - shin); W['shin.' + s] = leg * f * shin

# ---------- armature ----------
arm_d = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', arm_d); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
eb = arm_d.edit_bones
def bone(name, h, t, parent=None):
    b = eb.new(name); b.head = h; b.tail = t
    if parent: b.parent = eb[parent]
    return b
bone('hips', (CX, 0, HIP_Z + 0.02), (CX, 0, -0.18))
bone('chest', (CX, 0, -0.18), (CX, 0, NECK_Z), 'hips')
bone('head', (CX, 0, NECK_Z), (CX, 0, NECK_Z + 0.3), 'chest')
for s, sg in (('L', 1), ('R', -1)):
    bone('upperarm.' + s, (CX, sg * 0.18, SHO_Z), (CX, sg * 0.195, ELB_Z), 'chest')
    bone('forearm.' + s, (CX, sg * 0.195, ELB_Z), (CX, sg * 0.205, HAND_Z), 'upperarm.' + s)
    bone('thigh.' + s, (CX, sg * LEG_Y, HIP_Z), (CX, sg * LEG_Y, KNEE_Z), 'hips')
    bone('shin.' + s, (CX, sg * LEG_Y, KNEE_Z), (CX + 0.01, sg * LEG_Y, GROUND + 0.01), 'thigh.' + s)
bpy.ops.object.mode_set(mode='OBJECT')

tot = sum(W.values()) + 1e-6
for name, w in W.items():
    g = mesh.vertex_groups.new(name=name); w = w / tot
    q = np.round(w * 20) / 20
    for val in np.unique(q):
        if val <= 0: continue
        idx = np.nonzero(q == val)[0].tolist()
        g.add(idx, float(val), 'REPLACE')
mesh.parent = rig
md = mesh.modifiers.new('rig', 'ARMATURE'); md.object = rig
for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'

# ---------- flat cartoon look (painted texture, a little light and shade) ----------
LIT = float(os.environ.get('LIT', 0.12))
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    outn = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not bs or not outn: continue
    em = nt.nodes.new('ShaderNodeEmission'); mix = nt.nodes.new('ShaderNodeMixShader')
    if bs.inputs['Base Color'].links: nt.links.new(bs.inputs['Base Color'].links[0].from_socket, em.inputs['Color'])
    mix.inputs['Fac'].default_value = LIT
    nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(bs.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], outn.inputs['Surface'])

# ---------- camera (fixed for every frame), light, render ----------
ELEV = math.radians(float(os.environ.get('ELEV', 16)))
size = 1.25
ctr = Vector((CX, 0, (GROUND + z.max()) / 2))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = size; sc.camera = cam
d = 6
cam.location = ctr + Vector((d * math.cos(ELEV), 0, d * math.sin(ELEV)))
cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.5; sun.rotation_euler = (math.radians(50), math.radians(-30), math.radians(-25))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.3
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = RES
sc.view_settings.view_transform = 'Standard'

# facing: the model looks at the camera (+x) for 's'; screen right is +y
HEAD = dict(s=0, se=45, e=90, ne=135, n=180, nw=225, w=270, sw=315)

P = rig.pose.bones
def rest():
    for pb in P: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    P['upperarm.L'].rotation_euler = (0.08, 0, 0); P['upperarm.R'].rotation_euler = (-0.08, 0, 0)

def limb(name, fwd=0.0, side=0.0, twist=0.0):
    """Limb bones hang straight down. Measured on this rig: local -z swings the limb forward (the way he faces),
    local +x swings it out to his left, local y twists it."""
    P[name].rotation_euler = Euler((side, twist, -fwd))

def pose(anim, i, n):
    rest()
    ph = 2 * math.pi * i / n
    if anim in ('walk', 'run'):
        # modelled on the game's current 2D walk: big strides, high foot lift, fists pumping, forward lean, bounce
        run = anim == 'run'
        sw = math.sin(ph)
        for s, sg in (('L', 1), ('R', -1)):
            lp = ph + (0 if sg > 0 else math.pi)             # this leg's phase; sin(lp) > 0 = leg in front
            limb('thigh.' + s, fwd=(1.1 if run else 0.85) * math.sin(lp), side=0.03 * sg)
            # swinging leg lifts its foot high; the planted leg stays straight
            limb('shin.' + s, fwd=-(1.6 if run else 1.25) * max(0.0, math.sin(lp + 1.2)) ** 1.2)
            limb('upperarm.' + s, fwd=-(1.0 if run else 0.75) * math.sin(lp), side=0.12 * sg)
            limb('forearm.' + s, fwd=(1.1 if run else 0.75) + 0.25 * max(0.0, -math.sin(lp)))
        bob = (0.05 if run else 0.035) * (abs(math.cos(ph)) - 0.5)
        P['hips'].location = (0, bob, 0)
        P['hips'].rotation_euler = Euler((0.035 * sw, 0.06 * sw, 0))                     # hips sway and turn with the stride
        P['chest'].rotation_euler = Euler((-0.02 * sw, 0.1 * sw, -(0.22 if run else 0.12)))   # lean forward, shoulders counter-turn
        P['head'].rotation_euler = Euler((0, -0.05 * sw, 0.06 if not run else 0.12))          # keep the head looking ahead
    elif anim == 'idle':
        b = math.sin(ph)
        P['hips'].location = (0, -0.004 * (1 + b), 0)
        P['chest'].rotation_euler = Euler((0, 0.015 * b, 0))
        limb('upperarm.L', side=0.08 + 0.02 * b); limb('upperarm.R', side=-0.08 - 0.02 * b)
    elif anim == 'wave':
        limb('upperarm.L', side=2.6, fwd=0.2)
        limb('forearm.L', side=0.35 * math.sin(ph))
    elif anim == 'sit':
        P['hips'].location = (0, -0.12, 0)
        for s in ('L', 'R'):
            limb('thigh.' + s, fwd=1.45); limb('shin.' + s, fwd=-1.45); limb('upperarm.' + s, fwd=0.5)

TESTS = [('chest', (0, 0, 0.35)), ('chest', (0.35, 0, 0)), ('hips', (0, 0, 0.3)), ('hips', (0.3, 0, 0))]
_pose = pose
def pose(anim, i, n):
    if anim != 'test': return _pose(anim, i, n)
    rest(); b, r = TESTS[i]; P[b].rotation_euler = Euler(r)
FRAMES = dict(walk=12, run=8, idle=8, wave=8, sit=1, test=len(TESTS))
for anim in ANIMS:
    n = FRAMES[anim]
    for dname in DIRS:
        rig.rotation_euler = (0, 0, math.radians(HEAD[dname]))
        for i in range(n):
            pose(anim, i, n)
            sc.render.filepath = os.path.join(OUT, f'{anim}_{dname}_{i}.png')
            bpy.ops.render.render(write_still=True)
print('done')
