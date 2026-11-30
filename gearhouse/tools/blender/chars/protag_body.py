# The protagonist's body (docs/systems/149 §8-4, S2): a late-teen boy about six heads tall (1.70 m to the hair's top),
# slim but not a stick, in the user's picture's clothes (docs/reference/protagonist/user_style_ref.png, the left figure):
# a loose white tee with short sleeves, loose blue jeans with turned-up hems, white sneakers. The clothes are the
# surface; no skin is built under them.
#   - blocking: every piece a loft of cross-section rings (a superellipse each, its front, back and side reaches its own)
#     along the piece's bone: the tee's torso from the hem to the collar (waist, chest, the shoulders' line, the slope of
#     the trapezius, a ribbed collar turned in round the neck), the sleeves over the shoulders' tops, the bare arms with
#     elbows and wrists, mitten hands with a thumb, the jeans' seat and two loose legs with knees, the break folds over
#     the turned-up cuffs, the sneakers (upper, sole, toe cap, laces);
#   - faceted: each ring's points pushed in or out a few mm by a fixed noise and each quad cut along alternating
#     diagonals, so the flat triangles catch the light differently, as the picture's do (the renderer gives every
#     triangle its own normal and five steps of light: the 'facet' kind);
#   - the jeans' darker seams (outside and inside of the legs, the fly, the front pockets' mouths) are thin strips laid
#     just over the cloth;
#   - joints: two rings round each elbow, knee, shoulder and hip, so the pieces bend without folding through;
#   - the skeleton: hips, spine, chest, neck, head; shoulder, upper arm, lower arm, hand a side; upper leg, lower leg,
#     foot a side. Every corner carries two bones and the first one's weight (the blend set by where the corner lies
#     along its piece's bones). Two poses: the A pose it is modelled in, and a relaxed stand (arms down by the sides,
#     elbows a little bent), each a rotation a bone in the parent's frame.
#   python3.13 tools/blender/chars/protag_body.py [out dir]      (default render/char/protag/body)
# Writes char.json (the body package: parts, skeleton, poses, where the head goes; render/char/charpkg.ts) and one file
# a part and level of detail. Runs as plain Python with the bpy module; inside Blender with --scene it also leaves the
# close model with its vertex groups and an armature in the scene.
#
# Modelling space: metres, F forward (the face's way), R the body's right, Z up, the floor at Z 0, the body's middle at
# F 0, R 0. The export turns it onto the cars' axes (render/car/pkg.ts): x back (mm, x = 300 - F), y the body's left,
# z up; each triangle wound so its cross product points out.
import math, json, os, sys
import bpy  # the bpy module brings mathutils with it
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else os.path.join(ROOT, 'render', 'char', 'protag', 'body')
X0 = 300.0                                   # mm: the package's x = X0 - F, so the body's middle sits at its length's middle
LENGTH = 600

