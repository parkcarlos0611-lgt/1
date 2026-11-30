# The N33 as a low-poly block (docs/decisions.md 2026-11-30 "FR Legends식 가벼운 제작", docs/systems/139 §2 pkg2):
# a quad cage laid over the orthographic plates (docs/reference/bnr33/plates), big flat panels, creases on the real
# lines, panels cut along the cage's own edge loops (gap + return flange), openings as inset loops. No booleans.
# Heights are read off the side plate; the face layout off the front plate (its heights raised 48 mm to agree with
# the side plate); widths off the plan and docs/drawings/n33/dims.json.
# Numbers are the car's (mm: x back from the nose, y to the car's LEFT, z up); Blender holds X = x, Y = -y, Z = z.
#   python tools/blender/cars/n33_block.py [--sheet] [--export]
import bpy, bmesh, math, json, os, sys
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
from scipy.interpolate import PchipInterpolator
from carlib import body as CB
import n33_atlas as AT

SLOTS = ['paint', 'glass', 'rubber', 'chrome', 'lamp', 'dark', 'painted', 'lens']          # painted: white under the car's picture, which gives its colour; lens: a lamp's clear cover
CB.MATERIALS += [m for m in SLOTS if m not in CB.MATERIALS]
GAP = 2.0            # each panel edge pulled back by this: a 4 mm gap
B = lambda p: Vector((p[0], -p[1], p[2]))          # the car's numbers -> Blender

# ------------------------------------------------------------------------------------------------ a part being built
class Part:
    def __init__(s, name, mirror=True, hinge=None):
        s.name = name; s.mirror = mirror; s.hinge = hinge; s.bm = bmesh.new(); s.L = CB.mat_layer(s.bm); s.keys = {}
    def v(s, p):
        k = (round(p[0] * 10), round(p[1] * 10), round(p[2] * 10)); w = s.keys.get(k)
        if w is None or not w.is_valid: w = s.bm.verts.new(B(p)); s.keys[k] = w
        return w
    def face(s, pts, mat='paint', hint='out'):
        """a face through the points (the car's numbers), looking along `hint` (a direction, or 'out': away from the car's long axis)"""
        vs = []
        for p in pts:
            w = s.v(p)
            if w not in vs: vs.append(w)
        if len(vs) < 3: return None
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.normal_update(); c = f.calc_center_median()
        h = Vector((0, c.y, c.z - 560)) if hint == 'out' else B(hint)
        if f.normal.dot(h) < 0: f.normal_flip()
        f[s.L] = mat.encode(); f.smooth = True; return f
    def grid(s, G, mat='paint', hint='out', skip=None):
        for i in range(len(G) - 1):
            for j in range(len(G[0]) - 1):
                if skip and skip(i, j): continue
                m = mat(i, j) if callable(mat) else mat
                if m: s.face([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], m, hint(i, j) if callable(hint) else hint)
    def recess(s, G, i0, i1, j0, j1, depth, d, floor='dark', wall='dark', inset=0.12):
        """the block of cells [i0, i1) x [j0, j1) of a grid sunk as one pocket: its rim loop kept, walls going in by
        `depth` along `d`, the floor a little smaller (an inset + extrude, as on a modelled bumper)"""
        pts = [G[i][j] for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]; c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        F = lambda p: tuple((p[k] + (c[k] - p[k]) * inset + d[k] * depth) if not (k == 1 and abs(p[1]) < 0.01) else 0.0 for k in range(3))          # a pocket across the centre line stays open to its other half
        for i in range(i0, i1):
            for j in range(j0, j1): s.face([F(G[i][j]), F(G[i + 1][j]), F(G[i + 1][j + 1]), F(G[i][j + 1])], floor, tuple(-x for x in d))
        ring = [(i, j0) for i in range(i0, i1)] + [(i1, j) for j in range(j0, j1)] + [(i, j1) for i in range(i1, i0, -1)] + [(i0, j) for j in range(j1, j0, -1)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            pa, pb = G[a[0]][a[1]], G[b[0]][b[1]]; m = [(pa[k] + pb[k]) / 2 for k in range(3)]
            if abs(pa[1]) < 0.01 and abs(pb[1]) < 0.01: continue
            s.face([pa, pb, F(pb), F(pa)], wall, tuple(c[k] - m[k] for k in range(3)))
    def pocket(s, G, i0, i1, j0, j1, steps, d, floor='dark', hint=None):
        """the block of cells [i0, i1) x [j0, j1) of a grid as a stepped pocket (or a raised pad): each step (depth along d,
        inset toward the block's middle, its wall's material) is one more loop inside the last; the floor closes it.
        A negative depth stands proud. Points on the centre line stay on it (the pocket runs into its mirror image)."""
        H = {(i, j): G[i][j] for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)}
        ring = [(i, j0) for i in range(i0, i1)] + [(i1, j) for j in range(j0, j1)] + [(i, j1) for i in range(i1, i0, -1)] + [(i0, j) for j in range(j1, j0, -1)]
        for depth, inset, wall in steps:
            pts = list(H.values()); c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
            N = {q: tuple((p[k] + (c[k] - p[k]) * inset + d[k] * depth) if not (k == 1 and abs(p[1]) < 0.01) else 0.0 for k in range(3)) for q, p in H.items()}
            for a, b in zip(ring, ring[1:] + ring[:1]):
                pa, pb = H[a], H[b]; m = [(pa[k] + pb[k]) / 2 for k in range(3)]
                if abs(pa[1]) < 0.01 and abs(pb[1]) < 0.01: continue
                h = tuple(c[k] - m[k] for k in range(3)) if depth > 0 else tuple(-x for x in d) if depth == 0 else tuple(m[k] - c[k] for k in range(3))
                s.face([pa, pb, N[b], N[a]], wall, h)
            H = N
        for i in range(i0, i1):
            for j in range(j0, j1): s.face([H[(i, j)], H[(i + 1, j)], H[(i + 1, j + 1)], H[(i, j + 1)]], floor, hint or tuple(-x for x in d))
        return H
    def bkeys(s):
        """the open edges by where they are"""
        k = lambda v: (round(v.co.x * 10), round(v.co.y * 10), round(v.co.z * 10))
        return {frozenset((k(e.verts[0]), k(e.verts[1]))): e for e in s.bm.edges if len(e.link_faces) == 1}

def pl(pts):
    xs = [p[0] for p in pts]; f = PchipInterpolator(xs, [p[1] for p in pts])
    return lambda x: float(f(min(max(x, xs[0]), xs[-1])))
def row(pts): return pl([(p[0], p[1]) for p in pts]), pl([(p[0], p[2]) for p in pts])
def lerp(a, b, t): return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))

# ------------------------------------------------------------------------------------------------ the cage's lines
# rows run along the car: 0 centre line, 1 bonnet bulge line / roof, 2 inner loop (rear screen's side edge),
# 3 bonnet shut line / windscreen side / roof rail / C-pillar line / boot shut line, 4 wing crest / side glass top,
# 5 belt line, 6 shoulder roll, 7 waist crease (widest), 8 bumper seam level (arch corners), 9 rear bumper side seam,
# 10 lower character line, 11 door bottom, 12 skirt bottom, 13 turned under
Z0 = pl([(123, 755), (245, 811), (331, 841), (436, 869), (540, 888), (694, 910), (948, 953), (1142, 969), (1287, 981), (1420, 985), (2075, 1313), (2140, 1332), (2200, 1343), (2270, 1351), (2400, 1359),
         (2500, 1361), (2650, 1362), (2790, 1360), (2950, 1351), (3100, 1335), (3222, 1318), (3400, 1255), (3670, 1151), (3950, 1052), (4034, 1026), (4100, 1016), (4250, 1012), (4405, 1002), (4450, 962)])
Y1 = pl([(123, 340), (250, 342), (600, 384), (950, 415), (1250, 434), (1320, 436), (1432, 420), (2080, 330), (2500, 320), (3232, 320), (4025, 300), (4450, 330)])
Y2 = pl([(205, 520), (600, 560), (1250, 590), (1400, 590), (1480, 560), (2060, 440), (2500, 430), (3100, 440), (3270, 484), (3550, 560), (3800, 575), (3990, 480), (4100, 450), (4450, 450)])
# the windscreen's side edge, the roof rail and the rear screen's side edge, and the side glass's upper edge (the outer edge of
# its black frame) and the belt line (where the paint ends under the belt moulding): measured on the side plate, every 50 mm
R3 = row([(290, 658, 748), (600, 695, 826), (950, 714, 897), (1250, 714, 929), (1542, 693, 952), (1620, 662, 960), (1800, 607, 1078), (1950, 561, 1177), (2060, 528, 1250), (2100, 519, 1279),
          (2160, 517, 1305), (2200, 516, 1317), (2280, 513, 1332), (2500, 508, 1349), (2790, 507, 1347), (2955, 511, 1333), (3100, 517, 1310), (3215, 533, 1292), (3300, 548, 1252),
          (3400, 575, 1205), (3500, 597, 1158), (3600, 614, 1112), (3700, 628, 1068), (3800, 637, 1042), (3950, 643, 1032), (4250, 618, 1008), (4405, 606, 1000), (4450, 606, 958)])
TAILROW = [(3441, 735, 963), (3670, 732, 961), (3950, 716, 958), (4250, 668, 949), (4440, 655, 935)]
R5 = row([(400, 815, 722), (600, 750, 808), (950, 767, 880), (1250, 766, 912), (1601, 746, 936), (1689, 741, 936), (2200, 741, 939), (2500, 741, 945), (2860, 740, 953), (3200, 738, 959)] + TAILROW)
_R4F = row([(330, 775, 750), (600, 733, 814), (950, 752, 885), (1250, 752, 917), (1601, 745, 940), (1680, 740, 940)])
_R4Z = pl([(1680, 940), (1750, 993), (1870, 1080), (2050, 1208), (2125, 1253), (2200, 1283), (2250, 1296), (2300, 1301), (2400, 1308), (2500, 1312), (2600, 1313), (2700, 1310), (2792, 1304),
           (2850, 1297), (2900, 1289), (2960, 1277), (3000, 1265), (3050, 1247), (3110, 1219), (3150, 1198), (3200, 1168), (3250, 1135), (3300, 1098), (3360, 1054), (3400, 1021), (3441, 963)])
