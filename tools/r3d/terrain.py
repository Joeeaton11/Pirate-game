"""Terrain test: a 3D height map (terraces, cliffs, a river with waterfalls, a cobbled path with stairs and a
bridge) rendered with raster.c from the game's top-down camera and turned into 6 px/unit pixel art, with the
painted grass and dirt as ground textures. Then the 3D house and palms are placed on it.
Usage: python3 terrain.py out.png"""
import math, os, struct, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from scene import Mesh, crate  # noqa: E402

WX, WY = 120.0, 90.0       # test area, world units
G = 1 / 3                  # mesh grid
PPU = 6                    # art pixels per unit
SS = 3                     # supersample
PA, PB = 1.0, 0.8          # ground drawn top-down (y x1), heights shown at x0.8
rng = np.random.default_rng(7)


# ---------- noise ----------
def _hash(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


def vnoise(x, y, seed=0):
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - ix, y - iy
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed); c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def fbm(x, y, seed=0, oct=4):
    v, amp, f, tot = 0, 1, 1, 0
    for o in range(oct):
        v = v + amp * vnoise(x * f, y * f, seed + o * 17); tot += amp; amp *= 0.5; f *= 2.03
    return v / tot


def ridged(x, y, seed=0):
    return 1 - np.abs(2 * fbm(x, y, seed, 3) - 1)


# ---------- layout curves ----------
def polyline_dist(px, py, pts):
    """distance to a polyline and arc position along it"""
    best = np.full(px.shape, 1e9); arc = np.zeros(px.shape); acc = 0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / (L * L), 0, 1)
        d = np.hypot(px - (x0 + t * dx), py - (y0 + t * dy))
        m = d < best; best[m] = d[m]; arc[m] = acc + t[m] * L; acc += L
    return best, arc


