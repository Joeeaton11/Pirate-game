"""Trees on Tortuga: find where each tree sprite's trunk actually meets the ground (the painted sprites have
empty space under the trunk), move any tree whose trunk base stands on a road, street or square just off it
(crowns may still overhang), and write the trunk positions the game uses for trunk-only collision and for
drawing Scally behind or in front of each tree.

Writes src/blueprint/artFeet.generated.ts and updates the tree slots in src/blueprint/artObjects.generated.ts.
Usage: python3 tools/rebuild/tree_feet.py [--dry]"""
import json, math, os, re, sys
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OBJ = os.path.join(ROOT, 'src/blueprint/artObjects.generated.ts')
BP = os.path.join(ROOT, 'src/blueprint/tortugaBlueprint.generated.ts')
TREE_RE = re.compile(r'^(tree|palm|jungle|mangrove|dead_tree|stump)_\d+$')

src = open(OBJ).read()
bp = open(BP).read()

# ---- trunk foot of every tree-like asset, measured from the picture
assets = dict(re.findall(r"^  ([a-z_0-9]+): \{ src: require\('\.\./\.\./([^']+)'\), aspect: ([\d.]+)", src, re.M) and
              [(a, (p, float(asp))) for a, p, asp in re.findall(r"^  ([a-z_0-9]+): \{ src: require\('\.\./\.\./([^']+)'\), aspect: ([\d.]+)", src, re.M)])
FEET = {}
for a, (p, asp) in assets.items():
    if not TREE_RE.match(a): continue
    al = np.array(Image.open(os.path.join(ROOT, p)).convert('RGBA'))[..., 3] > 128
    H, W = al.shape
    rows = np.nonzero(al.sum(1) >= 3)[0]
    br = rows.max()
    band = al[max(0, br - 8):br + 1]
    xs = np.nonzero(band.any(0))[0]
    FEET[a] = (round(float((H - 1 - br) / H), 4), round(float((xs.min() + xs.max()) / 2 / W), 4), round(float((xs.max() - xs.min() + 1) / W), 4))

# ---- where people walk: roads (polyline + width), town streets, squares
roads = []
for m in re.finditer(r"\{ name: [^,]+, kind: '(\w+)', w: ([\d.]+), pts: (\[\[.*?\]\]) \}", bp):
    roads.append((float(m.group(2)), json.loads(m.group(3))))
street = json.loads('[' + re.search(r"^  street: \[([^\]]*)\]", bp, re.M).group(1) + ']')
streets = [street[i:i + 4] for i in range(0, len(street), 4)]
plazas = [tuple(map(float, m)) for m in re.findall(r"\['[^']+', (-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]", re.search(r"BP_PLAZAS[^=]*= \[(.*?)\];", bp).group(1))]


# the painted ground itself: cobbles and dirt tracks are neither green grass, sand nor water
GROUND = os.environ.get('GROUND', '/tmp/ground0.png')   # painted ground, 6 px per unit, origin -620,-580
g = np.array(Image.open(GROUND).convert('RGB')).astype(np.int16)
r_, g_, b_ = g[..., 0], g[..., 1], g[..., 2]
green = (g_ >= r_) & (g_ > b_ + 12)
sand = (r_ > 185) & (g_ > 165) & (b_ < g_)
water = (b_ > r_ + 25) | ((b_ >= r_) & (g_ >= r_) & (r_ + g_ + b_ > 500))   # sea, river, foam
PATHPX = ~green & ~sand & ~water
WATER = water
del g, r_, g_, b_


def painted_path(x, y, rad=1.4):
    cx, cy = int((x + 620) * 6), int((y + 580) * 6); k = int(rad * 6)
    win = PATHPX[max(0, cy - k):cy + k + 1, max(0, cx - k):cx + k + 1]
    return win.size > 0 and win.mean() > 0.5


def wet(x, y, rad=1.6):
    cx, cy = int((x + 620) * 6), int((y + 580) * 6); k = int(rad * 6)
    win = WATER[max(0, cy - k):cy + k + 1, max(0, cx - k):cx + k + 1]
    return win.size > 0 and win.mean() > 0.15


def on_path(x, y, margin=1.6):
    if painted_path(x, y): return True
    for w, pts in roads:
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy or 1
            t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / L2))
            if math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) < w / 2 + margin: return True
    for l, r, t, b in streets + [(p[0], p[1], p[2], p[3]) for p in plazas]:
        if l - margin < x < r + margin and t - margin < y < b + margin: return True
    return False


slot_re = re.compile(r"\['([a-z_0-9]+)', (-?[\d.]+), (-?[\d.]+), ([\d.]+)\]")
moved = 0; checked = 0
def fix(m):
    global moved, checked
    a, x, y, w = m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))
    if a not in FEET: return m.group(0)
    checked += 1
    fb, fx, _ = FEET[a]; h = w * assets[a][1]
    tx, ty = x - w / 2 + fx * w, y - fb * h          # trunk base, world (island-relative)
    if not on_path(tx, ty): return m.group(0)
    for r in np.arange(1.0, 14.1, 0.5):              # nearest spot off the path, searching outward
        for k in range(16):
            ang = 2 * math.pi * k / 16
            nx, ny = tx + r * math.cos(ang), ty + r * math.sin(ang)
            if not on_path(nx, ny) and not wet(nx, ny):
                moved += 1
                return f"['{a}', {round(x + nx - tx, 1):g}, {round(y + ny - ty, 1):g}, {w:g}]"
    return m.group(0)


head, slots = src.split('export const OBJ_SLOTS', 1)
slots_new = slot_re.sub(fix, slots)
print(f'tree slots checked {checked}, moved off paths {moved}')
if '--dry' not in sys.argv:
    open(OBJ, 'w').write(head + 'export const OBJ_SLOTS' + slots_new)
    out = ['// GENERATED by tools/rebuild/tree_feet.py: where each tree sprite\'s trunk meets the ground.',
           '// [fraction of the sprite height from the bottom edge up to the trunk base, trunk centre x as a fraction',
           '//  of the width, trunk-base width as a fraction of the width]',
           'export const OBJ_FEET: Record<string, [number, number, number]> = {']
    out += [f"  {a}: [{fb}, {fx}, {fw}]," for a, (fb, fx, fw) in sorted(FEET.items())]
    out += ['};', '']
    open(os.path.join(ROOT, 'src/blueprint/artFeet.generated.ts'), 'w').write('\n'.join(out))