# ---------------------------------------------------------------------------------------------------------------------
# The skeleton. Proportions: the chin at 1.417 m (the head package's neck foot 45 mm under it at 1.372), the shoulders'
# line 1.305, the tee's hem 0.935, the crotch 0.80, the knees 0.485, the ankles 0.085 (the picture's figure, scaled to a
# 0.28 m head with its hair: the legs half the height).
# ---------------------------------------------------------------------------------------------------------------------
A_DOWN = math.radians(45)                    # the A pose: the arms 45 degrees under the horizontal, a touch forward
def arm_dir(s): return Vector((0.05, s * math.cos(A_DOWN), -math.sin(A_DOWN))).normalized()
UPPER, FORE = 0.270, 0.245                   # shoulder to elbow, elbow to wrist (m)
def shoulder_at(s): return Vector((0.0, s * 0.165, 1.305))
NECK_FOOT = Vector((-0.008, 0.0, 1.372))
def hip_at(s): return Vector((0.0, s * 0.088, 0.900))
def knee_at(s): return Vector((0.006, s * 0.100, 0.485))
def ankle_at(s): return Vector((-0.010, s * 0.108, 0.085))
BONES = []                                   # (name, parent, joint)
def bone(name, parent, at): BONES.append((name, parent, at)); return len(BONES) - 1
HIPS = bone('hips', None, Vector((0, 0, 0.93))); SPINE = bone('spine', 'hips', Vector((0, 0, 1.04))); CHEST = bone('chest', 'spine', Vector((0, 0, 1.18)))
NECK = bone('neck', 'chest', Vector((-0.008, 0, 1.36))); HEAD = bone('head', 'neck', Vector((-0.008, 0, 1.43)))
SIDE = {}
for s, tag in ((1, 'R'), (-1, 'L')):
    S = shoulder_at(s); d = arm_dir(s)
    SIDE[s] = dict(shoulder=bone('shoulder.' + tag, 'chest', Vector((0, s * 0.05, 1.33))), upper=bone('upperarm.' + tag, 'shoulder.' + tag, S),
                   lower=bone('lowerarm.' + tag, 'upperarm.' + tag, S + d * UPPER), hand=bone('hand.' + tag, 'lowerarm.' + tag, S + d * (UPPER + FORE)),
                   thigh=bone('upperleg.' + tag, 'hips', hip_at(s)), shin=bone('lowerleg.' + tag, 'upperleg.' + tag, knee_at(s)), foot=bone('foot.' + tag, 'lowerleg.' + tag, ankle_at(s)))
def clamp01(x): return max(0.0, min(1.0, x))
def blend(a, b, t):
    """two bones and the first one's weight: t 0 all a, 1 all b"""
    t = clamp01(t); return (a, b, 1.0 - t)

# ---------------------------------------------------------------------------------------------------------------------
# Building: triangles of corners, each corner a point and its bones.
# ---------------------------------------------------------------------------------------------------------------------
class V:
    __slots__ = ('p', 'w')
    def __init__(s, p, w): s.p, s.w = p, w
class Part:
    def __init__(s, name, mat): s.name, s.mat, s.T = name, mat, []
    def tri(s, a, b, c, inside):
        n = (b.p - a.p).cross(c.p - a.p)
        if n.length < 1e-12: return
        if n.dot((a.p + b.p + c.p) / 3 - inside) < 0: b, c = c, b
        s.T.append((a, b, c))
def noise(p, k):
    """a fixed pseudo-random number in -1..1 for a point (the facets' push)"""
    h = math.sin(p.x * 127.1 * k + p.y * 311.7 + p.z * 74.7) * 43758.5453; return (h - math.floor(h)) * 2 - 1
def ring(c, t, a, half, front, back, e, n, push=0.0, rot=0.0, wfn=None, wobble=None):
    """a section's ring round c in the plane across t: `a` the way its front reaches (`front`; `back` the other way),
    the side reach `half`; a superellipse of exponent e; n points; each point pushed out by up to `push` (m) by the
    fixed noise; wobble(phi) an extra push (the folds); wfn(point) its bones"""
    t = t.normalized(); a = (a - t * a.dot(t)).normalized(); b = t.cross(a).normalized(); pts = []
    for k in range(n):
        ph = 2 * math.pi * (k + 0.5) / n + rot; cs, sn = math.cos(ph), math.sin(ph)
        x = math.copysign(abs(cs) ** (2 / e), cs) * (front if cs >= 0 else back); y = math.copysign(abs(sn) ** (2 / e), sn) * half
        p = c + a * x + b * y; out = (p - c).normalized() if (p - c).length > 1e-9 else a
        p = p + out * (push * noise(p, 1.0) + (wobble(ph) if wobble else 0.0))
        pts.append(V(p, wfn(p) if wfn else (0, 0, 1.0)))
    return pts
