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
RIVER = smooth_curve([(78, -2), (84, 18), (72, 36), (80, 56), (70, 74), (76, 92)])
PATH = smooth_curve([(-2, 78), (22, 70), (38, 52), (60, 44), (95, 40), (122, 26)])


def base_height(x, y):
    """terraces stepping up to the north, with jagged noisy cliff lines and gentle undulation"""
    t = (WY - y) / WY * 2.6 + 0.55 * (fbm(x * 0.045, y * 0.045, 3) - 0.5) + 0.12 * (fbm(x * 0.2, y * 0.2, 9) - 0.5)
    lvl = np.floor(t); fr = t - lvl
    step = np.clip((fr - 0.95) / 0.05, 0, 1); step = step * step * (3 - 2 * step)
    h = 4.5 * (lvl + step) + 0.5 * fbm(x * 0.08, y * 0.08, 5)
    h -= 0.9 * np.clip(ridged(x * 0.05, y * 0.05, 11) - 0.82, 0, 1) * 6  # erosion gullies
    return h


def build_height(x, y):
    h = base_height(x, y)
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
    w = 3.2 + 1.2 * (y / WY)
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
    gm = fbm(AX * 0.045, AY * 0.045, 61) > 0.55
    grass[gm] = grass2[gm]
    grass *= (0.88 + 0.24 * fbm(AX * 0.03, AY * 0.03, 71))[..., None]
    alb = grass.copy()
    dirty = ((n1 > 0.74) & (slope < 1.0)) | ((slope > 0.9) & (slope < 2.2))
    alb[dirty] = dirt[dirty] * 0.85 + grass[dirty] * 0.15
    # river banks: sand/dirt lip
    bank = (RDa < RWa + 1.2 + 0.8 * n1) & (Wa <= Ha)
    alb[bank] = dirt[bank] * np.array([1.05, 1.0, 0.9])
    worn = (PDa > 2.6) & (PDa < 3.4 + 0.9 * fbm(AX * 0.5, AY * 0.5, 81)) & (Wa <= Ha)
    alb[worn] = dirt[worn] * 0.8 + alb[worn] * 0.2
    # water: depth absorption, caustics, flow streaks running downstream
    depth = np.clip(Wa - Ha, 0, 3)
    shallow, deep = np.array([110, 215, 210]), np.array([22, 120, 150])
    a = np.clip(depth / 0.9, 0, 1)[..., None]
    wcol = shallow * (1 - a) + deep * a
    caus = fbm(AX * 0.9, AY * 0.6 - 0.0, 31)
    wcol += (np.abs(caus - 0.5) < 0.04)[..., None] * 60 * (1 - a * 0.6)
    flow = fbm(AX * 1.6, AY * 0.25, 41)
    wcol += (flow > 0.7)[..., None] * np.array([70, 50, 40])
    foam = (np.abs(RDa - RWa + 0.6) < 0.35 + 0.25 * fbm(AX * 0.8, AY * 0.8, 51))
    isw = Wa > Ha
    alb[isw] = wcol[isw]
    alb[isw & foam] = np.array([225, 245, 245])
    for _, px_, py_ in POOLS:   # churned white water in the plunge pools
        dpool = np.hypot(AX - px_, AY - py_)
        churn = isw & (dpool < 5.5) & (fbm(AX * 0.9, AY * 0.9, 91) > 0.48 + dpool * 0.06)
        alb[churn] = np.array([235, 250, 250])
    # lily pads in the calmer water
    gx_, gy_ = np.floor(AX / 2.2), np.floor(AY / 2.2)
    hsh = _hash(gx_.astype(np.int64), gy_.astype(np.int64), 5)
    cx_ = (gx_ + 0.3 + 0.4 * _hash(gx_.astype(np.int64), gy_.astype(np.int64), 6)) * 2.2
    cy_ = (gy_ + 0.3 + 0.4 * _hash(gx_.astype(np.int64), gy_.astype(np.int64), 7)) * 2.2
    pad = isw & (hsh > 0.8) & (np.hypot(AX - cx_, AY - cy_) < 0.55) & (depth > 0.3) & (np.abs(RDa - RWa) > 1.0)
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
    for j in range(ny - 1):
        for i in range(nx - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            zs = [S[b, a] for a, b in q]
            dz = max(zs) - min(zs)
            wet = all(iswater[b, a] for a, b in q)
            path = any(onpath[b, a] for a, b in q)
            if wet and dz > 0.5: mat, part = 32, part_fall
            elif dz > 0.75 and not path: mat, part = 31, part_rock
            elif path: mat, part = 33, (part_riser if dz > 0.45 else part_path)
            else: mat, part = 30, part_ground
            P = [(xs[a], ys[b], S[b, a]) for a, b in q]
            N = [(Nx[b, a], Ny[b, a], Nz[b, a]) for a, b in q]
            if mat == 30 or mat == 32: UV = [(xs[a], ys[b]) if mat == 30 else (xs[a], -S[b, a]) for a, b in q]
            elif mat == 31: UV = [(xs[a] + 0.5 * ys[b], -S[b, a]) for a, b in q]
            else: UV = [(xs[a], ys[b] - S[b, a]) for a, b in q]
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
    fr_len = (1 + 3 * fbm(np.arange(W2)[None, :] * 0.35, np.zeros((1, W2)), 101)).astype(int)
    fringe = np.zeros_like(rock)
    for k in range(1, 5):
        above = np.roll(ids, k, 0) == 2
        fringe |= rock & above & (k <= fr_len)
    src = np.roll(rgb, 2, 0)
    rgb[fringe] = src[fringe] * 0.72
    lum = rgb.mean(-1, keepdims=True); rgb = np.clip(lum + (rgb - lum) * 1.1, 0, 255)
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
    house = Image.open(os.path.join(ROOT, 'assets/r3d_test/house_3d.png'))
    for hx, hy in [(30, 30), (24, 34), (36, 26), (20, 24), (40, 34), (16, 40)]:
        if flat_ok(hx, hy - 6, 7): sprites.append((hy, house, hx, hy, 17.67)); break
    placed = [(s_[2], s_[3] - 4) for s_ in sprites] + [(s_[2] + dx, s_[3] - 4) for s_ in sprites for dx in (-6, 6)]
    palm = Image.open(os.path.join(ROOT, 'assets/r3d_test/palm_3d.png'))
    objs = os.path.join(ROOT, 'src/blueprint/artObjects.generated.ts')
    import re
    src = open(objs).read()
    def objfile(name):
        mm = re.search(r"^  %s: \{ src: require\('\.\./\.\./([^']+)'\)" % name, src, re.M); return os.path.join(ROOT, mm.group(1))
    def load(n): return Image.open(os.path.join(ROOT, 'assets/recovered', n + '.png')).convert('RGBA')
    palms = [(load(f'palm_{i}'), w) for i, w in ((0, 15), (1, 13.67), (2, 13), (3, 13), (4, 13), (5, 14), (6, 14), (7, 14))] + [(palm, 14.2)]
    broad = [(load(f'tree_{i}'), 16.33) for i in range(4)] + [(load(f'jungle_{i}'), 15.33) for i in range(4)]
    bush = Image.open(os.path.join(ROOT, 'assets/sprites/tortuga_town/v3/bush.png')).convert('RGBA')
    rock = load('rock_3'); stump = load('stump_0')
    HOUSE = [(s_[2], s_[3]) for s_ in sprites]
    def free(px, py, r):
        if any(abs(px - hx) < 11 and hy - 13 < py < hy + 20 for hx, hy in HOUSE): return False
        if abs(px - bx) < 9 and by - 8 < py < by + 18: return False
        return all(math.hypot(px - a, py - b) >= r for a, b in placed)
    # trees in loose clusters: palms low down and by the river, broadleaf and jungle trees up the terraces
    centres = [(rng.uniform(5, WX - 5), rng.uniform(10, WY - 2)) for _ in range(18)]
    for cx, cy in centres:
        for _ in range(int(rng.integers(4, 9))):
            px, py = cx + rng.normal(0, 5), cy + rng.normal(0, 4)
            if not (3 < px < WX - 3 and 7 < py < WY - 1) or not free(px, py, 6.0) or not flat_ok(px, py, 1.0, 1.4, 1.5): continue
            hh = ground_h(px, py); _, _, rd, rw, _, _, _ = build_height(np.array([px]), np.array([py]))
            near_river = rd[0] < rw[0] + 9
            pool = palms if (near_river and rng.random() < 0.8) or rng.random() < 0.35 else broad
            im, w = pool[int(rng.integers(len(pool)))]
            w *= rng.uniform(0.9, 1.08)
            sprites.append((py, im, px, py, w)); placed.append((px, py))
    for _ in range(400):  # bushes and stumps filling gaps
        px, py = rng.uniform(3, WX - 3), rng.uniform(7, WY - 1)
        if len([s_ for s_ in sprites if s_[1] in (bush, stump)]) > 26: break
        if not free(px, py, 3.2) or not flat_ok(px, py, 0.8): continue
        im, w = (bush, rng.uniform(3.2, 4.6)) if rng.random() < 0.88 else (stump, 4)
        sprites.append((py, im, px, py, w)); placed.append((px, py))
    # boulders at the feet of the cliffs
    nb = 0
    for _ in range(3000):
        if nb >= 12: break
        px, py = rng.uniform(3, WX - 3), rng.uniform(8, WY - 1)
        h0 = ground_h(px, py); h1 = ground_h(px, py - 2.0)
        _, _, rd, rw, pd, pw, _ = build_height(np.array([px]), np.array([py]))
        if h1 - h0 > 2.5 and rd[0] > rw[0] + 1.5 and pd[0] > pw + 1.5 and free(px, py, 3):
            sprites.append((py, rock, px, py, rng.uniform(3, 5.5))); placed.append((px, py)); nb += 1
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
        dr.ellipse((sx - W_ * 0.32 + W_ * 0.12, sy - W_ * 0.14, sx + W_ * 0.32 + W_ * 0.12, sy + W_ * 0.06), fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(3))
    darkk = Image.new('RGBA', base.size, (20, 40, 30, 255)); darkk.putalpha(sh)
    base.alpha_composite(darkk)
    for _, im, wx, wy, w in sorted(sprites, key=lambda s: s[0]):
        W_ = max(1, round(w * PPU)); H_ = max(1, round(W_ * im.height / im.width))
        sx, sy = scr(wx, wy, ground_h(wx, wy))
        base.alpha_composite(im.resize((W_, H_), Image.NEAREST), (round(sx - W_ / 2), round(sy - H_)))
    bx0, by0 = scr(1.5, 1.5, 14)[0], scr(1.5, 6.0, 14)[1]; bx1, by1 = scr(WX - 1.5, WY - 1.5, 0)
    base.crop((int(bx0), int(max(0, by0)), int(bx1), int(min(base.height, by1)))).convert('RGB').save(out)
    print(out, base.size)


if __name__ == '__main__':
    main(sys.argv[1])
