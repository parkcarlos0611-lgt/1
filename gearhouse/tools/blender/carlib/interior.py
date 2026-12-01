# The interior kit (docs/systems/139 §2-2c): a car's cabin assembled from parts the way FR Legends builds one. Two kinds:
#   - SHARED parts that any car takes and that become tuning parts later: seats, steering wheels, gear shifters,
#     handbrakes, gauge pods, roll cages and the centre stack + tunnel console (fitted to the car's stack and console
#     numbers; its items come from the TS interior through tools/ref/consoleport.ts), each in a few variants (VARIANTS);
#   - PER-CAR parts made by one parametric helper from the car's own outline numbers: the dash (with its cluster hood,
#     dials and column shroud), the door trims, the floor with its tunnel, the rear seat and the parcel shelf (`cabin_parts`).
# Style (docs/systems/108, 141): big flat faces, explicit creases (normals split over 38 degrees), flat painted colour
# from one small picture (swatches + a few painted cells: dials, seat cloth, the centre stack, vents, and the steering
# wheels' spokes cut by the picture's alpha, slot `cutout`). No chrome: silver is painted. Nothing here is traced or
# taken from another game's files or a real brand: the shapes are generic period patterns sized from real-car numbers.
#
# Numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up). Every face's winding is set so the cross
# product computed on the numbers points out (as wheels.py and the car packages): closed solids are turned by their
# signed volume, open sheets by a facing hint. Geometry and painting need no Blender (plain Python + PIL); Blender
# only draws the check sheet.
#   python tools/blender/carlib/interior.py --export    -> render/car/interior/pkg2/ (atlas.png, interior.json, <item>/car.json, demo/)
#   python tools/blender/carlib/interior.py --sheet     -> docs/reference/interior/kit_sheet.jpg (needs bpy)
#
# Anchors a car gives (car numbers, documented in doc 139 §2-2c; DEMO_CAB is a worked example):
#   hipL, hipR     front seat H-points [x, y, z]; the seat's own origin, its rails reach down to floor_z
#   eye            the driver's eye point: gauge pods turn their faces to it
#   wheel          the steering wheel's rim centre [x, y, z]; wheel_tilt: the rim's plane from vertical (deg, top forward)
#   shifter        the gear lever's base on the console top; handbrake: the handbrake's pivot on the tunnel/console
#   pillar         the driver's A-pillar inner line [[x, y, z] low, [x, y, z] high] (the pillar pods sit on it)
#   dash_top       a point on the dash top for the dash-row pod
#   cage box       floor_z, roof_z (headliner at the main hoop), half_w_floor, half_w_roof, b_x (main hoop), a_foot_x,
#                  dash_z, a_top [x, z] (the windscreen header inside), stay [x, y, z] (rear stays' feet), belt_z
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PKG = os.path.join(ROOT, 'render', 'car', 'interior', 'pkg2')
SLOTS = ['painted', 'cutout', 'dark', 'rubber', 'glass']
SHARP = 38.0

# ------------------------------------------------------------------------------------------------ small vector helpers
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def unit(a): l = length(a) or 1.0; return (a[0] / l, a[1] / l, a[2] / l)
def lerp(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def lerpf(a, b, t): return a + (b - a) * t

class Fr:
    """a frame: o + x*a + y*b + z*c"""
    def __init__(s, o=(0, 0, 0), x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1)): s.o, s.x, s.y, s.z = tuple(o), tuple(x), tuple(y), tuple(z)
    def at(s, p): return tuple(s.o[i] + s.x[i] * p[0] + s.y[i] * p[1] + s.z[i] * p[2] for i in range(3))
def facing(o, fwd, up=(0, 0, 1)):
    """a frame whose z is fwd, x across (level), y up-ish"""
    z = unit(fwd); x = cross(up, z)
    if length(x) < 1e-6: x = (0, 1, 0)
    x = unit(x); y = cross(z, x); return Fr(o, x, y, z)

# ------------------------------------------------------------------------------------------------ the picture
N = 1024
SW_COL = {'black': (22, 22, 24), 'charcoal': (46, 47, 50), 'grey': (86, 88, 92), 'lightgrey': (142, 144, 148), 'silver': (186, 189, 194),
          'white': (236, 236, 232), 'carpet': (36, 36, 39), 'red': (172, 34, 30), 'blue': (34, 74, 162), 'purple': (128, 54, 172),
          'yellow': (226, 186, 42), 'tan': (152, 122, 90), 'green': (40, 118, 72), 'orange': (222, 112, 32), 'gunmetal': (70, 74, 80),
          'rubber': (30, 30, 32), 'cream': (214, 206, 186), 'pale': (200, 202, 205),
          'mauve': (132, 116, 116), 'maroon': (74, 36, 36)}          # (appended: the AE86's two-tone dash, docs/reference/ae86/user/dash.jpg)
SWATCH = list(SW_COL)
def swatch_px(name): k = SWATCH.index(name); return (6 + 34 * k + 15, 6 + 15)
CELLS = {'dial_speed': (0, 48, 224), 'dial_tach': (224, 48, 224), 'dial_small': (448, 48, 160), 'dial_white': (608, 48, 160), 'vent': (768, 48, 128),
         'knob': (896, 48, 128), 'stack': (0, 288, 256), 'pleat': (256, 288, 256), 'bucket': (512, 288, 256), 'door': (768, 288, 256),
         'spokes4': (0, 560, 300), 'spokes3': (310, 560, 300), 'spokes_dish': (620, 560, 300)}
CUT_CELLS = ('spokes4', 'spokes3', 'spokes_dish')
def cell_px(name, u, v):
    """a point of a cell by its fractions (u right, v down, 0..1, kept off the edge)"""
    l, t, s = CELLS[name]; m = 2.5; return (l + m + (s - 2 * m) * min(max(u, 0.0), 1.0), t + m + (s - 2 * m) * min(max(v, 0.0), 1.0))
def polar_px(name, q, ang):
    """a round cell at radius fraction q (0 centre, 1 the cell's edge), angle from +u counter-clockwise"""
    return cell_px(name, 0.5 + 0.5 * q * math.cos(ang), 0.5 - 0.5 * q * math.sin(ang))

# ------------------------------------------------------------------------------------------------ the mesh
class Geom:
    """one material's triangles, indexed (as wheels.Geom): positions, normals, uvs (px until placed)"""
    def __init__(s): s.p = []; s.n = []; s.uv = []; s.i = []
    def tris(s): return len(s.i) // 3

def _newell(pts):
    n = [0.0, 0.0, 0.0]
    for k in range(len(pts)):
        a, b = pts[k], pts[(k + 1) % len(pts)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return (n[0], n[1], n[2])          # the same side as cross(b - a, c - a)

class M:
    """faces: (points, mat, uv spec, smooth). uv spec: a swatch name, an (u, v) px pair, a list of px pairs (one a corner)
    or a function point -> px. Triangulated as a fan from the first corner (faces are convex, or given as triangles)."""
    def __init__(s): s.F = []
    def poly(s, pts, mat='painted', uv='black', smooth=True, face=None):
        q = []
        for p in pts:
            p = tuple(float(c) for c in p)
            if not q or length(sub(p, q[-1])) > 1e-6: q.append(p)
        if len(q) > 1 and length(sub(q[0], q[-1])) < 1e-6: q.pop()
        if len(q) < 3: return
        n = _newell(q)
        if length(n) < 1e-6: return
        if face is not None and dot(n, face) < 0:
            q.reverse()
            if isinstance(uv, list): uv = uv[::-1]
        s.F.append((q, mat, uv, smooth))
    def mark(s): return len(s.F)
    def solid(s, k0):
        """faces k0.. form one closed solid: turned so their numbers' cross products point out (signed volume > 0)"""
        v = 0.0
        for q, *_ in s.F[k0:]:
            for j in range(1, len(q) - 1): v += dot(q[0], cross(q[j], q[j + 1]))
        if v < 0: s.flip(k0)
    def flip(s, k0=0):
        s.F[k0:] = [(q[::-1], m, (uv[::-1] if isinstance(uv, list) else uv), sm) for q, m, uv, sm in s.F[k0:]]
    def extend(s, o): s.F += o.F; return s
    def moved(s, fn, mirror=False):
        o = M(); o.F = [([fn(p) for p in q], m, (uv if not callable(uv) else (lambda f, p0: [f(p) for p in p0])(uv, q)), sm) for q, m, uv, sm in s.F]
        if mirror: o.flip()
        return o
    def tris(s): return sum(len(q) - 2 for q, *_ in s.F)
    def geoms(s):
        """{mat: Geom}: corner normals averaged over faces of the same material meeting within SHARP degrees (by area)"""
        key = lambda p: (round(p[0] * 4), round(p[1] * 4), round(p[2] * 4)); at = {}; FN = []
        for fi, (q, m, uv, sm) in enumerate(s.F):
            n = _newell(q); a = length(n); FN.append(unit(n))
            for p in q: at.setdefault((key(p), m), []).append((fi, a))
        cs = math.cos(math.radians(getattr(s, 'sharp', SHARP))); out = {}; idx = {}
        for fi, (q, m, uv, sm) in enumerate(s.F):
            g = out.setdefault(m, Geom()); ix = idx.setdefault(m, {}); nf = FN[fi]; ids = []
            for ci, p in enumerate(q):
                if sm:
                    acc = (0.0, 0.0, 0.0)
                    for fj, a in at[(key(p), m)]:
                        if s.F[fj][3] and dot(FN[fj], nf) >= cs: acc = add(acc, mul(FN[fj], a))
                    nv = unit(acc) if length(acc) > 1e-9 else nf
                else: nv = nf
                w = swatch_px(uv) if isinstance(uv, str) else uv[ci] if isinstance(uv, list) else uv(p) if callable(uv) else uv
                k = (key(p), round(nv[0], 3), round(nv[1], 3), round(nv[2], 3), round(w[0], 2), round(w[1], 2)); i = ix.get(k)
                if i is None: i = ix[k] = len(g.p); g.p.append(p); g.n.append(nv); g.uv.append((float(w[0]), float(w[1])))
                ids.append(i)
            for j in range(1, len(ids) - 1): g.i += [ids[0], ids[j], ids[j + 1]]
        return out

# ------------------------------------------------------------------------------------------------ shape operations
def loft(m, rows, mat='painted', uv='black', closed=True, caps=True, smooth=True, cap_uv=None, cap='fan', solid=True):
    """rings (lists of points, all the same length) joined in order; caps: the end rings closed ('fan' from the ring's
    middle, 'u' bridged across a thick U whose ring is its outer run then its inner run back). uv: a spec, or a function
    (k, j) -> spec for the quad between rows k, k+1 and columns j, j+1."""
    k0 = m.mark(); n = len(rows[0]); cols = n if closed else n - 1
    for k in range(len(rows) - 1):
        A, B = rows[k], rows[k + 1]
        for j in range(cols):
            j1 = (j + 1) % n; sp = uv(k, j) if callable(uv) and not _is_point_fn(uv) else uv
            m.poly([A[j], A[j1], B[j1], B[j]], mat, sp, smooth)
    if caps:
        cu = cap_uv or (uv if isinstance(uv, str) else 'black')
        for R, rev in ((rows[0], True), (rows[-1], False)):
            R2 = R[::-1] if rev else R
            if cap == 'u':
                h = len(R2) // 2
                for i in range(h - 1): m.poly([R2[i], R2[i + 1], R2[n - 2 - i], R2[n - 1 - i]], mat, cu, smooth)
            else:
                c = mul(tuple(map(sum, zip(*R2))), 1.0 / len(R2))
                for i in range(len(R2)): m.poly([c, R2[i], R2[(i + 1) % len(R2)]], mat, cu, smooth)
    if solid and caps and closed: m.solid(k0)
    return k0
def _is_point_fn(f): return getattr(f, 'point_fn', False)
def pfn(f): f.point_fn = True; return f

def box(m, fr, xs, ys, zs, mat='painted', uv='black', ch=0.0, smooth=False):
    """a box in a frame (xs, ys, zs: the two limits on each axis), its long edges along x chamfered by ch (and the
    ends' edges too, as a shrunk ring)"""
    y0, y1 = ys; z0, z1 = zs; x0, x1 = xs; ch = min(ch, 0.45 * min(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)))
    def ring(x, c):
        if c <= 0: P = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
        else: P = [(y0 + c, z0), (y1 - c, z0), (y1, z0 + c), (y1, z1 - c), (y1 - c, z1), (y0 + c, z1), (y0, z1 - c), (y0, z0 + c)]
        return [fr.at((x, y, z)) for y, z in P]
    if ch > 0:
        e = ch * 0.6; rows = [[fr.at((x0, y, z)) for y, z in _shrink([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], ch, e)], ring(x0 + e, ch), ring(x1 - e, ch),
                             [fr.at((x1, y, z)) for y, z in _shrink([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], ch, e)]]
        rows[0] = _oct(rows[0]); rows[-1] = _oct(rows[-1])
    else: rows = [ring(x0, 0), ring(x1, 0)]
    k0 = m.mark(); loft(m, rows, mat, uv, caps=True, smooth=smooth, solid=False); m.solid(k0)
def _shrink(P, ch, e):
    (y0, z0), (y1, z0b), (y1b, z1), _ = P; return [(y0 + e, z0 + e), (y1 - e, z0 + e), (y1 - e, z1 - e), (y0 + e, z1 - e)]
def _oct(R):
    """a four-corner ring as eight points (to join an eight-point chamfered ring)"""
    out = []
    for i in range(4): a, b = R[i], R[(i + 1) % 4]; out += [lerp(a, b, 0.2), lerp(a, b, 0.8)]
    return out

def lathe(m, fr, prof, n, mat='painted', uv='black', turn=0.0, smooth=True, caps=True):
    """a profile [(r, h)] turned about the frame's z; rings at r 0 close to a point"""
    rows = []
    for r, h in prof: rows.append([fr.at((r * math.cos(2 * math.pi * (q + turn) / n), r * math.sin(2 * math.pi * (q + turn) / n), h)) for q in range(n)])
    return loft(m, rows, mat, uv, closed=True, caps=caps, smooth=smooth)

def fillet(path, r, steps):
    """a polyline with its inner corners rounded (a quadratic arc of `steps` segments, reaching r along each side)"""
    if steps < 1 or len(path) < 3: return list(path)
    out = [path[0]]
    for k in range(1, len(path) - 1):
        a, b, c = path[k - 1], path[k], path[k + 1]; da = min(r, length(sub(b, a)) * 0.45); dc = min(r, length(sub(c, b)) * 0.45)
        p0 = add(b, mul(unit(sub(a, b)), da)); p2 = add(b, mul(unit(sub(c, b)), dc))
        for i in range(steps + 1):
            t = i / steps; out.append(add(add(mul(p0, (1 - t) ** 2), mul(b, 2 * t * (1 - t))), mul(p2, t * t)))
    out.append(path[-1]); return out

