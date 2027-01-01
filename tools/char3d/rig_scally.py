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
arm *= (1 - head)
leg = (1 - ss(HIP_Z - 0.02, HIP_Z + 0.03, z))
leg *= (1 - arm)
body = 1 - head - arm - leg
body = np.clip(body, 0, 1)
# split sides
left = ss(-0.015, 0.015, y)                       # +y = his left
lower = 1 - ss(ELB_Z - 0.03, ELB_Z + 0.03, z)      # forearm part of the arm
shin = 1 - ss(KNEE_Z - 0.02, KNEE_Z + 0.02, z)
chest = ss(-0.17, -0.11, z); spine = ss(-0.27, -0.21, z) * (1 - chest)
W['head'] = head
W['chest'] = body * chest; W['spine'] = body * spine; W['hips'] = body * (1 - chest - spine)
# coat skirt: the part of the coat below the belt swings with the leg on its side
skirt = (1 - ss(-0.27, -0.2, z)) * body
COAT_FOLLOW = float(os.environ.get('COAT_FOLLOW', 0.4))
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
    bone('upperarm.' + s, (CX, sg * 0.18, SHO_Z), (CX, sg * 0.195, ELB_Z), 'chest')
    bone('forearm.' + s, (CX, sg * 0.195, ELB_Z), (CX, sg * 0.205, HAND_Z), 'upperarm.' + s)
    # knee set a touch forward so the leg always bends the right way
    bone('thigh.' + s, (CX, sg * LEG_Y, HIP_Z), (CX + 0.012, sg * LEG_Y, KNEE_Z), 'hips')
    bone('shin.' + s, (CX + 0.012, sg * LEG_Y, KNEE_Z), (CX, sg * LEG_Y, ANKLE_Z), 'thigh.' + s).use_connect = True
    fb = bone('foot.' + s, (CX, sg * LEG_Y, ANKLE_Z), (CX + 0.08, sg * LEG_Y, ANKLE_Z), 'shin.' + s)
    fb.use_inherit_rotation = False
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
GAITS = dict(walk=_load_gait('walk_cycle.json'), run=_load_gait('run_cycle.json'))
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
    if anim in ('walk', 'run') and not os.environ.get('NO_MOCAP'): return pose_mocap(anim, i, n)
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

TESTS = [('foot.R', (0.5, 0, 0)), ('foot.R', (0, 0.5, 0)), ('foot.R', (0, 0, 0.5))]
_pose = pose
def pose(anim, i, n):
    if anim != 'test': return _pose(anim, i, n)
    rest(); b, r = TESTS[i]; P[b].rotation_euler = Euler(r)
HALF_STEP = float(os.environ.get('HALF_STEP', 0.74 * 0.96 * LMAX))
STANCE_WALK, STANCE_RUN = 0.5, 0.27
FRAMES = dict(walk=int(os.environ.get('WALK_FRAMES', 10)), run=10, idle=8, wave=8, sit=1, test=len(TESTS))
for anim in ANIMS:
    n = FRAMES[anim]
    for dname in DIRS:
        rig.rotation_euler = (0, 0, math.radians(HEAD[dname]))
        cheat = -float(os.environ.get('FACE_CHEAT', 0.45)) * math.sin(math.radians(HEAD[dname]))
        for i in range(n):
            pose(anim, i, n)
            hr = P['head'].rotation_euler; P['head'].rotation_euler = Euler((hr.x, hr.y + cheat, hr.z))
            if os.environ.get('DEBUG'):
                bpy.context.view_layer.update()
                for s_ in ('L', 'R'):
                    h = P['thigh.' + s_].head; k = P['thigh.' + s_].tail; a = P['shin.' + s_].tail
                    # knee ahead (+) or behind (-) the hip-ankle line, in the forward (x) direction
                    tt = (k.z - h.z) / (a.z - h.z) if abs(a.z - h.z) > 1e-6 else 0
                    lx = h.x + (a.x - h.x) * tt
                    print('DBG', i, s_, 'knee ahead by', round(k.x - lx, 4))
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
print('done; model height', round(z.max() - GROUND, 4), 'walk: distance per cycle', round(MOVE['walk']['travel'] * LMAX * MOVE['walk']['fs'], 4), 'frames', FRAMES['walk'], 'run: per cycle', round(MOVE['run']['travel'] * LMAX * MOVE['run']['fs'], 4))
