# The wheel library (docs/systems/139 §1-4, §2-2b; the method of docs/systems/141 "인게임 마감 차이 조사" item 4): a wheel is a
# low-poly turned section (the rim about a 16-gon in the race model), its spokes a flat painting with the windows cut by the
# picture's alpha (material slot `cutout`), painted silver (no chrome), a plain tyre with a painted sidewall, a dark barrel
# behind the spokes, a brake disc and a caliper block. Nothing here is taken from another game's files or from a branded
# wheel: the designs are generic period patterns (five-spoke, cross-lace mesh, multi-spoke, twin five).
#
# Numbers are the car's (mm: x back, y to the car's LEFT, z up). A wheel is made for the car's LEFT side about its own
# origin, the hub's mounting face on the axle line (y grows outboard); `placed()` moves it to a hub and mirrors it for the
# right side. The geometry and the painting need no Blender (plain Python + PIL); Blender only draws the check sheet.
#   python tools/blender/carlib/wheels.py --export     -> render/car/wheels/pkg2/ (atlas.png, wheels.json, <wheel>/car.json + parts)
#   python tools/blender/carlib/wheels.py --sheet      -> docs/reference/wheels/wheel_sheet.jpg (needs bpy)
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PKG = os.path.join(ROOT, 'render', 'car', 'wheels', 'pkg2')
SLOTS = ['painted', 'cutout', 'dark']          # painted: white under the picture; cutout: the same, the picture's alpha cut away; dark: unpainted black
SEG = {'race': 16, 'close': 24}                # sides round the wheel
SEG_DISC = {'race': 12, 'close': 18}
SHARP = 38.0                                   # two bands of the section meeting at more than this: a crease

# ------------------------------------------------------------------------------------------------ the designs
# Painted numbers are fractions of the face's radius (the spoke plane inside the lip). spokes: (count, [(r, half width)...],
# lean in degrees from hub to rim, the angle a pair's two spokes stand apart at hub and rim). dish: how deep the lip's wall
# is (mm); concave: how much deeper the centre sits than the spokes' outer ends (mm).
DESIGNS = {
    'five':  {'label': '5-spoke', 'spokes': 5, 'st': [(0.18, 0.200), (0.46, 0.132), (0.76, 0.118), (0.99, 0.165)], 'hub': 0.30, 'ring': 0.925, 'fillet': 0.034, 'ridge': 0.36,
              'lugs': 5, 'lug_r': 0.175, 'dish': 22.0, 'concave': 20.0},
    'mesh':  {'label': 'cross-spoke mesh', 'spokes': 12, 'st': [(0.26, 0.028), (0.99, 0.024)], 'lean': 22.5, 'cross': True, 'hub': 0.31, 'ring': 0.90, 'fillet': 0.009, 'ridge': 0.0,
              'lugs': 5, 'lug_r': 0.19, 'dish': 52.0, 'concave': 4.0},
    'multi': {'label': 'multi-spoke', 'spokes': 15, 'st': [(0.16, 0.052), (0.99, 0.040)], 'hub': 0.25, 'ring': 0.935, 'fillet': 0.012, 'ridge': 0.0,
              'lugs': 5, 'lug_r': 0.15, 'dish': 14.0, 'concave': 12.0},
    'twin':  {'label': 'twin 5-spoke', 'spokes': 5, 'st': [(0.16, 0.058), (0.99, 0.050)], 'pair': (9.0, 15.0), 'hub': 0.27, 'ring': 0.93, 'fillet': 0.018, 'ridge': 0.30,
              'lugs': 5, 'lug_r': 0.165, 'dish': 18.0, 'concave': 26.0},
}
# solid designs (docs/systems/147 §0-2 #6, §5-12 "스포크는 입체"): the face still the painting with its windows cut by the
# alpha, and round every window a wall `solid` mm deep (the spokes' own sides, in the metal's shade): the spokes read as
# thick metal from any angle and the windows are truly open onto the barrel, disc and caliper. `windows` gives each
# design's window outlines (face-radius units) as a function of the design; `col` the metal (silver if none); 4 lugs
# for the period's small cars. The older designs above stay flat cut-outs until their cars are exported again with them.
def _ring_windows(n, hub, ring, w_in, w_out, phase=0.0, steps=3):
    """radial-spoke windows: n spokes of half width w_in at the hub and w_out at the ring (face units, constant-width
    sides), each window the sector between two spokes from the hub circle to the inner ring"""
    out = []
    for k in range(n):
        a0 = phase + math.pi / 2 + 2 * math.pi * k / n; a1 = a0 + 2 * math.pi / n
        side = lambda a, r, sg, w: (r * math.cos(a) - sg * w * math.sin(a), r * math.sin(a) + sg * w * math.cos(a))
        P = [side(a0, hub + (ring - hub) * t, 1, w_in + (w_out - w_in) * t) for t in [j / steps for j in range(steps + 1)]]
        P = [q for q in P if math.hypot(*q) > hub * 1.02 and math.hypot(*q) < ring * 0.995]
        ang = lambda q: math.atan2(q[1], q[0])
        e0 = ang(side(a0, ring, 1, w_out)); e1 = ang(side(a1, ring, -1, w_out))
        while e1 < e0: e1 += 2 * math.pi
        arc = max(2, round((e1 - e0) / math.radians(9)))
        P += [(ring * math.cos(e0 + (e1 - e0) * j / arc), ring * math.sin(e0 + (e1 - e0) * j / arc)) for j in range(arc + 1)]
        Q = [side(a1, hub + (ring - hub) * t, -1, w_in + (w_out - w_in) * t) for t in [j / steps for j in range(steps, -1, -1)]]
        P += [q for q in Q if math.hypot(*q) > hub * 1.02 and math.hypot(*q) < ring * 0.995]
        i0 = ang(side(a1, hub, -1, w_in)); i1 = ang(side(a0, hub, 1, w_in))
        while i0 < i1: i0 += 2 * math.pi
        arc = max(1, round((i0 - i1) / math.radians(14)))
        P += [(hub * math.cos(i0 + (i1 - i0) * j / arc), hub * math.sin(i0 + (i1 - i0) * j / arc)) for j in range(arc + 1)]
        out.append(P)
    return out