def tube(m, path, r, n, mat='painted', uv='black', ref=None):
    """a round tube along a polyline (open ends: its feet stand in the floor or another tube); rings mitred at the bends"""
    T = [unit(sub(path[1], path[0]))] + [unit(add(unit(sub(path[k], path[k - 1])), unit(sub(path[k + 1], path[k])))) for k in range(1, len(path) - 1)] + [unit(sub(path[-1], path[-2]))]
    t0 = T[0]; u = cross(t0, ref or (0, 0, 1))
    if length(u) < 1e-3: u = cross(t0, (0, 1, 0))
    u = unit(u); rows = []; d_in = t0
    for k, P in enumerate(path):
        if k > 0:
            d_in = unit(sub(P, path[k - 1])); u = unit(sub(u, mul(d_in, dot(u, d_in))))          # carried along (no twist)
        v = cross(d_in, u); ring = []
        for q in range(n):
            a = 2 * math.pi * q / n; p = add(P, add(mul(u, r * math.cos(a)), mul(v, r * math.sin(a))))
            den = dot(d_in, T[k]); p = sub(p, mul(d_in, dot(sub(p, P), T[k]) / den)) if abs(den) > 1e-3 else p          # onto the bend's bisecting plane
            ring.append(p)
        rows.append(ring)
    k0 = m.mark()
    for k in range(len(rows) - 1):
        A, B = rows[k], rows[k + 1]
        for j in range(n): j1 = (j + 1) % n; m.poly([A[j], B[j], B[j1], A[j1]], mat, uv, True)
    _orient_tube(m, k0, path)
def _orient_tube(m, k0, path):
    """an open tube: its faces turned away from its own axis"""
    q, *_ = m.F[k0]; c = mul(tuple(map(sum, zip(*q))), 1.0 / len(q)); n = _newell(q)
    a, b = path[0], path[1]; d = unit(sub(b, a)); foot = add(a, mul(d, dot(sub(c, a), d)))
    if dot(n, sub(c, foot)) < 0: m.flip(k0)

def disc(m, fr, r, n, mat, uvf, face_z=True):
    """a flat round face in the frame's xy plane, facing +z (uvf(angle, q) -> px)"""
    pts = [fr.at((r * math.cos(2 * math.pi * q / n), r * math.sin(2 * math.pi * q / n), 0.0)) for q in range(n)]
    uv = [uvf(2 * math.pi * q / n, 1.0) for q in range(n)]; m.poly(pts, mat, uv, False, face=fr.z)

def section_sweep(path, N, ring2d):
    """rings across a path in the xz plane: each ring point (s, n) at P + s*y + n*N (y the car's left, N per station)"""
    return [[(P[0] + n * Nk[0], P[1] + s, P[2] + n * Nk[2]) for s, n in R] for P, Nk, R in zip(path, N, ring2d)]
def path_normals(path):
    """for a path in the xz plane: the side toward the occupant (the tangent turned a quarter, back -> up, up -> forward)"""
    out = []
    for k in range(len(path)):
        a = path[max(k - 1, 0)]; b = path[min(k + 1, len(path) - 1)]; t = unit(sub(b, a)); out.append(unit((-t[2], 0.0, t[0])))
    return out
def resample(path, k):
    """k + 1 points evenly along a polyline"""
    L = [0.0]
    for i in range(1, len(path)): L.append(L[-1] + length(sub(path[i], path[i - 1])))
    out = []
    for q in range(k + 1):
        s = L[-1] * q / k; i = 1
        while i < len(L) - 1 and L[i] < s: i += 1
        t = (s - L[i - 1]) / ((L[i] - L[i - 1]) or 1.0); out.append(lerp(path[i - 1], path[i], t))
    return out, [L[-1] * q / k / L[-1] for q in range(k + 1)]
def table(T, t):
    """a row of numbers read off a table [(t, v0, v1...)] by straight lines"""
    for (ta, *a), (tb, *b) in zip(T, T[1:]):
        if t <= tb: f = (t - ta) / ((tb - ta) or 1.0); return [lerpf(x, y, min(max(f, 0.0), 1.0)) for x, y in zip(a, b)]
    return list(T[-1][1:])

# ------------------------------------------------------------------------------------------------ shared parts
# Every builder: (lod, colours) -> {part key: M} in the part's OWN frame (origin the anchor, x back, y left, z up).
VARIANTS = {'seat': ['sport', 'bucket'], 'wheel': ['stock4', 'sport3', 'dish', 'air3', 'air4'], 'shifter': ['stock', 'tall'], 'handbrake': ['stock', 'hydro'],
            'gauges': ['pillar2', 'pillar3', 'dash3'], 'cage': ['half', 'full'], 'console': ['stack', 'stack3', 'kit']}
LABEL = {'seat_sport': 'stock sports seat', 'seat_bucket': 'bucket seat', 'wheel_stock4': 'stock 4-spoke wheel', 'wheel_sport3': '3-spoke sport wheel',
         'wheel_dish': 'deep-dish wheel', 'wheel_air3': 'late-90s 3-spoke airbag sport wheel (split lower spoke)', 'wheel_air4': '90s 4-spoke airbag wheel (big square pad)', 'shifter_stock': 'stock short shifter', 'shifter_tall': 'tall drift lever', 'handbrake_stock': 'stock lever',
         'handbrake_hydro': 'hydraulic handbrake', 'gauges_pillar2': 'A-pillar pod, 2 gauges', 'gauges_pillar3': 'A-pillar pod, 3 gauges',
         'gauges_dash3': 'dash-top row, 3 gauges', 'cage_half': 'half cage', 'cage_full': 'full cage',
         'console_stack': 'centre stack (vents, radio, climate) + console', 'console_stack3': 'centre stack with 3 round gauges + console', 'console_kit': 'simple stack slab + console (fallback)'}
COL = {'seat': 'charcoal', 'seat2': 'grey', 'shell': 'black', 'cage': 'purple', 'trim': 'charcoal', 'trim2': 'black', 'carpet': 'carpet', 'knob': 'white', 'accent': 'red'}

def seat(variant, lod, col=None, floor=280.0):
    """a front seat about its H-point; `floor`: how far below the H-point the floor is (the rails reach it)"""
    c = dict(COL, **(col or {})); close = lod == 'close'; m = M()
    if variant == 'sport':
        # the cushion: a pleated middle between raised side bolsters, its front rolled down
        st = [0.0, 0.12, 0.35, 0.65, 1.0] if close else [0.0, 0.18, 1.0]
        if close: st = [0.0, 0.06, 0.16, 0.40, 0.70, 1.0]
        def cush(t):
            x = lerpf(-470, 70, t); roll = max(0.0, 1.0 - t / 0.16); top = -95 - 30 * roll ** 1.5 + 8 * t; bh = 42 * (1 - roll * 0.6); W = 255 - 14 * roll; Wi = 165
            H = [(W - 22, -172), (W, -152), (W, top + bh - 20), (W - 24, top + bh), (W - 58, top + bh - 8), (Wi, top + 2)]
            return (x, 0, 0), H
        rows = []; us = []
        for t in st:
            P, H = cush(t); R = H + [(-s, n) for s, n in reversed(H)]; rows.append([(P[0], s, n) for s, n in R]); us.append(t)
        ui = 5          # the quad between half-ring corners 5 and 6 is the pleated middle
        def cuv(k, j):
            if j == ui and not c.get('plain'): return pfn(lambda p: cell_px('pleat', (p[1] + 165) / 330, (p[0] + 470) / 540))
            return c['seat']
        loft(m, rows, 'painted', cuv, cap_uv=c['seat'])
        # the back, leaning 17 degrees, its bolsters full at the ribs and low at the shoulders
        rc = math.radians(17); U = (math.sin(rc), 0, math.cos(rc)); Nf = (-math.cos(rc), 0, math.sin(rc)); o = (120, 0, -120)
        sb = [0.0, 0.15, 0.4, 0.7, 0.88, 1.0] if close else [0.0, 0.35, 0.8, 1.0]; rows = []
        for t in sb:
            u = 640 * t; d, bh, W = table([(0, 95, 30, 258), (0.15, 100, 62, 262), (0.45, 100, 75, 262), (0.75, 96, 48, 248), (0.9, 92, 30, 238), (1.0, 70, 18, 228)], t)
            H = [(W - 16, 0), (W, 22), (W, d + bh - 18), (W - 22, d + bh), (W - 56, d + bh - 8), (165, d)]; R = H + [(-s, n) for s, n in reversed(H)]
            P = add(o, mul(U, u)); rows.append([add(add(P, (0, s, 0)), mul(Nf, n)) for s, n in R])
        def buv(k, j):
            if j == ui and not c.get('plain'): return pfn(lambda p: cell_px('pleat', (p[1] + 165) / 330, 1 - (dot(sub(p, o), U)) / 640))
            return c['seat']
        loft(m, rows, 'painted', buv, cap_uv=c['seat'])
        # the head restraint on two posts
        ht = add(o, mul(U, 640)); hf = Fr(add(ht, mul(U, 120)), Nf, (0, 1, 0), U)
        box(m, Fr(add(hf.o, mul(Nf, 10)), U, (0, 1, 0), Nf), (-95, 95), (-128, 128), (-12, 78), 'painted', c['seat'], ch=(22 if close else 14))
        for y in (-70, 70): box(m, Fr(add(ht, (0, y, 0)), U, (0, 1, 0), Nf), (-10, 40), (-6, 6), (34, 46), 'painted', 'silver')
    else:
        # the bucket: one thick shell along an L path (cushion, then up the back to the head), wings hugging hips,
        # ribs and shoulders, a waist at the harness slots, a fabric pad laid in it
        rc = math.radians(14); U = (math.sin(rc), 0, math.cos(rc))
        base = [(-440, 0, -88), (-220, 0, -140), (40, 0, -152), add((40, 0, -152), mul(U, 140)), add((40, 0, -152), mul(U, 860))]
        P0 = fillet(base, 120, 2); path, ts = resample(P0, 12 if close else 8); Nn = path_normals(path); th = 14.0
        T = [(0.0, 238, 40), (0.16, 250, 70), (0.33, 262, 150), (0.46, 250, 120), (0.62, 268, 165), (0.74, 262, 150), (0.80, 205, 95), (0.88, 178, 125), (1.0, 165, 100)]
        rows = []; pad = []
        for P, Nk, t in zip(path, Nn, ts):
            W, H = table(T, t); cc = 34.0
            out = [(-W, H), (-W, cc), (-W + cc, 0), (W - cc, 0), (W, cc), (W, H)]
            inn = [(W - th, H), (W - th, cc + th * 0.4), (W - cc - th * 0.4, th), (-W + cc + th * 0.4, th), (-W + th, cc + th * 0.4), (-W + th, H)]
            R = out + inn; rows.append([(P[0] + n * Nk[0], s, P[2] + n * Nk[2]) for s, n in R])
            w = W - th - 30; pad.append([(P[0] + n * Nk[0], s, P[2] + n * Nk[2]) for s, n in ((-w, th - 1), (w, th - 1), (w, th + 22), (-w, th + 22))])
        loft(m, rows, 'painted', c['shell'], cap='u')
        L = len(pad) - 1
        def puv(k, j):
            if j == 2: return pfn(lambda p, k=k: cell_px('bucket', 0.5 + p[1] / 440, (L - k - 0.5) / L))
            return c['trim2']
        loft(m, pad, 'painted', puv, cap_uv=c['trim2'])
        # side mounts down to the rails
        for y in (-1, 1): box(m, Fr((0, y * 248, 0)), (-300, 60), (-8, 8), (-230, -120), 'dark', 'black')
    # the rails and the base, down to the floor
    box(m, Fr((0, 0, 0)), (-380, 40), (-205, 205), (-floor, -150), 'dark', 'black')
    return {'seat': m}

# The airbag wheels of the 1990s (period pattern, sized from public numbers; no maker's shape or badge): solid spokes and a
# padded hub instead of the alpha-cut plate. Numbers (mm): outer diameter 370 for both (the period's stock wheels: 365..380);
#   air3  the late-90s German sport wheel: a thick rim (grip 36 across, 40 deep), two side spokes ~58 wide dropping ~8
#         degrees to the rim, the lower spoke split into two prongs 20 wide with a 22 gap, a flat-faced airbag pad
#         ~156 x 118 with soft corners standing ~42 proud of the spokes, dish ~28
#   air4  the 90s Japanese wheel: rim grip 30 across, four flat spokes 40 wide (the upper pair near horizontal, the lower
#         pair at five and seven o'clock), a big squarish pad ~206 x 150 (corner radius 24) standing ~46 proud, dish ~34
AIR = {'air3': {'R': 185.0, 'gw': 18.0, 'gd': 20.0, 'dish': 28.0, 'pad': (156.0, 118.0, 34.0, 42.0, -4.0),
                'spokes': [(-8.0, 58.0, 0.0), (188.0, 58.0, 0.0), (-84.0, 20.0, 0.0), (-96.0, 20.0, 0.0)]},
       'air4': {'R': 185.0, 'gw': 15.0, 'gd': 16.0, 'dish': 34.0, 'pad': (206.0, 150.0, 24.0, 46.0, -8.0),
                'spokes': [(-6.0, 40.0, 0.0), (186.0, 40.0, 0.0), (-58.0, 40.0, 0.0), (-122.0, 40.0, 0.0)]}}
def _rrect(w, h, r, k):
    """a rounded rectangle's outline (y, z), counter-clockwise, `k` points a corner"""
    out = []
    for cy, cz, a0 in ((w / 2 - r, h / 2 - r, 0.0), (-w / 2 + r, h / 2 - r, 90.0), (-w / 2 + r, -h / 2 + r, 180.0), (w / 2 - r, -h / 2 + r, 270.0)):
        for i in range(k): a = math.radians(a0 + 90.0 * i / max(k - 1, 1)); out.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return out
