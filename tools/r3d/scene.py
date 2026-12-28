"""Build simple 3D models (a town house and a palm) as triangle lists for raster.c, render them, and turn
the render into a game sprite: 6 art pixels per world unit, hard edges, dark outlines, target palette,
stored 3x nearest. Usage: python3 scene.py house|palm out.png"""
import math, os, struct, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
RASTER = '/tmp/raster'
SS = 4  # supersample


class Mesh:
    def __init__(s): s.tris = []; s.part = 0

    def newpart(s): s.part += 1; return s.part

    def tri(s, a, b, c, mat, part=None, na=None, nb=None, nc=None, uva=(0, 0), uvb=(0, 0), uvc=(0, 0)):
        if na is None:
            n = np.cross(np.subtract(b, a), np.subtract(c, a)); l = np.linalg.norm(n) or 1; n = n / l
            na = nb = nc = n
        s.tris.append(((a, na, uva), (b, nb, uvb), (c, nc, uvc), mat, s.part if part is None else part))

    def quad(s, a, b, c, d, mat, uv=None, part=None):  # a b c d around
        uv = uv or [(0, 0)] * 4
        p = s.newpart() if part is None else part
        s.tri(a, b, c, mat, p, uva=uv[0], uvb=uv[1], uvc=uv[2]); s.tri(a, c, d, mat, p, uva=uv[0], uvb=uv[2], uvc=uv[3])

    def box(s, x0, x1, y0, y1, z0, z1, mat, top=None, front=None):
        """axis box; visible faces only (+y front, +z top, +-x sides). uv in world units, v downward."""
        f = mat if front is None else front; t = mat if top is None else top
        s.quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), f, [(x0, -z1), (x1, -z1), (x1, -z0), (x0, -z0)])
        s.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), t, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        s.quad((x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), mat, [(-y1, -z1), (-y0, -z1), (-y0, -z0), (-y1, -z0)])
        s.quad((x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0), mat, [(y0, -z1), (y1, -z1), (y1, -z0), (y0, -z0)])

    def write(s, fn):
        with open(fn, 'wb') as f:
            f.write(struct.pack('i', len(s.tris)))
            for (a, b, c, mat, part) in s.tris:
                for p, n, uv in (a, b, c):
                    f.write(struct.pack('8f', *p, *n, *uv))
                f.write(struct.pack('2i', mat, part))


PLASTER, TIMBER, TILE, GLASS, SHUTTER, DOOR, STONE, AWNING, TRUNK, FROND, SILL, NUT, CRATE, FLOWER, IRON = range(15)

def barrel(m, cx, cy, r=0.9, h=1.9):
    p = m.newpart(); n = 10
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        def P(a, z): bul = 1 + 0.12 * math.sin(math.pi * z / h); return (cx + r * bul * math.cos(a), cy + r * bul * math.sin(a), z)
        for z0, z1 in ((0, h * 0.25), (h * 0.25, h * 0.75), (h * 0.75, h)):
            mat = IRON if abs(z0 - h * 0.25) < 1e-6 and False else CRATE
            A, B, C, D = P(a0, z0), P(a1, z0), P(a1, z1), P(a0, z1)
            na, nb = (math.cos(a0), math.sin(a0), 0), (math.cos(a1), math.sin(a1), 0)
            m.tri(A, B, C, CRATE, p, na, nb, nb, (k * 0.6, -z0 * 0.0 + k), (k * 0.6 + 0.6, k), (k * 0.6 + 0.6, k))
            m.tri(A, C, D, CRATE, p, na, nb, na, (k * 0.6, k), (k * 0.6 + 0.6, k), (k * 0.6, k))
    for z in (h * 0.22, h * 0.78):  # iron hoops
        m.box(cx - r * 1.1, cx + r * 1.1, cy + r * 0.9, cy + r * 1.12, z - 0.1, z + 0.1, IRON)
    top = m.newpart()
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        m.tri((cx, cy, h), (cx + r * math.cos(a0), cy + r * math.sin(a0), h), (cx + r * math.cos(a1), cy + r * math.sin(a1), h), CRATE, top, uva=(0, 0), uvb=(0, 0.3), uvc=(0, 0.3))


def crate(m, x0, y0, s, z0=0.0):
    m.box(x0, x0 + s, y0 - s, y0, z0, z0 + s * 0.9, CRATE)
    m.box(x0, x0 + s, y0, y0 + 0.08, z0, z0 + 0.25, TIMBER); m.box(x0, x0 + s, y0, y0 + 0.08, z0 + s * 0.9 - 0.25, z0 + s * 0.9, TIMBER)
    m.box(x0, x0 + 0.22, y0, y0 + 0.08, z0, z0 + s * 0.9, TIMBER); m.box(x0 + s - 0.22, x0 + s, y0, y0 + 0.08, z0, z0 + s * 0.9, TIMBER)



def window(m, cx, z0, w, h, y, shutters=True):
    """a framed window on a +y wall at depth y: frame, glass with mullion, sill, optional open shutters."""
    x0, x1 = cx - w / 2, cx + w / 2
    m.box(x0 - 0.3, x1 + 0.3, y, y + 0.35, z0 + h, z0 + h + 0.3, TIMBER)        # lintel
    m.box(x0 - 0.3, x0, y, y + 0.35, z0 - 0.2, z0 + h, TIMBER); m.box(x1, x1 + 0.3, y, y + 0.35, z0 - 0.2, z0 + h, TIMBER)
    m.quad((x0, y + 0.13, z0 + h), (x1, y + 0.13, z0 + h), (x1, y + 0.13, z0), (x0, y + 0.13, z0), GLASS,
           [(0, 0), (2, 0), (2, 2), (0, 2)])
    m.box(cx - 0.1, cx + 0.1, y, y + 0.2, z0, z0 + h, TIMBER)
    m.box(x0, x1, y, y + 0.2, z0 + h / 2 - 0.08, z0 + h / 2 + 0.08, TIMBER)
    m.box(x0 - 0.45, x1 + 0.45, y, y + 0.45, z0 - 0.45, z0 - 0.2, SILL)
    if shutters:
        sw = w / 2 + 0.1
        m.box(x0 - 0.3 - sw, x0 - 0.3, y, y + 0.18, z0 - 0.1, z0 + h + 0.1, SHUTTER)
        m.box(x1 + 0.3, x1 + 0.3 + sw, y, y + 0.18, z0 - 0.1, z0 + h + 0.1, SHUTTER)


