"""Rebuild (13 Dec 2026): new Weave town houses. 8 redrawn house types (raw 2K images in
assets/art_painted/weave_tests/); every town_N plot gets the type whose shape is closest to its old sprite,
snapped to the plot's own width at the locked 6 px/unit (stored 3x), with a roof/wall colour variant
chosen per plot for variety. Writes assets/sprites/plan_art/v2/town/town_N.png and repoints ART_ASSETS."""
import os, re, sys, subprocess, hashlib, colorsys
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
T = os.path.join(ROOT, 'assets/art_painted/weave_tests/')
TYPES = {9: 'town_house_test_2026-12-13.png'}
for n in (63, 37, 3, 29, 8, 16, 95): TYPES[n] = f'town_house_from_town_{n}_2026-12-13.png'
F = os.path.join(ROOT, 'src/blueprint/tortugaArtSlots.generated.ts')
OUT = os.path.join(ROOT, 'assets/sprites/plan_art/v2/town'); os.makedirs(OUT, exist_ok=True)
SNAP = os.path.join(os.path.dirname(__file__), 'key_snap.py')
ROOFS = [None, (-8, 0.9, 0.85), (12, 0.8, 1.0), (200, 0.35, 0.8), (150, 0.4, 0.8)]  # hue shift (deg) or absolute hue>100, sat x, val x
WALLS = [None, None, (40, 1.5, 0.98), (5, 1.3, 1.0), (0, 0.0, 1.03)]  # mostly cream, per the locked style
def aspect_of(p): im = Image.open(p); b = im.getbbox(); return (b[3] - b[1]) / (b[2] - b[0])
def recolour(im, roof, wall):
    a = np.asarray(im.convert('RGBA')).astype(np.float32) / 255
    rgb = a[..., :3]; mx = rgb.max(2); mn = rgb.min(2); s = (mx - mn) / (mx + 1e-6)
    h = np.vectorize(lambda r, g, b: colorsys.rgb_to_hsv(r, g, b)[0] * 360)(rgb[..., 0], rgb[..., 1], rgb[..., 2])
    roofm = ((h < 22) | (h > 345)) & (s > 0.4) & (mx > 0.25)
    wallm = (h >= 25) & (h <= 60) & (s < 0.35) & (mx > 0.72)
    out = rgb.copy()
    for m, t in ((roofm, roof), (wallm, wall)):
        if t is None: continue
        ys, xs = np.nonzero(m)
        for y, x in zip(ys, xs):
            hh, ss, vv = colorsys.rgb_to_hsv(*rgb[y, x])
            hh = (t[0] / 360) if t[0] > 100 else (hh + t[0] / 360) % 1
            if t[0] <= 100 and m is wallm and t[0] > 20: hh = t[0] / 360
            out[y, x] = colorsys.hsv_to_rgb(hh, min(1, ss * t[1]), min(1, vv * t[2]))
    return Image.fromarray((np.dstack([out, a[..., 3]]) * 255).astype(np.uint8), 'RGBA')
src = open(F).read()
paths = {m.group(1): m.group(2) for m in re.finditer(r"^  (town_\d+): \{ src: require\('\.\./\.\./([^']+)'\)", src, re.M)}
widths = {a: float(w) for a, w in re.findall(r"\['(town_\d+)', [-\d.]+, [-\d.]+, ([\d.]+)\]", src)}
orig = {a: os.path.join(ROOT, 'assets/sprites/plan_art', a + '.png') for a in paths}
type_asp = {n: aspect_of(os.path.join(ROOT, 'assets/sprites/plan_art', f'town_{n}.png')) for n in TYPES}
tmp = '/tmp/town_snap'; os.makedirs(tmp, exist_ok=True)
for a in sorted(paths, key=lambda k: int(k.split('_')[1])):
    asp = aspect_of(orig[a]); w = widths[a]
    t = min(TYPES, key=lambda n: abs(np.log(type_asp[n] / asp)))
    raw = os.path.join(tmp, f'{a}.png')
    subprocess.run([sys.executable, SNAP, T + TYPES[t], raw, str(w)], check=True, capture_output=True)
    hsh = int(hashlib.md5(a.encode()).hexdigest(), 16)
    im = recolour(Image.open(raw), ROOFS[hsh % len(ROOFS)], WALLS[(hsh // 7) % len(WALLS)])
    dst = f'assets/sprites/plan_art/v2/town/{a}.png'; im.save(os.path.join(ROOT, dst))
    ar = round(im.size[1] / im.size[0], 3)
    src = re.sub(rf"^  {a}: \{{ src: require\('[^']+'\), aspect: [\d.]+ \}}", f"  {a}: {{ src: require('../../{dst}'), aspect: {ar} }}", src, flags=re.M)
open(F, 'w').write(src)
print('town houses done', len(paths))