def loft(part, rings, centres, cap0=False, cap1=False, tips=(None, None)):
    """join rings (the same count each) with quads cut along alternating diagonals; close the ends with a fan to a tip"""
    n = len(rings[0])
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]; inside = (centres[i] + centres[i + 1]) / 2
        for k in range(n):
            k2 = (k + 1) % n
            if (i + k) % 2: part.tri(A[k], A[k2], B[k2], inside); part.tri(A[k], B[k2], B[k], inside)
            else: part.tri(A[k], A[k2], B[k], inside); part.tri(A[k2], B[k2], B[k], inside)
    for cap, R, c, nb, tip in ((cap0, rings[0], centres[0], centres[1], tips[0]), (cap1, rings[-1], centres[-1], centres[-2], tips[1])):
        if not cap: continue
        tv = tip if tip is not None else V(c.copy(), R[0].w)
        inside = nb
        for k in range(n): part.tri(R[k], R[(k + 1) % n], tv, inside)
def strip(part, pts, nrm, width, lift, wfn):
    """a thin strip (a seam) along pts, lying on the surface whose outward normal at each point nrm gives, lifted off it"""
    L, Rr = [], []
    for i, p in enumerate(pts):
        tg = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); n = nrm(p); sd = tg.cross(n).normalized() * width / 2; q = p + n * lift
        L.append(V(q - sd, wfn(q))); Rr.append(V(q + sd, wfn(q)))
    for i in range(len(pts) - 1):
        inside = (pts[i] + pts[i + 1]) / 2 - nrm(pts[i]) * 0.05
        part.tri(L[i], Rr[i], Rr[i + 1], inside); part.tri(L[i], Rr[i + 1], L[i + 1], inside)

# ---------------------------------------------------------------------------------------------------------------------
# The pieces. Each table row a ring; 'w' marks the rings the world model keeps.
# ---------------------------------------------------------------------------------------------------------------------
UP, FWD = Vector((0, 0, 1)), Vector((1, 0, 0))
def torso_w(p):
    """the tee's torso: hips and spine low, spine to chest up the ribs, the shoulders' tops to the shoulder bones"""
    z = p.z
    if z < 1.00: w = blend(HIPS, SPINE, (z - 0.93) / 0.10)
    elif z < 1.10: w = (SPINE, SPINE, 1.0)
    else: w = blend(SPINE, CHEST, (z - 1.10) / 0.12)
    r = abs(p.y)
    if z > 1.20 and r > 0.105:
        sh = SIDE[1 if p.y > 0 else -1]['shoulder']; w = blend(CHEST, sh, (r - 0.105) / 0.07 * clamp01((z - 1.20) / 0.06))
    return w
# (Z, side half width, front, back, centre F, world) up the tee, from its hem's inner lip to the collar's inner wall
TORSO = [(0.925, 0.138, 0.092, 0.086, 0.000, 1), (0.935, 0.153, 0.105, 0.098, 0.000, 1), (0.975, 0.150, 0.102, 0.095, 0.000, 0),
         (1.040, 0.143, 0.097, 0.090, 0.000, 1), (1.110, 0.148, 0.103, 0.092, 0.002, 0), (1.190, 0.158, 0.113, 0.097, 0.004, 1),
         (1.255, 0.166, 0.109, 0.100, 0.002, 0), (1.305, 0.168, 0.094, 0.094, 0.000, 1), (1.335, 0.148, 0.078, 0.084, -0.004, 0),
         (1.355, 0.104, 0.066, 0.072, -0.006, 1), (1.372, 0.066, 0.060, 0.063, -0.008, 0), (1.384, 0.058, 0.054, 0.058, -0.008, 1),
         (1.356, 0.046, 0.045, 0.049, -0.008, 1)]
def torso(part, close):
    rows = [r for r in TORSO if close or r[5]]; n = 16 if close else 8; R, C = [], []
    for z, w, f, b, fc, _ in rows:
        c = Vector((fc, 0, z)); push = 0.0 if z > 1.36 or z < 0.93 else 0.0065
        R.append(ring(c, UP, FWD, w, f, b, 2.6, n, push, wfn=torso_w)); C.append(c)
    loft(part, R, [c - Vector((0, 0, 0.0)) for c in C])