def house():
    m = Mesh()
    W2, D = 8.0, 14.0        # half width, depth
    J = 0.6                  # upper floor jetty
    m.box(-W2, W2, -D, 0, 0, 1.2, STONE)                         # footing
    PLASTER_ = PLASTER
    m.box(-W2 + 0.2, W2 - 0.2, -D, -0.2, 1.2, 8.0, PLASTER_)      # ground floor
    m.box(-W2, W2, -D, J, 8.0, 15.0, PLASTER_)                    # upper floor (jettied)
    # timber frame
    for x in (-W2 + 0.2, W2 - 0.9):
        m.box(x, x + 0.7, -0.4, 0.0, 1.2, 8.0, TIMBER)
    m.box(-W2, W2, -0.3, J + 0.15, 7.6, 8.3, TIMBER)              # floor beam
    m.box(-W2, W2, J, J + 0.12, 14.6, 15.0, TIMBER)               # wall plate
    for x in (-W2, W2 - 0.6):
        m.box(x, x + 0.6, J, J + 0.12, 8.3, 14.6, TIMBER)
    for sgn in (-1, 1):  # curved-looking braces as two straight pieces
        xa = sgn * (W2 - 0.6)
        for k in range(2):
            za, zb = 8.3 + k * 2.6, 8.3 + (k + 1) * 2.6
            xb = xa - sgn * (1.0 + 0.6 * k); xc = xb - sgn * (0.6 + 0.8 * k)
            m.quad((min(xa, xb), J + 0.13, za + 0.5), (max(xa, xb), J + 0.13, za + 0.5), (max(xb, xc), J + 0.13, zb), (min(xb, xc), J + 0.13, zb), TIMBER) if False else None
        # simple diagonal brace: thin parallelogram
        x_out, x_in = sgn * (W2 - 0.6), sgn * (W2 - 3.4)
        m.quad((x_out, J + 0.13, 9.0), (x_out - sgn * 0.6, J + 0.13, 9.0), (x_in - sgn * 0.6, J + 0.13, 14.6), (x_in, J + 0.13, 14.6), TIMBER)
    # gable (front triangle) and its barge boards
    R = 23.0
    m.tri((-W2, J, 15.0), (W2, J, 15.0), (0, J, R), PLASTER_, m.newpart(), uva=(-W2, -15), uvb=(W2, -15), uvc=(0, -R))
    OV = 0.8
    for sgn in (-1, 1):
        ex = sgn * (W2 + OV); ez = 15.0 - OV * (R - 15) / W2
        # roof slope: from eave line (x=ex,z=ez) up to ridge (0,R), running back along y
        slope = math.hypot(ex, R - ez)
        a, b = (ex, J + 1.0, ez), (0, J + 1.0, R)
        c, d = (0, -D - 0.8, R), (ex, -D - 0.8, ez)
        if False:  # sampled painted tiles (mushy when mirror-tiled; procedural tiles in the painted palette instead): texture x across the slope, y along the ridge
            m.quad(b, a, d, c, 41, [(0, (J + 1) * 0.5), (slope * 0.75 * sgn, (J + 1) * 0.5), (slope * 0.75 * sgn, (-D - 0.8) * 0.5), (0, (-D - 0.8) * 0.5)])
        else:
            m.quad(b, a, d, c, TILE, [(J + 1, 0), (J + 1, slope), (-D - 0.8, slope), (-D - 0.8, 0)])
        # barge board along the front edge of the slope
        th = 0.55
        m.quad((0, J + 1.05, R + 0.25), (ex, J + 1.05, ez + 0.25), (ex, J + 1.05, ez - th), (0, J + 1.05, R - th), TIMBER)
    m.box(-0.3, 0.3, -D - 0.8, J + 1.1, R - 0.1, R + 0.5, TILE, top=TILE)   # ridge cap
    # chimney through the right slope
    m.box(3.0, 5.0, -10.5, -8.5, 15.0, 25.5, STONE)
    m.box(2.8, 5.2, -10.7, -8.3, 25.5, 26.1, SILL)
    # upper windows + gable window
    window(m, -4.0, 10.2, 2.4, 3.0, J + 0.12)
    window(m, 4.0, 10.2, 2.4, 3.0, J + 0.12)
    window(m, 0.0, 16.8, 1.6, 2.0, J + 0.02, shutters=False)
    # ground floor: shop window (left) under an awning, door (right)
    yw = -0.2
    m.box(-7.0, -0.6, yw, yw + 0.15, 2.0, 6.4, TIMBER)
    m.quad((-6.6, yw + 0.16, 6.0), (-1.0, yw + 0.16, 6.0), (-1.0, yw + 0.16, 2.6), (-6.6, yw + 0.16, 2.6), GLASS, [(0, 0), (4, 0), (4, 3), (0, 3)])
    for x in (-4.73, -2.87):
        m.box(x - 0.1, x + 0.1, yw, yw + 0.3, 2.6, 6.0, TIMBER)
    m.box(-7.3, -0.3, yw, yw + 0.8, 1.6, 2.1, SILL)                 # stall board
    m.box(1.6, 5.4, yw, yw + 0.15, 1.2, 6.6, TIMBER)                 # door frame
    m.quad((2.0, yw + 0.16, 6.2), (5.0, yw + 0.16, 6.2), (5.0, yw + 0.16, 1.2), (2.0, yw + 0.16, 1.2), DOOR, [(0, 0), (3, 0), (3, 5), (0, 5)])
    m.box(1.4, 5.6, 0, 0.9, 0.0, 0.6, STONE)                         # step
    # striped awning over the shop window
    m.quad((-7.4, yw + 0.2, 7.3), (-0.2, yw + 0.2, 7.3), (-0.2, 3.0, 5.9), (-7.4, 3.0, 5.9), AWNING,
           [(-7.4, 0), (-0.2, 0), (-0.2, 1), (-7.4, 1)])
    m.quad((-7.4, 3.0, 5.9), (-0.2, 3.0, 5.9), (-0.2, 3.05, 4.9), (-7.4, 3.05, 4.9), 17,
           [(-7.4, 0), (-0.2, 0), (-0.2, 1), (-7.4, 1)])
    # flower boxes under the upper windows, crates and a barrel by the door
    for cx in (-4.0, 4.0):
        m.box(cx - 1.6, cx + 1.6, J + 0.1, J + 0.9, 9.2, 9.75, CRATE)
        m.box(cx - 1.5, cx + 1.5, J + 0.15, J + 0.85, 9.75, 10.7, FLOWER, top=FLOWER)
    crate(m, 5.6, 2.4, 2.2); crate(m, 5.9, 2.1, 1.6, 1.98)
    barrel(m, -7.4, 1.6, 1.1, 2.3)
    crate(m, -0.2, 3.0, 1.8)
    return m



