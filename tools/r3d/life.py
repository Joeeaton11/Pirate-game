"""Life preview: animate the terrain test with drifting cloud shadows, butterflies, birds, falling leaves and
twinkling water glints. These are the effects the game would run live; here they are baked into a GIF.
Usage: python3 life.py in.png out.gif"""
import math, sys
import numpy as np
from PIL import Image

src = np.array(Image.open(sys.argv[1]).convert('RGB'), np.float32)
H, W = src.shape[:2]
rng = np.random.default_rng(3)
N = 28


def vnoise(x, y, seed):
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - ix, y - iy
    def hh(a, b):
        h = (a * 374761393 + b * 668265263 + seed * 2246822519) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
        return ((h ^ (h >> 16)) & 0xffff) / 65535.0
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a, b, c, d = hh(ix, iy), hh(ix + 1, iy), hh(ix, iy + 1), hh(ix + 1, iy + 1)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
# water: the blue pixels
water = (src[..., 2] > src[..., 0] + 40) & (src[..., 2] > 110)
wy, wx = np.nonzero(water)
# actors
flies = [dict(x=rng.uniform(40, W - 40), y=rng.uniform(40, H - 40), c=[(250, 230, 90), (250, 250, 250), (240, 130, 60), (150, 170, 250)][i % 4], ph=rng.uniform(0, 6)) for i in range(9)]
birds = [dict(x=-40 - 60 * i, y=rng.uniform(60, H - 120), v=rng.uniform(9, 13)) for i in range(3)]
leaves = [dict(x=rng.uniform(0, W), y=rng.uniform(0, H), ph=rng.uniform(0, 6)) for _ in range(14)]
frames = []
for f in range(N):
    t = f / N
    img = src.copy()
    # drifting cloud shadows: big soft noise blobs sliding across, cool tinted
    n = vnoise(XX / 160 + t * 1.6, YY / 160 + t * 0.6, 7) * 0.65 + vnoise(XX / 70 + t * 1.6, YY / 70 + t * 0.6, 8) * 0.35
    cloud = np.clip((n - 0.55) / 0.12, 0, 1)
    img *= (1 - 0.28 * cloud)[..., None]; img[..., 2] += 10 * cloud
    # water glints twinkle
    k = rng.random(len(wy)) > 0.992
    img[wy[k], wx[k]] = (255, 255, 245)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        yy, xx = np.clip(wy[k] + dy, 0, H - 1), np.clip(wx[k] + dx, 0, W - 1); img[yy, xx] = img[yy, xx] * 0.4 + np.array([210, 240, 240]) * 0.6
    # falling leaves
    for L in leaves:
        x = int(L['x'] + 6 * math.sin(L['ph'] + t * 12)) % W; y = int(L['y'] + t * 60) % H
        img[y, x] = (210, 140, 50); img[min(H - 1, y + 1), x] = (160, 95, 35)
    # butterflies: flutter along little loops, wings open/closed
    for b in flies:
        x = int(b['x'] + 22 * math.sin(b['ph'] + t * 2 * math.pi) + 8 * math.sin(b['ph'] * 3 + t * 6 * math.pi))
        y = int(b['y'] + 14 * math.cos(b['ph'] + t * 2 * math.pi) + 4 * math.sin(t * 10 * math.pi))
        if not (2 <= x < W - 3 and 2 <= y < H - 2): continue
        open_ = (f + int(b['ph'] * 3)) % 2 == 0
        c = np.array(b['c'])
        img[y, x] = (40, 30, 30)
        if open_: img[y - 1, x - 1] = c; img[y - 1, x + 1] = c; img[y, x - 1] = c * 0.8; img[y, x + 1] = c * 0.8
        else: img[y - 1, x] = c
    # birds: little V shapes crossing, flapping, with a soft ground shadow offset down-right
    for B in birds:
        x = int((B['x'] + B['v'] * f) % (W + 120)) - 60; y = int(B['y'] - 0.5 * f)
        up = f % 4 < 2
        pts = [(0, 0), (-1, -1), (-2, -1 if up else 0), (-3, -2 if up else 1), (1, -1), (2, -1 if up else 0), (3, -2 if up else 1)]
        for dx, dy in pts:
            sx, sy = x + dx + 14, y + dy + 22
            if 0 <= sx < W and 0 <= sy < H: img[sy, sx] *= 0.7
        for dx, dy in pts:
            if 0 <= x + dx < W and 0 <= y + dy < H: img[y + dy, x + dx] = (35, 30, 40)
    frames.append(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)))
pal = frames[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
out = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in frames]
out[0].save(sys.argv[2], save_all=True, append_images=out[1:], duration=110, loop=0, optimize=False)
print(sys.argv[2], len(out))
