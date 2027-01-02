"""Rig the 3D Cheeky (Tripo mesh, chibi pass), pose him by code and render pixel-ready frames.

Usage: python3 tools/char3d/rig_cheeky.py model.glb OUTDIR anim[,anim] [dirs]
  anims: rest, hop (8, on all fours like the game's hop), idle (12, sitting: breathe, look round, scratch),
         celebrate (12, sit, jump arms up, flip, land, cheer), perch (8, sitting on Scally's shoulder, tail wrapped)
  dirs:  s, se, e, ne, n, nw, w, sw
The model faces +x, z up. Weights: each vertex goes to its nearest bone (line segment) among the bones allowed
for its body region, blended softly between the two nearest, so arms, legs and the tail move cleanly.
Camera and scale match Scally's renders (same pixels per world unit), feet on the same spot every frame."""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector, Euler

GLB, OUT = sys.argv[1], sys.argv[2]
ANIMS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['rest']
DIRS = sys.argv[4].split(',') if len(sys.argv) > 4 else ['s', 'e']
RES = int(os.environ.get('RES', 576)); SAMPLES = int(os.environ.get('SAMPLES', 8))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
mesh = [o for o in sc.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = mesh
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
co = np.empty(len(mesh.data.vertices) * 3); mesh.data.vertices.foreach_get('co', co); p = co.reshape(-1, 3)
x, y, z = p[:, 0], p[:, 1], p[:, 2]

# ---------- landmarks (measured on cheeky_chibi.glb: feet -0.44, crotch -0.21, neck 0.14, top 0.61) ----------
GROUND = z.min()
TOP = z.max()
CX = float(np.median(x[(z > -0.2) & (z < 0.1) & (x > -0.12)]))
CY = float(np.median(y[(z > -0.36) & (z < -0.24)]))          # between the legs
HIP_Z, KNEE_Z, ANKLE_Z = -0.205, -0.30, -0.39
NECK_Z = 0.14
SHO_Z, ELB_Z, HAND_Z = 0.07, -0.06, -0.19
SHO_Y, ELB_Y, HAND_Y = 0.15, 0.19, 0.215
LEG_Y = 0.075
TAIL = [(-0.11, -0.02, -0.17), (-0.155, -0.05, -0.15), (-0.16, -0.085, -0.08), (-0.155, -0.12, -0.0),
        (-0.17, -0.22, 0.06), (-0.18, -0.22, 0.16)]
TAIL = [(CX + a, CY + b, c) for a, b, c in TAIL]

# ---------- armature ----------
arm_d = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', arm_d); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
eb = arm_d.edit_bones
SEG = {}
def bone(name, h, t, parent=None, connect=False):
    b = eb.new(name); b.head = h; b.tail = t
    if parent: b.parent = eb[parent]; b.use_connect = connect
    SEG[name] = (np.array(h), np.array(t))
    return b
bone('hips', (CX, CY, HIP_Z), (CX, CY, -0.06))
bone('spine', (CX, CY, -0.06), (CX, CY, 0.05), 'hips', True)
bone('chest', (CX, CY, 0.05), (CX, CY, NECK_Z), 'spine', True)
bone('head', (CX, CY, NECK_Z), (CX, CY, TOP - 0.05), 'chest', True)
for s, sg in (('L', 1), ('R', -1)):
    bone('upperarm.' + s, (CX, CY + sg * SHO_Y, SHO_Z), (CX - 0.01, CY + sg * ELB_Y, ELB_Z), 'chest')
    bone('forearm.' + s, (CX - 0.01, CY + sg * ELB_Y, ELB_Z), (CX + 0.01, CY + sg * HAND_Y, HAND_Z), 'upperarm.' + s, True)
    bone('thigh.' + s, (CX, CY + sg * LEG_Y, HIP_Z), (CX + 0.012, CY + sg * LEG_Y, KNEE_Z), 'hips')
    bone('shin.' + s, (CX + 0.012, CY + sg * LEG_Y, KNEE_Z), (CX, CY + sg * LEG_Y, ANKLE_Z), 'thigh.' + s, True)
prev = 'hips'
for k in range(len(TAIL) - 1):
    bone('tail%d' % k, TAIL[k], TAIL[k + 1], prev, k > 0); prev = 'tail%d' % k
bpy.ops.object.mode_set(mode='OBJECT')

# ---------- weights: nearest allowed bone segment, soft blend of the nearest two ----------
def seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
names = list(SEG.keys())
D = np.stack([seg_dist(p, *SEG[n]) for n in names], 1)
ry = y - CY
allow = np.ones_like(D, dtype=bool)
def only(cond, allowed):
    idx = [names.index(n) for n in names if not any(n.startswith(a) for a in allowed)]
    for i in idx: allow[cond, i] = False
def never(cond, banned):
    for i, n in enumerate(names):
        if any(n.startswith(b) for b in banned): allow[cond, i] = False
head = (z > NECK_Z + 0.015) | ((z > 0.112) & (x > CX + 0.085))     # the chin juts forward below the neck line
only(head, ['head'])
never(~head, ['head'])
never(z < HIP_Z - 0.03, ['spine', 'chest', 'upperarm', 'forearm', 'tail'])          # feet/legs: legs only
never(z > HIP_Z + 0.03, ['thigh', 'shin'])
never(ry > 0, [n for n in names if n.endswith('.R')])
never(ry < 0, [n for n in names if n.endswith('.L')])
behind = x < CX - 0.105
never(~behind, ['tail'])
never(behind & (z > -0.2), ['thigh', 'shin', 'upperarm', 'forearm'])
# Limbs only take vertices inside their own tube, so the belly and the sides of the chest (which the arms and
# thighs rest against) stay with the body instead of being dragged along when a limb swings.
# Limbs must own exactly their own mesh. Cross-sections show the arms are separate rings from the torso below
# z = -0.03 (only the shoulder caps are fused), the torso being at most 0.128 either side of the middle there:
# so below the shoulder an arm owns everything out past the torso and nothing inside it, and the torso owns
# nothing out there. Above that (the fused shoulder) the arm only takes what lies close round its bone.
LEG_R = float(os.environ.get('LEG_R', 0.06))
# torso edge per height: the widest empty gap between torso and arm on each side, found slice by slice
_zs = np.arange(-0.3, 0.0, 0.01); _edge = {1: [], -1: []}
for zc in _zs:
    for sg in (1, -1):
        sl = np.sort((sg * ry)[(np.abs(z - zc) < 0.005) & (sg * ry > 0.09) & (sg * ry < 0.24)])
        if len(sl) < 10: _edge[sg].append(np.nan); continue
        g = np.diff(sl); k_ = np.argmax(g)
        _edge[sg].append((sl[k_] + sl[k_ + 1]) / 2 if g[k_] > 0.004 else np.nan)
def _fill(a_):
    a_ = np.array(a_); ok = ~np.isnan(a_)
    return np.interp(np.arange(len(a_)), np.nonzero(ok)[0], a_[ok]) if ok.any() else np.full(len(a_), 0.128)
EDGE_L = np.interp(z, _zs, _fill(_edge[1])); EDGE_R = np.interp(z, _zs, _fill(_edge[-1]))
print('torso edge L', np.round(_fill(_edge[1])[::5], 3), 'R', np.round(_fill(_edge[-1])[::5], 3))
arm_ring = (z < -0.03) & (z > HIP_Z - 0.07) & (x > CX - 0.11) & (((ry > 0) & (ry > EDGE_L)) | ((ry < 0) & (-ry > EDGE_R)))
for i, n in enumerate(names):
    if n.startswith('upperarm') or n.startswith('forearm'):
        allow[~arm_ring & ((z < -0.03) | (D[:, i] > 0.06) | (np.abs(ry) < 0.115)), i] = False
    elif n in ('hips', 'spine', 'chest'):
        allow[arm_ring, i] = False
    if n.startswith('thigh'):
        allow[(D[:, i] > LEG_R) & (z > HIP_Z - 0.06), i] = False
Dm = np.where(allow, D, 9.0)
order = np.argsort(Dm, 1)[:, :2]
d1 = np.take_along_axis(Dm, order[:, :1], 1)[:, 0]; d2 = np.take_along_axis(Dm, order[:, 1:2], 1)[:, 0]
w1 = np.clip(0.5 + (d2 - d1) / 0.03, 0.5, 1.0)       # within 1.5 cm of the boundary: blend
W = {n: np.zeros(len(p)) for n in names}
for k in range(2):
    wk = w1 if k == 0 else 1 - w1
    for i, n in enumerate(names):
        sel = order[:, k] == i
        W[n][sel] += wk[sel]
# The tail moves as one rigid piece on its root bone (no stretching between segments); only a short collar at
# the base blends into the hips. Tail verts: those the nearest-bone pass already gave to a tail bone.
if os.environ.get('RIGID_TAIL'):
    tail_names = [n for n in names if n.startswith('tail')]
    tw = sum(W[n] for n in tail_names)
    base = np.array(TAIL[0])
    dbase = np.linalg.norm(p - base, axis=1)
    collar = np.clip((dbase - 0.02) / 0.05, 0, 1)             # 0 at the root .. 1 from 7 cm along
    is_tail = tw > 0.5
    for n in tail_names: W[n][is_tail] = 0.0
    W['tail0'][is_tail] = collar[is_tail]
    W['hips'][is_tail] = 1 - collar[is_tail]
    for n in names:
        if n not in tail_names and n != 'hips': W[n][is_tail] = 0.0
if os.environ.get('DUMP_W'):
    np.savez(os.environ['DUMP_W'], p=p, names=np.array(names), W=np.stack([W[n] for n in names], 1))
    sys.exit(0)
for n, w in W.items():
    g = mesh.vertex_groups.new(name=n)
    q = np.round(w * 20) / 20
    for val in np.unique(q):
        if val <= 0: continue
        g.add(np.nonzero(q == val)[0].tolist(), float(val), 'REPLACE')
mesh.parent = rig
md = mesh.modifiers.new('rig', 'ARMATURE'); md.object = rig
for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
P = rig.pose.bones

# IK on all four limbs; targets live in the rig's space so they turn with him
TGT = {}
def ik(chain_bone, key, pole, pole_angle=0):
    e = bpy.data.objects.new('tgt.' + key, None); sc.collection.objects.link(e); e.parent = rig; TGT[key] = e
    c = P[chain_bone].constraints.new('IK'); c.target = e; c.chain_count = 2; c.use_tail = True
    pe = bpy.data.objects.new('pole.' + key, None); sc.collection.objects.link(pe); pe.parent = rig; pe.location = pole
    c.pole_target = pe; c.pole_angle = math.radians(pole_angle)
    return e
for s, sg in (('L', 1), ('R', -1)):
    ik('shin.' + s, 'foot' + s, (CX + 1.0, CY + sg * LEG_Y, KNEE_Z))          # knees bend forward
    ik('forearm.' + s, 'hand' + s, (CX - 1.0, CY + sg * ELB_Y, ELB_Z))        # elbows bend back
L1 = math.dist(SEG['thigh.L'][0], SEG['thigh.L'][1]); L2 = math.dist(SEG['shin.L'][0], SEG['shin.L'][1]); LLEG = L1 + L2
A1 = math.dist(SEG['upperarm.L'][0], SEG['upperarm.L'][1]); A2 = math.dist(SEG['forearm.L'][0], SEG['forearm.L'][1]); LARM = A1 + A2
HOME = {}
for s, sg in (('L', 1), ('R', -1)):
    HOME['foot' + s] = Vector((CX, CY + sg * LEG_Y, ANKLE_Z))
    HOME['hand' + s] = Vector((CX + 0.01, CY + sg * HAND_Y, HAND_Z))

# ---------- flat cartoon look ----------
LIT = float(os.environ.get('LIT', 0.3))
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    outn = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not bs or not outn: continue
    em = nt.nodes.new('ShaderNodeEmission'); mix = nt.nodes.new('ShaderNodeMixShader')
    if bs.inputs['Base Color'].links: nt.links.new(bs.inputs['Base Color'].links[0].from_socket, em.inputs['Color'])
    mix.inputs['Fac'].default_value = LIT
    nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(bs.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], outn.inputs['Surface'])