def sleeve(part, s, close):
    """the short sleeve: from inside the torso over the shoulder's top to a loose hem with a turned edge"""
    S, d, B = shoulder_at(s), arm_dir(s), SIDE[s]
    wfn = lambda p: blend(B['shoulder'], B['upper'], ((p - S).dot(d) + 0.01) / 0.08)
    rows = [(-0.065, 0.056, 0.066, 0.062, 1), (-0.030, 0.064, 0.070, 0.066, 0), (0.010, 0.068, 0.072, 0.070, 1), (0.060, 0.065, 0.068, 0.066, 0),
            (0.118, 0.063, 0.066, 0.064, 1), (0.142, 0.066, 0.068, 0.066, 1), (0.128, 0.050, 0.052, 0.050, 1)]
    n = 10 if close else 6; R, C = [], []
    for t, w, f, b, wl in rows:
        if not (close or wl): continue
        c = S + d * t; R.append(ring(c, d, FWD, w, f, b, 2.3, n, 0.004 if 0 <= t < 0.13 else 0.0, wfn=wfn)); C.append(c)
    loft(part, R, C, cap0=True)

def arm(part, s, close):
    """the bare arm in the sleeve's hem down to the wrist: biceps, the elbow's two rings, the forearm's swell, a flat wrist"""
    S, d, B = shoulder_at(s), arm_dir(s), SIDE[s]
    def wfn(p):
        t = (p - S).dot(d)
        if t < UPPER - 0.03: return (B['upper'], B['upper'], 1.0)
        if t < UPPER + 0.03: return blend(B['upper'], B['lower'], (t - UPPER + 0.03) / 0.06)
        if t < UPPER + FORE - 0.025: return (B['lower'], B['lower'], 1.0)
        return blend(B['lower'], B['hand'], (t - UPPER - FORE + 0.025) / 0.03)
    rows = [(0.080, 0.046, 0.048, 0.048, 1), (0.160, 0.044, 0.049, 0.046, 0), (0.240, 0.038, 0.040, 0.039, 1), (0.270, 0.037, 0.037, 0.041, 0),
            (0.300, 0.039, 0.040, 0.041, 1), (0.350, 0.044, 0.040, 0.038, 0), (0.430, 0.035, 0.032, 0.031, 1), (0.505, 0.031, 0.023, 0.023, 0), (0.520, 0.031, 0.023, 0.023, 1)]
    n = 8 if close else 5; R, C = [], []
    for t, w, f, b, wl in rows:
        if not (close or wl): continue
        c = S + d * t; R.append(ring(c, d, FWD, w, f, b, 2.2, n, 0.0012, wfn=wfn)); C.append(c)
    loft(part, R, C)

def hand(part, s, close):
    """a mitten hand, a little big (as the picture draws them): the palm toward the body, the fingers in one block
    curling a little toward the palm, the thumb forward"""
    S, d, B = shoulder_at(s), arm_dir(s), SIDE[s]; Wr = S + d * (UPPER + FORE)
    palm = Vector((0, -s * math.sin(A_DOWN), -math.cos(A_DOWN))).normalized()     # the palm's way: toward the body, down
    fw = (FWD - d * FWD.dot(d)).normalized()                                          # the thumb's edge
    wfn = lambda p: (B['hand'], B['hand'], 1.0)
    rows = [(0.000, 0.030, 0.020, 0.000, 1), (0.030, 0.040, 0.020, 0.000, 0), (0.080, 0.046, 0.019, 0.000, 1), (0.098, 0.046, 0.018, 0.002, 0),
            (0.125, 0.044, 0.016, 0.006, 1), (0.152, 0.040, 0.014, 0.012, 0), (0.175, 0.031, 0.011, 0.019, 1)]
    n = 8 if close else 5; R, C = [], []
    for t, a, th, curl, wl in rows:
        if not (close or wl): continue
        c = Wr + d * t + palm * curl; R.append(ring(c, d, fw, th, a, a, 2.4, n, 0.0, rot=math.pi / n * 0, wfn=wfn)); C.append(c)
    tip = V(Wr + d * 0.190 + palm * 0.024, (B['hand'], B['hand'], 1.0))
    loft(part, R, C, cap1=True, tips=(None, tip))
    # the thumb: from the palm's front edge, forward, along and in toward the palm
    td = (d * 0.55 + fw * 0.65 + palm * 0.35).normalized(); base = Wr + d * 0.035 + fw * 0.026 + palm * 0.004
    m = 6 if close else 4; TR, TC = [], []
    for t, r in ((0.0, 0.015), (0.035, 0.013), (0.062, 0.010)) if close else ((0.0, 0.015), (0.06, 0.010)):
        c = base + td * t; TR.append(ring(c, td, palm, r, r * 0.85, r * 0.85, 2.2, m, wfn=wfn)); TC.append(c)
    loft(part, TR, TC, cap1=True, tips=(None, V(base + td * 0.078, (B['hand'], B['hand'], 1.0))))

