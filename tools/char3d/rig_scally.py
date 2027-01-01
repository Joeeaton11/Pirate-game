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
HIP_Z = float(os.environ.get('HIP_Z', -0.31))
ANKLE_Z = GROUND + float(os.environ.get('ANKLE_H', 0.05))
KNEE_Z = float(os.environ.get('KNEE_Z', (HIP_Z + ANKLE_Z) / 2))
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
# the sleeves are separate mesh pieces whose inner faces sit inside |y| < ARM_Y: claim any piece that lies mostly
# out at the side between shoulder and hand for the arm, so the whole sleeve swings instead of tearing off the coat
if not os.environ.get('NO_ARM_ISLANDS'):
    _me = mesh.data; _n = len(_me.vertices); _par = np.arange(_n)
    _e = np.empty(len(_me.edges) * 2, dtype=np.int64); _me.edges.foreach_get('vertices', _e); _e = _e.reshape(-1, 2)
    def _find(a):
        while _par[a] != a: _par[a] = _par[_par[a]]; a = _par[a]
        return a
    for _a, _b in _e:
        _ra, _rb = _find(_a), _find(_b)
        if _ra != _rb: _par[_ra] = _rb
    _root = np.array([_find(i) for i in range(_n)])
    for _k in np.unique(_root):
        _sel = _root == _k
        _zs = z[_sel]
        if _zs.max() < SHO_Z + 0.02 and _zs.min() > HAND_Z - 0.06 and np.median(ay[_sel]) > ARM_Y - 0.01:
            arm[_sel] = np.maximum(arm[_sel], ss(SHO_Z + 0.02, SHO_Z - 0.01, z[_sel]))
ARM2_ON = bool(os.environ.get('ARM2', '1' if not (set(ANIMS) & {'walk', 'run'}) else ''))
if ARM2_ON:
    # Arm tube fitted to this model: each sleeve leans out from the shoulder (|y| 0.15) to the wide cuff (0.2)
    # and the hand. Whole tube goes to the arm so a raised arm (wave) lifts the full sleeve, not just the cuff.
    # Kept off for the approved walk/run renders; the rest pose is identical either way.
    _zs = [-0.34, -0.29, -0.22, -0.15, -0.08, -0.03, 0.0]
    _yc = np.interp(z, _zs, [0.205, 0.212, 0.215, 0.2, 0.172, 0.152, 0.145])
    _xc = CX + np.interp(z, _zs, [0.02, 0.02, 0.01, 0.005, 0.0, 0.0, 0.0])
    _r = np.interp(z, _zs, [0.05, 0.055, 0.07, 0.06, 0.055, 0.055, 0.05])
    _edge = np.interp(z, [-0.34, -0.22, -0.1, -0.03, 0.0], [0.19, 0.152, 0.136, 0.13, 0.13])
    _d = np.hypot(x - _xc, ay - _yc)
    arm2 = ss(_r + 0.012, _r - 0.004, _d) * ss(_edge - 0.004, _edge + 0.006, ay) * (1 - ss(-0.045, 0.0, z)) * (1 - ss(-0.37, -0.35, -z) * 0)
    arm2 *= ss(-0.37, -0.35, z)
    arm = arm2                      # the fitted tube replaces the side threshold (which caught the coat's flared hem)
arm *= (1 - head)
leg = (1 - ss(HIP_Z - 0.02, HIP_Z + 0.03, z))
leg *= (1 - arm)
body = 1 - head - arm - leg
body = np.clip(body, 0, 1)
# split sides
left = ss(-0.015, 0.015, y)                       # +y = his left
lower = 1 - ss(ELB_Z - 0.03, ELB_Z + 0.03, z) if not ARM2_ON else 1 - ss(-0.175, -0.135, z)      # forearm part of the arm
shin = 1 - ss(KNEE_Z - 0.02, KNEE_Z + 0.02, z)
chest = ss(-0.17, -0.11, z); spine = ss(-0.27, -0.21, z) * (1 - chest)
W['head'] = head
W['chest'] = body * chest; W['spine'] = body * spine; W['hips'] = body * (1 - chest - spine)
# coat skirt: the part of the coat below the belt swings with the leg on its side
skirt = (1 - ss(-0.27, -0.2, z)) * body
COAT_FOLLOW = float(os.environ.get('COAT_FOLLOW', 0.85 if ANIMS == ['run'] else 0.4))   # run: coat swings more with the legs (render the run on its own)
footp = np.zeros_like(z) if not os.environ.get('FOOT_BONE') else 1 - ss(ANKLE_Z - 0.008, ANKLE_Z + 0.012, z)   # boots move as one piece with the shin (a separate foot sheared the boot)
for s, f in (('L', left), ('R', 1 - left)):
    W['upperarm.' + s] = arm * f * (1 - lower); W['forearm.' + s] = arm * f * lower
    W['thigh.' + s] = leg * f * (1 - shin) + skirt * f * COAT_FOLLOW; W['shin.' + s] = leg * f * shin * (1 - footp); W['foot.' + s] = leg * f * footp
W['hips'] = W['hips'] - skirt * COAT_FOLLOW * (W['hips'] > 0)
W['hips'] = np.clip(W['hips'], 0, None)