def _disc_windows(D):
    """the period's flat disc wheel (docs/reference/ae86/user/wheel_stock_4hole.jpg, read as shapes only): four radial
    slots on the cross (r 0.40..0.80, half width 0.085, round ends) and four crescent windows between them by the rim"""
    out = []
    for k in range(4):
        a = math.pi / 2 + k * math.pi / 2; ca, sa = math.cos(a), math.sin(a); w = 0.085; r0, r1 = 0.42, 0.80
        P = [(r0 * ca + w * sa, r0 * sa - w * ca)] + [((r1 - w) * ca + w * math.cos(a - math.pi / 2 + math.pi * j / 4), (r1 - w) * sa + w * math.sin(a - math.pi / 2 + math.pi * j / 4)) for j in range(5)]
        out.append(P + [(r0 * ca - w * sa, r0 * sa + w * ca)])
        b = a + math.pi / 4; ro, ri, h = 0.935, 0.74, math.radians(17)          # the crescent: an outer arc by the ring, an inner arc bulging out
        C = [(ro * math.cos(b + h * j / 3), ro * math.sin(b + h * j / 3)) for j in range(-3, 4)]
        C += [(ri * math.cos(b + h * 0.55 * j / 2), ri * math.sin(b + h * 0.55 * j / 2)) for j in range(2, -3, -1)]
        out.append(C)
    return out
DESIGNS.update({
    'disc4': {'label': '4-slot disc', 'windows': _disc_windows, 'hub': 0.30, 'ring': 1.0, 'fillet': 0.012, 'ridge': 0.0, 'lugs': 4, 'lug_r': 0.30, 'lug_phase': 0.0,
              'dish': 16.0, 'concave': 6.0, 'solid': 14.0, 'flat_face': True},
    'six':   {'label': '6-spoke', 'windows': lambda D: _ring_windows(6, 0.34, 0.90, 0.115, 0.085), 'hub': 0.30, 'ring': 0.90, 'fillet': 0.03, 'ridge': 0.0, 'lugs': 4, 'lug_r': 0.20,
              'dish': 20.0, 'concave': 22.0, 'solid': 18.0, 'col': (132, 98, 58)},
    'fifteen': {'label': '15-spoke', 'windows': lambda D: _ring_windows(15, 0.40, 0.90, 0.030, 0.026, steps=1), 'hub': 0.38, 'ring': 0.90, 'fillet': 0.01, 'ridge': 0.0, 'lugs': 4, 'lug_r': 0.22,
              'dish': 18.0, 'concave': 8.0, 'solid': 12.0},
})
SOLID = ('disc4', 'six', 'fifteen')
ORDER = ['five', 'mesh', 'multi', 'twin']
# the catalogue written by --export: the usual tyre for each rim (about 635 mm tall), a car's own script may ask for any other
STOCK = {14: {'width': 6.0, 'et': 25.0, 'tyre': (185, 60)}, 16: {'width': 7.0, 'et': 38.0, 'tyre': (205, 55)}, 17: {'width': 7.5, 'et': 40.0, 'tyre': (225, 45)}, 18: {'width': 8.0, 'et': 42.0, 'tyre': (225, 40)}}

# ------------------------------------------------------------------------------------------------ the picture's layout
N = 1024; CELL = 340                           # the wheel picture and one round cell on it
CELLS = {'five': (0, 0), 'mesh': (342, 0), 'multi': (684, 0), 'twin': (0, 342), 'tyre': (342, 342), 'disc': (684, 342),          # left, top
         'disc4': (684, 684, 340), 'six': (2, 772, 250), 'fifteen': (256, 772, 250)}          # (the solid designs in the free bottom row; left, top, size)
HALF = 0.976                                   # the cell's painted radius over half its side (a margin against bleeding)
FQ, WQ = 0.84, 0.92                            # a design cell's radii: the face inside FQ, the lip's wall FQ..WQ, its flange WQ..1
TQ = {'bead': 0.56, 'low': 0.64, 'bulge': 0.76, 'high': 0.86, 'shoulder': 0.93, 'edge': 1.0}          # the tyre cell: the sidewall unrolled by its stations
SWATCH = {'white': 0, 'tread': 1, 'iron': 2, 'red': 3, 'gold': 4, 'blue': 5, 'silver': 6, 'wall': 7, 'bronzewall': 8}
SW_COL = {'white': (255, 255, 255), 'tread': (33, 33, 36), 'iron': (76, 78, 83), 'red': (176, 36, 31), 'gold': (186, 150, 62), 'blue': (38, 78, 150), 'silver': (168, 171, 176),
          'wall': (128, 131, 138), 'bronzewall': (92, 68, 40)}          # a solid design's window walls (the metal in shade)