def pelvis(part, close):
    """the jeans' seat: from under the tee down to the crotch, closed under"""
    def wfn(p):
        r = abs(p.y)
        if p.z < 0.88 and r > 0.03: return blend(HIPS, SIDE[1 if p.y > 0 else -1]['thigh'], (0.88 - p.z) / 0.08 * 0.6)
        return (HIPS, HIPS, 1.0)
    rows = [(1.000, 0.126, 0.084, 0.080, 1), (0.965, 0.136, 0.090, 0.086, 0), (0.900, 0.156, 0.101, 0.101, 1), (0.840, 0.150, 0.090, 0.104, 0), (0.800, 0.105, 0.060, 0.080, 1)]
    n = 16 if close else 8; R, C = [], []
    for z, w, f, b, wl in rows:
        if not (close or wl): continue
        c = Vector((0.0, 0, z)); R.append(ring(c, UP, FWD, w, f, b, 2.4, n, 0.004, wfn=wfn)); C.append(c)
    loft(part, R, C, cap1=True, tips=(None, V(Vector((0.0, 0, 0.785)), (HIPS, HIPS, 1.0))))

def leg_centre(s, z):
    """the leg's middle line at height z: hip to knee to ankle"""
    H, K, A = hip_at(s), knee_at(s), ankle_at(s)
    if z >= K.z: return K.lerp(H, (z - K.z) / (H.z - K.z))
    return A.lerp(K, (z - A.z) / (K.z - A.z))
def leg_w(s):
    B = SIDE[s]
    def wfn(p):
        z = p.z
        if z > 0.82: return blend(HIPS, B['thigh'], (0.93 - z) / 0.11)
        if z > 0.52: return (B['thigh'], B['thigh'], 1.0)
        if z > 0.45: return blend(B['thigh'], B['shin'], (0.52 - z) / 0.07)
        if z > 0.14: return (B['shin'], B['shin'], 1.0)
        return blend(B['shin'], B['foot'], (0.14 - z) / 0.04 * 0.5)
    return wfn
# (Z, side half width, front, back, extra push for the folds (m), world) down a jeans leg: loose all the way, a knee, the
# break's folds stacking over the cuff, the cuff turned up (a band standing proud) and its inner lip
LEG = [(0.910, 0.080, 0.083, 0.088, 0.000, 1), (0.800, 0.081, 0.080, 0.086, 0.000, 0), (0.700, 0.078, 0.077, 0.081, 0.000, 1), (0.600, 0.075, 0.075, 0.077, 0.000, 0),
       (0.530, 0.073, 0.075, 0.073, 0.000, 1), (0.485, 0.072, 0.077, 0.070, 0.004, 0), (0.440, 0.073, 0.073, 0.072, 0.000, 1), (0.360, 0.075, 0.072, 0.074, 0.000, 0),
       (0.300, 0.077, 0.074, 0.076, 0.000, 1), (0.262, 0.080, 0.077, 0.078, 0.007, 0), (0.228, 0.077, 0.075, 0.076, 0.000, 0),
       (0.216, 0.077, 0.075, 0.076, 0.000, 1), (0.212, 0.087, 0.085, 0.086, 0.000, 1), (0.172, 0.089, 0.087, 0.088, 0.000, 0), (0.128, 0.089, 0.087, 0.088, 0.000, 1),
       (0.124, 0.072, 0.070, 0.071, 0.000, 1), (0.170, 0.066, 0.064, 0.065, 0.000, 1)]
