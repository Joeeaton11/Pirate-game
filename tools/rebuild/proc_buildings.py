"""Procedural buildings drawn entirely in code, aimed at the reference style (docs/style/target_style.png)
(27 Dec 2026, user: build the buildings out of code, as close to the art style as possible).
Keywords followed: three-quarter front view, high-detail 32-bit pixel art, cluster-based texturing (every roof tile,
stone and plank drawn), timber framing, hue-shifted shading (shade leans purple/blue, light leans gold), selective
outlining, rim light from the upper-left sun, warm golden palette, dense hand-placed set dressing (flower boxes,
shutters, awnings, lanterns, barrels, crates, plants), weathering (moss, chipped tiles, cracks), warm-lit windows.
Each building is unique (seeded by its name) and drawn at the locked scale: 6 art px per world unit, stored 3x.
Usage: python3 proc_buildings.py [names...]  -> assets/sprites/plan_art/proc/<name>.png ; --wire adds code: entries."""
import os, re, sys, math, random, colorsys
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F = os.path.join(ROOT, 'src/blueprint/tortugaArtSlots.generated.ts')

def hsv(h, s, v): r, g, b = colorsys.hsv_to_rgb(h / 360, s, v); return np.array([r * 255, g * 255, b * 255, 255], np.float32)
def shade(c, k):
    """hue-shifted shading: k<0 darker and cooler (towards purple), k>0 lighter and warmer (towards gold)"""
    r, g, b = c[:3] / 255; h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if k < 0:
        d = ((0.75 - h + 0.5) % 1) - 0.5                  # shortest way round the colour wheel to purple
        h = (h + d * min(0.3, -k * 0.45)) % 1; v *= 1 + k * 0.8; s = min(1, s * (1 - k * 0.25))
    else: h = (h + (0.09 - h) * min(0.15, k * 0.25)) if h < 0.2 else h; v = min(1, v * (1 + k * 0.6)); s *= 1 - k * 0.2
    r, g, b = colorsys.hsv_to_rgb(h, s, v); return np.array([r * 255, g * 255, b * 255, 255], np.float32)