_LEAN = pl([(1680, 0.52), (2200, 0.52), (2500, 0.56), (2790, 0.60), (3100, 0.60), (3441, 0.62)])          # the side glass's lean: mm inward a mm of height (plan)
# behind the quarter glass row 4 runs on as the rear wing's shoulder line: level from the glass's rear corner to the tail, on the
# C-pillar's leaning face while that face lasts, then standing a little out of the chord from the boot's shut line to the belt
# so the wing's top is a flat deck rolling over into the side (convex), not one chamfer with a groove at the belt
_R4T = pl([(3428, 995), (3600, 1000), (3800, 1000), (3950, 997), (4250, 975), (4405, 966)]); _R4B = pl([(3520, 0), (3700, 0), (3950, 10), (4405, 7)])
def _r4t(x): z3, z5 = R3[1](x), R5[1](x); return min(max((z3 - _R4T(x)) / max(z3 - z5, 1), 0.05), 0.95)
def _r4y(x): return _R4F[0](x) if x < 1680 else R5[0](x) - _LEAN(x) * (_R4Z(x) - R5[1](x)) if x <= 3441 else R3[0](x) + (R5[0](x) - R3[0](x)) * _r4t(x) + _R4B(x) * 0.7
def _r4z(x): return _R4F[1](x) if x < 1680 else _R4Z(x) if x <= 3441 else R3[1](x) + (R5[1](x) - R3[1](x)) * _r4t(x) + _R4B(x) * 0.7
R4 = (_r4y, _r4z)
R6 = row([(447, 832, 698), (600, 845, 765), (950, 858, 832), (1250, 845, 866), (1601, 815, 900), (2200, 812, 905), (2860, 812, 912), (3441, 820, 918), (3677, 845, 915), (3950, 832, 912), (4250, 772, 905), (4447, 712, 885)])
R7 = row([(463, 838, 677), (600, 884, 728), (950, 889, 768), (1250, 877, 774), (1560, 848, 780), (2200, 848, 780), (2850, 848, 783), (3100, 864, 785), (3400, 883, 786), (3677, 889, 786), (3950, 875, 785), (4250, 804, 780), (4405, 765, 784), (4458, 735, 790)])
Z8 = pl([(455, 634), (703, 630), (1213, 630), (1531, 625), (2870, 622), (3413, 599), (3941, 599), (4405, 705), (4468, 712)])
Z9 = pl([(1297, 528), (1533, 528), (2835, 520), (3348, 510), (4405, 510)])
Z10 = pl([(1337, 432), (2797, 440), (3325, 458), (4405, 458)])
ZLOW = {11: 336.0, 12: 255.0, 13: 236.0}; DROP = {8: 2.0, 9: 3.0, 10: 5.0, 11: 12.0, 12: -10.0, 13: 70.0}          # 11 -> 12: the side skirt, tucked under the door and standing out at its foot
ARCH_F = (958.0, 332.0, 392.0); ARCH_R = (3677.0, 335.0, 373.0)         # centre x, z, radius of the openings (side plate)
def arch(A, deg): return A[0] - A[2] * math.cos(math.radians(deg)), A[1] + A[2] * math.sin(math.radians(deg))

COLS = [('lead', {0: 123, 1: 150, 2: 205, 3: 290}), ('n1', {0: 250, 2: 290, 3: 380, 4: 440, 5: 480, 6: 510, 8: 520}), ('f1', {0: 420, 3: 520, 4: 560, 5: 590}),
        ('a0', {0: 640, 4: 640, 7: 660}), ('a1', {0: 760}), ('a2', {0: 870}), ('a3', {0: 958}), ('a4', {0: 1050}), ('a5', {0: 1150}), ('a6', {0: 1250, 7: 1240}),
        ('br', {0: 1306, 1: 1320, 2: 1400, 3: 1542, 4: 1545, 5: 1545, 6: 1530, 7: 1490, 8: 1475, 10: 1480, 11: 1500}),
        ('sf', {0: 1420, 1: 1432, 2: 1480, 3: 1620, 4: 1601, 5: 1601, 6: 1585, 7: 1545, 8: 1531, 9: 1533, 10: 1540, 11: 1575}),
        ('sa', {0: 1530, 1: 1540, 2: 1570, 3: 1690, 4: 1680}), ('s1', {0: 1750, 1: 1758, 2: 1775, 3: 1850, 4: 1870}), ('st', {0: 2075, 1: 2080, 2: 2082, 3: 2100, 4: 2125}),
        ('ra', {0: 2140, 3: 2160, 4: 2200}), ('rb', {0: 2270, 3: 2280, 4: 2300}), ('r1', {0: 2500}),
        ('bp', {0: 2700, 3: 2705, 4: 2716, 5: 2782, 6: 2600, 7: 2600, 8: 2620, 9: 2630, 10: 2640, 11: 2640}),          # the black B-pillar trim's front edge (side plate: 2718 at its head, 2782 at the belt)
        ('dr', {0: 2790, 4: 2790, 5: 2860, 6: 2880, 7: 2893, 8: 2870, 9: 2835, 10: 2797, 11: 2715}), ('q0', {0: 2950, 3: 2955, 4: 2960, 5: 3000, 7: 3000, 11: 2950}), ('q1', {0: 3100, 4: 3110, 5: 3100}), ('gt', {0: 3222, 1: 3232, 2: 3270, 3: 3290, 4: 3250, 5: 3290, 6: 3230, 8: 3200}),
        ('q2', {0: 3330, 3: 3365, 4: 3360, 5: 3370, 6: 3340, 7: 3330, 8: 3310, 9: 3275, 10: 3262, 11: 3252}),
        ('qt', {0: 3441}), ('b1', {0: 3520}), ('b2', {0: 3600}), ('b3', {0: 3677}), ('b4', {0: 3760}), ('b5', {0: 3850}), ('b6', {0: 4034, 1: 4025, 2: 3990, 3: 3960, 7: 3941}),
        ('dk', {0: 4220}), ('bs', {0: 4405}), ('te', {0: 4450})]
CI = {n: i for i, (n, _) in enumerate(COLS)}
def colx(c, r):
    d = COLS[c][1]; ks = sorted(d)
    if r <= ks[0]: return float(d[ks[0]])
    if r >= ks[-1]: return float(d[ks[-1]])
    for a, b in zip(ks, ks[1:]):
        if a <= r <= b: return d[a] + (d[b] - d[a]) * (r - a) / (b - a)
OVER = {('lead', 4): (330, 775, 750), ('lead', 5): (400, 815, 722), ('lead', 6): (447, 832, 698), ('lead', 7): (463, 838, 677), ('lead', 8): (455, 838, 634),
        ('te', 0): (4450, 0, 962), ('te', 1): (4450, 330, 960), ('te', 2): (4450, 450, 959), ('te', 3): (4450, 606, 958), ('te', 4): (4447, 634, 950), ('te', 5): (4440, 655, 935),
        ('te', 6): (4447, 712, 885), ('te', 7): (4458, 735, 790), ('te', 8): (4468, 740, 712),
        ('qt', 4): (3428, 716, 995)}           # the quarter glass's rear corner, cut off as its rounding is
ARCHPTS = {}
for k, deg in enumerate([49.5, 63, 77, 90, 103, 117, 130.5]): ARCHPTS[('a%d' % k, 8)] = arch(ARCH_F, deg)
for r, deg in zip((9, 10, 11, 12), (150, 165.2, 179.4, 191.3)): ARCHPTS[('a6', r)] = arch(ARCH_F, deg)
for n, deg in zip(('qt', 'b1', 'b2', 'b3', 'b4', 'b5', 'b6'), (45, 60, 75, 90, 105, 120, 135)): ARCHPTS[(n, 8)] = arch(ARCH_R, deg)
for r, deg in zip((9, 10, 11, 12), (28, 19.3, 0.2, -12.4)): ARCHPTS[('qt', r)] = arch(ARCH_R, deg)
for r, deg in zip((9, 10), (152, 160.7)): ARCHPTS[('b6', r)] = arch(ARCH_R, deg)

def cage_point(c, r):
    n = COLS[c][0]
    if (n, r) in OVER: return tuple(float(v) for v in OVER[(n, r)])
    if (n, r) in ARCHPTS: x, z = ARCHPTS[(n, r)]; return (x, R7[0](x) - 2.0, z)
    if n in ('a6', 'qt') and r == 13: x = ARCHPTS[(n, 12)][0]; return (x, R7[0](x) - DROP[13], ZLOW[13])
    x = colx(c, r)
    if r == 0: return (x, 0.0, Z0(x))
    if r in (1, 2):
        z0 = Z0(colx(c, 0)); z3 = R3[1](colx(c, 3)); k = 0.12 if r == 1 else 0.5
        return (x, (Y1 if r == 1 else Y2)(x), z0 - k * (z0 - z3))
    if r <= 7: R = (R3, R4, R5, R6, R7)[r - 3]; return (x, R[0](x), R[1](x))
    z = Z8(x) if r == 8 else Z9(x) if r == 9 else Z10(x) if r == 10 else ZLOW[r]
    return (x, R7[0](x) - DROP[r], z)
NR = 14; P = [[cage_point(c, r) for r in range(NR)] for c in range(len(COLS))]