def leg(part, s, close):
    n = 14 if close else 7; R, C = [], []
    for z, w, f, b, fold, wl in LEG:
        if not (close or wl): continue
        c = leg_centre(s, z); cuff = z < 0.215
        wob = (lambda ph, a=fold: a * math.cos(3 * ph + 1.3 * z * 40)) if fold else None
        R.append(ring(c, UP, FWD, w, f, b, 2.3, n, 0.0 if cuff else 0.0085, rot=0.0, wfn=leg_w(s), wobble=wob)); C.append(c)
    loft(part, R, C)
def seams(part, s, close):
    """the jeans' darker stitching: down the outside and the inside of each leg to the cuff, and (once) the fly and the
    front pockets' mouths under the tee's hem"""
    wfn = leg_w(s); step = 0.04 if close else 0.12; zs = [0.90 - i * step for i in range(int((0.90 - 0.22) / step) + 1)] + [0.218]
    for way in (1, -1):
        pts, nrm = [], {}
        for z in zs:
            c = leg_centre(s, z); w = 0.081 if z > 0.6 else 0.077; pts.append(c + Vector((0, s * way * w, 0)))
        strip(part, pts, lambda p, way=way: Vector((0, s * way, 0)), 0.008, 0.0045, wfn)
def front_seams(part, close):
    wfn = lambda p: (HIPS, HIPS, 1.0)
    fly = [Vector((0.110 - 0.010 * i / 3, 0.012, 0.930 - 0.03 * i)) for i in range(4)] + [Vector((0.100, 0.0, 0.832))]
    strip(part, fly, lambda p: Vector((1, 0, -0.1)).normalized(), 0.005, 0.004, wfn)
    for s in (1, -1):    # each front pocket's mouth: a curve from under the hem out to the hip's side
        pk = [Vector((0.090 - 0.03 * t * t, s * (0.085 + 0.065 * t), 0.930 - 0.055 * math.sin(t * math.pi / 2))) for t in [i / 4 for i in range(5)]]
        strip(part, pk, lambda p: Vector((p.x * 6, p.y * 4, 0)).normalized(), 0.005, 0.004, wfn)