class Canvas:
    def __init__(s, W, H): s.W, s.H = W, H; s.a = np.zeros((H, W, 4), np.float32)
    def px(s, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < s.W and 0 <= y < s.H: s.a[y, x] = c
    def rect(s, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(s.W, x1)), int(min(s.H, y1))
        if x1 > x0 and y1 > y0: s.a[y0:y1, x0:x1] = c
    def hline(s, x0, x1, y, c): s.rect(x0, y, x1, y + 1, c)
    def vline(s, x, y0, y1, c): s.rect(x, y0, x + 1, y1, c)

def build(name, Wu, Hu, rnd):
    W, H = max(40, round(Wu * 6)), max(40, round(Hu * 6))
    cv = Canvas(W, H)
    # palette per house
    roof_h = rnd.choice([8, 10, 12, 14, 6, 205, 150])
    roof = hsv(roof_h, 0.62 if roof_h < 30 else 0.35, 0.72 if roof_h < 30 else 0.55)
    plaster = rnd.choice([hsv(42, 0.16, 0.93), hsv(38, 0.28, 0.90), hsv(28, 0.22, 0.92), hsv(50, 0.10, 0.95), hsv(200, 0.08, 0.92)])
    timber = hsv(24, 0.55, 0.42); stone = hsv(rnd.choice([30, 35, 210]), 0.10, 0.66)
    glass_warm = hsv(45, 0.75, 0.98); glass = hsv(215, 0.45, 0.38)
    framed = rnd.random() < 0.75; floors = 2 if H > W * 0.75 or rnd.random() < 0.6 else 1
    base_y = H - 3                                   # ground line (leave room for step/plants)
    roof_h_px = int(H * (0.42 if floors == 2 else 0.5)); wall_top = roof_h_px
    eave = 2
    # ---------- walls ----------
    gf_top = wall_top + (base_y - wall_top) // 2 if floors == 2 else wall_top
    # ground floor: stone blocks (cluster texture)
    for y in range(gf_top, base_y):
        row = (y - gf_top) // 4; off = (row % 2) * 3
        for x in range(eave, W - eave):
            bx = (x + off) // 6; c = shade(stone, (((bx * 7 + row * 13) % 5) - 2) * 0.05)
            if (y - gf_top) % 4 == 3 or (x + off) % 6 == 5: c = shade(stone, -0.35)
            cv.px(x, y, c)
    # upper floor plaster + timber frame
    if floors == 2:
        for y in range(wall_top, gf_top):
            for x in range(eave, W - eave):
                n = (hash((x // 2, y // 2, name)) % 9 - 4) * 0.012
                cv.px(x, y, shade(plaster, n))
        if framed:
            cv.rect(eave, wall_top, W - eave, wall_top + 2, timber); cv.rect(eave, gf_top - 2, W - eave, gf_top, timber)
            bays = max(2, round((W - 2 * eave) / 22)); bw = (W - 2 * eave) / bays
            for i in range(bays + 1):
                x = int(eave + i * bw); cv.rect(x - 1, wall_top, x + 1, gf_top, timber)
            for i in range(bays):
                if rnd.random() < 0.5:
                    xa, xb = eave + i * bw, eave + (i + 1) * bw
                    for t in range(int(bw)):
                        yy = gf_top - 2 - (gf_top - wall_top - 2) * t / bw
                        cv.px(xa + t, yy, timber); cv.px(xa + t + 1, yy, timber)
        cv.rect(eave, gf_top, W - eave, gf_top + 1, shade(timber, -0.3))
    # rim light down the sunlit left edge, cool shade on the right edge
    cv.rect(eave, wall_top, eave + 1, base_y, shade(plaster if floors == 2 else stone, 0.35))
    cv.rect(W - eave - 2, wall_top, W - eave, base_y, shade(stone, -0.4))
    # ---------- windows ----------
    def window(cx, top, w, h, upper):
        cv.rect(cx - w // 2 - 1, top - 1, cx + w // 2 + 1, top + h + 1, shade(timber, -0.2))
        lit = rnd.random() < 0.45
        for yy in range(top, top + h):
            for xx in range(cx - w // 2, cx + w // 2):
                cv.px(xx, yy, shade(glass_warm if lit else glass, -0.15 * (yy - top) / h))
        cv.vline(cx, top, top + h, shade(timber, -0.1)); cv.hline(cx - w // 2, cx + w // 2, top + h // 2, shade(timber, -0.1))
        cv.px(cx - w // 2, top, shade(glass_warm if lit else glass, 0.5))
        sh = shade(hsv(rnd.choice([10, 120, 205, 30]), 0.5, 0.55), 0)  # shutters
        if rnd.random() < 0.8:
            for side in (-1, 1):
                x0 = cx + side * (w // 2 + 1) - (3 if side < 0 else 0)
                cv.rect(x0, top - 1, x0 + 3, top + h + 1, sh)
                for yy in range(top, top + h + 1, 2): cv.hline(x0, x0 + 3, yy, shade(sh, -0.3))
        if upper and rnd.random() < 0.7:  # flower box
            cv.rect(cx - w // 2 - 1, top + h + 1, cx + w // 2 + 1, top + h + 3, shade(timber, 0.1))
            for xx in range(cx - w // 2, cx + w // 2, 2):
                cv.px(xx, top + h, rnd.choice([hsv(355, 0.7, 0.9), hsv(48, 0.8, 0.98), hsv(300, 0.4, 0.9), hsv(0, 0, 1)]))
                cv.px(xx + 1, top + h, hsv(110, 0.6, 0.55))
    nwin = max(2, round((W - 2 * eave) / 26))
    xs = [int(eave + (i + 0.5) * (W - 2 * eave) / nwin) for i in range(nwin)]
    if floors == 2:
        for x in xs: window(x, wall_top + 3, 8, 9, True)
    door_x = xs[len(xs) // 2] if len(xs) % 2 else int(W / 2)
    for x in xs:
        if abs(x - door_x) > 9: window(x, gf_top + 4, 8, 8, False)
    # ---------- door, awning, lantern, sign ----------
    dw, dh = 10, min(16, base_y - gf_top - 3); dx0 = door_x - dw // 2
    cv.rect(dx0 - 1, base_y - dh - 1, dx0 + dw + 1, base_y, shade(stone, -0.45))
    for xx in range(dx0, dx0 + dw):
        for yy in range(base_y - dh, base_y):
            if yy < base_y - dh + 3 and abs(xx - door_x + 0.5) > (dw / 2) * math.sqrt(max(0, 1 - ((base_y - dh + 3 - yy) / 3) ** 2)): continue
            cv.px(xx, yy, shade(timber, 0.15 if (xx - dx0) % 3 else -0.15))
    cv.px(dx0 + dw - 2, base_y - dh // 2, hsv(45, 0.7, 0.9))
    cv.rect(dx0 - 2, base_y, dx0 + dw + 2, base_y + 2, shade(stone, 0.15))           # step
    if rnd.random() < 0.55:  # striped awning
        aw0, aw1, ay = dx0 - 4, dx0 + dw + 4, base_y - dh - 5
        col = rnd.choice([hsv(355, 0.75, 0.85), hsv(205, 0.6, 0.7), hsv(130, 0.5, 0.6)])
        for yy in range(ay, ay + 4):
            for xx in range(aw0 - (yy - ay), aw1 + (yy - ay)):
                cv.px(xx, yy, shade(col if ((xx - aw0) // 2) % 2 == 0 else hsv(40, 0.08, 0.97), -0.1 * (yy - ay)))
        for xx in range(aw0 - 4, aw1 + 4, 2): cv.px(xx, ay + 4, shade(col, -0.3))
    lx = dx0 + dw + 3; cv.rect(lx, base_y - dh, lx + 2, base_y - dh + 3, hsv(45, 0.85, 1.0)); cv.px(lx, base_y - dh - 1, shade(timber, -0.5))
    # ---------- roof: tile by tile ----------
    gables = []
    if W > 60 and rnd.random() < 0.8:
        k = 1 if W < 110 else 2
        gables = sorted(rnd.sample(range(1, 4), k)) if k < 3 else [1, 2]
    for y in range(0, roof_h_px + 1):
        t = y / roof_h_px; inset = int((1 - t) * W * 0.18)
        x0, x1 = inset, W - inset
        row = y // 4; off = (row % 2) * 3
        for x in range(x0, x1):
            tile = (x + off) // 6
            k = 0.25 * (1 - t) - 0.35 * t + ((tile * 31 + row * 17) % 7 - 3) * 0.035
            if (x + off) % 6 == 5 or y % 4 == 3: k -= 0.28
            elif y % 4 == 0: k += 0.12
            if (x - x0) < 2: k += 0.3                                   # rim light on the sunlit slope
            if (x1 - x) < 3: k -= 0.3
            c = shade(roof, k)
            if (tile * 13 + row * 7 + len(name)) % 173 == 0: c = shade(roof, -0.2) * 0.5 + hsv(95, 0.4, 0.45) * 0.5   # rare moss
            cv.px(x, y, c)
    cv.rect(int(W * 0.18), 0, W - int(W * 0.18), 1, shade(roof, -0.5))   # ridge
    cv.rect(0, roof_h_px, W, roof_h_px + 1, shade(roof, -0.55))         # eave shadow line
    # front gables (dormers) with timber framing, like the reference
    for gi, _g in enumerate(gables):
        gx = int(W * (gi + 1) / (len(gables) + 1)); gw = min(34, int(W * 0.32))
        top = int(roof_h_px * 0.15)
        for y in range(top, roof_h_px + 1):
            half = int(gw / 2 * (y - top) / (roof_h_px - top))
            for x in range(gx - half, gx + half + 1):
                edge = abs(x - gx) >= half - 1
                c = shade(roof, 0.3 if x < gx else -0.25) if edge else shade(plaster, (hash((x // 2, y // 2)) % 7 - 3) * 0.012)
                cv.px(x, y, c)
            if framed and y > top + 3: cv.px(gx, y, timber)
        if framed: cv.hline(gx - gw // 4, gx + gw // 4, top + (roof_h_px - top) // 2, timber)
        window(gx, top + (roof_h_px - top) // 2 + 2, 4, 5, False)
    # chimney
    if rnd.random() < 0.7:
        cx = int(W * rnd.choice([0.25, 0.7])); cv.rect(cx, 0, cx + 4, int(roof_h_px * 0.35), shade(stone, -0.05))
        cv.rect(cx - 1, 0, cx + 5, 2, shade(stone, -0.3))
    # ---------- set dressing at the base ----------
    def barrel(x):
        cv.rect(x, base_y - 5, x + 4, base_y + 1, shade(timber, 0.2)); cv.hline(x, x + 4, base_y - 4, shade(stone, -0.5)); cv.hline(x, x + 4, base_y - 1, shade(stone, -0.5))
        cv.hline(x, x + 4, base_y - 6, shade(timber, 0.45))
    def crate(x):
        cv.rect(x, base_y - 5, x + 5, base_y + 1, shade(timber, 0.35)); [cv.px(x + i, base_y - 5 + i, shade(timber, -0.2)) for i in range(5)]
    def plant(x):
        for i in range(-2, 3): cv.rect(x + i, base_y - 3 - (2 - abs(i)), x + i + 1, base_y + 1, hsv(110, 0.6, 0.5 + 0.05 * i))
        cv.px(x, base_y - 5, rnd.choice([hsv(355, 0.7, 0.9), hsv(48, 0.8, 0.98)]))
    for side in (0, 1):
        x = 3 if side == 0 else W - 9
        for _ in range(rnd.randint(1, 2)): rnd.choice([barrel, crate, plant])(x); x += 5 if side == 0 else -5
    # ---------- selective outline (selout): tinted dark edge, darker at the bottom ----------
    al = cv.a[..., 3] > 0
    edge = al & ~(np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1))
    for y, x in zip(*np.nonzero(edge)):
        cv.a[y, x, :3] = cv.a[y, x, :3] * (0.45 if y > H * 0.5 else 0.6)
    img = Image.fromarray(np.clip(cv.a, 0, 255).astype(np.uint8), 'RGBA')
    return img.resize((W * 3, H * 3), Image.NEAREST)

src = open(F).read()
rows = re.findall(r"^  (\w+): \{ src: require\('\.\./\.\./([^']+)'\), aspect: ([\d.]+)([^\n]*)", src, re.M)
widths = {}
for a, w in re.findall(r"\['(\w+)', [-\d.]+, [-\d.]+, ([\d.]+)\]", src.split('ART_SLOTS')[1]): widths.setdefault(a, float(w))
targets = [a for a in sys.argv[1:] if not a.startswith('--')] or [n for n, *_ in rows if n.startswith(('town_', 'home_cottage', 'home_wing'))]
done = 0
for name, path, aspect, rest in rows:
    if name not in targets or name not in widths: continue
    asp = float(aspect); w = widths[name]
    img = build(name, w, w * asp, random.Random(name))
    rel = f'assets/sprites/plan_art/proc/{name}.png'; img.save(os.path.join(ROOT, rel)); done += 1
    if '--wire' in sys.argv:
        newasp = round(img.size[1] / img.size[0], 3)
        src = re.sub(rf"^(  {name}: \{{ src: require\('[^']+'\), aspect: [\d.]+), code: require\('[^']+'\)(, codeAspect: [\d.]+)?",
                     rf"\1, code: require('../../{rel}'), codeAspect: {newasp}", src, flags=re.M)
if '--wire' in sys.argv: open(F, 'w').write(src)
print('procedural buildings', done)
