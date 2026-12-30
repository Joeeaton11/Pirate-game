"""Bake the agreed effects into the painted ground tiles (27 Dec 2026, user approved: keep shadows, contact
shadows and the water effects with the painted art; no colour grade). Because the map is static, the effects are
baked into the ground once, so they cost nothing in the game:
  soft directional shadows (sun upper left), contact shadows (AO), shallow-water caustics with depth absorption,
  and faint reflections of things standing at the water's edge.
Reads plan_tiles/tile_r_c.jpg (the clean painted ground) and writes plan_tiles/fx/tile_r_c.jpg."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
os.environ['CODE'] = '0'; os.environ['PBR'] = '0'
os.environ['NOPLANTS'] = '1'; os.environ['NOFENCES'] = '1'   # small plants and fences are re-placed often: no baked shadows for them
import render as R
from PIL import Image
ROOT = R.ROOT; S = R.S; TW, TH = 1860, 1680; M = 360   # margin in px (60 units) so shadows cross tile edges
SRC = os.path.join(ROOT, 'assets/sprites/tortuga_town/plan_tiles'); DST = os.path.join(SRC, 'fx'); os.makedirs(DST, exist_ok=True)
full = np.zeros((TH * 4 + 2 * M, TW * 4 + 2 * M, 3), np.uint8)
for r in range(4):
    for c in range(4):
        full[M + r * TH:M + (r + 1) * TH, M + c * TW:M + (c + 1) * TW] = np.array(Image.open(f'{SRC}/tile_{r}_{c}.jpg').convert('RGB'))
cache = {}; items = R.items()
def sprite(f, w):
    if f not in cache: cache[f] = Image.open(f).convert('RGBA')
    im = cache[f]; sw = max(1, round(w * S)); sh = max(1, round(sw * im.size[1] / im.size[0]))
    return np.array(im.resize((sw, sh), Image.NEAREST))
for r in range(4):
    for c in range(4):
        X0, Y0 = c * TW, r * TH                      # tile origin in map px
        g = full[Y0:Y0 + TH + 2 * M, X0:X0 + TW + 2 * M].astype(np.float32); H, W = g.shape[:2]
        hsv = cv2.cvtColor(g.astype(np.uint8), cv2.COLOR_RGB2HSV)
        water = ((hsv[..., 0] > 80) & (hsv[..., 0] < 115) & (hsv[..., 1] > 70)).astype(np.uint8)
        dist = cv2.distanceTransform(water, cv2.DIST_L2, 5) / S
        shadow = np.zeros((H, W), np.float32); ao = np.zeros((H, W), np.float32); refl = np.zeros((H, W, 4), np.float32)
        for y, a, x, w, f, n in items:
            px0 = (x - R.X0) * S - X0 + M; py0 = (y - R.Y0) * S - Y0 + M
            if not (-400 < px0 < W + 100 and -100 < py0 < H + 400): continue
            sp = sprite(f, w); sh_, sw_ = sp.shape[:2]; px, py = round(px0 - sw_ / 2), round(py0 - sh_)
            al = sp[..., 3].astype(np.float32) / 255
            Mx = np.float32([[1, 0.55, 0], [0, 0.45, sh_ * 0.55]]); s = cv2.warpAffine(al, Mx, (sw_ + sh_, sh_))
            xx, yy = px, py + 2; a0, b0 = max(0, xx), max(0, yy); a1, b1 = min(W, xx + s.shape[1]), min(H, yy + s.shape[0])
            if a1 > a0 and b1 > b0: shadow[b0:b1, a0:a1] = np.maximum(shadow[b0:b1, a0:a1], s[b0 - yy:b1 - yy, a0 - xx:a1 - xx])
            cx, cy = px + sw_ // 2, py + sh_
            cv2.ellipse(ao, (cx, cy), (max(2, int(sw_ * 0.45)), max(1, int(sw_ * 0.12))), 0, 0, 360, 1.0, -1)
            if 0 <= cy < H - 3 and 0 <= cx < W and dist[cy + 3, cx] > 0:
                fl = sp[::-1].astype(np.float32); y1 = min(H, cy + sh_); c0, c1 = max(0, px), min(W, px + sw_)
                if y1 > cy and c1 > c0:
                    seg = fl[:y1 - cy, c0 - px:c1 - px]; refl[cy:y1, c0:c1] = np.where(seg[..., 3:4] > 0, seg, refl[cy:y1, c0:c1])
        shadow = cv2.GaussianBlur(shadow, (0, 0), 4) * (1 - 0.6 * water); ao = cv2.GaussianBlur(ao, (0, 0), 3)
        img = g * (1 - 0.45 * shadow[..., None]) * (1 - 0.25 * ao[..., None])
        # caustics: Voronoi edge net in the shallows (fixed seed per map position, so tiles join up)
        yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); cell = 26
        gx, gy = ((xx_ + X0) // cell).astype(int), ((yy_ + Y0) // cell).astype(int)
        def jit(ix, iy, k):
            h = (ix * 374761393 + iy * 668265263 + k * 1442695041) & 0xffffffff
            h = (h ^ (h >> 13)) * 1274126177 & 0xffffffff
            return (h & 0xffff) / 65535.0
        d1 = np.full((H, W), 1e9, np.float32); d2 = d1.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ix, iy = gx + dx, gy + dy
                px_ = (ix + jit(ix, iy, 1)) * cell - X0; py_ = (iy + jit(ix, iy, 2)) * cell - Y0
                d = np.hypot(xx_ - px_, yy_ - py_); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
        edge = np.clip(1 - (d2 - d1) / 3.0, 0, 1); shallow = np.clip(1 - dist / 14, 0, 1) * water
        img += (edge * shallow * 40)[..., None] * np.array([0.8, 1.0, 1.0])
        img = img * (1 - 0.15 * np.clip(dist / 40, 0, 1)[..., None] * np.array([1.0, 0.6, 0.3]))
        ripple = (np.sin(yy_ * 0.9) * 1.5).astype(np.float32)
        rr = cv2.remap(refl, xx_ + ripple, yy_, cv2.INTER_NEAREST); ra = rr[..., 3:4] / 255 * 0.32 * water[..., None]
        img = img * (1 - ra) + rr[..., :3] * np.array([0.7, 0.85, 1.0]) * ra
        out = np.clip(img[M:M + TH, M:M + TW], 0, 255).astype(np.uint8)
        Image.fromarray(out).save(f'{DST}/tile_{r}_{c}.jpg', quality=90)
        print('baked', r, c, flush=True)