def swatch_px(name): return (40 + 72 * SWATCH[name], 732)
def polar_px(cell, q, a):
    l, t, S = (CELLS[cell] + (CELL,))[:3]; h = S / 2 * HALF; return (l + S / 2 + q * h * math.cos(a), t + S / 2 - q * h * math.sin(a))

# ------------------------------------------------------------------------------------------------ the size
def spec(design='five', rim=17, width=None, et=None, tyre=None, brake=True, caliper='iron', caliper_deg=25.0, disc=None):
    """a wheel's numbers: the rim's diameter (inches) and width (inches, bead seat to bead seat), its offset (ET, mm: the
    mounting face outboard of the rim's middle), the tyre (section width mm, aspect %), the spoke design, the brake (the
    caliper's colour swatch, where it sits: degrees from straight back, upward; the disc's radius, by the rim if not given)"""
    st = STOCK.get(int(rim), STOCK[17])
    return {'design': design, 'rim': float(rim), 'width': float(width if width is not None else st['width']), 'et': float(et if et is not None else st['et']),
            'tyre': tuple(tyre or st['tyre']), 'brake': bool(brake), 'caliper': caliper, 'caliper_deg': float(caliper_deg), 'disc': disc}
def wheel_id(s): return '%s_%d' % (s['design'], round(s['rim']))
def dims(s):
    """the wheel's main sizes (mm, y from the mounting face, outboard positive)"""
    D = DESIGNS[s['design']]; seat = s['rim'] * 25.4 / 2; W, asp = s['tyre']; H = W * asp / 100.0; c = -s['et']; hwl = s['width'] * 25.4 / 2 + 10.0
    yl = c + hwl; yi = c - hwl; rf = seat + 16.0; rw = seat - 8.0
    dish = max(min(D['dish'], yl - 16.0), 4.0); yf = yl - dish; yh = max(yf - D['concave'], min(12.0, yf))
    rb = rw - 4.0; rd = float(s['disc']) if s.get('disc') else rb - 30.0
    return {'tyreR': seat + H, 'rimR': seat, 'flangeR': rf, 'faceR': rw, 'tyreW': float(W), 'sidewall': H, 'centreY': c, 'outerY': c + max(W / 2.0, hwl), 'innerY': c - max(W / 2.0, hwl),
            'lipY': yl, 'backY': yi, 'faceY': yf, 'hubY': yh, 'barrelR': rb, 'discR': rd}

# ------------------------------------------------------------------------------------------------ the geometry
class Geom:
    """one material's triangles, indexed: positions, normals, uvs (px on the wheel picture until `finish`)"""
    def __init__(s): s.p = []; s.n = []; s.uv = []; s.i = []
    def vert(s, p, n, uv): s.p.append(p); s.n.append(n); s.uv.append(uv); return len(s.p) - 1
    def tri(s, a, b, c):
        pa, pb, pc = s.p[a], s.p[b], s.p[c]; u = [pb[k] - pa[k] for k in range(3)]; v = [pc[k] - pa[k] for k in range(3)]
        x = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if sum(k * k for k in x) < 1e-9: return
        nn = [s.n[a][k] + s.n[b][k] + s.n[c][k] for k in range(3)]
        s.i += [a, b, c] if sum(x[k] * nn[k] for k in range(3)) >= 0 else [a, c, b]          # the winding's cross product on the normal's side
    def tris(s): return len(s.i) // 3

def _norm2(a, b):
    """the outside of a section band a -> b ((y, r) pairs): on its left"""
    dy, dr = b[0] - a[0], b[1] - a[1]; L = math.hypot(dy, dr) or 1.0; return (-dr / L, dy / L)
def turned(out, path, n, turn=0.0):
    """a section turned about the wheel's axis. path: [(y, r, mat, uv, crease)] where mat and uv belong to the band that
    STARTS at the point (uv: f(angle, t along the band 0..1) -> px), crease forces a split of the normals at the point
    (None: by SHARP). The outside is on the left of the path's way."""
    bands = [(path[k], path[k + 1]) for k in range(len(path) - 1) if path[k][2]]
    nb = [_norm2(a, b) for a, b in bands]
    for k, (a, b) in enumerate(bands):
        def at(_, j):          # the normal at the band's end j (0, 1): the mean with the neighbour across a smooth joint
            o = k + (1 if j else -1); m = nb[k]
            if 0 <= o < len(bands) and (bands[o][0] is b if j else bands[o][1] is a):
                pt = b if j else a; cr = pt[4] if len(pt) > 4 else None
                ang = math.degrees(math.acos(max(-1.0, min(1.0, nb[k][0] * nb[o][0] + nb[k][1] * nb[o][1]))))
                if (cr is False) or (cr is None and ang <= SHARP and bands[o][0][2] == a[2]): m = (nb[k][0] + nb[o][0], nb[k][1] + nb[o][1]); L = math.hypot(*m) or 1.0; m = (m[0] / L, m[1] / L)
            return m
        g = out.setdefault(a[2], Geom()); uvf = a[3]; rows = []
        for j, pt in enumerate((a, b)):
            ny, nr = at(None, j); row = []
            for q in range(n + 1):
                ang = 2 * math.pi * (q + turn) / n; ca, sa = math.cos(ang), math.sin(ang)
                row.append(g.vert((pt[1] * ca, pt[0], pt[1] * sa), (nr * ca, ny, nr * sa), uvf(ang, float(j))))
            rows.append(row)
        for q in range(n):
            if a[1] > 1e-6: g.tri(rows[0][q], rows[0][q + 1], rows[1][q])
            if b[1] > 1e-6: g.tri(rows[0][q + 1], rows[1][q + 1], rows[1][q])