# ---------- face feature points (for the pixel face pass) ----------
# Measured on a straight-on front render of this model: eye centres, mouth centre and corners (y across, z up).
FEAT = dict(eyeR=(-0.072, 0.283), eyeL=(0.072, 0.283), mouth=(0.0, 0.189), mouthR=(-0.05, 0.196), mouthL=(0.05, 0.196))
FPTS = {}
dg = bpy.context.evaluated_depsgraph_get()
for k, (fy, fz) in FEAT.items():
    hit, loc, nrm, *_ = sc.ray_cast(dg, Vector((2.0, fy, fz)), Vector((-1, 0, 0)))
    if hit: FPTS[k] = (Vector(loc), Vector(nrm))

# ---------- armature ----------
arm_d = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', arm_d); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
eb = arm_d.edit_bones
def bone(name, h, t, parent=None):
    b = eb.new(name); b.head = h; b.tail = t
    if parent: b.parent = eb[parent]
    return b
bone('hips', (CX, 0, HIP_Z + 0.02), (CX, 0, -0.24))
bone('spine', (CX, 0, -0.24), (CX, 0, -0.14), 'hips')
bone('chest', (CX, 0, -0.14), (CX, 0, NECK_Z), 'spine')
bone('head', (CX, 0, NECK_Z), (CX, 0, NECK_Z + 0.3), 'chest')
for s, sg in (('L', 1), ('R', -1)):
    if ARM2_ON:
        bone('upperarm.' + s, (CX, sg * 0.15, -0.045), (CX + 0.005, sg * 0.2, -0.155), 'chest')
        bone('forearm.' + s, (CX + 0.005, sg * 0.2, -0.155), (CX + 0.02, sg * 0.212, -0.3), 'upperarm.' + s)
    else:
        bone('upperarm.' + s, (CX, sg * 0.18, SHO_Z), (CX, sg * 0.195, ELB_Z), 'chest')
        bone('forearm.' + s, (CX, sg * 0.195, ELB_Z), (CX, sg * 0.205, HAND_Z), 'upperarm.' + s)
    # knee set a touch forward so the leg always bends the right way
    bone('thigh.' + s, (CX, sg * LEG_Y, HIP_Z), (CX + 0.012, sg * LEG_Y, KNEE_Z), 'hips')
    bone('shin.' + s, (CX + 0.012, sg * LEG_Y, KNEE_Z), (CX, sg * LEG_Y, ANKLE_Z), 'thigh.' + s).use_connect = True
    fb = bone('foot.' + s, (CX, sg * LEG_Y, ANKLE_Z), (CX + 0.08, sg * LEG_Y, ANKLE_Z), 'shin.' + s)
    fb.use_inherit_rotation = False
for _b in eb:
    if os.environ.get('DEBUG'): print('ROLL', _b.name, round(_b.roll, 3), [round(v, 2) for v in _b.z_axis])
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
# feet follow targets (IK); each target lives in the rig's own space so it turns with him
TGT = {}
for s_, sg in (('L', 1), ('R', -1)):
    e = bpy.data.objects.new('tgt.' + s_, None); sc.collection.objects.link(e); e.parent = rig
    e.location = (CX, sg * LEG_Y, ANKLE_Z); TGT[s_] = e
    c = rig.pose.bones['shin.' + s_].constraints.new('IK'); c.target = e; c.chain_count = 2; c.use_tail = True
    # pole target well in front of the knee so the knee always bends forward, never backwards
    pe = bpy.data.objects.new('pole.' + s_, None); sc.collection.objects.link(pe); pe.parent = rig
    pe.location = (CX + 1.0, sg * LEG_Y, KNEE_Z); c.pole_target = pe; c.pole_angle = math.radians(float(os.environ.get('POLE_ANGLE', 0)))
L1 = math.dist((CX, HIP_Z), (CX + 0.012, KNEE_Z)); L2 = math.dist((CX + 0.012, KNEE_Z), (CX, ANKLE_Z)); LMAX = L1 + L2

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

# ---------- cutlass (only for the attack): a simple painted prop held in his right hand ----------
if 'attack' in ANIMS:
    import bmesh
    def _flatmat(name, rgb):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
        bs = nt.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = 0.5
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*rgb, 1)
        mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = LIT
        outn = nt.nodes['Material Output']
        nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(bs.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], outn.inputs['Surface'])
        return m
    _a = Vector((0.9, 0.45, 0)).normalized(); _b = Vector((-0.45, 0.9, 0)).normalized(); _c = Vector((0, 0, 1))
    def _box(bm, p0, p1, w0, w1, t):
        vs = []
        for p, w in ((p0, w0), (p1, w1)):
            for sb, sc_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vs.append(bm.verts.new(p + _b * (sb * w / 2) + _c * (sc_ * t / 2)))
        f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        return [bm.faces.new([vs[i] for i in q]) for q in f]
    _sw = bpy.data.objects.new('cutlass', bpy.data.meshes.new('cutlass')); sc.collection.objects.link(_sw)
    _bm = bmesh.new()
    _grip = _box(_bm, -0.035 * _a, 0.03 * _a, 0.022, 0.022, 0.022)
    _guard = _box(_bm, 0.03 * _a - _c * 0.0, 0.045 * _a, 0.075, 0.075, 0.03)
    _blade = _box(_bm, 0.045 * _a, 0.32 * _a, 0.036, 0.016, 0.007)
    _tip = _box(_bm, 0.32 * _a, 0.35 * _a, 0.016, 0.002, 0.006)
    _bm.to_mesh(_sw.data); _bm.free()
    for _m in (_flatmat('grip', (0.25, 0.12, 0.05)), _flatmat('guard', (0.85, 0.6, 0.15)), _flatmat('blade', (0.78, 0.8, 0.84))):
        _sw.data.materials.append(_m)
    _pl = _sw.data.polygons
    for k_, pol in enumerate(_pl): pol.material_index = 0 if k_ < 6 else (1 if k_ < 12 else 2)
    _sw.parent = rig; _sw.parent_type = 'BONE'; _sw.parent_bone = 'forearm.R'
    _sw.location = (0, -0.01, 0)      # bone-parented objects sit at the bone's tail (his hand); nudge into the fist