def shoe(parts, s, close):
    """the sneaker: the upper (heel, a padded collar under the cuff, the tongue, the vamp), the rubber sole round it,
    the toe cap over the front, the laces across the top; the toe out a little"""
    upper, sole, lace = parts; A = ankle_at(s); B = SIDE[s]; wfn = lambda p: (B['foot'], B['foot'], 1.0) if p.z < 0.10 else blend(B['foot'], B['shin'], 0.4)
    yaw = math.radians(7) * s; fw = Vector((math.cos(yaw), math.sin(yaw), 0)); sd = Vector((-math.sin(yaw), math.cos(yaw), 0)); O = Vector((A.x - 0.02, A.y, 0))
    def secs(rows, zb, e_top, n, push, part, cap_tips=True, grow=0.0):
        R, C = [], []
        for f, w, zt, wl in rows:
            if not (close or wl): continue
            c0 = O + fw * f; zc, hh = (zb + zt) / 2, (zt - zb) / 2; pts = []
            for k in range(n):
                ph = 2 * math.pi * (k + 0.5) / n; cs, sn = math.cos(ph), math.sin(ph); e = e_top if sn > 0 else 8.0
                y = math.copysign(abs(cs) ** (2 / e), cs) * (w + grow); z = zc + math.copysign(abs(sn) ** (2 / e), sn) * (hh + grow * 0.3)
                p = c0 + sd * y + Vector((0, 0, z)); p = p + (p - (c0 + Vector((0, 0, zc)))).normalized() * push * noise(p, 2.0); pts.append(V(p, wfn(p)))
            R.append(pts); C.append(c0 + Vector((0, 0, zc)))
        f0, f1 = rows[0][0], rows[-1][0]
        loft(part, R, C, cap0=True, cap1=True, tips=(V(O + fw * (f0 - 0.012) + Vector((0, 0, (zb + rows[0][2]) / 2)), wfn(A)), V(O + fw * (f1 + 0.010) + Vector((0, 0, zb + (rows[-1][2] - zb) * 0.45)), wfn(A))))
    # (F along the foot, half width, top Z, world)
    UPR = [(-0.080, 0.042, 0.098, 1), (-0.068, 0.050, 0.118, 0), (-0.040, 0.054, 0.130, 1), (0.000, 0.056, 0.130, 0), (0.035, 0.057, 0.112, 1),
           (0.075, 0.058, 0.092, 0), (0.115, 0.057, 0.074, 1), (0.152, 0.054, 0.060, 0), (0.182, 0.047, 0.052, 1), (0.202, 0.036, 0.044, 0), (0.212, 0.024, 0.038, 1)]
    n = 12 if close else 6
    secs(UPR, 0.022, 2.4, n, 0.002, upper)
    SOLE = [(-0.086, 0.046, 0.030, 1), (-0.060, 0.057, 0.030, 0), (0.000, 0.060, 0.030, 1), (0.090, 0.062, 0.030, 0), (0.160, 0.058, 0.030, 1), (0.200, 0.044, 0.030, 0), (0.218, 0.028, 0.030, 1)]
    secs(SOLE, 0.000, 8.0, n, 0.0, sole)
    TOE = [(0.140, 0.057, 0.050, 1), (0.175, 0.050, 0.048, 0), (0.200, 0.040, 0.044, 1), (0.214, 0.027, 0.040, 1)]
    secs(TOE, 0.024, 2.4, n, 0.0, sole, grow=0.003)
    # the laces: four bars across the top, lifted a little over it
    if close:
        for f in (0.030, 0.052, 0.074, 0.096):
            zt = 0.130 + (f - 0.0) * (0.074 - 0.112) / 0.115 - 0.010 if f > 0.035 else 0.115
            zt = {0.030: 0.115, 0.052: 0.104, 0.074: 0.094, 0.096: 0.084}[f]
            c = O + fw * f + Vector((0, 0, zt + 0.004)); a = sd * 0.024; b = fw * 0.006; up = Vector((0, 0, -0.03))
            q = [V(c - a - b, wfn(c)), V(c + a - b, wfn(c)), V(c + a + b, wfn(c)), V(c - a + b, wfn(c))]; lace.tri(q[0], q[1], q[2], c + up); lace.tri(q[0], q[2], q[3], c + up)

def build(close):
    shirt, skin, jeans, seam = Part('shirt', 'shirt'), Part('arms', 'skin'), Part('jeans', 'jeans'), Part('seams', 'seam')
    upper, sole, lace = Part('shoes', 'shoe'), Part('soles', 'sole'), Part('laces', 'lace')
    torso(shirt, close)
    for s in (1, -1):
        sleeve(shirt, s, close); arm(skin, s, close); hand(skin, s, close); leg(jeans, s, close); seams(seam, s, close); shoe((upper, sole, lace), s, close)
    pelvis(jeans, close); front_seams(seam, close)
    return [p for p in (shirt, skin, jeans, seam, upper, sole, lace) if p.T]

# ---------------------------------------------------------------------------------------------------------------------
# The poses: a rotation a bone in its parent's frame (the rest frames all line up with the model's axes). The relaxed
# stand: the upper arms down by the sides (a little out and forward), the elbows bent a little forward.
# ---------------------------------------------------------------------------------------------------------------------
def rot_to(a, b): return a.normalized().rotation_difference(b.normalized()).to_matrix()
def poses():
    P = {'apose': {}, 'stand': {}}
    st = P['stand']
    for s, tag in ((1, 'R'), (-1, 'L')):
        d = arm_dir(s); up_t = Vector((0.06, s * 0.20, -0.978)); r_up = rot_to(d, up_t)
        fore_t = Vector((0.24, s * 0.12, -0.96)); r_lo = r_up.inverted() @ rot_to(r_up @ d, fore_t) @ r_up
        st['upperarm.' + tag] = r_up; st['lowerarm.' + tag] = r_lo
        st['shoulder.' + tag] = Matrix.Identity(3)
        st['hand.' + tag] = Matrix.Rotation(-s * math.radians(8), 3, d)       # the hand turned a little toward the thigh
    st['head'] = Matrix.Rotation(math.radians(3), 3, Vector((0, 1, 0)))      # chin a touch down
    return P