def cell(i, j):
    """which part a cage cell belongs to, and its material"""
    I = lambda a, b: CI[a] <= i < CI[b]
    if j <= 2:
        if I('lead', 'br'): return 'bonnet', 'paint'
        if I('br', 'sf'): return 'body', 'dark'
        if I('sf', 'st'): return 'ws', 'glass'
        if I('st', 'gt'): return 'body', 'paint'
        if I('gt', 'b6'): return ('rs', 'glass') if j < 2 else ('body', 'paint')
        return 'boot', 'paint'
    if j == 3: return ('fender' if I('lead', 'sf') else 'body'), 'paint'          # the front wing: from the bonnet's shut line to the door, down to the bumper's seam and the sill
    if j == 4:
        if I('lead', 'sf'): return 'fender', 'paint'
        if I('sa', 'bp'): return 'door', 'glass'
        if I('bp', 'dr'): return 'door', 'dark'           # the B-pillar trim: on the door's frame, behind its glass
        if I('dr', 'qt'): return 'qg', 'glass'
        return 'body', 'paint'
    if j <= 10:
        if I('sf', 'dr'): return 'door', 'paint'
        if I('lead', 'a6'): return ('fender', 'paint') if j <= 7 else None
        if I('a6', 'sf'): return 'fender', 'paint'
        if I('qt', 'b6') or I('bs', 'te'): return ('body', 'paint') if j <= 7 else None
        if I('b6', 'bs'): return ('body', 'paint') if j <= 8 else None
        return 'body', 'paint'
    return ('skirt', 'paint') if I('a6', 'qt') else None          # the side skirt: its own panel under the door, arch to arch

# ------------------------------------------------------------------------------------------------ the front bumper
FB_OUT = [(0, 12), (190, 17), (345, 40), (393, 52), (490, 82), (550, 104), (718, 205), (750, 235), (800, 300), (842, 420), (872, 550), (884, 595)]          # (y, x): its foremost line in plan
# (z, set back from that line): shelf, face, bar duct frame 578..505, intake 488..322, fog pocket 476..346, the lip from 318 standing 19 mm
# proud with its slot 296..256 (front plate + 48)
FB_ROWS = [(632, 60), (620, 18), (578, 2), (505, 0), (488, 4), (476, 5), (346, 13), (322, 15), (318, -4), (296, -12), (256, -8), (236, 22), (205, 70)]
FB_SHELF = [1, 1, 1, 1, 1, 1, 1, 0.8, 0.55, 0.15, 0, 0]
def front_bumper():
    p = Part('bumperF'); G = []; n = len(FB_OUT)
    for k, (y, x) in enumerate(FB_OUT):
        a = FB_OUT[max(k - 1, 0)]; b = FB_OUT[min(k + 1, n - 1)]; t = Vector((b[1] - a[1], b[0] - a[0])).normalized(); nx, ny = (1.0, 0.0) if k == 0 else (t.y, -t.x)       # inward in plan
        col = []
        for m, (z, d) in enumerate(FB_ROWS):
            d = d * FB_SHELF[k] if m < 2 else d
            if k == n - 1: xa = ARCH_F[0] - math.sqrt(max(ARCH_F[2] ** 2 - (z - ARCH_F[1]) ** 2, 0)); col.append((xa, y - (2 if m < 11 else d), z))
            else: col.append((x + nx * d, y + ny * d, z))
        G.append(col)
    # (stations, rows, steps (depth, inset, wall), floor, direction)
    holes = [(0, 2, 4, 7, [(90, 0.06, 'paint')], 'painted', (1, 0, 0)),                                           # the intake: body-colour walls, its mesh painted on the floor
             (1, 3, 2, 3, [(-9, 0.0, 'paint'), (0, 0.15, 'paint'), (50, 0.04, 'dark')], 'dark', (1, 0, 0)),       # the bar duct: a frame standing proud, the hole in it
             (4, 7, 5, 6, [(20, 0.05, 'paint'), (0, 0.30, 'paint'), (45, 0.05, 'dark')], 'painted', (1, 0.25, 0)),   # the fog pocket: a shallow dish, the lamp's hole in it
             (4, 6, 9, 10, [(35, 0.08, 'dark')], 'dark', (1, 0, 0)),                                              # the lip's slot
             (9, 10, 5, 7, [(0, 0.45, 'paint'), (30, 0.1, 'dark')], 'dark', (0.25, -1, 0))]                                          # the corner duct
    inhole = lambda i, j: any(a <= i < b and c <= j < d for a, b, c, d, _, _, _ in holes)
    p.grid(G, 'paint', lambda i, j: tuple(x - q for x, q in zip(G[i][j], (700, G[i][j][1] * 0.45, 440))), skip=inhole)
    for a, b, c, d, steps, floor, dv in holes: p.pocket(G, a, b, c, d, steps, dv, floor)
    return p, G

# ------------------------------------------------------------------------------------------------ the rear bumper
RB_OUT = [(0, 4640), (187, 4637), (240, 4635), (520, 4608), (640, 4572), (700, 4530), (742, 4470), (765, 4405), (806, 4220), (872, 4041)]
RB_ROWS = [(705, 62), (688, 28), (562, 0), (515, 0), (495, 14), (410, 56), (345, 72), (330, 112)]
def rear_bumper():
    p = Part('bumperR', mirror=False); n = len(RB_OUT)
    for side in (1, -1):
        G = []
        for k, (y, x) in enumerate(RB_OUT):
            a = RB_OUT[max(k - 1, 0)]; b = RB_OUT[min(k + 1, n - 1)]; t = Vector((b[1] - a[1], b[0] - a[0])).normalized(); nx, ny = (-1.0, 0.0) if k == 0 else (-abs(t.y), -abs(t.x) if k < n - 2 else -1.0)
            col = []
            for m, (z, d) in enumerate(RB_ROWS):
                if k >= 7: d = d * (0.5 if k == 7 else 0.25)
                q = (x + nx * d, y + ny * d, z)
                if k >= 8:          # the side: below the seam only, its lower edge rising to the arch
                    zz = [510, 510, 510, 510, 495, 420, 300 - (k - 8) * 20, 290 - (k - 8) * 20][m]; q = (x, y - (0, 0, 0, 0, 2, 6, 10, 50)[m], zz)
                    if k == n - 1: q = (ARCH_R[0] + math.sqrt(max(ARCH_R[2] ** 2 - (zz - ARCH_R[1]) ** 2, 0)), q[1], zz)
                col.append((q[0], q[1] * side, q[2]))
            G.append(col)
        plate = lambda i, j: i < 1 and 2 <= j < 5; pipe = lambda i, j: side == 1 and 2 <= i < 3 and j >= 5
        p.grid(G, 'paint', lambda i, j: (G[i][j][0] - 4000, G[i][j][1] * 0.5, G[i][j][2] - 440), skip=lambda i, j: plate(i, j) or pipe(i, j) or (i >= 7 and j < 3))
        p.pocket(G, 0, 1, 2, 5, [(18, 0.04, 'paint')], (-1, 0, 0), 'paint')
        if side == 1:           # the exhaust pocket: a notch in the lower edge, on the car's left
            a, b, c = G[2][5], G[3][5], G[2][7]; F = lambda q: (q[0] - 150, q[1], q[2])
            p.face([a, b, F(b), F(a)], 'dark', (0, 0, -1)); p.face([a, F(a), F(G[2][7]), G[2][7], G[2][6]], 'dark', (0, 1, 0)); p.face([b, F(b), F(G[3][7]), G[3][7], G[3][6]], 'dark', (0, -1, 0))
            p.face([F(a), F(b), F(G[3][7]), F(G[2][7])], 'dark', (1, 0, 0))
    return p

# ------------------------------------------------------------------------------------------------ small solids
ROUND = {'wheel': 16, 'lamp': 12, 'pipe': 10}; ROUND_CLOSE = {'wheel': 20, 'lamp': 16, 'pipe': 12}          # segments round a wheel, a tail lamp, an exhaust tip
def zipper(p, A, Bq, mat, hint):
    """the band between two closed loops running the same way round (any counts): triangles, each loop advanced by its share"""
    na, nb = len(A), len(Bq); k0 = min(range(nb), key=lambda k: sum((A[0][i] - Bq[k][i]) ** 2 for i in range(3))); Bq = Bq[k0:] + Bq[:k0]; i = j = 0
    while i < na or j < nb:
        if j >= nb or (i < na and (i + 1) * nb <= (j + 1) * na): p.face([A[i % na], A[(i + 1) % na], Bq[j % nb]], mat, hint); i += 1
        else: p.face([A[i % na], Bq[(j + 1) % nb], Bq[j % nb]], mat, hint); j += 1