def _lerp(a, b, t): return a + (b - a) * t
def _pol(cell, q0, q1): return lambda ang, t: polar_px(cell, _lerp(q0, q1, t), ang)
def _sw(name): return lambda ang, t: swatch_px(name)

def build(s, lod='race'):
    """the wheel as {'wheel': {mat: Geom}, 'brake': {mat: Geom}}: `wheel` turns on the axle, `brake` (disc and caliper) stays"""
    D = DESIGNS[s['design']]; d = dims(s); n = SEG[lod]; close = lod == 'close'; cell = s['design']
    c, yl, yi, yf, yh = d['centreY'], d['lipY'], d['backY'], d['faceY'], d['hubY']; rf, rw, rb, rt = d['flangeR'], d['faceR'], d['barrelR'], d['tyreR']
    W = d['tyreW']; sw = W / 2.0; H = d['sidewall']; seat = d['rimR']; T = lambda a, b: _pol('tyre', TQ[a], TQ[b]); P = 'painted'
    wheel = {}
    # the tyre: inner bead, up the inner wall, across the tread, down the outer wall to the bead on the lip
    by = (yl - c) - (3.0 if close else 0.0)          # the bead's place from the rim's middle
    hi = lambda f: seat + H * f
    tyre = [(c - by, rf, P, T('bead', 'bulge'), True), (c - sw, hi(0.50), P, T('bulge', 'shoulder'), False), (c - sw * 0.965, hi(0.84), P, T('shoulder', 'edge'), False),
            (c - sw * 0.80, rt, P, _sw('tread'), False), (c + sw * 0.80, rt, P, T('edge', 'shoulder'), False)]
    if close: tyre += [(c + sw * 0.93, hi(0.91), P, T('shoulder', 'high'), False), (c + sw * 0.985, hi(0.74), P, T('high', 'bulge'), False), (c + sw, hi(0.50), P, T('bulge', 'low'), False), (c + _lerp(by, sw, 0.6), hi(0.24), P, T('low', 'bead'), False)]
    else: tyre += [(c + sw * 0.965, hi(0.84), P, T('shoulder', 'bulge'), False), (c + sw, hi(0.50), P, T('bulge', 'bead'), False)]
    tyre += [(c + by, rf, None, None, True)]
    turned(wheel, tyre, n)
    # the rim seen from outside: the lip's flange, its wall down to the spoke plane, the painted face to the centre
    R = lambda q0, q1: _pol(cell, q0, q1); rh = rw * D['hub']
    if close: rim = [(yl - 3.0, rf, P, R(1.0, 0.985), True), (yl, rf - 3.0, P, R(0.985, WQ + 0.012), None), (yl, rw + 2.5, P, R(WQ + 0.012, WQ - 0.012), None), (yl - 2.5, rw, P, R(WQ - 0.012, FQ), None)]
    else: rim = [(yl, rf, P, R(1.0, WQ), True), (yl, rw, P, R(WQ, FQ), True)]
    if close: rim += [(yf, rw, 'cutout', R(FQ, FQ * 0.66), True), (_lerp(yf, yh, 0.62), rw * 0.66, 'cutout', R(FQ * 0.66, FQ * D['hub']), False)]
    else: rim += [(yf, rw, 'cutout', R(FQ, FQ * D['hub']), True)]
    rim += [(yh, rh, 'cutout', R(FQ * D['hub'], 0.0), False), (yh, 0.0, None, None, True)]
    turned(wheel, rim, n)
    # behind the spokes: the dark barrel and its closed back; the wheel's inner side, a dark shallow cone
    K = 'dark'; w = _sw('white'); yb = yi + 16.0
    turned(wheel, [(yf - 1.0, rb, K, w, True), (yb, rb, K, w, True), (yb, 0.0, None, None, True)], n)
    turned(wheel, [(yi + 10.0, 0.0, K, w, True), (yi + 4.0, rb, K, w, True), (c - by, rf, None, None, True)], n)
    if D.get('windows'): _walls(wheel, D, s, d, lod)
    out = {'wheel': wheel}
    if s['brake']:
        nd = SEG_DISC[lod]; rd = d['discR']; yd = -10.0; br = {}
        disc = [(yd, rd, P, lambda ang, t: polar_px('disc', _lerp(1.0, 0.52, t), ang), True), (yd, rd * 0.52, P, _sw('iron'), True), (yd + 14.0, rd * 0.40, P, _sw('iron'), True), (yd + 14.0, 0.0, None, None, True)]
        if close: disc = [(yd - 22.0, rd, P, _sw('iron'), True)] + disc
        turned(br, disc, nd, 0.5)
        # the caliper: a block over the disc's edge, curved with it
        g = br.setdefault(P, Geom()); uv = swatch_px(s['caliper']); a0 = math.radians(s['caliper_deg']); span = math.radians(27.0); r0, r1 = rd * 0.60, min(rd + 16.0, rb - 6.0); y0, y1 = yd - 34.0, min(yd + 20.0, yf - 6.0)
        steps = 3 if close else 2; ring = []
        for k in range(steps + 1):
            a = a0 - span + 2 * span * k / steps; ca, sa = math.cos(a), math.sin(a); ring.append([(r * ca, y, r * sa) for r, y in ((r0, y1), (r1, y1), (r1, y0), (r0, y0))])
        def quad(pts, nrm): ids = [g.vert(p, nrm, uv) for p in pts]; g.tri(ids[0], ids[1], ids[2]); g.tri(ids[0], ids[2], ids[3])
        for k in range(steps):
            A, B = ring[k], ring[k + 1]; am = a0 - span + 2 * span * (k + 0.5) / steps; cm, sm = math.cos(am), math.sin(am)
            quad([A[0], A[1], B[1], B[0]], (0.0, 1.0, 0.0)); quad([A[1], A[2], B[2], B[1]], (cm, 0.0, sm)); quad([A[3], A[0], B[0], B[3]], (-cm, 0.0, -sm))
        for A, sg in ((ring[0], -1.0), (ring[-1], 1.0)):
            a = a0 + sg * span; quad(A, (-math.sin(a) * sg, 0.0, math.cos(a) * sg))
        out['brake'] = br
    return out

