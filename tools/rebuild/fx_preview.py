"""Lighting/effects preview for the coded look, built from the user's keyword list (27 Dec 2026), adapted to a
top-down pixel-art map so it keeps the locked style (sun upper left, flat colour bands, crisp pixels).
Passes, in order:
  1 soft directional shadows: every sprite casts its silhouette down-right (away from the sun), softened;
  2 ambient occlusion: contact darkening where sprites meet the ground;
  3 depth absorption + water caustics: shallow water lit by a Voronoi caustic net, fading with depth;
  4 planar reflection: sprites standing at the water's edge mirror into it, rippled and tinted;
  5 PBR / normal / roughness / Fresnel rim / subsurface: uses the lit sprite copies from pbr_preview.py;
  6 emissive + bloom: lamps, lanterns and lit windows glow warmly;
  7 ACES filmic tone mapping + colour grading (warm light, teal shade), then snapped back to pixel-art bands.
Usage: python3 fx_preview.py x0 y0 x1 y1 out.jpg   (world units; needs pbr_preview.py run first)"""
import os, sys, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('CODE', '1'); os.environ.setdefault('PBR', '1'); os.environ.setdefault('CODETILES', '/tmp/pbr/codetiles')
import render as R
from PIL import Image
x0, y0, x1, y1 = map(float, sys.argv[1:5]); out = sys.argv[5]
S = R.S; ox, oy = (x0 - R.X0) * S, (y0 - R.Y0) * S; W, H = int((x1 - x0) * S), int((y1 - y0) * S)
ground = np.array(R.ground().crop((ox, oy, ox + W, oy + H)).convert('RGB')).astype(np.float32)
hsv = cv2.cvtColor(ground.astype(np.uint8), cv2.COLOR_RGB2HSV)
water = ((hsv[..., 0] > 80) & (hsv[..., 0] < 115) & (hsv[..., 1] > 70)).astype(np.uint8)
dist = cv2.distanceTransform(water, cv2.DIST_L2, 5) / S          # world units from the shore
# sprites
sprites = []; cache = {}
for y, a, x, w, f, n in R.items():
    if f not in cache: cache[f] = Image.open(f).convert('RGBA')
    im = cache[f]; sw = max(1, round(w * S)); sh = max(1, round(sw * im.size[1] / im.size[0]))
    px, py = round((x - x0) * S - sw / 2), round((y - y0) * S - sh)
    if px > W or py > H or px + sw < 0 or py + sh < 0: continue
    sprites.append((px, py, np.array(im.resize((sw, sh), Image.NEAREST))))