# ---------- camera: same pixels per world unit as Scally ----------
# Scally: 1.2343 model units = 12.1 world units, rendered with FRAME 1.6046 over the canvas. Cheeky is scaled so he
# stands CHEEKY_H world units tall; the canvas spans CANVAS_W world units.
CHEEKY_H = float(os.environ.get('CHEEKY_H', 6.8))              # world units, standing upright
U = (TOP - GROUND) / CHEEKY_H                                   # model units per world unit
CANVAS_W = float(os.environ.get('CANVAS_W', 11.0))             # world units across the (square) canvas
FRAME = CANVAS_W * U
ELEV = math.radians(16)
FEET_FRAC = float(os.environ.get('FEET_FRAC', 0.86))           # feet this far down the canvas
ctr = Vector((CX, CY, GROUND + (FEET_FRAC - 0.5) * FRAME / math.cos(ELEV)))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = FRAME; sc.camera = cam
cam.location = ctr + Vector((6 * math.cos(ELEV), 0, 6 * math.sin(ELEV)))
cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.5; sun.rotation_euler = (math.radians(50), math.radians(-30), math.radians(-25))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.3
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = RES
sc.view_settings.view_transform = 'Standard'
HEAD = dict(s=0, se=45, e=90, ne=135, n=180, nw=225, w=270, sw=315)
# the rig turns about Cheeky's own centre so he stays on the same spot in every direction
rig.location = (0, 0, 0)

