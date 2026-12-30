"""Place the painted plants (assets/painted_plants, Weave sheet 29 Dec 2026) on Tortuga in small groups where
plants naturally grow: along path edges, at house fronts and on riverbanks. Never on paths, water, cliffs or deep
jungle, never over another sprite. Reads the map rendered WITHOUT plants (/tmp/rb/full.png from render.py with
NOPLANTS=1) and the plain ground (/tmp/ground0.png). Writes src/blueprint/artPlants.generated.ts. Re-runnable."""
import os, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, binary_dilation
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
X0, Y0, S = -620, -580, 6
D = os.path.join(ROOT, 'assets/painted_plants')
W_UNITS = {}
for f in sorted(os.listdir(D)):
    if f.endswith('.png'):
        im = Image.open(os.path.join(D, f)); W_UNITS[f[:-4]] = (im.width / 18, im.height / im.width)
KIND = {'path': ['hibiscus', 'white_bush', 'round_shrub', 'round_shrub', 'hibiscus'],
        'house': ['hibiscus', 'white_bush', 'round_shrub', 'bougainvillea', 'window_box', 'flowerbed_round', 'hibiscus'],
        'water': ['fern_low', 'fern_tall', 'reeds', 'banana', 'reeds'],
        'edge': ['leafy_shrub', 'big_shrub', 'fern_tall', 'banana', 'boulder_mossy']}
rng = np.random.default_rng(29)
full = np.asarray(Image.open('/tmp/rb/full.png').convert('RGB')).astype(np.int16)
g0 = np.asarray(Image.open('/tmp/ground0.png').convert('RGB')).astype(np.int16)
r, g, b = g0[..., 0], g0[..., 1], g0[..., 2]
green = (g >= r) & (g > b + 12)
water = (b > r + 25) | ((b >= r) & (g >= r) & (r + g + b > 500))
dark = g0.sum(-1) / 3 < 62
occ = binary_dilation(np.abs(full - g0).sum(-1) > 40, iterations=4)
from scipy.ndimage import label
wet = b > r + 25
lab, nl = label(wet); sizes = np.bincount(lab.ravel()); sizes[0] = 0
inland = wet & (sizes[lab] < sizes.max() * 0.02) & (sizes[lab] > 400)          # rivers and pools, not the sea
dn = distance_transform_edt(green); dw = distance_transform_edt(~inland)
H, W = green.shape
taken = np.zeros((H // 8 + 1, W // 8 + 1), bool)
slots = []

def fits(x, y, name, overlap=0.04):
    wu, asp = W_UNITS[name]; pw = round(wu * S); ph = round(pw * asp)
    x0, y0 = x - pw // 2, y - ph
    if x0 < 0 or y0 < 0 or x0 + pw >= W: return False
    if occ[y0:y + 1, x0:x0 + pw].mean() > overlap: return False
    box = full[max(0, y0 - 12):y + 13, max(0, x0 - 12):x0 + pw + 12]
    if ((box[..., 2] > 190) & (box[..., 1] > 190)).mean() > 0.02 or (box[..., 2] > box[..., 0] + 40).mean() > 0.05: return False   # falls, foam, water
    if not green[y, x0 + pw // 4] or not green[y, x0 + 3 * pw // 4]: return False
    return True

# where a coded bush was painted out of the ground (tools/rebuild/bush_spots.json: x, foot y, area px),
# every other spot gets a painted shrub of about the same size
import json
SP = os.path.join(os.path.dirname(__file__), 'bush_spots.json')
WOOD = ['big_shrub', 'leafy_shrub', 'fern_tall', 'fern_low', 'banana', 'leafy_shrub', 'big_shrub', 'fern_tall', 'boulder_mossy']
for i, sp in enumerate(json.load(open(SP)) if os.path.exists(SP) else []):
    bx, by, area = sp[:3]; inwood = len(sp) > 3 and sp[3] == 1
    if inwood: name = WOOD[int(rng.integers(len(WOOD)))]
    else:
        if i % 2: continue
        name = 'big_shrub' if area > 2500 else ('leafy_shrub' if area > 1200 else str(rng.choice(['round_shrub', 'hibiscus', 'white_bush', 'fern_tall'])))
    gx, gy = int((bx - X0) * S), int((by - Y0) * S)
    if 0 <= gx < W and 0 <= gy < H and fits(gx, gy, name, 0.45 if inwood else 0.04):
        wu, asp = W_UNITS[name]; pw = round(wu * S); ph = round(pw * asp)
        occ[gy - ph // 2:gy + 1, gx - pw // 3:gx + pw // 3] = True   # only the plant's lower middle: woods may overlap
        slots.append((f'pp_{name}', bx, by, round(wu, 2)))

ys, xs = np.nonzero(green & ~occ & (dn >= 3))
for i in rng.permutation(len(xs)):
    x, y = int(xs[i]), int(ys[i])
    if dark[max(0, y - 24):y + 12, max(0, x - 24):x + 24].mean() > 0.12: continue
    if dw[y, x] < 30 and dw[y, x] > 4: kind = 'water'
    elif dn[y, x] < 10:
        near = occ[max(0, y - 40):y + 10, max(0, x - 30):x + 30].mean() > 0.25
        kind = 'house' if near else ('path' if rng.random() < 0.25 else None)
    elif dn[y, x] < 18 and rng.random() < 0.04: kind = 'edge'
    else: kind = None
    if kind is None: continue
    cy, cx = y // 8, x // 8
    if taken[max(0, cy - 8):cy + 9, max(0, cx - 8):cx + 9].any(): continue   # groups at least ~10 units apart
    group = [(x, y)] + [(x + int(rng.integers(-15, 16)), y + int(rng.integers(-6, 7))) for _ in range(int(rng.integers(1, 3)))]
    placed = 0
    for gx, gy in group:
        if not (0 <= gx < W and 0 <= gy < H) or not green[gy, gx] or dn[gy, gx] < 3: continue
        name = KIND[kind][int(rng.integers(len(KIND[kind])))]
        if not fits(gx, gy, name): continue
        wu, asp = W_UNITS[name]; pw = round(wu * S); ph = round(pw * asp)
        occ[gy - ph:gy + 1, gx - pw // 2:gx - pw // 2 + pw] = True
        slots.append((f'pp_{name}', round(gx / S + X0, 1), round(gy / S + Y0, 1), round(wu, 2))); placed += 1
    if placed: taken[cy, cx] = True

slots.sort(key=lambda s: s[2])
out = ['// GENERATED by tools/rebuild/place_plants.py — painted plants and rocks (Weave sheet, 29 Dec 2026) in small',
       '// groups at path edges, house fronts and riverbanks. Re-run the script to re-place them.',
       "import type { ImageSourcePropType } from 'react-native';",
       'export const PLANT_ASSETS: Record<string, { src: ImageSourcePropType; aspect: number }> = {']
for n, (wu, asp) in W_UNITS.items():
    out.append(f"  pp_{n}: {{ src: require('../../assets/painted_plants/{n}.png'), aspect: {asp:.3f} }},")
out.append('};')
out.append('export const PLANT_SLOTS: [string, number, number, number][] = [' + ', '.join(f"['{a}', {x}, {y}, {w}]" for a, x, y, w in slots) + '];')
open(os.path.join(ROOT, 'src/blueprint/artPlants.generated.ts'), 'w').write('\n'.join(out) + '\n')
from collections import Counter
print(len(slots), Counter(a for a, *_ in slots).most_common())