def head_lamp(L):
    """the head lamp by the recipe of docs/systems/141 (등화류 만드는 법): one dark case set back behind the opening (a lip, a
    bevelled rim down to 45 mm), in its back a shallow bowl a beam with a flat floor (70 and 82 mm deep), the back between
    them the ridge that parts them, the corner lamp's flat end; the bowls' walls under the car's soft picture, their floors
    bright; no bulbs, no patterns: the depth behind the glass does the work. Over it two separate clear lenses (the beams',
    the corner lamp's), their edges 3 mm inside the body's surface, crowned 9 mm. The opening: the bonnet's and the wing's
    leading edge above, the bumper's shelf below (front plate + 48); the sections' widths are the picture's (n33_atlas.py)"""
    p = Part('headlamp'); T = [L[1], L[2], L[3], L[4], L[5]]; Bt = [(100, 307, 646), (156, 520, 646), (238, 658, 646), (292, 775, 644), (382, 815, 640)]
    def at(C, y):
        for a, b in zip(C, C[1:]):
            if y <= b[1] + 1e-6: return lerp(a, b, min(max((y - a[1]) / (b[1] - a[1]), 0), 1))
        return C[-1]
    YS = [364, 520, 562, 658, 700, 775, 815]; top = [T[0]] + [at(T, y) for y in YS]; bot = [Bt[0]] + [at(Bt, y) for y in YS]; n = len(top); TIP = (0.35, -0.94, 0.0)
    def din(k): a, b = bot[max(k - 1, 0)], bot[min(k + 1, n - 1)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized(); return (t.y, -t.x, 0.0)          # into the car, square to the face in plan
    mid = [lerp(top[k], bot[k], 0.5) for k in range(n)]
    O = [(top[k], mid[k], din(k), k) for k in range(n)] + [(q, mid[-1], TIP, n) for q in (L[6], L[7], L[8])] + [(bot[k], mid[k], din(k), k) for k in range(n - 1, -1, -1)]
    def step(o, w, depth):
        q, m, d, k = o; v = Vector(m) - Vector(q); v = v.normalized() * w if v.length > 1e-6 else v
        return (q[0] + v.x + d[0] * depth, q[1] + v.y + d[1] * depth + (w * 0.8 if k == 0 else 0), q[2] + v.z + d[2] * depth)
    R0 = [o[0] for o in O]; R1 = [step(o, 6, 4) for o in O]; R2 = [step(o, 20, 28 if o[3] == n else 45) for o in O]; N = len(O); C = [sum(q[i] for q in R0) / N for i in range(3)]
    for ra, rb in ((R0, R1), (R1, R2)):
        for i in range(N):
            q = [ra[i], ra[(i + 1) % N], rb[(i + 1) % N], rb[i]]; m = [sum(v[k] for v in q) / 4 for k in range(3)]; p.face(q, 'dark', tuple(C[k] - m[k] for k in range(3)))
    tt = lambda k: R2[k]; tb = lambda k: R2[N - 1 - k]; F = (-1, 0.5, 0)
    def bowl(loop, d, deep):
        c = Vector([sum(q[i] for q in loop) / len(loop) for i in range(3)]); u = Vector((-d[1], d[0], 0)).normalized(); dv = Vector(d); hint = tuple(-dv)
        hw = max(abs((Vector(q) - c).dot(u)) for q in loop); hh = max(abs(q[2] - c[2]) for q in loop)
        fl = [tuple(c + u * (hw * 0.55 * math.cos(a)) + Vector((0, 0, hh * 0.55 * math.sin(a))) + dv * deep) for a in [-2 * math.pi * (k + 0.5) / 8 for k in range(8)]]
        zipper(p, loop, fl, 'painted', hint); p.face(fl, 'chrome', hint)
    avg = lambda a, b: tuple((Vector(din(a)) + Vector(din(b))).normalized())
    p.face([tt(0), tt(1), tb(1), tb(0)], 'painted', F)                                              # the smoked inner end
    bowl([tt(1), tt(2), tb(2), tb(1)], avg(1, 2), 25)                                               # the inner beam: its floor 70 mm behind the glass
    p.face([tt(2), tt(3), tb(3), tb(2)], 'dark', F)                                                 # the ridge between the beams
    bowl([tt(3), tt(4), tt(5), tb(5), tb(4), tb(3)], avg(3, 5), 37)                                 # the outer beam: 82 mm
    for k in (5, 6): p.face([tt(k), tt(k + 1), tb(k + 1), tb(k)], 'painted', (-0.6, 1, 0))          # the corner lamp
    p.face([tt(n - 1), R2[n], R2[n + 2], tb(n - 1)], 'painted', (-0.3, 1, 0)); p.face([R2[n], R2[n + 1], R2[n + 2]], 'painted', (-0.3, 1, 0))
    E_ = [step(o, 2, 3) for o in O]; et = lambda k: E_[k]; eb = lambda k: E_[N - 1 - k]; Lz = []
    for k in range(n): d = din(k); b = 9.0 * (0.6 + 0.4 * math.sin(math.pi * k / (n - 1))); q = lerp(et(k), eb(k), 0.5); Lz.append([et(k), (q[0] - d[0] * b, q[1] - d[1] * b, q[2]), eb(k)])
    p.grid(Lz[:6], 'lens', (-1, 0.4, 0)); p.grid(Lz[5:], 'lens', (-0.6, 1, 0)); p.face(Lz[-1] + [E_[n + 2], E_[n + 1], E_[n]], 'lens', (-0.3, 1, 0.1))
    return p

def tail_lamp(tp, E):
    """the tail lamp by the same recipe: the body-colour housing a step proud of the tail panel with a round hole a lamp (this
    car's lamps are round: diameter 140, dims; centres off the rear plate + 15), each hole a tray 28 mm deep under the car's
    soft picture, a nearly flat clear lens over it (its edge 2 mm inside, crowned 5 mm); the strip under them (turn,
    reverse) a flat painted band 3 mm behind a flat lens"""
    from mathutils.geometry import tessellate_polygon
    p = Part('taillamp'); A = Vector((1, 0, 0.255)).normalized(); PR = 5.0; n = ROUND['lamp']; rear = (1, 0, 0.2); e8 = E[8]; s1 = (e8[0], e8[1], 757.0)
    S = lambda y, z, o=PR: tuple(Vector(tp(y, z)) + A * o); off = lambda q: (q[0] + 0.8 * PR, q[1] + 0.6 * PR, q[2])
    o2 = [(300, 757), (517, 757), (640, 757), (s1[1], 757), (E[7][1], E[7][2]), (E[6][1], E[6][2]), (640, 914), (517, 914), (358, 914)]
    o3 = [S(300, 757), S(517, 757), S(640, 757), off(s1), off(E[7]), off(E[6]), S(640, 914), S(517, 914), S(358, 914)]; h2 = []; h3 = []
    for yc in (436, 598): h = [(yc + 70 * math.cos(a), 835 + 70 * math.sin(a)) for a in [-2 * math.pi * k / n for k in range(n)]]; h2.append(h); h3.append([S(y, z) for y, z in h])
    v3 = o3 + h3[0] + h3[1]
    for t in tessellate_polygon([[Vector((a, b, 0)) for a, b in l] for l in (o2, h2[0], h2[1])]): p.face([v3[i] for i in t], 'paint', rear)
    rim = {(round(q[0] * 10), round(-q[1] * 10), round(q[2] * 10)) for q in o3}; key = lambda v: (round(v.co.x * 10), round(v.co.y * 10), round(v.co.z * 10))
    nf, _ = CB.extrude_boundary(p.bm, [e for e in p.bm.edges if len(e.link_faces) == 1 and key(e.verts[0]) in rim and key(e.verts[1]) in rim], lambda v: -A * PR); CB.set_mat(p.bm, nf, 'paint')
    for h, yc in zip(h3, (436, 598)):
        c = Vector(S(yc, 835)); sc = lambda q, s, o: tuple(c + (Vector(q) - c) * s + A * o)
        hb = [sc(q, 0.62, -28) for q in h]; l0 = [sc(q, 0.97, -2) for q in h]; ap = tuple(c + A * 3)
        for k in range(n):
            q = [h[k], h[(k + 1) % n], hb[(k + 1) % n], hb[k]]; mm = Vector([sum(v[i] for v in q) / 4 for i in range(3)]); p.face(q, 'painted', tuple(c - mm + A * 20))
            p.face([l0[k], l0[(k + 1) % n], ap], 'lens', rear)
        p.face(hb, 'painted', rear)
    for a, b in ((300, 517), (517, 640)):
        p.face([tp(a, 710), tp(b, 710), tp(b, 757), tp(a, 757)], 'painted', rear)
    p.face([S(303, 713, 3), S(637, 713, 3), S(637, 754, 3), S(303, 754, 3)], 'lens', rear)
    p.face([tp(640, 710), e8, s1, tp(640, 757)], 'painted', (1, 0.5, 0))
    return p
def ring(c, ax, r, n, turn=0.0):
    """n points round a circle about the axis ax ('x' or 'y') at centre c"""
    out = []
    for k in range(n):
        a = 2 * math.pi * (k + turn) / n; out.append((c[0], c[1] + r * math.cos(a), c[2] + r * math.sin(a)) if ax == 'x' else (c[0] + r * math.cos(a), c[1], c[2] + r * math.sin(a)))
    return out
def tube(p, rings, mats, hint_c, cap0=None, cap1=None, ax='y'):
    for (ra, rb), m in zip(zip(rings, rings[1:]), mats):
        n = len(ra)
        for k in range(n):
            q = [ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]]; c = [sum(v[i] for v in q) / 4 for i in range(3)]
            h = [c[i] - hint_c(c)[i] for i in range(3)]
            if sum(abs(x) for x in h) < 1e-3: h = [rb[k][i] - ra[k][i] for i in range(3)]
            p.face(q, m, tuple(h))
    if cap0: p.face(rings[0], cap0[0], cap0[1])
    if cap1: p.face(rings[-1], cap1[0], cap1[1])
def wheel(p, x, y, z, side):
    """a stand-in wheel (the game swaps in its own): tyre, rim barrel and a dished face, y the outer face"""
    R, RR, W, n = 326.0, 222.0, 245.0, ROUND['wheel']; s = side; yo = y; yi = y - s * W
    rs = [ring((x, yi, z), 'y', R - 14, n), ring((x, yi + s * 18, z), 'y', R, n), ring((x, yo - s * 18, z), 'y', R, n), ring((x, yo, z), 'y', R - 14, n), ring((x, yo, z), 'y', RR, n), ring((x, yo - s * 45, z), 'y', RR - 14, n), ring((x, yo - s * 60, z), 'y', 60, n)]
    axis = lambda c: (x, c[1], z)
    tube(p, rs[:4], ['rubber'] * 3, axis); p.face(rs[0], 'rubber', (0, -s, 0))
    for (ra, rb), m, h in ((rs[3:5], 'rubber', (0, s, 0)), (rs[4:6], 'chrome', None), (rs[5:7], 'chrome', (0, s, 0))):
        for k in range(n):
            q = [ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]]; c = [sum(v[i] for v in q) / 4 for i in range(3)]
            p.face(q, m, h or (x - c[0], s * 0.3, z - c[2]))
    p.face(rs[6], 'dark', (0, s, 0))

def oval(c, ry, rz, n=8, p=2.6):
    """n points round a squared-off oval in the plane across the car at c (y to the car's left, z up)"""
    out = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n; cy, sz = math.cos(a), math.sin(a); out.append((c[0], c[1] + ry * math.copysign(abs(cy) ** (2 / p), cy), c[2] + rz * math.copysign(abs(sz) ** (2 / p), sz)))
    return out
