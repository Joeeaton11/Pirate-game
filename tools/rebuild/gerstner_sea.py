"""Gerstner waves on the coded sea (27 Dec 2026, user keyword: "Gerstner waves").
Works at the art-pixel grid (6 px per world unit), so the result stays crisp pixel art: a sum of Gerstner
(trochoidal) waves gives each sea pixel a height; peaks are lit, troughs darkened, sharp crests turn to foam,
and waves steepen and break in white lines as the water shallows towards the coast. Output: the coded ground
tiles with the new sea, written to /tmp/codetiles_gerstner/ (the source tiles are untouched).
Usage: python3 gerstner_sea.py [time_seconds]   (time animates the waves; 0 for a still)"""
import sys, os, math, numpy as np, cv2
SRC, DST = '/tmp/codetiles', '/tmp/codetiles_gerstner'
os.makedirs(DST, exist_ok=True)
T = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
TW, TH, N = 1860, 1680, 4
full = np.zeros((TH * N, TW * N, 3), np.uint8)
for r in range(N):
    for c in range(N):
        full[r*TH:(r+1)*TH, c*TW:(c+1)*TW] = cv2.cvtColor(cv2.imread(f'{SRC}/tile_{r}_{c}.png'), cv2.COLOR_BGR2RGB)
g = cv2.resize(full, (TW*N//6, TH*N//6), interpolation=cv2.INTER_NEAREST)   # one value per art pixel
hsv = cv2.cvtColor(g, cv2.COLOR_RGB2HSV)
water = ((hsv[..., 0] > 80) & (hsv[..., 0] < 115) & (hsv[..., 1] > 70) & (hsv[..., 2] > 100)).astype(np.uint8)  # dark submerged rocks stay
water = cv2.morphologyEx(water, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(1 - water, connectivity=4)
small = np.isin(lab, np.nonzero(stats[:, cv2.CC_STAT_AREA] < 40)[0])          # specks and submerged rocks: no surf ring
dist = cv2.distanceTransform((water | small).astype(np.uint8), cv2.DIST_L2, 5)  # art px to the real shore
H, W = water.shape
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
# (direction degrees, wavelength art px, amplitude, steepness Q, speed)
WAVES = [(210, 120, 1.0, 0.9, 1.0), (222, 70, 0.55, 0.8, 1.3), (195, 44, 0.3, 0.6, 1.7), (240, 26, 0.15, 0.5, 2.2)]  # one swell direction, so crests read as lines
px, py = x.copy(), y.copy()
for _ in range(2):  # invert the Gerstner horizontal displacement (fixed point) so crests pinch
    dx = np.zeros_like(x); dy = np.zeros_like(y)
    for d, L, A, Q, s in WAVES:
        k = 2 * math.pi / L; a = math.radians(d); ux, uy = math.cos(a), math.sin(a)
        th = k * (ux * px + uy * py) - s * T * 2
        dx += Q / k * ux * np.cos(th) * A * 0.35; dy += Q / k * uy * np.cos(th) * A * 0.35
    px, py = x - dx, y - dy
h = np.zeros_like(x)
for d, L, A, Q, s in WAVES:
    k = 2 * math.pi / L; a = math.radians(d)
    h += A * np.sin(k * (math.cos(a) * px + math.sin(a) * py) - s * T * 2)
h /= sum(w[2] for w in WAVES)
shore = np.clip(1 - dist / 40, 0, 1)                    # 0 out at sea, 1 at the waterline
h2 = h * (1 + 1.2 * shore)                               # waves steepen in the shallows
base = g.astype(np.float32)
# depth palette (deep blue out at sea to turquoise in the shallows), then Gerstner light bands on top
depth = np.clip(dist / 70, 0, 1)[..., None]
deep, shallow = np.array([22, 98, 158], np.float32), np.array([70, 196, 206], np.float32)
sea = shallow * (1 - depth) + deep * depth
band = np.clip(h2, -1.4, 1.4)[..., None]
sea = sea * (1 + 0.24 * band) + 16 * np.clip(band, 0, None)
sea = np.round(sea / 10) * 10                         # a few flat pixel-art bands
crest = (h2 > 0.92) & (h2 < 1.08 + 0.25 * shore)      # thin foam lines on the crests
breaker = (dist >= 1) & (dist <= 3 + 3 * (h > 0.3)) # white surf line hugging the coast
sea[crest] = (196, 232, 240)
sea[breaker | (dist == 1)] = (236, 248, 250)
out = np.where(water[..., None] > 0, np.clip(sea, 0, 255), base).astype(np.uint8)
big = cv2.resize(out, (TW*N, TH*N), interpolation=cv2.INTER_NEAREST)
keep = cv2.resize(water, (TW*N, TH*N), interpolation=cv2.INTER_NEAREST)[..., None] > 0
big = np.where(keep, big, full)
for r in range(N):
    for c in range(N):
        cv2.imwrite(f'{DST}/tile_{r}_{c}.png', cv2.cvtColor(big[r*TH:(r+1)*TH, c*TW:(c+1)*TW], cv2.COLOR_RGB2BGR))
print('sea pixels', int(water.sum()))