def _walls(wheel, D, s, d, lod):
    """a solid design's window walls (147 §5-12): each window's outline (face units: FQ of the cell is the face radius rw)
    laid on the face's turned surface and drawn back `solid` mm along the axle, looking into the window; the metal's shade
    (a swatch). The race model takes every other point of a long outline"""
    rw, yf, yh = d['faceR'], d['faceY'], d['hubY']; rh = rw * D['hub']; t = D['solid']; close = lod == 'close'
    fy = lambda r: yh if r <= rh else yf if r >= rw else yh + (yf - yh) * (r - rh) / (rw - rh)
    g = wheel.setdefault('painted', Geom()); uv = swatch_px('bronzewall' if D.get('col') else 'wall')
    for W in D['windows'](D):
        if not close and len(W) > 10: W = W[::2]
        P = [(q[0] * rw, q[1] * rw) for q in W]; n = len(P)
        area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)); sg = 1.0 if area > 0 else -1.0
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]; ex, ez = b[0] - a[0], b[1] - a[1]; L = math.hypot(ex, ez) or 1.0
            nx, nz = -ez / L * sg, ex / L * sg          # into the window (the outline runs round it)
            ya, yb = fy(math.hypot(*a)) - 0.5, fy(math.hypot(*b)) - 0.5
            v = [g.vert((a[0], ya, a[1]), (nx, 0.0, nz), uv), g.vert((b[0], yb, b[1]), (nx, 0.0, nz), uv), g.vert((b[0], yb - t, b[1]), (nx, 0.0, nz), uv), g.vert((a[0], ya - t, a[1]), (nx, 0.0, nz), uv)]
            g.tri(v[0], v[1], v[2]); g.tri(v[0], v[2], v[3])

def tri_counts(built): return {part: sum(g.tris() for g in mats.values()) for part, mats in built.items()}

def placed(g, hub=(0.0, 0.0, 0.0), side=1, shift=0.0, rect=None, atlas=N):
    """a Geom as a pkg2 part file at a hub: side 1 the car's left, -1 its right (mirrored, the winding turned); shift moves
    it along the axle (outboard positive) before that; rect (left, top, size in px of a square on a picture `atlas` px wide)
    lays the wheel picture into a car's own picture"""
    l, t, sz = rect or (0.0, 0.0, float(N)); k = sz / N; pos = []; nor = []; uvs = []
    for p, nv, uv in zip(g.p, g.n, g.uv):
        pos += [round(hub[0] + p[0], 1), round(hub[1] + side * (p[1] + shift), 1), round(hub[2] + p[2], 1)]; nor += [round(nv[0], 3), round(side * nv[1], 3), round(nv[2], 3)]
        uvs += [round((l + uv[0] * k) / atlas, 4), round(1 - (t + uv[1] * k) / atlas, 4)]
    idx = list(g.i)
    if side < 0: idx = [j for q in range(0, len(idx), 3) for j in (idx[q], idx[q + 2], idx[q + 1])]
    return {'positions': pos, 'normals': nor, 'uvs': uvs, 'indices': idx}

def car_parts(out_dir, hubs, specs, rect, atlas, anchor='mount', lods=('race', 'close')):
    """a car's script puts library wheels into its own package: the part files written to out_dir (`<lod>_wheel_FL_painted.json`
    ...), their uvs on the car's picture inside `rect` (where the script pasted `paint()`), -> {lod: [part entries]}.
    specs: one spec, or {'F': spec, 'R': spec}. anchor: 'mount' = the hub is the mounting face, 'outer' = the hub is the
    tyre's outer face (the stand-in wheels' convention), 'centre' = the tyre's middle."""
    out = {}
    for lod in lods:
        rows = out[lod] = []
        for h, at in hubs.items():
            s = specs[h[0]] if 'design' not in specs else specs; d = dims(s); side = 1 if at[1] >= 0 else -1; shift = {'mount': 0.0, 'outer': -d['outerY'], 'centre': -d['centreY']}[anchor]
            for part, mats in build(s, lod).items():
                for mat, g in mats.items():
                    name = '%s_%s_%s' % (part, h, mat); f = '%s_%s.json' % (lod, name)
                    with open(os.path.join(out_dir, f), 'w') as fh: json.dump(placed(g, (at[0], 0.0, at[2]), side, shift + abs(at[1]), rect, atlas), fh, separators=(',', ':'))
                    rows.append({'name': name, 'file': f, 'mat': mat, 'tris': g.tris(), 'socket': 'wheels', 'wheel': h, **({'spin': True} if part == 'wheel' else {})})
    return out

