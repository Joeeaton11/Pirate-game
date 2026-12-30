"""Build Tortuga's fences, hedges and walls from the painted fence kit (assets/painted_fences) along the plan's
boundary lines (tortugaPlanSvg.ts 'boundaries' layer: brown = wooden rail fence, green = hedge, dark = stone wall).
Runs are cut into spans (posts at every joint) made to the exact length from the kit pieces; short gaps between two
lines in a row become gates. Spans that would cross a building sprite are left out. Writes the span images to
assets/painted_fences/gen/ and src/blueprint/artFences.generated.ts (assets, slots, and the solid lines the player
bumps into, gates left open). Re-runnable."""
import math, os, re, sys
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.dirname(__file__))
F = os.path.join(ROOT, 'assets/painted_fences/'); G = F + 'gen/'
os.makedirs(G, exist_ok=True)
for f in os.listdir(G): os.remove(G + f)
U = 18                      # stored px per world unit (6 px per unit, stored 3x)

L = open(os.path.join(ROOT, 'src/blueprint/tortugaPlanSvg.ts')).read().split('\n')
def polys(line):
    d = re.search(r'd="([^"]+)"', line).group(1)
    return [[tuple(map(float, p.split())) for p in re.findall(r'(-?[\d.]+ -?[\d.]+)', part)] for part in re.findall(r'M[^M]+', d)]
STYLE_LINES = {'rail': polys(L[131]), 'hedge': polys(L[133]), 'stone': polys(L[135])}

def img(n): return Image.open(F + n + '.png').convert('RGBA')
# per style: E/W piece (left cap px, texture px range, right cap px), N/S piece (top cap, texture, bottom cap)
KIT = {'rail': (img('rail_h'), 30, (33, 114), 30, img('rail_v'), 24, (103, 206), 12),
       'hedge': (img('hedge_h_0'), 36, (60, 170), 36, img('hedge_v'), 24, (40, 120), 24),
       'stone': (img('stone_h'), 30, (2, 58), 0, img('stone_v'), 20, (30, 150), 15),       # solid wall: the full-height left part, repeated
       'stonec': (img('stone_h'), 30, (60, 200), 30, img('stone_v'), 20, (30, 150), 15)}   # the crumbled section, used now and then
POST = {'rail': 1.5, 'hedge': 0.0, 'stone': 0.0, 'stonec': 0.0}      # E/W spans overlap by one post so joints share it

def tile(tex, n, axis):
    reps = math.ceil(n / tex.size[axis]) + 1
    W, H = (tex.width * reps, tex.height) if axis == 0 else (tex.width, tex.height * reps)
    out = Image.new('RGBA', (W, H))
    for i in range(reps): out.paste(tex, (i * tex.width, 0) if axis == 0 else (0, i * tex.height))
    return out.crop((0, 0, n, H) if axis == 0 else (0, 0, W, n))

CACHE = {}
def span_h(style, length):
    key = f'fx_{style}_h_{length:.1f}'.replace('.', 'p')
    if key not in CACHE:
        im, cl, (ta, tb), cr, *_ = KIT[style]
        n = round(length * 6) * 3; mid = max(3, n - cl - cr)
        out = Image.new('RGBA', (cl + mid + cr, im.height))
        out.paste(im.crop((0, 0, cl, im.height)), (0, 0))
        out.paste(tile(im.crop((ta, 0, tb, im.height)), mid, 0), (cl, 0))
        if cr: out.paste(im.crop((im.width - cr, 0, im.width, im.height)), (cl + mid, 0))
        out.save(G + key + '.png'); CACHE[key] = out.size
    return key

def span_v(style, length):
    key = f'fx_{style}_v_{length:.1f}'.replace('.', 'p')
    if key not in CACHE:
        *_, im, ct, (ta, tb), cb = KIT[style]
        n = round(length * 6) * 3; mid = max(3, n - ct - cb)
        out = Image.new('RGBA', (im.width, ct + mid + cb))
        out.paste(im.crop((0, 0, im.width, ct)), (0, 0))
        out.paste(tile(im.crop((0, ta, im.width, tb)), mid, 1), (0, ct))
        out.paste(im.crop((0, im.height - cb, im.width, im.height)), (0, ct + mid))
        out.save(G + key + '.png'); CACHE[key] = out.size
    return key

