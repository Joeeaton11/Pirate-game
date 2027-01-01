"""Crisp pixel sprites from big renders. Usage: python3 pixelate3.py INDIR OUTDIR BLOCK [NCOL]
The render must be BLOCK times the target size. One shared palette for every frame (no colour flicker),
every art pixel takes ONE colour from its block (majority vote; dark detail like eyes and outlines wins if it
covers a good part of the block), then a 1 px dark outline. Stored 3x nearest like the other sprites."""
import glob, os, sys
import numpy as np
from PIL import Image, ImageEnhance
from scipy.ndimage import binary_dilation
ind, outd, B = sys.argv[1], sys.argv[2], int(sys.argv[3]); NCOL = int(sys.argv[4]) if len(sys.argv) > 4 else 28
os.makedirs(outd, exist_ok=True)
files = sorted(glob.glob(os.path.join(ind, '*.png')))
def prep(f):
    im = Image.open(f).convert('RGBA')
    rgb = ImageEnhance.Color(im.convert('RGB')).enhance(1.12)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.15)
    rgb = ImageEnhance.Brightness(rgb).enhance(1.06)
    return np.asarray(rgb), np.asarray(im)[..., 3]
# shared palette from a sample of all frames
samp = []
for f in files[:: max(1, len(files) // 12)]:
    rgb, a = prep(f); samp.append(rgb[a > 200][::7])
samp = np.concatenate(samp)
pal_img = Image.fromarray(samp.reshape(-1, 1, 3)).quantize(NCOL, method=Image.Quantize.MEDIANCUT)
pal = np.array(pal_img.getpalette()[:NCOL * 3]).reshape(-1, 3)
luma = pal @ np.array([0.3, 0.59, 0.11])
dark = luma < 32
OUT = np.array([30, 18, 20])
for f in files:
    rgb, a = prep(f)
    H, W = a.shape; h, w = H // B, W // B
    idx = np.asarray(Image.fromarray(rgb).quantize(palette=pal_img, dither=Image.Dither.NONE))
    idx = idx[:h * B, :w * B].reshape(h, B, w, B).transpose(0, 2, 1, 3).reshape(h, w, B * B)
    al = a[:h * B, :w * B].reshape(h, B, w, B).transpose(0, 2, 1, 3).reshape(h, w, B * B) > 128
    cov = al.mean(2)
    out = np.zeros((h, w, 4), np.uint8)
    for yy in range(h):
        for xx in range(w):
            if cov[yy, xx] < 0.45: continue
            v = idx[yy, xx][al[yy, xx]]
            cnt = np.bincount(v, minlength=NCOL)
            dk = cnt[dark].sum()
            if dk >= 0.45 * len(v): c = np.argmax(np.where(dark, cnt, -1))
            else: c = np.argmax(cnt)
            out[yy, xx, :3] = pal[c]; out[yy, xx, 3] = 255
    m = out[..., 3] > 0
    ol = binary_dilation(m, structure=np.ones((3, 3))) & ~m
    out[ol, :3] = OUT; out[ol, 3] = 255
    Image.fromarray(out).resize((w * 3, h * 3), Image.NEAREST).save(os.path.join(outd, os.path.basename(f)))
print('frames', len(files), 'size', w, h)