# ---------- camera (fixed for every frame), light, render ----------
ELEV = math.radians(float(os.environ.get('ELEV', 16)))
size = float(os.environ.get('FRAME', (z.max() - GROUND) * 1.3))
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
CUR_DIR = 's'
def rest():
    for pb in P: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    for s_, sg in (('L', 1), ('R', -1)): TGT[s_].location = (CX, sg * LEG_Y, ANKLE_Z)
    P['upperarm.L'].rotation_euler = (0.08, 0, 0); P['upperarm.R'].rotation_euler = (-0.08, 0, 0)

def limb(name, fwd=0.0, side=0.0, twist=0.0):
    """Limb bones hang straight down. Measured on this rig: local -z swings the limb forward (the way he faces),
    local +x swings it out to his left, local y twists it."""
    P[name].rotation_euler = Euler((side, twist, -fwd))

import json as _json
def _load_gait(name):
    G = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mocap', name)))
    S_ = G['samples']
    def mean(key, sub=None):
        vals = [(g[key] if sub is None else g[key][sub[0]][sub[1]]) for g in S_]; return sum(vals) / len(vals)
    G['mean'] = dict(yaw_p=mean('yaw_p'), yaw_s=mean('yaw_s'), roll_p=mean('roll_p'), lean=mean('lean'),
                     swL=mean('arms', ('L', 0)), swR=mean('arms', ('R', 0)))
    return G
GAITS = dict(walk=_load_gait('walk_cycle.json'))
RUN = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mocap', 'run_cycle.json')))['samples']
RUN_TH = float(os.environ.get('RUN_THIGH', 2.0)); RUN_KN = float(os.environ.get('RUN_KNEE', 1.2))
RUN_ARM = float(os.environ.get('RUN_ARM', 1.8))
# Run = animator's key poses (contact > down > push-off > flight/peak) with the shapes and timing taken from the mocap:
#  - each foot is on the ground for RUN_ST of the cycle and sweeps back at a constant speed (no sliding)
#  - the hips ride the planted leg (lowest at "down", mid-stance) and arc up through the flight phase
#  - in the air the leg follows the real runner's thigh/knee angles, exaggerated for his short legs:
#    heel kicks up behind, knee drives forward, then the foot reaches for the next landing
RUN_ST = float(os.environ.get('RUN_ST', 0.32))          # fraction of the cycle a foot is on the ground
RUN_X = float(os.environ.get('RUN_X', 0.65)) * LMAX      # foot lands this far ahead of the hip (and leaves this far behind)
RUN_R = 0.98 * LMAX; RUN_DOWN = float(os.environ.get('RUN_DOWN', 0.1)) * LMAX; RUN_PEAK = float(os.environ.get('RUN_PEAK', 0.24)) * LMAX
RUN_NARROW = float(os.environ.get('RUN_NARROW', 0.55)); RUN_SWAY = float(os.environ.get('RUN_SWAY', 0.03))
RUN_ROLL = float(os.environ.get('RUN_ROLL', 3.0)); RUN_CROSS = float(os.environ.get('RUN_CROSS', 0.3))
_NR = len(RUN)
def _ank(t_, kn):
    sh = t_ - kn
    return L1 * math.sin(t_) + L2 * math.sin(sh), -(L1 * math.cos(t_) + L2 * math.cos(sh))
def _contact(k):
    fl = [x['leg' + k][3] for x in RUN]
    c = [i_ for i_ in range(_NR) if fl[i_] and not fl[i_ - 1]][0]
    n_on = 0
    while fl[(c + n_on) % _NR]: n_on += 1
    return c, n_on / _NR
_C = {k: _contact(k) for k in 'LR'}
def _mframe(k, u):
    """mocap sample index (float) for leg k at its own phase u (0 = landing)."""
    c, sm = _C[k]
    m = u / RUN_ST * sm if u < RUN_ST else sm + (u - RUN_ST) / (1 - RUN_ST) * (1 - sm)
    return (c + m * _NR) % _NR
def _samp(fi, key, j=None):
    i0 = int(fi) % _NR; i1 = (i0 + 1) % _NR; t = fi - int(fi)
    va = RUN[i0][key] if j is None else RUN[i0][key][j]; vb = RUN[i1][key] if j is None else RUN[i1][key][j]
    return va + (vb - va) * t
