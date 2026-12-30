"""Paint the coded bushes, clumps, coconuts, mushrooms, flowers and stray bits out of Tortuga's ground
(plan_tiles/tile_r_c.jpg) so plants can sit on top as painted sprites. Keeps grass, paths, cobbles, sand, fields,
water and rocks. Small clutter is filled with nearby grass; the woods (all clutter, no grass) get a forest-floor
grass made from meadow blocks, a little darker. Writes the tiles in place and tools/rebuild/bush_spots.json (where
clutter stood: x, foot y, area px, wood 0/1) for place_plants.py. Run on the pre-clean tiles (git), then bake_fx.py."""
import os, sys, json, numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(__file__); sys.path.insert(0, os.path.join(HERE, 'groundclean'))
from clutter import clutter, grass_mask
from tidy import specks, flatten
D = os.path.join(HERE, '..', '..', 'assets/sprites/tortuga_town/plan_tiles/')
TW, TH, S, X0, Y0, B = 1860, 1680, 6, -620, -580, 32
TOUCH = os.environ.get('TOUCHUP') == '1'   # second pass on cleaned tiles: no woods, no spots
full = np.zeros((TH * 4, TW * 4, 3), np.uint8)
for r in range(4):
    for c in range(4): full[r * TH:(r + 1) * TH, c * TW:(c + 1) * TW] = np.array(Image.open(f'{D}tile_{r}_{c}.jpg').convert('RGB'))
H, W = full.shape[:2]
hsv = cv2.cvtColor(full, cv2.COLOR_RGB2HSV)
rocky = cv2.blur(((hsv[..., 1] < 60) & (hsv[..., 2] < 110)).astype(np.float32), (41, 41)) > 0.35
gm = np.zeros((H, W), np.uint8); mask = np.zeros((H, W), np.uint8)
C, M = 1100, 160
for y in range(0, H, C):                       # pass 1: masks
    for x in range(0, W, C):
        ya, yb, xa, xb = max(0, y - M), min(H, y + C + M), max(0, x - M), min(W, x + C + M)
        p = full[ya:yb, xa:xb]
        m = clutter(p) | specks(p); g = grass_mask(p)
        iy, ix = y - ya, x - xa; h_, w_ = min(C, H - y), min(C, W - x)
        mask[y:y + h_, x:x + w_] = m[iy:iy + h_, ix:ix + w_]; gm[y:y + h_, x:x + w_] = g[iy:iy + h_, ix:ix + w_]