def mirror_part(side):
    """the door mirror: a housing 200 wide and 128 tall (dims), fuller at its glass, tapering forward to a blunt nose, on a
    stalk from the door's front corner under the belt (base z 916..950)"""
    p = Part('mirror_' + ('L' if side > 0 else 'R'), mirror=False, hinge='doorL' if side > 0 else 'doorR'); Y = lambda q: (q[0], q[1] * side, q[2])
    R = [oval((1950 + 6, 872, 1008), 96, 60), oval((1948, 872, 1008), 100, 64), oval((1905, 870, 1007), 98, 62), oval((1858, 862, 1004), 80, 50), oval((1828, 852, 1002), 44, 28)]
    R = [[(q[0] + (q[1] - 872) * 0.10, q[1], q[2]) for q in r] for r in R]           # swept back toward its outer end
    R = [[Y(q) for q in r] for r in R]; ax = lambda c: (c[0], 866 * side, 1006)
    tube(p, R[1:], ['paint'] * 3, ax); p.face(R[4], 'paint', (-1, 0, 0))
    G1 = [Y((1944 + (q[1] * side - 872) * 0.10, 872 + (q[1] * side - 872) * 0.9, 1008 + (q[2] - 1008) * 0.88)) for q in R[1]]
    for k in range(8): p.face([R[1][k], R[1][(k + 1) % 8], G1[(k + 1) % 8], G1[k]], 'dark', (1, 0, 0))
    p.face(G1, 'chrome', (1, 0, 0))
    S0 = [(1708, 750, 950), (1802, 750, 950), (1796, 778, 916), (1716, 778, 916)]; S1 = [(1846, 790, 992), (1912, 790, 992), (1912, 796, 958), (1852, 796, 958)]
    for k in range(4):
        q = [Y(S0[k]), Y(S0[(k + 1) % 4]), Y(S1[(k + 1) % 4]), Y(S1[k])]; m = [sum(v[i] for v in q) / 4 for i in range(3)]; p.face(q, 'paint', (m[0] - 1810, 0, m[2] - 955))
    return p

def wing_part():
    """the rear wing: an aerofoil blade with thickness between two stays that lean outward and stand above it as its end
    plates (side plate profile; rear plate + 15: blade 1100..1140, stay feet y 552..615, heads 640..690)"""
    p = Part('wing', hinge='boot')
    sec = [(4290, 1122), (4322, 1137), (4400, 1147), (4482, 1146), (4526, 1137), (4524, 1129), (4440, 1121), (4340, 1113)]
    ys = [0, 330, 642]
    for a, b in zip(ys, ys[1:]):
        for k in range(8):
            q0, q1 = sec[k], sec[(k + 1) % 8]; m = ((q0[0] + q1[0]) / 2 - 4410, 0, (q0[1] + q1[1]) / 2 - 1131)
            p.face([(q0[0], a, q0[1]), (q1[0], a, q1[1]), (q1[0], b, q1[1]), (q0[0], b, q0[1])], 'paint', m)
    prof = [(4005, 1010), (4125, 1150), (4470, 1166), (4526, 1152), (4500, 1090), (4455, 1000)]; yi = [552, 630, 640, 640, 612, 556]; yo = [615, 678, 690, 690, 662, 618]
    I = [(q[0], y, q[1]) for q, y in zip(prof, yi)]; O = [(q[0], y, q[1]) for q, y in zip(prof, yo)]
    # swollen: each side's middle stands out from its rim
    cI = (4330, 598, 1085); cO = (4330, 668, 1085)
    for k in range(6):
        p.face([O[k], O[(k + 1) % 6], cO], 'paint', (0, 1, 0)); p.face([I[k], I[(k + 1) % 6], cI], 'paint', (0, -1, 0))
        m = ((prof[k][0] + prof[(k + 1) % 6][0]) / 2 - 4330, 0, (prof[k][1] + prof[(k + 1) % 6][1]) / 2 - 1085)
        if k < 5: p.face([I[k], I[k + 1], O[k + 1], O[k]], 'paint', m)
    return p

def trim_part(glass_z):
    """small things of one side only or of no panel: the wipers parked on the screen's foot, the aerial's base on the left rear wing"""
    p = Part('trim', mirror=False)
    base = pl([(0, 1420), (420, 1432), (560, 1480), (662, 1620)])
    def blade(y0, y1):
        ys = [y0, (y0 + y1) / 2, y1]; S = []
        for y in ys:
            x = base(abs(y)) + 46; z = glass_z(x, abs(y)) + 9; S.append([(x - 9, y, z - 6), (x + 9, y, z + 3), (x + 2, y, z + 16)])
        for a, b in zip(S, S[1:]):
            for k in range(3): q = [a[k], a[(k + 1) % 3], b[(k + 1) % 3], b[k]]; p.face(q, 'dark', ((0, -1), (1, 0.5), (-1, 1))[k][0:1] + (0,) + ((0, -1), (1, 0.5), (-1, 1))[k][1:2])
        p.face(S[0], 'dark', (0, -1 if y1 > y0 else 1, 0)); p.face(S[-1], 'dark', (0, 1 if y1 > y0 else -1, 0))
        xa = base(abs(ys[1])); za = glass_z(xa + 46, abs(ys[1])); A = [(xa - 16, ys[1] - 9, za - 14), (xa - 16, ys[1] + 9, za - 14), (xa + 50, ys[1] + 7, za + 17), (xa + 50, ys[1] - 7, za + 17)]
        p.face(A, 'dark', (-0.4, 0, 1))
    blade(-560, -80); blade(30, 520)
    c = (4100, 672, 984); nrm = Vector((0, 0.62, 0.78)); u = Vector((1, 0, 0)); w = nrm.cross(u)
    r0 = [tuple(Vector(c) + (u * math.cos(a) + w * math.sin(a)) * 24 - nrm * 4) for a in [2 * math.pi * k / 6 for k in range(6)]]
    r1 = [tuple(Vector(c) + (u * math.cos(a) + w * math.sin(a)) * 15 + nrm * 13) for a in [2 * math.pi * k / 6 for k in range(6)]]
    for k in range(6): q = [r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k]]; m = [sum(v[i] for v in q) / 4 - c[i] for i in range(3)]; p.face(q, 'dark', tuple(m))
    p.face(r1, 'dark', tuple(nrm))
    return p

def handle(door, i):
    """the door handle (side plate: its dish 2625..2830 x 800..877, the flap 2650..2785 x 818..862): the door's cell between the
    belt's roll and the waist crease opened as a chamfered dish 7 mm deep, the flap a pad standing in it"""
    q = [P[i][6], P[i + 1][6], P[i + 1][7], P[i][7]]
    def on(x, z): t = (R6[1](x) - z) / (R6[1](x) - R7[1](x)); return (x, R6[0](x) + (R7[0](x) - R6[0](x)) * t, z)
    x0, x1, z0, z1, c = 2625, 2830, 800, 877, 22
    O = [on(x0 + c, z1), on(x1 - c, z1), on(x1, z1 - c), on(x1, z0 + c), on(x1 - c, z0), on(x0 + c, z0), on(x0, z0 + c), on(x0, z1 - c)]
    for a in ([q[0], q[1], O[1], O[0]], [q[1], q[2], O[3], O[2]], [q[2], q[3], O[5], O[4]], [q[3], q[0], O[7], O[6]], [q[0], O[0], O[7]], [q[1], O[2], O[1]], [q[2], O[4], O[3]], [q[3], O[6], O[5]]): door.face(a, 'paint')
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; inn = lambda p, k=0.07, dp=7.0: (p[0] + (cx - p[0]) * k, p[1] - dp, p[2] + (cz - p[2]) * k)
    F = [inn(p) for p in O]
    for k in range(8): door.face([O[k], O[(k + 1) % 8], F[(k + 1) % 8], F[k]], 'paint', (cx - (O[k][0] + O[(k + 1) % 8][0]) / 2, 0.5, cz - (O[k][2] + O[(k + 1) % 8][2]) / 2))
    fl = [on(2650, 862), on(2785, 862), on(2785, 818), on(2650, 818)]; A = [(p[0], p[1] - 7, p[2]) for p in fl]; T = [(p[0] + (2717 - p[0]) * 0.04, p[1] - 2, p[2] + (840 - p[2]) * 0.06) for p in fl]
    # the dish's floor round the flap's foot, the flap's sides and face
    door.face([F[0], F[1], A[1], A[0]], 'paint'); door.face([F[1], F[2], F[3], F[4], A[2], A[1]], 'paint'); door.face([F[4], F[5], A[3], A[2]], 'paint'); door.face([F[5], F[6], F[7], F[0], A[0], A[3]], 'paint')
    for k in range(4): door.face([A[k], A[(k + 1) % 4], T[(k + 1) % 4], T[k]], 'paint', ((A[k][0] + A[(k + 1) % 4][0]) / 2 - 2717, 0.3, (A[k][2] + A[(k + 1) % 4][2]) / 2 - 840))
    door.face(T, 'paint')