def kit_house(seed, width=20.0, depth=10.0, floors=2, roof='side', shutter=4, door=5, plaster=None, chimney=-5.0, awning=False, props=True):
    """kitbashed house: the same parts kit (walls, timber bands, windows, door, roof, chimney, props) in new combinations"""
    m = Mesh(); rnd = np.random.default_rng(seed)
    W2, D = width / 2, depth
    PL = plaster if plaster is not None else PLASTER
    fh = 6.8; top = 1.2 + fh * floors
    m.box(-W2, W2, -D, 0, 0, 1.2, STONE)
    m.box(-W2 + 0.15, W2 - 0.15, -D, -0.15, 1.2, top, PL)
    for f in range(1, floors):  # timber floor bands
        z = 1.2 + fh * f; m.box(-W2, W2, -0.25, 0.1, z - 0.35, z + 0.3, TIMBER)
    m.box(-W2, W2, -0.25, 0.1, top - 0.35, top, TIMBER)
    for x in (-W2, W2 - 0.6): m.box(x, x + 0.6, -0.3, 0.05, 1.2, top, TIMBER)   # corner posts
    nwin = max(2, int(width // 6))
    xs_ = np.linspace(-W2 + width / (2 * nwin), W2 - width / (2 * nwin), nwin)
    for f in range(1, floors):
        for x in xs_: window(m, float(x), 1.2 + fh * f + 1.7, 2.2, 2.9, -0.15 + 0.12, shutters=True)
    # shutters recoloured by swapping the shutter material on the last few boxes
    if shutter != 4:
        m.tris = [(a, b, c, (shutter if mat == 4 else mat), p) for (a, b, c, mat, p) in m.tris]
    dx = float(rnd.choice([-1, 1])) * (W2 * 0.35)
    m.box(dx - 2.0, dx + 2.0, -0.15, 0.0, 1.2, 6.6, TIMBER)
    m.quad((dx - 1.6, 0.01, 6.2), (dx + 1.6, 0.01, 6.2), (dx + 1.6, 0.01, 1.2), (dx - 1.6, 0.01, 1.2), door, [(0, 0), (3, 0), (3, 5), (0, 5)])
    m.box(dx - 2.2, dx + 2.2, 0, 0.9, 0.0, 0.6, STONE)
    for x in xs_:
        if abs(x - dx) > 3.5: window(m, float(x), 3.0, 2.2, 2.6, -0.03, shutters=True)
    OV = 0.9
    if roof == 'side':   # ridge runs left-right; the front slope faces the camera
        R = top + depth * 0.55; ry = -D / 2
        for yy0, yy1, sgn in ((ry, OV, 1), (ry, -D - OV, -1)):
            ez = top - OV * (R - top) / (D / 2)
            a, b = (-W2 - OV, yy1, ez), (W2 + OV, yy1, ez); c, d = (W2 + OV, ry, R), (-W2 - OV, ry, R)
            L = math.hypot(yy1 - ry, R - ez)
            m.quad(d, c, b, a, TILE, [(-W2 - OV, 0), (W2 + OV, 0), (W2 + OV, L), (-W2 - OV, L)])
        m.box(-W2 - OV, W2 + OV, ry - 0.3, ry + 0.3, R - 0.1, R + 0.45, TILE)
        m.quad((-W2 - OV, OV + 0.02, top - OV * (R - top) / (D / 2) + 0.05), (W2 + OV, OV + 0.02, top - OV * (R - top) / (D / 2) + 0.05),
               (W2 + OV, OV + 0.02, top - OV * (R - top) / (D / 2) - 0.45), (-W2 - OV, OV + 0.02, top - OV * (R - top) / (D / 2) - 0.45), TIMBER)
        cz0 = top; cy = ry - 1.5
    else:                # front gable
        R = top + W2 * 0.95
        m.tri((-W2, 0.0, top), (W2, 0.0, top), (0, 0.0, R), PL, m.newpart(), uva=(-W2, -top), uvb=(W2, -top), uvc=(0, -R))
        for sgn in (-1, 1):
            ex = sgn * (W2 + OV); ez = top - OV * (R - top) / W2; L = math.hypot(ex, R - ez)
            m.quad((0, 0.9, R), (ex, 0.9, ez), (ex, -D - OV, ez), (0, -D - OV, R), TILE, [(0.9, 0), (0.9, L), (-D - OV, L), (-D - OV, 0)])
            m.quad((0, 0.95, R + 0.25), (ex, 0.95, ez + 0.25), (ex, 0.95, ez - 0.5), (0, 0.95, R - 0.5), TIMBER)
        window(m, 0.0, top + 1.0, 1.4, 1.8, 0.02, shutters=False)
        cz0 = top; cy = -D * 0.6
    m.box(chimney - 1.0, chimney + 1.0, cy - 1.0, cy + 1.0, cz0, R + 2.4, STONE)
    m.box(chimney - 1.2, chimney + 1.2, cy - 1.2, cy + 1.2, R + 2.4, R + 3.0, SILL)
    if awning:
        ax0 = -W2 + 0.6 if dx > 0 else 0.8; ax1 = ax0 + W2 - 1.4
        m.quad((ax0, 0.1, 6.9), (ax1, 0.1, 6.9), (ax1, 2.6, 5.7), (ax0, 2.6, 5.7), AWNING, [(ax0, 0), (ax1, 0), (ax1, 1), (ax0, 1)])
        m.quad((ax0, 2.6, 5.7), (ax1, 2.6, 5.7), (ax1, 2.65, 4.8), (ax0, 2.65, 4.8), 17, [(ax0, 0), (ax1, 0), (ax1, 1), (ax0, 1)])
    if props:
        for k in range(int(rnd.integers(1, 4))):
            px = float(rnd.uniform(-W2 + 1.5, W2 - 2.5))
            if abs(px - dx) < 3: continue
            if rnd.random() < 0.5: crate(m, px, 1.9, float(rnd.uniform(1.4, 2.0)))
            else: barrel(m, px, 1.4, 1.0, 2.1)
    return m



def disc(m, c, r, axis, mat, n=12, part=None):
    """flat disc facing +axis ('y' or 'x'), uv = local coords / r"""
    c = np.array(c, float); q = part or m.newpart()
    e1, e2 = (np.array([1.0, 0, 0]), np.array([0, 0, 1.0])) if axis == 'y' else (np.array([0, 1.0, 0]), np.array([0, 0, 1.0]))
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        A = c + r * (e1 * math.cos(a0) + e2 * math.sin(a0)); B = c + r * (e1 * math.cos(a1) + e2 * math.sin(a1))
        m.tri(tuple(c), tuple(A), tuple(B), mat, q, uva=(0, 0), uvb=(math.cos(a0), math.sin(a0)), uvc=(math.cos(a1), math.sin(a1)))


def fence(length, along='x'):
    m = Mesh(); n = max(2, int(length / 0.55))
    for i in range(n):
        t = -length / 2 + (i + 0.5) * length / n
        if along == 'x': m.box(t - 0.18, t + 0.18, -0.1, 0.1, 0, 1.7 + 0.15 * (i % 2), 12, front=12)
        else: m.box(-0.1, 0.1, t - 0.18, t + 0.18, 0, 1.7 + 0.15 * (i % 2), 12)
    for z in (0.5, 1.25):
        if along == 'x': m.box(-length / 2, length / 2, 0.1, 0.22, z, z + 0.22, TIMBER)
        else: m.box(0.1, 0.22, -length / 2, length / 2, z, z + 0.22, TIMBER)
    return m


def well():
    m = Mesh(); rnd = np.random.default_rng(3)
    cyl(m, (0, 0, 0), (0, 0, 1.6), 1.4, 1.4, STONE, 12)
    disc(m, (0, 0, 1.61), 1.1, 'z', 14) if False else m.box(-1.0, 1.0, -1.0, 1.0, 1.4, 1.62, GLASS)
    for x in (-1.3, 1.1): m.box(x, x + 0.2, -0.1, 0.1, 1.5, 4.0, TIMBER)
    m.box(-1.4, 1.4, -0.05, 0.05, 3.4, 3.6, TIMBER)
    for sgn in (-1, 1):
        m.quad((-1.8, 0, 4.6), (1.8, 0, 4.6), (1.8, sgn * 1.4, 3.7), (-1.8, sgn * 1.4, 3.7), TILE, [(0, 0), (3.6, 0), (3.6, 1.7), (0, 1.7)])
    m.box(-0.3, 0.3, -0.3, 0.3, 2.2, 2.8, CRATE)
    return m


def woodpile():
    m = Mesh()
    for row, (n, z) in enumerate(((5, 0.45), (4, 1.25), (3, 2.05))):
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.85
            cyl(m, (x, -1.6, z), (x, 0.0, z), 0.42, 0.42, CRATE, 8)
            disc(m, (x, 0.01, z), 0.42, 'y', 23, 8)
    return m


def cart():
    m = Mesh()
    m.box(-2.2, 2.2, -1.2, 1.2, 1.2, 1.9, CRATE)
    m.box(-2.2, 2.2, 1.2, 1.35, 1.9, 2.5, CRATE); m.box(-2.2, 2.2, -1.35, -1.2, 1.9, 2.5, CRATE)
    disc(m, (-0.6, 1.45, 1.0), 1.0, 'y', 23, 10)
    m.box(2.2, 4.6, -0.12, 0.12, 1.3, 1.5, TIMBER)
    for i, (x, z) in enumerate(((-1.2, 2.4), (0.0, 2.5), (1.1, 2.3))): crate(m, x - 0.55, 0.5, 1.1, 1.9) if i != 1 else barrel(m, x, 0.0, 0.6, 1.2)
    return m


def washing():
    m = Mesh()
    for x in (-3.0, 3.0): m.box(x - 0.12, x + 0.12, -0.12, 0.12, 0, 3.6, TIMBER)
    m.box(-3.0, 3.0, -0.03, 0.03, 3.3, 3.38, TIMBER)
    for x0, x1, mat in ((-2.6, -1.3, PLASTER), (-1.1, 0.2, 20), (0.4, 1.4, AWNING), (1.6, 2.6, PLASTER)):
        m.quad((x0, 0.05, 3.3), (x1, 0.05, 3.3), (x1, 0.08, 1.9), (x0, 0.08, 1.9), mat, [(x0, 0), (x1, 0), (x1, 1), (x0, 1)])
    return m


def lamp():
    m = Mesh()
    m.box(-0.13, 0.13, -0.13, 0.13, 0, 4.2, TIMBER)
    m.box(-0.13, 0.9, -0.08, 0.08, 4.0, 4.15, TIMBER)
    m.box(0.45, 1.05, -0.3, 0.3, 3.0, 3.8, 25); m.box(0.4, 1.1, -0.35, 0.35, 3.8, 3.98, TIMBER)
    return m


def vegbed(w=4.0, d=2.4):
    m = Mesh()
    m.box(-w / 2, w / 2, -d, 0, 0, 0.55, CRATE, top=26)
    return m


def palm():
    m = Mesh()
    rnd = np.random.default_rng(4)
    segs, sides, Hh = 12, 8, 15.0
    lean = np.array([2.6, -0.8])
    pts = []
    for i in range(segs + 1):
        t = i / segs
        off = lean * (t ** 1.6)
        pts.append((off[0], off[1], Hh * t, 1.0 - 0.4 * t))
    p = m.newpart()
    for i in range(segs):
        (xa, ya, za, ra), (xb, yb, zb, rb) = pts[i], pts[i + 1]
        for k in range(sides):
            a0, a1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
            def P(x, y, z, r, a): return (x + r * math.cos(a), y + r * math.sin(a), z)
            def N(a): return (math.cos(a), math.sin(a), 0.0)
            A, B, C, Dd = P(xa, ya, za, ra, a0), P(xa, ya, za, ra, a1), P(xb, yb, zb, rb, a1), P(xb, yb, zb, rb, a0)
            va, vb = za, zb
            m.tri(A, B, C, TRUNK, p, N(a0), N(a1), N(a1), (k, va), (k + 1, va), (k + 1, vb))
            m.tri(A, C, Dd, TRUNK, p, N(a0), N(a1), N(a0), (k, va), (k + 1, vb), (k, vb))
    top = np.array(pts[-1][:3])
    # coconuts
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        c = top + np.array([0.6 * math.cos(a), 0.6 * math.sin(a), -0.5])
        q = m.newpart(); r = 0.5
        verts = [c + r * np.array(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        for i, j, kk in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
            A, B, C = verts[i], verts[j], verts[kk]
            m.tri(tuple(A), tuple(B), tuple(C), NUT, q, tuple((A - c) / r), tuple((B - c) / r), tuple((C - c) / r))
    # fronds: drooping V-folded strips
    fronds = [(2 * math.pi * f / 9 + 0.2, rnd.uniform(7.0, 8.2), rnd.uniform(0.4, 0.9), 3.6) for f in range(9)]
    fronds += [(2 * math.pi * f / 7 + 0.55, rnd.uniform(5.0, 6.0), rnd.uniform(1.6, 2.3), 1.8) for f in range(7)]
    for a, L, rise, sag in fronds:
        a += rnd.uniform(-0.12, 0.12); halfw = 1.55
        d = np.array([math.cos(a), math.sin(a), 0.0]); side = np.array([-math.sin(a), math.cos(a), 0.0])
        q = m.newpart()
        n = 12; rows = []
        for i in range(n + 1):
            s_ = i / n
            c = top + d * (L * s_) + np.array([0, 0, rise * 4 * s_ * (1 - s_) * 1.2 - sag * s_ * s_])
            fold = 0.4 * math.sin(math.pi * min(1, s_ * 1.2))
            rows.append((c + side * halfw - np.array([0, 0, fold]), c, c - side * halfw - np.array([0, 0, fold])))
        for i in range(n):
            s0, s1 = i / n, (i + 1) / n
            for j, (u0, u1) in enumerate(((-1, 0), (0, 1))):
                A, B, C, Dd = rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]
                m.tri(tuple(A), tuple(B), tuple(C), FROND, q, uva=(u0, s0), uvb=(u1, s0), uvc=(u1, s1))
                m.tri(tuple(A), tuple(C), tuple(Dd), FROND, q, uva=(u0, s0), uvb=(u1, s1), uvc=(u0, s1))
    return m


def write_tex(name, img):
    img = img.convert('RGB'); open(f'/tmp/t_{name}.rgb', 'wb').write(img.tobytes())
    open(f'/tmp/t_{name}.hdr', 'w').write(f'{img.width} {img.height}\n'); return f'/tmp/t_{name}'


def house_textures():
    """texture sampling: roof tiles and plaster cut from the painted town house, at 6 px per unit"""
    t = Image.open(os.path.join(ROOT, 'assets/recovered/town_1.png')).convert('RGB')
    t = t.resize((t.width // 3, t.height // 3), Image.NEAREST)
    roof = write_tex('roof', t.crop((82, 36, 97, 58)))
    plaster = write_tex('plaster', t.crop((21, 86, 29, 128)))
    return f'{plaster}:6,{roof}:6'


def ico(m, c, r, mat, rnd, sub=2, flat=False, amp=0.1):
    """displaced icosphere (displacement mapping): a lumpy leaf clump"""
    t = (1 + 5 ** 0.5) / 2
    V = [np.array(v, float) for v in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    V = [v / np.linalg.norm(v) for v in V]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        nf = []; cache = {}
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache: v = V[a] + V[b]; V.append(v / np.linalg.norm(v)); cache[k] = len(V) - 1
            return cache[k]
        for a, b, cc in F:
            ab, bc, ca = mid(a, b), mid(b, cc), mid(cc, a); nf += [(a, ab, ca), (b, bc, ab), (cc, ca, bc), (ab, bc, ca)]
        F = nf
    ph = rnd.uniform(0, 100)
    disp = [1 + amp * (math.sin(v[0] * 4.1 + ph) * math.sin(v[1] * 3.7 + ph * 0.7) * math.sin(v[2] * 4.6 + 1.3)) for v in V]
    P = [tuple(c + v * r * d * np.array([1, 1, 0.8])) for v, d in zip(V, disp)]
    q = m.newpart()
    for a, b, cc in F:
        uv = lambda i: (P[i][0] + P[i][2] * 0.7, P[i][1] + P[i][2] * 0.7)
        if flat: m.tri(P[a], P[b], P[cc], mat, q, uva=uv(a), uvb=uv(b), uvc=uv(cc))
        else: m.tri(P[a], P[b], P[cc], mat, q, tuple(V[a]), tuple(V[b]), tuple(V[cc]), uv(a), uv(b), uv(cc))


def cyl(m, a, b, ra, rb, mat, sides=7):
    a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d)
    e1 = np.cross(d, [0.3, 0.2, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
    q = m.newpart()
    for k in range(sides):
        a0, a1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        n0 = e1 * math.cos(a0) + e2 * math.sin(a0); n1 = e1 * math.cos(a1) + e2 * math.sin(a1)
        A, B, C, D = a + n0 * ra, a + n1 * ra, b + n1 * rb, b + n0 * rb
        m.tri(tuple(A), tuple(B), tuple(C), mat, q, tuple(n0), tuple(n1), tuple(n1), (k, a[2]), (k + 1, a[2]), (k + 1, b[2]))
        m.tri(tuple(A), tuple(C), tuple(D), mat, q, tuple(n0), tuple(n1), tuple(n0), (k, a[2]), (k + 1, b[2]), (k, b[2]))


def lsystem_tree(seed=1, iters=3):
    """L-system tree: rewrite A -> F[+A][-A](/A), interpret with a 3D turtle; roots flare at the base, leaf clumps on the tips"""
    m = Mesh(); rnd = np.random.default_rng(seed)
    s_ = 'RA'
    for _ in range(iters):
        out = []
        for ch in s_:
            if ch == 'A': out.append(str(rnd.choice(['F[+A][-A]', 'F[+A][-A][/A]', 'F[+A]F[-A]', 'F[+A][-A][^A]'])))
            elif ch == 'F': out.append('F' if rnd.random() < 0.6 else 'FF')
            else: out.append(ch)
        s_ = ''.join(out)
    stack = []; pos = np.zeros(3); d = np.array([0.04, 0.0, 1.0]); d /= np.linalg.norm(d); L, r, depth = 2.3, 1.35, 0; tips = []
    def turn(d, ang, tilt):
        side = np.array([math.cos(ang), math.sin(ang), 0.0]); nd = d * math.cos(tilt) + side * math.sin(tilt)
        nd[2] = abs(nd[2]) * 0.85 + 0.2; return nd / np.linalg.norm(nd)
    yaw = rnd.uniform(0, 6.28)
    for ch in s_:
        if ch == 'R':     # root flare
            for a in range(5):
                an = a * 2 * math.pi / 5 + 0.3; cyl(m, pos + np.array([0, 0, 1.1]), pos + np.array([1.6 * math.cos(an), 1.6 * math.sin(an), -0.1]), r * 0.55, r * 0.2, 16, 5)
        elif ch == 'F':
            q = pos + d * L; cyl(m, pos, q, r, r * 0.86, 16); pos = q; r *= 0.86
        elif ch == '[':
            stack.append((pos.copy(), d.copy(), L, r, depth)); depth += 1; L *= 0.8
        elif ch == ']':
            if depth >= 2 or rnd.random() < 0.3:   # leaf clumps where a branch ends
                tips.append(pos.copy())
                for k in range(2):
                    ico(m, pos + np.array([rnd.normal(0, 0.9), rnd.normal(0, 0.9), rnd.normal(0.4, 0.5)]), rnd.uniform(1.6, 2.1), 15, rnd)
            pos, d, L, r, depth = stack.pop()
        elif ch in '+-/^':
            yaw += {'+': 2.1, '-': -2.1, '/': 4.2, '^': 1.0}[ch] + rnd.uniform(-0.4, 0.4)
            d = turn(d, yaw, rnd.uniform(0.85, 1.25))
    cen = np.mean(tips, axis=0) if tips else np.array([0, 0, 8.0])
    for k in range(6):   # fill the crown around the centre of the branch tips
        a = rnd.uniform(0, 2 * math.pi); ico(m, cen + np.array([2.0 * math.cos(a), 2.0 * math.sin(a), rnd.uniform(-0.6, 1.2)]), rnd.uniform(2.0, 2.6), 15, rnd)
    for k in range(3):   # dome: no flat tops
        a = rnd.uniform(0, 2 * math.pi); ico(m, cen + np.array([0.9 * math.cos(a), 0.9 * math.sin(a), 2.2 + rnd.uniform(0, 0.8)]), rnd.uniform(1.9, 2.4), 15, rnd)
    return m


def ftree(seed=1):
    """fractal tree: recursive branching trunk, leaf clumps at the branch tips"""
    m = Mesh(); rnd = np.random.default_rng(seed)
    def branch(p, d, L, r, depth):
        q = p + d * L
        cyl(m, p, q, r, r * 0.68, 16)
        if depth == 3:  # root flare
            for a in range(4):
                an = a * math.pi / 2 + 0.4; cyl(m, p + np.array([0, 0, 0.9]), p + np.array([1.3 * math.cos(an), 1.3 * math.sin(an), 0]), r * 0.5, r * 0.25, 16, 5)
        if depth == 0 or L < 1.4:
            for k in range(3):
                off = np.array([rnd.normal(0, 1.1), rnd.normal(0, 1.1), rnd.normal(0.3, 0.6)])
                ico(m, q + off, rnd.uniform(1.4, 1.9), 15, rnd)
            return
        n = 3 if depth > 1 else int(rnd.integers(2, 4))
        for i in range(n):
            ang = 2 * math.pi * i / n + rnd.uniform(-0.5, 0.5)
            tilt = rnd.uniform(0.6, 1.0)
            nd = d * math.cos(tilt) + np.array([math.cos(ang), math.sin(ang), 0]) * math.sin(tilt)
            nd[2] = abs(nd[2]) * 0.9 + 0.15; nd /= np.linalg.norm(nd)
            branch(q, nd, L * rnd.uniform(0.62, 0.78), r * 0.68, depth - 1)
    branch(np.zeros(3), np.array([0.05, 0, 1.0]) / 1.0012, 4.6, 1.0, 3)
    for k in range(5):   # a few extra clumps to close the crown
        a = rnd.uniform(0, 2 * math.pi); ico(m, np.array([2.4 * math.cos(a), 2.4 * math.sin(a), 9.2 + rnd.uniform(-0.8, 0.8)]), rnd.uniform(2.2, 2.7), 15, rnd)
    return m


def boulder(seed=1):
    m = Mesh(); rnd = np.random.default_rng(seed)
    ico(m, np.array([0, 0, 1.0]), 1.6, 31, rnd, sub=1, flat=True, amp=0.35)
    if seed % 2: ico(m, np.array([1.4, 0.6, 0.6]), 0.9, 31, rnd, sub=1, flat=True, amp=0.35)
    return m


def fbush(seed=1, mat=18, n=7, spread=1.3, height=0.9, size=(0.9, 1.3)):
    """shrub: a mound of leaf clumps; mat 15 plain, 18 mixed flowers, 27/28/29 red/pink/white flowers"""
    m = Mesh(); rnd = np.random.default_rng(seed)
    for k in range(n):
        a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(0, spread)
        ico(m, np.array([d * math.cos(a), d * math.sin(a), 1.0 + rnd.uniform(0, height)]), rnd.uniform(*size), mat, rnd, sub=2)
    return m


def fern(seed=1, n=9, L=2.6):
    """low fern / agave clump: fronds radiating from the ground"""
    m = Mesh(); rnd = np.random.default_rng(seed)
    top = np.array([0, 0, 0.5])
    for f in range(n):
        a = 2 * math.pi * f / n + rnd.uniform(-0.2, 0.2); Lf = L * rnd.uniform(0.8, 1.15)
        d = np.array([math.cos(a), math.sin(a), 0.0]); side = np.array([-math.sin(a), math.cos(a), 0.0])
        q = m.newpart(); rows = []
        for i in range(9):
            s_ = i / 8; c = top + d * (Lf * s_) + np.array([0, 0, 1.6 * s_ * (1 - s_) * 2 - 0.6 * s_ * s_])
            rows.append((c + side * 0.55, c, c - side * 0.55))
        for i in range(8):
            s0, s1 = i / 8, (i + 1) / 8
            for j, (u0, u1) in enumerate(((-1, 0), (0, 1))):
                A, B, C, D = rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]
                m.tri(tuple(A), tuple(B), tuple(C), FROND, q, uva=(u0, s0), uvb=(u1, s0), uvc=(u1, s1)); m.tri(tuple(A), tuple(C), tuple(D), FROND, q, uva=(u0, s0), uvb=(u1, s1), uvc=(u0, s1))
    return m


def palette():
    t = Image.open(os.path.join(ROOT, 'docs/style/target_style.png')).convert('RGB')
    q = t.quantize(colors=96, method=Image.Quantize.MEDIANCUT)
    pal = np.array(q.getpalette()[:96 * 3], np.float32).reshape(-1, 3)
    return pal


def to_sprite(prefix, out, quant=True):
    W, H, x0, y0, S = open(prefix + '.hdr').read().split(); W, H = int(W), int(H); S = float(S)
    rgba = np.fromfile(prefix + '.rgba', np.uint8).reshape(H, W, 4).astype(np.float32)
    ids = np.fromfile(prefix + '.id', np.uint32).reshape(H, W)
    zb = np.fromfile(prefix + '.z', np.float32).reshape(H, W)
    H2, W2 = H // SS, W // SS
    rgba = rgba[:H2 * SS, :W2 * SS].reshape(H2, SS, W2, SS, 4)
    a = rgba[..., 3] / 255
    cov = a.mean(axis=(1, 3))
    col = (rgba[..., :3] * a[..., None]).sum(axis=(1, 3)) / np.maximum(1e-6, a.sum(axis=(1, 3)))[..., None]
    idc = ids[SS // 2::SS, SS // 2::SS][:H2, :W2]
    zc = zb[SS // 2::SS, SS // 2::SS][:H2, :W2]
    solid = cov >= 0.5
    out_rgb = col.copy()
    occ = np.zeros((H2, W2))
    for k_ in range(1, 6):
        up = np.roll(zc, k_, 0); upsol = np.roll(solid, k_, 0)
        occ = np.maximum(occ, (upsol & (up > zc + 0.6)) * (1 - (k_ - 1) / 5))
    aos = float(os.environ.get('AO', '0.32'))
    out_rgb *= (1 - aos * occ)[..., None]
    out_rgb[..., 0] *= 1 - 0.1 * occ; out_rgb[..., 2] *= 1 + 0.08 * occ   # occlusion leans blue-green
    # inner edges: the farther pixel at a change of part gets a dark line
    dark = np.zeros((H2, W2), bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        nid = np.roll(np.roll(idc, dy, 0), dx, 1); nz = np.roll(np.roll(zc, dy, 0), dx, 1); ns = np.roll(np.roll(solid, dy, 0), dx, 1)
        dark |= solid & ns & (nid != idc) & (nz > zc + 0.35)
    def selout(c, k):
        l = c.mean(-1, keepdims=True); return np.clip((l + (c - l) * 1.5) * k, 0, 255)
    out_rgb[dark] = selout(out_rgb[dark], 0.45)
    # lit rim: pixels whose upper or left neighbour is farther / empty catch the sun
    rim = np.zeros((H2, W2), bool)
    for dy, dx in ((1, 0), (0, 1)):
        nid = np.roll(np.roll(idc, dy, 0), dx, 1); nz = np.roll(np.roll(zc, dy, 0), dx, 1); ns = np.roll(np.roll(solid, dy, 0), dx, 1)
        rim |= solid & ~dark & ((nid != idc) & ((nz < zc - 0.35) | ~ns))
    # silhouette outline: solid pixels touching empty ones
    edge = np.zeros_like(solid)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        edge |= solid & ~np.roll(np.roll(solid, dy, 0), dx, 1)
    out_rgb[rim & ~edge] = np.minimum(255, out_rgb[rim & ~edge] * 1.18 + 8)
    if os.environ.get('WEAR'):  # edge wear: chipped, sun-bleached pixels along corners and edges
        near = np.zeros_like(solid)
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                near |= np.roll(np.roll(dark | edge, dy, 0), dx, 1)
        yy, xx = np.mgrid[0:H2, 0:W2]
        hsh = ((xx * 73856093) ^ (yy * 19349663)) % 1000 / 1000.0
        chip = near & solid & ~dark & ~edge & (hsh > 0.7)
        out_rgb[chip] = np.minimum(255, out_rgb[chip] * 1.16 + 14)
        nick = near & solid & ~dark & ~edge & (hsh < 0.08)
        out_rgb[nick] *= 0.62
        # grime: rain streaks running down the plaster from dark ledges (sills, beams, frames)
        lightw = solid & (out_rgb.mean(-1) > 150) & ~dark & ~edge
        streak = np.zeros((H2, W2))
        src_ = dark & ~np.roll(dark, -1, 0)
        colh = ((np.arange(W2) * 2654435761) % 1000) / 1000.0
        for k_ in range(1, 9):
            streak = np.maximum(streak, np.roll(src_, k_, 0) * (1 - k_ / 9) * (colh[None, :] > 0.35))
        gm_ = lightw & (streak > 0)
        out_rgb[gm_] *= (1 - 0.16 * streak[gm_])[..., None]
    if os.environ.get('CLEAN', '1') == '1':
        e_ = edge.copy()
        for (ay, ax_), (by, bx_) in (((0, 1), (1, 0)), ((0, -1), (1, 0)), ((0, 1), (-1, 0)), ((0, -1), (-1, 0))):
            n1_ = np.roll(np.roll(e_, ay, 0), ax_, 1); n2_ = np.roll(np.roll(e_, by, 0), bx_, 1)
            diag = np.roll(np.roll(e_, ay + by, 0), ax_ + bx_, 1)
            corner = e_ & n1_ & n2_ & ~diag
            inside_ = solid & corner
            e_[inside_] = False
        edge = e_
        # orphan interior pixels
        from scipy.ndimage import median_filter
        med = np.stack([median_filter(out_rgb[..., c], size=3) for c in range(3)], -1)
        orph = solid & ~edge & ~dark & (np.abs(out_rgb - med).sum(-1) > 90)
        out_rgb[orph] = med[orph]
    out_rgb[edge] = selout(out_rgb[edge], 0.38) * 0.7 + np.array([30, 20, 22]) * 0.3
    lum = out_rgb.mean(-1, keepdims=True)
    out_rgb = np.clip(lum + (out_rgb - lum) * 1.18, 0, 255)  # a little more saturation
    if quant == 'own':
        tmp = Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8)).quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        out_rgb = np.array(tmp.convert('RGB'), np.float32)
    elif quant == 'target':
        pal = palette()
        flat = out_rgb.reshape(-1, 3)
        d = ((flat[:, None, :] - pal[None, :, :]) ** 2 * np.array([0.3, 0.59, 0.11])).sum(-1)
        out_rgb = pal[d.argmin(1)].reshape(H2, W2, 3)
    img = np.zeros((H2, W2, 4), np.uint8)
    img[..., :3] = np.clip(out_rgb, 0, 255); img[..., 3] = solid * 255
    im = Image.fromarray(img, 'RGBA')
    bb = im.getbbox(); im = im.crop(bb)
    im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
    im.save(out)
    return im


if __name__ == '__main__':
    kind, out = sys.argv[1], sys.argv[2]
    m = {'house': house, 'palm': palm, 'ftree1': lambda: lsystem_tree(1), 'ftree2': lambda: lsystem_tree(5), 'ftree3': lambda: lsystem_tree(9), 'fbush1': lambda: fbush(1), 'fbush2': lambda: fbush(4), 'fbush3': lambda: fbush(7), 'boulder1': lambda: boulder(1), 'boulder2': lambda: boulder(2), 'boulder3': lambda: boulder(3),
         'shrub1': lambda: fbush(11, 15, 9, 1.8, 1.4, (1.1, 1.6)), 'shrub2': lambda: fbush(12, 15, 5, 0.9, 0.6, (0.8, 1.1)), 'shrub3': lambda: fbush(13, 15, 12, 2.6, 1.0, (1.0, 1.4)),
         'flower_red': lambda: fbush(21, 27, 6, 1.1, 0.7), 'flower_pink': lambda: fbush(22, 28, 6, 1.1, 0.7), 'flower_white': lambda: fbush(23, 29, 6, 1.1, 0.7),
         'fern1': lambda: fern(1), 'fern2': lambda: fern(2, 12, 3.2), 'agave': lambda: fern(3, 7, 2.0),
         'fence_h': lambda: fence(6.0, 'x'), 'fence_v': lambda: fence(6.0, 'y'), 'well': well, 'woodpile': woodpile, 'cart': cart,
         'washing': washing, 'lamp': lamp, 'vegbed': vegbed,
         'house_b': lambda: kit_house(2, 21, 10, 2, 'side', shutter=20, door=21, chimney=-6.5),
         'house_c': lambda: kit_house(5, 13, 12, 1, 'front', shutter=4, door=21, plaster=22, chimney=3.0, awning=False),
         'house_d': lambda: kit_house(9, 17, 11, 3, 'side', shutter=4, door=5, chimney=5.5, awning=True)}[kind]()
    if os.environ.get('TEXSAMPLE'): os.environ['R3D_TEX'] = house_textures()
    m.write('/tmp/r3d_' + kind + '.bin')
    subprocess.run([RASTER, '/tmp/r3d_' + kind + '.bin', str(6 * SS), '/tmp/r3d_' + kind], check=True)
    im = to_sprite('/tmp/r3d_' + kind, out, quant=os.environ.get('QUANT', 'own'))
    print(out, im.size, 'width units', im.width / 18)
