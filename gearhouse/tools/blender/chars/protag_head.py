# The protagonist's head (docs/systems/149 stage S1): a faceted low-poly head with light facial relief (brow ridge, eye
# planes, cheekbones, jaw angle, a modelled nose and ears), spiky faceted hair clumps, and the face painted on an
# expression atlas drawn here as vectors (neutral, smile, angry, surprised; blink eyes and talk mouth).
#   python3.13 tools/blender/chars/protag_head.py [out dir]      (default render/char/protag/head)
# Writes char.json (render/char/charpkg.ts), one file a part and level of detail, and face.png. Runs as plain Python
# with the bpy module (mathutils), or inside Blender, where it also leaves the two models in the scene to look at.
#
# Modelling space: metres, F forward (the face's way), R the head's right, Z up, the chin's bottom at Z 0. The export
# turns it onto the cars' axes (render/car/pkg.ts): x back from the face (mm, 0 at the foremost point), y to the left,
# z up; each triangle wound so its cross product points out, as the car exports leave theirs.
import math, json, os, sys
import bpy  # the bpy module brings mathutils with it
from mathutils import Vector
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else os.path.join(ROOT, 'render', 'char', 'protag', 'head')

# ---- the skull: rings from the chin up, each (Z, front F, back F, half width, the front's squareness, the back's) ----
RINGS = [(0.014, 0.078, 0.046, 0.024, 1.7, 2.0), (0.031, 0.087, 0.004, 0.050, 1.8, 2.0), (0.0525, 0.091, -0.036, 0.065, 2.1, 2.0),
         (0.074, 0.093, -0.066, 0.072, 2.4, 2.1), (0.095, 0.094, -0.088, 0.075, 2.7, 2.2), (0.120, 0.093, -0.099, 0.078, 2.8, 2.2),
         (0.145, 0.092, -0.105, 0.079, 2.7, 2.2), (0.170, 0.087, -0.107, 0.079, 2.5, 2.2), (0.195, 0.077, -0.103, 0.075, 2.3, 2.2),
         (0.218, 0.059, -0.089, 0.063, 2.2, 2.2), (0.236, 0.035, -0.063, 0.044, 2.2, 2.2)]
CHIN = (0.064, 0.010); CROWN = (-0.014, 0.251)
SKIN, FACE_TOP, FACE_SIDE = '#efbd95', 0.19, math.radians(64)
SPLIT = 0.075                      # the face's halves: the eyes' cells above, the mouth's below
CELL = (0.20, 0.20)                # a cell covers R -0.10..0.10 and Z 0..0.20 (the face seen from the front)

def g(x, m, s): return math.exp(-((x - m) / s) ** 2)
def relief(th, z):
    """the face's bone structure, metres outward: the brow ridge over a flatter eye plane, the cheekbones, the jaw's angle"""
    a = abs(th)
    return (0.005 * g(z, 0.139, 0.010) * g(a, 0.0, 0.75) - 0.005 * g(z, 0.108, 0.011) * g(a, 0.50, 0.26)
            + 0.006 * g(z, 0.088, 0.013) * g(a, 0.98, 0.30) + 0.005 * g(z, 0.058, 0.012) * g(a, 1.36, 0.26))
def ring_at(z):
    """the ring's numbers at height z, linear between the table's rows"""
    for i in range(len(RINGS) - 1):
        a, b = RINGS[i], RINGS[i + 1]
        if a[0] <= z <= b[0] + 1e-9:
            t = (z - a[0]) / (b[0] - a[0]); return tuple(a[k] + (b[k] - a[k]) * t for k in range(6))
    return RINGS[-1]
def spow(x, e): return math.copysign(abs(x) ** e, x)
def skull(th, z):
    """the skull's point at angle th (0 the face, + to the right) and height z"""
    _, ff, fb, w, nf, nb = ring_at(z); c, s = math.cos(th), math.sin(th); n = nf if c >= 0 else nb
    F = (ff if c >= 0 else -fb) * spow(c, 2 / n); R = w * spow(s, 2 / n); d = relief(th, z); L = math.hypot(F, R) or 1
    return Vector((F + F / L * d, R + R / L * d, z))
def ellip_n(p):
    """the ellipsoid's normal about the head's middle (the face's normals lean on it a little)"""
    return Vector((p.x / 0.095, p.y / 0.08, (p.z - 0.12) / 0.13)).normalized()