# ------------------------------------------------------------------------------------------------ the painting
SILVER, SILVER_HI, SILVER_LO, LINE = (196, 199, 204), (224, 226, 230), (150, 153, 160), (50, 52, 58)
_SILVER, _SILVER_HI, _SILVER_LO = SILVER, SILVER_HI, SILVER_LO
WALL, FLANGE = (136, 139, 146), (212, 214, 219)
def _spoke_polys(D):
    """each spoke as a polygon in face-radius units (x right, y up)"""
    n = D['spokes']; st = D['st']; out = []
    def one(a_hub, a_rim):
        L, Rr = [], []; r0, r1 = st[0][0], st[-1][0]
        m = 8 if abs(a_rim - a_hub) > 1e-6 else 1; pts = []
        for (ra, wa), (rb_, wb) in zip(st, st[1:]):
            for q in range(m + 1): t = q / m; pts.append((_lerp(ra, rb_, t), _lerp(wa, wb, t)))
        for r, w in pts:
            a = _lerp(a_hub, a_rim, (r - r0) / (r1 - r0)); ca, sa = math.cos(a), math.sin(a); L.append((r * ca - w * sa, r * sa + w * ca)); Rr.append((r * ca + w * sa, r * sa - w * ca))
        return L + Rr[::-1]
    for k in range(n):
        a = math.pi / 2 + 2 * math.pi * k / n
        if D.get('cross'): le = math.radians(D['lean']); out += [one(a, a + le), one(a, a - le)]
        elif D.get('pair'): h, r = (math.radians(v) for v in D['pair']); out += [one(a - h, a - r), one(a + h, a + r)]
        else: out.append(one(a, a))
    return out
def _design_cell(D, S):
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    h = S / 2 * HALF; R = FQ * h; C = S / 2; X = lambda p, k=1.0: (C + p[0] * R * k, C - p[1] * R * k)
    def disc(dr, r, fill): dr.ellipse([C - r, C - r, C + r, C + r], fill=fill)
    mask = Image.new('L', (S, S), 255); dm = ImageDraw.Draw(mask)
    if D.get('windows'):          # a solid design: the metal everywhere but its windows
        polys = []
        for w in D['windows'](D): dm.polygon([X(q) for q in w], fill=0)
    else:
        disc(dm, D['ring'] * R, 0); disc(dm, D['hub'] * R, 255); polys = _spoke_polys(D)
        for p in polys: dm.polygon([X(q) for q in p], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(D['fillet'] * R)).point(lambda v: 255 if v > 127 else 0)          # the corners rounded
    def shrink(px): return mask.filter(ImageFilter.GaussianBlur(px)).point(lambda v: 255 if v > 232 else 0)
    col = D.get('col'); tint = (lambda c: tuple(min(255, round(v * k / 200.0)) for v, k in zip(c, col))) if col else (lambda c: c)
    SILVER, SILVER_HI, SILVER_LO = tint(_SILVER), tint(_SILVER_HI), tint(_SILVER_LO)
    face = Image.new('RGB', (S, S), LINE); face.paste(SILVER, mask=mask)
    edge = 0.030 if D['ridge'] else 0.012; inner = shrink(edge * R); face.paste(SILVER_LO, mask=ImageChops.subtract(mask, inner))          # a shaded chamfer along every window
    if D['ridge']:          # a lighter flat down each spoke's middle and round the outer ring
        hi = Image.new('L', (S, S), 0); dh = ImageDraw.Draw(hi)
        for p in polys:
            m = len(p) // 2; mid = [((p[q][0] + p[-1 - q][0]) / 2, (p[q][1] + p[-1 - q][1]) / 2) for q in range(m)]
            dh.polygon([X((mid[q][0] + (p[q][0] - mid[q][0]) * D['ridge'], mid[q][1] + (p[q][1] - mid[q][1]) * D['ridge'])) for q in range(m)] +
                       [X((mid[q][0] - (p[q][0] - mid[q][0]) * D['ridge'], mid[q][1] - (p[q][1] - mid[q][1]) * D['ridge'])) for q in range(m - 1, -1, -1)], fill=255)
        disc(dh, D['hub'] * 0.86 * R, 255); face.paste(SILVER_HI, mask=ImageChops.multiply(hi, inner))
    face.paste((84, 86, 92), mask=ImageChops.subtract(mask, shrink(0.0055 * R)))          # a thin dark line where the metal ends
    df = ImageDraw.Draw(face)
    for k in range(D['lugs']):          # the nuts in their pockets, between the spokes
        a = math.pi / 2 + 2 * math.pi * (k + D.get('lug_phase', 0.5)) / D['lugs']; q = (D['lug_r'] * math.cos(a), D['lug_r'] * math.sin(a)); x, y = X(q)
        for r, col in ((0.040, (70, 72, 78)), (0.027, (158, 161, 167)), (0.012, (98, 100, 106))): df.ellipse([x - r * R, y - r * R, x + r * R, y + r * R], fill=col)
    for r, c_ in ((0.098, (92, 94, 100)), (0.086, SILVER_HI), (0.050, tint((170, 173, 179)))): disc(df, r * R, c_)          # the centre cap
    cell = Image.new('RGB', (S, S), FLANGE); dc = ImageDraw.Draw(cell)
    disc(dc, WQ * h + 0.007 * h, LINE); disc(dc, WQ * h - 0.004 * h, WALL); disc(dc, (FQ + 0.03) * h, (118, 121, 128)); disc(dc, FQ * h + 0.006 * h, LINE)          # the lip: bright flange, shaded wall darker at its foot
    inside = Image.new('L', (S, S), 0); disc(ImageDraw.Draw(inside), FQ * h, 255)
    cell.paste(face, mask=inside); alpha = Image.new('L', (S, S), 255); alpha.paste(mask, mask=inside)
    cell.putalpha(alpha); return cell
