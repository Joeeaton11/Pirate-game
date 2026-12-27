"""Coded versions of every map prop that only had painted art (27 Dec 2026, user: "Do all coded").
Each prop is drawn from simple flat shapes with a dark outline, in the same look as the coded houses,
at the locked scale (6 px per world unit, stored 3x nearest), on a canvas the size of its painted sprite
so it sits on the map exactly where the art did. Writes assets/sprites/plan_art/obj_code/<name>.png and adds
`code:` entries to OBJ_ASSETS. Re-runnable."""
import os, re, math, hashlib
from PIL import Image, ImageDraw
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F = os.path.join(ROOT, 'src/blueprint/artObjects.generated.ts')
OUT = 'assets/sprites/plan_art/obj_code'
OL = (40, 30, 26, 255)  # outline
WOOD, WOOD_D, WOOD_L = (150, 98, 56, 255), (110, 70, 40, 255), (186, 132, 80, 255)
STONE, STONE_D = (160, 156, 148, 255), (118, 114, 108, 255)
IRON, GOLD, CLOTH = (70, 72, 78, 255), (226, 182, 60, 255), (236, 228, 206, 255)
GREEN, GREEN_D = (86, 156, 70, 255), (54, 112, 52, 255)
WATER, RED, BLUE = (84, 176, 214, 255), (196, 70, 56, 255), (70, 110, 176, 255)
COLOURS = [RED, BLUE, (226, 182, 60, 255), (96, 160, 86, 255), (220, 140, 60, 255), (150, 90, 160, 255)]

