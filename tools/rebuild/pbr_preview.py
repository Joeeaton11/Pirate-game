"""PBR-style materials for the coded look (27 Dec 2026, user keywords: "PBR materials - make sure it follows our
designed art style"). Works per art pixel so the result stays crisp pixel art in the locked style:
- each coded sprite gets a height map (rounded from its silhouette plus fine detail from its shading) and normals;
- each pixel gets a material from its colour: roof tiles, plaster, stone, wood, foliage, metal, gold, cloth;
- light comes from the locked sun direction (upper left): diffuse + ambient + a specular highlight whose
  strength and tightness depend on the material (rough plaster barely shines, metal and gold do);
- the lit colour is snapped back to a few flat bands per material so it reads as hand-made pixel art.
Writes lit copies under /tmp/pbr/<same path>; the game's own files are not changed.
Usage: python3 pbr_preview.py   (then CODE=1 PBR=1 python3 render.py ...)"""
import os, re, glob, numpy as np, cv2
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = '/tmp/pbr'
L = np.array([-0.55, -0.6, 0.58]); L /= np.linalg.norm(L)          # sun: upper left, fairly high
V = np.array([0, 0, 1.0]); Hh = (L + V) / np.linalg.norm(L + V)
# material: (specular strength, shininess, ambient)
MAT = {'roof': (0.45, 14, 0.55), 'plaster': (0.08, 6, 0.62), 'stone': (0.12, 8, 0.55), 'wood': (0.1, 8, 0.55),
       'leaf': (0.06, 5, 0.6), 'metal': (0.7, 40, 0.45), 'gold': (0.9, 50, 0.5), 'cloth': (0.05, 4, 0.62),
       'water': (1.0, 40, 0.6), 'other': (0.15, 10, 0.58)}
def classify(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.int32); h, s, v = hsv[..., 0] * 2, hsv[..., 1], hsv[..., 2]
    m = np.full(h.shape, 'other', object)
    m[(s < 40) & (v > 170)] = 'plaster'; m[(s < 45) & (v <= 170)] = 'stone'; m[(s < 60) & (v < 90)] = 'metal'
    m[((h < 20) | (h > 340)) & (s > 90) & (v > 110)] = 'roof'; m[(h >= 200) & (h < 250) & (s > 70) & (v > 90)] = 'roof'
    m[(h >= 15) & (h < 40) & (s > 70) & (v < 190)] = 'wood'; m[(h >= 40) & (h < 60) & (s > 120) & (v > 180)] = 'gold'
    m[(h >= 70) & (h < 170) & (s > 60)] = 'leaf'; m[(h >= 170) & (h < 200) & (s > 60)] = 'water'
    m[(h >= 30) & (h < 60) & (s >= 40) & (s < 120) & (v > 190)] = 'cloth'
    return m
def light(rgba, sprite=True, step=18.0):
    a = rgba[..., 3].astype(np.float32) / 255; rgb = rgba[..., :3]
    lum = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    if sprite:
        inside = (a > 0.5).astype(np.uint8)
        d = cv2.distanceTransform(inside, cv2.DIST_L2, 3)
        height = np.sqrt(np.clip(d / 10, 0, 1)) * 2.0 + lum * 0.8      # rounded body + surface detail
    else:
        height = cv2.GaussianBlur(lum, (5, 5), 0) * 0.5     # ground: gentle relief only
    gx = cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3)
    n = np.dstack([-gx, -gy, np.ones_like(gx) * 2.2]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    mats = classify(rgb)
    out = rgb.astype(np.float32).copy()
    diff = np.clip(n @ L, 0, 1); spec = np.clip(n @ Hh, 0, 1)
    for name, (ks, sh, amb) in MAT.items():
        m = mats == name
        if not m.any(): continue
        flat = amb + (1 - amb) * L[2] * 1.25
        shade = (amb + (1 - amb) * diff[m] * 1.25) / flat     # a surface facing straight up keeps its designed colour
        lit = rgb[m].astype(np.float32) * shade[:, None] + 255 * ks * spec[m][:, None] ** sh
        out[m] = np.round(lit / step) * step                          # flat pixel-art bands
    res = rgba.copy(); res[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
    return res
def do_sprite(rel):
    src = os.path.join(ROOT, rel); im = cv2.imread(src, cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim < 3 or im.shape[2] != 4: return
    rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA); H, W = rgba.shape[:2]
    big = light(rgba)   # at the sprite's own resolution so none of its pixel detail is lost
    dst = os.path.join(OUT, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
    cv2.imwrite(dst, cv2.cvtColor(big, cv2.COLOR_RGBA2BGRA))
codes = set()
for ts in ('tortugaArtSlots.generated.ts', 'artObjects.generated.ts'):
    codes |= set(re.findall(r"code: require\('\.\./\.\./([^']+)'\)", open(os.path.join(ROOT, 'src/blueprint', ts)).read()))
for rel in sorted(codes): do_sprite(rel)
# ground: the coded tiles (extracted from git 02fe11b to /tmp/codetiles)
os.makedirs(OUT + '/codetiles', exist_ok=True)
for f in glob.glob('/tmp/codetiles/tile_*.png'):
    im = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB); H, W = im.shape[:2]
    rgba = np.dstack([im, np.full((H, W), 255, np.uint8)])
    big = light(rgba, sprite=False, step=6.0)   # ground tiles are already one pixel per art pixel
    cv2.imwrite(f"{OUT}/codetiles/{os.path.basename(f)}", cv2.cvtColor(big[..., :3], cv2.COLOR_RGB2BGR))
print('lit sprites', len(codes))
