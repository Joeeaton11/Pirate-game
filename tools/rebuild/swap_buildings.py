"""Rebuild (Dec 2026): put the paid Weave building art (recovered from the playtest) on the plots it was made for,
at the locked scale (stored 3x of 6 px per unit = 18 px per unit), and drop the old flat sprites that sat on top of
the painted fort, shipyard and Ropewalk (those are painted into the ground). Re-runnable."""
import re, os, sys
import numpy as np
from PIL import Image
def demag(im):
    """Leftover magenta from keying (in doorways and arches) becomes a dark shadow brown."""
    a = np.array(im.convert('RGBA')).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (np.minimum(r, b) > 50) & (g < 0.5 * np.minimum(r, b)) & (abs(r - b) < 70) & (a[..., 3] > 0)
    for c, v in enumerate((46, 32, 24)): a[..., c] = np.where(m, v, a[..., c])
    return Image.fromarray(a.astype(np.uint8), 'RGBA')
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F = os.path.join(ROOT, 'src/blueprint/tortugaArtSlots.generated.ts')
REC = os.path.join(ROOT, 'recovery/playtest_assets')
OUT = os.path.join(ROOT, 'assets/sprites/plan_art/v2'); os.makedirs(OUT, exist_ok=True)
SWAP = {
    'bld_tortuga_sugar_mill': 'f994710736', 'bld_tortuga_lucky_draw': 'c2d362e6c9',
    'bld_tortuga_le_vasseur_residence': '5f217b8707', 'bld_tortuga_netmenders_shed': 'ca812a2e8c',
    'bld_tortuga_tobacco_warehouse': '74776ff56f', 'home_barn': '8d663581f8', 'bld_tortuga_farmstead': 'f164e58095',
    'home_ringot_farmhouse_24x18_3': '094b74fb4c', 'bld_tortuga_smuggler_cache': 'bbd2d425b0',
    'bld_tortuga_hermit_hut': 'f64bef06d6', 'bld_tortuga_apothecary': '4c36624aae',
    'bld_tortuga_crossroads_shop': '9b90f8aea8', 'bld_tortuga_almshouse': 'd18d3b925f',
    'bld_tortuga_ruins': 'f059327542', 'home_ruined_chapel_22x15_1': 'b8dd9784e3', 'home_mission_ruin_24x18_4': '8f57c6dd16',
}
# Weave art made for the rebuild (13 Dec 2026), already snapped by tools/rebuild/key_snap.py
MADE = {'bld_tortuga_lighthouse_tower': ('lighthouse', 13.17), 'home_windmill': ('windmill', 35.33), 'bld_tortuga_old_watchtower': ('watchtower', 15.33), 'bld_tortuga_signal_post': ('signal_post', 16.17), 'home_ruined_house': ('ruin_cottage', 17), 'home_gatehouse_ruin': ('ruin_tower', 11), 'home_bell_tower': ('ruin_tower', 11)}  # ruin_tower: cut from the recovered ruin art
REMOVE = {'bld_tortuga_fort', 'home_powder_store_8x7_2', 'home_barracks', 'home_gate_tower',
          'bld_tortuga_shipyard', 'bld_tortuga_boatbuilder', 'bld_tortuga_shipwrights_slip', 'bld_tortuga_ropewalk'}
s = open(F).read()
for name, h in SWAP.items():
    im = demag(Image.open(os.path.join(REC, h + '.png'))); im = im.crop(im.getbbox())
    dst = f'assets/sprites/plan_art/v2/{name}.png'; im.save(os.path.join(ROOT, dst))
    w = round(im.size[0] / 18, 2); asp = round(im.size[1] / im.size[0], 3)
    s, n = re.subn(rf"^  {name}: \{{ src: require\('[^']+'\), aspect: [\d.]+ \}}",
                   f"  {name}: {{ src: require('../../{dst}'), aspect: {asp} }}", s, flags=re.M)
    assert n == 1, name
    s = re.sub(rf"\['{name}', ([-\d.]+), ([-\d.]+), [\d.]+\]", rf"['{name}', \1, \2, {w}]", s)
for prefix, (fname, w) in MADE.items():
    dst = f'assets/sprites/plan_art/v2/{fname}.png'; im = Image.open(os.path.join(ROOT, dst)); asp = round(im.size[1] / im.size[0], 3)
    s = re.sub(rf"^  ({prefix}\w*): \{{ src: require\('[^']+'\), aspect: [\d.]+ \}}",
               rf"  \1: {{ src: require('../../{dst}'), aspect: {asp} }}", s, flags=re.M)
    s = re.sub(rf"\['({prefix}\w*)', ([-\d.]+), ([-\d.]+), [\d.]+\]", rf"['\1', \2, \3, {w}]", s)
head, tail = s.split('export const ART_SLOTS', 1)
tail = re.sub(r"\['(\w+)', [-\d.]+, [-\d.]+, [\d.]+\],? ?", lambda m: '' if m.group(1) in REMOVE else m.group(0), tail)
tail = tail.replace(', ]', ']')
open(F, 'w').write(head + 'export const ART_SLOTS' + tail)
print('swapped', len(SWAP), 'removed', ', '.join(sorted(REMOVE)))

# objects (artObjects.generated.ts) with Weave art made for the rebuild
OBJ_MADE = {'skull_rock': ('skull_rock', 31)}
FO = os.path.join(ROOT, 'src/blueprint/artObjects.generated.ts'); so = open(FO).read()
for prefix, (fname, w) in OBJ_MADE.items():
    dst = f'assets/sprites/plan_art/v2/{fname}.png'; im = Image.open(os.path.join(ROOT, dst)); asp = round(im.size[1] / im.size[0], 3)
    so = re.sub(rf"^  ({prefix}\w*): \{{ src: require\('[^']+'\), aspect: [\d.]+ \}}",
                rf"  \1: {{ src: require('../../{dst}'), aspect: {asp} }}", so, flags=re.M)
    so = re.sub(rf"\['({prefix}\w*)', ([-\d.]+), ([-\d.]+), [\d.]+\]", rf"['\1', \2, \3, {w}]", so)
open(FO, 'w').write(so)
