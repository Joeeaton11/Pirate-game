"""Shrink big character renders onto the game's pixel grid (6 art px per world unit, stored 3x).
Usage: python3 pixelate.py INDIR OUTDIR HEIGHT_PX
Every frame uses the same scale and the same anchor (feet at the bottom centre of the render), so frames
never change size. Adds a 1 px dark outline like the painted sprites."""
import glob, os, sys
import numpy as np
from PIL import Image, ImageEnhance
from scipy.ndimage import binary_dilation

ind, outd, hp = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.makedirs(outd, exist_ok=True)
files = sorted(glob.glob(os.path.join(ind, '*.png')))
# one scale for everything, from the tallest standing frame (idle/walk south)
ref = [f for f in files if os.path.basename(f).startswith(('idle_s_0', 'walk_s_0'))] or files[:1]
a = np.asarray(Image.open(ref[0]))[..., 3] > 20
ys = np.nonzero(a.any(1))[0]; k = hp / (ys[-1] - ys[0] + 1)
W0 = Image.open(files[0]).width
S = max(8, int(round(W0 * k)))
OUTLINE = np.array([34, 20, 24])
for f in files:
    im = Image.open(f).convert('RGBA')
    rgb0 = ImageEnhance.Contrast(ImageEnhance.Color(im.convert('RGB')).enhance(1.2)).enhance(1.12)
    im = Image.merge('RGBA', (*rgb0.split(), im.split()[3]))
    sm = im.resize((S, S), Image.BOX)
    arr = np.asarray(sm).astype(np.float32)
    al = arr[..., 3] > 110
    rgb = Image.fromarray(arr[..., :3].astype(np.uint8)).quantize(32, method=Image.Quantize.MEDIANCUT).convert('RGB')
    rgb = np.asarray(rgb).copy()
    ol = binary_dilation(al, structure=np.ones((3, 3))) & ~al
    out = np.zeros((S, S, 4), np.uint8)
    out[al, :3] = rgb[al]; out[al, 3] = 255
    out[ol, :3] = OUTLINE; out[ol, 3] = 255
    o = Image.fromarray(out, 'RGBA')
    o.resize((S * 3, S * 3), Image.NEAREST).save(os.path.join(outd, os.path.basename(f)))
print('frames', len(files), 'canvas px', S)