def _tyre_cell(S):
    from PIL import Image, ImageDraw
    h = S / 2 * HALF; C = S / 2; im = Image.new('RGB', (S, S), (30, 30, 33)); d = ImageDraw.Draw(im)
    def disc(q, fill): d.ellipse([C - q * h, C - q * h, C + q * h, C + q * h], fill=fill)
    def ring(q, w, fill): d.ellipse([C - q * h, C - q * h, C + q * h, C + q * h], outline=fill, width=max(1, round(w * h)))
    disc(TQ['shoulder'] + 0.004, (41, 41, 45)); disc(0.645, (50, 50, 54)); disc(0.585, (38, 38, 42))          # the wall, the rim protector's raised band by the bead
    ring(0.905, 0.008, (56, 56, 61)); ring(0.70, 0.006, (30, 30, 33))
    for a0 in (math.pi / 2, -math.pi / 2):          # two rows of plain blocks where a tyre carries its lettering (no letters, no maker)
        for k in range(-5, 6):
            a = a0 + math.radians(k * 5.4); wd = math.radians(1.7)
            d.polygon([(C + q * h * math.cos(b), C - q * h * math.sin(b)) for q, b in ((0.775, a - wd), (0.775, a + wd), (0.835, a + wd), (0.835, a - wd))], fill=(78, 78, 83))
    for k in range(60):          # the shoulder's tread ends
        a = 2 * math.pi * k / 60; d.line([(C + 0.945 * h * math.cos(a), C - 0.945 * h * math.sin(a)), (C + 1.03 * h * math.cos(a), C - 1.03 * h * math.sin(a))], fill=(20, 20, 22), width=max(1, round(0.012 * h)))
    im.putalpha(255); return im
def _disc_cell(S):
    from PIL import Image, ImageDraw
    h = S / 2 * HALF; C = S / 2; im = Image.new('RGB', (S, S), (120, 123, 128)); d = ImageDraw.Draw(im)
    for q, col in ((1.02, (112, 115, 120)), (0.985, (158, 161, 166)), (0.90, (172, 175, 180)), (0.80, (160, 163, 168)), (0.66, (170, 173, 178)), (0.585, (126, 129, 134)), (0.55, SW_COL['iron'])):
        d.ellipse([C - q * h, C - q * h, C + q * h, C + q * h], fill=col)
    im.putalpha(255); return im
def paint(out=None, K=3):
    """the wheel picture (RGBA, N px: alpha 0 in the spokes' windows) -> a PIL image, saved to `out` if given"""
    from PIL import Image
    im = Image.new('RGBA', (N, N), (255, 255, 255, 255)); S = CELL * K
    for name, cl in CELLS.items():
        l, t, sz = (cl + (CELL,))[:3]
        c = _tyre_cell(S) if name == 'tyre' else _disc_cell(S) if name == 'disc' else _design_cell(DESIGNS[name], S)
        im.paste(c.resize((sz, sz), Image.LANCZOS), (l, t))
    for name in SWATCH: x, y = swatch_px(name); im.paste(SW_COL[name] + (255,), (x - 32, y - 32, x + 32, y + 32))
    if out: os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out, optimize=True)
    return im

# ------------------------------------------------------------------------------------------------ export (the library's own packages)
def export(out_dir=PKG):
    """every design at 16, 17 and 18 inches as its own small package (car.json in the car packages' pkg2 form, the wheel
    about its hub), one shared picture, and wheels.json listing them"""
    os.makedirs(out_dir, exist_ok=True); paint(os.path.join(out_dir, 'atlas.png')); index = {'version': 2, 'units': 'mm', 'axes': 'x back, y to the car\'s left (outboard), z up; origin: the hub mounting face on the axle',
        'texture': 'atlas.png', 'materials': SLOTS, 'designs': [{'id': k, 'label': DESIGNS[k]['label'], 'spokes': DESIGNS[k]['spokes'], 'lugs': DESIGNS[k]['lugs']} for k in ORDER], 'wheels': []}
    for k in ORDER:
        for rim in (16, 17, 18):
            s = spec(k, rim); wid = wheel_id(s); wd = os.path.join(out_dir, wid); os.makedirs(wd, exist_ok=True); d = dims(s)
            doc = {'version': 2, 'car': wid, 'kind': 'wheel', 'units': 'mm', 'axes': index['axes'], 'length': round(d['tyreR'] * 2), 'materials': SLOTS, 'texture': '../atlas.png',
                   'wheel': {'design': k, 'rim': rim, 'width': s['width'], 'et': s['et'], 'tyre': list(s['tyre']), **{q: round(d[q], 1) for q in ('tyreR', 'rimR', 'tyreW', 'centreY', 'outerY', 'innerY', 'discR')}},
                   'parts': [], 'close': {'parts': []}, 'budget': {}}
            for lod in ('race', 'close'):
                built = build(s, lod); rows = doc['parts'] if lod == 'race' else doc['close']['parts']
                for part, mats in built.items():
                    for mat, g in mats.items():
                        name = '%s_%s' % (part, mat); f = '%s_%s.json' % (lod, name)
                        with open(os.path.join(wd, f), 'w') as fh: json.dump(placed(g), fh, separators=(',', ':'))
                        rows.append({'name': name, 'file': f, 'mat': mat, 'tris': g.tris(), **({'spin': True} if part == 'wheel' else {})})
                tc = tri_counts(built); doc['budget'][lod] = dict(tc, total=sum(tc.values()))
            with open(os.path.join(wd, 'car.json'), 'w') as fh: json.dump(doc, fh, indent=1)
            index['wheels'].append({'id': wid, 'dir': wid + '/', **doc['wheel'], 'budget': {l: doc['budget'][l]['total'] for l in ('race', 'close')}})
    with open(os.path.join(out_dir, 'wheels.json'), 'w') as fh: json.dump(index, fh, indent=1)
    return index