def _air_wheel(variant, lod, c):
    W = AIR[variant]; close = lod == 'close'; m = M(); R, gw, gd, dish = W['R'] - W['gw'], W['gw'], W['gd'], W['dish']
    nR, nr = (28, 8) if close else (18, 6); rows = []
    for i in range(nR):          # the rim: an oval section (wider across the driver's view than deep)
        a = 2 * math.pi * i / nR; u = (0, math.cos(a), math.sin(a))
        rows.append([add(mul(u, R + gw * math.cos(2 * math.pi * q / nr)), (gd * math.sin(2 * math.pi * q / nr), 0, 0)) for q in range(nr)])
    k0 = m.mark()
    for i in range(nR):
        A, B = rows[i], rows[(i + 1) % nR]
        for j in range(nr): j1 = (j + 1) % nr; m.poly([A[j], A[j1], B[j1], B[j]], 'rubber', 'rubber', True)
    m.solid(k0)
    pw, ph, pr, pt, pz = W['pad']; hub_r = 0.5 * min(pw, ph)
    for ang, w, _ in W['spokes']:          # each spoke a flat bar from under the pad out into the rim, dished back toward the hub
        a = math.radians(ang); d = (0, math.cos(a), math.sin(a)); s_ = (0, -math.sin(a), math.cos(a))
        r0, r1 = hub_r * 0.55, R - gw * 0.3; x0, x1 = -dish - 4, -gd * 0.15; t = 11.0 if variant == 'air3' else 9.0
        P = lambda r, x, side, dz: add(add(mul(d, r), mul(s_, side)), (x + dz, 0, pz * (1 - r / R)))
        ring = lambda r, x, ww: [P(r, x, -ww / 2, -t / 2), P(r, x, ww / 2, -t / 2), P(r, x, ww / 2, t / 2), P(r, x, -ww / 2, t / 2)]
        loft(m, [ring(r0, x0, w * 1.15), ring(R * 0.62, lerpf(x0, x1, 0.55), w), ring(r1, x1, w * 0.8)], 'painted', c['trim2'], caps=True, smooth=False)
    # the pad: a soft-cornered block, its face flat with a bevel round it, a lighter seam line where the cover splits
    k = 4 if close else 3; O = _rrect(pw, ph, pr, k); I_ = _rrect(pw - 14, ph - 14, max(pr - 7, 3), k)
    ring = lambda P, x: [(x, y, z + pz) for y, z in P]
    k1 = m.mark(); loft(m, [ring(O, -dish - 12), ring(O, -dish + pt - 10), ring(I_, -dish + pt)], 'painted', c['trim2'], caps=True, smooth=True, cap_uv=c['trim2'], solid=False); m.solid(k1)
    sm = _rrect(pw - 44, ph - 44, max(pr - 18, 3), k)          # the cover's tear seam: a thin dark line set 15 in
    for (ya, za), (yb, zb) in zip(sm, sm[1:] + sm[:1]):
        dy, dz = yb - ya, zb - za; L = math.hypot(dy, dz) or 1.0; ny, nz = -dz / L * 1.2, dy / L * 1.2
        m.poly([(-dish + pt + 0.6, ya - ny, za - nz + pz), (-dish + pt + 0.6, yb - ny, zb - nz + pz), (-dish + pt + 0.6, yb + ny, zb + nz + pz), (-dish + pt + 0.6, ya + ny, za + nz + pz)], 'painted', 'charcoal', False, face=(1, 0, 0))
    # the boss behind the pad onto the column
    lathe(m, Fr((-dish - 12, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0)), [(0, 0), (34, 0), (34, 40), (0, 40)], 8, 'dark', 'black', smooth=False)
    return {'wheel': m}