def _hip_h(t):
    """hip height above the ankle line at global phase t (right foot lands at 0, left at 0.5)."""
    for k, off in (('R', 0.0), ('L', 0.5)):
        u = (t - off) % 1.0
        if u < RUN_ST:
            x = RUN_X * (1 - 2 * u / RUN_ST)
            return math.sqrt(RUN_R ** 2 - x * x) - RUN_DOWN * math.sin(math.pi * u / RUN_ST)
    u = (t % 0.5 - RUN_ST) / (0.5 - RUN_ST)
    return math.sqrt(RUN_R ** 2 - RUN_X ** 2) + RUN_PEAK * 4 * u * (1 - u)
def _swing_shape(k, v):
    fi = _mframe(k, RUN_ST + v * (1 - RUN_ST))
    return _ank(_samp(fi, 'leg' + k, 0) * RUN_TH, _samp(fi, 'leg' + k, 1) * RUN_KN)
def _leg(k, t):
    off = 0.0 if k == 'R' else 0.5
    u = (t - off) % 1.0
    fi = _mframe(k, u); pitch = _samp(fi, 'leg' + k, 2)
    if u < RUN_ST:
        return RUN_X * (1 - 2 * u / RUN_ST), 0.0, pitch
    v = (u - RUN_ST) / (1 - RUN_ST)
    h = _hip_h(t)
    sx, sz = _swing_shape(k, v)
    s0x, s0z = _swing_shape(k, 0.0); s1x, s1z = _swing_shape(k, 1.0)
    h0 = _hip_h((off + RUN_ST) % 1.0); h1 = _hip_h((off + 1.0) % 1.0)
    e0x, e0z = -RUN_X - s0x, -h0 - s0z                    # correction so the swing starts at take-off...
    e1x, e1z = RUN_X - s1x, -h1 - s1z                     # ...and ends exactly on the landing spot
    w = v * v * (3 - 2 * v)
    x = sx + e0x + (e1x - e0x) * w; z = h + sz + e0z + (e1z - e0z) * w
    return x, max(0.0, z), pitch
RUN_TRAVEL = 2 * RUN_X / RUN_ST
_m0 = dict(yaw_p=sum(x['yaw_p'] for x in RUN) / _NR, yaw_s=sum(x['yaw_s'] for x in RUN) / _NR, roll_p=sum(x['roll_p'] for x in RUN) / _NR,
           armL=sum(x['armL'][0] for x in RUN) / _NR, armR=sum(x['armR'][0] for x in RUN) / _NR,
           pitch=sum(x['legR'][2] for x in RUN if x['legR'][3]) / max(1, sum(1 for x in RUN if x['legR'][3])))

_ARMAMP = {k: max(abs(x['arm' + k][0] - _m0['arm' + k]) for x in RUN) for k in 'LR'}
def pose_run(i, n):
    """Run: key-pose structure with shapes and timing from motion capture (CMU 16_46), see notes above."""
    rest()
    t = i / n
    hip_z = ANKLE_Z + _hip_h(t)
    for s_, sg in (('L', 1), ('R', -1)):
        x_, z_, pitch = _leg(s_, t)
        # runners land close to the centre line and open out as the foot swings through (reads clearly from the front)
        narrow = RUN_NARROW + (1 - RUN_NARROW) * min(1.0, z_ / 0.05)
        TGT[s_].location = (CX + x_, sg * LEG_Y * narrow, ANKLE_Z + z_)
        P['foot.' + s_].rotation_euler = Euler((pitch - _m0['pitch'], 0, 0))
    # weight shifts over the landing foot (right lands at t=0, left at t=0.5); hips location z is sideways (= -y)
    P['hips'].location = (0, hip_z - HIP_Z, RUN_SWAY * math.cos(2 * math.pi * t))
    fi = _mframe('R', t % 1.0)
    # mocap yaw is + when the LEFT side is forward; a + y turn on this rig brings the RIGHT side forward, so flip it
    yp = -(_samp(fi, 'yaw_p') - _m0['yaw_p']); rp = _samp(fi, 'roll_p') - _m0['roll_p']; ys = -(_samp(fi, 'yaw_s') - _m0['yaw_s'])
    lean = _samp(fi, 'lean') + float(os.environ.get('RUN_LEAN', 0.22))
    rp *= RUN_ROLL
    P['hips'].rotation_euler = Euler((rp, yp * 1.3, 0))
    twist = (ys - yp) * 1.3
    P['spine'].rotation_euler = Euler((-rp * 0.5, twist * 0.4, -lean * 0.45))
    P['chest'].rotation_euler = Euler((-rp * 0.4, twist * 0.6, -lean * 0.55))
    P['head'].rotation_euler = Euler((-rp * 0.1, -(yp * 1.3 + twist) * 0.7, lean * 0.8))
    for s_, sg in (('L', 1), ('R', -1)):
        # runner's arm pump: elbows bent about 90 degrees, hands swing from the hip up to chest height,
        # timing from the mocap swing (normalised), amplitude set for a clear pump at his size
        swn = (_samp(fi, 'arm' + s_, 0) - _m0['arm' + s_]) / _ARMAMP[s_]
        # hands swing slightly in towards the middle on the way forward, out on the way back
        limb('upperarm.' + s_, fwd=RUN_ARM * 0.42 * swn - 0.12, side=sg * (0.24 - RUN_CROSS * swn))
        limb('forearm.' + s_, fwd=1.5 + 0.4 * max(0.0, swn))