STYLE = os.environ.get('STYLE') == '1'
if STYLE:  # dense set dressing: clutter clusters beside each building's front corners
    import re, random
    rnd = random.Random(3)
    files, slots = R.table('tortugaArtSlots.generated.ts', 'ART_SLOTS')
    ofiles, _ = R.table('artObjects.generated.ts', 'OBJ_SLOTS')
    kit = [k for k in ('barrels_0', 'barrels_1', 'crates_0', 'crates_1', 'sacks_0', 'flowerpot_0', 'flowerpot_1', 'flowerpot_2', 'potted_palm_0') if k in ofiles]
    extra = []
    for a, x, y, w in slots:
        if not (x0 - 20 < x < x1 + 20 and y0 - 5 < y < y1 + 30): continue
        for side in (-1, 1):
            for k in range(rnd.randint(1, 3)):
                extra.append((y + rnd.uniform(0.5, 2.5), x + side * (w / 2 - rnd.uniform(0.5, 3.5)), rnd.choice(kit)))
    for y, x, k in extra:
        f = os.path.join(R.ROOT, ofiles[k]); f = '/tmp/pbr/' + ofiles[k] if os.path.exists('/tmp/pbr/' + ofiles[k]) else f
        if f not in cache: cache[f] = Image.open(f).convert('RGBA')
        im = cache[f]; sw = max(1, round(4.2 * S)); sh = max(1, round(sw * im.size[1] / im.size[0]))
        px, py = round((x - x0) * S - sw / 2), round((y - y0) * S - sh)
        sprites.append((px, py, np.array(im.resize((sw, sh), Image.NEAREST)), py + sh))
    sprites = [t if len(t) == 4 else (t[0], t[1], t[2], t[1] + t[2].shape[0]) for t in sprites]
    sprites.sort(key=lambda t: t[3]); sprites = [t[:3] for t in sprites]
    # selective outlining: a dark, colour-tinted 1-art-pixel outline round every sprite (selout)
    out_sprites = []
    for px, py, a in sprites:
        al = (a[..., 3] > 0).astype(np.uint8); k = np.ones((3, 3), np.uint8)
        ring = cv2.dilate(al, k, iterations=1) - al
        b = np.zeros((a.shape[0], a.shape[1], 4), np.uint8); b[..., 3] = ring * 255
        col = cv2.GaussianBlur(a[..., :3].astype(np.float32), (0, 0), 3) * 0.5
        b[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
        a2 = np.where(al[..., None] > 0, a, b); out_sprites.append((px, py, a2))
    sprites = out_sprites
    # cluster texturing on the ground: individual cobbles on grey paths, tufts and flower specks on grass
    hsvg = cv2.cvtColor(ground.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.int32)
    cob = (hsvg[..., 1] < 45) & (hsvg[..., 2] > 90) & (water == 0)
    grass = (hsvg[..., 0] > 35) & (hsvg[..., 0] < 85) & (hsvg[..., 1] > 60) & (water == 0)
    yy0, xx0 = np.mgrid[0:H, 0:W]
    c = 9; rng0 = np.random.default_rng(11)
    jit = rng0.random((H // c + 3, W // c + 3, 2)) * c
    cy0, cx0 = yy0 // c, xx0 // c
    best = np.full((H, W), 1e9, np.float32); second = best.copy(); cid = np.zeros((H, W), np.int64)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            jy, jx = np.clip(cy0 + dy, 0, jit.shape[0] - 1), np.clip(cx0 + dx, 0, jit.shape[1] - 1)
            p = (np.stack([jx, jy], -1) * c + jit[jy, jx]); d = np.hypot(xx0 - p[..., 0], yy0 - p[..., 1])
            second = np.where(d < best, best, np.minimum(second, d)); upd = d < best
            cid = np.where(upd, jy * 10000 + jx, cid); best = np.minimum(best, d)
    mortar = (second - best) < 1.6
    tone = ((cid * 2654435761) % 7 - 3) * 5.0
    ground = np.where(cob[..., None], np.where(mortar[..., None], ground * 0.62, ground + tone[..., None]), ground)
    tuft = (rng0.random((H, W)) < 0.012) & grass; flower = (rng0.random((H, W)) < 0.0035) & grass
    ground[tuft] = ground[tuft] * 0.7
    fl_cols = np.array([[236, 90, 90], [250, 220, 90], [240, 240, 240], [200, 120, 220]], np.float32)
    ground[flower] = fl_cols[rng0.integers(0, 4, flower.sum())]
shadow = np.zeros((H, W), np.float32); ao = np.zeros((H, W), np.float32); refl = np.zeros((H, W, 4), np.float32)
for px, py, a in sprites:
    al = a[..., 3].astype(np.float32) / 255; sh_, sw_ = al.shape
    # 1 shadow: squash vertically and shear to the lower right
    M = np.float32([[1, 0.55, 0], [0, 0.45, sh_ * 0.55]]); s = cv2.warpAffine(al, M, (sw_ + sh_, sh_))
    xx, yy = px, py + 2
    X0, Y0 = max(0, xx), max(0, yy); X1, Y1 = min(W, xx + s.shape[1]), min(H, yy + s.shape[0])
    if X1 > X0 and Y1 > Y0: shadow[Y0:Y1, X0:X1] = np.maximum(shadow[Y0:Y1, X0:X1], s[Y0 - yy:Y1 - yy, X0 - xx:X1 - xx])
    # 2 AO: a soft dark pad under the sprite's foot
    cx, cy = px + sw_ // 2, py + sh_; rx, ry = max(2, int(sw_ * 0.45)), max(1, int(sw_ * 0.12))
    cv2.ellipse(ao, (cx, cy), (rx, ry), 0, 0, 360, 1.0, -1)
    # 4 reflection: flip below the foot when it stands by water
    if 0 <= cy < H and 0 <= cx < W and dist[min(H - 1, cy + 3), cx] > 0:
        fl = a[::-1].astype(np.float32); fy = cy
        Y1 = min(H, fy + sh_); X0r, X1r = max(0, px), min(W, px + sw_)
        if Y1 > fy and X1r > X0r:
            seg = fl[:Y1 - fy, X0r - px:X1r - px]
            refl[fy:Y1, X0r:X1r] = np.where(seg[..., 3:4] > 0, seg, refl[fy:Y1, X0r:X1r])
shadow = cv2.GaussianBlur(shadow, (0, 0), 4) * (1 - 0.6 * water); ao = cv2.GaussianBlur(ao, (0, 0), 3)
img = ground * (1 - 0.45 * shadow[..., None]) * (1 - 0.25 * ao[..., None])
# 3 caustics: Voronoi edge net in the shallows, fading with depth (depth absorption)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(7); pts = rng.random((900, 2)) * [W, H]
cell = 26
gx, gy = (xx // cell).astype(int), (yy // cell).astype(int)
pts = (np.stack(np.meshgrid(np.arange(W // cell + 2), np.arange(H // cell + 2)), -1) + rng.random((H // cell + 2, W // cell + 2, 2))) * cell
d1 = np.full((H, W), 1e9, np.float32); d2 = d1.copy()
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        jx, jy = np.clip(gx + dx, 0, pts.shape[1] - 1), np.clip(gy + dy, 0, pts.shape[0] - 1)
        p = pts[jy, jx]; d = np.hypot(xx - p[..., 0], yy - p[..., 1])
        d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
edge = np.clip(1 - (d2 - d1) / 3.0, 0, 1)
shallow = np.clip(1 - dist / 14, 0, 1) * water
img += (edge * shallow * 45)[..., None] * np.array([0.8, 1.0, 1.0])
img = img * (1 - 0.18 * np.clip(dist / 40, 0, 1)[..., None] * np.array([1.0, 0.6, 0.3]))   # depth absorption: reds go first
# 4 reflection composite: rippled, tinted, faded
ripple = (np.sin(yy * 0.9) * 1.5).astype(np.float32)
rr = cv2.remap(refl, xx + ripple, yy, cv2.INTER_NEAREST)
ra = rr[..., 3:4] / 255 * 0.38 * water[..., None]
img = img * (1 - ra) + rr[..., :3] * np.array([0.7, 0.85, 1.0]) * ra
# sprites on top (painter's order already sorted by foot y)
for px, py, a in sprites:
    sh_, sw_ = a.shape[:2]; X0, Y0 = max(0, px), max(0, py); X1, Y1 = min(W, px + sw_), min(H, py + sh_)
    if X1 <= X0 or Y1 <= Y0: continue
    seg = a[Y0 - py:Y1 - py, X0 - px:X1 - px].astype(np.float32); al = seg[..., 3:4] / 255
    img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - al) + seg[..., :3] * al
# 6 emissive + bloom: warm yellow pixels (lamps, lit windows) glow
h2 = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV)
emit = ((h2[..., 0] > 18) & (h2[..., 0] < 32) & (h2[..., 1] > 150) & (h2[..., 2] > 200)).astype(np.float32)
glow = cv2.GaussianBlur(emit, (0, 0), 6) * 0.9 + cv2.GaussianBlur(emit, (0, 0), 2) * 0.5
img += glow[..., None] * np.array([90, 70, 30])
# 7 ACES filmic tone map + grade (warm highlights, teal shadows), then pixel-art bands
def aces_curve(v): return (v * (2.51 * v + 0.03)) / (v * (2.43 * v + 0.59) + 0.14)
e = 0.9; x = np.clip(img / 255, 0, 1.5)
aces = np.clip(aces_curve(x * e) / aces_curve(e), 0, 1)          # normalised so designed white stays white
aces = x * 0.65 + aces * 0.35                                     # a light filmic touch, not a wash
lum = aces.mean(2, keepdims=True)
sat = 1.06; aces = lum + (aces - lum) * sat           # keep the bright island colours after the curve
graded = aces + (1 - lum) * np.array([-0.02, 0.01, 0.03]) + lum * np.array([0.03, 0.01, -0.02])
if STYLE:  # hue-shifted shading: shadows lean blue-purple, highlights lean warm gold
    l2 = graded.mean(2, keepdims=True)
    graded = graded + np.clip(0.45 - l2, 0, None) * np.array([0.02, -0.04, 0.12]) + np.clip(l2 - 0.55, 0, None) * np.array([0.10, 0.05, -0.08])
    graded = l2 + (graded - l2) * 1.12
res = np.round(np.clip(graded, 0, 1) * 255 / 6) * 6
Image.fromarray(res.astype(np.uint8)).save(out, quality=90)
print('saved', out, W, H, 'sprites', len(sprites))