# ------------------------------------------------------------------------------------------------ the whole car
def build(close=False):
    ROUND.update(ROUND_CLOSE if close else {'wheel': 16, 'lamp': 12, 'pipe': 10})
    parts = {n: Part(n) for n in ('body', 'bonnet', 'boot', 'ws', 'rs', 'qg', 'fender', 'skirt', 'grille')}; ref = Part('ref'); door = parts['door'] = Part('door', mirror=False); body = parts['body']
    for i in range(len(COLS) - 1):
        for j in range(NR - 1):
            t = cell(i, j)
            if t and t[0] == 'door' and j == 6 and i == CI['bp']: handle(door, i)
            elif t: parts[t[0]].face([P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]], t[1])
            if t: ref.face([P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]], 'paint')          # the whole skin in one piece: where the shading normals come from
    # ---- the nose band: head lamps and grille between the bonnet's leading edge and the bumper (front plate + 48, side plate)
    L = [P[CI['lead']][r] for r in range(9)]
    T = [L[1], L[2], L[3], L[4], L[5]]; Bt = [(100, 307, 646), (156, 520, 646), (238, 658, 646), (292, 775, 644), (382, 815, 640)]
    parts['headlamp'] = head_lamp(L); body_ = body; body = parts['grille']          # the grille panel: its own part between the lamps
    g0, g1, gt0, gt1, ch0, ch1, ch2 = (84, 0, 655), (95, 265, 655), (118, 0, 738), (132, 297, 738), (72, 0, 632), (88, 265, 632), (96, 307, 632)
    body.face([gt0, gt1, L[1], L[0]], 'paint', (-1, 0, 0.5)); body.face([g1, Bt[0], L[1], gt1], 'paint', (-1, 0, 0)); body.face([ch0, ch1, g1, g0], 'paint', (-1, 0, 0)); body.face([ch1, ch2, Bt[0], g1], 'paint', (-1, 0, 0))
    GG = [[g0, gt0], [g1, gt1]]; body.recess(GG, 0, 1, 0, 1, 45, (1, 0, 0), 'painted', 'dark', inset=0.05); body = body_
    # ---- the tail panel: boot lid's rear face between the lamp housings, housings, the strip under them (rear plate + 15, side plate)
    E = [P[CI['te']][r] for r in range(9)]
    def tp(y, z): xz = pl([(710, 4500), (757, 4498), (835, 4480), (914, 4458), (962, 4450)])(z); return (xz - 45 * (y / 744.0) ** 2.5, y, z)
    boot = parts['boot']; rear = (1, 0, 0.2)
    boot.pocket([[tp(0, 710), tp(0, 757)], [tp(300, 710), tp(300, 757)]], 0, 1, 0, 1, [(-5, 0.0, 'paint'), (0, 0.035, 'paint')], rear, 'paint', rear);          # the garnish: a pad 5 mm proud
    boot.face([tp(0, 757), tp(300, 757), tp(358, 914), tp(180, 914), tp(0, 914)], 'paint', rear)
    boot.face([tp(0, 914), tp(180, 914), E[1], E[0]], 'paint', rear); boot.face([tp(180, 914), tp(358, 914), E[2], E[1]], 'paint', rear); boot.face([tp(358, 914), E[3], E[2]], 'paint', rear)
    body.face([tp(358, 914), tp(640, 914), E[4], E[3]], 'paint', rear); body.face([tp(640, 914), E[6], E[5], E[4]], 'paint', (1, 0.5, 0.3))
    parts['taillamp'] = tail_lamp(tp, E)
    # ---- panel gaps: every edge two panels share pulled back, then a return flange; the body's door opening gets a jamb
    panels = ['body', 'bonnet', 'boot', 'door', 'fender', 'skirt', 'grille']; bk = {n: parts[n].bkeys() for n in panels + ['ws', 'rs', 'qg']}
    for n in panels:
        others = set().union(*[set(bk[m]) for m in panels if m != n]) | (set(bk['rs']) if n == 'boot' else set())
        doorside = set(bk['door']) if n == 'body' else set()
        cut = {e for k, e in bk[n].items() if k in others}; jamb = {e for k, e in bk[n].items() if k in doorside}; bm = parts[n].bm
        CB.shrink(bm, list(bm.faces), GAP, lambda e: e in cut)
        if jamb: CB.flange(bm, 55.0, 'paint', lambda e: e in jamb)
        CB.flange(bm, 14.0, 'paint', lambda e: e in cut and e not in jamb)
    # ---- glass: each opening's faces become a pane sunk in a seal (the door's: its window frame)
    OFFC = lambda e: not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05)
    def glaze(src, dst, seal, recess, seal_mat):
        fs = [f for f in src.bm.faces if f[src.L] == b'glass']; g, s = CB.glass_and_seal(fs, seal=seal, recess=recess, thick=0, glass='glass', seal_mat=seal_mat, e_pred=OFFC)
        if src is dst: bmesh.ops.delete(src.bm, geom=fs, context='FACES_ONLY')
        CB.join(dst.bm, g); CB.join(dst.bm, s); g.free(); s.free()
    glaze(parts['ws'], body, 16, 4, 'rubber'); glaze(parts['rs'], body, 16, 4, 'rubber'); glaze(parts['qg'], body, 28, 5, 'dark'); glaze(door, door, 26, 6, 'dark')
    # ---- the base chassis where a bolt-on panel covers it: the hinge post behind the front wing's rear edge, the sill under the door (behind the skirt)
    c0 = CI['sf']
    for r in range(5, 11): a, b = P[c0][r], P[c0][r + 1]; body.face([(a[0] - 4, a[1] - 3, a[2]), (b[0] - 4, b[1] - 3, b[2]), (b[0] - 4, b[1] - 58, b[2]), (a[0] - 4, a[1] - 58, a[2])], 'paint', (1, 0, 0))
    a, b = P[c0][11], P[CI['dr']][11]; a = (a[0] - 4, a[1], a[2]); T_ = lambda q, dy, z=None: (q[0], q[1] - dy, q[2] - 4 if z is None else z)
    body.face([T_(a, 3), T_(b, 3), T_(b, 58), T_(a, 58)], 'paint', (0, 0, 1)); body.face([T_(a, 16), T_(b, 16), T_(b, 16, 250), T_(a, 16, 250)], 'dark', (0, 1, 0))
    # ---- inner skins (simple): the door's inner panel, the lids' undersides
    def inner(part, loop, off, rim0):
        a = [tuple(q[k] + rim0[k] for k in range(3)) for q in loop]; b = [tuple(q[k] + off[k] for k in range(3)) for q in loop]; c = [sum(q[k] for q in loop) / len(loop) for k in range(3)]
        b = [tuple((q[k] + (c[k] + off[k] - q[k]) * 0.04) if not (k == 1 and abs(q[1]) < 0.01) else 0.0 for k in range(3)) for q in b]; hin = tuple(off)
        part.face(b, 'dark', hin)
        for k in range(len(loop)):
            q = [a[k], a[(k + 1) % len(a)], b[(k + 1) % len(a)], b[k]]; m = [sum(v[i] for v in q) / 4 for i in range(3)]
            if abs(q[0][1]) < 0.01 and abs(q[1][1]) < 0.01: continue
            part.face(q, 'dark', tuple(m[i] - c[i] - off[i] * 0.5 for i in range(3)))
    c0, c1 = CI['sf'], CI['dr']
    dl = [P[c][5] for c in range(c0, c1 + 1)] + [P[c1][r] for r in range(6, 12)] + [P[c][11] for c in range(c1 - 1, c0 - 1, -1)] + [P[c0][r] for r in range(10, 5, -1)]
    inner(door, dl, (0, -110, 0), (0, -16, 0))
    c0, c1 = CI['lead'], CI['br']
    bl = [P[c][0] for c in range(c0, c1 + 1)] + [P[c1][r] for r in (1, 2, 3)] + [P[c][3] for c in range(c1 - 1, c0 - 1, -1)] + [P[c0][r] for r in (2, 1)]
    bl = [(q[0], q[1], q[2]) for q in bl]; inner(parts['bonnet'], bl[:], (0, 0, -34), (0, 0, -14))
    c0, c1 = CI['b6'], CI['te']
    tl = [P[c][0] for c in range(c0, c1 + 1)] + [P[c1][r] for r in (1, 2, 3)] + [P[c][3] for c in range(c1 - 1, c0 - 1, -1)] + [P[c0][r] for r in (2, 1)]
    inner(boot, tl, (0, 0, -34), (0, 0, -14))
    # ---- the body's dark insides, so nothing is seen through: engine bay, cabin, boot (the real ones come later as sub-assets)
    def tub(x0, x1, y, zf, top0, top1, front=True, back=True):
        body.face([(x0, 0, zf), (x1, 0, zf), (x1, y, zf), (x0, y, zf)], 'dark', (0, 0, 1)); body.face([(x0, y, zf), (x1, y, zf), (x1, y, top1), (x0, y, top0)], 'dark', (0, -1, 0))
        if front: body.face([(x0, 0, zf), (x0, y, zf), (x0, y, top0), (x0, 0, top0)], 'dark', (1, 0, 0))
        if back: body.face([(x1, 0, zf), (x1, y, zf), (x1, y, top1), (x1, 0, top1)], 'dark', (-1, 0, 0))
    tub(420, 1395, 640, 430, 780, 930); tub(4075, 4430, 585, 520, 985, 940, back=True)
    body.face([(1560, 0, 300), (3380, 0, 300), (3380, 760, 300), (1560, 760, 300)], 'dark', (0, 0, 1)); body.face([(1560, 0, 300), (1560, 760, 300), (1560, 730, 950), (1560, 0, 990)], 'dark', (1, 0, 0))
    body.face([(3380, 0, 300), (3380, 760, 300), (3380, 730, 950), (3380, 0, 950)], 'dark', (-1, 0, 0)); body.face([(3380, 0, 950), (3380, 730, 950), (3985, 520, 1022), (4020, 0, 1022)], 'dark', (0, 0, 1))
    body.face([(2890, 760, 300), (3380, 760, 300), (3380, 730, 950), (2890, 730, 950)], 'dark', (0, -1, 0))
    # ---- bumpers, arch lips and liners
    fb, _ = front_bumper(); rb = rear_bumper(); parts['bumperF'] = fb; parts['bumperR'] = rb
    for n in ('body', 'fender', 'skirt', 'bumperF', 'bumperR'):
        bm = parts[n].bm
        for A in (ARCH_F, ARCH_R):
            on = lambda v: abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 2.5 and abs(v.co.y) > 600
            E_ = [e for e in bm.edges if len(e.link_faces) == 1 and on(e.verts[0]) and on(e.verts[1])]
            if not E_: continue
            inw = lambda v: Vector((0, 1 if v.co.y < 0 else -1, 0))
            rad = lambda v: Vector((A[0] - v.co.x, 0, A[1] - v.co.z)).normalized()
            nf0, ne0 = CB.extrude_boundary(bm, E_, lambda v: inw(v) * 9 + rad(v) * 9); CB.set_mat(bm, nf0, 'paint')           # the lip rolled in
            nf, ne = CB.extrude_boundary(bm, ne0, lambda v: inw(v) * 20); CB.set_mat(bm, nf, 'paint'); nf2, _ = CB.extrude_boundary(bm, ne, lambda v: inw(v) * 230 + Vector(((A[0] - v.co.x) * 0.04, 0, (A[1] - v.co.z) * 0.04))); CB.set_mat(bm, nf2, 'dark')
    # exhaust tips (dims: two, on the car's left; side plate centre z 345)
    for yc in (345, 449):
        n_ = ROUND['pipe']; r0 = ring((4470, yc, 345), 'x', 38, n_); r1 = ring((4588, yc, 345), 'x', 38, n_); r2 = ring((4588, yc, 345), 'x', 31, n_); r3 = ring((4500, yc, 345), 'x', 31, n_)
        tube(rb, [r0, r1], ['chrome'], lambda c: (c[0], yc, 345)); tube(rb, [r1, r2], ['chrome'], lambda c: (c[0] - 50, c[1], c[2]))
        for k in range(n_): rb.face([r2[k], r2[(k + 1) % n_], r3[(k + 1) % n_], r3[k]], 'dark', (0, yc - r2[k][1], 345 - r2[k][2]))
        rb.face(r3, 'dark', (1, 0, 0))
    parts['wing'] = wing_part(); parts['mirror_L'] = mirror_part(1); parts['mirror_R'] = mirror_part(-1)
    def glass_z(x, y):          # the windscreen's height at a place near its foot
        c = CI['sf']; a, b = P[c], P[c + 1]; ya = [q[1] for q in a[:4]]; j = max(k for k in range(3) if ya[k] <= y or k == 0); t = min(max((y - ya[j]) / max(ya[j + 1] - ya[j], 1), 0), 1)
        pa, pb = lerp(a[j], a[j + 1], t), lerp(b[j], b[j + 1], t); return pa[2] + (pb[2] - pa[2]) * (x - pa[0]) / max(pb[0] - pa[0], 1)
    parts['trim'] = trim_part(glass_z)
    wh = parts['wheels'] = Part('wheels', mirror=False)
    for x, y in ((950, 862), (3670, 867)):
        for s in (1, -1): wheel(wh, x, s * y, 326, s)
    for n in ('ws', 'rs', 'qg'): del parts[n]
    door.name = 'door_L'; door.hinge = 'doorL'; parts['door_L'] = parts.pop('door')
    dR = Part('door_R', mirror=False, hinge='doorR'); dR.bm.free(); dR.bm = door.bm.copy(); dR.L = CB.mat_layer(dR.bm)
    for v in dR.bm.verts: v.co.y = -v.co.y
    for f in dR.bm.faces: f.normal_flip()
    parts['door_R'] = dR; parts['bonnet'].hinge = 'bonnet'; parts['boot'].hinge = 'boot'
    for n in ('fender', 'skirt', 'headlamp', 'taillamp'):          # a left and a right part each: one socket a side
        a = parts.pop(n); a.name = n + '_L'; a.mirror = False; parts[a.name] = a; b = Part(n + '_R', mirror=False); b.bm.free(); b.bm = a.bm.copy(); b.L = CB.mat_layer(b.bm)
        for v in b.bm.verts: v.co.y = -v.co.y
        for f in b.bm.faces: f.normal_flip()
        parts[b.name] = b
    parts['_ref'] = ref
    return parts

