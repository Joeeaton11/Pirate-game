"""Render Tortuga as the game draws it in Art mode: the live jpg ground tiles, then buildings (ART_SLOTS)
and objects (OBJ_SLOTS) sorted by their foot y. Writes /tmp/rb/full.png (6 px per unit) and a 1/4 overview.
Usage: python3 tools/rebuild/render.py [crop x0 y0 x1 y1 name]...   (crops in world units)"""
import os, re, sys
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
X0, Y0, S = -620, -580, 6
OUT = '/tmp/rb'; os.makedirs(OUT, exist_ok=True)

CODE = os.environ.get('CODE') == '1'  # code look: code-drawn ground (git 02fe11b tiles, extracted to /tmp/codetiles) and code sprites
def ground():
    D = os.environ.get('CODETILES', '/tmp/codetiles') + '/' if CODE else os.path.join(ROOT, 'assets/sprites/tortuga_town/plan_tiles/' + ('fx/' if os.environ.get('FX', '1') == '1' else ''))
    im = Image.new('RGBA', (1860 * 4, 1680 * 4))
    for r in range(4):
        for c in range(4):
            im.paste(Image.open(D + f'tile_{r}_{c}.' + ('png' if CODE else 'jpg')).convert('RGBA'), (c * 1860, r * 1680))
    return im

def table(ts, name):
    src = open(os.path.join(ROOT, 'src/blueprint', ts)).read()
    files = {}
    for m in re.finditer(r"^  (\w+): \{ src: require\('\.\./\.\./([^']+)'\)([^\n]*)", src, re.M):
        c = re.search(r"code: require\('\.\./\.\./([^']+)'\)", m.group(3))
        f = c.group(1) if (CODE and c) else m.group(2)
        if os.environ.get('PBR') == '1' and os.path.exists('/tmp/pbr/' + f): f = '/tmp/pbr/' + f  # lit preview copies
        files[m.group(1)] = f
    slots = [(a, float(x), float(y), float(w)) for a, x, y, w in
             re.findall(r"\['(\w+)', ([-\d.]+), ([-\d.]+), ([-\d.]+)\]", src.split(name)[1])]
    return files, slots

def items():
    out = []
    tabs = [('artObjects.generated.ts', 'OBJ_SLOTS'), ('tortugaArtSlots.generated.ts', 'ART_SLOTS')]
    if os.environ.get('NOPLANTS') != '1' and os.path.exists(os.path.join(ROOT, 'src/blueprint/artPlants.generated.ts')): tabs.append(('artPlants.generated.ts', 'PLANT_SLOTS'))
    if os.environ.get('NOFENCES') != '1' and os.path.exists(os.path.join(ROOT, 'src/blueprint/artFences.generated.ts')): tabs.append(('artFences.generated.ts', 'FENCE_SLOTS'))
    for ts, name in tabs:
        files, slots = table(ts, name)
        for a, x, y, w in slots:
            if a in files: out.append((y, a, x, w, os.path.join(ROOT, files[a]), name))
    return sorted(out)

def render():
    base = ground(); cache = {}
    for y, a, x, w, f, _ in items():
        if f not in cache: cache[f] = Image.open(f).convert('RGBA')
        im = cache[f]
        W = max(1, round(w * S)); H = max(1, round(W * im.size[1] / im.size[0]))
        base.alpha_composite(im.resize((W, H), Image.NEAREST), (round((x - X0) * S - W / 2), round((y - Y0) * S - H)))
    return base

if __name__ == '__main__':
    full = render()
    full.convert('RGB').save(OUT + '/full.png')
    full.convert('RGB').resize((full.size[0] // 4, full.size[1] // 4), Image.LANCZOS).save(OUT + '/overview.jpg', quality=85)
    a = sys.argv[1:]
    while len(a) >= 5:
        x0, y0, x1, y1 = map(float, a[:4]); n = a[4]; a = a[5:]
        full.crop(tuple(int(v) for v in ((x0 - X0) * S, (y0 - Y0) * S, (x1 - X0) * S, (y1 - Y0) * S))).convert('RGB').save(f'{OUT}/{n}.jpg', quality=88)
    print('done')