def gate(kind):
    key = 'fx_gate_' + kind
    if key not in CACHE:
        if kind == 'rail_h': out = img('rail_gate').crop((60, 0, 165, 81))
        elif kind == 'rail_v': out = img('rail_gate_v')
        else: out = img('stone_pillar')
        out = out.crop(out.getbbox()); out.save(G + key + '.png'); CACHE[key] = out.size
    return key

# building sprites: a fence span must not cross one
import render
files, bslots = render.table('tortugaArtSlots.generated.ts', 'ART_SLOTS')
BUILD = []
for a, x, y, w in bslots:
    if a in files:
        im = Image.open(os.path.join(ROOT, files[a])); h = w * im.height / im.width
        BUILD.append((x - w / 2 + w * 0.08, y - min(h * 0.35, 9), x + w / 2 - w * 0.08, y - 0.5))
def hits(x0, y0, x1, y1):
    return any(x0 < bx1 and x1 > bx0 and y0 < by1 and y1 > by0 for bx0, by0, bx1, by1 in BUILD)

# plan roads: a fence never runs across one; where it would, the span is left open with a gate (rail) or pillars (stone)
bp = open(os.path.join(ROOT, 'src/blueprint/tortugaBlueprint.generated.ts')).read()
import json, cv2
ROAD = np.zeros((1120 * 2, 1240 * 2), np.uint8)
for m_ in re.finditer(r"\{ name: [^,]+, kind: '(\w+)', w: ([\d.]+), pts: (\[\[.*?\]\]) \}", bp):
    pts = np.array(json.loads(m_.group(3)), np.float32)
    cv2.polylines(ROAD, [((pts - [-620, -580]) * 2).astype(np.int32)], False, 1, max(2, int(float(m_.group(2)) * 2)))
def on_road(x0, y0, x1, y1):
    n = max(2, int(math.dist((x0, y0), (x1, y1)) * 2))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; y = y0 + (y1 - y0) * i / n
        cx, cy = int((x + 620) * 2), int((y + 580) * 2)
        if 0 <= cx < ROAD.shape[1] and 0 <= cy < ROAD.shape[0] and ROAD[cy, cx]: return True
    return False