def wheel(variant, lod, col=None):
    """a steering wheel about its rim centre, facing +x (the driver); its spokes a painted plate cut by alpha (the airbag
    wheels: solid spokes and pad, _air_wheel)"""
    c = dict(COL, **(col or {})); close = lod == 'close'; m = M()
    if variant in AIR: return _air_wheel(variant, lod, c)
    R, r, dish, cell = {'stock4': (190.0, 17.0, 34.0, 'spokes4'), 'sport3': (175.0, 15.0, 24.0, 'spokes3'), 'dish': (175.0, 15.0, 82.0, 'spokes_dish')}[variant]
    nR, nr = (24, 8) if close else (16, 6); rows = []
    for i in range(nR):
        a = 2 * math.pi * i / nR; u = (0, math.cos(a), math.sin(a)); C = mul(u, R)
        rows.append([add(C, add(mul(u, r * math.cos(2 * math.pi * q / nr)), mul((1, 0, 0), r * 1.05 * math.sin(2 * math.pi * q / nr)))) for q in range(nr)])
    k0 = m.mark()
    for i in range(nR):
        A, B = rows[i], rows[(i + 1) % nR]
        for j in range(nr): j1 = (j + 1) % nr; m.poly([A[j], A[j1], B[j1], B[j]], 'rubber', 'rubber', True)
    m.solid(k0)
    # the spoke plate: a shallow cone from inside the rim back to the hub (both sides drawn: `cutout`)
    ns = 16 if close else 12; rq = [(R - r * 0.4, -dish * 0.08, 1.0), (52.0, -dish, 52.0 / (R - r * 0.4))]
    if close: rq.insert(1, (R * 0.55, -dish * 0.62, R * 0.55 / (R - r * 0.4)))
    for (ra, xa, qa), (rb, xb, qb) in zip(rq, rq[1:]):
        for i in range(ns):
            a0, a1 = 2 * math.pi * i / ns, 2 * math.pi * (i + 1) / ns
            P = lambda rr, x, a: (x, rr * math.cos(a), rr * math.sin(a))
            m.poly([P(ra, xa, a0), P(rb, xb, a0), P(rb, xb, a1), P(ra, xa, a1)], 'cutout', [polar_px(cell, qa, math.pi - a0), polar_px(cell, qb, math.pi - a0), polar_px(cell, qb, math.pi - a1), polar_px(cell, qa, math.pi - a1)], True, face=(1, 0, 0))
    # the hub, its horn button, the boss behind (and the deep dish's spacer)
    hf = Fr((-dish, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)); nh = 12 if close else 8
    if variant == 'stock4':
        box(m, Fr((-dish - 6, 0, -8)), (-6, 44), (-66, 66), (-52, 50), 'painted', c['trim2'], ch=(18 if close else 12))
    else:
        lathe(m, hf, [(0, 16), (44, 16), (52, 4), (52, -8), (0, -8)] if close else [(0, 16), (50, 16), (50, -8), (0, -8)], nh, 'painted', c['trim2'])
        disc(m, Fr((-dish + 17, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 30, nh, 'painted', lambda a, q: swatch_px(c['accent']))
    lathe(m, Fr((-dish - 6, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0)), [(0, 0), (30, 0), (30, 60 if variant == 'dish' else 34), (0, 60 if variant == 'dish' else 34)], 8, 'dark', 'black', smooth=False)
    return {'wheel': m}

def shifter(variant, lod, col=None):
    c = dict(COL, **(col or {})); close = lod == 'close'; m = M(); nk = 10 if close else 8
    if variant == 'stock':
        # a leather gaiter (square, pinched), a short lever, a round knob
        rings = [(78, 0), (70, 26), (34, 62), (14, 82)]
        rows = [[(x * s, y * s, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for s, z in rings]
        loft(m, rows, 'painted', c['trim2'], caps=True)
        box(m, Fr((0, 0, 0)), (-92, 92), (-92, 92), (-4, 6), 'painted', 'silver', ch=6)
        lathe(m, Fr((4, 0, 82)), [(0, 0), (8, 0), (8, 40), (0, 40)], 6, 'painted', 'silver', smooth=False)
        lathe(m, Fr((6, 0, 118)), [(0, 0), (20, 6), (28, 24), (27, 40), (16, 52), (0, 55)] if close else [(0, 0), (24, 8), (27, 34), (0, 54)], nk, 'painted', c['knob'])
    else:
        # the drift lever: a base plate, a long rod leaning back and kinking forward at the top, a tall knob
        box(m, Fr((0, 0, 0)), (-70, 70), (-50, 50), (-2, 10), 'painted', 'gunmetal', ch=4)
        rows = [[(x * s, y * s, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for s, z in ((40, 8), (26, 34), (10, 54))]
        loft(m, rows, 'rubber', 'rubber')
        top = (52.0, 0.0, 380.0); kink = (70.0, 0.0, 320.0)
        tube(m, [(0, 0, 10), kink, top], 7.0, 6 if not close else 8, 'painted', 'silver')
        lathe(m, Fr(add(top, (-2, 0, -4))), [(0, 0), (14, 0), (19, 18), (22, 52), (17, 68), (0, 72)] if close else [(0, 0), (16, 0), (22, 50), (0, 72)], nk, 'painted', c['knob'])
    return {'shifter': m}

def handbrake(variant, lod, col=None):
    c = dict(COL, **(col or {})); close = lod == 'close'; m = M()
    if variant == 'stock':
        # the lever lies back along the console, raised 14 degrees, its grip and button
        box(m, Fr((60, 0, 0)), (-60, 190), (-30, 30), (-6, 4), 'painted', c['trim2'], ch=4)
        a = math.radians(14); d = (math.cos(a), 0, math.sin(a)); up = (-math.sin(a), 0, math.cos(a)); f = Fr((0, 0, 8), d, (0, 1, 0), up)
        box(m, f, (0, 150), (-14, 14), (0, 30), 'painted', 'silver', ch=(5 if close else 0))
        tube(m, [f.at((140, 0, 16)), f.at((265, 0, 18))], 17.0, 8 if close else 6, 'rubber', 'rubber')
        lathe(m, Fr(f.at((265, 0, 18)), (0, 1, 0), up, d), [(0, 0), (11, 0), (11, 10), (0, 10)], 6, 'painted', 'silver', smooth=False)
    else:
        # the hydraulic lever: a bracket and master cylinder on the tunnel, a tall rod leaning back, a long grip on top
        box(m, Fr((0, 0, 0)), (-70, 90), (-38, 38), (-2, 12), 'painted', 'gunmetal', ch=4)
        box(m, Fr((-40, 0, 12)), (-20, 60), (-20, 20), (0, 40), 'painted', 'silver', ch=(6 if close else 0))
        lathe(m, Fr((60, 0, 12)), [(0, 0), (18, 0), (18, 52), (14, 58), (0, 58)] if close else [(0, 0), (18, 0), (18, 56), (0, 56)], 8 if close else 6, 'painted', c['accent'])
        top = (70.0, 0.0, 330.0)
        tube(m, [(0, 0, 12), (30, 0, 200), top], 9.0, 8 if close else 6, 'painted', 'silver')
        tube(m, [add(top, (-10, 0, -60)), add(top, (5, 0, 50))], 16.0, 8 if close else 6, 'rubber', 'rubber')
    return {'handbrake': m}

def _dial(name):
    return lambda a, q: polar_px(name, q * 0.97, a)
def cup(m, fr, r, depth, n, dial, close, bezel='black'):
    """a gauge cup in a frame (z: the way it faces): its shell, the dial at the bottom, a glass in the close model"""
    lathe(m, Fr(add(fr.o, mul(fr.z, -depth)), fr.x, fr.y, fr.z), [(0, 0), (r, 0), (r, depth), (r * 0.86, depth)] if not close else [(0, 0), (r * 0.94, 0), (r, 8), (r, depth), (r * 0.86, depth + 2)], n, 'painted', bezel, smooth=True, caps=False)
    disc(m, Fr(add(fr.o, mul(fr.z, -8)), fr.x, fr.y, fr.z), r * 0.86, n, 'painted', _dial(dial))
    if close: disc(m, Fr(add(fr.o, mul(fr.z, -1)), fr.x, fr.y, fr.z), r * 0.86, n, 'glass', lambda a, q: swatch_px('white'))

def gauges(variant, lod, A, col=None):
    """gauge pods, built in the car's numbers from its anchors (pillar, eye, dash_top)"""
    c = dict(COL, **(col or {})); close = lod == 'close'; m = M(); n = 14 if close else 10; eye = A['eye']
    if variant.startswith('pillar'):
        k = 3 if variant == 'pillar3' else 2; p0, p1 = A['pillar']; ax = unit(sub(p1, p0)); L = length(sub(p1, p0))
        mid = lerp(p0, p1, 0.12 + 0.09 * k); fwd = unit(sub(eye, mid)); side = unit(cross(ax, fwd)); nrm = unit(cross(side, ax))
        if dot(nrm, fwd) < 0: nrm = mul(nrm, -1); side = mul(side, -1)
        # the pod: a moulded strip on the pillar
        s0, s1 = 0.08 * L, (0.16 + 0.18 * k) * L; f = Fr(add(p0, mul(nrm, -6)), ax, side, nrm)
        box(m, f, (s0, s1), (-46, 46), (0, 26), 'painted', c['trim2'], ch=(10 if close else 6))
        for i in range(k):
            ctr = f.at((s0 + 0.5 * (s1 - s0) * (2 * i + 1) / k * 1.0 + 0, 0, 26 + 30)); ff = facing(ctr, unit(sub(eye, ctr)), ax)
            cup(m, ff, 34.0, 36.0, n, 'dial_small' if i % 2 == 0 else 'dial_white', close)
    else:
        p = A['dash_top']; fwd = unit(sub(eye, p)); side = unit(cross((0, 0, 1), fwd))
        box(m, Fr(p, (1, 0, 0), (0, 1, 0), (0, 0, 1)), (-30, 30), (-140, 140), (-4, 16), 'painted', c['trim2'], ch=4)
        for i in (-1, 0, 1):
            ctr = add(add(p, mul(side, i * 86)), (0, 0, 52)); cup(m, facing(ctr, unit(sub(eye, ctr))), 36.0, 40.0, n, 'dial_white' if i == 0 else 'dial_small', close)
            box(m, Fr(add(p, mul(side, i * 86))), (-10, 10), (-8, 8), (10, 20), 'painted', 'black')
    return {'gauges': m}

def cage(variant, lod, A, col=None):
    """the roll cage in the car's numbers from its cabin box (see the anchors at the top)"""
    c = dict(COL, **(col or {})); close = lod == 'close'; m = M(); r = 20.0; n = 10 if close else 6; st = 4 if close else 2; uv = c['cage']
    fz, rz, wf, wr, bx = A['floor_z'], A['roof_z'] - r - 12, A['half_w_floor'] - r - 10, A['half_w_roof'] - r - 14, A['b_x']
    yat = lambda z: lerpf(wf, wr, (z - fz) / (rz - fz))
    T = lambda pts, rad=120: tube(m, fillet(pts, rad, st), r, n, 'painted', uv)
    T([(bx, wf, fz), (bx, wr, rz), (bx, -wr, rz), (bx, -wf, fz)])                                   # the main hoop
    T([(bx, wf, fz + 30), (bx, -wr + 60, rz - 40)])                                                # its diagonal
    zh = A.get('harness_z', fz + 560); T([(bx, yat(zh), zh), (bx, -yat(zh), zh)])                  # the harness bar
    rx, ry, rzz = A['stay']
    for s in (1, -1): T([(bx + 5, s * (wr - 50), rz - 25), (rx, s * ry, rzz)])                      # the rear stays
    if variant == 'full':
        ax, dz, (tx, tz) = A['a_foot_x'], A['dash_z'], A['a_top']; tz -= r + 14; wa = lerpf(wf, wr, 0.7)
        for s in (1, -1):
            T([(ax, s * wf, fz), (ax + 30, s * wf, dz), (tx, s * wa, tz), (bx, s * wr, rz)], 160)    # the A-pillar bar over the roof to the hoop
            zl, zu = fz + 150, A['belt_z'] - 90; yd = wf - 6
            T([(ax + 12, s * yd, zl), (bx - 2, s * yd, zu)]); T([(ax + 22, s * yd, zu), (bx - 2, s * yd, zl)])          # the door bars (an X)
        T([(tx + 15, wa, tz - 2), (tx + 15, -wa, tz - 2)])                                           # the windscreen header
        T([(ax + 40, wf - 5, dz - 50), (ax + 40, -wf + 5, dz - 50)])                                  # the dash bar (mostly behind the dash)
    if close:
        for x, y in [(bx, wf), (bx, -wf)] + ([(A['a_foot_x'], wf), (A['a_foot_x'], -wf)] if variant == 'full' else []):
            box(m, Fr((x, y, fz)), (-45, 45), (-40, 40), (0, 6), 'painted', uv)
    return {'cage': m}

# ---- the console: the centre stack down the dash face and the console on the tunnel, fitted to the car's numbers
# `dash.stack` {x0, z0 (the face's top), x1, z1 (its foot), w} and `console` {x0, x1, w, z_front, z_rear, z_base}. The
# stack's items come from the TS interior (render/car/interior, the N33's stack of docs/systems/117 R2) through
# tools/ref/consoleport.ts -> ts_console.json (+ ts_console.png, pasted into this kit's picture): built there in the dash
# frame (the face at x 57, its top at z -30, y left), laid here along the car's stack face at one scale (the stack's width).
TS_CONSOLE = os.path.join(HERE, 'ts_console.json'); TS_STRIP = os.path.join(HERE, 'ts_console.png'); _TS = {}
def _ts():
    if not _TS: _TS.update(json.load(open(TS_CONSOLE)))
    return _TS
# the stack's items top to bottom by variant
CONSOLE_LAYOUT = {'stack3': ['vents', 'buttons', 'gauges', 'climate', 'radio'], 'stack': ['vents', 'buttons', 'radio', 'climate', 'rockers']}
def _swatch(rgb):
    return min(SWATCH, key=lambda n: sum((a - b) ** 2 for a, b in zip(SW_COL[n], rgb)))

def console(variant, lod, A, col=None):
    """the centre stack and the tunnel console in the car's numbers (variants: 'stack' vents, buttons, radio, climate,
    rocker switches; 'stack3' vents, buttons, three round gauges, climate, radio (the N33's order); 'kit' the first simple slab with one painted face, kept as a fallback)"""
    c = dict(COL, **(col or {})); close = lod == 'close'; m = M(); D = A['dash']; S = D.get('stack'); C = A.get('console')
    if variant == 'kit':
        if S:
            sx0, sz0, sx1, sz1, sw = S['x0'], S['z0'], S['x1'], S['z1'], S['w']
            front = [(sx0, sw / 2, sz0), (sx0, -sw / 2, sz0), (sx1, -sw / 2, sz1), (sx1, sw / 2, sz1)]
            loft(m, [[(x - 60, y, z) for x, y, z in front], front], 'painted', c['trim2'], smooth=False)
            m.poly([(x + 1.5, y, z) for x, y, z in front], 'painted', [cell_px('stack', 0, 0), cell_px('stack', 1, 0), cell_px('stack', 1, 1), cell_px('stack', 0, 1)], False, face=(1, 0, 0))
        if C:
            x0, x1, w, zf, zr, zb = C['x0'], C['x1'], C['w'], C['z_front'], C['z_rear'], C['z_base']
            rows = [[(x, -w, zb), (x, w, zb), (x, w, zt), (x - 6, w - 14, zt + 10), (x - 6, -w + 14, zt + 10), (x, -w, zt)] for x, zt in ((x0, zf), (x1, zr))]
            loft(m, rows, 'painted', c['trim2'], smooth=False)
        return {'console': m}
    TS = _ts()['L' if A['drive'] == 'L' else 'R']
    def put(tris, fn, tone=None, smooth=False):
        for t in tris:
            p = t['p']; q = [fn((p[i], p[i + 1], p[i + 2])) for i in (0, 3, 6)]
            uv = [(t['px'][i], t['px'][i + 1]) for i in (0, 2, 4)] if 'px' in t else (tone or _swatch(t['rgb']))
            m.poly(q, 'painted', uv, smooth)
    if S:
        T0 = (S['x0'], 0.0, S['z0']); d = unit((S['x1'] - S['x0'], 0.0, S['z1'] - S['z0'])); nrm = (-d[2], 0.0, d[0])
        L = length(sub((S['x1'], 0.0, S['z1']), T0)); s = min(S['w'] / 256.0, L / 290.0)
        def on_face(a, y, e): return add(add(add(T0, mul(d, a)), mul(nrm, e)), (0.0, y, 0.0))
        # the slab: the TS one's section (a bevelled top, a square foot) stretched down the whole face, 100 mm deep
        put(TS['stack'], lambda p: on_face((-30.0 - p[2]) / 282.0 * L, p[1] * S['w'] / 256.0, (p[0] - 57.0) * s if p[0] > 40 else -100.0), c['trim2'])
        # the items flow down the face in the variant's order at that scale, centred across it, the spare height shared out as
        # gaps (at most 30 mm each) so the face is filled from the top
        its = [(it, TS[it], max(t['p'][i] for t in TS[it] for i in (2, 5, 8)), min(t['p'][i] for t in TS[it] for i in (2, 5, 8))) for it in CONSOLE_LAYOUT[variant]]
        ym = lambda tris: (max(t['p'][i] for t in tris for i in (1, 4, 7)) + min(t['p'][i] for t in tris for i in (1, 4, 7))) / 2.0
        a0 = (43.0 - 30.0) * s; gap = min(30.0, max(4.0, (L - a0 - 20.0 - sum((hi - lo) * s for _, _, hi, lo in its)) / len(its))); a = a0
        for it, tris, hi, lo in its:
            # the stack's own items stand on its face (x 57); the rocker panel was built on the dash's face band: brought over, its back on the face
            yc, xb = (ym(tris), min(t['p'][i] for t in tris for i in (0, 3, 6))) if it == 'rockers' else (0.0, 57.0)
            put(tris, lambda p, a=a, hi=hi, yc=yc, xb=xb: on_face(a + (hi - p[2]) * s, (p[1] - yc) * s, (p[0] - xb) * s), None, it == 'gauges')
            a += (hi - lo) * s + gap
    if C:
        # the console on the tunnel: a box whose top carries the shifter and the handbrake, its upper edges chamfered, the
        # sides leaning in a little, the rear end rounded off in plan; a dark bezel round the gear lever, a lidded tray ahead of it
        x0, x1, w, zf, zr, zb = C['x0'], C['x1'], C['w'], C['z_front'], C['z_rear'], C['z_base']
        zt = lambda x: lerpf(zf, zr, (x - x0) / ((x1 - x0) or 1.0)); ch = 12.0; lean = 8.0
        sec = lambda x, k=1.0, kz=0.0: [(x, -w * k, zb), (x, w * k, zb), (x, (w - lean) * k, zt(x) - ch - kz), (x, (w - lean - ch) * k, zt(x) - kz), (x, -(w - lean - ch) * k, zt(x) - kz), (x, -(w - lean) * k, zt(x) - ch - kz)]
        xs = [x0, x1 - 60.0, x1 - 22.0, x1]; ks = [1.0, 1.0, 0.86, 0.55]; kzs = [0.0, 0.0, 3.0, 10.0]
        if close: xs[1:1] = [lerpf(x0, x1 - 60.0, 0.5)]; ks[1:1] = [1.0]; kzs[1:1] = [0.0]
        loft(m, [sec(x, k, kz) for x, k, kz in zip(xs, ks, kzs)], 'painted', c['trim2'], smooth=False)
        sh = A.get('shifter')
        if sh:
            bx, by = 104.0, w - lean - ch - 8.0; zs = zt(sh[0]) + 1.5
            m.poly([(sh[0] - bx, -by, zs), (sh[0] - bx, by, zs), (sh[0] + bx, by, zs), (sh[0] + bx, -by, zs)], 'painted', 'black', False, face=(0, 0, 1))
            # the tray ahead of the lever (room permitting): a dark recess, a lid a tone lighter on it
            ta, tb = x0 + 18.0, sh[0] - bx - 14.0
            if tb - ta > 50:
                for (a, b, yy, dz_, tone) in ((ta, tb, by, 1.0, 'black'), (ta + 6, tb - 6, by - 6, 2.5, 'charcoal' if c['trim2'] == 'black' else 'grey')):
                    m.poly([(a, -yy, zt(a) + dz_), (a, yy, zt(a) + dz_), (b, yy, zt(b) + dz_), (b, -yy, zt(b) + dz_)], 'painted', tone, False, face=(0, 0, 1))
    return {'console': m}

# ------------------------------------------------------------------------------------------------ per-car parts
def cabin_parts(cab, lod, col=None):
    """the car's own cabin from its outline numbers (see DEMO_CAB): dash, door trims, floor and tunnel, rear seat
    and parcel shelf -> {part: M} in the car's numbers"""
    c = dict(COL, **(col or {})); close = lod == 'close'; out = {}; drv = 1 if cab['drive'] == 'L' else -1
    D = cab['dash']; hw = D.get('half_w') or max(y for y, _ in D['rows'])
    # ---- the dash: its side section carried across the car, the ends pulled back toward the doors
    ys = [-1.0, -0.82, -0.5, 0.0, 0.5, 0.82, 1.0] if close else [-1.0, -0.7, 0.0, 0.7, 1.0]
    dx, dz = D.get('ends', (0.0, 0.0)); crown = D.get('crown', 0.0); rows = []
    if D.get('rows'):          # the car's own sections across the dash: [(y >= 0, profile)], mirrored (the ends wrap into the doors)
        half = sorted(D['rows']); sec = [(-y, q) for y, q in reversed(half) if y > 0] + half; hw = half[-1][0]
        rows = [[(x, y, z) for x, z in q] for y, q in sec]
    for f in ([] if rows else ys):
        e = max(0.0, (abs(f) - 0.6) / 0.4) ** 2; k = 1.0 - f * f
        rows.append([(x + dx * e * (0 if i == 0 else 1), f * hw, z + crown * k * (1 if i in (1, 2) else 0) + dz * e * (0 if i == 0 else 1)) for i, (x, z) in enumerate(D['profile'])])
    def face_x(y, zc):
        """the dash face's x at a height, at a place across the car (read off the sections)"""
        def one(R): return next(lerpf(a[0], b[0], (zc - a[2]) / ((b[2] - a[2]) or 1.0)) for a, b in zip(R, R[1:]) if (a[2] - zc) * (b[2] - zc) <= 0 and a[0] > R[1][0] - 1)
        Ys = [R[0][1] for R in rows]
        for A, B_ in zip(rows, rows[1:]):
            if A[0][1] <= y <= B_[0][1]: t = (y - A[0][1]) / ((B_[0][1] - A[0][1]) or 1.0); return lerpf(one(A), one(B_), t)
        return one(rows[0] if y < Ys[0] else rows[-1])
    m = M(); prof = D['profile']; npf = len(prof); k0 = m.mark()
    for a in range(len(rows) - 1):
        for i in range(npf):
            i1 = (i + 1) % npf; tone = c['trim'] if i < D.get('upper', 3) or i == npf - 1 else c['trim2']
            m.poly([rows[a][i], rows[a][i1], rows[a + 1][i1], rows[a + 1][i]], 'painted', tone, True)
    for R, rev in ((rows[0], False), (rows[-1], True)):
        cc = mul(tuple(map(sum, zip(*R))), 1.0 / len(R))
        for i in range(npf): q = [cc, R[i], R[(i + 1) % npf]]; m.poly(q[::-1] if rev else q, 'painted', c['trim2'], True)
    m.solid(k0)
    # the cluster: a dial plate standing on the dash's leading edge in front of the driver, a visor over it
    K = D['cluster']; cy, cw, cx, cz, ch = drv * K['y'], K['w'], K['x'], K['z'], K['h']
    box(m, Fr((cx, cy, cz)), (-44, 0), (-cw / 2 + 12, cw / 2 - 12), (0, ch), 'painted', 'black')
    vis = [(cx - 84, cz + ch - 6), (cx - 44, cz + ch + 22), (cx + 10, cz + ch + 20), (cx + 50, cz + ch - 14), (cx + 42, cz + ch - 20), (cx + 6, cz + ch + 5), (cx - 44, cz + ch + 6)]
    if K.get('cowls', 1) == 2:          # two hoods, one over each big dial, a dip between them and lower ends
        ts = [0, 0.12, 0.25, 0.38, 0.5, 0.62, 0.75, 0.88, 1.0] if close else [0, 0.25, 0.5, 0.75, 1.0]; hump = lambda t: -K.get('dip', 14.0) * (1 - abs(math.sin(2 * math.pi * t)))
        loft(m, [[(x, cy - cw / 2 + cw * t, z + hump(t) * (1 if i in (0, 1, 2, 3) else 0.6)) for i, (x, z) in enumerate(vis)] for t in ts], 'painted', c['trim2'], cap_uv=c['trim2'])
    else: loft(m, [[(x, cy - cw / 2, z) for x, z in vis], [(x, cy + cw / 2, z) for x, z in vis]], 'painted', K.get('tone', c['trim2']), cap_uv=K.get('tone', c['trim2']))
    if K.get('pods'):          # a switch pod each side of the hood (the 80s binnacle): a block, a round vent over a round knob on its face
        Pd = K['pods']; pw, px0, px1 = Pd['w'], Pd.get('x0', -70.0), Pd.get('x1', 34.0); tone_ = K.get('tone', c['trim2'])
        for sg in (-1, 1):
            yc_ = cy + sg * (cw / 2 + pw / 2 - 4)
            box(m, Fr((cx, yc_, cz)), (px0, px1), (-pw / 2, pw / 2), (Pd.get('z0', -8.0), ch + Pd.get('z1', 4.0)), 'painted', tone_, ch=(6 if close else 0))
            fx = cx + px1 + 0.8; n_ = 14 if close else 10
            for (zz, rr, col_) in ((cz + ch * 0.68, pw * 0.34, 'grey'), (cz + ch * 0.68, pw * 0.26, 'black'), (cz + ch * 0.22, pw * 0.24, 'silver'), (cz + ch * 0.22, pw * 0.13, 'charcoal')):
                disc(m, Fr((fx + (0.6 if col_ in ('black', 'charcoal') else 0.0), yc_, zz), (0, 1, 0), (0, 0, 1), (1, 0, 0)), rr, n_, 'painted', lambda a, q, col_=col_: swatch_px(col_))
    if K.get('dials'):          # live dials (the game's faces and needles, dial_places): a dark ring round each, the plate between them black
        for dyy, rr, dzz in K['dials']:
            ctr = (cx + 1.5, cy + dyy * cw, cz + ch * 0.5 + dzz); nn = 20 if close else 14
            o = [(ctr[0], ctr[1] + (rr + 5) * math.cos(2 * math.pi * q / nn), ctr[2] + (rr + 5) * math.sin(2 * math.pi * q / nn)) for q in range(nn)]
            i_ = [(ctr[0] + 0.6, ctr[1] + (rr + 0.5) * math.cos(2 * math.pi * q / nn), ctr[2] + (rr + 0.5) * math.sin(2 * math.pi * q / nn)) for q in range(nn)]
            for q in range(nn): m.poly([o[q], o[(q + 1) % nn], i_[(q + 1) % nn], i_[q]], 'painted', 'grey', False, face=(1, 0, 0))
    else:
        for dyy, rr, dzz, nm in ((-0.17, 56, 0, 'dial_speed'), (0.17, 56, 0, 'dial_tach'), (-0.39, 26, -22, 'dial_small'), (0.39, 26, -22, 'dial_small')):
            disc(m, Fr((cx + 1.5, cy + dyy * cw, cz + ch * 0.5 + dzz), (0, -1, 0), (0, 0, 1), (1, 0, 0)), rr, 16 if close else 12, 'painted', _dial(nm))
    if D.get('defrost'):          # the defroster's slot along the dash top under the glass: a black grille strip standing 1.5 proud
        (ya, yb), fr_ = D['defrost'], D.get('defrost_at', 0.35)
        for y0_ in (ya, -yb):
            y1_ = y0_ + (yb - ya) if y0_ > 0 else -ya
            pts = []
            for y in (y0_, y1_):
                R = rows[0]
                for A_, B_ in zip(rows, rows[1:]):
                    if A_[0][1] <= y <= B_[0][1]: t_ = (y - A_[0][1]) / ((B_[0][1] - A_[0][1]) or 1.0); R = [lerp(a, b, t_) for a, b in zip(A_, B_)]; break
                p0, p1 = R[0], R[1]; pts.append((lerp(p0, p1, fr_ - 0.06), lerp(p0, p1, fr_ + 0.06)))
            (a0, a1), (b0, b1) = pts; up_ = (0, 0, 1.5)
            m.poly([add(a0, up_), add(b0, up_), add(b1, up_), add(a1, up_)], 'painted', [cell_px('vent', 0, 0), cell_px('vent', 1, 0), cell_px('vent', 1, 1), cell_px('vent', 0, 1)], False, face=(0, 0, 1))
    # (the centre stack is the shared console part's: console() below)
    # side vents at the dash's ends, painted (D['vents']: the car's own list instead, (y, z, half width, half height))
    for vy_, vz_, vw_, vh_ in D.get('vents', []):
        x0 = face_x(vy_, vz_) + 2
        m.poly([(x0, vy_ - vw_, vz_ - vh_), (x0, vy_ + vw_, vz_ - vh_), (x0, vy_ + vw_, vz_ + vh_), (x0, vy_ - vw_, vz_ + vh_)], 'painted', [cell_px('vent', 0, 1), cell_px('vent', 1, 1), cell_px('vent', 1, 0), cell_px('vent', 0, 0)], False, face=(1, 0, 0))
    if D.get('clock'):          # a small display on the dash face: a light frame, a dark face, a lit bar
        ky, kz, kw, kh = D['clock']; x0 = face_x(ky, kz) + 2
        for d_, w_, h_, col_ in ((0.0, kw, kh, 'silver'), (0.8, kw - 5, kh - 5, 'black'), (1.4, kw * 0.5, kh * 0.32, 'green')):
            m.poly([(x0 + d_, ky - w_, kz - h_), (x0 + d_, ky + w_, kz - h_), (x0 + d_, ky + w_, kz + h_), (x0 + d_, ky - w_, kz + h_)], 'painted', col_, False, face=(1, 0, 0))
    for s in ([] if D.get('vents') is not None else (-1, 1)):
        vy = s * (D.get('vent_y') or (hw - 110)); zc = D.get('vent_z') or (prof[3][1] - 40); f_ = abs(vy) / hw; e_ = max(0.0, (f_ - 0.6) / 0.4) ** 2
        if D.get('rows'): x0 = face_x(vy, zc) + 2
        else: x0 = next(lerpf(a[0], b[0], (zc - a[1]) / (b[1] - a[1])) for a, b in zip(prof, prof[1:]) if (a[1] - zc) * (b[1] - zc) <= 0 and a[0] > prof[1][0]) + dx * e_ + 2
        m.poly([(x0, vy - 60, zc - 32), (x0, vy + 60, zc - 32), (x0, vy + 60, zc + 32), (x0, vy - 60, zc + 32)], 'painted', [cell_px('vent', 0, 1), cell_px('vent', 1, 1), cell_px('vent', 1, 0), cell_px('vent', 0, 0)], False, face=(1, 0, 0))
    # the glovebox lid (passenger side): a seam, the lid a tone lighter standing 3 mm off the face, its latch
    if D.get('glovebox'):
        Gb = D['glovebox']; s = -drv; (ya, yb), (za, zb) = Gb['y'], Gb['z']
        P_ = lambda y, z, d: (face_x(s * y, z) + d, s * y, z)
        m.poly([P_(ya - 5, za - 5, 1.5), P_(yb + 5, za - 5, 1.5), P_(yb + 5, zb + 5, 1.5), P_(ya - 5, zb + 5, 1.5)], 'painted', 'black', False, face=(1, 0, 0))
        m.poly([P_(ya, za, 3.0), P_(yb, za, 3.0), P_(yb, zb, 3.0), P_(ya, zb, 3.0)], 'painted', c['trim'], False, face=(1, 0, 0))
        ym = (ya + yb) / 2; m.poly([P_(ym - 50, zb - 32, 4.0), P_(ym + 50, zb - 32, 4.0), P_(ym + 50, zb - 18, 4.0), P_(ym - 50, zb - 18, 4.0)], 'painted', 'silver', False, face=(1, 0, 0))
    # the column shroud from the dash face to the wheel's boss
    W = cab['wheel']; th = math.radians(cab['wheel_tilt']); ax = (math.cos(th), 0, math.sin(th)); up = (-math.sin(th), 0, math.cos(th))
    box(m, Fr(sub(W, mul(ax, 40)), mul(ax, -1), (0, 1, 0), up), (40, 300), (-48, 48), (-70, 40), 'painted', D.get('shroud', c['trim2']), ch=(14 if close else 10))
    out['dash'] = m
    # ---- the door trims: a card from the sill up to the window sill, an armrest, a pocket; the upper part in the trim tone
    for side, s in (('L', 1), ('R', -1)):
        T = cab['door']; m = M(); x0, x1, z0, z1, y0, lean = T['x0'], T['x1'], T['z0'], T['z1'], T['y'], math.radians(T.get('lean', 8))
        yz = lambda z: s * (y0 - (z - z0) * math.tan(lean))
        def slab(xa, xb, za, zb, d, tone, ch=0.0):
            k = m.mark(); P = lambda x, z, dd: (x, yz(z) - s * dd, z)
            rows = [[P(xa, za, 0), P(xb, za, 0), P(xb, za, d), P(xa, za, d)], [P(xa, zb, 0), P(xb, zb, 0), P(xb, zb, d), P(xa, zb, d)]]
            loft(m, rows, 'painted', tone, caps=True, smooth=False, solid=False); m.solid(k)
        slab(x0, x1, z0, T['zm'], 24, c['carpet'])                                                    # the lower card (carpet)
        slab(x0, x1, T['zm'], z1 - 30, 18, c['trim'])                                                 # the upper card
        slab(x0 - 10, x1 + 10, z1 - 30, z1, 46, c['trim2'])                                           # the window sill cap
        slab(T['arm'][0], T['arm'][1], T['zm'] + 40, T['zm'] + 90, 86, c['trim2'])                   # the armrest
        slab(x0 + 60, T['arm'][0] + 120, z0 + 40, z0 + 120, 54, c['trim2'])                           # the door pocket's lip
        hx, hz = T['handle']; yh = yz(hz) - s * 19
        m.poly([(hx - 40, yh, hz - 16), (hx + 40, yh, hz - 16), (hx + 40, yh, hz + 16), (hx - 40, yh, hz + 16)], 'painted', 'silver', False, face=(0, -s, 0))
        if T.get('pull'):          # a grab handle swept along the card from the front top down to the armrest: a bar standing off it
            pp = [(x, yz(z) - s * (18 + 22), z) for x, z in T['pull']]; tube(m, pp, 11.0, 8 if close else 6, 'painted', 'silver')
        if T.get('speaker'):          # a round grille low on the card: a grey rim, a dark mesh
            sx_, sz_, sr = T['speaker']; d0 = 24 if sz_ < T['zm'] else 18
            for r_, d_, col_ in ((sr, d0 + 1.0, 'grey'), (sr * 0.84, d0 + 2.0, 'black')):
                disc(m, Fr((sx_, yz(sz_) - s * d_, sz_), (1, 0, 0), (0, 0, 1), (0, -s, 0)), r_, 14 if close else 10, 'painted', lambda a, q, col_=col_: swatch_px(col_))
        out['doorTrim' + side] = m
    # ---- the floor: carpet across the car with the tunnel, the toe board rising to the firewall
    F = cab['floor']; wf = F['half_w']; m = M(); rows = []
    for x, z, h, tb, tt in F['stations']:
        top = [(-wf, z), (-tb, z), (-tt, z + h), (tt, z + h), (tb, z), (wf, z)]
        rows.append([(x, y, zz) for y, zz in top + [(wf, z - 20), (-wf, z - 20)]])
    loft(m, rows, 'painted', c['carpet'], smooth=False); out['floor'] = m
    # ---- the rear seat: a cushion and a back across the car, dished at the two places; the parcel shelf behind
    Rr = cab['rear']; m = M(); hr = Rr['half_w']
    yst = [-1, -0.75, -0.53, -0.3, 0, 0.3, 0.53, 0.75, 1] if close else [-1, -0.55, 0, 0.55, 1]
    def dip(y): d = min(abs(abs(y) * hr - Rr['seat_y']), 220) / 220.0; return -24 * (1 - d * d)
    for prof, key in ((Rr['cushion'], 'c'), (Rr['back'], 'b')):
        rows = [[(x + (0 if key == 'c' else -dip(f) * 0.6), f * hr, z + (dip(f) if key == 'c' and i in (2, 3) else 0)) for i, (x, z) in enumerate(prof)] for f in yst]
        k = m.mark(); npf = len(prof)
        for a in range(len(rows) - 1):
            for i in range(npf): i1 = (i + 1) % npf; m.poly([rows[a][i], rows[a][i1], rows[a + 1][i1], rows[a + 1][i]], 'painted', c['seat'], True)
        for R, rev in ((rows[0], False), (rows[-1], True)):
            cc = mul(tuple(map(sum, zip(*R))), 1.0 / len(R))
            for i in range(npf): q = [cc, R[i], R[(i + 1) % npf]]; m.poly(q[::-1] if rev else q, 'painted', c['seat'], True)
        m.solid(k)
    px0, px1, pz0, pz1, pw = Rr['shelf']
    k = m.mark(); rows = [[(px0, -pw, pz0 - 14), (px0, pw, pz0 - 14), (px0, pw, pz0), (px0, -pw, pz0)], [(px1, -pw, pz1 - 14), (px1, pw, pz1 - 14), (px1, pw, pz1), (px1, -pw, pz1)]]
    loft(m, rows, 'painted', c['trim2'], smooth=False, solid=False); m.solid(k)
    out['rear'] = m
    return out

# ------------------------------------------------------------------------------------------------ the cabin's trim over the body
# docs/systems/147 §4 C1: from the driver's eye no body-colour inside face, no raw panel edge, no open backface. The body
# keeps its outer skin; these pieces close it from the cabin side, each a closed solid (every face drawn from any side):
#   - the A-pillar covers: a moulded strip from the windscreen's side edge to the side glass's front edge, standing
#     `pillar_t` into the cabin, its two lips 2 mm inside the glass edges, its foot and head closed
#   - the headliner: a 6 mm slab 14 mm under the roof from the windscreen's top edge to the rear window's, across to the
#     roof rails; the rails' trim (black) over the band from the roof's outer line down to the side glass's top edge;
#     the header trims along the windscreen's and the rear window's top edges
#   - the mirror sail's inner panel (on the door: the dark triangle at the glass's front corner) and the belt's inner
#     cap and seal along the door's top (on the door), the B-pillar's inner cover when the car names one
# The car gives curves on its OUTER skin, left side (y > 0); the pieces are mirrored for the right:
#   apillar   [(a, b)]: pairs from foot to head, a on the windscreen's side edge, b on the side glass's front edge
#   roof      [[p]]: sections from the windscreen's top edge (first) to the rear window's top edge (last), each from the
#             centre line out to the side glass's top edge; `rail` the index where the rail band begins
#   sail      the triangle's corners on the door's skin; belt: the door's top line along the glass (front to back);
#             belt_y the door card's inner face (the cap reaches it)
#   bpillar   optional [(a, b)] from the belt up: the B-pillar's front and rear edges
def _in_normal(sec, j):
    """a roof section's inward normal at point j (in the yz plane: down under the roof, in at the rail)"""
    q0, q1 = sec[max(j - 1, 0)], sec[min(j + 1, len(sec) - 1)]; t = unit((0.0, q1[1] - q0[1], q1[2] - q0[2])); return (0.0, t[2], -t[1])
def _offset(sec, d): return [add(p, mul(_in_normal(sec, j), d)) for j, p in enumerate(sec)]
def _strip(m, pairs, inward, t, tone, lip=2.0, mid=(0.18, 0.82), over=(0.0, 0.0)):
    """a moulded cover between two edges (pairs of points along it): its lips `lip` inside each edge, reaching `over` mm
    past each (over the glass's edge and the door's return flange from inside, as a real trim's lip does: no strip of paint between), its
    middle `t` in"""
    rings = []
    for i, (a, b) in enumerate(pairs):
        al = sub(pairs[min(i + 1, len(pairs) - 1)][0], pairs[max(i - 1, 0)][0]); cv = sub(b, a); n = unit(cross(al, cv)); cu = unit(cv)
        if dot(n, inward(a)) < 0: n = mul(n, -1)
        a0, b0 = add(a, mul(cu, -over[0])), add(b, mul(cu, over[1]))
        rings.append([add(a0, mul(n, lip)), add(add(a, mul(cv, mid[0])), mul(n, t)), add(add(a, mul(cv, mid[1])), mul(n, t)), add(b0, mul(n, lip + 1.0))])
    return loft(m, rings, 'painted', tone, closed=True, caps=True, smooth=True)
# ---- the inner skin (the FR Legends way, docs/systems/147 §5-11 "안쪽 덮개는 얇은 연속 껍질 하나"): instead of separate
# closed pieces (their joints, steps and slivers showed from the driver's eye), ONE thin continuous sheet: the body's own
# skin grid offset a few mm into the cabin, its corner normals smooth across the whole sheet, its colour zones painted per
# cell (headliner lighter, pillars dark) on the same vertices (no seam between zones), its open edges pushed `over` mm
# past the opening along the surface (tucked under the glass's seal). The car gives sheets on its OUTER skin, left side:
#   skin = {'offset': 6.0, 'over': 8.0, 'in_z': 760.0, 'sharp': 120.0, 'sheets': [sheet...]}
#   sheet = {'part': 'body' | 'door',          'body' -> the chassis's 'trim'; 'door' -> 'trimDoorL'/'R' (on the hinges)
#            'rows': [[p...]...],               a structured grid (every row the same length), rows across, points along
#            'zone': [[name | None]],           per cell (rows-1 x points-1): 'liner', 'pillar', 'edge' or a swatch; None = hole
#            'offset': d | [d per row],         mm into the cabin along the sheet's smooth normal (0: the point is already in place)
#            'over': mm | None, 'in_z': z,      the open edges' push (0: none), the cabin's middle height the inside faces
#            'mirror': True}                    mirrored to the right (welded on the centre line)
def _cell_n(q, inward):
    n = _newell(q); c = mul(tuple(map(sum, zip(*q))), 1.0 / len(q))
    return mul(n, -1.0) if dot(n, inward(c)) < 0 else n
def skin_parts(S, lod, col=None):
    """the inner skin's sheets -> {'trim': M, 'trimDoorL'/'R': M}: one smooth sheet per part (see above)"""
    c = dict(COL, **(col or {})); tone = {'liner': c.get('liner', 'grey'), 'pillar': c.get('trim', 'charcoal'), 'edge': c.get('trim2', 'black')}
    key = lambda p: (round(p[0] * 4), round(p[1] * 4), round(p[2] * 4)); out = {}
    for part in ('body', 'door'):
        sh = [q for q in S['sheets'] if q.get('part', 'body') == part]
        if not sh: continue
        cells = []; pos = {}; off = {}; ovr = {}
        for q in sh:
            R = q['rows']; inz = q.get('in_z', S.get('in_z', 760.0)); inward = lambda p, inz=inz: (0.0, -p[1], inz - p[2])
            od = q.get('offset', S.get('offset', 6.0)); od = od if isinstance(od, (list, tuple)) else [od] * len(R); ov = q.get('over', S.get('over', 8.0))
            for i in range(len(R)):
                for j in range(len(R[i])):
                    k = key(R[i][j]); pos.setdefault(k, R[i][j]); off.setdefault(k, od[i]); ovr.setdefault(k, ov)
            for i in range(len(R) - 1):
                for j in range(len(R[i]) - 1):
                    z = q['zone'][i][j]
                    if z is None: continue
                    pts = [R[i][j], R[i][j + 1], R[i + 1][j + 1], R[i + 1][j]]
                    cells.append(([key(p) for p in pts], tone.get(z, z), inward))
        # the smooth inward normal at each point (area weighted over every cell meeting there, oriented into the cabin)
        nv = {}; mirror = all(q.get('mirror', True) for q in sh)
        for ks, _, inward in cells:
            n = _cell_n([pos[k] for k in ks], inward)
            for k in ks: nv[k] = add(nv.get(k, (0.0, 0.0, 0.0)), n)
        for k in nv:
            n = nv[k]
            if mirror and abs(pos[k][1]) < 0.05: n = (n[0], 0.0, n[2])          # on the centre line: the mirror's twin the same
            nv[k] = unit(n)
        # the open edges (one cell; the centre line is no edge when mirrored): pushed along the surface, out of the cell
        use = {}
        for ks, _, _ in cells:
            for a, b in zip(ks, ks[1:] + ks[:1]): e = (min(a, b), max(a, b)); use[e] = use.get(e, 0) + 1
        push = {}
        for ks, _, _ in cells:
            cc = mul(tuple(map(sum, zip(*[pos[k] for k in ks]))), 0.25)
            for a, b in zip(ks, ks[1:] + ks[:1]):
                if use[(min(a, b), max(a, b))] != 1 or (mirror and abs(pos[a][1]) < 0.05 and abs(pos[b][1]) < 0.05): continue
                t = sub(pos[b], pos[a]); d = unit(cross(t, add(nv[a], nv[b])))
                if dot(d, sub(pos[a], cc)) < 0: d = mul(d, -1.0)
                for k in (a, b): push[k] = add(push.get(k, (0.0, 0.0, 0.0)), d)
        P = {}
        for k, p in pos.items():
            if k not in nv: continue
            q = add(p, mul(nv[k], off[k]))
            if k in push and ovr[k]: q = add(q, mul(unit(push[k]), ovr[k]))
            P[k] = q
        sides = (('L', 1), ('R', -1)) if part == 'door' else (('', 1),)
        for side, s in sides:
            m = M(); m.sharp = S.get('sharp', 120.0)
            for sg in ((1, -1) if part == 'body' and mirror else (s,)):
                for ks, tn, inward in cells:
                    pts = [(P[k][0], sg * P[k][1], P[k][2]) for k in ks]; hn = _cell_n([pos[k] for k in ks], inward)
                    m.poly(pts, 'painted', tn, True, face=(hn[0], sg * hn[1], hn[2]))
            out['trim' if part == 'body' else 'trimDoor' + side] = m
    return out
def trim_parts(T, lod, col=None):
    """the cabin's trim over the body's inside -> {'trim': M (pillars, headliner, rails, headers), 'trimDoorL'/'R': M}.
    T['skin'] (see skin_parts): the thin continuous inner skin instead (the separate pieces below only for the curves T
    still names: a car that gives the skin gives none of them)"""
    if T.get('skin'):
        out = skin_parts(T['skin'], lod, col)
        if not T.get('apillar'): return out
        legacy = trim_parts({k: v for k, v in T.items() if k != 'skin'}, lod, col)
        for k, mm in legacy.items(): out[k] = out[k].extend(mm) if k in out else mm
        return out
    c = dict(COL, **(col or {})); close = lod == 'close'; liner, edge = c.get('liner', 'charcoal'), c.get('trim2', 'black'); out = {}
    m = M(); inward = lambda p: (0.0, -p[1], 760.0 - p[2])          # toward the cabin's middle
    for s in (1, -1):
        Y = lambda p, s=s: (p[0], s * p[1], p[2])
        _strip(m, [(Y(a), Y(b)) for a, b in T['apillar']], lambda p: (0.0, -p[1], 760.0 - p[2]), T.get('pillar_t', 22.0), edge, over=T.get('pillar_over', (8.0, 32.0)))
        if T.get('bpillar'): _strip(m, [(Y(a), Y(b)) for a, b in T['bpillar']], lambda p: (0.0, -p[1], 0.0), T.get('bpillar_t', 16.0), edge, mid=(0.12, 0.88))
    secs = T['roof']; kr = T.get('rail', len(secs[0]) - 3)
    full = lambda sec: [(p[0], -p[1], p[2]) for p in reversed(sec[1:])] + list(sec)
    # the headliner slab: lower face 14 under the skin, upper 8; its own tone, the outer columns the rail's
    rings = []
    for sec in secs:
        lo, hi = full(_offset(sec[:kr + 1], 14.0)), full(_offset(sec[:kr + 1], 8.0)); rings.append(lo + hi[::-1])
    n = len(rings[0]); h = n // 2
    loft(m, rings, 'painted', lambda k, j: liner if j < h - 1 and 0 < j < h - 2 else edge, closed=True, caps=True, smooth=True, cap='u', cap_uv=edge)
    # the rails' trim: over the band from the roof's outer line to the side glass's top edge, standing 20 in at its middle
    for s in (1, -1):
        Y = lambda p, s=s: (p[0], s * p[1], p[2])
        pairs = [(Y(_offset(sec, 10.0)[kr]), Y(sec[-1])) for sec in secs]
        _strip(m, pairs, lambda p: (0.0, -p[1], 760.0 - p[2]), T.get('rail_t', 20.0), edge, lip=2.0, mid=(0.3, 0.85), over=(0.0, T.get('rail_over', 30.0)))
    # the header trims: a band 55 deep along the windscreen's and the rear window's top edges, under the headliner's ends
    for sec, nxt, dep in ((secs[0], secs[1], T.get('header', 55.0)), (secs[-1], secs[-2], T.get('header_rear', 45.0))):
        A, Bn = full(sec[:kr + 1]), full(nxt[:kr + 1]); rows = []
        for p, q, j in zip(A, Bn, range(len(A))):
            back = unit(sub(q, p)); nn = _in_normal(sec[:kr + 1], min(abs(j - (len(A) // 2)), kr))
            rows.append([add(p, mul(nn, 3.0)), add(p, mul(nn, 22.0)), add(add(p, mul(back, dep)), mul(nn, 20.0)), add(add(p, mul(back, dep)), mul(nn, 12.0))])
        rr = [[r[i] for r in rows] for i in range(4)]; k0 = m.mark()
        loft(m, [rr[0], rr[1], rr[2], rr[3], rr[0]], 'painted', edge, closed=False, caps=False, smooth=True, solid=False)
        m.poly(rows[0], 'painted', edge, False); m.poly(rows[-1][::-1], 'painted', edge, False); m.solid(k0)
    out['trim'] = m
    # the door's pieces (they swing with it)
    for side, s in (('L', 1), ('R', -1)):
        md = M(); Y = lambda p, s=s: (p[0], s * p[1], p[2])
        if T.get('sail'):
            P = [Y(p) for p in T['sail']]; cy = sum(p[1] for p in P) / len(P)
            k0 = md.mark(); r0 = [(p[0], p[1] - s * 4.0, p[2]) for p in P]; r1 = [(p[0], p[1] - s * 16.0, p[2]) for p in P]
            loft(md, [r0, r1], 'painted', edge, closed=True, caps=True, smooth=False, solid=False); md.solid(k0)
        if T.get('belt'):
            # belt_lift: the cap raised clear of the door's own belt top (a cap 1-2 mm off it fought it in the depth test:
            # a hatched band under the glass, docs/systems/147 선 규칙); belt_lip False: no 5 mm rubber lip (under a pixel
            # at phone size it broke into dashes)
            yin = T.get('belt_y', 712.0); up = T.get('belt_lift', 0.0); rows = []
            for p in T['belt']:
                q = Y(p); yo, yi = q[1] - s * 3.0, s * (yin - 2.0)
                rows.append([(q[0], yo, q[2] + 2.0 + up), (q[0], yi, q[2] - 4.0 + up), (q[0], yi, q[2] - 22.0), (q[0], yo, q[2] - 18.0)])
            loft(md, rows, 'painted', edge, closed=True, caps=True, smooth=False)
            if T.get('belt_lip', True):   # the glass's inner seal: a rubber lip on the cap's outer edge
                rows = [[(r[0][0], r[0][1], r[0][2]), (r[0][0], r[0][1] - s * 5.0, r[0][2] + 1.0), (r[0][0], r[0][1] - s * 5.0, r[0][2] + 7.0), (r[0][0], r[0][1], r[0][2] + 8.0)] for r in rows]
                loft(md, rows, 'rubber', 'rubber', closed=True, caps=True, smooth=False)
        if md.F: out['trimDoor' + side] = md
    return out

def dial_places(cab, xf=None):
    """the live dials' places on the cluster plate (the game lays the faces and needles: render/car/pkg.ts): each
    {c, n, up, R} in the car's numbers (through the stylize transform xf), as the plate's painted discs would sit"""
    D = cab['dash']; K = D['cluster']; drv = 1 if cab['drive'] == 'L' else -1; cy, cw, cx, cz, ch = drv * K['y'], K['w'], K['x'], K['z'], K['h']; out = []
    for dyy, rr, dzz in K['dials']:
        c = (cx + 2.5, cy + dyy * cw, cz + ch * 0.5 + dzz); top = (c[0], c[1], c[2] + rr)
        if xf: q, qt = xf(c), xf(top); rr = length(sub(qt, q)); c = q
        out.append({'c': [round(v, 1) for v in c], 'n': [1.0, 0.0, 0.0], 'up': [0.0, 0.0, 1.0], 'R': round(rr, 1)})
    return out

# ------------------------------------------------------------------------------------------------ the demo cabin
# A worked example sized from a late-1990s compact coupe (left-hand drive) in its real numbers: the windscreen base
# (x 1259, z 948) and top (x 1973, z 1305), belt ~915, roof 1379 outside, sill top 293, body half width 888, wheelbase
# 2731 (front axle x 754). The seat, wheel and pedal points are typical for the class (H-point ~1.15 m behind the
# windscreen base, ~280 above the floor), not measured: a car's own script gives its own.
DEMO_CAB = {
    'drive': 'L',
    'hipL': (2420.0, 365.0, 500.0), 'hipR': (2420.0, -365.0, 500.0), 'eye': (2330.0, 365.0, 1110.0),
    'wheel': (2010.0, 365.0, 830.0), 'wheel_tilt': 24.0,
    'shifter': (2060.0, 0.0, 545.0), 'handbrake': (2280.0, 0.0, 492.0),
    'pillar': [(1330.0, 640.0, 955.0), (1925.0, 590.0, 1278.0)], 'dash_top': (1520.0, 120.0, 990.0),
    'floor_z': 220.0, 'roof_z': 1318.0, 'half_w_floor': 690.0, 'half_w_roof': 595.0, 'b_x': 2800.0, 'a_foot_x': 1560.0,
    'dash_z': 930.0, 'a_top': (1935.0, 1285.0), 'stay': (3620.0, 540.0, 830.0), 'belt_z': 915.0, 'harness_z': 1020.0,
    'dash': {'half_w': 700.0, 'profile': [(1262.0, 942.0), (1460.0, 985.0), (1650.0, 978.0), (1712.0, 935.0), (1745.0, 835.0), (1730.0, 650.0), (1672.0, 540.0), (1330.0, 560.0)],
             'upper': 3, 'ends': (60.0, -10.0), 'crown': 8.0,
             'cluster': {'y': 365.0, 'w': 360.0, 'x': 1748.0, 'z': 850.0, 'h': 120.0},
             'stack': {'x0': 1752.0, 'z0': 880.0, 'x1': 1880.0, 'z1': 560.0, 'w': 270.0}},
    'door': {'x0': 1700.0, 'x1': 2760.0, 'z0': 330.0, 'zm': 600.0, 'z1': 915.0, 'y': 712.0, 'lean': 9.0, 'arm': (2020.0, 2500.0), 'handle': (1960.0, 780.0)},
    'floor': {'half_w': 700.0, 'stations': [(1340.0, 590.0, 0.0, 0.0, 0.0), (1600.0, 240.0, 250.0, 170.0, 110.0), (2300.0, 220.0, 220.0, 150.0, 100.0), (3000.0, 220.0, 150.0, 130.0, 90.0)]},
    'console': {'x0': 1870.0, 'x1': 2560.0, 'w': 115.0, 'z_front': 545.0, 'z_rear': 490.0, 'z_base': 380.0},
    'rear': {'half_w': 620.0, 'seat_y': 360.0, 'cushion': [(2990.0, 222.0), (2995.0, 440.0), (3060.0, 470.0), (3330.0, 455.0), (3360.0, 222.0)],
             'back': [(3330.0, 450.0), (3330.0 + 60.0, 470.0), (3520.0, 965.0), (3600.0, 980.0), (3560.0, 440.0)], 'shelf': (3600.0, 3930.0, 985.0, 1000.0, 600.0)},
    'hinges': {'L': 'doorL', 'R': 'doorR'},
}
DEMO_COL = {'shell': 'blue', 'cage': 'purple'}          # the demo's colours (the kit's defaults are black shells)
DEMO_CHOICE = {'seatL': 'bucket', 'seatR': 'bucket', 'wheel': 'dish', 'shifter': 'tall', 'handbrake': 'hydro', 'gauges': 'pillar3', 'cage': 'full', 'console': 'stack3'}

# ------------------------------------------------------------------------------------------------ assembly
def _place(at, tilt=0.0, yaw=0.0):
    """a part's own frame onto an anchor: turned about y by tilt (top toward the nose for tilt > 0), about z by yaw"""
    t, w = math.radians(tilt), math.radians(yaw); ct, st_ = math.cos(t), math.sin(t); cw, sw = math.cos(w), math.sin(w)
    def f(p):
        x, y, z = p; x, z = x * ct - z * st_, x * st_ + z * ct; x, y = x * cw - y * sw, x * sw + y * cw; return (x + at[0], y + at[1], z + at[2])
    return f
def assemble(cab, choice, lod, col=None, percar=True):
    """{part name: (M, socket, hinge)} for a whole cabin: the car's own parts and the chosen shared parts at its anchors"""
    out = {}
    if percar:
        for k, mm in cabin_parts(cab, lod, col).items():
            hinge = cab.get('hinges', {}).get(k[-1]) if k.startswith('doorTrim') else None
            out[k] = (mm, k if k in ('dash', 'rear', 'floor') else 'doorTrim' + k[-1], hinge)
    if percar and cab.get('trim'):          # the trim over the body's inside: the chassis's own part (no socket), the door's on its hinge
        for k, mm in trim_parts(cab['trim'], lod, col).items():
            out[k] = (mm, None if k == 'trim' else 'door' + k[-1], cab.get('hinges', {}).get(k[-1]) if k != 'trim' else None)
    for s in ('L', 'R'):
        v = choice.get('seat' + s)
        if v: out['seat' + s] = (seat(v, lod, col, floor=cab['hip' + s][2] - cab['floor_z'])['seat'].moved(_place(cab['hip' + s])), 'seat' + s, None)
    if choice.get('wheel'): out['wheel'] = (wheel(choice['wheel'], lod, col)['wheel'].moved(_place(cab['wheel'], cab['wheel_tilt'])), 'wheel', None)
    if choice.get('shifter'): out['shifter'] = (shifter(choice['shifter'], lod, col)['shifter'].moved(_place(cab['shifter'])), 'shifter', None)
    if choice.get('handbrake'):
        hb = cab['handbrake']; y = hb[1] + (36 if cab['drive'] == 'L' else -36) * (1 if choice['handbrake'] == 'hydro' else 0)
        out['handbrake'] = (handbrake(choice['handbrake'], lod, col)['handbrake'].moved(_place((hb[0], y, hb[2]))), 'handbrake', None)
    if choice.get('gauges'): out['gauges'] = (gauges(choice['gauges'], lod, cab, col)['gauges'], 'gauges', None)
    if choice.get('cage'): out['cage'] = (cage(choice['cage'], lod, cab, col)['cage'], 'cage', None)
    cv = choice.get('console', 'stack')          # a car that names none gets the TS stack; None leaves it out
    if cv and percar: out['console'] = (console(cv, lod, cab, col)['console'], 'console', None)
    return out

def _file(g, rect=None, atlas=N, xf=None):
    """a Geom as a pkg2 part file: uvs into rect (left, top, size px) on a picture `atlas` px wide; xf moves the points
    (a car's stylize transform), the normals kept"""
    l, t, sz = rect or (0.0, 0.0, float(N)); k = sz / N; pos = []; nor = []; uvs = []
    for p, n, uv in zip(g.p, g.n, g.uv):
        q = xf(p) if xf else p; pos += [round(q[0], 1), round(q[1], 1), round(q[2], 1)]; nor += [round(n[0], 3), round(n[1], 3), round(n[2], 3)]
        uvs += [round((l + uv[0] * k) / atlas, 5), round(1 - (t + uv[1] * k) / atlas, 5)]
    return {'positions': pos, 'normals': nor, 'uvs': uvs, 'indices': list(g.i)}

def car_parts(out_dir, cab, choice, rect=None, atlas=N, col=None, xf=None, lods=('race', 'close'), percar=True):
    """a car's script puts the interior into its own package: part files written to out_dir (`<lod>_seatL_painted.json`...),
    their uvs inside `rect` of the car's picture (where the script pasted `paint()`; the car's picture saved RGBA for the
    wheel spokes' alpha), xf: the car's stylize transform for points. -> {lod: [part rows]}, each row with `socket` and
    `interior: true`, door trims with the door's `hinge`"""
    out = {}
    for lod in lods:
        rows = out[lod] = []
        for part, (mm, sock, hinge) in assemble(cab, choice, lod, col, percar).items():
            for mat, g in sorted(mm.geoms().items(), key=lambda kv: SLOTS.index(kv[0])):
                name = part if mat == 'painted' else '%s_%s' % (part, mat); f = '%s_%s.json' % (lod, name)
                with open(os.path.join(out_dir, f), 'w') as fh: json.dump(_file(g, rect, atlas, xf), fh, separators=(',', ':'))
                rows.append({'name': name, 'file': f, 'mat': mat, 'tris': g.tris(), **({'socket': sock} if sock else {}), 'interior': True, **({'hinge': hinge} if hinge else {})})
    return out
def budget(rows):
    b = {}
    for r in rows: k = r['name'].split('_')[0]; b[k] = b.get(k, 0) + r['tris']
    return dict(b, total=sum(b.values()))

# ------------------------------------------------------------------------------------------------ the painting
def _dial_img(S, kind):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (S, S), (16, 16, 18)); d = ImageDraw.Draw(im); C = S / 2; R = S / 2 * 0.97
    white = kind == 'dial_white'; face = (232, 230, 222) if white else (20, 20, 23); ink = (24, 24, 26) if white else (236, 236, 232)
    d.ellipse([C - R, C - R, C + R, C + R], fill=(150, 152, 158)); d.ellipse([C - R * 0.93, C - R * 0.93, C + R * 0.93, C + R * 0.93], fill=face)
    a0, a1 = math.radians(225), math.radians(-45); big = {'dial_speed': 13, 'dial_tach': 9}.get(kind, 6)
    if kind == 'dial_tach':          # the red zone
        for k in range(40):
            a = lerpf(a0, a1, 0.78 + 0.22 * k / 40); w = R * 0.10
            d.line([(C + R * 0.80 * math.cos(a), C - R * 0.80 * math.sin(a)), (C + R * 0.88 * math.cos(a), C - R * 0.88 * math.sin(a))], fill=(200, 40, 30), width=max(2, int(w * 0.5)))
    nt = (big - 1) * 4
    for k in range(nt + 1):
        a = lerpf(a0, a1, k / nt); major = k % 4 == 0; ri = R * (0.70 if major else 0.78)
        d.line([(C + ri * math.cos(a), C - ri * math.sin(a)), (C + R * 0.88 * math.cos(a), C - R * 0.88 * math.sin(a))], fill=ink, width=max(1, int(R * (0.045 if major else 0.02))))
    if kind in ('dial_speed', 'dial_tach'):          # number blocks (no digits: a flat dash each, as a far reading)
        for k in range(big):
            a = lerpf(a0, a1, k / (big - 1)); x, y = C + R * 0.55 * math.cos(a), C - R * 0.55 * math.sin(a); d.rectangle([x - R * 0.05, y - R * 0.022, x + R * 0.05, y + R * 0.022], fill=ink)
    a = lerpf(a0, a1, 0.04); d.line([(C - R * 0.12 * math.cos(a), C + R * 0.12 * math.sin(a)), (C + R * 0.80 * math.cos(a), C - R * 0.80 * math.sin(a))], fill=(232, 96, 28), width=max(2, int(R * 0.05)))
    d.ellipse([C - R * 0.09, C - R * 0.09, C + R * 0.09, C + R * 0.09], fill=(60, 60, 64)); return im
def _spokes_img(S, kind):
    """the spoke plate (alpha 0 between spokes): drawn in the cone's own polar picture (radius fraction of the plate)"""
    from PIL import Image, ImageDraw, ImageFilter
    C = S / 2; R = S / 2 * 0.98; mask = Image.new('L', (S, S), 0); d = ImageDraw.Draw(mask)
    def ring(q0, q1): d.ellipse([C - R * q1, C - R * q1, C + R * q1, C + R * q1], fill=255); d.ellipse([C - R * q0, C - R * q0, C + R * q0, C + R * q0], fill=0)
    def spoke(a, w0, w1, q0=0.20, q1=1.0):
        ca, sa = math.cos(a), math.sin(a); px, py = -sa, ca
        P = [(C + R * (q0 * ca + w0 * px), C - R * (q0 * sa + w0 * py)), (C + R * (q1 * ca + w1 * px), C - R * (q1 * sa + w1 * py)),
             (C + R * (q1 * ca - w1 * px), C - R * (q1 * sa - w1 * py)), (C + R * (q0 * ca - w0 * px), C - R * (q0 * sa - w0 * py))]
        d.polygon(P, fill=255)
    holes = []
    if kind == 'spokes4':
        for a in (-20, 200, -100): spoke(math.radians(a), 0.20 if a != -100 else 0.16, 0.14 if a != -100 else 0.10)
        d.ellipse([C - R * 0.42, C - R * 0.36, C + R * 0.42, C + R * 0.40], fill=255)
    elif kind == 'spokes3':
        for a in (0, 180, -90): spoke(math.radians(a), 0.11, 0.07)
        d.ellipse([C - R * 0.32, C - R * 0.32, C + R * 0.32, C + R * 0.32], fill=255)
    else:          # the deep dish: three wide flat spokes, drilled
        for a in (0, 180, -90): spoke(math.radians(a), 0.17, 0.12)
        d.ellipse([C - R * 0.30, C - R * 0.30, C + R * 0.30, C + R * 0.30], fill=255)
        for a in (0, 180, -90):
            for q in (0.48, 0.66, 0.84): holes.append((math.radians(a), q, 0.045))
    for a, q, rr in holes: x, y = C + R * q * math.cos(a), C - R * q * math.sin(a); d.ellipse([x - R * rr, y - R * rr, x + R * rr, y + R * rr], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(R * 0.012)).point(lambda v: 255 if v > 127 else 0)
    col = (34, 34, 37) if kind != 'spokes_dish' else (150, 152, 158)
    im = Image.new('RGBA', (S, S), col + (0,)); body = Image.new('RGBA', (S, S), col + (255,)); im.paste(body, mask=mask)
    dd = ImageDraw.Draw(im)
    if kind == 'spokes_dish':
        for a, q, rr in holes: x, y = C + R * q * math.cos(a), C - R * q * math.sin(a); dd.ellipse([x - R * rr * 1.5, y - R * rr * 1.5, x + R * rr * 1.5, y + R * rr * 1.5], outline=(96, 98, 104, 255), width=max(1, int(R * 0.012)))
        for a, q, rr in holes: x, y = C + R * q * math.cos(a), C - R * q * math.sin(a); dd.ellipse([x - R * rr, y - R * rr, x + R * rr, y + R * rr], fill=col + (0,))
    return im
def paint(out=None, K=3):
    """the interior picture (RGBA, N px; alpha 0 only between the steering wheels' spokes)"""
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (N, N), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    for name in SWATCH: x, y = swatch_px(name); d.rectangle([x - 15, y - 15, x + 15, y + 15], fill=SW_COL[name] + (255,))
    def put(name, img):
        l, t, s = CELLS[name]; im.paste(img.resize((s, s), Image.LANCZOS), (l, t))
    for k in ('dial_speed', 'dial_tach', 'dial_small', 'dial_white'): put(k, _dial_img(CELLS[k][2] * K, k).convert('RGBA'))
    for k in CUT_CELLS: put(k, _spokes_img(CELLS[k][2] * K, k))
    S = 256 * K
    # the centre stack: two vents, the radio, three climate knobs, a hazard switch. Bold shapes and wide tone steps so they still
    # read on a phone, where the stack is some 40 px tall: light frames on the black, few thick slats, a bright screen, big knobs
    st = Image.new('RGB', (S, S), SW_COL['black']); d2 = ImageDraw.Draw(st); f = S / 256
    R = lambda x0, y0, x1, y1, c: d2.rectangle([x0 * f, y0 * f, x1 * f, y1 * f], fill=c)
    for x0 in (16, 134):          # the vents: a light frame, four thick dark slats, the thumbwheel's lit stub
        R(x0, 10, x0 + 106, 80, (112, 114, 120)); R(x0 + 7, 17, x0 + 99, 73, (26, 26, 29))
        for k in range(4): y = 24 + k * 13; R(x0 + 7, y, x0 + 99, y + 5, (84, 86, 92))
    R(16, 92, 240, 156, (88, 90, 96)); R(24, 99, 232, 149, (16, 16, 18))          # the radio: a light bezel round a black face
    R(66, 104, 190, 144, (64, 110, 170))          # its screen, a bright blue
    for x0 in (30, 200):
        for k in range(3): R(x0, 104 + k * 14, x0 + 26, 113 + k * 14, (150, 152, 158))          # the buttons either side, light blocks
    R(16, 164, 240, 226, (88, 90, 96)); R(24, 170, 232, 220, (22, 22, 25))          # the climate panel
    for k, x in enumerate((60, 128, 196)):
        d2.ellipse([(x - 25) * f, 170 * f, (x + 25) * f, 220 * f], fill=(176, 178, 184)); d2.ellipse([(x - 19) * f, 176 * f, (x + 19) * f, 214 * f], fill=(46, 47, 51))
        R(x - 4, 177, x + 4, 197, (240, 240, 240) if k != 1 else (225, 60, 40))          # the pointer (the middle one the temperature's red)
    d2.polygon([(128 * f, 230 * f), (110 * f, 252 * f), (146 * f, 252 * f)], fill=(220, 44, 34)); put('stack', st.convert('RGBA'))          # the hazard switch
    # seat cloth: pleated insert; the bucket's pad with its harness slots and a stripe
    pl = Image.new('RGB', (S, S), (54, 55, 59)); d3 = ImageDraw.Draw(pl)
    for k in range(9): d3.rectangle([0, (k * 28 + 10) * f, S, (k * 28 + 13) * f], fill=(32, 32, 35))
    put('pleat', pl.convert('RGBA'))
    bk = Image.new('RGB', (S, S), (40, 41, 45)); d4 = ImageDraw.Draw(bk)
    d4.rectangle([108 * f, 0, 148 * f, S], fill=(60, 62, 68))
    for x in (66, 166): d4.rounded_rectangle([x * f, 40 * f, (x + 24) * f, 74 * f], radius=6 * f, fill=(12, 12, 14))
    d4.rounded_rectangle([116 * f, 196 * f, 140 * f, 226 * f], radius=6 * f, fill=(12, 12, 14)); put('bucket', bk.convert('RGBA'))
    vt = Image.new('RGB', (S, S), (30, 30, 33)); d5 = ImageDraw.Draw(vt)
    for k in range(7): y = (24 + k * 30) * f; d5.rectangle([18 * f, y, 238 * f, y + 12 * f], fill=(12, 12, 14))
    put('vent', vt.convert('RGBA'))
    # the TS interior's stack pictures (vents, radio, climate, buttons, gauge faces, the switch plate): tools/ref/consoleport.ts
    if os.path.exists(TS_STRIP): strip = Image.open(TS_STRIP).convert('RGBA'); im.paste(strip, (0, _ts()['strip']['y']))
    if out: os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out, optimize=True)
    return im

# ------------------------------------------------------------------------------------------------ export (the kit's own packages)
def kit_item(kind, v, lod, cab=DEMO_CAB):
    """one shared part in its own frame (pods and cages need a cabin box: the demo's, moved to its own origin)"""
    if kind == 'seat': return seat(v, lod)['seat'], None
    if kind == 'wheel': return wheel(v, lod)['wheel'], None
    if kind == 'shifter': return shifter(v, lod)['shifter'], None
    if kind == 'handbrake': return handbrake(v, lod)['handbrake'], None
    mm = {'gauges': gauges, 'cage': cage, 'console': console}[kind](v, lod, cab)[kind]; return mm, 'demo cabin numbers (DEMO_CAB), car axes'

def export(out_dir=PKG):
    os.makedirs(out_dir, exist_ok=True); paint(os.path.join(out_dir, 'atlas.png'))
    axes = 'x back, y to the car\'s left, z up'
    index = {'version': 2, 'units': 'mm', 'axes': axes, 'texture': 'atlas.png', 'materials': SLOTS, 'items': []}
    for kind, vs in VARIANTS.items():
        for v in vs:
            iid = '%s_%s' % (kind, v); d = os.path.join(out_dir, iid); os.makedirs(d, exist_ok=True)
            doc = {'version': 2, 'car': iid, 'kind': 'interior', 'units': 'mm', 'axes': axes, 'materials': SLOTS, 'texture': '../atlas.png', 'parts': [], 'close': {'parts': []}, 'budget': {}}
            for lod in ('race', 'close'):
                mm, frame = kit_item(kind, v, lod); rows = doc['parts'] if lod == 'race' else doc['close']['parts']; tot = 0
                for mat, g in sorted(mm.geoms().items(), key=lambda kv: SLOTS.index(kv[0])):
                    name = kind if mat == 'painted' else '%s_%s' % (kind, mat); f = '%s_%s.json' % (lod, name)
                    with open(os.path.join(d, f), 'w') as fh: json.dump(_file(g), fh, separators=(',', ':'))
                    rows.append({'name': name, 'file': f, 'mat': mat, 'tris': g.tris(), 'socket': kind, 'interior': True}); tot += g.tris()
                doc['budget'][lod] = {'total': tot}
            doc['origin'] = frame or {'seat': 'the H-point', 'wheel': 'the rim centre, facing +x (tilt at placement)', 'shifter': 'the lever base on the console top', 'handbrake': 'the pivot'}[kind]
            json.dump(doc, open(os.path.join(d, 'car.json'), 'w'), indent=1)
            index['items'].append({'id': iid, 'dir': iid + '/', 'kind': kind, 'variant': v, 'label': LABEL[iid], 'budget': {l: doc['budget'][l]['total'] for l in ('race', 'close')}})
    # the demo: a whole cabin (the demo car's own parts + the chosen kit) as one package
    dd = os.path.join(out_dir, 'demo'); os.makedirs(dd, exist_ok=True)
    for fn in os.listdir(dd):
        if fn.endswith('.json'): os.remove(os.path.join(dd, fn))
    rows = car_parts(dd, DEMO_CAB, DEMO_CHOICE, col=DEMO_COL)
    socks = {}
    for r in rows['race']: socks.setdefault(r['socket'], {'object': r['socket'], 'parts': []})['parts'].append(r['name'])
    demo = {'version': 2, 'car': 'interior_demo', 'kind': 'interior', 'units': 'mm', 'axes': axes, 'materials': SLOTS, 'texture': '../atlas.png', 'choice': DEMO_CHOICE,
            'anchors': {k: DEMO_CAB[k] for k in ('hipL', 'hipR', 'eye', 'wheel', 'wheel_tilt', 'shifter', 'handbrake', 'pillar', 'dash_top', 'floor_z', 'roof_z', 'half_w_floor', 'half_w_roof', 'b_x', 'a_foot_x', 'dash_z', 'a_top', 'stay', 'belt_z')},
            'parts': rows['race'], 'close': {'parts': rows['close']}, 'sockets': socks, 'budget': {l: budget(rows[l]) for l in ('race', 'close')}}
    json.dump(demo, open(os.path.join(dd, 'car.json'), 'w'), indent=1)
    index['demo'] = {'dir': 'demo/', 'choice': DEMO_CHOICE, 'budget': {l: demo['budget'][l]['total'] for l in ('race', 'close')}}
    json.dump(index, open(os.path.join(out_dir, 'interior.json'), 'w'), indent=1)
    return index, demo

def report():
    """the triangle table: every item, race / close"""
    lines = []
    for kind, vs in VARIANTS.items():
        for v in vs: lines.append(('%s_%s' % (kind, v), kit_item(kind, v, 'race')[0].tris(), kit_item(kind, v, 'close')[0].tris()))
    for k in ('dash', 'doorTrimL', 'doorTrimR', 'floor', 'rear'):
        lines.append((k, cabin_parts(DEMO_CAB, 'race')[k].tris(), cabin_parts(DEMO_CAB, 'close')[k].tris()))
    return lines

# ------------------------------------------------------------------------------------------------ Blender: the check sheet
def _objects(mm, name, picture, mats_cache):
    import bpy
    obs = []
    for mat, g in mm.geoms().items():
        P = g.p; I = g.i; me = bpy.data.meshes.new('%s_%s' % (name, mat))
        me.from_pydata([(p[0], -p[1], p[2]) for p in P], [], [(I[k], I[k + 2], I[k + 1]) for k in range(0, len(I), 3)])
        for p in me.polygons: p.use_smooth = True
        me.normals_split_custom_set_from_vertices([(n[0], -n[1], n[2]) for n in g.n])
        uvl = me.uv_layers.new(name='skin')
        for l in me.loops: u = g.uv[l.vertex_index]; uvl.data[l.index].uv = (u[0] / N, 1 - u[1] / N)
        me.materials.append(_material(mat, picture, mats_cache)); ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob); obs.append(ob)
    return obs
def _material(mat, picture, cache):
    import bpy
    if mat in cache: return cache[mat]
    m = bpy.data.materials.new('kit_' + mat); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.7
    if mat == 'dark': b.inputs['Base Color'].default_value = (0.02, 0.02, 0.022, 1)
    elif mat == 'rubber': b.inputs['Base Color'].default_value = (0.012, 0.012, 0.013, 1); b.inputs['Roughness'].default_value = 0.9
    elif mat == 'glass':
        b.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1); b.inputs['Alpha'].default_value = 0.18; b.inputs['Roughness'].default_value = 0.1
    else:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(picture, check_existing=True); t.interpolation = 'Closest' if False else 'Linear'
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if mat == 'cutout':
            cut = nt.nodes.new('ShaderNodeMath'); cut.operation = 'GREATER_THAN'; cut.inputs[1].default_value = 0.5; nt.links.new(t.outputs['Alpha'], cut.inputs[0]); nt.links.new(cut.outputs[0], b.inputs['Alpha'])
    cache[mat] = m; return m

def sheet(out, tmp):
    """three panels: the small shared parts laid out (race model above, close below), the two cages and the demo car's own
    parts, and the assembled demo cockpit from behind the seats (the FR Legends tuning view)"""
    import bpy
    from mathutils import Vector, Matrix
    from PIL import Image, ImageDraw
    pic = os.path.join(tmp, 'interior_atlas.png'); paint(pic); cache = {}
    sc = bpy.context.scene
    try: sc.render.engine = 'CYCLES'
    except TypeError:
        import addon_utils; addon_utils.enable('cycles'); sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'; sc.cycles.samples = 20; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 3; sc.view_settings.view_transform = 'Standard'
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.78, 0.79, 0.80, 1); bg.inputs[1].default_value = 1.0
    def clear():
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    def cam(eye, target, ortho=None, lens=24.0):
        cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co; cd.clip_start = 20; cd.clip_end = 40000
        if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
        else: cd.lens = lens
        E = Vector((eye[0], -eye[1], eye[2])); Tg = Vector((target[0], -target[1], target[2])); co.matrix_world = Matrix.Translation(E) @ (Tg - E).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    def sun(d, e=2.6):
        ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = e; ld.angle = math.radians(25); lo = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo)
        lo.rotation_euler = Vector(d).normalized().to_track_quat('Z', 'Y').to_euler()
    def render(name, W, H):
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
        p = os.path.join(tmp, name); sc.render.filepath = p; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); return Image.open(p).convert('RGB')
    def put(mm, name, at, yaw=0.0):
        f = _place(at, 0.0, yaw); _objects(mm.moved(f), name, pic, cache)
    labels = []
    # ---- panel A: the small parts, race above, close below, each in its own frame turned to a three-quarter view
    clear(); col = 0; small = []
    for kind in ('seat', 'wheel', 'shifter', 'handbrake'):
        for v in VARIANTS[kind]: small.append((kind, v))
    gx = 640.0
    for row, lod in enumerate(('race', 'close')):
        for i, (kind, v) in enumerate(small):
            mm, _ = kit_item(kind, v, lod); z = 380.0 if row == 0 else -1060.0
            if kind == 'wheel': mm = mm.moved(_place((0, 0, 0), 24.0, 180.0)); z += 250
            if kind in ('shifter', 'handbrake'): z -= 280
            put(mm, '%s_%s_%s' % (kind, v, lod), (0.0, (4 - i) * gx, z), yaw=0.0)
    cam((-6000, -1500, 1500), (0, 0, -120), ortho=6900); sun((-0.6, -0.4, 0.8)); A = render('kit_a.png', 1600, 760)
    # ---- panel B: the cages and pods on the demo cabin (shown with its floor and dash for scale)
    clear()
    for k, (vv, dy) in enumerate((('half', 1100.0), ('full', -1100.0))):
        f = lambda p, dy=dy: (p[0], p[1] + dy, p[2]); mm = cage(vv, 'race', DEMO_CAB)['cage'].moved(f); _objects(mm, 'cage_' + vv, pic, cache)
        for pk in ('floor', 'dash'): _objects(cabin_parts(DEMO_CAB, 'race')[pk].moved(f), pk + vv, pic, cache)
    cam((5200, 4200, 3600), (2300, 0, 600), ortho=5600); sun((-0.3, 0.5, 0.8)); B = render('kit_b.png', 1000, 760)
    # ---- panel C: the assembled demo cabin (close model) from behind and above the seats
    clear()
    for part, (mm, sock, hinge) in assemble(DEMO_CAB, DEMO_CHOICE, 'close', DEMO_COL).items(): _objects(mm, part, pic, cache)
    cam((2720, 0, 1170), (1760, 90, 640), lens=13.0); sun((0.5, 0.3, 0.9), 2.2); C = render('kit_c.png', 1200, 1520)
    S = Image.new('RGB', (2800, 1520), (205, 207, 210)); S.paste(A, (0, 0)); S.paste(B, (0, 760)); S.paste(C, (1600, 0))
    d = ImageDraw.Draw(S); tab = report()
    d.text((12, 8), 'shared parts, own frames (race above, close below): ' + ', '.join('%s_%s' % kv for kv in small), fill=(20, 20, 20))
    d.text((12, 770), 'cages on the demo cabin box (half / full, race model) with its floor and dash', fill=(20, 20, 20))
    d.text((1612, 8), 'demo cabin, close model: bucket seats, deep-dish wheel, tall lever, hydraulic handbrake, A-pillar pod x3, full cage', fill=(20, 20, 20))
    y = 1020
    for i, (k, a, b) in enumerate(tab):
        d.text((1030, 800 + i * 22), '%-18s race %5d  close %5d' % (k, a, b), fill=(20, 20, 20))
    os.makedirs(os.path.dirname(out), exist_ok=True); S.save(out, quality=88); return tab

if __name__ == '__main__':
    for k, a, b in report(): print('%-18s %6d %6d' % (k, a, b))
    if '--export' in sys.argv:
        ix, demo = export(); print('exported', len(ix['items']), 'items + demo ->', PKG); print(json.dumps(demo['budget']))
    if '--sheet' in sys.argv: sheet(os.path.join(ROOT, 'docs', 'reference', 'interior', 'kit_sheet.jpg'), os.environ.get('KIT_TMP', '/tmp'))