# per move: stride stretch, arm swing boost, base forward lean, how far he travels per cycle (in leg lengths, measured
# from the planted foot so feet stay put), lift boost for the swinging foot
MOVE = dict(walk=dict(fs=float(os.environ.get('STRIDE_SCALE', 1.9)), arm=2.0, lean=0.12, travel=1.50, lift=1.15),
            run=dict(fs=float(os.environ.get('RUN_STRIDE', 1.35)), arm=1.5, lean=0.0, travel=3.23, lift=0.9))

def gait_at(G, u):
    S_ = G['samples']; x = (u % 1.0) * len(S_); i0 = int(x) % len(S_); i1 = (i0 + 1) % len(S_); t = x - int(x)
    a, b = S_[i0], S_[i1]
    def mix(va, vb): return [p_ + (q_ - p_) * t for p_, q_ in zip(va, vb)] if isinstance(va, list) else va + (vb - va) * t
    return {k: (mix(a[k], b[k]) if k != 'arms' else {s_: mix(a['arms'][s_], b['arms'][s_]) for s_ in 'LR'}) for k in a}

def pose_mocap(anim, i, n):
    """Walk / run taken from real motion capture (CMU), scaled to Scally: stride stretched for his chibi legs,
    arm swing boosted, hips lowered where needed so the planted leg always reaches the ground."""
    rest()
    G = GAITS[anim]; M = MOVE[anim]; m0 = G['mean']
    g = gait_at(G, i / n)
    k = LMAX; FS = M['fs']
    planted_x = []
    for s_, sg, key in (('L', 1, 'ankL'), ('R', -1, 'ankR')):
        fx, fy, fz = g[key]
        TGT[s_].location = (CX + fx * k * FS, sg * LEG_Y, ANKLE_Z + max(0.0, fz) * k * M['lift'])
        if fz < 0.05: planted_x.append(fx * k * FS)
    hx, hy, hz = g['hip']
    hip_z = ANKLE_Z + hz * k
    reach = 0.97 * LMAX
    for xf in planted_x:
        hip_z = min(hip_z, ANKLE_Z + math.sqrt(max(1e-6, reach * reach - xf * xf)))
    P['hips'].location = (hx * k * FS * 0.5, hip_z - HIP_Z, -hy * k)
    yp = g['yaw_p'] - m0['yaw_p']; rp = g['roll_p'] - m0['roll_p']; ys = g['yaw_s'] - m0['yaw_s']
    P['hips'].rotation_euler = Euler((rp * 1.3, yp * 1.3, 0))
    twist = (ys - yp) * 1.4
    lean = M['lean'] + g['lean'] * (1.0 if anim == 'run' else 0.0) + (g['lean'] - m0['lean']) * (0.0 if anim == 'run' else 1.0)
    P['spine'].rotation_euler = Euler((-rp * 0.5, twist * 0.4, -lean * 0.45))
    P['chest'].rotation_euler = Euler((-rp * 0.4, twist * 0.6, -lean * 0.55))
    P['head'].rotation_euler = Euler((-rp * 0.3, -(yp * 1.3 + twist) * 0.7, lean * 0.6))
    for s_, sg in (('L', 1), ('R', -1)):
        sw_, out_, elb = g['arms'][s_]
        limb('upperarm.' + s_, fwd=(sw_ - m0['sw' + s_]) * M['arm'], side=0.13 * sg)
        limb('forearm.' + s_, fwd=0.35 + elb * 1.2)