roadgaps = 0
slots, solids, skipped = [], [], 0
EW, NS = [], []      # placed runs, so a shared yard border drawn twice in the plan gets one fence
RISE = {'rail': 3.6, 'hedge': 3.4, 'stone': 3.0}   # how far a fence stands up on screen
for style, P in STYLE_LINES.items():
    segs = [(a, b) for p in P for a, b in zip(p, p[1:]) if math.dist(a, b) > 0.6]
    for (ax, ay), (bx, by) in segs:
        if abs(ay - by) < 0.5:                              # east-west
            x0, x1, y = min(ax, bx), max(ax, bx), ay
            n = max(1, math.ceil((x1 - x0) / 7.5)); sp = (x1 - x0) / n
            for k in range(n):
                sx0 = x0 + k * sp; sx1 = sx0 + sp
                if any(abs(y - oy) < 2.5 and min(sx1, ox1) - max(sx0, ox0) > 0.5 * sp for oy, ox0, ox1 in EW): skipped += 1; continue
                st_ = style
                if style == 'stone' and (int(abs(sx0 * 7 + y * 13)) % 7 == 3): st_ = 'stonec'   # one span in about seven is crumbled
                key = span_h(st_, round((sp + POST[st_]) * 2) / 2)
                w, h = CACHE[key][0] / U, CACHE[key][1] / U
                if hits(sx0, y - h, sx1, y): skipped += 1; continue
                if on_road(sx0, y, sx1, y):
                    roadgaps += 1
                    if style == 'rail': k2 = gate('rail_h'); slots.append((k2, round((sx0 + sx1) / 2, 2), round(y + 0.3, 2), round(min(sp, 10) + 1.0, 3)))
                    elif style.startswith('stone'):
                        k2 = gate('pillar'); pw_ = CACHE[k2][0] / U
                        for px in (sx0, sx1): slots.append((k2, round(px, 2), round(y + 0.3, 2), round(pw_, 3)))
                    continue
                EW.append((y, sx0, sx1)); slots.append((key, round((sx0 + sx1) / 2, 2), round(y + 0.3, 2), round(w, 3)))
                solids.append((round(sx0, 2), round(y - 0.35, 2), round(sx1, 2), round(y + 0.35, 2)))
        else:                                               # north-south
            x, y0, y1 = ax, min(ay, by), max(ay, by)
            n = max(1, math.ceil((y1 - y0) / 24)); sp = (y1 - y0) / n
            for k in range(n):
                sy0 = y0 + k * sp; sy1 = sy0 + sp
                if any(abs(x - ox) < 2.5 and min(sy1, oy1) - max(sy0, oy0) > 0.5 * sp for ox, oy0, oy1 in NS): skipped += 1; continue
                key = span_v(style, round((sp + RISE[style]) * 2) / 2)
                w = CACHE[key][0] / U
                if hits(x - 1, sy0, x + 1, sy1): skipped += 1; continue
                if on_road(x, sy0, x, sy1):
                    roadgaps += 1
                    if style == 'rail': k2 = gate('rail_v'); slots.append((k2, round(x, 2), round(sy1 + 0.3, 2), round(CACHE[k2][0] / U, 3)))
                    continue
                NS.append((x, sy0, sy1))
                slots.append((key, round(x, 2), round(sy1 + 0.3, 2), round(w, 3)))
                solids.append((round(x - 0.4, 2), round(sy0, 2), round(x + 0.4, 2), round(sy1, 2)))
    # gates: two lines in a row with a short gap between them
    ends = [(p, q) for a, b in segs for p, q in ((a, b), (b, a))]
    done = set()
    for i, (p, q) in enumerate(ends):
        for j, (r, s) in enumerate(ends):
            if j <= i or (j, i) in done: continue
            horiz = abs(p[1] - q[1]) < 0.5 and abs(r[1] - s[1]) < 0.5 and abs(p[1] - r[1]) < 0.6
            vert = abs(p[0] - q[0]) < 0.5 and abs(r[0] - s[0]) < 0.5 and abs(p[0] - r[0]) < 0.6
            if not (horiz or vert): continue
            gap = math.dist(p, r)
            # p and r must face each other (each line ends where the other one continues)
            if not (2 <= gap <= 10) or math.dist(q, r) < gap or math.dist(s, p) < gap: continue
            done.add((i, j))
            if style == 'hedge': continue                   # a hedge gap is its own gateway
            if horiz:
                cx, y = (p[0] + r[0]) / 2, p[1]
                if style == 'rail':
                    key = gate('rail_h'); slots.append((key, round(cx, 2), round(y + 0.3, 2), round(gap + 1.0, 3)))
                else:
                    key = gate('pillar'); w = CACHE[key][0] / U
                    for px in (min(p[0], r[0]), max(p[0], r[0])): slots.append((key, round(px, 2), round(y + 0.3, 2), round(w, 3)))
            else:
                x, ya, yb = p[0], min(p[1], r[1]), max(p[1], r[1])
                if style == 'rail':
                    key = gate('rail_v'); slots.append((key, round(x, 2), round(yb + 0.3, 2), round(CACHE[key][0] / U, 3)))
                else:
                    key = gate('pillar'); w = CACHE[key][0] / U
                    for py in (ya, yb): slots.append((key, round(x, 2), round(py + 0.3, 2), round(w, 3)))

out = ['// GENERATED by tools/rebuild/place_fences.py — painted fences, hedges and stone walls along the plan\'s',
       '// boundary lines, cut into spans with a post at every joint; gates where two lines in a row leave a short gap.',
       "import type { ImageSourcePropType } from 'react-native';",
       'export const FENCE_ASSETS: Record<string, { src: ImageSourcePropType; aspect: number }> = {']
for k, (w, h) in sorted(CACHE.items()):
    out.append(f"  {k}: {{ src: require('../../assets/painted_fences/gen/{k}.png'), aspect: {h / w:.4f} }},")
out.append('};')
out.append('export const FENCE_SLOTS: [string, number, number, number][] = [' + ', '.join(f"['{a}', {x}, {y}, {w}]" for a, x, y, w in slots) + '];')
out.append('/** Where the player bumps into a fence, as [left, top, right, bottom] in plan units (feet line); gates are open. */')
out.append('export const FENCE_SOLIDS: [number, number, number, number][] = [' + ', '.join(f'[{a}, {b}, {c}, {d}]' for a, b, c, d in solids) + '];')
open(os.path.join(ROOT, 'src/blueprint/artFences.generated.ts'), 'w').write('\n'.join(out) + '\n')
print(roadgaps, 'spans left open where a road crosses;', len(slots), 'slots', len(solids), 'solids', len(CACHE), 'images', skipped, 'spans skipped (buildings or doubled lines)')