# the woods: where little clean grass is left, everything that is not path, sand, water, rock or field goes
clean = gm & (1 - mask)
wood = (cv2.blur(clean.astype(np.float32), (121, 121)) < 0.30) & (cv2.blur(gm.astype(np.float32) + mask, (121, 121)) > 0.75)
ng = (1 - gm) & (1 - mask)                    # big non-grass (paths etc.) that the clutter pass kept
n, lab, st, _ = cv2.connectedComponentsWithStats(ng.astype(np.uint8), 8)
big = np.zeros(n, bool); big[1:] = st[1:, 4] >= 30000; bigng = big[lab]
if TOUCH: wood[:] = False
mask = (mask | (wood & ~bigng)).astype(np.uint8)
mask[rocky] = 0
# never paint over water, pale sand and paths, or cobbles
rr, gg, bb = [full[..., i].astype(np.int16) for i in range(3)]
Vv = full.max(2).astype(np.int16); Ss = (Vv - full.min(2)).astype(np.int16)
water = (bb > rr + 20) & (bb > gg - 40)
sand = (rr > gg) & (gg > bb) & (Vv > 150)
cobble = (Ss < 35) & (Vv > 110)
prot = cv2.morphologyEx((water | sand | cobble).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
n_, l_, s_, _ = cv2.connectedComponentsWithStats(prot, 8)
keep_ = np.zeros(n_, bool); keep_[1:] = s_[1:, 4] >= 150      # whole patches of water / sand / cobble only
mask[cv2.dilate(keep_[l_].astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 0
# rivers, pools, falls and cliffs carry the locked layout: leave a band around them untouched
darkrock = ((Vv < 80) & ~((gg > rr + 6) & (gg > bb + 6))).astype(np.uint8)
darkrock = cv2.morphologyEx(darkrock, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
n_, l_, s_, _ = cv2.connectedComponentsWithStats(darkrock, 8)
k_ = np.zeros(n_, bool); k_[1:] = s_[1:, 4] >= 400
inland = water.astype(np.uint8); n_, l2, s2, _ = cv2.connectedComponentsWithStats(inland, 8)
k2 = np.zeros(n_, bool); k2[1:] = s2[1:, 4] >= 300
band = cv2.dilate(k2[l2].astype(np.uint8), np.ones((61, 61), np.uint8)) | cv2.dilate(k_[l_].astype(np.uint8), np.ones((41, 41), np.uint8))
mask[band > 0] = 0
# plan roads and streets: the trails through the woods are part of the locked layout
import re
bp = open(os.path.join(HERE, '..', '..', 'src/blueprint/tortugaBlueprint.generated.ts')).read() if os.path.exists(os.path.join(HERE, '..', '..', 'src/blueprint/tortugaBlueprint.generated.ts')) else ''
roadm = np.zeros((H, W), np.uint8)
for m_ in re.finditer(r"\{ name: [^,]+, kind: '(\w+)', w: ([\d.]+), pts: (\[\[.*?\]\]) \}", bp):
    w_ = float(m_.group(2)); pts = np.array(json.loads(m_.group(3)), np.float32)
    pp = ((pts - [X0, Y0]) * S).astype(np.int32)
    cv2.polylines(roadm, [pp], False, 1, max(3, int((w_ + 2.5) * S)))
mask[roadm > 0] = 0
print('roads protected', int(roadm.sum() / 36))
del rr, gg, bb, Vv, Ss
# grass block pool from the meadows
ok = (gm & (1 - cv2.dilate(mask, np.ones((9, 9), np.uint8)))).astype(np.uint8)
integ = cv2.integral(ok); rng = np.random.default_rng(7)
ys = rng.integers(0, H - B, 60000); xs = rng.integers(0, W - B, 60000)
good = (integ[ys + B, xs + B] - integ[ys, xs + B] - integ[ys + B, xs] + integ[ys, xs]) >= B * B * 0.98
pool = np.stack([xs[good], ys[good]], 1)[:4000]
pm = np.array([full[y:y + B, x:x + B].reshape(-1, 3).mean(0) for x, y in pool])
gmean = np.median(pm, 0); print('pool', len(pool), gmean)
# target colour: the local clean grass (worked out at 1/8 size), else a darker forest floor
del hsv
sm = lambda a: cv2.GaussianBlur(cv2.resize(a, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 5)
w8 = sm(ok.astype(np.float32))
t8 = np.dstack([sm(full[..., c].astype(np.float32) * ok) for c in range(3)]) / np.maximum(w8, 1e-3)[..., None]
t8 = np.where(w8[..., None] > 0.08, t8, gmean * np.array([0.82, 0.86, 0.80])).astype(np.float32)
win = np.outer(np.hanning(B + 2)[1:-1], np.hanning(B + 2)[1:-1]).astype(np.float32)[..., None]
need = cv2.dilate(mask, np.ones((B // 2, B // 2), np.uint8))
out = full.copy(); step = 12
for cy in range(0, H, C):                     # pass 2: soft block fill, a chunk at a time
    for cx in range(0, W, C):
        ch0, cw0 = min(C, H - cy), min(C, W - cx)
        if not need[cy:cy + ch0, cx:cx + cw0].any(): continue
        oy0, ox0 = cy, cx
        cy, cx = max(0, cy - B), max(0, cx - B); ch, cw = min(H, oy0 + ch0 + B) - cy, min(W, ox0 + cw0 + B) - cx
        acc = np.zeros((ch, cw, 3), np.float32); wacc = np.zeros((ch, cw, 1), np.float32)
        for y in range(cy - B // 2, cy + ch, step):
            for x in range(cx - B // 2, cx + cw, step):
                ya, yb, xa, xb = max(cy, y), min(cy + ch, y + B), max(cx, x), min(cx + cw, x + B)
                if ya >= yb or xa >= xb or not need[ya:yb, xa:xb].any(): continue
                t = t8[min(H // 8 - 1, (ya + yb) // 16), min(W // 8 - 1, (xa + xb) // 16)]
                near = np.nonzero((np.abs(pool[:, 0] - x) < 500) & (np.abs(pool[:, 1] - y) < 500))[0]
                cand = near if len(near) >= 12 else np.arange(len(pool))
                cand = rng.choice(cand, min(30, len(cand)), replace=False)
                order = np.argsort(np.abs(pm[cand] - t).sum(1)); j = cand[order[rng.integers(0, min(6, len(order)))]]; sx, sy = pool[j]
                src = full[sy:sy + B, sx:sx + B].astype(np.float32) + (t - pm[j])
                oy, ox = ya - y, xa - x
                acc[ya - cy:yb - cy, xa - cx:xb - cx] += src[oy:oy + yb - ya, ox:ox + xb - xa] * win[oy:oy + yb - ya, ox:ox + xb - xa]
                wacc[ya - cy:yb - cy, xa - cx:xb - cx] += win[oy:oy + yb - ya, ox:ox + xb - xa]
        f = full[cy:cy + ch, cx:cx + cw].astype(np.float32)
        filled = np.where(wacc > 1e-4, acc / np.maximum(wacc, 1e-4), f)
        a = np.clip(cv2.GaussianBlur(mask[cy:cy + ch, cx:cx + cw].astype(np.float32), (0, 0), 1.5) * 1.6, 0, 1)[..., None]
        res = np.clip(filled * a + f * (1 - a), 0, 255).astype(np.uint8)
        out[oy0:oy0 + ch0, ox0:ox0 + cw0] = res[oy0 - cy:oy0 - cy + ch0, ox0 - cx:ox0 - cx + cw0]
        cy, cx = oy0, ox0
Lg = float(np.median(out[::4, ::4].astype(np.float32).mean(2)[gm[::4, ::4] > 0]))
for y in range(0, H, C):                       # pass 3: even out blotches in the grass
    for x in range(0, W, C):
        ya, yb, xa, xb = max(0, y - M), min(H, y + C + M), max(0, x - M), min(W, x + C + M)
        o = flatten(out[ya:yb, xa:xb], Lg); iy, ix = y - ya, x - xa; h_, w_ = min(C, H - y), min(C, W - x)
        out[y:y + h_, x:x + w_] = o[iy:iy + h_, ix:ix + w_]
for r in range(4):
    for c in range(4): Image.fromarray(out[r * TH:(r + 1) * TH, c * TW:(c + 1) * TW]).save(f'{D}tile_{r}_{c}.jpg', quality=92)
# where clutter stood (for putting painted plants back); in the woods, a grid of spots
spots = []
n, lab, st, cen = cv2.connectedComponentsWithStats((mask & (~wood)).astype(np.uint8), 8)
for i in range(1, n):
    bx, by, bw, bh, ar = st[i]
    if ar > 500: spots.append([round(cen[i][0] / S + X0, 1), round((by + bh) / S + Y0, 1), int(ar), 0])
wm = (wood & (mask > 0)); wy, wx = np.nonzero(wm[::30, ::30])
for yy, xx in zip(wy * 30, wx * 30):
    spots.append([round((xx + rng.uniform(-12, 12)) / S + X0, 1), round((yy + rng.uniform(-12, 12)) / S + Y0, 1), 900, 1])
if not TOUCH: json.dump(spots, open(os.path.join(HERE, 'bush_spots.json'), 'w'))
print(len(spots), 'spots', int(wood.sum() / 36), 'wood units²')