# ------------------------------------------------------------------------------------------------ Blender: objects and the check sheet
def objects(s, lod, name, at=(0.0, 0.0, 0.0), yaw=0.0, picture=None):
    """the wheel as Blender objects (one a material) with the library's normals and picture, standing at `at` turned by yaw (degrees about z)"""
    import bpy
    from mathutils import Matrix
    obs = []; img = bpy.data.images.load(picture, check_existing=True) if picture else None
    for part, mats in build(s, lod).items():
        for mat, g in mats.items():
            f = placed(g); P = f['positions']; I = f['indices']; nv = len(P) // 3
            me = bpy.data.meshes.new('%s_%s_%s' % (name, part, mat)); me.from_pydata([(P[k * 3], -P[k * 3 + 1], P[k * 3 + 2]) for k in range(nv)], [], [(I[k], I[k + 2], I[k + 1]) for k in range(0, len(I), 3)])          # Blender's Y = -y: the winding turned
            for p in me.polygons: p.use_smooth = True
            me.normals_split_custom_set_from_vertices([(f['normals'][k * 3], -f['normals'][k * 3 + 1], f['normals'][k * 3 + 2]) for k in range(nv)])
            uvl = me.uv_layers.new(name='skin')
            for l in me.loops: uvl.data[l.index].uv = (f['uvs'][l.vertex_index * 2], f['uvs'][l.vertex_index * 2 + 1])
            m = bpy.data.materials.new(me.name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.75
            if mat == 'dark' or not img: b.inputs['Base Color'].default_value = (0.012, 0.012, 0.014, 1) if mat == 'dark' else (0.6, 0.6, 0.62, 1)
            else:
                t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Linear'; m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
                if mat == 'cutout':          # the alpha test: cut at one half
                    cut = m.node_tree.nodes.new('ShaderNodeMath'); cut.operation = 'GREATER_THAN'; cut.inputs[1].default_value = 0.5; m.node_tree.links.new(t.outputs['Alpha'], cut.inputs[0]); m.node_tree.links.new(cut.outputs[0], b.inputs['Alpha'])
            me.materials.append(m); ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob)
            ob.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'); obs.append(ob)
    return obs

def sheet(out, tmp):
    """the designs side by side: the race model above (17 inch), the close-up one below (18 inch), a flat light"""
    import bpy
    from mathutils import Vector, Matrix
    from PIL import Image, ImageDraw
    pic = os.path.join(tmp, 'wheel_atlas.png'); paint(pic)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc = bpy.context.scene
    try: sc.render.engine = 'CYCLES'
    except TypeError:
        import addon_utils; addon_utils.enable('cycles'); sc.render.engine = 'CYCLES'
    Wp, Hp = 2000, 1090
    sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 3; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = Wp, Hp, 100
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.80, 0.81, 0.82, 1); bg.inputs[1].default_value = 1.0
    gap = 760.0; rows = (('race', 17, 400.0), ('close', 18, -400.0)); counts = {}
    for lod, rim, z in rows:
        for k, dz in enumerate(ORDER):
            s = spec(dz, rim); objects(s, lod, '%s_%s' % (dz, lod), ((k - 1.5) * gap, 0.0, z), yaw=28.0, picture=pic); counts[(dz, lod)] = tri_counts(build(s, lod))
    cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co; cd.type = 'ORTHO'; cd.ortho_scale = gap * 4 + 120; cd.clip_start = 100; cd.clip_end = 40000
    fwd = Vector((0.0, 1.0, -0.10)).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd); M = Matrix((right, up, -fwd)).transposed().to_4x4(); M.translation = Vector((0, 0, 0)) - fwd * 9000; co.matrix_world = M
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = 2.4; ld.angle = math.radians(30); lo = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo); lo.rotation_euler = Vector((0.35, -0.75, 0.55)).normalized().to_track_quat('Z', 'Y').to_euler()
    raw = os.path.join(tmp, 'wheel_sheet_raw.png'); sc.render.filepath = raw; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)
    im = Image.open(raw).convert('RGB'); d = ImageDraw.Draw(im)
    for r, (lod, rim, z) in enumerate(rows):
        for k, dz in enumerate(ORDER):
            c = counts[(dz, lod)]; s = spec(dz, rim); x = Wp * (k + 0.5) / 4 - 200; y = 14 + r * (Hp / 2 - 4)
            d.text((x, y), '%s  %d"  %d/%dR%d  %s: wheel %d + brake %d tris' % (DESIGNS[dz]['label'], rim, s['tyre'][0], s['tyre'][1], rim, lod, c['wheel'], c.get('brake', 0)), fill=(20, 20, 20))
    os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out, quality=88); return counts

if __name__ == '__main__':
    for lod in ('race', 'close'): print(lod, {k: tri_counts(build(spec(k, 17), lod)) for k in ORDER})
    if '--export' in sys.argv: ix = export(); print('exported', len(ix['wheels']), 'wheels ->', PKG)
    if '--sheet' in sys.argv: print(sheet(os.path.join(ROOT, 'docs', 'reference', 'wheels', 'wheel_sheet.jpg'), os.environ.get('WHEEL_TMP', '/tmp')))