def pose(anim, i, n):
    if anim == 'run' and not os.environ.get('NO_MOCAP'): return pose_run(i, n)
    if anim == 'walk' and not os.environ.get('NO_MOCAP'): return pose_mocap(anim, i, n)
    rest()
    ph = 2 * math.pi * i / n
    if anim in ('walk', 'run'):
        # Planted feet (IK) plus the parts of a real walk that stop it looking robotic:
        #  - heel strike (toe up) and toe-off (heel lifts, rolls over the toe), foot flat in between
        #  - knee soaks up the landing then pushes off, so the body dips just after contact and rises at passing
        #  - weight shifts over the planted foot, hips turn and tilt with the stride, shoulders counter-turn
        #  - arms swing a beat behind the legs, forearms a beat behind the upper arms (follow-through)
        #  - head stays steady and looks ahead
        run = anim == 'run'
        half = HALF_STEP * (1.35 if run else 1.0)
        st = STANCE_RUN if run else STANCE_WALK
        LIFT = 0.12 if run else float(os.environ.get('WALK_LIFT', 0.09))
        FOOTLEN = 0.07
        sm = lambda t: t * t * (3 - 2 * t)
        stance_side, xs, us = None, 0.0, 0.0
        for s_, sg in (('L', 1), ('R', -1)):
            u = ((ph + (0 if sg > 0 else math.pi)) % (2 * math.pi)) / (2 * math.pi)
            if u < st:                                   # on the ground
                w = u / st
                xf = half * (1 - 2 * w)
                if w < 0.15: pitch = -0.2 * (1 - sm(w / 0.15))          # heel strike, toe comes down
                elif w < 0.65: pitch = 0.0
                else: pitch = 0.45 * sm((w - 0.65) / 0.35)                # heel lifts, rolls onto the toe
                zf = FOOTLEN * math.sin(max(0.0, pitch)) * 0.9
                stance_side, xs, us = sg, xf, w
            else:                                        # swinging through
                v = (u - st) / (1 - st)
                e = sm(min(1.0, v * 1.08))
                xf = -half + 2 * half * e
                zf = LIFT * math.sin(math.pi * min(1.0, v ** 0.85))
                pitch = 0.45 * (1 - sm(min(1.0, v / 0.45))) - 0.2 * sm(max(0.0, (v - 0.55) / 0.45))
            TGT[s_].location = (CX + xf, sg * LEG_Y, ANKLE_Z + zf)
            P['foot.' + s_].rotation_euler = Euler((pitch, 0, 0))
            lag = 0.07
            la = 2 * math.pi * (u - lag)
            limb('upperarm.' + s_, fwd=-(1.1 if run else 0.9) * math.cos(la), side=0.14 * sg)
            lf = 2 * math.pi * (u - lag - 0.06)
            limb('forearm.' + s_, fwd=(1.25 if run else 0.7) + (0.35 if run else 0.45) * max(0.0, -math.cos(lf)))
        # knee flex through the stance: soak up the landing, straighten at passing, push off at the end
        if stance_side is not None:
            flex = 0.92 - 0.07 * math.sin(math.pi * min(1.0, us / 0.35)) + 0.06 * math.sin(math.pi * us)
            reach = flex * LMAX
            hip_z = ANKLE_Z + math.sqrt(max(1e-6, reach * reach - xs * xs))
        else:
            hip_z = ANKLE_Z + 0.95 * LMAX + 0.025
        sw = math.cos(ph)                                # +1 when his left foot is forward
        side = (stance_side or 0) * math.sin(math.pi * us)       # which leg carries him, peaking mid-stance
        shift = (0.016 if not run else 0.008) * side
        P['hips'].location = (0, hip_z - HIP_Z - (0.03 if run else 0.0), -shift)
        # hips: drop on the free-leg side and twist towards the forward leg
        HYAW, SYAW = 0.16, 0.24
        P['hips'].rotation_euler = Euler((0.07 * side, HYAW * sw, 0))
        # spine and chest: lean into the walk, bend a little with each step, shoulders counter-twist
        lean = 0.34 if run else 0.28
        bob = math.cos(2 * ph)                           # +1 at contact (twice a cycle)
        P['spine'].rotation_euler = Euler((-0.04 * side, -0.45 * HYAW * sw, -(lean * 0.45) - 0.03 * bob))
        P['chest'].rotation_euler = Euler((-0.05 * side, -(HYAW + SYAW) * 0.6 * sw, -(lean * 0.55) + 0.02 * bob))
        # head: undo most of the twist and lean so he keeps looking ahead, with a small lagging nod
        P['head'].rotation_euler = Euler((0.03 * side, 0.55 * SYAW * sw * 0.6, lean * 0.55 + 0.04 * math.cos(2 * ph - 0.6)))
    elif anim == 'idle':
        # Breathing idle, like the game's idle_breathing loop: chest lifts and settles, shoulders rise a touch,
        # weight drifts slowly from foot to foot, head gives a small lazy nod. Feet stay planted (IK).
        b = math.sin(ph); b2 = math.sin(ph - 0.6)
        P['hips'].location = (0, -0.006 * (1 - b), 0.006 * math.sin(ph / 1))
        P['hips'].rotation_euler = Euler((0.02 * math.sin(ph), 0, 0))
        P['spine'].rotation_euler = Euler((-0.015 * math.sin(ph), 0, -0.02 + 0.02 * b))
        P['chest'].rotation_euler = Euler((-0.01 * math.sin(ph), 0.02 * math.sin(ph), -0.03 + 0.035 * b))
        P['head'].rotation_euler = Euler((0.012 * math.sin(ph), -0.02 * math.sin(ph), 0.04 * b2))
        for s_, sg in (('L', 1), ('R', -1)):
            limb('upperarm.' + s_, fwd=0.06 + 0.03 * b2, side=sg * (0.1 + 0.03 * b))
            limb('forearm.' + s_, fwd=0.35 + 0.05 * b2)
    elif anim == 'wave':
        # Friendly wave, like the game's emote_wave: his left hand up by his head, palm out, forearm waving;
        # he leans a little away from the waving arm and tilts his head.
        w = math.sin(ph)
        P['hips'].location = (0, -0.004 * (1 + math.cos(2 * ph)) , -0.01)
        P['spine'].rotation_euler = Euler((-0.05, 0.06, -0.02))
        P['chest'].rotation_euler = Euler((-0.06 - 0.01 * w, 0.08, -0.03))
        P['head'].rotation_euler = Euler((0.1 + 0.02 * w, -0.1, 0.06))
        # wave with the arm nearer the camera (his right when he faces right), the other hangs relaxed
        wv, rs, sg = ('R', 'L', -1) if CUR_DIR in ('e', 'ne', 'se') else ('L', 'R', 1)
        if sg < 0:
            P['spine'].rotation_euler = Euler((0.05, -0.06, -0.02)); P['chest'].rotation_euler = Euler((0.06 + 0.01 * w, -0.08, -0.03))
            P['head'].rotation_euler = Euler((-0.1 - 0.02 * w, 0.1, 0.06)); P['hips'].location = (0, -0.004 * (1 + math.cos(2 * ph)), 0.01)
        # seen from the side a sideways-raised arm points at the camera and disappears: raise it more to the front there
        kside = abs(math.sin(math.radians(HEAD[CUR_DIR])))
        limb('upperarm.' + wv, fwd=float(os.environ.get('WAVE_UF', 0.35)) + 0.9 * kside, side=sg * (float(os.environ.get('WAVE_US', 1.9)) - 0.8 * kside))
        limb('forearm.' + wv, fwd=float(os.environ.get('WAVE_FF', 0.0)), side=sg * (float(os.environ.get('WAVE_FS', 1.3)) + 0.38 * w))
        limb('upperarm.' + rs, fwd=0.05, side=-sg * 0.12); limb('forearm.' + rs, fwd=0.4)
    elif anim == 'cheer':
        # Victory, like the game's celebrate: dip, jump with a fist punched up, land and hold it there, grinning.
        t = i / n
        keys = [(0.0, 0.0, 0), (0.1, -0.03, 0.3), (0.2, -0.055, 0.4), (0.3, 0.07, 1.0), (0.4, 0.11, 1.0), (0.5, 0.08, 1.0),
                (0.6, -0.035, 1.0), (0.7, 0.0, 1.0), (0.8, 0.008, 1.0), (0.9, 0.0, 1.0), (1.0, 0.0, 1.0)]
        k0 = max(k for k in keys if k[0] <= t + 1e-9); k1 = keys[keys.index(k0) + 1]
        u = (t - k0[0]) / (k1[0] - k0[0]); hz = k0[1] + (k1[1] - k0[1]) * u; fist = k0[2] + (k1[2] - k0[2]) * u
        air = max(0.0, hz)
        P['hips'].location = (0, hz, 0)
        for s_, sg in (('L', 1), ('R', -1)):
            TGT[s_].location = (CX + 0.01, sg * LEG_Y, ANKLE_Z + air * (0.9 if i in (4,) else 0.8))
        crouch = max(0.0, -hz) / 0.055
        P['spine'].rotation_euler = Euler((0, 0, -0.12 * crouch + 0.05 * (1 - crouch) * fist))
        P['chest'].rotation_euler = Euler((-0.05 * fist, 0.0, -0.1 * crouch + 0.06 * fist))
        P['head'].rotation_euler = Euler((0.05 * fist, 0, 0.12 * fist))
        limb('upperarm.R', fwd=float(os.environ.get('CH_UF', -0.5)) * fist - 0.3 * crouch, side=-(0.15 + float(os.environ.get('CH_US', 2.4)) * fist))
        limb('forearm.R', fwd=0.2 + 0.4 * (1 - fist), side=-float(os.environ.get('CH_FS', 0.3)) * fist)
        limb('upperarm.L', fwd=-0.3 * crouch + 0.1, side=0.25 + 0.35 * fist)
        limb('forearm.L', fwd=0.5)
    elif anim == 'attack':
        # Cutlass slash, like the game's attack: draw to guard, wind up over the shoulder, lunge and slash, follow through.
        P_ = [  # upper fwd, upper side, fore fwd, chest twist, lunge (0-1)
            (0.1, -0.35, 0.9, 0.0, 0.0),
            (0.7, -0.25, 1.2, -0.1, 0.2),
            (2.0, -0.35, 1.3, -0.35, 0.3),
            (2.6, -0.3, 1.1, -0.45, 0.35),
            (1.5, -0.2, 0.3, 0.25, 0.9),
            (1.0, -0.25, 0.15, 0.35, 1.0),
            (0.6, -0.45, 0.35, 0.3, 0.9),
            (0.6, -0.3, 0.8, 0.1, 0.6),
        ]
        uf, us, ff, tw, lg = P_[i % len(P_)]
        TGT['R'].location = (CX + 0.02 + 0.13 * lg, -LEG_Y * 1.15, ANKLE_Z)
        TGT['L'].location = (CX - 0.03 - 0.07 * lg, LEG_Y * 1.1, ANKLE_Z)
        P['hips'].location = (0.03 * lg, -0.018 - 0.035 * lg, 0)
        P['hips'].rotation_euler = Euler((0, tw * 0.4, 0))
        P['spine'].rotation_euler = Euler((0, tw * 0.3, -0.12 * lg))
        P['chest'].rotation_euler = Euler((0, tw * 0.5, -0.1 * lg))
        P['head'].rotation_euler = Euler((0, -tw * 0.9, 0.08 * lg))
        limb('upperarm.R', fwd=uf, side=us); limb('forearm.R', fwd=ff)
        limb('upperarm.L', fwd=-0.35 * lg, side=0.45 + 0.2 * lg); limb('forearm.L', fwd=0.6)
    elif anim == 'sit':
        # Sitting on a bench / barrel (the seat comes from the map prop), like the game's sitting_barrel
        # flourish: thighs level, shins hanging, boots swinging a little out of time, hands resting on the seat.
        seat_drop = L1 * 0.98                                      # hips come down by about a thigh length
        hip_z = HIP_Z - seat_drop
        P['hips'].location = (-0.02, -seat_drop, 0)
        b = math.sin(ph)
        for s_, sg in (('L', 1), ('R', -1)):
            swing = 0.28 * math.sin(ph + (0 if sg > 0 else 2.2))   # leg swing angle (rad), each leg its own beat
            kx = CX + L1 * 0.97                                    # knee just in front of the seat edge
            TGT[s_].location = (kx + L2 * math.sin(swing), sg * (LEG_Y + 0.012), hip_z - L2 * math.cos(swing))
            limb('upperarm.' + s_, fwd=-0.25, side=sg * 0.32)
            limb('forearm.' + s_, fwd=0.55)
        P['spine'].rotation_euler = Euler((0, 0, 0.04 - 0.015 * b))
        P['chest'].rotation_euler = Euler((0, 0.02 * b, 0.02 - 0.02 * b))
        P['head'].rotation_euler = Euler((0, -0.03 * b, -0.05 + 0.03 * math.sin(ph - 0.7)))

