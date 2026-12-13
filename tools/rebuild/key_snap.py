"""Key a flat-magenta Weave image and snap it to the locked pixel grid: W units wide at 6 px/unit,
limited palette, hard alpha, stored 3x nearest (18 px per unit). Usage: key_snap.py in.png out.png width_units"""
import sys, numpy as np
from PIL import Image
src, out, wu = sys.argv[1], sys.argv[2], float(sys.argv[3])
a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
alpha = 1 - np.clip(((r + b) / 2 - g - 60) / 120, 0, 1)
spill = np.minimum(r, b) - g; fix = (spill > 0) & (alpha < 1)
a[..., 0] = np.where(fix, r - spill * 0.6, r); a[..., 2] = np.where(fix, b - spill * 0.6, b)
im = Image.fromarray(np.dstack([np.clip(a, 0, 255), alpha * 255]).astype(np.uint8), 'RGBA')
im = im.crop(im.getbbox())
W = round(wu * 6); H = round(W * im.size[1] / im.size[0])
sm = im.resize((W, H), Image.LANCZOS)
al = np.asarray(sm)[..., 3]
rgb = sm.convert('RGB').quantize(48, method=Image.Quantize.MEDIANCUT).convert('RGB')
px = np.dstack([np.asarray(rgb), np.where(al > 128, 255, 0)]).astype(np.uint8)
s = Image.fromarray(px, 'RGBA'); s = s.crop(s.getbbox())
s.resize((s.size[0] * 3, s.size[1] * 3), Image.NEAREST).save(out)
print(out, s.size, 'units', s.size[0] / 6)