class Part:
    """one material's triangles: each corner its point, normal and (face) cell uv; region for a face half"""
    def __init__(s, name, mat, region=None): s.name, s.mat, s.region, s.T = name, mat, region, []
    def tri(s, a, b, c, inside, normals=None, uv=None):
        n = (b - a).cross(c - a)
        if n.length < 1e-10: return
        if n.dot((a + b + c) / 3 - inside) < 0: b, c = c, b; normals = normals and [normals[0], normals[2], normals[1]]; uv = uv and [uv[0], uv[2], uv[1]]
        fn = (b - a).cross(c - a).normalized(); s.T.append(([a, b, c], normals or [fn, fn, fn], uv))
def face_uv(p): return ((CELL[0] / 2 - p.y) / CELL[0], (CELL[1] - p.z) / CELL[1])   # the head's right shows on the picture's left

def build(close):
    N = 20 if close else 12
    Zs = [r[0] for r in RINGS]
    if close: Zs = sorted(set(Zs + [(Zs[i] + Zs[i + 1]) / 2 for i in range(len(Zs) - 1)]))
    TH = [2 * math.pi * k / N for k in range(N)]; TH = [t if t <= math.pi else t - 2 * math.pi for t in TH]
    P = [[skull(t, z) for t in TH] for z in Zs]
    mid = Vector((0.0, 0.0, 0.12))
    # the hair's cover: a quad is hair where its middle is; a vertex every quad round it covers rises off the skull
    def covered(th, z): a = abs(th); return z > 0.168 or (a > math.radians(100) and z > 0.06) or (a > math.radians(72) and z > 0.138)
    nz, cov = len(Zs), {}
    for i in range(nz - 1):
        for k in range(N):
            k2 = (k + 1) % N; tm = math.atan2(math.sin(TH[k]) + math.sin(TH[k2]), math.cos(TH[k]) + math.cos(TH[k2])); cov[i, k] = covered(tm, (Zs[i] + Zs[i + 1]) / 2)
    def lift(i, k):
        q = [cov.get((i + di, (k + dk) % N), True if i + di >= nz - 1 else False) for di in (-1, 0) for dk in (-1, 0) if 0 <= i + di]
        return all(q) and i > 0
    H = [[(P[i][k] + (P[i][k] - mid).normalized() * 0.011) if lift(i, k) else P[i][k] for k in range(N)] for i in range(nz)]
    crown_h = Vector((CROWN[0], 0.0, CROWN[1] + 0.012)); chin = Vector((CHIN[0], 0.0, CHIN[1]))
    face_e, face_m, skin, hair = Part('face_eyes', 'face', 'eyes'), Part('face_mouth', 'face', 'mouth'), Part('skin', 'skin'), Part('hair', 'hair')
    # the face's smooth normals: each vertex's faces averaged, half leaning on the ellipsoid (a calmer shade edge)
    tris = []
    for i in range(nz - 1):
        for k in range(N):
            k2 = (k + 1) % N; q = [(i, k), (i, k2), (i + 1, k2), (i + 1, k)]
            if cov[i, k]: hair.tri(H[i][k], H[i][k2], H[i + 1][k2], mid); hair.tri(H[i][k], H[i + 1][k2], H[i + 1][k], mid); continue
            tm = math.atan2(math.sin(TH[k]) + math.sin(TH[k2]), math.cos(TH[k]) + math.cos(TH[k2]))
            isface = abs(tm) < FACE_SIDE and (Zs[i] + Zs[i + 1]) / 2 < FACE_TOP
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])): tris.append((t, isface))
    acc = {}
    for t, isface in tris:
        if not isface: continue
        a, b, c = (P[i][k] for i, k in t); n = (b - a).cross(c - a); n = n if n.dot((a + b + c) / 3 - mid) > 0 else -n
        for v in t: acc[v] = acc.get(v, Vector()) + n
    for t, isface in tris:
        pts = [P[i][k] for i, k in t]
        if not isface: skin.tri(*pts, mid); continue
        nn = [((acc[v].normalized() * 0.5 + ellip_n(P[v[0]][v[1]]) * 0.5).normalized()) for v in t]
        part = face_e if sum(p.z for p in pts) / 3 > SPLIT else face_m; part.tri(*pts, mid, nn, [face_uv(p) for p in pts])
    for k in range(N):   # the chin's point (face) and the crown's (hair)
        k2 = (k + 1) % N; pts = [chin, P[0][k], P[0][k2]]; nn = [Vector((0.3, 0, -1)).normalized(), ellip_n(P[0][k]), ellip_n(P[0][k2])]
        if abs(TH[k]) < FACE_SIDE or abs(TH[k2]) < FACE_SIDE: face_m.tri(*pts, mid, nn, [face_uv(p) for p in pts])
        else: skin.tri(*pts, mid)
        hair.tri(crown_h, H[-1][k], H[-1][k2], mid)
    # the nose: a bridge from between the eyes to a tip, its wings and underside; flat normals (the two tones cut crisply)
    fs = lambda r, z, out: skull(math.asin(max(-1, min(1, r / ring_at(z)[3]))), z) + Vector((out, 0, 0))
    root, tip, bot = fs(0, 0.124, -0.001), fs(0, 0.078, 0.018), fs(0, 0.071, 0.007)
    sL, sR, bL, bR = fs(-0.007, 0.100, -0.001), fs(0.007, 0.100, -0.001), fs(-0.011, 0.073, 0.001), fs(0.011, 0.073, 0.001)
    nin = fs(0, 0.095, -0.02)
    for a, b, c in ((root, sL, tip), (root, tip, sR), (sL, bL, tip), (sR, tip, bR), (bL, bot, tip), (bot, bR, tip)): face_e.tri(a, b, c, nin, None, [face_uv(a), face_uv(b), face_uv(c)])
    face_e.T[-6:] = [(pts, [((b_ - a_).cross(c_ - a_)).normalized()] * 3, uv) for pts, _, uv in face_e.T[-6:] for a_, b_, c_ in [pts]]
    # the ears: an outline on the head's side, its outer face standing off more at the back, a hollow in the middle
    EAR = [(0.004, 0.131), (-0.008, 0.139), (-0.022, 0.129), (-0.027, 0.109), (-0.019, 0.086), (-0.005, 0.079), (0.003, 0.097)]
    for side in (1, -1):
        def at(F, z, out):
            w = ring_at(z)[3]; back = max(0.0, min(1.0, (0.004 - F) / 0.031)); return Vector((F - 0.006, side * (w * 0.93 + out * (0.4 + 0.6 * back)), z))
        inner = [at(F, z, -0.004) for F, z in EAR]; outer = [at(F, z, 0.016) for F, z in EAR]; hole = at(-0.011, 0.108, 0.006); c_in = Vector((-0.02, side * 0.03, 0.108))
        for j in range(len(EAR)):
            j2 = (j + 1) % len(EAR); skin.tri(inner[j], inner[j2], outer[j2], c_in); skin.tri(inner[j], outer[j2], outer[j], c_in); skin.tri(outer[j], outer[j2], hole, c_in)
    # the neck: eight flat sides, up into the head
    for k in range(8):
        a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8; ctr = Vector((-0.024, 0, 0))
        p = lambda a, z: Vector((ctr.x + 0.034 * math.cos(a), 0.031 * math.sin(a), z))
        inn = Vector((ctr.x, 0, 0.0)); skin.tri(p(a0, -0.045), p(a1, -0.045), p(a1, 0.072), inn); skin.tri(p(a0, -0.045), p(a1, 0.072), p(a0, 0.072), inn)
    # the hair's clumps: (angle deg, height, direction F R Z, length, base radius); each a flattened spike with a bent middle ring
    CL = [(0, 0.196, (0.40, 0.00, -0.92), 0.060, 0.024), (30, 0.194, (0.45, 0.30, -0.84), 0.058, 0.023), (-30, 0.194, (0.45, -0.28, -0.85), 0.060, 0.023),
          (60, 0.180, (0.25, 0.62, -0.74), 0.054, 0.022), (-60, 0.180, (0.25, -0.62, -0.74), 0.052, 0.022),
          (8, 0.226, (0.72, 0.05, 0.69), 0.058, 0.028), (62, 0.222, (0.05, 0.80, 0.60), 0.068, 0.027), (-62, 0.222, (0.12, -0.85, 0.52), 0.064, 0.027),
          (175, 0.232, (-0.75, 0.05, 0.66), 0.068, 0.028), (112, 0.172, (-0.28, 0.90, 0.10), 0.062, 0.025), (-112, 0.172, (-0.30, -0.90, 0.02), 0.060, 0.025),
          (180, 0.128, (-0.86, 0.0, -0.40), 0.056, 0.026), (80, 0.150, (0.18, 0.30, -0.94), 0.048, 0.020), (-80, 0.150, (0.18, -0.30, -0.94), 0.048, 0.020)]   # the last two: sideburns before the ears
    ks = 5 if close else 4
    for th, z, d, L, rb in CL:
        t = math.radians(th); base = skull(t, z); base = base + (base - mid).normalized() * 0.007; d = Vector(d).normalized()
        a = (base - mid).normalized().cross(d); a = a.normalized() if a.length > 1e-6 else Vector((0, 1, 0)); b = d.cross(a).normalized()
        bend = Vector((0, 0, -0.008)) if d.z < 0.3 else Vector((0, 0, 0.004))
        ring0 = [base + (a * math.cos(2 * math.pi * j / ks + 0.4) * rb + b * math.sin(2 * math.pi * j / ks + 0.4) * rb * 0.55) for j in range(ks)]
        midc = base + d * L * 0.45 + bend; ring1 = [midc + (a * math.cos(2 * math.pi * j / ks + 0.75) * rb * 0.62 + b * math.sin(2 * math.pi * j / ks + 0.75) * rb * 0.36) for j in range(ks)]
        apex = base + d * L + bend * 1.6
        for j in range(ks):
            j2 = (j + 1) % ks; hair.tri(ring0[j], ring0[j2], ring1[j2], base + d * L * 0.2); hair.tri(ring0[j], ring1[j2], ring1[j], base + d * L * 0.2); hair.tri(ring1[j], ring1[j2], apex, midc)
    return [face_e, face_m, skin, hair]

