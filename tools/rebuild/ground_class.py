"""Classify the live ground under a world point: water, sand, grass, cobble, wood, other."""
import colorsys
from PIL import Image
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from render import ground, X0, Y0, S
_G = None
def g():
    global _G
    if _G is None: _G = ground().convert('RGB')
    return _G
def kind_rgb(r, gg, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, gg / 255, b / 255); h *= 360
    if s < 0.18: return 'cobble'
    if 160 <= h <= 220 and s > 0.3: return 'water'
    if 60 <= h < 160: return 'grass'
    if 30 <= h < 60 and v > 0.6 and s < 0.55: return 'sand'
    if 10 <= h < 45: return 'wood'
    return 'other'
def kind(x, y, rad=1.0):
    im = g(); px = int((x - X0) * S); py = int((y - Y0) * S); r = int(rad * S)
    votes = {}
    for dx in range(-r, r + 1, 2):
        for dy in range(-r, r + 1, 2):
            k = kind_rgb(*im.getpixel((min(im.size[0]-1, max(0, px + dx)), min(im.size[1]-1, max(0, py + dy)))))
            votes[k] = votes.get(k, 0) + 1
    return max(votes, key=votes.get)