# ---------- posing helpers ----------
def rest():
    for pb in P: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    for k, v in HOME.items(): TGT[k].location = v.copy()
def up_bone(name, lean=0.0, side=0.0, yaw=0.0):
    """Upright bones (hips/spine/chest/head): lean + = forward, side + = tilt to his left, yaw + = turn left."""
    P[name].rotation_euler = Euler((side, yaw, -lean))
def tail(curl=0.0, swing=0.0, lift=0.0, t=0.0, wave=0.0):
    """Curl the tail (each segment bends the same way), swing it sideways, lift it, plus a travelling wave."""
    for k in range(len(TAIL) - 1):
        ph = t * 2 * math.pi - k * 0.9
        P['tail%d' % k].rotation_euler = Euler((swing * (0.4 if k == 0 else 0.25) + wave * math.sin(ph), 0,
                                                 -curl * 0.35 - (lift if k == 0 else 0)))
def tail_upright(extra=0.0):
    """Point the tail root the way it points at rest (up and back), whatever the hips are doing, so the curl stays
    behind him instead of sweeping forward over his back when he leans into the gallop. extra = tilt it back more."""
    from mathutils import Matrix
    bpy.context.view_layer.update()
    pb = P['tail0']
    rest_m = pb.bone.matrix_local.copy()
    head_now = pb.matrix.to_translation()
    rot = Matrix.Rotation(extra, 4, Vector((0, -1, 0)))
    m = rot @ rest_m.to_3x3().to_4x4()
    m.translation = head_now
    pb.matrix = m
    bpy.context.view_layer.update()