TESTS = [('foot.R', (0.5, 0, 0)), ('foot.R', (0, 0.5, 0)), ('foot.R', (0, 0, 0.5))] if not os.environ.get('ARMTEST') else [('upperarm.R', (0, 0, -1.2)), ('upperarm.R', (0, 0, 1.0)), ('forearm.R', (0, 0, -1.5))]
_pose = pose
def pose(anim, i, n):
    if anim != 'test': return _pose(anim, i, n)
    rest(); b, r = TESTS[i]; P[b].rotation_euler = Euler(r)
HALF_STEP = float(os.environ.get('HALF_STEP', 0.74 * 0.96 * LMAX))
STANCE_WALK, STANCE_RUN = 0.5, 0.27
FRAMES = dict(walk=int(os.environ.get('WALK_FRAMES', 10)), run=10, idle=8, wave=8, sit=8, cheer=10, attack=8, test=len(TESTS))
for anim in ANIMS:
    n = FRAMES[anim]
    for dname in DIRS:
        CUR_DIR = dname
        rig.rotation_euler = (0, 0, math.radians(HEAD[dname]))
        cheat = -float(os.environ.get('FACE_CHEAT', 0.45)) * math.sin(math.radians(HEAD[dname]))
        for i in range(n):
            pose(anim, i, n)
            hr = P['head'].rotation_euler; P['head'].rotation_euler = Euler((hr.x, hr.y + cheat, hr.z))
            if os.environ.get('DEBUG'):
                bpy.context.view_layer.update()
                for s_ in ('L', 'R'):
                    fa = P['forearm.' + s_]; print('ARM', i, s_, 'hand x', round(fa.tail.x - CX, 3), 'z', round(fa.tail.z, 3), 'elbow x', round(fa.head.x - CX, 3), 'rot', [round(v, 2) for v in P['upperarm.' + s_].rotation_euler])
                    h = P['thigh.' + s_].head; k = P['thigh.' + s_].tail; a = P['shin.' + s_].tail
                    # knee ahead (+) or behind (-) the hip-ankle line, in the forward (x) direction
                    tt = (k.z - h.z) / (a.z - h.z) if abs(a.z - h.z) > 1e-6 else 0
                    lx = h.x + (a.x - h.x) * tt
                    print('DBG', i, s_, 'thigh deg', round(math.degrees(math.atan2(k.x - h.x, h.z - k.z))), 'shin deg', round(math.degrees(math.atan2(a.x - k.x, k.z - a.z))), 'ankle z', round(a.z - ANKLE_Z, 3), 'x', round(a.x - CX, 3), 'tgt', [round(v, 3) for v in TGT[s_].location])
                continue
            sc.render.filepath = os.path.join(OUT, f'{anim}_{dname}_{i}.png')
            bpy.ops.render.render(write_still=True)
            bpy.context.view_layer.update()
            from bpy_extras.object_utils import world_to_camera_view
            import json
            hb = rig.pose.bones['head']; Mh = rig.matrix_world @ hb.matrix @ hb.bone.matrix_local.inverted()
            camdir = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
            feats = {}
            for k, (pt, nr) in FPTS.items():
                w_ = Mh @ pt; n_ = (Mh.to_3x3() @ nr).normalized()
                u, v, _d = world_to_camera_view(sc, cam, w_)
                feats[k] = [u * RES, (1 - v) * RES, float(-n_.dot(camdir))]
            json.dump(feats, open(os.path.join(OUT, f'{anim}_{dname}_{i}.json'), 'w'))
print('done; model height', round(z.max() - GROUND, 4), 'walk: distance per cycle', round(MOVE['walk']['travel'] * LMAX * MOVE['walk']['fs'], 4), 'frames', FRAMES['walk'], 'run: per cycle', round(RUN_TRAVEL, 4))