def to_game(p, x0): return [round(x0 - p.x * 1000, 2), round(-p.y * 1000, 2), round(p.z * 1000 + 45, 2)]   # R is the head's right: y its left   # the neck's foot at z 0 (45 mm under the chin)
def export(parts_by_lod, out):
    os.makedirs(out, exist_ok=True); x0 = max(p.x for parts in parts_by_lod.values() for P in parts for t in P.T for p in t[0]) * 1000
    doc = {'version': 1, 'char': 'protag', 'units': 'mm', 'axes': "x back from the face, y to the left, z up (the cars' axes)", 'length': 0,
           'texture': 'face.png', 'cells': {'cols': 3, 'rows': 2}, 'expressions': {'neutral': [0, 0], 'smile': [1, 1], 'angry': [2, 2], 'surprised': [3, 3]}, 'blink': 4, 'talk': 4,
           'parts': [], 'close': {'parts': []}, 'budget': {}}
    xmax = max(x0 - p.x * 1000 for parts in parts_by_lod.values() for P in parts for t in P.T for p in t[0]); doc['length'] = round(xmax)
    for lod, parts in parts_by_lod.items():
        rows = doc['parts'] if lod == 'world' else doc['close']['parts']; n = 0
        for P in parts:
            pos, nor, uvs = [], [], []
            for pts, ns, uv in P.T:
                for j in (0, 1, 2):              # (F, R, Z) to (-F, -R, Z) is a turn, not a mirror: the winding stays
                    pos += to_game(pts[j], x0); m = ns[j]; nor += [round(-m.x, 3), round(-m.y, 3), round(m.z, 3)]
                    if P.region: uvs += [round(uv[j][0], 5), round(uv[j][1], 5)]
            fn = '%s_%s.json' % (lod, P.name); f = {'positions': pos, 'normals': nor, 'indices': list(range(len(pos) // 3))}
            if P.region: f['uvs'] = uvs
            json.dump(f, open(os.path.join(out, fn), 'w'), separators=(',', ':'))
            row = {'name': P.name, 'file': fn, 'mat': P.mat, 'tris': len(P.T)}
            if P.region: row['region'] = P.region
            rows.append(row); n += len(P.T)
        doc['budget'][lod] = n
    json.dump(doc, open(os.path.join(out, 'char.json'), 'w'), indent=1); return doc

# ---- the expression atlas: 3 x 2 cells of 256 px, each a whole face (skin, brows, eyes, mouth), drawn 4x and reduced ----
S, CPX = 4, 256
INK, IRIS, IRIS2, PUPIL, BROW, LIP, MOUTH, TONGUE = (42, 28, 26), (112, 64, 34), (168, 104, 52), (30, 18, 14), (40, 40, 48), (150, 82, 64), (96, 32, 34), (214, 104, 96)
def cpx(r, z): return ((CELL[0] / 2 - r) / CELL[0] * CPX, (CELL[1] - z) / CELL[1] * CPX)   # head (R, Z) to a cell's pixels
def atlas(out):
    W, Hh = 3 * CPX * S, 2 * CPX * S; im = Image.new('RGB', (W, Hh), tuple(int(SKIN[i:i + 2], 16) for i in (1, 3, 5))); d = ImageDraw.Draw(im)
    looks = ['neutral', 'smile', 'angry', 'surprised', 'shut', 'neutral']; mouths = ['neutral', 'smile', 'angry', 'surprised', 'talk', 'neutral']
    for c in range(6):
        ox, oy = (c % 3) * CPX, (c // 3) * CPX
        P = lambda x, y: ((ox + x) * S, (oy + y) * S)
        for side in (1, -1):          # side 1: the eye on the picture's right (the head's left)
            ex, ey = cpx(-side * 0.036, 0.105); eye(d, P, ex, ey, side, looks[c]); brow(d, P, ex, ey, side, looks[c])
        mx, my = cpx(0, 0.047); mouth(d, P, mx, my, mouths[c])
    im = im.resize((3 * CPX, 2 * CPX), Image.LANCZOS); im.save(os.path.join(out, 'face.png'), optimize=True)
def poly(d, P, pts, col): d.polygon([P(x, y) for x, y in pts], fill=col)
def eye(d, P, cx, cy, side, look):
    """an anime eye: almond white, a tall brown iris with a dark pupil and two highlights, a thick upper lash with an outer flick"""
    if look == 'shut':
        arc = [(cx + side * x, cy + 2 + 0.010 * x * x - 1.5) for x in range(-17, 19)]
        poly(d, P, arc + [(x, y + 3.6) for x, y in reversed(arc)], INK); poly(d, P, [arc[-1], (cx + side * 23, cy + 1), (arc[-1][0], arc[-1][1] + 3.6)], INK); return
    hw, top, bot = 25.0, -19.0, 15.5
    if look == 'surprised': top, bot = -22.0, 18.5
    if look == 'smile': top, bot = -17.0, 7.0
    yt = lambda x: cy + top + 0.020 * x * x
    yb = lambda x: cy + bot - 0.024 * x * x
    tilt = lambda x: 9.0 * (1 - (side * (x - cx) / hw + 1) / 2) if look == 'angry' else 0.0     # angry: the lid drawn down toward the nose
    ytop = lambda x: min(yt(x - cx) + tilt(x), yb(x - cx) - 1); ybot = lambda x: yb(x - cx)
    xs = [cx + side * x for x in [i * 0.5 for i in range(int(-hw * 2), int(hw * 2) + 1)]]
    T = [(x, ytop(x)) for x in xs]; B = [(x, ybot(x)) for x in reversed(xs)]
    # the white, then the iris and pupil clipped to it
    poly(d, P, T + B, (252, 250, 246))
    ir, irh = (14.5, 19.0) if look != 'surprised' else (10.5, 12.5)
    icx, icy = cx + side * 0.8, cy + 1.0
    def clipped_ellipse(rx, ry, col, ox=0.0, oy=0.0):
        pts = [(icx + ox + rx * math.cos(a), icy + oy + ry * math.sin(a)) for a in [i * math.pi / 24 for i in range(48)]]
        inside = [(x, max(y, ytop(x)), ) for x, y in pts]
        inside = [(x, min(y, ybot(x))) for x, y in inside]; poly(d, P, inside, col)
    clipped_ellipse(ir, irh, IRIS); clipped_ellipse(ir * 0.8, irh * 0.45, IRIS2, 0, irh * 0.45); clipped_ellipse(ir * 0.52, irh * 0.58, PUPIL, 0, -0.5)
    d.ellipse([P(icx - side * 4.5 - 3.8, icy - 8 - 3.8), P(icx - side * 4.5 + 3.8, icy - 8 + 3.8)], fill=(255, 255, 255))
    d.ellipse([P(icx + side * 3.5 - 1.5, icy + 4.5 - 1.5), P(icx + side * 3.5 + 1.5, icy + 4.5 + 1.5)], fill=(255, 255, 255))
    # the upper lash: thick, thicker outward, past the outer corner with a flick
    th = lambda x: 3.6 + 3.0 * max(0.0, side * (x - cx)) / hw
    up = [(x, ytop(x) - th(x) * 0.65) for x in xs]; lo = [(x, ytop(x) + th(x) * 0.35) for x in reversed(xs)]
    poly(d, P, up + lo, INK); ox_ = cx + side * hw; poly(d, P, [(ox_, ytop(ox_) - 3.5), (ox_ + side * 5.5, ytop(ox_) + 3.0), (ox_, ytop(ox_) + 2.0)], INK)
    # the lower lash: a thin stroke on the outer half
    lw = [(cx + side * x, ybot(cx + side * x)) for x in [i * 0.5 for i in range(4, int(hw * 2) - 1)]]
    poly(d, P, lw + [(x, y + 1.4) for x, y in reversed(lw)], INK)
def brow(d, P, ex, ey, side, look):
    """a short thick brow over the eye: level (neutral), raised (smile, surprised), drawn down toward the nose (angry)"""
    lift = {'neutral': 0, 'smile': -2.5, 'angry': 2.0, 'surprised': -8.0, 'shut': 0}[look]; tiltin = {'angry': 10.0, 'surprised': -1.5}.get(look, -1.0)
    x0, x1 = ex - side * 20, ex + side * 23
    y0, y1 = ey - 33 + lift + tiltin, ey - 36 + lift - (1.5 if look != 'angry' else -1.0)
    arch = -2.5 if look == 'surprised' else -1.2
    pts = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + arch * 4 * t * (1 - t)) for t in [i / 12 for i in range(13)]]
    w = lambda t: 6.0 - 2.2 * t
    poly(d, P, [(x, y - w(i / 12) / 2) for i, (x, y) in enumerate(pts)] + [(x, y + w(i / 12) / 2) for i, (x, y) in reversed(list(enumerate(pts)))], BROW)
def mouth(d, P, mx, my, look):
    if look == 'neutral':
        pts = [(mx + x, my + 0.010 * x * x - 0.5) for x in range(-12, 13)]; poly(d, P, [(x, y - 1.5) for x, y in pts] + [(x, y + 1.5) for x, y in reversed(pts)], LIP)
    elif look == 'angry':
        pts = [(mx + x, my - 0.022 * (144 - x * x) + 2.0) for x in range(-12, 13)]; poly(d, P, [(x, y - 1.7) for x, y in pts] + [(x, y + 1.7) for x, y in reversed(pts)], LIP)
    elif look == 'smile':
        top = [(mx + x, my - 6 + 0.008 * x * x) for x in range(-20, 21)]; bot = [(mx + x, my - 6 + 17 * math.sqrt(max(0.0, 1 - (x / 20) ** 2))) for x in range(20, -21, -1)]
        poly(d, P, top + bot, MOUTH); d.ellipse([P(mx - 8, my + 2.5), P(mx + 8, my + 10)], fill=TONGUE)
        poly(d, P, top + [(x, y + 3.2) for x, y in reversed(top)], (250, 248, 244)); d.line([P(*q) for q in top], fill=INK, width=int(1.6 * S))
    elif look == 'surprised':
        d.ellipse([P(mx - 7, my - 9), P(mx + 7, my + 9)], fill=MOUTH, outline=INK, width=int(1.6 * S)); d.ellipse([P(mx - 4.5, my + 2), P(mx + 4.5, my + 7.5)], fill=TONGUE)
    elif look == 'talk':
        d.ellipse([P(mx - 10, my - 5), P(mx + 10, my + 7)], fill=MOUTH, outline=INK, width=int(1.4 * S)); d.ellipse([P(mx - 5.5, my + 1), P(mx + 5.5, my + 6.5)], fill=TONGUE)

def in_blender(parts_by_lod):
    try:
        import bpy
        if not bpy.context.scene: return
        for lod, parts in parts_by_lod.items():
            V, F = [], []
            for P in parts:
                for pts, _, _ in P.T: F.append((len(V), len(V) + 1, len(V) + 2)); V += [tuple(p) for p in pts]
            me = bpy.data.meshes.new('protag_head_' + lod); me.from_pydata([tuple(v) for v in V], [], F); ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob)
    except Exception as e: print('blender scene skipped:', e)

if __name__ == '__main__':
    L = {'world': build(False), 'close': build(True)}; doc = export(L, OUT); atlas(OUT); in_blender(L)
    print('wrote', OUT, 'triangles', doc['budget'], 'length', doc['length'], 'mm')
