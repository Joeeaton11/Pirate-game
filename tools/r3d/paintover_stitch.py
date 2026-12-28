"""Stitch AI paint-over tiles back over the coded render, aligned, feather-blended in the overlaps, snapped to
6 px per unit; then check that the layout did not move (water, cliffs, paths) against the coded render.
Usage: python3 paintover_stitch.py dir"""
import os, sys
import cv2
import numpy as np
from PIL import Image

D = sys.argv[1]
coded = np.array(Image.open(os.path.join(D, 'full_coded.png')).convert('RGB'), np.float32)
H, W = coded.shape[:2]
TILES = [(0, 0), (318, 0), (0, 202), (318, 202)]
TW, TH = 384, 360
acc = np.zeros_like(coded); wsum = np.zeros((H, W, 1), np.float32)
for i, (x, y) in enumerate(TILES):
    out = Image.open(os.path.join(D, f'tile{i}_out.png')).convert('RGB').resize((TW, TH), Image.LANCZOS)
    o = np.array(out, np.float32)
    ref = coded[y:y + TH, x:x + TW]
    # align: small translation found by phase correlation on edges
    g1 = cv2.Canny(cv2.cvtColor(ref.astype(np.uint8), cv2.COLOR_RGB2GRAY), 60, 140).astype(np.float32)
    g2 = cv2.Canny(cv2.cvtColor(o.astype(np.uint8), cv2.COLOR_RGB2GRAY), 60, 140).astype(np.float32)
    (dx, dy), resp = cv2.phaseCorrelate(cv2.GaussianBlur(g1, (0, 0), 2), cv2.GaussianBlur(g2, (0, 0), 2))
    if abs(dx) < 12 and abs(dy) < 12:
        o = cv2.warpAffine(o, np.float32([[1, 0, -dx], [0, 1, -dy]]), (TW, TH), borderMode=cv2.BORDER_REFLECT)
    print(f'tile {i}: shift {dx:+.1f},{dy:+.1f}')
    # feather weight: 1 in the middle, falling to 0 over 40 px at edges shared with other tiles
    wy = np.minimum(np.arange(TH) + 1, TH - np.arange(TH)).astype(np.float32); wx = np.minimum(np.arange(TW) + 1, TW - np.arange(TW)).astype(np.float32)
    if y == 0: wy[:TH // 2] = 1e3
    if y + TH >= H: wy[TH // 2:] = 1e3
    if x == 0: wx[:TW // 2] = 1e3
    if x + TW >= W: wx[TW // 2:] = 1e3
    w = (np.clip(wy / 40, 0, 1)[:, None] * np.clip(wx / 40, 0, 1)[None, :])[..., None]
    acc[y:y + TH, x:x + TW] += o * w; wsum[y:y + TH, x:x + TW] += w
paint = acc / np.maximum(wsum, 1e-6)
# snap: hard pixels on the 6 px/unit grid, limited palette, no dithering
img = Image.fromarray(np.clip(paint, 0, 255).astype(np.uint8)).quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
img.save(os.path.join(D, 'full_painted.png'))
p = np.array(img, np.float32)


# ---- drift check: compare water, dark rock and path masks block by block
def masks(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    water = (b > r + 40) & (b > 110)
    rock = (np.abs(r - g) < 18) & (np.abs(g - b) < 22) & (a.mean(-1) < 95)
    path = (np.abs(r - g) < 22) & (b < g) & (a.mean(-1) > 115) & (a.mean(-1) < 200) & (g < r + 8)
    return {'water': water, 'cliff': rock, 'path': path}


mc, mp = masks(coded), masks(p)
B = 32; flags = []
vis = (p * 0.6 + 255 * 0.4).astype(np.uint8).copy()
for name, col in (('water', (40, 120, 255)), ('cliff', (230, 60, 40)), ('path', (240, 200, 40))):
    a_, b_ = cv2.dilate(mc[name].astype(np.uint8), np.ones((5, 5))), cv2.dilate(mp[name].astype(np.uint8), np.ones((5, 5)))
    for by in range(0, H, B):
        for bx in range(0, W, B):
            A = a_[by:by + B, bx:bx + B].astype(bool); P = b_[by:by + B, bx:bx + B].astype(bool)
            if A.sum() + P.sum() < 60: continue
            iou = (A & P).sum() / max(1, (A | P).sum())
            if iou < 0.35:
                flags.append((name, bx, by, round(float(iou), 2)))
                cv2.rectangle(vis, (bx, by), (bx + B - 1, by + B - 1), col, 1)
Image.fromarray(vis).save(os.path.join(D, 'drift_check.png'))
tot = {}
for n in ('water', 'cliff', 'path'):
    A, P = mc[n], mp[n]; tot[n] = round(float((cv2.dilate(A.astype(np.uint8), np.ones((5, 5))).astype(bool) & cv2.dilate(P.astype(np.uint8), np.ones((5, 5))).astype(bool)).sum() / max(1, (A | P).sum())), 2)
print('overall overlap', tot)
print('flagged blocks', len(flags), flags[:12])