def smooth_curve(ctrl, n=200):
    ctrl = np.array(ctrl, float); out = []
    for i in range(len(ctrl) - 1):
        p0, p1 = ctrl[max(0, i - 1)], ctrl[i]; p2, p3 = ctrl[i + 1], ctrl[min(len(ctrl) - 1, i + 2)]
        for t in np.linspace(0, 1, n // len(ctrl), endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(ctrl[-1]); return [tuple(p) for p in out]


POOLS = []


def poisson(rfun, x0, y0, x1, y1, rng, k=24, rmin=1.0):
    """Bridson Poisson-disk sampling with a variable radius r(x, y)"""
    cell = rmin / math.sqrt(2); gw, gh = int((x1 - x0) / cell) + 1, int((y1 - y0) / cell) + 1
    grid = {}; pts = []; active = []
    def add(p): pts.append(p); active.append(p); grid.setdefault((int((p[0] - x0) / cell), int((p[1] - y0) / cell)), []).append(p)
    add((rng.uniform(x0, x1), rng.uniform(y0, y1)))
    while active:
        i = int(rng.integers(len(active))); p = active[i]; r = rfun(*p); ok = False
        for _ in range(k):
            a = rng.uniform(0, 2 * math.pi); d = rng.uniform(r, 2 * r); q = (p[0] + d * math.cos(a), p[1] + d * math.sin(a))
            if not (x0 <= q[0] < x1 and y0 <= q[1] < y1): continue
            rq = rfun(*q); n = int(math.ceil(max(r, rq) / cell)); gx, gy = int((q[0] - x0) / cell), int((q[1] - y0) / cell)
            if all(math.hypot(q[0] - o[0], q[1] - o[1]) >= rq for xx in range(gx - n, gx + n + 1) for yy in range(gy - n, gy + n + 1) for o in grid.get((xx, yy), ())):
                add(q); ok = True; break
        if not ok: active.pop(i)
    return pts
RIVER = smooth_curve([(78, -2), (84, 18), (72, 36), (80, 56), (70, 74), (76, 92)])
PATH = smooth_curve([(-2, 78), (22, 70), (38, 52), (60, 44), (95, 40), (122, 26)])


def base_height(x, y):
    """terraces stepping up to the north, with jagged noisy cliff lines and gentle undulation"""
    t = (WY - y) / WY * 2.6 + 0.55 * (fbm(x * 0.045, y * 0.045, 3) - 0.5) + 0.12 * (fbm(x * 0.2, y * 0.2, 9) - 0.5)
    lvl = np.floor(t); fr = t - lvl
    step = np.clip((fr - 0.95) / 0.05, 0, 1); step = step * step * (3 - 2 * step)
    h = 8.5 * (lvl + step) + 0.5 * fbm(x * 0.08, y * 0.08, 5)
    h -= 0.9 * np.clip(ridged(x * 0.05, y * 0.05, 11) - 0.82, 0, 1) * 6  # erosion gullies
    return h


EROS = {}
TRACKS = []
PLOTS = [(28.0, 30.0, 10, 15, 'house_3d_textured', 17.67), (104.0, 70.0, 8, 13, 'house_c', 14.83), (106.0, 21.5, 12, 12, 'house_b', 22.83)]


def erosion_grid():
    """hydraulic erosion: run rain droplets over the natural terrain once, keep the change as a grid"""
    if 'd' in EROS: return EROS
    xs = np.arange(-2, WX + 2 + 1e-6, G); ys = np.arange(-2, WY + 2 + 1e-6, G)
    X, Y = np.meshgrid(xs, ys); h0 = base_height(X, Y).astype(np.float32)
    h0.tofile('/tmp/er_in.f32')
    subprocess.run(['/tmp/erode', '/tmp/er_in.f32', str(h0.shape[1]), str(h0.shape[0]), str(G), '30000', '3', '/tmp/er_out.f32'], check=True)
    h1 = np.fromfile('/tmp/er_out.f32', np.float32).reshape(h0.shape)
    from scipy.ndimage import gaussian_filter
    d = gaussian_filter(h1 - h0, 0.6)
    EROS.update(d=np.clip(d * 0.7, -1.4, 0.7), x0=-2, y0=-2)
    return EROS


def erosion_at(x, y):
    e = erosion_grid(); d = e['d']
    fx = np.clip((x - e['x0']) / G, 0, d.shape[1] - 1.001); fy = np.clip((y - e['y0']) / G, 0, d.shape[0] - 1.001)
    ix, iy = fx.astype(int), fy.astype(int); tx, ty = fx - ix, fy - iy
    return (d[iy, ix] * (1 - tx) * (1 - ty) + d[iy, ix + 1] * tx * (1 - ty) + d[iy + 1, ix] * (1 - tx) * ty + d[iy + 1, ix + 1] * tx * ty)


def build_height(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    h = base_height(x, y)
    if os.environ.get('EROSION', '1') == '1':
        h = h + erosion_at(x, y)
    # building plot: a level pad cut into the terrace for the house
    for cx, cy, hw, dp, _, _ in PLOTS:
        ph_ = float(base_height(np.array([cx]), np.array([cy - dp / 2]))[0])
        dx_ = np.clip((np.abs(x - cx) - hw) / 2.5, 0, 1); dy_ = np.clip(np.maximum(cy - dp - y, y - cy - 3) / 2.5, 0, 1)
        t_ = np.maximum(dx_, dy_); t_ = t_ * t_ * (3 - 2 * t_)
        h = ph_ + (h - ph_) * t_
    # river: bed follows the land but only ever goes down as it flows south
    rd, ra = polyline_dist(x, y, RIVER)
    cs = np.array(RIVER); rs = base_height(cs[:, 0], cs[:, 1]) - 1.4
    rs = np.minimum.accumulate(rs)                   # monotonic: never flows uphill
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(cs, axis=0).T))]
    drops = np.where(np.diff(rs) < -0.25)[0]
    pools = []
    for i in drops:
        if not pools or seg[i] - pools[-1] > 6: pools.append(seg[i] + 5.5)
    POOLS[:] = [(p, *np.interp(p, seg, cs[:, 0:1].ravel()).reshape(1), *np.interp(p, seg, cs[:, 1])) for p in pools] if False else [(p, float(np.interp(p, seg, cs[:, 0])), float(np.interp(p, seg, cs[:, 1]))) for p in pools]
    bed = np.interp(ra, seg, rs)
    w = 3.2 + 1.2 * (y / WY) + 1.6 * (fbm(ra * 0.06, 0.5, 201) - 0.5) * 2   # the river widens and narrows
    for p, _, _ in POOLS: w = w + 2.2 * np.exp(-((ra - p) / 3.0) ** 2)
    bank = np.clip((rd - w) / 3.5, 0, 1); bank = bank * bank * (3 - 2 * bank)
    h = np.where(rd < w + 3.5, bed + (h - bed) * bank, h)
    h = np.minimum(h, np.where(rd < w, bed, 1e9))
    water = np.where(rd < w - 0.3, bed + 0.75, -1e9)
    # path: follows the land along its centre line, as stairs where it climbs steeply
    pd, pa = polyline_dist(x, y, PATH)
    cp = np.array(PATH); ph = base_height(cp[:, 0], cp[:, 1])
    pseg = np.r_[0, np.cumsum(np.hypot(*np.diff(cp, axis=0).T))]
    k = 9; phs = np.convolve(np.pad(ph, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'same')[k:-k]
    phc = np.interp(pa, pseg, phs)
    steep = np.abs(np.gradient(phs, pseg)); steepc = np.interp(pa, pseg, steep)
    phc = np.where(steepc > 0.2, np.round(phc / 0.9) * 0.9, phc)   # stair treads
    pw = 2.6
    pb = np.clip((pd - pw) / 2.5, 0, 1)
    onriver = rd < w + 1.0
    h = np.where((pd < pw + 2.5) & ~onriver, phc + (h - phc) * pb, h)
    return h, water, rd, w, pd, pw, steepc


def main(out):
    xs = np.arange(0, WX + 1e-6, G); ys = np.arange(0, WY + 1e-6, G)
    X, Y = np.meshgrid(xs, ys)
    H, WAT, RD, RW, PD, PWID, STEEP = build_height(X, Y)
    S = np.maximum(H, WAT)
    iswater = WAT > H
    # ---------- albedo (painted textures, chosen by slope/height with noisy hard edges) ----------
    ax = np.arange(0, WX, 1 / PPU) + 0.5 / PPU; ay = np.arange(0, WY, 1 / PPU) + 0.5 / PPU
    AX, AY = np.meshgrid(ax, ay)
    Ha, Wa, RDa, RWa, PDa, _, _ = build_height(AX, AY)
    gy, gx = np.gradient(Ha, 1 / PPU)
    slope = np.hypot(gx, gy)

    def tex(name, flip=True):
        t = np.array(Image.open(f'/tmp/tex_{name}.png').convert('RGB'), np.float32)
        if flip:  # mirror-repeat hides the seams
            t = np.concatenate([t, t[:, ::-1]], 1); t = np.concatenate([t, t[::-1]], 0)
        th, tw = t.shape[:2]
        iy = (np.arange(AY.shape[0])[:, None] + 37) % th; ix = (np.arange(AX.shape[1])[None, :] + 91) % tw
        return t[iy, ix]
    grass, dirt = tex('grass'), tex('dirt')
    n1 = fbm(AX * 0.12, AY * 0.12, 21)
    grass2 = tex('grass_b')
    BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
    bay = BAYER[np.arange(AY.shape[0])[:, None] % 4, np.arange(AX.shape[1])[None, :] % 4]
    def dith(soft):  # ordered (Bayer) dithering turns a soft 0..1 mask into a crisp pixel-art transition
        return soft > bay
    def lum(t): return t.mean(-1) / 255
    gm = np.clip((fbm(AX * 0.045, AY * 0.045, 61) - 0.5) / 0.1, 0, 1)
    grass = np.where(dith(gm)[..., None], grass2, grass)
    # texture bombing: stamp random patches of the painted grass at random offsets with dithered round masks
    src = np.array(Image.open('/tmp/tex_grass.png').convert('RGB'), np.float32); sh_, sw_ = src.shape[:2]
    nst = int(WX * WY / 30)
    for _ in range(nst):
        r = int(rng.integers(10, 22)); cx, cy = int(rng.integers(0, AX.shape[1])), int(rng.integers(0, AY.shape[0]))
        ox, oy = int(rng.integers(0, sw_ - 2 * r)), int(rng.integers(0, sh_ - 2 * r))
        y0_, y1_ = max(0, cy - r), min(AY.shape[0], cy + r); x0_, x1_ = max(0, cx - r), min(AX.shape[1], cx + r)
        yy, xx = np.mgrid[y0_:y1_, x0_:x1_]
        soft = np.clip(1.4 - np.hypot(yy - cy, xx - cx) / r * 1.4, 0, 1)
        m_ = soft > bay[y0_:y1_, x0_:x1_]
        patch = src[oy + (yy - cy + r), ox + (xx - cx + r)]
        reg = grass[y0_:y1_, x0_:x1_]; reg[m_] = patch[m_]
    grass *= (0.88 + 0.24 * fbm(AX * 0.03, AY * 0.03, 71))[..., None]
    if os.environ.get('CLEANGRASS', '1') == '1':
        TONES = np.array([[40, 82, 36], [58, 110, 42], [84, 142, 50], [118, 172, 62]], np.float32)
        f_ = fbm(AX * 0.07, AY * 0.07, 211) * 0.8 + fbm(AX * 0.25, AY * 0.25, 212) * 0.2
        lvl_ = np.clip((f_ - 0.3) / 0.4 * 3.0 + (bay - 0.5) * 0.55, 0, 2.999)      # 3 bands, dithered 1-2 px borders
        ti = lvl_.astype(int) + 1
        clean = TONES[ti]
        # tufts along the band borders: a dark blade pair under a light tip
        border = (ti != np.roll(ti, 1, 0)) & (_hash(np.arange(AX.shape[1])[None, :] + np.zeros_like(ti), np.arange(AY.shape[0])[:, None] + np.zeros_like(ti), 213) > 0.55)
        clean[border] = TONES[np.maximum(ti[border] - 1, 0)]
        up = np.roll(border, -1, 0); clean[up] = TONES[np.minimum(ti[up] + 1, 3)]
        grass = clean * 0.88 + grass * 0.12
    alb = grass.copy()
    # height-based blending: where grass gives way to dirt, the dirt shows first in the grass texture's dips
    dsoft = np.clip(np.maximum((n1 - 0.68) / 0.12 * (slope < 1.0), np.clip((slope - 1.0) / 0.4, 0, 1) * np.clip((2.2 - slope) / 0.4, 0, 1)), 0, 1)
    hb = dsoft + (0.5 - lum(grass)) * 0.9 + (lum(dirt) - 0.5) * 0.4
    dirty = dith(np.clip(hb, 0, 1))
    alb[dirty] = dirt[dirty] * 0.85 + grass[dirty] * 0.15
    # river banks: sand lip, dithered, darker where wet
    bsoft = np.clip((RWa + 1.4 + 0.8 * n1 - RDa) / 0.8, 0, 1)
    bank = dith(bsoft) & (Wa <= Ha)
    alb[bank] = dirt[bank] * np.array([1.05, 1.0, 0.9])
    wet = (Wa <= Ha) & (RDa < RWa + 0.55 + 0.25 * fbm(AX * 1.2, AY * 1.2, 151))
    alb[wet] = alb[wet] * np.array([0.62, 0.62, 0.68])
    # yards: packed earth in front of each house, and a worn dirt track from each gate to the main path
    cpts = np.array(PATH)
    YARDS = []
    for cx, cy, hw, dp, _, _ in PLOTS:
        yard_soft = np.clip(1 - np.maximum(np.abs(AX - cx) - (hw - 1.5), 0) / 2.0, 0, 1) * np.clip(1 - np.maximum(np.maximum(AY - (cy + 6.5), cy - 1 - AY), 0) / 2.0, 0, 1)
        yard_soft *= 0.55 + 0.45 * fbm(AX * 0.4, AY * 0.4, 191)
        ym = dith(np.clip(yard_soft, 0, 1)) & (Wa <= Ha)
        alb[ym] = dirt[ym] * 0.9 + alb[ym] * 0.1
        j = int(np.argmin(np.hypot(cpts[:, 0] - cx, cpts[:, 1] - (cy + 7))))
        tr = [(cx, cy + 1.0), (cx, cy + 7.0), ((cx + cpts[j][0]) / 2, (cy + 7 + cpts[j][1]) / 2 + 1.0), tuple(cpts[j])]
        TRACKS.append(smooth_curve(tr, 40))
        td, _ = polyline_dist(AX, AY, TRACKS[-1])
        tm = dith(np.clip((1.1 + 0.35 * fbm(AX * 0.9, AY * 0.9, 192) - td) / 0.5, 0, 1)) & (Wa <= Ha)
        alb[tm] = dirt[tm] * 0.82
        YARDS.append((cx, cy, hw, dp))
    # path: sampled painted cobbles, edges worn away by an alpha mask (missing stones, dirt, grass creeping in)
    cob = tex('cobble'); cm_ = cob.mean(-1, keepdims=True); cob = np.clip(cm_ + (cob - cm_) * 1.25 + (cob - cob.mean()) * 0.25, 0, 255) * 1.05   # crisper stones
    wear = 0.9 * fbm(AX * 0.7, AY * 0.7, 81) + 0.35 * fbm(AX * 2.5, AY * 2.5, 82)
    land = Wa <= Ha
    core = (PDa < 2.6 - wear * 0.9) & land
    hs = _hash(np.floor(AX * 1.5).astype(np.int64), np.floor(AY * 1.5).astype(np.int64), 83)
    fray = (PDa >= 2.6 - wear * 0.9) & (PDa < 3.0 + 0.4 * wear) & land
    alb[fray] = dirt[fray] * 0.85 + alb[fray] * 0.15
    stones = fray & (hs > 0.55) & (PDa < 3.0)
    alb[stones] = cob[stones]
    alb[core] = cob[core]
    rut = core & (np.abs(PDa - 1.05) < 0.14) & (fbm(AX * 0.9, AY * 0.9, 161) > 0.35)
    alb[rut] *= 0.72
    pud = core & (fbm(AX * 0.55, AY * 0.55, 171) > 0.8) & (slope < 0.25)   # puddles only on level ground
    alb[pud] = np.array([70, 105, 115]); alb[pud & (fbm(AX * 2, AY * 2, 172) > 0.62)] = np.array([150, 190, 195])
    tuft = (PDa > 1.6) & (PDa < 3.2) & (fbm(AX * 1.3, AY * 1.3, 84) > 0.68) & land
    alb[tuft] = grass[tuft]
    # kerbs: a pale dressed-stone edge inside the path, a dark line just outside it
    pe = core & (~np.roll(core, 1, 0) | ~np.roll(core, -1, 0) | ~np.roll(core, 1, 1) | ~np.roll(core, -1, 1))
    outer = ~core & land & (np.roll(core, 1, 0) | np.roll(core, -1, 0) | np.roll(core, 1, 1) | np.roll(core, -1, 1))
    alb[pe] = np.array([196, 188, 172]) * (0.92 + 0.16 * hs[pe])[..., None]
    alb[outer] *= 0.5
    # water: depth absorption, caustics, flow streaks running downstream
    depth = np.clip(Wa - Ha, 0, 3)
    shallow, deep = np.array([70, 210, 205]), np.array([12, 96, 132])
    a = np.clip(depth / 0.7, 0, 1)[..., None]
    wcol = shallow * (1 - a) + deep * a
    _, RAa = polyline_dist(AX, AY, RIVER)            # flow map: along-stream / across-stream coordinates
    warp = 1.6 * fbm(AX * 0.15, AY * 0.15, 33)
    caus = fbm(RAa * 0.35 + warp, RDa * 0.9, 31)
    wcol += (np.abs(caus - 0.5) < 0.04)[..., None] * 60 * (1 - a * 0.6)
    flow = fbm(RAa * 0.22 + warp, RDa * 1.5, 41)     # streaks bend with the river
    wcol += (flow > 0.7)[..., None] * np.array([70, 50, 40])
    subrock = (fbm(AX * 0.5, AY * 0.5, 141) > 0.7) & (depth > 0.4)
    wcol[subrock] = wcol[subrock] * 0.55 + np.array([20, 40, 50]) * 0.45
    foam = (np.abs(RDa - RWa + 0.6) < 0.35 + 0.25 * fbm(AX * 0.8, AY * 0.8, 51))
    isw = Wa > Ha
    alb[isw] = wcol[isw]
    # shoreline foam from a signed distance field of the water: a solid line on the bank, a broken ripple further out
    from scipy.ndimage import distance_transform_edt
    sdf = distance_transform_edt(isw) / PPU
    fn = fbm(AX * 0.7, AY * 0.7, 51); fl = fbm(RAa * 0.3 + warp, sdf * 2, 52)
    alb[isw & (sdf < 0.3 + 0.2 * fn)] = np.array([225, 245, 245])
    ring = isw & (np.abs(sdf - 0.95 - 0.3 * fn) < 0.09) & (fl > 0.45)
    alb[ring] = alb[ring] * 0.4 + np.array([210, 240, 240]) * 0.6
    # specular glints: sparse sun sparkles, a 1-px star now and then
    gh = _hash(np.arange(AX.shape[1])[None, :] // 2 + np.zeros_like(AX, dtype=np.int64), np.arange(AY.shape[0])[:, None] // 2 + np.zeros_like(AY, dtype=np.int64), 181)
    glint = isw & (sdf > 0.6) & (gh > 0.985) & (fbm(AX * 0.4, AY * 0.4, 182) > 0.5)
    alb[glint] = np.array([255, 255, 245])
    gy_, gx_ = np.nonzero(glint)
    for dy_, dx_ in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        yy, xx = np.clip(gy_ + dy_, 0, AY.shape[0] - 1), np.clip(gx_ + dx_, 0, AX.shape[1] - 1)
        ok = isw[yy, xx]; alb[yy[ok], xx[ok]] = alb[yy[ok], xx[ok]] * 0.4 + np.array([200, 240, 240]) * 0.6
    for _, px_, py_ in POOLS:   # churned white water in the plunge pools
        dpool = np.hypot(AX - px_, AY - py_)
        churn = isw & (np.abs(dpool - 2.4) < 0.7) & (fbm(AX * 1.6, AY * 1.6, 91) > 0.55)   # a ring of churned foam around the plunge
        alb[churn] = np.array([235, 250, 250])
    # lily pads in the calmer water
    gx_, gy_ = np.floor(AX / 2.2), np.floor(AY / 2.2)
    hsh = _hash(gx_.astype(np.int64), gy_.astype(np.int64), 5)
    cx_ = (gx_ + 0.3 + 0.4 * _hash(gx_.astype(np.int64), gy_.astype(np.int64), 6)) * 2.2
    cy_ = (gy_ + 0.3 + 0.4 * _hash(gx_.astype(np.int64), gy_.astype(np.int64), 7)) * 2.2
    pad = isw & (hsh > 0.92) & all(np.hypot(AX - px__, AY - py__).min() > 0 for _, px__, py__ in POOLS) & (np.min([np.hypot(AX - px__, AY - py__) for _, px__, py__ in POOLS] + [np.full_like(AX, 99)], axis=0) > 8) & (np.hypot(AX - cx_, AY - cy_) < 0.55) & (depth > 0.3) & (np.abs(RDa - RWa) > 1.0)
    alb[pad] = np.array([70, 150, 60]); alb[pad & (AX - cx_ < -0.2)] = np.array([110, 185, 80])
    # cliff tops get a lit rim, cliff feet a dark band (soft AO)
    Hs = np.pad(Ha, ((0, 8), (0, 0)), mode='edge')
    drop = Ha - Hs[6:6 + Ha.shape[0]]                      # height lost one unit to the south
    rimm = (drop > 1.5) & (slope < 1.2) & ~isw
    alb[rimm] = np.minimum(255, alb[rimm] * 1.25 + 10)
    Hn = np.pad(Ha, ((8, 0), (0, 0)), mode='edge')
    rise = Hn[2:2 + Ha.shape[0]] - Ha
    foot = np.clip((rise - 1.0) / 3, 0, 1)[..., None] * (slope < 1.2)[..., None]
    alb = alb * (1 - 0.35 * foot)
    # floor details by Poisson disk: grass tufts, flowers and pebbles (procedural, alpha-masked stamps)
    grassy = (~isw) & (slope < 0.8) & (PDa > 3.6) & (RDa > RWa + 2.0)
    det = poisson(lambda x, y: 1.3, 0.5, 0.5, WX - 0.5, WY - 0.5, rng, k=12, rmin=1.3)
    for (dx_, dy_) in det:
        px_, py_ = int(dx_ * PPU), int(dy_ * PPU)
        if not (2 <= px_ < alb.shape[1] - 3 and 4 <= py_ < alb.shape[0] - 1) or not grassy[py_, px_]: continue
        r_ = rng.random(); base_c = alb[py_, px_].copy()
        sun_ = 1 - math.exp(-max(0.0, RDa[py_, px_] - RWa[py_, px_]) / 14.0) * 1.0
        if r_ < 0.75 - 0.35 * sun_:   # grass tuft: 3 blades, dark and light
            for bx_, h_ in ((-1, 3), (0, 4), (1, 2)):
                for k_ in range(h_): alb[py_ - k_, px_ + bx_] = base_c * (0.62 if k_ < h_ - 1 else 1.25)
        elif r_ < 0.97 - 0.1 * sun_:  # flower (more of them out in the sun)
            col = [(250, 240, 120), (240, 120, 150), (250, 250, 250), (170, 140, 240)][int(rng.integers(4))]
            alb[py_ + 1, px_] = base_c * 0.6; alb[py_, px_] = col; alb[py_ - 1, px_] = col; alb[py_, px_ - 1] = col; alb[py_, px_ + 1] = col
        else:          # pebble
            alb[py_:py_ + 2, px_:px_ + 2] = (128, 124, 116); alb[py_, px_] = (175, 170, 160); alb[py_ + 2, px_:px_ + 2] = base_c * 0.6
    FERN = ["..a.a..", ".abab.b", "abbbbba", ".abcba.", "..bcb..", "...c..."]
    dens = np.clip((fbm(AX * 0.06, AY * 0.06, 131) - 0.35) / 0.25, 0, 1)
    moistA = np.exp(-np.maximum(0, RDa - RWa) / 10.0)
    dens = np.clip(np.maximum(dens * 0.8, np.maximum(moistA * 0.45, foot[..., 0] * 1.6)), 0, 1)   # ferns: shade under cliffs, damp by the river
    NF = [0]
    under = poisson(lambda x, y: 1.25, 0.5, 0.5, WX - 0.5, WY - 0.5, rng, k=10, rmin=1.25)
    for (dx_, dy_) in under:
        px_, py_ = int(dx_ * PPU), int(dy_ * PPU)
        if not (4 <= px_ < alb.shape[1] - 4 and 6 <= py_ < alb.shape[0] - 1) or not grassy[py_, px_]: continue
        if rng.random() > 0.02 + 0.8 * dens[py_, px_] ** 1.5: continue   # open lawns stay clean; ferns gather in shade
        tone = rng.uniform(0.85, 1.1); NF[0] += 1
        pal = {'a': np.array([88, 140, 52]) * tone, 'b': np.array([46, 96, 38]) * tone, 'c': np.array([28, 62, 30]) * tone}
        flip = rng.random() < 0.5
        for ry, row in enumerate(FERN):
            for rx, ch in enumerate(row[::-1] if flip else row):
                if ch != '.': alb[py_ - 5 + ry, px_ - 3 + rx] = pal[ch]
    print('ferns', NF[0], len(under))
    alb = np.clip(alb, 0, 255).astype(np.uint8)
    open('/tmp/terr_alb.rgb', 'wb').write(alb.tobytes())
    open('/tmp/terr_alb.hdr', 'w').write(f'{alb.shape[1]} {alb.shape[0]} 0 0 {PPU}\n')
    # ---------- mesh ----------
    m = Mesh()
    ny, nx = S.shape
    gyS, gxS = np.gradient(S, G)
    Nx, Ny, Nz = -gxS, -gyS, np.ones_like(S); nl = np.sqrt(Nx ** 2 + Ny ** 2 + 1); Nx, Ny, Nz = Nx / nl, Ny / nl, Nz / nl
    part_ground, part_rock, part_fall, part_path = m.newpart(), m.newpart(), m.newpart(), m.newpart(); part_riser = m.newpart()
    onpath = (PD < PWID) & ~(RD < RW + 1.0)
    nearpath = (PD < PWID + 3.0) & ~(RD < RW + 1.0)
    # displacement mapping: push steep (cliff) vertices out and sideways with noise so faces are jagged
    slopeS = np.hypot(gxS, gyS); wgt = np.clip((slopeS - 1.0) / 1.5, 0, 1) * ~iswater * ~onpath
    DY = wgt * 1.1 * (fbm(X * 0.6, S * 0.7, 111) - 0.4)
    DX = wgt * 0.6 * (fbm(X * 0.5 + 7, S * 0.6, 112) - 0.5)
    DZ = wgt * 0.5 * (fbm(X * 0.9, Y * 0.9, 113) - 0.5)
    for j in range(ny - 1):
        for i in range(nx - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            zs = [S[b, a] for a, b in q]
            dz = max(zs) - min(zs)
            wet = all(iswater[b, a] for a, b in q)
            path = any(onpath[b, a] for a, b in q)
            if wet and dz > 0.5: mat, part = 32, part_fall
            elif dz > 0.75 and not path and any(nearpath[b, a] for a, b in q): mat, part = 35, part_rock
            elif dz > 0.75 and not path: mat, part = 31, part_rock
            elif path: mat, part = (35, part_riser) if dz > 0.45 else (30, part_path)
            else: mat, part = 30, part_ground
            P = [(xs[a] + DX[b, a], ys[b] + DY[b, a], S[b, a] + DZ[b, a]) for a, b in q]
            N = [(Nx[b, a], Ny[b, a], Nz[b, a]) for a, b in q]
            if mat in (30, 34): UV = [(xs[a], ys[b]) for a, b in q]
            elif mat == 32: UV = [(xs[a], -S[b, a]) for a, b in q]
            elif mat in (31, 35): UV = [(xs[a] + 0.5 * ys[b], -S[b, a]) for a, b in q]
            else: UV = [(xs[a], ys[b] - S[b, a]) for a, b in q]
            if mat in (31, 35):   # faceted rock / masonry: flat face normals
                m.tri(P[0], P[1], P[2], mat, part, uva=UV[0], uvb=UV[1], uvc=UV[2]); m.tri(P[0], P[2], P[3], mat, part, uva=UV[0], uvb=UV[2], uvc=UV[3])
            else:
                m.tri(P[0], P[1], P[2], mat, part, N[0], N[1], N[2], UV[0], UV[1], UV[2])
                m.tri(P[0], P[2], P[3], mat, part, N[0], N[2], N[3], UV[0], UV[2], UV[3])
    # bridge where the path crosses the river
    pd_c, _ = polyline_dist(np.array(RIVER)[:, 0], np.array(RIVER)[:, 1], PATH)
    ci = int(np.argmin(pd_c)); bx, by = RIVER[ci]
    cp = np.array(PATH); k = int(np.argmin(np.hypot(cp[:, 0] - bx, cp[:, 1] - by)))
    d = cp[min(k + 3, len(cp) - 1)] - cp[max(k - 3, 0)]; d = d / np.linalg.norm(d); sd = np.array([-d[1], d[0]])
    span = RW[0, 0] * 0 + 7.5
    p0, p1 = np.array([bx, by]) - d * span, np.array([bx, by]) + d * span
    hz = max(float(build_height(np.array([p0[0]]), np.array([p0[1]]))[0][0]), float(build_height(np.array([p1[0]]), np.array([p1[1]]))[0][0])) + 0.3
    planks = 22
    for t in range(planks):
        a0, a1 = t / planks, (t + 0.85) / planks
        c0, c1 = p0 + (p1 - p0) * a0, p0 + (p1 - p0) * a1
        arch = 0.9 * math.sin(math.pi * (a0 + a1) / 2)
        pts = [c0 + sd * 2.2, c1 + sd * 2.2, c1 - sd * 2.2, c0 - sd * 2.2]
        q = m.newpart()
        m.quad(*[(p[0], p[1], hz + arch) for p in pts], 12, [(0, 0), (0, 0.4), (1, 0.4), (1, 0)], part=q)
    for side in (-1, 1):  # rails and posts
        for t in range(0, planks + 1, 4):
            c = p0 + (p1 - p0) * (t / planks) + sd * 2.2 * side; arch = 0.9 * math.sin(math.pi * t / planks)
            m.box(c[0] - 0.25, c[0] + 0.25, c[1] - 0.25, c[1] + 0.25, hz + arch - 0.3, hz + arch + 1.6, 1)
        r0, r1 = p0 + sd * 2.2 * side, p1 + sd * 2.2 * side
        for t in range(planks):
            a0, a1 = t / planks, (t + 1) / planks
            c0, c1 = r0 + (r1 - r0) * a0, r0 + (r1 - r0) * a1
            z0, z1 = hz + 0.9 * math.sin(math.pi * a0) + 1.3, hz + 0.9 * math.sin(math.pi * a1) + 1.3
            m.quad((c0[0], c0[1], z0 + 0.25), (c1[0], c1[1], z1 + 0.25), (c1[0], c1[1], z1), (c0[0], c0[1], z0), 1, part=m.newpart())
    m.write('/tmp/terr.bin')
    env = dict(os.environ, R3D_PA=str(PA), R3D_PB=str(PB), R3D_NOAO='1')
    subprocess.run(['/tmp/raster', '/tmp/terr.bin', str(PPU * SS), '/tmp/terr', '/tmp/terr_alb'], check=True, env=env)
    if os.environ.get('BLENDER') == '1':   # Blender Cycles lighting (real GI, soft shadows, AO) on raster.c's albedo
        subprocess.run(['/tmp/raster', '/tmp/terr.bin', str(PPU * SS), '/tmp/terr_u', '/tmp/terr_alb'], check=True, env=dict(env, R3D_UNLIT='1'))
        lp = '/tmp/terr_light.png'
        if not (os.environ.get('BL_REUSE') == '1' and os.path.exists(lp)):
            subprocess.run([sys.executable, os.path.join(HERE, 'blender_light.py'), '/tmp/terr.bin', '/tmp/terr.hdr', lp, os.environ.get('BL_SPP', '32')], check=True, stdout=subprocess.DEVNULL)
        Wd_, Hd_ = map(int, open('/tmp/terr.hdr').read().split()[:2])
        lit = np.fromfile('/tmp/terr.rgba', np.uint8).reshape(Hd_, Wd_, 4).astype(np.float32)
        alb = np.fromfile('/tmp/terr_u.rgba', np.uint8).reshape(Hd_, Wd_, 4).astype(np.float32)
        Lt = np.array(Image.open(lp)).astype(np.float32) / 65535.0
        Lt = np.where(Lt <= 0.04045, Lt / 12.92, ((Lt + 0.055) / 1.055) ** 2.4) * 2 ** 1.5   # undo sRGB and the exposure
        own = np.all(lit[..., :3] == alb[..., :3], -1) | (alb[..., 3] == 0)   # leaf ramps light themselves
        m = ~own & (alb[..., 3] > 0)
        lum0 = Lt.mean(-1); sunny = m & (lum0 > np.percentile(lum0[m], 60))
        Lt = Lt / np.median(Lt[sunny], 0)   # sunlit ground keeps its painted colour; only shade turns cool
        blo = alb[..., :3] * Lt
        blo *= np.median(lit[..., :3][m].mean(-1)) / max(1e-3, np.median(blo[m].mean(-1)))
        lum = Lt.mean(-1); sh = np.clip(1 - (lum - np.percentile(lum[m], 8)) / max(1e-3, np.percentile(lum[m], 70) - np.percentile(lum[m], 8)), 0, 1)
        blo *= np.stack([1 - 0.08 * sh, 1 - 0.02 * sh, 1 + 0.04 * sh], -1)
        lit[..., :3] = np.where(own[..., None], lit[..., :3], np.clip(blo, 0, 255))
        lit.astype(np.uint8).tofile('/tmp/terr.rgba')
    # ---------- to pixel art ----------
    Wd, Hd, x0, y0, Sc = open('/tmp/terr.hdr').read().split(); Wd, Hd = int(Wd), int(Hd); x0, y0 = float(x0), float(y0)
    rgba = np.fromfile('/tmp/terr.rgba', np.uint8).reshape(Hd, Wd, 4).astype(np.float32)
    H2, W2 = Hd // SS, Wd // SS
    img = rgba[:H2 * SS, :W2 * SS].reshape(H2, SS, W2, SS, 4).mean(axis=(1, 3))
    ids = np.fromfile('/tmp/terr.id', np.uint32).reshape(Hd, Wd)[SS // 2::SS, SS // 2::SS][:H2, :W2]
    zb = np.fromfile('/tmp/terr.z', np.float32).reshape(Hd, Wd)[SS // 2::SS, SS // 2::SS][:H2, :W2]
    rgb = img[..., :3]
    # dark line where a nearer surface overlaps a much farther one (cliff and bridge edges)
    for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        nz = np.roll(np.roll(zb, dy, 0), dx, 1); nid = np.roll(np.roll(ids, dy, 0), dx, 1)
        line = (nz > zb + 1.2) & (nid != ids) | ((nid != ids) & (np.minimum(ids, nid) >= 5) & (nz > zb + 0.3))
        rgb[line] *= 0.5
    rock = ids == 3
    # curvature / cavity from the depth buffer: recessed pixels darken, ridges and edges brighten
    zn = (np.roll(zb, 1, 0) + np.roll(zb, -1, 0) + np.roll(zb, 1, 1) + np.roll(zb, -1, 1)) / 4
    cav = np.clip(zb - zn, -1.2, 1.2)
    k_ = np.where(rock, 1.0, 0.35)
    rgb *= np.clip(1 + cav * 0.45 * k_, 0.55, 1.35)[..., None]
    # lit lip along every cliff top: the first rock pixels under the grass catch the sun
    top1 = rock & (np.roll(ids, 1, 0) == 2); top2 = rock & np.roll(top1, 1, 0) & ~top1
    rgb[top1] = np.array([222, 214, 198]); rgb[np.roll(top1, -1, 0) & (ids == 2)] *= 1.18; rgb[top2] = rgb[top2] * 0.4 + np.array([170, 164, 154]) * 0.6
    fr_len = (1 + 3 * fbm(np.arange(W2)[None, :] * 0.35, np.zeros((1, W2)), 101)).astype(int)
    fringe = np.zeros_like(rock)
    for k in range(1, 5):
        above = np.roll(ids, k, 0) == 2
        fringe |= rock & above & (k <= fr_len) & (fr_len > 1)
    src = np.roll(rgb, 2, 0)
    rgb[fringe] = src[fringe] * 0.72
    if os.environ.get('RAMPS', '1') == '1':
        greenish = rgb[..., 1] > rgb[..., 0] * 1.12
        bluish = rgb[..., 2] > rgb[..., 0] + 25
        # ground and path already use fixed tone sets (clean grass bands, painted dirt/cobbles); ramps tidy the lit 3D surfaces
        groups = [(ids == 3, 9), (ids == 4, 6), (ids == 6, 8)]
        for msk, ncol in groups:
            if msk.sum() < 50: continue
            px = rgb[msk].astype(np.uint8)
            q = Image.fromarray(px[None, :, :]).quantize(colors=ncol, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            pal_ = np.array(q.getpalette()[:ncol * 3], np.float32).reshape(-1, 3); ix_ = np.array(q)[0]
            l_ = pal_.mean(-1, keepdims=True) / 255
            pal_ = pal_ * np.concatenate([1 - 0.1 * (0.5 - l_), np.ones_like(l_), 1 + 0.14 * (0.5 - l_)], -1)   # hue-shift: cool darks, warm lights
            rgb[msk] = np.clip(pal_[ix_], 0, 255)
    lum = rgb.mean(-1, keepdims=True); rgb = np.clip(lum + (rgb - lum) * 1.08, 0, 255)
    rgb = 255 * (rgb / 255) ** 1.12 * np.array([0.9, 0.87, 0.9])   # deeper, slightly cooler, like the target
    if os.environ.get('CLEAN', '1') == '1':
        from scipy.ndimage import median_filter
        med = np.stack([median_filter(rgb[..., c], size=3) for c in range(3)], -1)
        nb = [np.roll(np.roll(rgb, dy, 0), dx, 1) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))]
        same_nb = sum((np.abs(n_ - med).sum(-1) < 30) for n_ in nb)
        orphan = (np.abs(rgb - med).sum(-1) > 70) & (same_nb >= 3) & ~np.isin(ids, [1, 7])   # keep waterfall / prop detail
        rgb[orphan] = med[orphan]
    base = Image.fromarray(rgb.astype(np.uint8)).convert('RGBA')
    # screen position of a world point
    def scr(wx, wy, wz): return ((wx - x0) * PPU, (PA * wy - PB * wz - y0) * PPU)
    # ---------- place sprites: the 3D house on a flat terrace, palms and painted bushes on grass ----------
    def ground_h(wx, wy): return float(build_height(np.array([wx]), np.array([wy]))[0][0])
    def flat_ok(wx, wy, r, tol=0.6, rmin=3):
        g = np.linspace(-r, r, 5); GX, GY = np.meshgrid(wx + g, wy + g)
        hh, wa, rd, rw, pd, pw, _ = build_height(GX, GY)
        return (hh.max() - hh.min() < tol) and bool((rd > rw + rmin).all()) and (pd.min() > pw + 2.0)
        return (hh.max() - hh.min() < 0.6) and bool((rd > rw + 3).all()) and (pd.min() > pw + 2.5)
    sprites = []
    house = Image.open('/tmp/house_tex.png')
    def prop(n): return Image.open(os.path.join(ROOT, 'assets/r3d_test', 'prop_' + n + '.png'))
    PR = {k: prop(k) for k in ('fence_h', 'fence_v', 'well', 'woodpile', 'cart', 'washing', 'lamp', 'vegbed')}
    PW = {'fence_h': 6.0, 'fence_v': 0.34, 'well': 3.67, 'woodpile': 4.17, 'cart': 6.83, 'washing': 6.33, 'lamp': 1.33, 'vegbed': 4.0}
    def put(n, x, y, sort=None): sprites.append((y if sort is None else sort, PR[n], x, y, PW[n]))
    for k, (cx, cy, hw, dp, nm, wu) in enumerate(PLOTS):
        sprites.append((cy, Image.open(os.path.join(ROOT, 'assets/r3d_test', nm + '.png')), cx, cy, wu))
        fy = cy + 7.0; L = hw + 1.0
        # front fence in two runs either side of the gate, side fences down to the house
        for a_, b_ in ((cx - L, cx - 1.6), (cx + 1.6, cx + L)):
            n_ = max(1, int(math.ceil((b_ - a_) / 6.0))); w_ = (b_ - a_) / n_
            for i_ in range(n_): sprites.append((fy, PR['fence_h'], a_ + (i_ + 0.5) * w_, fy, w_))
        for sx in (cx - L, cx + L):
            for y in np.arange(cy + 1.0, fy + 0.01, 6.0): put('fence_v', sx, y + 6.0 if y + 6.0 <= fy else fy)
        put('lamp', cx + 2.0, fy + 0.6)
        r_ = np.random.default_rng(40 + k)
        side = 1 if r_.random() < 0.5 else -1
        put('vegbed', cx + side * (hw - 3.0), cy + 3.5); put('vegbed', cx + side * (hw - 3.0), cy + 6.0)
        if k == 0: put('washing', cx - side * (hw - 4.2), cy + 4.0)
        elif k == 1: put('well', cx - side * (hw - 2.5), cy + 5.0)
        else: put('cart', cx - side * (hw - 4.0), cy + 5.5)
        put('woodpile', cx + side * (hw + 2.6), cy - 1.0)
    placed = [(s_[2], s_[3] - 4) for s_ in sprites] + [(s_[2] + dx, s_[3] - 4) for s_ in sprites for dx in (-6, 6)]
    palm = Image.open(os.path.join(ROOT, 'assets/r3d_test/palm_3d.png'))
    objs = os.path.join(ROOT, 'src/blueprint/artObjects.generated.ts')
    import re
    src = open(objs).read()
    def objfile(name):
        mm = re.search(r"^  %s: \{ src: require\('\.\./\.\./([^']+)'\)" % name, src, re.M); return os.path.join(ROOT, mm.group(1))
    def load(n): return Image.open(os.path.join(ROOT, 'assets/recovered', n + '.png')).convert('RGBA')
    palms = [(load(f'palm_{i}'), w) for i, w in ((0, 15), (1, 13.67), (2, 13), (3, 13), (4, 13), (5, 14), (6, 14), (7, 14))]   # painted palms only
    broad = [(load(f'tree_{i}'), 16.33) for i in range(4)] + [(load(f'jungle_{i}'), 15.33) for i in range(4)]
    fract = [(Image.open(os.path.join(ROOT, f'assets/r3d_test/ftree{i}.png')), wv) for i, wv in ((1, 14.3), (2, 16.8), (3, 15.0))]
    fb = [Image.open(os.path.join(ROOT, f'assets/r3d_test/fbush{i}.png')) for i in (1, 2, 3)]
    bush = fb[0]
    rock = load('rock_3'); stump = load('stump_0')
    bould = [Image.open(os.path.join(ROOT, f'assets/r3d_test/boulder{i}.png')) for i in (1, 2, 3)]
    def base_ok(px, py):
        """a trunk or plant base may not stand on the path, a door track, the bridge or in the water (crowns may overhang)"""
        _, _, rd, rw, pd, pw, _ = build_height(np.array([px]), np.array([py]))
        if pd[0] < pw + 1.6 or rd[0] < rw[0] + 0.8: return False
        for tr_ in TRACKS:
            if polyline_dist(np.array([px]), np.array([py]), tr_)[0][0] < 2.0: return False
        if abs(px - bx) < 5 and abs(py - by) < 6: return False
        return True
    def free(px, py, r):
        if not base_ok(px, py): return False
        if any(abs(px - cx) < hw + 1.5 and cy - dp - 1 < py < cy + 18 for cx, cy, hw, dp, _, _ in PLOTS): return False
        return all(math.hypot(px - a, py - b) >= r for a, b in placed)
    # trees by Poisson disk: radius shrinks where a density field says "wood", grows in the meadows
    def tree_r(x, y):
        d = fbm(x * 0.045, y * 0.045, 121); d = np.clip((d - 0.38) / 0.3, 0, 1)
        _, _, rd, rw, _, _, _ = build_height(np.array([x]), np.array([y]))
        d = max(d, 0.6 * math.exp(-max(0.0, rd[0] - rw[0]) / 8.0))   # denser by the water
        return float(6.0 + 10.0 * (1 - d))
    def pl(n): return Image.open(os.path.join(ROOT, 'assets/r3d_test', 'pl_' + n + '.png'))
    PLW = {'shrub1': 4.17, 'shrub2': 2.83, 'shrub3': 5.83, 'flower_red': 3.5, 'flower_pink': 3.83, 'flower_white': 3.67, 'fern1': 5.6, 'fern2': 7.0, 'agave': 3.8}
    PLI = {k: pl(k) for k in PLW}
    def moist_at(x, y):
        _, _, rd, rw, _, _, _ = build_height(np.array([x]), np.array([y])); return math.exp(-max(0.0, rd[0] - rw[0]) / 10.0)
    # groves: Poisson-disk grove centres; each grove has a core of trees with graded sizes, a skirt of shrubs
    # and ferns around it, and flowers on its sunny (upper-left) side. Meadows stay open between groves.
    def grove_r(x, y):
        d = np.clip((fbm(x * 0.04, y * 0.04, 121) - 0.35) / 0.3, 0, 1); return float(10.0 + 8.0 * (1 - d))
    for gx, gy in poisson(grove_r, 4, 8, WX - 4, WY - 2, rng, rmin=10.0):
        mo = moist_at(gx, gy)
        ntree = int(rng.integers(2, 5)) + (1 if mo > 0.5 else 0)
        core = []
        for t_ in range(ntree):
            for _ in range(12):
                px, py = gx + rng.normal(0, 2.8), gy + rng.normal(0, 2.2)
                blocks_view = any(abs(px - cx) < hw + 6 and cy < py < cy + 27 for cx, cy, hw, dp, _, _ in PLOTS)   # keep tree crowns off the yards
                blocks_view |= any(abs(px - fx) < 9 and fy - 12 < py < fy + 16 for _, fx, fy in POOLS)        # ...and off the waterfalls
                if 3 < px < WX - 3 and 7 < py < WY - 1 and not blocks_view and free(px, py, 4.5) and flat_ok(px, py, 1.0, 1.4, 1.5):
                    pool = palms if rng.random() < 0.15 + 0.7 * mo else broad   # painted trees only (user prefers them to the coded ones)
                    im, w = pool[int(rng.integers(len(pool)))]
                    w *= (1.08 if t_ == 0 else rng.uniform(0.78, 0.95))           # one big tree, smaller ones around it
                    sprites.append((py, im, px, py, w)); placed.append((px, py)); core.append((px, py)); break
        if not core: continue
        cx_ = np.mean([c[0] for c in core]); cy_ = np.mean([c[1] for c in core])
        nsk = int(rng.integers(5, 10))
        for k in range(nsk):   # skirt: shrubs and ferns ringing the grove, biggest nearest the trees
            ang = rng.uniform(0, 2 * math.pi); rad = rng.uniform(4.5, 8.0)
            px, py = cx_ + rad * math.cos(ang), cy_ + rad * 0.8 * math.sin(ang)
            if not (3 < px < WX - 3 and 7 < py < WY - 1) or not free(px, py, 2.4) or not flat_ok(px, py, 0.7): continue
            sunny_side = math.cos(ang + 2.3) > 0.3                     # upper-left faces the sun
            if sunny_side and rng.random() < 0.6: n = str(rng.choice(['flower_red', 'flower_pink', 'flower_white']))
            elif mo > 0.45 or rng.random() < 0.35: n = str(rng.choice(['fern1', 'fern2', 'agave']))
            else: n = str(rng.choice(['shrub1', 'shrub2', 'shrub3'])) if rad < 6.5 else 'shrub2'
            sprites.append((py, PLI[n], px, py, PLW[n] * rng.uniform(0.9, 1.15))); placed.append((px, py))
    # a few lone flowering bushes and agaves out in the meadows
    for px, py in poisson(lambda x, y: 9.0, 4, 8, WX - 4, WY - 2, rng, rmin=9.0):
        if rng.random() < 0.55 or not free(px, py, 4.0) or not flat_ok(px, py, 0.7): continue
        n = str(rng.choice(['flower_red', 'flower_pink', 'flower_white', 'agave', 'shrub2']))
        sprites.append((py, PLI[n], px, py, PLW[n])); placed.append((px, py))
    # boulders strung along the cliff tops
    ntop = 0
    for _ in range(4000):
        if ntop >= 16: break
        px, py = rng.uniform(3, WX - 3), rng.uniform(6, WY - 3)
        h0 = ground_h(px, py); h1 = ground_h(px, py + 3.0)
        _, _, rd, rw, pd, pw, _ = build_height(np.array([px]), np.array([py]))
        if h0 - h1 > 3.5 and abs(ground_h(px, py - 1.2) - h0) < 0.5 and rd[0] > rw[0] + 1.5 and pd[0] > pw + 1.5 and free(px, py, 2.5):
            im = bould[int(rng.integers(3))] if rng.random() < 0.7 else rock
            sprites.append((py, im, px, py, rng.uniform(2.2, 3.8))); placed.append((px, py)); ntop += 1
    # rocks in the river shallows and along the banks (they break the water into foam)
    nr = 0
    for _ in range(3000):
        if nr >= 14: break
        px, py = rng.uniform(3, WX - 3), rng.uniform(6, WY - 2)
        _, wa, rd, rw, pd, pw, _ = build_height(np.array([px]), np.array([py]))
        if (rw[0] - 1.2 < rd[0] < rw[0] + 0.6 or (rd[0] < 1.0 and rng.random() < 0.3)) and pd[0] > pw + 3 and all(math.hypot(px - a, py - b) > 4 for a, b in placed):
            sprites.append((py, bould[int(rng.integers(3))], px, py, rng.uniform(1.8, 3.2))); placed.append((px, py)); nr += 1
    # boulders at the feet of the cliffs
    nb = 0
    for _ in range(3000):
        if nb >= 12: break
        px, py = rng.uniform(3, WX - 3), rng.uniform(8, WY - 1)
        h0 = ground_h(px, py); h1 = ground_h(px, py - 2.0)
        _, _, rd, rw, pd, pw, _ = build_height(np.array([px]), np.array([py]))
        if h1 - h0 > 2.5 and rd[0] > rw[0] + 1.5 and pd[0] > pw + 1.5 and free(px, py, 3):
            sprites.append((py, bould[int(rng.integers(3))] if rng.random() < 0.5 else rock, px, py, rng.uniform(3, 5.5))); placed.append((px, py)); nb += 1
    print('trees', len([1 for s_ in sprites if s_[4] > 10]), 'boulders', nb, 'pools', POOLS)
    # reeds along the banks: tiny generated tufts
    reeds = []
    for k in range(3):
        r = Image.new('RGBA', (7, 8)); px_ = r.load()
        for b in range(4):
            x = 1 + b + int(rng.integers(-1, 2)) % 5; hgt = int(rng.integers(4, 8))
            for yy in range(8 - hgt, 8): px_[min(6, max(0, x)), yy] = (52 + 20 * (yy < 8 - hgt + 2), 110 + 30 * (yy < 8 - hgt + 2), 40, 255)
        reeds.append(r)
    for _ in range(4000):
        if len(reeds) > 3 + 60: break
        px, py = rng.uniform(2, WX - 2), rng.uniform(4, WY - 1)
        _, wa, rd, rw, pd, pw, _ = build_height(np.array([px]), np.array([py]))
        if rw[0] - 0.4 < rd[0] < rw[0] + 0.8 and pd[0] > pw + 3:
            im = reeds[int(rng.integers(3))]; sprites.append((py, im, px, py, 7 / PPU * 1.0)); reeds.append(None)
    # soft contact shadows under trees, bushes and boulders, cast down-right by the same sun
    sh = Image.new('L', base.size, 0); from PIL import ImageDraw, ImageFilter
    dr = ImageDraw.Draw(sh)
    for _, im, wx, wy, w in sprites:
        if im.width < 20: continue
        W_ = w * PPU; sx, sy = scr(wx, wy, ground_h(wx, wy))
        dr.ellipse((sx - W_ * 0.32 + W_ * 0.12, sy - W_ * 0.14, sx + W_ * 0.32 + W_ * 0.12, sy + W_ * 0.06), fill=135)
    sh = sh.filter(ImageFilter.GaussianBlur(3))
    darkk = Image.new('RGBA', base.size, (10, 32, 44, 255)); darkk.putalpha(sh)
    base.alpha_composite(darkk)
    fall = ids == 4
    fy_, fx_ = np.nonzero(fall)
    if len(fy_):
        bp = base.load()
        for _ in range(len(fy_) // 9):
            i = int(rng.integers(len(fy_))); x = fx_[i] + int(rng.normal(0, 4)); y = fy_[i] + int(abs(rng.normal(0, 6))) + 2
            if 0 <= x < base.width and 0 <= y < base.height:
                r_, g_, b_, a_ = bp[x, y]; k_ = rng.uniform(0.5, 0.9)
                bp[x, y] = (int(r_ + (240 - r_) * k_), int(g_ + (250 - g_) * k_), int(b_ + (250 - b_) * k_), 255)
    from PIL import ImageEnhance
    def vary(im):   # per-instance variation: shift hue, saturation and brightness a little
        if im.width < 20 or getattr(im, 'is_house', False): return im
        a = np.array(im.convert('RGBA')).astype(np.float32); rgb_ = a[..., :3]
        h_ = rng.uniform(-1, 1); l_ = rng.uniform(0.92, 1.08)
        rgb_ = rgb_ * l_ + np.array([h_ * 10, h_ * 4, -h_ * 6])
        a[..., :3] = np.clip(rgb_, 0, 255); return Image.fromarray(a.astype(np.uint8), 'RGBA')
    # gameplay data: each tree/plant collides only at its base, and sorts by its base line, so a character
    # standing north of the trunk is drawn behind the crown
    import json
    objs_out = []
    TREE_IMS = {id(im_) for im_, _ in palms + broad}
    for sy_, im, wx, wy, w in sprites:
        if id(im) in TREE_IMS:
            kind = 'palm' if any(im is p_ for p_, _ in palms) else 'tree'
            objs_out.append(dict(kind=kind, x=round(wx, 2), y=round(wy, 2), sortY=round(wy, 2), solid=dict(rx=round(w * 0.07 + 0.5, 2), ry=0.7)))
        elif w < 8 and im.width >= 20 and id(im) not in {id(v) for v in PR.values()}:
            objs_out.append(dict(kind='plant', x=round(wx, 2), y=round(wy, 2), sortY=round(wy, 2), solid=dict(rx=round(w * 0.3, 2), ry=round(w * 0.15, 2))))
    json.dump(objs_out, open(out.replace('.png', '_objects.json'), 'w'), indent=0)
    DEMO = os.environ.get('WALKDEMO')
    if DEMO:
        sc = Image.open(os.path.join(ROOT, 'assets/sprites/scally/cheeky_walk_0.png')).convert('RGBA')
        trees_ = [o for o in objs_out if o['kind'] == 'tree']
        t0 = sorted(trees_, key=lambda o: abs(o['x'] - 40) + abs(o['y'] - 70))[0]
        # one Scally just behind (north of) the trunk, one in front (south of) another tree
        t1 = sorted(trees_, key=lambda o: abs(o['x'] - 20) + abs(o['y'] - 80))[0] if len(trees_) > 1 else t0
        sprites.append((t0['y'] - 1.5, sc, t0['x'] + 0.8, t0['y'] - 1.5, 8.5))
        sprites.append((t1['y'] + 2.5, sc, t1['x'] - 1.0, t1['y'] + 2.5, 8.5))
    def foot(im):
        """where the trunk/base actually touches the ground inside the sprite: lowest solid row and its centre"""
        a = np.array(im.convert('RGBA'))[..., 3] > 128
        rows = np.nonzero(a.sum(1) >= 3)[0]
        if not len(rows): return im.height, im.width / 2
        br = rows.max(); band = a[max(0, br - 6):br + 1]
        xs_ = np.nonzero(band.any(0))[0]
        return br + 1, (xs_.min() + xs_.max()) / 2
    for _, im, wx, wy, w in sorted(sprites, key=lambda s: s[0]):
        if w > 6 and w < 17: im = vary(im)
        fr_, fx_ = foot(im) if w < 17 else (im.height, im.width / 2)   # houses keep their own anchor
        W_ = max(1, round(w * PPU)); H_ = max(1, round(W_ * im.height / im.width)); k_ = W_ / im.width
        sx, sy = scr(wx, wy, ground_h(wx, wy))
        base.alpha_composite(im.resize((W_, H_), Image.NEAREST), (round(sx - fx_ * k_), round(sy - fr_ * k_)))
    bx0, by0 = scr(1.5, 1.5, 14)[0], scr(1.5, 6.0, 14)[1]; bx1, by1 = scr(WX - 1.5, WY - 6.0, 0)
    final = base.crop((int(bx0), int(max(0, by0)), int(bx1), int(min(base.height, by1)))).convert('RGB')
    final.save(out.replace('.png', '_nolut.png'))
    # palette LUT: snap every colour to the target image's own palette (a 32-level 3D lookup table)
    if os.environ.get('LUT', '1') == '1':
        # palette source: the target image plus a strip of the painted island (both in the locked style)
        t1 = Image.open(os.path.join(ROOT, 'docs/style/target_style.png')).convert('RGB')
        t2 = Image.open('/tmp/ground0.png').convert('RGB').crop((3600, 3300, 5400, 4500)).resize((900, 600))
        src_ = Image.new('RGB', (t1.width + t2.width, max(t1.height, t2.height))); src_.paste(t1, (0, 0)); src_.paste(t2, (t1.width, 0))
        tq = src_.quantize(colors=int(os.environ.get('LUTN', '192')), method=Image.Quantize.MEDIANCUT)
        pal = np.array(tq.getpalette()[:int(os.environ.get('LUTN', '192')) * 3], np.float32).reshape(-1, 3)
        g = (np.arange(32) * 255 / 31).astype(np.float32)
        R_, G_, B_ = np.meshgrid(g, g, g, indexing='ij'); q = np.stack([R_, G_, B_], -1).reshape(-1, 3)
        def lin(c): return (c / 255) ** 2.2
        wts = np.array([0.3, 0.59, 0.11])
        d = (((lin(q)[:, None, :] - lin(pal)[None, :, :]) ** 2) * wts).sum(-1)
        lut = pal[d.argmin(1)].reshape(32, 32, 32, 3)
        a_ = np.array(final, np.float32); idx = np.clip(np.round(a_ / 255 * 31), 0, 31).astype(int)
        mapped = lut[idx[..., 0], idx[..., 1], idx[..., 2]]
        k = float(os.environ.get('LUTMIX', '0.65'))
        final = Image.fromarray(np.clip(mapped * k + a_ * (1 - k), 0, 255).astype(np.uint8))
    final.save(out)
    if DEMO:   # debug view: base collision ellipses and sort lines
        dbg = final.convert('RGBA'); from PIL import ImageDraw as _ID; dd = _ID.Draw(dbg)
        for o in objs_out:
            sx, sy = scr(o['x'], o['y'], ground_h(o['x'], o['y'])); sx -= int(bx0); sy -= int(max(0, by0))
            rx, ry = o['solid']['rx'] * PPU, o['solid']['ry'] * PPU
            col = (255, 40, 40, 255) if o['kind'] != 'plant' else (255, 200, 40, 255)
            dd.ellipse((sx - rx, sy - ry, sx + rx, sy + ry), outline=col)
            if o['kind'] != 'plant': dd.line((sx - rx * 2.5, sy, sx + rx * 2.5, sy), fill=(60, 160, 255, 255))
        dbg.convert('RGB').save(out.replace('.png', '_collision.png'))
    print(out, base.size)


if __name__ == '__main__':
    main(sys.argv[1])