# ---------------------------------------------------------------------------------------------------------------------
def g(p): return [round(X0 - p.x * 1000, 2), round(-p.y * 1000, 2), round(p.z * 1000, 2)]
C = Matrix(((-1, 0, 0), (0, -1, 0), (0, 0, 1)))
def export(L, out):
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.json'): os.remove(os.path.join(out, f))
    names = [b[0] for b in BONES]
    sk = {'bones': [{'name': n, 'parent': names.index(p) if p else -1, 'head': g(at)} for n, p, at in BONES], 'poses': {}}
    for name, R in poses().items():
        sk['poses'][name] = {b: [[round(v, 5) for v in row] for row in (C @ m @ C)] for b, m in R.items()}
    doc = {'version': 1, 'char': 'protag_body', 'units': 'mm', 'axes': "x back from the front, y to the left, z up (the cars' axes)", 'length': LENGTH,
           'parts': [], 'close': {'parts': []}, 'skeleton': sk, 'head': {'pkg': '../head/char.json', 'bone': 'head', 'neckFoot': g(NECK_FOOT)}, 'budget': {}}
    for lod, parts in L.items():
        rows = doc['parts'] if lod == 'world' else doc['close']['parts']; n = 0
        for P in parts:
            pos, bones, w = [], [], []
            for tri in P.T:
                for v in tri: pos += g(v.p); bones += [v.w[0], v.w[1]]; w.append(round(v.w[2], 3))
            fn = '%s_%s.json' % (lod, P.name)
            json.dump({'positions': pos, 'indices': list(range(len(pos) // 3)), 'bones': bones, 'w': w}, open(os.path.join(out, fn), 'w'), separators=(',', ':'))
            rows.append({'name': P.name, 'file': fn, 'mat': P.mat, 'tris': len(P.T)}); n += len(P.T)
        doc['budget'][lod] = n
    json.dump(doc, open(os.path.join(out, 'char.json'), 'w'), indent=1); return doc

def in_blender(parts):
    """the close model with a vertex group a bone, and the armature, left in the scene"""
    try:
        if not bpy.context.scene: return
        V_, F_, W_ = [], [], []
        for P in parts:
            for tri in P.T: F_.append((len(V_), len(V_) + 1, len(V_) + 2)); V_ += [tuple(v.p) for v in tri]; W_ += [v.w for v in tri]
        me = bpy.data.meshes.new('protag_body'); me.from_pydata(V_, [], F_); ob = bpy.data.objects.new('protag_body', me); bpy.context.scene.collection.objects.link(ob)
        groups = [ob.vertex_groups.new(name=b[0]) for b in BONES]
        for i, (b0, b1, w0) in enumerate(W_):
            groups[b0].add([i], w0, 'ADD')
            if b1 != b0: groups[b1].add([i], 1 - w0, 'ADD')
        arm_d = bpy.data.armatures.new('protag_rig'); rig = bpy.data.objects.new('protag_rig', arm_d); bpy.context.scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); eb = {}
        for n, p, at in BONES:
            b = arm_d.edit_bones.new(n); b.head = at; b.tail = at + Vector((0, 0, 0.05)); eb[n] = b
            if p: b.parent = eb[p]
        bpy.ops.object.mode_set(mode='OBJECT'); mod = ob.modifiers.new('rig', 'ARMATURE'); mod.object = rig
    except Exception as e: print('blender scene skipped:', e)

if __name__ == '__main__':
    L = {'world': build(False), 'close': build(True)}; doc = export(L, OUT)
    if '--scene' in sys.argv: in_blender(L['close'])
    print('wrote', OUT, 'triangles', doc['budget'], {k: [(p['name'], p['tris']) for p in (doc['parts'] if k == 'world' else doc['close']['parts'])] for k in ('world', 'close')})
