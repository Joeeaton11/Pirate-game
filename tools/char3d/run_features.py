"""Turn a motion-capture RUN into one cycle of joint ANGLES (not foot positions) for the Scally rig.
Angles transfer to any leg length, so his short chibi legs get the real knee drive and heel kick of a runner.
Usage: python3 run_features.py gait.npz out.json   (finds two right-foot landings itself, skipping frame 0)"""
import sys, json, numpy as np
d = np.load(sys.argv[1]); P = d['P'][1:]; J = list(d['J'])
g = lambda n: P[:, J.index(n)]
L = np.mean(np.linalg.norm(g('LeftUpLeg') - g('LeftLeg'), axis=1) + np.linalg.norm(g('LeftLeg') - g('LeftFoot'), axis=1))
z0 = min(g('LeftFoot')[:, 2].min(), g('RightFoot')[:, 2].min()); th = z0 + 0.10 * L
on = g('RightFoot')[:, 2] < th
cont = [i for i in range(1, len(on)) if on[i] and not on[i - 1]]
s0, s1 = cont[0], cont[1]; T = s1 - s0
H = g('Hips'); fwd = H[s1] - H[s0]; fwd[2] = 0; dist = np.linalg.norm(fwd); fwd /= dist
up = np.array([0, 0, 1.0]); left = np.cross(up, fwd)
sag = lambda v: float(np.arctan2(v @ fwd, -(v @ up)))          # angle from hanging straight down, + = forward
out = dict(leg_len=float(L), cycle_frames=int(T), cycle_dist=float(dist / L), samples=[])
for f in range(s0, s1):
    q = {n: g(n)[f] for n in J}; s = {}
    for k, U, K, A, Tt in (('L', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase'), ('R', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase')):
        t_ = sag(q[K] - q[U]); sh = sag(q[A] - q[K])
        ft = q[Tt] - q[A]; pitch = float(np.arctan2(-(ft @ up), ft @ fwd))   # + = toe pointing down
        s['leg' + k] = [t_, t_ - sh, pitch, bool(q[A][2] < th)]             # thigh angle, knee bend, foot pitch, on ground
    for k, A, E, W in (('L', 'LeftArm', 'LeftForeArm', 'LeftHand'), ('R', 'RightArm', 'RightForeArm', 'RightHand')):
        u = q[E] - q[A]; fa = q[W] - q[E]
        s['arm' + k] = [sag(u), float(np.arccos(np.clip(u @ fa / np.linalg.norm(u) / np.linalg.norm(fa), -1, 1)))]
    dv = q['LeftUpLeg'] - q['RightUpLeg']; ds = q['LeftArm'] - q['RightArm']; sp = q['Neck'] - q['Hips']
    s.update(hipz=float((q['Hips'][2] - z0) / L), yaw_p=float(np.arctan2(dv @ fwd, dv @ left)), roll_p=float(np.arctan2(dv @ up, dv @ left)),
             yaw_s=float(np.arctan2(ds @ fwd, ds @ left)), lean=float(np.arctan2(sp @ fwd, sp @ up)))
    out['samples'].append(s)
json.dump(out, open(sys.argv[2], 'w'))
S = out['samples']
print('frames', s0, s1, 'T', T, 'dist/leg', round(dist / L, 2),
      'thigh', np.degrees([min(x['legR'][0] for x in S), max(x['legR'][0] for x in S)]).round(),
      'knee max', round(np.degrees(max(x['legR'][1] for x in S))), 'arm', np.degrees([min(x['armR'][0] for x in S), max(x['armR'][0] for x in S)]).round(),
      'elbow', round(np.degrees(np.mean([x['armR'][1] for x in S]))), 'lean', round(np.degrees(np.mean([x['lean'] for x in S]))))