HINGES = [  # the hinge line a -> b and the angle at full open about it (degrees, the car's numbers, right-hand rule: render/car/hinge.ts)
    {'name': 'doorL', 'kind': 'door', 'a': [1560, 800, 400], 'b': [1578, 770, 900], 'open': 62},
    {'name': 'doorR', 'kind': 'door', 'a': [1560, -800, 400], 'b': [1578, -770, 900], 'open': -62},
    {'name': 'bonnet', 'kind': 'bonnet', 'a': [1335, -600, 966], 'b': [1335, 600, 966], 'open': 48},
    {'name': 'boot', 'kind': 'boot', 'a': [4050, 600, 1022], 'b': [4050, -600, 1022], 'open': 62}]
ORDER = ['body', 'bonnet', 'boot', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR', 'grille', 'headlamp_L', 'headlamp_R', 'taillamp_L', 'taillamp_R',
         'wing', 'mirror_L', 'mirror_R', 'trim', 'wheels']
# the base chassis is `body` (+ `trim`); every other object sits in a socket a tuning kit may fill with its own part (docs/systems/136)
SOCKETS = {'bonnet': 'bonnet', 'boot': 'boot', 'door_L': 'doorL', 'door_R': 'doorR', 'fender_L': 'fenderL', 'fender_R': 'fenderR', 'skirt_L': 'skirtL', 'skirt_R': 'skirtR', 'bumperF': 'bumperF', 'bumperR': 'bumperR',
           'grille': 'grille', 'headlamp_L': 'headlampL', 'headlamp_R': 'headlampR', 'taillamp_L': 'taillampL', 'taillamp_R': 'taillampR', 'wing': 'wing', 'mirror_L': 'mirrorL', 'mirror_R': 'mirrorR', 'wheels': 'wheels'}
COLOUR = {'paint': (0.62, 0.63, 0.65), 'glass': (0.10, 0.13, 0.16), 'rubber': (0.03, 0.03, 0.03), 'chrome': (0.78, 0.79, 0.80), 'lamp': (0.86, 0.87, 0.88), 'dark': (0.07, 0.07, 0.08), 'painted': (0.25, 0.25, 0.27), 'lens': (0.75, 0.80, 0.84)}
_M = {}
def material(n):
    if n in _M: return _M[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = COLOUR[n] + (1,)
    b.inputs['Roughness'].default_value = 0.5 if n in ('glass', 'chrome') else 0.7; b.inputs['Metallic'].default_value = 0.8 if n == 'chrome' else 0.0; _M[n] = m; return m

SHARP = 38.0          # two faces meeting at more than this: a crease (the corner normals split); less: one smooth panel
BEVEL = 4.5           # the close-up model: the width of the bevel that takes a visible crease's place (mm)
CAGE_PARTS = ('body', 'bonnet', 'boot', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R')
def reference(parts):
    """the smooth reference the cage's panels take their shading normals from: the whole skin in one piece (no gaps, no
    flanges, no pockets), its creases kept, subdivided twice. -> (tree, verts, triangles, the triangles' corner normals)"""
    from mathutils.bvhtree import BVHTree
    bm = parts['_ref'].bm.copy(); bm.normal_update()
    for v in bm.verts:
        if abs(v.co.y) < 1.0: v.co.y = 0.0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02); bm.normal_update(); cr = bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        fl = e.link_faces; mid = abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05
        hard = (len(fl) != 2 and not mid) or (len(fl) == 2 and math.degrees(fl[0].normal.angle(fl[1].normal, 0)) > SHARP); e[cr] = 1.0 if hard else 0.0; e.smooth = not hard
    me = bpy.data.meshes.new('ref'); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('ref', me); bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new('mirror', 'MIRROR'); md.use_axis = (False, True, False); md.use_clip = True; md.merge_threshold = 0.05
    sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = sd.render_levels = 2; sd.boundary_smooth = 'PRESERVE_CORNERS'
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); cn = m.corner_normals
    V = [v.co.copy() for v in m.vertices]; T = [tuple(t.vertices) for t in m.loop_triangles]; CN = [[cn[l].vector.copy() for l in t.loops] for t in m.loop_triangles]
    e.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return BVHTree.FromPolygons(V, T), V, T, CN
def clean_normals(me, ref, reach=30.0, turn=30.0):
    """the mesh's corner normals taken from the reference wherever a paint or glass face lies on the skin (within `reach` mm and
    `turn` degrees of it): one smooth field across panel gaps, flat where the skin is flat; elsewhere its own stay"""
    from mathutils.interpolate import poly_3d_calc
    tree, V, T, CN = ref; cn = me.corner_normals; out = [c.vector.copy() for c in cn]; lim = math.cos(math.radians(turn)); ok = (SLOTS.index('paint'), SLOTS.index('glass'))
    for pg in me.polygons:
        if pg.material_index not in ok: continue
        for l in pg.loop_indices:
            v = me.vertices[me.loops[l].vertex_index].co; loc, _, i, d = tree.find_nearest(v + (pg.center - v) * 0.2, reach)
            if i is None: continue
            w = poly_3d_calc([V[k] for k in T[i]], loc); n = (CN[i][0] * w[0] + CN[i][1] * w[1] + CN[i][2] * w[2]).normalized()
            if n.dot(pg.normal) > lim: out[l] = n
    me.normals_split_custom_set([tuple(n) for n in out])
def bevel(bm):
    """the close-up model's only addition to the race cage: a visible crease between two painted faces becomes a narrow bevel
    (one face wide), shaded smooth into both: a rounded edge by its normals. Nothing is subdivided"""
    E = []
    for e in bm.edges:
        fl = e.link_faces
        if len(fl) != 2 or e.smooth or fl[0].material_index != 0 or fl[1].material_index != 0 or e.calc_length() < 30: continue
        if SHARP < math.degrees(fl[0].normal.angle(fl[1].normal, 0)) <= 110: E.append(e)
    if not E: return
    r = bmesh.ops.bevel(bm, geom=E, offset=BEVEL, offset_type='OFFSET', segments=1, profile=0.5, affect='EDGES', clamp_overlap=True)
    for f in r['faces']:
        f.smooth = True; f.material_index = 0
        for e in f.edges: e.smooth = True

def objects(parts, lod='race', pose=None):
    """the parts as Blender objects, finished meshes: the mirrored ones made whole, creases (over SHARP degrees, or a change of
    material) split, weighted normals, the cage's panels' normals cleaned against the smooth reference; the close-up model
    the same cage with its visible creases bevelled. pose: {hinge: 0..1}"""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    ref = reference(parts); out = {}
    for n in ORDER:
        p = parts[n]; bm = p.bm.copy(); bm.normal_update(); L = CB.mat_layer(bm)
        if p.mirror:          # the half meets its mirror image on the centre plane: nothing lies in that plane
            for v in bm.verts:
                if abs(v.co.y) < 1.0: v.co.y = 0.0
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.y == 0.0 for v in f.verts)], context='FACES')
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02); bm.normal_update()
        for f in bm.faces: f.material_index = SLOTS.index(f[L].decode() or 'paint'); f.smooth = True
        for e in bm.edges:
            fl = e.link_faces
            e.smooth = len(fl) != 2 or not (math.degrees(fl[0].normal.angle(fl[1].normal, 0)) > SHARP or fl[0].material_index != fl[1].material_index)
        if lod == 'close' and n != 'wheels': bevel(bm); bm.normal_update()
        me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(ob)
        for m in SLOTS: me.materials.append(material(m))
        if p.mirror: md = ob.modifiers.new('mirror', 'MIRROR'); md.use_axis = (False, True, False); md.use_clip = True; md.merge_threshold = 0.05
        wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 60; wn.mode = 'FACE_AREA_WITH_ANGLE'
        dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); ob.modifiers.clear(); ob.data = me2; bpy.data.meshes.remove(me); me2.name = n
        if n in CAGE_PARTS: clean_normals(me2, ref)
        ob['hinge'] = p.hinge or ''; out[n] = ob
    S = Matrix.Diagonal((1, -1, 1, 1))
    for h in HINGES:
        t = (pose or {}).get(h['name'], 0)
        if not t: continue
        a, b = Vector(h['a']), Vector(h['b']); R = Matrix.Translation(a) @ Matrix.Rotation(math.radians(h['open'] * t), 4, (b - a).normalized()) @ Matrix.Translation(-a)
        for n, ob in out.items():
            if ob['hinge'] == h['name']: ob.matrix_world = S @ R @ S
    bpy.context.view_layer.update(); return out