def rgb(name, i=0):
    h = int(hashlib.md5(name.encode()).hexdigest(), 16)
    return COLOURS[(h // (i + 1)) % len(COLOURS)]

class P:
    def __init__(s, W, H): s.W, s.H = W, H; s.im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def r(s, x0, y0, x1, y1, c, o=True): s.d.rectangle([round(x0), round(y0), round(x1), round(y1)], fill=c, outline=OL if o else None)
    def e(s, x0, y0, x1, y1, c, o=True): s.d.ellipse([round(x0), round(y0), round(x1), round(y1)], fill=c, outline=OL if o else None)
    def l(s, pts, c=OL, w=1): s.d.line([(round(x), round(y)) for x, y in pts], fill=c, width=w)
    def poly(s, pts, c, o=True): s.d.polygon([(round(x), round(y)) for x, y in pts], fill=c, outline=OL if o else None)

def barrel(p, x0, y0, x1, y1):
    p.r(x0, y0, x1, y1, WOOD); p.e(x0, y0 - 1, x1, y0 + (x1 - x0) * 0.35, WOOD_L)
    for t in (0.3, 0.7): yy = y0 + (y1 - y0) * t; p.l([(x0, yy), (x1, yy)], IRON)
def crate(p, x0, y0, x1, y1):
    p.r(x0, y0, x1, y1, WOOD_L); p.l([(x0, y0), (x1, y1)], WOOD_D); p.l([(x1, y0), (x0, y1)], WOOD_D)
def post(p, cx, top, bot, w, c=WOOD_D): p.r(cx - w / 2, top, cx + w / 2, bot, c)

def draw(name, p):
    W, H = p.W, p.H; b = re.sub(r'_?\d+$', '', name).replace('p2_', '')
    if b.startswith('palm'):
        bx = W * 0.5; top = H * 0.32; lean = (int(hashlib.md5(name.encode()).hexdigest(), 16) % 3 - 1) * W * 0.12
        for i in range(8):
            t0, t1 = i / 8, (i + 1) / 8
            y0 = H - 2 - (H - 2 - top) * t0; y1 = H - 2 - (H - 2 - top) * t1
            x0 = bx + lean * t0 * t0; x1 = bx + lean * t1 * t1; w = W * 0.07
            p.poly([(x0 - w, y0), (x0 + w, y0), (x1 + w * 0.9, y1), (x1 - w * 0.9, y1)], WOOD if i % 2 else WOOD_D)
        cx = bx + lean
        for a in (-2.4, -1.6, -0.8, 0.0, 0.8, 1.6, 2.4):
            ex, ey = cx + math.sin(a) * W * 0.47, top + (1 - math.cos(a)) * H * 0.12 - H * 0.12
            mx, my = cx + math.sin(a) * W * 0.25, top - H * 0.1
            p.poly([(cx, top), (mx - 2, my), (ex, ey), (mx + 2, my + 3)], GREEN if a % 1.6 else GREEN_D)
        p.e(cx - 3, top - 2, cx + 3, top + 3, WOOD_D)
    elif b.startswith(('tree', 'jungle', 'mangrove')):
        cx = W / 2; p.r(cx - W * 0.06, H * 0.55, cx + W * 0.06, H - 2, WOOD_D)
        if b.startswith('mangrove'):
            for k in (-0.3, -0.12, 0.12, 0.3): p.l([(cx, H * 0.7), (cx + W * k, H - 2)], WOOD_D, 2)
        c1, c2 = (GREEN_D, GREEN) if not b.startswith('jungle') else ((40, 100, 50, 255), (70, 140, 60, 255))
        for (x, y, r) in ((0.3, 0.42, 0.24), (0.7, 0.42, 0.24), (0.5, 0.3, 0.28), (0.5, 0.48, 0.26)):
            p.e(W * (x - r), H * (y - r * 0.9), W * (x + r), H * (y + r * 0.9), c1)
        p.e(W * 0.3, H * 0.15, W * 0.62, H * 0.4, c2, False)
    elif b.startswith('rubble'):
        for i, (x, y) in enumerate([(0.1, 0.6), (0.4, 0.5), (0.65, 0.65), (0.3, 0.75)]): p.r(W * x, H * y, W * (x + 0.25), H * (y + 0.2), STONE if i % 2 else STONE_D)
    elif b.startswith('fishing_rack'):
        post(p, 3, H * 0.1, H - 1, 2); post(p, W - 4, H * 0.1, H - 1, 2); p.l([(2, H * 0.15), (W - 3, H * 0.15)], WOOD_D, 2)
        for i in range(4): x = W * (0.2 + i * 0.18); p.e(x, H * 0.2, x + W * 0.1, H * 0.6, (110, 150, 170, 255))
    elif b.startswith(('barrel', 'water_butt', 'rum_barrel')) or b == 'barrels':
        n = 1 if W < H * 1.3 else 3
        for i in range(n):
            bw = W / n; barrel(p, i * bw + 1, H * 0.25 + (i % 2) * 2, (i + 1) * bw - 2, H - 1)
    elif b.startswith(('crates', 'cargo', 'loot_crates')):
        crate(p, 1, H * 0.45, W * 0.6, H - 1); crate(p, W * 0.4, H * 0.2, W - 2, H * 0.7)
    elif b.startswith('sacks'):
        for i, (x, y) in enumerate([(0.05, 0.4), (0.4, 0.45), (0.2, 0.15)]): p.e(W * x, H * y, W * x + W * 0.55, H * y + H * 0.55, (210, 190, 140, 255))
    elif b.startswith(('woodpile', 'timber')):
        for row in range(3):
            for i in range(4 - row):
                cx = W * (0.15 + i * 0.22 + row * 0.11); cy = H * (0.85 - row * 0.22); rr = W * 0.11
                p.e(cx - rr, cy - rr, cx + rr, cy + rr, WOOD_L); p.e(cx - rr / 3, cy - rr / 3, cx + rr / 3, cy + rr / 3, WOOD_D, False)
    elif b.startswith('fallen_log'):
        p.r(W * 0.08, H * 0.4, W * 0.88, H * 0.85, WOOD); p.e(W * 0.8, H * 0.38, W * 0.97, H * 0.87, WOOD_L)
        p.l([(W * 0.15, H * 0.55), (W * 0.7, H * 0.55)], WOOD_D)
    elif b.startswith('stump'):
        p.r(W * 0.2, H * 0.4, W * 0.8, H * 0.95, WOOD); p.e(W * 0.2, H * 0.25, W * 0.8, H * 0.55, WOOD_L)
        p.e(W * 0.4, H * 0.33, W * 0.6, H * 0.47, WOOD_D, False)
    elif b.startswith('dead_tree'):
        cx = W / 2; p.poly([(cx - 3, H), (cx + 3, H), (cx + 2, H * 0.3), (cx - 2, H * 0.3)], (120, 108, 96, 255))
        for a, ln in ((-0.9, 0.3), (0.8, 0.28), (-0.5, 0.22), (0.4, 0.2)):
            y = H * (0.3 + abs(a) * 0.2); p.l([(cx, y), (cx + math.sin(a) * W * ln * 1.4, y - H * ln * 0.6)], (120, 108, 96, 255), 2)
    elif b.startswith(('washing', 'lantern_string', 'hammock')):
        post(p, 2, H * 0.1, H - 1, 3); post(p, W - 3, H * 0.1, H - 1, 3)
        p.l([(2, H * 0.18), (W / 2, H * 0.28), (W - 3, H * 0.18)], OL)
        if b.startswith('hammock'): p.poly([(4, H * 0.2), (W - 5, H * 0.2), (W / 2, H * 0.55)], CLOTH)
        else:
            k = 4
            for i in range(k):
                x = W * (0.15 + i * 0.19); y = H * (0.2 + 0.08 * math.sin(i))
                c = GOLD if b.startswith('lantern') else rgb(name, i)
                if b.startswith('lantern'): p.e(x, y, x + 3, y + 4, c)
                else: p.r(x, y, x + W * 0.13, y + H * 0.3, c)
    elif b.startswith(('lamp', 'signal_lamp', 'harbour_light')):
        cx = W / 2; post(p, cx, H * 0.25, H - 1, max(2, W * 0.2), IRON)
        p.r(cx - W * 0.35, H * 0.05, cx + W * 0.35, H * 0.3, GOLD); p.r(cx - W * 0.4, 0, cx + W * 0.4, H * 0.07, IRON)
    elif b.startswith(('bollard', 'gull_post')):
        p.r(W * 0.25, H * 0.3, W * 0.75, H - 1, IRON if b.startswith('bollard') else WOOD_D); p.e(W * 0.2, H * 0.15, W * 0.8, H * 0.4, IRON if b.startswith('bollard') else WOOD)
        if b.startswith('gull'): p.e(W * 0.3, 0, W * 0.8, H * 0.2, CLOTH)
    elif b.startswith('bench'):
        stone = 'stone' in b; c, cd = (STONE, STONE_D) if stone else (WOOD_L, WOOD_D)
        p.r(1, H * 0.35, W - 2, H * 0.6, c); p.r(2, H * 0.6, W * 0.2, H - 1, cd); p.r(W * 0.8, H * 0.6, W - 3, H - 1, cd)
    elif b.startswith(('cannon', 'fcannon')):
        p.r(W * 0.15, H * 0.55, W * 0.85, H - 2, WOOD); p.e(W * 0.1, H * 0.7, W * 0.35, H - 1, WOOD_D); p.e(W * 0.65, H * 0.7, W * 0.9, H - 1, WOOD_D)
        p.r(W * 0.25, H * 0.25, W * 0.75, H * 0.6, IRON); p.e(W * 0.3, H * 0.15, W * 0.7, H * 0.35, (40, 40, 44, 255))
    elif b.startswith('sign_'):
        p.r(2, 2, 4, H - 1, IRON); p.r(2, 3, W * 0.6, 5, IRON)
        p.r(W * 0.25, H * 0.12, W - 2, H * 0.62, WOOD_L); p.e(W * 0.45, H * 0.22, W * 0.8, H * 0.52, rgb(name), False)
    elif b.startswith(('board_', 'signpost', 'wanted_poster')):
        post(p, W * 0.18, H * 0.2, H - 1, 3); post(p, W * 0.82, H * 0.2, H - 1, 3)
        p.r(2, H * 0.08, W - 3, H * 0.55, WOOD_L)
        if b.startswith('wanted'): p.r(W * 0.25, H * 0.12, W * 0.75, H * 0.5, CLOTH)
        else:
            for i in range(3): p.l([(W * 0.15, H * (0.18 + i * 0.12)), (W * 0.85, H * (0.18 + i * 0.12))], WOOD_D)
    elif b.startswith(('potted_palm', 'planter_palm')):
        p.r(W * 0.25, H * 0.65, W * 0.75, H - 1, (180, 96, 64, 255))
        for a in (-1.1, -0.5, 0.0, 0.5, 1.1): p.poly([(W / 2, H * 0.65), (W / 2 + math.sin(a) * W * 0.5, H * 0.15 + abs(a) * H * 0.2), (W / 2 + math.sin(a) * W * 0.3, H * 0.4)], GREEN)
    elif b.startswith('hay_bale'):
        p.r(1, H * 0.35, W - 2, H - 1, (222, 192, 92, 255)); p.l([(W * 0.33, H * 0.35), (W * 0.33, H - 1)], (170, 140, 60, 255)); p.l([(W * 0.66, H * 0.35), (W * 0.66, H - 1)], (170, 140, 60, 255))
    elif b.startswith(('stall', 'rum_cart')):
        post(p, 3, H * 0.15, H - 1, 2); post(p, W - 4, H * 0.15, H - 1, 2)
        for i in range(6): p.r(W * i / 6, H * 0.05, W * (i + 1) / 6, H * 0.32, RED if i % 2 == 0 else CLOTH)
        p.r(2, H * 0.6, W - 3, H - 1, WOOD)
        for i in range(5): p.e(W * (0.1 + i * 0.17), H * 0.5, W * (0.22 + i * 0.17), H * 0.64, rgb(name, i))
    elif b.startswith(('cart', 'wheelbarrow')):
        p.r(W * 0.1, H * 0.3, W * 0.85, H * 0.7, WOOD); p.e(W * 0.2, H * 0.55, W * 0.5, H - 1, WOOD_D); p.e(W * 0.55, H * 0.55, W * 0.85, H - 1, WOOD_D)
    elif b.startswith('crane'):
        post(p, W * 0.3, H * 0.05, H - 1, 4); p.l([(W * 0.3, H * 0.08), (W * 0.95, H * 0.08)], WOOD_D, 3); p.l([(W * 0.9, H * 0.08), (W * 0.9, H * 0.55)], OL)
        crate(p, W * 0.8, H * 0.55, W - 1, H * 0.75)
    elif b.startswith(('nets', 'rope_coil', 'crab_trap')):
        if b.startswith('crab'):
            for i in range(3): p.r(W * 0.1, H * (0.7 - i * 0.22), W * 0.9, H * (0.95 - i * 0.22), (150, 120, 80, 255))
        else:
            p.e(2, H * 0.3, W - 2, H - 1, (200, 180, 130, 255)); p.e(W * 0.3, H * 0.5, W * 0.7, H * 0.8, (170, 150, 104, 255))
    elif b.startswith(('fountain', 'dry_well')):
        p.e(1, H * 0.4, W - 2, H - 1, STONE); p.e(W * 0.1, H * 0.45, W * 0.9, H * 0.9, WATER if b.startswith('fountain') else (60, 50, 44, 255))
        if b.startswith('fountain'): p.r(W * 0.45, H * 0.1, W * 0.55, H * 0.65, STONE); p.e(W * 0.35, 0, W * 0.65, H * 0.18, WATER)
    elif b.startswith(('treasure', 'buried_chest', 'loot')):
        p.r(W * 0.1, H * 0.4, W * 0.9, H - 1, WOOD); p.r(W * 0.1, H * 0.25, W * 0.9, H * 0.45, WOOD_D); p.r(W * 0.4, H * 0.4, W * 0.6, H * 0.6, GOLD)
    elif b.startswith(('skull_rock', 'cave')):
        p.e(1, H * 0.1, W - 2, H - 1, (96, 90, 86, 255))
        if b.startswith('skull'): p.e(W * 0.25, H * 0.35, W * 0.42, H * 0.55, OL); p.e(W * 0.58, H * 0.35, W * 0.75, H * 0.55, OL)
        else: p.e(W * 0.3, H * 0.5, W * 0.7, H - 1, (30, 26, 24, 255))
    elif b.startswith(('kraken_bones', 'whale_bones')):
        for i in range(6):
            x = W * (0.1 + i * 0.15); p.l([(x, H - 2), (x + W * 0.05, H * 0.3), (x + W * 0.1, H * 0.25)], (236, 230, 214, 255), 2)
    elif b.startswith(('wreck', 'careened_ship')):
        p.poly([(1, H * 0.45), (W - 2, H * 0.45), (W * 0.85, H - 1), (W * 0.15, H - 1)], WOOD); p.l([(W * 0.45, H * 0.45), (W * 0.5, H * 0.05)], WOOD_D, 2)
    elif b.startswith('falls'):
        p.r(W * 0.2, 0, W * 0.8, H - 1, WATER); p.e(0, H * 0.75, W, H - 1, CLOTH)
    else:  # statues, gibbet, kiln, bells, wheels, anchors, lean-tos, figureheads, spyglass…
        stone = any(k in b for k in ('statue', 'kiln', 'figurehead', 'mermaid'))
        p.r(W * 0.25, H * 0.75, W * 0.75, H - 1, STONE_D)
        if b.startswith('lean_to'): p.poly([(1, H * 0.4), (W - 2, H * 0.15), (W - 2, H * 0.4)], WOOD_L); post(p, 3, H * 0.4, H - 1, 2); post(p, W - 4, H * 0.3, H - 1, 2)
        elif b.startswith('gibbet'): post(p, W * 0.3, 2, H - 1, 4); p.l([(W * 0.3, 3), (W * 0.8, 3), (W * 0.8, H * 0.35)], WOOD_D, 2)
        elif b.startswith(('ship_wheel', 'anchor')): p.e(W * 0.15, H * 0.15, W * 0.85, H * 0.8, None); p.e(W * 0.4, H * 0.4, W * 0.6, H * 0.55, WOOD if 'wheel' in b else IRON)
        elif b.startswith('ship_bell'): post(p, W / 2, H * 0.1, H - 1, 2); p.poly([(W * 0.3, H * 0.65), (W * 0.7, H * 0.65), (W * 0.6, H * 0.2), (W * 0.4, H * 0.2)], GOLD)
        else: p.r(W * 0.32, H * 0.1, W * 0.68, H * 0.78, STONE if stone else WOOD); p.e(W * 0.3, 0, W * 0.7, H * 0.25, STONE if stone else WOOD_L)

src = open(F).read()
rows = re.findall(r"^  (\w+): \{ src: require\('\.\./\.\./([^']+)'\), aspect: ([\d.]+)([^\n]*)\},?$", src, re.M)
n = 0
for name, path, aspect, rest in rows:
    FORCE = re.match(r'(palm|tree|jungle|mangrove|rubble|fishing_rack|cannon|beach_cannon)_?\d*$', name) and 'obj_code' not in rest
    if 'code:' in rest and not FORCE: continue
    art = Image.open(os.path.join(ROOT, path))
    W = max(6, round(art.size[0] / 3)); H = max(6, round(art.size[1] / 3))  # art is stored 3x
    p = P(W, H); draw(name, p)
    im = p.im.resize((W * 3, H * 3), Image.NEAREST); rel = f'{OUT}/{name}.png'; im.save(os.path.join(ROOT, rel))
    src = re.sub(rf"^  {name}: \{{ src: require\('([^']+)'\), aspect: ([\d.]+)(?:, code: require\('[^']+'\), codeAspect: [\d.]+)? \}},?$",
                 lambda m: f"  {name}: {{ src: require('{m.group(1)}'), aspect: {m.group(2)}, code: require('../../{rel}'), codeAspect: {round(H / W, 3)} }},", src, flags=re.M)
    n += 1
open(F, 'w').write(src); print('coded props drawn', n)