def hip_at(dx=0.0, dz=0.0, dy=0.0):
    """Move the whole body (hips bone): dx forward, dz up, dy to his left (hips local: x fwd?, y up, z = -side)."""
    P['hips'].location = (dx, dz, -dy)

def body_point(local):
    """World (rig-space) position of a point given in rest coordinates, after the hips' current transform."""
    bpy.context.view_layer.update()
    M = P['hips'].matrix @ P['hips'].bone.matrix_local.inverted()
    return M @ Vector(local)

def pose(anim, i, n):
    rest()
    t = i / n; ph = 2 * math.pi * t
    if anim == 'rest':
        return
    if anim == 'hop':
        # Springy monkey skip on two legs (when Scally walks): deep crouch, push off leaning forward, feet tucked and
        # arms up and out for balance in the air, land into a bent-knee squash; the tail swings against each bounce.
        # Pushed a little bigger than life so it reads at game size.
        k = i % 8
        HZ = [-0.075, -0.045, 0.03, 0.095, 0.115, 0.085, 0.005, -0.085]      # body height
        AIR = [0, 0, 0.35, 1, 1, 0.75, 0.1, 0]                              # feet tucked up
        LEAN = [0.3, 0.38, 0.42, 0.3, 0.2, 0.18, 0.24, 0.34]
        ARMS = [0.0, 0.1, 0.55, 0.95, 1.0, 0.9, 0.5, 0.15]                  # 0 = down/back, 1 = up and out
        FX = [0.0, -0.03, -0.04, 0.0, 0.02, 0.035, 0.035, 0.01]             # feet: push from behind, land ahead
        hz, air, lean, arms, fxo = HZ[k], AIR[k], LEAN[k], ARMS[k], FX[k]
        hip_at(dx=0.0, dz=hz)
        up_bone('hips', lean=lean * 0.6); up_bone('spine', lean=lean * 0.25); up_bone('chest', lean=lean * 0.15 - 0.05 * arms)
        up_bone('head', lean=-lean * 0.6 + 0.06 * (1 - arms))
        bpy.context.view_layer.update()
        for s_, sg in (('L', 1), ('R', -1)):
            home = HOME['foot' + s_]
            ground = Vector((home.x + fxo, home.y + sg * 0.01, ANKLE_Z))
            tucked = body_point((CX + 0.04, CY + sg * (LEG_Y + 0.01), ANKLE_Z + 0.075))
            TGT['foot' + s_].location = ground.lerp(tucked, air) if hz > 0.0 else ground
            down = body_point((CX - 0.03, CY + sg * 0.2, HAND_Z + 0.03))
            up = body_point((CX + 0.05, CY + sg * 0.29, SHO_Z + 0.02))
            TGT['hand' + s_].location = down.lerp(up, arms)
        # tail: swings up as he drops, down as he rises
        tail(t=t, wave=0.06, lift=-0.15 * (hz / 0.11), swing=0.1 * math.sin(2 * math.pi * k / 8))
    elif anim == 'run':
        # On all fours (when Scally runs), like the current game: a long bounding gallop. Hands land far out in front,
        # hind feet swing up under the belly and push, then a long flight fully stretched out (arms reaching ahead
        # of his face, legs out behind) so each bound covers a lot of ground. The forward pitch is undone in three
        # small bends (spine, chest, head) so the face looks ahead without stretching the neck or chin.
        PITCH = float(os.environ.get('RUN_PITCH', 1.2))
        k = i % 8
        #      hands x, hands up, feet x, feet up, body up, extra pitch
        # bouncier: the body dips and tips nose-down as he gathers, then arcs high and nose-up through the flight
        KEY = [(0.32, 0.0, -0.14, 0.04, 0.00, 0.06),
               (0.28, 0.0, -0.03, 0.06, -0.03, 0.10),
               (0.22, 0.0, 0.05, 0.03, -0.03, 0.07),
               (0.17, 0.08, 0.03, 0.0, -0.02, 0.05),
               (0.25, 0.13, -0.12, 0.09, 0.07, -0.14),
               (0.33, 0.14, -0.16, 0.12, 0.12, -0.20),
               (0.35, 0.09, -0.16, 0.10, 0.095, -0.12),
               (0.35, 0.03, -0.15, 0.07, 0.035, -0.02)]
        hx, hu, fx, fu, dz, dp = KEY[k]
        # a monkey runs on long arms: stretch his arms (and a little his legs) while galloping, so the hands reach
        # out ahead of his big head and the legs extend behind
        AS = float(os.environ.get('RUN_ARMS', 1.4)); LS = float(os.environ.get('RUN_LEGS', 1.0))
        for s_ in 'LR':
            P['upperarm.' + s_].scale = (1, AS, 1); P['thigh.' + s_].scale = (1, LS, 1)
        hx *= AS ** 0.6; fx *= LS ** 0.8
        hip_at(dx=-0.03, dz=float(os.environ.get('RUN_DZ', -0.085)) + dz)
        up_bone('hips', lean=PITCH + dp)
        SP, CH, HD = (float(v) for v in os.environ.get('RUN_BENDS', '-0.22,-0.32,-0.42').split(','))
        up_bone('spine', lean=SP - 0.5 * dp)
        up_bone('chest', lean=CH - 0.3 * dp)
        up_bone('head', lean=HD + 0.45 * dp)     # head nods down on the gather, up on take-off
        bpy.context.view_layer.update()
        for s_, sg in (('L', 1), ('R', -1)):
            o = 0.0 if sg > 0 else 0.02                                  # a touch of offset between the two sides
            HX = float(os.environ.get('RUN_HX', 0.0))
            TGT['hand' + s_].location = (CX + hx + HX - o, CY + sg * 0.1, GROUND + 0.02 + hu)
            TGT['foot' + s_].location = (CX + fx - o, CY + sg * 0.085, ANKLE_Z + 0.005 + fu)
        tail(t=t, wave=0.12, lift=0.6)      # as in the version you preferred (tail curled up over his back)
    elif anim in ('idle', 'perch', 'celebrate'):
        # Sitting: bottom on the ground (or Scally's shoulder), knees up, feet flat in front, hands on the ground
        # between the feet like the game's idle, tail curled round to one side.
        SIT = 0.19                                                  # hips drop
        b = math.sin(ph)
        hip_at(dx=-0.03, dz=-SIT + 0.004 * b)
        up_bone('hips', lean=0.12)
        up_bone('spine', lean=0.02 - 0.015 * b); up_bone('chest', lean=-0.02 + 0.02 * b)
        up_bone('head', lean=-0.12)
        for s_, sg in (('L', 1), ('R', -1)):
            TGT['foot' + s_].location = (CX + 0.11, CY + sg * 0.1, GROUND + 0.045)
            TGT['hand' + s_].location = (CX + 0.09, CY + sg * 0.06, GROUND + 0.03 + 0.005 * b)
        tail(t=t, wave=0.06)
        if anim == 'idle':
            # look left, look right, then a quick head scratch with his right hand (frames 7-10)
            look = [0, 0.35, 0.45, 0.2, 0, -0.35, -0.4, -0.1, 0, 0, 0, 0][i % 12]
            up_bone('head', lean=-0.12, yaw=look, side=0.05 * look)
            if i % 12 in (7, 8, 9, 10):
                sc_ = [0.6, 1.0, 1.0, 0.6][(i % 12) - 7]
                hp = body_point((CX + 0.04, CY - 0.13, NECK_Z + 0.2))
                home = Vector((CX + 0.09, CY - 0.06, GROUND + 0.03))
                TGT['handR'].location = home.lerp(hp, sc_) + Vector((0, 0, 0.012 * math.sin(i * 2.7)))
                up_bone('head', lean=-0.05, side=-0.15 * sc_)
        elif anim == 'perch':
            # on Scally's shoulder: legs dangling forward, one hand holding on, gentle look around
            for s_, sg in (('L', 1), ('R', -1)):
                TGT['foot' + s_].location = (CX + 0.09, CY + sg * 0.09, GROUND - 0.03 + 0.02 * math.sin(ph + sg))
            TGT['handL'].location = (CX + 0.02, CY + 0.13, GROUND + 0.06)
            up_bone('head', lean=-0.1, yaw=0.3 * math.sin(ph))
            tail(t=t, wave=0.08)
        else:   # celebrate: crouch, spring up with arms up, backflip, land, cheer with arms up
            k = i % 12
            hz = [0, -0.02, 0.05, 0.12, 0.16, 0.16, 0.12, 0.05, -0.02, 0, 0, 0][k]
            flip = [0, 0, 0, 0.9, 2.2, 3.6, 5.0, 6.283, 6.283, 6.283, 6.283, 6.283][k]
            arms = [0, 0, 1, 1, 0.3, 0.2, 0.3, 0.6, 0.4, 1, 1, 1][k]
            hip_at(dx=-0.03, dz=-SIT + hz)
            if 3 <= k <= 7:
                P['hips'].rotation_euler = Euler((0, 0, flip + 0.12))   # flip about his side axis...
                from mathutils import Matrix
                c = Vector((0, 0, 0.16)); rc = Matrix.Rotation(flip + 0.12, 3, Vector((0, -1, 0))) @ c
                d_ = c - rc                                              # ...pivoting on his belly, not his hips
                hip_at(dx=-0.03 + d_.x, dz=-SIT + hz + d_.z)
            for s_, sg in (('L', 1), ('R', -1)):
                if hz > 0.02:   # tuck legs in the air
                    TGT['foot' + s_].location = body_point((CX + 0.08, CY + sg * 0.09, HIP_Z - 0.05))
                up = body_point((CX + 0.03, CY + sg * 0.24, NECK_Z + 0.28 + 0.03 * math.sin(k * 1.9)))
                down = body_point((CX + 0.09, CY + sg * 0.06, HIP_Z + 0.02)) if hz > 0.02 else Vector((CX + 0.09, CY + sg * 0.06, GROUND + 0.03))
                TGT['hand' + s_].location = down.lerp(up, arms)
            tail(t=t, wave=0.12)

FRAMES = dict(rest=1, run=8, hop=8, idle=12, celebrate=12, perch=8)
ONLY = [int(v) for v in os.environ.get('ONLY', '').split(',') if v != '']
for anim in ANIMS:
    n = FRAMES[anim]
    for dname in DIRS:
        rig.rotation_euler = (0, 0, math.radians(HEAD[dname]))
        for i in range(n):
            if ONLY and i not in ONLY: continue
            pose(anim, i, n)
            sc.render.filepath = os.path.join(OUT, f'{anim}_{dname}_{i}.png')
            bpy.ops.render.render(write_still=True)
print('done; cheeky height model', round(TOP - GROUND, 4), 'U', round(U, 4), 'FRAME', round(FRAME, 4), 'CX', round(CX, 3), 'CY', round(CY, 3))