def skinned(objs, picture):
    """the objects with their modifiers made real and the car's picture on them (each face laid by n33_atlas.place), for Blender's pictures"""
    img = bpy.data.images.load(picture, check_existing=True); dg = bpy.context.evaluated_depsgraph_get(); mats = {}
    def mat(n):
        if n in mats: return mats[n]
        m = bpy.data.materials.new(n + '_skin'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.6
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
        mix.inputs[1].default_value = (1, 1, 1, 1) if n == 'painted' else COLOUR[n] + (1,); nt.links.new(t.outputs['Color'], mix.inputs[2]); nt.links.new(mix.outputs['Color'], b.inputs['Base Color']); mats[n] = m; return m
    for n, ob in objs.items():
        me = ob.data
        for k, m in enumerate(SLOTS): me.materials[k] = mat(m)
        uvl = me.uv_layers.new(name='skin') if not me.uv_layers else me.uv_layers[0]
        for p in me.polygons:
            c = (p.center.x, -p.center.y, p.center.z); nv = (p.normal.x, -p.normal.y, p.normal.z)
            for l in p.loop_indices: v = me.vertices[me.loops[l].vertex_index].co; uvl.data[l].uv = AT.uv(n, SLOTS[p.material_index], nv, c, (v.x, -v.y, v.z))
    bpy.context.view_layer.update(); return objs

def tri_counts(objs):
    out = {}
    for n, ob in objs.items(): ob.data.calc_loop_triangles(); out[n] = len(ob.data.loop_triangles)
    return out

# ------------------------------------------------------------------------------------------------ export (pkg2)
STYLE = {'length': 0.93, 'wheelbase': 0.96, 'height': 0.95, 'width': 1.0, 'drop': 15.0}
LEN, WB, ROOF, BELT = 4640.0, 2720.0, 1362.0, 930.0
def stylizer(S):
    """FR Legends' proportions as one transform of the finished car (docs/systems/141; the factors a car's own): shorter, most
    of it out of the overhangs, and lower, most of it out of the greenhouse, with the body `drop` mm lower on its wheels. The
    wheel arches are carried whole (no stretch along the car inside an arch's span, none in height under the belt), so arches
    and wheels keep their size and every round lamp stays round; the width is the car's. -> sx, sz, kx, kz (the maps and
    their slopes); the wheels take sx only"""
    if not S: one = lambda v: 1.0; return (lambda x: x), (lambda z: z), one, one
    f0, f1, r0, r1 = ARCH_F[0] - ARCH_F[2], ARCH_F[0] + ARCH_F[2], ARCH_R[0] - ARCH_R[2], ARCH_R[0] + ARCH_R[2]
    b = 1 - WB * (1 - S['wheelbase']) / (r0 - f1); a = 1 - (LEN * (1 - S['length']) - WB * (1 - S['wheelbase'])) / (f0 + LEN - r1)
    xs = [0.0, f0, f1, r0, r1, LEN]; ks = [a, 1.0, b, 1.0, a]; X0 = [0.0]
    for i in range(5): X0.append(X0[-1] + (xs[i + 1] - xs[i]) * ks[i])
    seg = lambda x: max(i for i in range(5) if x >= xs[i] or i == 0)
    sx = lambda x: X0[seg(x)] + (x - xs[seg(x)]) * ks[seg(x)]; kx = lambda x: ks[seg(x)]
    d = S.get('drop', 0.0); k = (ROOF * S['height'] - (BELT - d)) / (ROOF - BELT)
    sz = lambda z: z - d if z <= BELT else BELT - d + (z - BELT) * k; kz = lambda z: 1.0 if z <= BELT else k
    return sx, sz, kx, kz

def export(out_dir, texture=None, style=STYLE):
    """render/car/pkg.ts's package: car.json (parts: name, file, mat, hinge, socket; hinges: name, a, b, open; close: the same
    for the close-up model; sockets; stylize) and one file a part and material (positions, normals, uvs, indices; the car's
    numbers). The picture's uvs are laid on the car as measured; the stylized proportions are put on last"""
    sx, sz, kx, kz = stylizer(style); wy = (style or {}).get('width', 1.0); SP = lambda q, wheel=False: [round(sx(q[0]), 1), round(q[1] * wy, 1), round(q[2] if wheel else sz(q[2]), 1)]
    os.makedirs(out_dir, exist_ok=True); doc = {'version': 2, 'car': 'n33', 'units': 'mm', 'axes': 'x back from the nose, y to the car\'s left, z up', 'length': round(sx(LEN) - sx(0)), 'materials': SLOTS,
        'hinges': [dict(h, a=SP(h['a']), b=SP(h['b'])) for h in HINGES], 'parts': [], 'close': {'parts': []},
        'hubs': {k: SP(v, True) for k, v in {'FL': [950, 740, 326], 'FR': [950, -740, 326], 'RL': [3670, 745, 326], 'RR': [3670, -745, 326]}.items()},
        'slots': {'plateF': {'at': SP([14, 0, 464]), 'n': [-1, 0, 0], 'w': 330, 'h': 165}, 'plateR': {'at': SP([4622, 0, 486]), 'n': [1, 0, 0], 'w': 330, 'h': 165}},
        'sockets': {}, 'stylize': ({k: style[k] for k in ('length', 'wheelbase', 'height', 'width', 'drop')} if style else None), 'budget': {}}
    for o, sk in SOCKETS.items(): doc['sockets'][sk] = {'object': o, 'parts': []}
    for lod in ('race', 'close'):
        objs = objects(build(lod == 'close'), lod); budget = {}
        for n in ORDER:
            ob = objs[n]; me = ob.data; me.calc_loop_triangles(); cn = me.corner_normals; wheel = n == 'wheels'
            for mi, mat in enumerate(SLOTS):
                idx = {}; pos = []; nor = []; uvs = []; ind = []
                for t in me.loop_triangles:
                    if t.material_index != mi: continue
                    tri = []; pg = me.polygons[t.polygon_index]; pc = (pg.center.x, -pg.center.y, pg.center.z); pn = (pg.normal.x, -pg.normal.y, pg.normal.z); ax, az = kx(pc[0]), (1.0 if wheel else kz(pc[2]))
                    for l in t.loops:
                        c = me.vertices[me.loops[l].vertex_index].co; nv = cn[l].vector; w = AT.uv(n, mat, pn, pc, (c.x, -c.y, c.z)); w = [round(w[0], 5), round(w[1], 5)]; k = (me.loops[l].vertex_index, round(nv.x, 2), round(nv.y, 2), round(nv.z, 2), w[0], w[1]); i = idx.get(k)
                        if i is None:
                            i = idx[k] = len(pos) // 3; pos += SP((c.x, -c.y, c.z), wheel); ns = Vector((nv.x / ax, -nv.y / wy, nv.z / az)).normalized(); nor += [round(ns.x, 3), round(ns.y, 3), round(ns.z, 3)]; uvs += w
                        tri.append(i)
                    ind += [tri[0], tri[2], tri[1]]           # Y is turned over: so is the winding
                if not ind: continue
                name = n if mat == 'paint' else n + '_' + mat; fn = '%s_%s.json' % (lod, name)
                json.dump({'positions': pos, 'normals': nor, 'uvs': uvs, 'indices': ind}, open(os.path.join(out_dir, fn), 'w'), separators=(',', ':'))
                ent = {'name': name, 'file': fn, 'mat': mat if texture or mat != 'painted' else 'dark', 'tris': len(ind) // 3}
                if ob['hinge']: ent['hinge'] = ob['hinge']
                if n in SOCKETS: ent['socket'] = SOCKETS[n]
                if lod == 'race' and n in SOCKETS: doc['sockets'][SOCKETS[n]]['parts'].append(name)
                if wheel: ent['placeholder'] = True
                (doc['parts'] if lod == 'race' else doc['close']['parts']).append(ent); budget[n] = budget.get(n, 0) + len(ind) // 3
        doc['budget'][lod] = dict(budget, total=sum(v for k, v in budget.items() if k != 'wheels'))
    if texture: doc['texture'] = texture
    keep = {p['file'] for p in doc['parts'] + doc['close']['parts']} | {'car.json', texture}
    for fn in os.listdir(out_dir):
        if fn not in keep and (fn.startswith('race_') or fn.startswith('close_')): os.remove(os.path.join(out_dir, fn))          # part files of an older split
    json.dump(doc, open(os.path.join(out_dir, 'car.json'), 'w'), indent=1); return doc

if __name__ == '__main__':
    parts = build(); objs = objects(parts); c = tri_counts(objs); print('race', c, 'total without wheels', sum(v for k, v in c.items() if k != 'wheels'))
    PKG = os.environ.get('N33_OUT') or os.path.join(ROOT, 'render', 'car', 'n33', 'pkg2')          # N33_REAL=1: the car as measured (no stylized proportions)
    if '--export' in sys.argv: AT.paint(os.path.join(PKG, 'atlas.png')); d = export(PKG, 'atlas.png', None if os.environ.get('N33_REAL') else STYLE); print(json.dumps(d['budget']))
    if '--sheet' in sys.argv:
        import n33_block_sheet; n33_block_sheet.sheet(sys.modules['__main__'], parts)
