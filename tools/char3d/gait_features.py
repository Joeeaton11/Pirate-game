"""Turn a motion-capture walk into one clean gait cycle of body measurements that the Scally rig can follow.
Usage: python3 gait_features.py gait.npz out.json START_FRAME END_FRAME   (START/END = two right-heel contacts)
All lengths are divided by the mocap leg length (hip joint to ankle) so they can be scaled to any character.
Positions are taken relative to a point moving at the walk's average speed, so a planted foot slides back steadily."""
import sys, json, numpy as np
d = np.load(sys.argv[1]); P = d['P']; J = list(d['J']); s0, s1 = int(sys.argv[3]), int(sys.argv[4])
g = lambda n: P[:, J.index(n)]
H = g('Hips'); C = P[s0:s1]
fwd = H[s1] - H[s0]; fwd[2] = 0; dist = np.linalg.norm(fwd); fwd /= dist
up = np.array([0, 0, 1.0]); left = np.cross(up, fwd)
T = s1 - s0
ref = lambda i: H[s0] + (H[s1] - H[s0]) * (i / T)
L = np.mean(np.linalg.norm(g('LeftUpLeg')[s0:s1] - g('LeftLeg')[s0:s1], axis=1) + np.linalg.norm(g('LeftLeg')[s0:s1] - g('LeftFoot')[s0:s1], axis=1))
ank_min = min(g('LeftFoot')[s0:s1, 2].min(), g('RightFoot')[s0:s1, 2].min())
def loc(p, i): r = p - ref(i); return np.array([r @ fwd, r @ left, p[2] - ank_min]) / L
out = dict(leg_len=float(L), cycle_frames=int(T), cycle_dist=float(dist / L), samples=[])
for i in range(T):
    f = s0 + i
    q = {n: g(n)[f] for n in J}
    la, ra = loc(q['LeftFoot'], i), loc(q['RightFoot'], i)
    lu, ru = loc(q['LeftUpLeg'], i), loc(q['RightUpLeg'], i)
    hipc = (lu + ru) / 2
    # pelvis: yaw (+ = left hip forward) and roll (+ = left hip higher)
    dv = q['LeftUpLeg'] - q['RightUpLeg']
    yaw_p = float(np.arctan2(dv @ fwd, dv @ left)); roll_p = float(np.arctan2(dv @ up, dv @ left))
    ds = q['LeftArm'] - q['RightArm']
    yaw_s = float(np.arctan2(ds @ fwd, ds @ left)); roll_s = float(np.arctan2(ds @ up, ds @ left))
    sp = q['Neck'] - q['Hips']
    lean = float(np.arctan2(sp @ fwd, sp @ up)); side_lean = float(np.arctan2(sp @ left, sp @ up))
    arms = {}
    for s_, A, E, W in (('L', 'LeftArm', 'LeftForeArm', 'LeftHand'), ('R', 'RightArm', 'RightForeArm', 'RightHand')):
        u = q[E] - q[A]; fa = q[W] - q[E]
        swing = float(np.arctan2(u @ fwd, -(u @ up)))                  # + = upper arm forward
        out_ = float(np.arctan2((u @ left) * (1 if s_ == 'L' else -1), -(u @ up)))
        elbow = float(np.arccos(np.clip(u @ fa / np.linalg.norm(u) / np.linalg.norm(fa), -1, 1)))
        arms[s_] = [swing, out_, elbow]
    out['samples'].append(dict(ankL=la.tolist(), ankR=ra.tolist(), hip=hipc.tolist(), yaw_p=yaw_p, roll_p=roll_p,
                               yaw_s=yaw_s, roll_s=roll_s, lean=lean, side_lean=side_lean, arms=arms))
json.dump(out, open(sys.argv[2], 'w'))
s = out['samples']
print('leg', round(L, 2), 'cycle frames', T, 'dist/leg', round(dist / L, 3))
print('ankle fwd range L', round(min(x['ankL'][0] for x in s), 3), round(max(x['ankL'][0] for x in s), 3), 'lift max', round(max(x['ankL'][2] for x in s), 3))
print('hip height', round(min(x['hip'][2] for x in s), 3), round(max(x['hip'][2] for x in s), 3))
print('pelvis yaw deg', round(np.degrees(min(x['yaw_p'] for x in s)), 1), round(np.degrees(max(x['yaw_p'] for x in s)), 1),
      'shoulder yaw', round(np.degrees(min(x['yaw_s'] for x in s)), 1), round(np.degrees(max(x['yaw_s'] for x in s)), 1))
print('lean deg', round(np.degrees(np.mean([x['lean'] for x in s])), 1), 'arm swing deg', round(np.degrees(min(x['arms']['L'][0] for x in s)), 1), round(np.degrees(max(x['arms']['L'][0] for x in s)), 1))
