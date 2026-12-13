"""Rebuild of the lost 'tidy' pass (Dec 2026): drop props that read as mess on the cleaned ground.
Rules: nothing on water except water things; no rubble; washing and loose yard clutter only right
beside a building; street furniture (lamps, signs) only on cobbles/docks; nothing standing inside a building.
Rewrites OBJ_SLOTS in src/blueprint/artObjects.generated.ts and prints what it removed."""
import re, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from ground_class import kind
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F = os.path.join(ROOT, 'src/blueprint/artObjects.generated.ts')
B = os.path.join(ROOT, 'src/blueprint/tortugaArtSlots.generated.ts')
WATER_OK = {'buoy', 'falls', 'skull_rock', 'wreck_mast', 'wreck_ship', 'pilings', 'crane', 'nets', 'boat', 'rowboat',
            'crab_trap_stack', 'lobster_pot', 'bollard'}
DROP = {'rubble', 'ruin_wall'}  # ruin_wall: flat grey boxes, replaced by the ruin buildings
YARD = {'washing', 'water_butt', 'woodpile', 'crates', 'barrels', 'barrel', 'sacks', 'rum_barrels', 'cart', 'powder_keg',
        'laundry_line', 'flowerpot', 'potted_palm', 'wheelbarrow', 'lean_to'}
STREET = {'lamp', 'lantern', 'wanted_poster', 'notice'}
src = open(F).read(); bsrc = open(B).read()
blds = [(float(x), float(y), float(w)) for a, x, y, w in re.findall(r"\['(\w+)', ([-\d.]+), ([-\d.]+), ([-\d.]+)\]", bsrc.split('ART_SLOTS')[1])]
def near_building(x, y, pad):
    for bx, by, bw in blds:
        d = bw * 0.62  # footprint depth behind the foot line
        if bx - bw / 2 - pad <= x <= bx + bw / 2 + pad and by - d - pad <= y <= by + pad: return True
    return False
def hugging_front(x, y):
    for bx, by, bw in blds:
        if bx - bw / 2 + 2 < x < bx + bw / 2 - 2 and by - 1 <= y <= by + 5: return True
    return False
def inside_building(x, y):
    for bx, by, bw in blds:
        if bx - bw / 2 + 1 < x < bx + bw / 2 - 1 and by - bw * 0.62 + 1 < y < by - 1: return True
    return False
head, rest = src.split('export const OBJ_SLOTS', 1)
m = re.match(r"(: \[string, number, number, number\]\[\] = )\[(.*?)\];", rest, re.S)
slots = re.findall(r"\['(\w+)', ([-\d.]+), ([-\d.]+), ([-\d.]+)\]", m.group(2))
keep, gone = [], collections.Counter()
for a, x, y, w in slots:
    X, Y = float(x), float(y); base = a.rsplit('_', 1)[0]; g = kind(X, Y)
    why = None
    if 306 < X < 462 and -422 < Y < -313: why = 'on the painted fort'
    elif 452 < X < 568 and -212 < Y < -122 and kind(X, Y) != 'grass': why = 'on the painted shipyard'
    elif base in DROP: why = 'rubble'
    elif g == 'water' and base not in WATER_OK: why = 'in water'
    elif base in YARD and not near_building(X, Y, 4): why = 'loose clutter'
    elif base in STREET and g not in ('cobble', 'wood'): why = 'street thing off street'
    elif inside_building(X, Y): why = 'inside building'
    elif base in ('palm', 'tree', 'jungle', 'dead_tree') and g == 'cobble': why = 'tree on street'
    elif base in ('palm', 'tree', 'jungle') and hugging_front(X, Y): why = 'tree covering a house front'
    if why: gone[(why, base)] += 1
    else: keep.append((a, x, y, w))
body = ', '.join(f"['{a}', {x}, {y}, {w}]" for a, x, y, w in keep)
open(F, 'w').write(head + 'export const OBJ_SLOTS' + m.group(1) + '[' + body + '];' + rest[m.end():])
print('kept', len(keep), 'of', len(slots))
for k, v in sorted(gone.items()): print(' ', k, v)
