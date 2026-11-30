# The N33 coupe (stock GT-R trim), rebuilt from scratch by the method proven on the E46 (docs/systems/139 §2-3b, §2-3d;
# docs/decisions.md 2026-11-30 "블렌더 차 형상 규칙"; docs/systems/141 lamp recipe and part split).
# Every number is the car's (mm: x back from the nose, y to the car's LEFT, z up). Heights and the body's lines come from
# the side plate (docs/reference/bnr33/plates/side.png, measured every 50 mm), widths from the plan plate, the face from
# the front plate with its heights + FZ (the side plate and the front plate differ by 48 mm at the nose; the side plate is
# the one fitted on the hubs and the roof, and the rear plate agrees with it), the tail from the rear plate.
# Method (carlib/block.py): one planned quad cage (rows run along the feature lines, columns across them), panels cut along
# the cage's own loops (gap + return flange), openings as rounded outlines joined to their block of the grid (no booleans,
# nothing subdivided), lamps by the recipe (dark case, shallow bright bowls, separate crowned lenses). The model is made at
# the real proportions (the plates are checked against that); the FR Legends proportions are one transform at export.
#   python tools/blender/cars/n33v2_block.py [--sheet] [--export]        N33_REAL=1: export the real proportions
import bpy, bmesh, math, json, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from carlib import body as CB
from carlib import block as K
from carlib.block import Part, pl, row, lerp, mid
import n33v2_atlas as AT
GAP = 2.0            # each panel edge pulled back by this: a 4 mm gap
FZ = 48.0            # the front plate's heights + this agree with the side plate

# ------------------------------------------------------------------------------------------------ the cage's lines
# rows run along the car: 0 centre line, 1 and 2 across the screens / roof / deck, 3 the bonnet's shut line / the windscreen's
# side edge / the roof rail / the C-pillar's edge / the boot's shut line, 4 the wing's crest / the side glass's upper edge /
# behind the quarter glass the rear wing's deck line, 5 the belt line, 6 the shoulder's roll, 7 the waist crease (the widest
# line, over the arches the flares' top), 8 the bumpers' seam level (the arches' upper corners), 9 a line midway, 10 the
# lower character line, 11 the door's bottom, 12 the skirt's bottom, 13 turned under
Z0 = pl([(112, 754), (245, 811), (331, 841), (436, 869), (540, 888), (694, 910), (948, 953), (1142, 969), (1287, 981), (1420, 985), (2075, 1313), (2140, 1332), (2200, 1343), (2270, 1351), (2400, 1359),
         (2500, 1361), (2650, 1362), (2790, 1360), (2950, 1351), (3100, 1335), (3222, 1318), (3400, 1255), (3670, 1151), (3950, 1052), (4034, 1026), (4100, 1016), (4250, 1012), (4405, 1002), (4450, 962)])
Y1 = pl([(1250, 434), (1320, 436), (1432, 420), (2080, 330), (2500, 320), (3232, 320), (4025, 300), (4450, 330)])
Y2 = pl([(1250, 590), (1400, 590), (1480, 560), (2060, 440), (2500, 430), (3100, 440), (3270, 484), (3550, 560), (3800, 575), (3990, 480), (4100, 450), (4450, 450)])
R3 = row([(290, 658, 748), (600, 695, 826), (950, 714, 897), (1250, 714, 929), (1542, 693, 952), (1620, 662, 960), (1800, 607, 1078), (1950, 561, 1177), (2060, 528, 1250), (2100, 519, 1279),
          (2160, 517, 1305), (2200, 516, 1317), (2280, 513, 1332), (2500, 508, 1349), (2790, 507, 1347), (2955, 511, 1333), (3100, 517, 1310), (3215, 533, 1292), (3300, 548, 1252),
          (3400, 575, 1205), (3500, 597, 1158), (3600, 614, 1112), (3700, 628, 1068), (3800, 637, 1042), (3950, 643, 1032), (4250, 618, 1008), (4405, 606, 1000), (4450, 606, 958)])
R5 = row([(400, 815, 722), (600, 750, 808), (950, 767, 880), (1250, 766, 912), (1601, 746, 936), (1689, 741, 936), (2200, 741, 939), (2500, 741, 945), (2860, 740, 953), (3200, 738, 959),
          (3441, 735, 963), (3670, 732, 961), (3950, 716, 958), (4250, 668, 949), (4440, 655, 935)])
_R4F = row([(330, 775, 750), (600, 733, 814), (950, 752, 885), (1250, 752, 917), (1601, 745, 940), (1680, 740, 940)])
_R4Z = pl([(1680, 940), (1750, 993), (1870, 1080), (2050, 1208), (2125, 1253), (2200, 1283), (2250, 1296), (2300, 1301), (2400, 1308), (2500, 1312), (2600, 1313), (2700, 1310), (2792, 1304),
           (2850, 1297), (2900, 1289), (2960, 1277), (3000, 1265), (3050, 1247), (3110, 1219), (3150, 1198), (3200, 1168), (3250, 1135), (3300, 1098), (3360, 1054), (3400, 1021), (3441, 995)])
_LEAN = pl([(1680, 0.52), (2200, 0.52), (2500, 0.56), (2790, 0.60), (3100, 0.60), (3441, 0.62)])          # the side glass's lean: mm inward a mm of height (plan)
# behind the quarter glass row 4 is the rear wing's deck line: from the glass's rear corner (z 995) it runs level to the
# tail, placed on a round arc between the boot's shut line (row 3) and the belt (row 5), so the deck rolls over into the
# side in one convex sweep (no step, no groove). Its share of the arc grows from the glass corner to the full roll by x 3750
_R4T = pl([(3441, 995), (3600, 1000), (3800, 1002), (3950, 998), (4250, 976), (4450, 950)])
def _r4(x):
    if x < 1680: return _R4F[0](x), _R4F[1](x)
    if x <= 3441: return R5[0](x) - _LEAN(x) * (_R4Z(x) - R5[1](x)), _R4Z(x)
    y3, z3, y5, z5 = R3[0](x), R3[1](x), R5[0](x), R5[1](x)
    z = min(max(_R4T(x), z5 + 8), z3 - 8); t = (z3 - z) / (z3 - z5)          # where the level line crosses the section
    s = 1 - math.sqrt(max(1 - t, 0.0))          # the arc y = y5 - (y5 - y3) (1 - t)^2 ... set as a quarter round: out early, then down
    return y3 + (y5 - y3) * (1 - (1 - t) ** 2), z
R4 = (lambda x: _r4(x)[0], lambda x: _r4(x)[1])
R6 = row([(447, 832, 698), (600, 845, 765), (950, 858, 832), (1250, 840, 866), (1601, 805, 900), (2200, 803, 905), (2860, 804, 912), (3441, 820, 918), (3677, 845, 915), (3950, 826, 912), (4250, 760, 905), (4447, 698, 885)])
# (the shoulder's roll sits a few mm in from the plan's reading over the door and behind the rear arch, 6..10 mm: the face down
#  to the waist crease then turns up at least 20 degrees the whole way, one band tone from the front wing to the tail)
R7 = row([(463, 838, 677), (600, 884, 728), (950, 889, 768), (1250, 877, 774), (1560, 848, 780), (2200, 848, 780), (2850, 848, 783), (3100, 864, 785), (3400, 883, 786), (3677, 889, 786), (3950, 875, 785), (4250, 804, 780), (4405, 765, 784), (4458, 735, 790)])
Z8 = pl([(455, 634), (703, 630), (1213, 630), (1531, 625), (2870, 622), (3413, 599), (3941, 599), (4405, 600)])
Z9 = pl([(1297, 528), (1533, 528), (2835, 520), (3348, 510), (4405, 510)])
Z10 = pl([(1337, 432), (2797, 440), (3325, 458), (4405, 458)])
ZLOW = {11: 336.0, 12: 255.0, 13: 236.0}; DROP = {8: 2.0, 9: 3.0, 10: 5.0, 11: 12.0, 12: -10.0, 13: 70.0}          # 11 -> 12: the side skirt, tucked under the door and standing out at its foot
ARCH_F = (958.0, 332.0, 392.0); ARCH_R = (3677.0, 335.0, 373.0)         # centre x, z, radius of the openings (side plate)
LIP = 22.0          # the flare's face from the opening's line out to the lip
def arch(A, deg): return A[0] - A[2] * math.cos(math.radians(deg)), A[1] + A[2] * math.sin(math.radians(deg))
def ring_at_z(A, z, back):
    dx = math.sqrt(max(A[2] ** 2 - (z - A[1]) ** 2, 0.0)); return A[0] + (dx if back else -dx)

# ------------------------------------------------------------------------------------------------ the head lamp's outline
# front plate (+FZ): inner end y 309 (foot) .. 333 (top) along the grille's slanted pillar, the top edge z 757..764 (the
# bonnet's leading edge over it), the outer end round at y 773; side plate: the lamp wraps round the corner back to x 392
# (its top falling to z 705), its foot z 652..655. In plan its face runs X(y) (plan plate, at z 650) and leans back 23
# degrees (side plate: the face's foot ahead of its head)
X_HL = pl([(307, 100), (420, 127), (520, 156), (658, 238), (775, 292), (815, 382), (838, 455)])
RAKE = 0.42
def hlx(y, z): return X_HL(y) + RAKE * (z - 650) * min(max((815 - y) / 40, 0), 1)          # the wrapped end stands upright
def hp(y, z): return (hlx(y, z), y, z)
# the bonnet's leading edge (its grid's first column): over the grille, then along the lamp's top
BLEAD = [(112.0, 0.0, 754.0), (118.0, 150.0, 755.0), (134.0, 300.0, 756.0), hp(420, 763), hp(540, 764), hp(656, 760)]
def blead_at(y):
    for a, b in zip(BLEAD, BLEAD[1:]):
        if a[1] <= y <= b[1]: return lerp(a, b, (y - a[1]) / (b[1] - a[1]))
    return BLEAD[-1]
# the wing's leading edge round the lamp's outer end and the wrapped end (cage column 'lead', rows 3..8)
LEAD = {3: hp(656, 760), 4: hp(760, 737), 5: hp(815, 712), 6: hp(834, 690), 7: hp(838, 668), 8: hp(838, 650)}          # side plate: the wrap's top falls to z 705 at x 423, its end x 455
HL_OUT = [hp(309, 637), hp(321, 695), blead_at(333), BLEAD[3], BLEAD[4], LEAD[3], LEAD[4], LEAD[5], LEAD[6], LEAD[7], LEAD[8],
          hp(826, 651), hp(800, 652), hp(735, 651), hp(640, 647), hp(540, 643), hp(420, 640)]          # inner foot, up, along the top, round the end, back along the foot
AT.set_lamp(HL_OUT, X_HL)
LAMP_TOP = [BLEAD[2]] + HL_OUT[3:11]          # every edge over the lamp's top and round its end (the bonnet's from y 300: its first edge runs over the lamp's inner top corner)

# ------------------------------------------------------------------------------------------------ the cage
COLS = [('lead', {3: 0}), ('n1', {0: 250, 2: 290, 3: 380, 4: 500, 5: 530, 6: 550, 8: 560}), ('f1', {0: 420, 3: 520, 4: 600, 5: 630, 8: 640}),
        ('a0', {0: 640, 4: 640, 7: 660}), ('a1', {0: 760}), ('a2', {0: 870}), ('a3', {0: 958}), ('a4', {0: 1050}), ('a5', {0: 1150}), ('a6', {0: 1250, 7: 1240}),
        ('br', {0: 1306, 1: 1320, 2: 1400, 3: 1542, 4: 1545, 5: 1545, 6: 1530, 7: 1490, 8: 1475, 10: 1480, 11: 1500}),
        ('sf', {0: 1420, 1: 1432, 2: 1480, 3: 1620, 4: 1601, 5: 1601, 6: 1585, 7: 1545, 8: 1531, 9: 1533, 10: 1540, 11: 1575}),
        ('sa', {0: 1530, 1: 1540, 2: 1570, 3: 1690, 4: 1680}), ('s1', {0: 1750, 1: 1758, 2: 1775, 3: 1850, 4: 1870}), ('st', {0: 2075, 1: 2080, 2: 2082, 3: 2100, 4: 2125}),
        ('ra', {0: 2140, 3: 2160, 4: 2200}), ('rb', {0: 2270, 3: 2280, 4: 2300}), ('r1', {0: 2500}),
        ('bp', {0: 2700, 3: 2705, 4: 2716, 5: 2782, 6: 2600, 7: 2600, 8: 2620, 9: 2630, 10: 2640, 11: 2640}),          # the black B-pillar trim's front edge (side plate: 2718 at its head, 2782 at the belt)
        ('dr', {0: 2790, 4: 2790, 5: 2860, 6: 2880, 7: 2893, 8: 2870, 9: 2835, 10: 2797, 11: 2715}), ('q0', {0: 2950, 3: 2955, 4: 2960, 5: 3000, 7: 3000, 11: 2950}), ('q1', {0: 3100, 4: 3110, 5: 3100}),
        ('gt', {0: 3222, 1: 3232, 2: 3270, 3: 3290, 4: 3250, 5: 3290, 6: 3230, 8: 3200}),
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
OVER = {('qt', 4): (3428, 716, 995)}           # the quarter glass's rear corner, cut off as its rounding is
TE = [(0, 962), (330, 960), (450, 959), (606, 958), (634, 950), (655, 935), (725, 885), (735, 790), (740, 697)] + [(740, 697)] * 5          # the tail's corner column: on the tail's surface (tp)
_TXC = pl([(697, 4500), (757, 4498), (835, 4480), (914, 4458), (962, 4450)])
def tp(y, z): return (_TXC(z) - 45.0 * (min(abs(y), 760) / 744.0) ** 2.5, y, z)           # the quarter glass's rear corner, cut off as its rounding is
for r, q in LEAD.items(): OVER[('lead', r)] = q
ARCHPTS = {}
for k, deg in enumerate([49.5, 63, 77, 90, 103, 117, 130.5]): ARCHPTS[('a%d' % k, 8)] = arch(ARCH_F, deg)
for r, deg in zip((9, 10, 11, 12), (150, 165.2, 179.4, 191.3)): ARCHPTS[('a6', r)] = arch(ARCH_F, deg)
for n, deg in zip(('qt', 'b1', 'b2', 'b3', 'b4', 'b5', 'b6'), (45, 60, 75, 90, 105, 120, 135)): ARCHPTS[(n, 8)] = arch(ARCH_R, deg)
for r, deg in zip((9, 10, 11, 12), (28, 19.3, 0.2, -12.4)): ARCHPTS[('qt', r)] = arch(ARCH_R, deg)
for r, deg in zip((9, 10, 11), (152, 160.7, 179.8)): ARCHPTS[('b6', r)] = arch(ARCH_R, deg)          # behind the arch the body runs down to the sill line
for r, z in zip((8, 9, 10, 11), (700, 505, 440, 336)): OVER[('bs', r)] = (4405, R7[0](4405) - (2, 3, 5, 12)[r - 8], z)          # the rear bumper's side seam (x 4405, side plate)
NR = 14
def cage_point(c, r):
    n = COLS[c][0]
    if n == 'te': y, z = TE[r]; return tp(y, z)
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
P = [[cage_point(c, r) if not (COLS[c][0] == 'lead' and r < 3) else None for r in range(NR)] for c in range(len(COLS))]

def cell(i, j):
    """which part a cage cell belongs to, and its material"""
    I = lambda a, b: CI[a] <= i < CI[b]
    if j <= 2:
        if I('lead', 'br'): return None           # the bonnet: its own grid
        if I('br', 'sf'): return 'body', 'dark'
        if I('sf', 'st'): return 'ws', 'glass'
        if I('st', 'gt'): return 'body', 'paint'
        if I('gt', 'b6'): return ('rs', 'glass') if j < 2 else ('body', 'paint')
        return 'boot', 'paint'
    if j == 3: return ('fender' if I('lead', 'sf') else 'body'), 'paint'
    if j == 4:
        if I('lead', 'sf'): return 'fender', 'paint'
        if I('sf', 'sa'): return 'door', 'dark'           # the mirror's sail in the glass's front corner
        if I('sa', 'bp'): return 'door', 'glass'
        if I('bp', 'dr'): return 'door', 'dark'           # the B-pillar trim: on the door's frame, behind its glass
        if I('dr', 'qt'): return 'qg', 'glass'
        return 'body', 'paint'
    if j <= 10:
        if I('sf', 'dr'): return 'door', 'paint'
        if I('lead', 'a6'): return ('fender', 'paint') if j <= 7 else None
        if I('a6', 'sf'): return 'fender', 'paint'
        if I('qt', 'b6'): return ('body', 'paint') if j <= 7 else None
        if I('b6', 'bs'): return 'body', 'paint'          # behind the arch down to the sill line (row 11)
        if I('bs', 'te'): return ('body', 'paint') if j <= 7 else None          # the rear bumper below row 8, behind its seam
        return 'body', 'paint'
    return ('skirt', 'paint') if I('a6', 'qt') else None          # the side skirt: its own panel under the door, arch to arch

# the named character lines kept as creases whatever their angle: the waist crease, the lower character line
def _polyline(r, c0, c1): return [P[c][r] for c in range(CI[c0], CI[c1] + 1) if P[c][r]]
CREASES = [_polyline(7, 'n1', 'te'), _polyline(10, 'a6', 'qt'), _polyline(5, 'sf', 'qt'), _polyline(6, 'sf', 'te'), _polyline(4, 'qt', 'bs')]          # behind the quarter glass row 4 (the rear wing's deck line, where the deck rolls down to the side): a crease, so the sail above it shades as one tone          # row 6, the shoulder over the waist: a crease the whole way (on the door it was one by its angle, over the rear wing not: a tone patch)
def _near(v, line, tol=3.0):
    x, y, z = v.co.x, abs(v.co.y), v.co.z
    for a, b in zip(line, line[1:]):
        if min(a[0], b[0]) - 2 <= x <= max(a[0], b[0]) + 2:
            t = min(max((x - a[0]) / (b[0] - a[0]) if abs(b[0] - a[0]) > 1e-6 else 0.5, 0), 1)
            if abs(a[1] + (b[1] - a[1]) * t - y) < tol + 1.5 and abs(a[2] + (b[2] - a[2]) * t - z) < tol: return True
    return False
def _onpoly(v, line, tol):
    """v within tol mm of the polyline (either side: |y|)"""
    q = Vector((v.co.x, abs(v.co.y), v.co.z))
    for a, b in zip(line, line[1:]):
        a, b = Vector(a), Vector(b); d = b - a; t = min(max((q - a).dot(d) / max(d.length_squared, 1e-9), 0), 1)
        if (a + d * t - q).length < tol: return True
    return False
SHELF = []          # the front bumper's shelf edge under the head lamps (row 1), set by front_bumper(): a crease, so the shelf shades as one flat step
def crease(e): return any(_near(e.verts[0], L) and _near(e.verts[1], L) for L in CREASES) or bool(SHELF and _onpoly(e.verts[0], SHELF, 1.0) and _onpoly(e.verts[1], SHELF, 1.0))

# ------------------------------------------------------------------------------------------------ the bonnet
BT = [0.0, 0.229, 0.457, 0.640, 0.823, 1.0]          # across it: shares of the way to its shut line (at its leading edge: y 0, 150, 300, 420, 540, 656)
BCOLS = ['lead', 'n1', 'f1', 'a0', 'a2', 'a4', 'a6', 'br']          # the bonnet is nearly flat along the car: every other column over the arch
def bonnet_grid():
    """the bonnet's own grid: across it the centre line to its shut line (the cage's row 3), along it the wing's columns.
    Its leading edge runs over the grille and the lamps (BLEAD); behind it each column bows back toward its shut point"""
    G = []
    for n in BCOLS:
        if n == 'lead': G.append(list(BLEAD)); continue
        s = P[CI[n]][3]; x0 = colx(CI[n], 0); z0 = Z0(x0); col = []
        for t in BT: col.append((x0 + (s[0] - x0) * t ** 2.2, s[1] * t, z0 + (s[2] - z0) * t * t))
        G.append(col)
    return G

# ------------------------------------------------------------------------------------------------ openings
def tri_area(a, b, c): return (Vector(b) - Vector(a)).cross(Vector(c) - Vector(a)).length / 2
def zip_band(p, A, Bq, mat, hint, closed):
    """K.zipper without the slivers: triangles under 1 mm2 skipped"""
    na, nb = len(A), len(Bq)
    if closed:
        k0 = min(range(nb), key=lambda k: sum((A[0][i] - Bq[k][i]) ** 2 for i in range(3))); Bq = Bq[k0:] + Bq[:k0]; ea, eb = na, nb; ia = lambda i: i % na; ib = lambda j: j % nb
    else: ea, eb = na - 1, nb - 1; ia = lambda i: min(i, na - 1); ib = lambda j: min(j, nb - 1)
    i = j = 0
    while i < ea or j < eb:
        if j >= eb or (i < ea and (i + 1) * eb <= (j + 1) * ea): t = [A[ia(i)], A[ia(i + 1)], Bq[ib(j)]]; i += 1
        else: t = [A[ia(i)], Bq[ib(j + 1)], Bq[ib(j)]]; j += 1
        if tri_area(*t) > 1.0: p.face(t, mat, hint)
def rrect(c0, c1, r0, r1, rad, n=3, slant=0.0):
    """a rounded rectangle in a chart's (a, b) numbers: a c0..c1, b r0..r1 (b up), corner radius rad (or 4 radii: top
    inner, top outer, bottom outer, bottom inner), n points a corner; slant: the outer side leans by this a mm of height.
    From the top inner corner along the top toward +a, down the outer side, back along the foot, up the inner side"""
    R = tuple(rad) if isinstance(rad, (tuple, list)) else (rad,) * 4; sl = lambda b: slant * (b - r0); out = []
    for (cx, cy), r, a0 in (((c0 + R[0], r1 - R[0]), R[0], 180), ((c1 - R[1] + sl(r1), r1 - R[1]), R[1], 90), ((c1 - R[2], r0 + R[2]), R[2], 0), ((c0 + R[3], r0 + R[3]), R[3], -90)):
        for m in range(n + 1):
            a = math.radians(a0 - 90 * m / n); q = (cx + r * math.cos(a), cy + r * math.sin(a))
            if not out or abs(q[0] - out[-1][0]) + abs(q[1] - out[-1][1]) > 0.5: out.append(q)
    if abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) < 0.5: out.pop()
    return out
class Surf:
    """a grid G[k][m] (stations k along the part, rows m down it) and its (a, b) chart: a the station key, b the height.
    pt(a, b): the grid's surface there (bilinear in the cell)"""
    def __init__(s, G, keys, zs): s.G = G; s.keys = keys; s.zs = zs          # keys[k]: station key; zs[m]: the row's height (m >= 1; row 0 varies)
    def uv(s, a, b):
        ks = s.keys; u = 0.0
        for k in range(len(ks) - 1):
            if ks[k] <= a <= ks[k + 1] or k == len(ks) - 2: u = k + (a - ks[k]) / (ks[k + 1] - ks[k]); break
        zs = s.zs; v = 1.0
        for m in range(1, len(zs) - 1):
            if zs[m] >= b >= zs[m + 1] or m == len(zs) - 2: v = m + (zs[m] - b) / (zs[m] - zs[m + 1]); break
        return u, v
    def at(s, u, v):
        k = min(max(int(math.floor(u)), 0), len(s.G) - 2); m = min(max(int(math.floor(v)), 0), len(s.G[0]) - 2); fu, fv = u - k, v - m
        a = lerp(s.G[k][m], s.G[k + 1][m], fu); b = lerp(s.G[k][m + 1], s.G[k + 1][m + 1], fu); return lerp(a, b, fv)
    def pt(s, a, b): return s.at(*s.uv(a, b))
    def ring(s, k0, k1, m0, m1, open_at_k0=False):
        """the block's boundary: from (k0, m0) along the top to k1, down, back along the foot, up (open_at_k0: stop at (k0, m1))"""
        G = s.G; out = [G[k][m0] for k in range(k0, k1 + 1)] + [G[k1][m] for m in range(m0 + 1, m1 + 1)] + [G[k][m1] for k in range(k1 - 1, k0 - 1, -1)]
        if not open_at_k0: out += [G[k0][m] for m in range(m1 - 1, m0, -1)]
        return out
def opening(p, S, block, outline, d, steps, floor, hint, centre=False):
    """an opening with a rounded outline (in S's chart numbers) cut in a block of S's grid: the band between the block's
    boundary and the outline (faces of the part's own surface), then each step (depth along d, inset toward the middle,
    wall material; a negative depth stands proud) one more loop, the floor closing it. centre: the block starts on the
    centre line (the outline runs from the centre line round and back to it; the mirror image closes it)"""
    k0, k1, m0, m1 = block; O = [S.pt(a, b) for a, b in outline]
    zip_band(p, S.ring(k0, k1, m0, m1, centre), O, 'paint', hint, not centre)
    L = O; c = mid(O)
    for depth, ins, wall in steps:
        N = [tuple((q[k] + (c[k] - q[k]) * ins + d[k] * depth) if not (k == 1 and centre and abs(q[1]) < 0.5) else 0.0 for k in range(3)) for q in L]
        n = len(L)
        for k in range(n if not centre else n - 1):
            a, b = L[k], L[(k + 1) % n]; na, nb = N[k], N[(k + 1) % n]; m_ = mid([a, b])
            h = tuple(c[i] - m_[i] for i in range(3)) if depth > 0 else tuple(-x for x in d) if depth == 0 else tuple(m_[i] - c[i] for i in range(3))
            p.face([a, b, nb, na], wall, h)
        L = N
    if floor: p.face(L, floor, tuple(-x for x in d))
    return L

# ------------------------------------------------------------------------------------------------ the front bumper (stock GT-R)
# front plate (+FZ): the upper duct (a raised rounded frame y 190..395, z 505..585, its opening 210..376 x 526..568), the main
# intake (a rounded trapezoid y 0..+-343 at its top, +-352 at its foot, z 340..492: its top outer corner well rounded), the fog
# pocket (y 553..722, z 358..461, its outer side leaning, the round amber lamp at y 667 z 413 in its outer half, the mesh in its
# inner half), the lip's brake slot (y 480..700, z 261..302, a divider at y 590), the corner duct on the side (side plate:
# x 432..545, z 315..465). In plan the face is FB_OUT; its profile tucks under at the lip
FB_OUT = pl([(0, 12), (190, 17), (345, 40), (393, 52), (490, 82), (550, 104), (640, 150), (718, 205), (750, 235), (800, 300), (842, 420)])
def gx(y, z): return 60.0 + 36.0 * (min(y, 300) / 300.0) ** 2 + RAKE * (z - 626)          # the grille panel's face (in plan, leaning back as the lamps)
FB_Z = [None, 595.0, 499.0, 328.0, 258.0, 215.0, 205.0]          # rows: the top (the seam), the shelf's front edge, the face's upper line, the lip's crease, the lip, its foot, turned under
FB_SET = [None, 18.0, 2.0, 0.0, 6.0, 22.0, 90.0]
def front_bumper():
    p = Part('bumperF'); St = []
    # stations: (key, top point, face point (x, y), outward normal in plan (x, y)). The top is the grille's band (y < 309), then
    # the head lamp's foot (the same points), then the seam with the wing on the side
    foot = pl([(q[1], q[2]) for q in sorted([HL_OUT[0]] + HL_OUT[11:], key=lambda q: q[1])])
    for y in (0.0, 150.0, 309.0, 420.0, 465.0, 540.0, 640.0, 735.0, 800.0):
        T = (gx(y, 626.0), y, 626.0) if y < 300 else hp(y, foot(y))
        e = 2.0; t = Vector((FB_OUT(y + e) - FB_OUT(max(y - e, 0.0)), 2 * e if y > 2 else e)).normalized(); n = (-t.y, t.x)
        St.append((y, T, (FB_OUT(y), y), n))
    for T, F in ((hp(826, 651), (405.0, 856.0)), (LEAD[8], (458.0, 866.0)), (P[CI['n1']][8], (560.0, 874.0)), (P[CI['f1']][8], (640.0, 878.0))): St.append((None, T, F, (-0.12, 1.0) if F[0] < 450 else (0.0, 1.0)))
    G = []
    for key, T, F, n in St:
        nl = math.hypot(*n); n = (n[0] / nl, n[1] / nl); col = [tuple(float(v) for v in T)]
        for m in range(1, 7):
            d = FB_SET[m]; z = FB_Z[m]
            if F[1] > 800 and m in (1, 2): d = (4.0, 0.0)[m - 1]          # the side: no shelf
            x = F[0] - n[0] * d
            if F[1] > 850:          # the side: the columns fan between the corner's and the arch's front, row by row
                t = (T[0] - 405.0) / (ARCHPTS[('a0', 8)][0] - 405.0); x = 405.0 + t * (ring_at_z(ARCH_F, z, False) - 405.0)
            col.append((x, F[1] - n[1] * d, z))
        G.append(col)
    end = []
    for m in range(7):
        z = G[-1][m][2] if m else ARCHPTS[('a0', 8)][1]; x = ring_at_z(ARCH_F, z, False); y = G[-1][m][1]
        end.append((x, y - (0, 0, 0, 0, 4, 14, 50)[m], z) if m else P[CI['a0']][8])
    G.append(end)
    SHELF[:] = [G[k][1] for k in range(2, 9)]          # under the lamps (y 309 .. 800): the grille's band ahead of it has no shelf
    # station keys: arc length along the face line in plan
    keys = [0.0]
    for a, b in zip(G, G[1:]): keys.append(keys[-1] + math.hypot(b[3][0] - a[3][0], b[3][1] - a[3][1]))
    S = Surf(G, keys, [None] + FB_Z[1:]); KY = lambda y: pl([(St[k][0], keys[k]) for k in range(9)])(y); KX = lambda x: pl([(G[k][3][0], keys[k]) for k in range(9, len(G))])(x)
    blocks = {'duct': (1, 3, 1, 2), 'intake': (0, 3, 2, 3), 'fog': (5, 7, 2, 3), 'slot': (4, 7, 3, 5), 'side': (9, 13, 2, 3)}
    inb = lambda i, j: any(a <= i < b and c <= j < d for a, b, c, d in blocks.values())
    p.grid(G, 'paint', lambda i, j: (-1, 0.25, 0.1) if i < 8 else (-0.3, 1, 0), skip=inb)
    NC = ROUND['open']
    front = (-1, 0.3, 0)
    # the upper duct: a raised rounded frame, its opening sunk in it
    fr = [(KY(a), b) for a, b in rrect(190, 395, 505, 585, 12, max(NC - 1, 1))]; op = [(KY(a), b) for a, b in rrect(212, 376, 526, 568, 8, max(NC - 1, 1))]
    Fo = [S.pt(a, b) for a, b in fr]; zip_band(p, S.ring(*blocks['duct']), Fo, 'paint', front, True)
    d = (1.0, -0.15, 0.0); Ft = [tuple(q[k] - d[k] * 8 for k in range(3)) for q in Fo]; c = mid(Fo)
    for k in range(len(Fo)): a, b = Fo[k], Fo[(k + 1) % len(Fo)]; p.face([a, b, Ft[(k + 1) % len(Ft)], Ft[k]], 'paint', tuple(mid([a, b])[i] - c[i] for i in range(3)))
    Oo = [tuple(q[k] - d[k] * 8 for k in range(3)) for q in (S.pt(a, b) for a, b in op)]; zip_band(p, Ft, Oo, 'paint', front, True)
    Fl = [tuple(q[k] + (c[k] - q[k]) * 0.05 + d[k] * 45 for k in range(3)) for q in Oo]
    for k in range(len(Oo)): a, b = Oo[k], Oo[(k + 1) % len(Oo)]; p.face([a, b, Fl[(k + 1) % len(Fl)], Fl[k]], 'dark', tuple(c[i] - mid([a, b])[i] for i in range(3)))
    p.face(Fl, 'painted.duct', tuple(-x for x in d))
    # the main intake: from the centre line round its top outer corner (well rounded), down its outer side, back along its foot
    half = [(KY(max(a, 0.0)), b) for a, b in rrect(-60, 343, 340, 492, (0, 44, 32, 0), NC + 1, slant=-0.06) if a >= -0.5]          # its outer corners well rounded (photo_front_straight_white_stock)
    half = [(KY(0.0), 492.0)] + [q for q in half if q[0] > KY(0.5)] + [(KY(0.0), 340.0)]
    opening(p, S, blocks['intake'], half, (1, 0, 0), [(70, 0.02, 'dark')], 'painted.mesh', front, centre=True)
    # the fog pocket: a rounded trapezoid, its outer side leaning in at the top; the floor painted (mesh inside, black outside)
    fo = [(KY(a), b) for a, b in rrect(553, 722, 358, 461, (16, 22, 26, 14), NC, slant=-0.12)]
    dfog = (1.0, -0.45, 0.0); L = opening(p, S, blocks['fog'], fo, dfog, [(40, 0.03, 'dark')], 'painted.fogpocket', (-1, 0.45, 0))
    fog_lamp(p, S.pt(KY(669), 413), dfog)
    # the lip's brake slot (one opening, its divider a fin standing in it)
    sl = [(KY(a), b) for a, b in rrect(480, 700, 262, 302, 18, NC)]; dl = (0.9, -0.3, -0.25)
    opening(p, S, blocks['slot'], sl, dl, [(35, 0.04, 'dark')], 'dark', (-1, 0.3, -0.3))
    a0, b0 = S.pt(KY(590), 300), S.pt(KY(590), 264)
    p.face([a0, b0, tuple(b0[k] + dl[k] * 33 for k in range(3)), tuple(a0[k] + dl[k] * 33 for k in range(3))], 'paint', (0, 1, 0)); p.face([b0, a0, tuple(a0[k] + dl[k] * 33 + (0, -0.01, 0)[k] for k in range(3)), tuple(b0[k] + dl[k] * 33 + (0, -0.01, 0)[k] for k in range(3))], 'paint', (0, -1, 0))
    # the corner duct on the side (side plate)
    sd = [(KX(x), z) for x, z in rrect(432, 545, 315, 465, (14, 18, 18, 14), max(NC - 1, 1))]
    opening(p, S, blocks['side'], sd, (0.1, -1, 0), [(40, 0.04, 'dark')], 'painted.mesh', (-0.2, 1, 0))
    return p, S

def fog_lamp(p, c, d):
    """the round amber fog lamp (front plate: diameter ~80 with its rim, the lens 64) standing in the pocket's floor: a dark
    rim, a short bright bowl, a crowned lens"""
    n = ROUND['fog']; d = Vector(d).normalized(); c = Vector(c) + d * 6; u = Vector((-d.y, d.x, 0)).normalized(); w = Vector((0, 0, 1))
    R = lambda r, off: [tuple(c + u * (r * math.cos(a)) + w * (r * math.sin(a)) + d * off) for a in [-2 * math.pi * k / n for k in range(n)]]
    r1, r2, r3 = R(38, 5), R(22, 24), R(34, 3)          # (the pocket's black floor is its dark rim)
    K.bands(p, [r1, r2], ['painted.fogwall'], lambda m: tuple(c - Vector(m) - d * 30)); p.face(r2, 'painted.fog', tuple(-d))
    ap = tuple(c - d * 4)
    for k in range(n): p.face([r3[k], r3[(k + 1) % n], ap], 'lens', tuple(-d))          # (the rim stands on the pocket's black floor: its back is not seen)

# ------------------------------------------------------------------------------------------------ the grille (GT-R)
# front plate (+FZ): the opening's top under the bonnet's leading edge (z 750) to y +-298, its outer edge slanting in to
# a rounded foot (y 250, z 663), its foot z 661; the body-colour slanted pillar between it and the lamp's inner end, the
# band under it down to the bumper's top (z 626). The emblem plate (y +-35, z 653..725) stands on the mesh
G_OPEN = [(0.0, 750.0), (298.0, 750.0), (285.0, 720.0), (272.0, 690.0), (262.0, 673.0), (250.0, 664.0), (232.0, 661.0), (0.0, 661.0)]
def grille_part():
    from mathutils.geometry import tessellate_polygon
    p = Part('grille'); F = lambda y, z: (gx(y, z), y, z)
    # the band: the pillar between the opening and the lamp's inner end, the strip under the opening down to the bumper's top
    band = [F(0.0, 626.0), F(150.0, 626.0), HL_OUT[0], HL_OUT[1], HL_OUT[2]] + [F(y, z) for y, z in G_OPEN[1:]]
    for t in tessellate_polygon([[Vector((q[1], q[2], 0)) for q in band]]): p.face([band[i] for i in t], 'paint', (-1, 0.1, 0))
    # the recess: walls from the opening back 42 (the top one a ceiling under the bonnet's edge), the mesh painted on its floor
    O = [F(y, z) for y, z in G_OPEN]; c = mid(O); Fl = [(q[0] + 42, q[1] * 0.97, q[2] + (2 if q[2] < 700 else -2)) for q in O]
    for k in range(len(O) - 1): a, b = O[k], O[k + 1]; m = mid([a, b]); p.face([a, b, Fl[k + 1], Fl[k]], 'dark', (0, c[1] - m[1] if abs(a[2] - b[2]) > 5 else 0, c[2] - m[2]))
    p.face(Fl, 'painted.grille', (-1, 0, 0))
    # the emblem: a plain shield plate (no lettering) standing 8 mm off the mesh
    E = [(0, 725), (20, 725), (32, 718), (35, 700), (33, 672), (26, 658), (14, 653), (0, 652)]
    p.face([(gx(0, z) + 34, y, z) for y, z in E], 'painted.emblem', (-1, 0, 0))
    return p

# ------------------------------------------------------------------------------------------------ lamps (docs/systems/141 "등화류 만드는 법")
ROUND = {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8, 'open': 2}; ROUND_CLOSE = {'lamp': 18, 'pipe': 12, 'fog': 14, 'mirror': 10, 'open': 3}
def hl_din(y):
    """into the car, square to the head lamp's face in plan: it turns with the corner"""
    e = 3.0; t = Vector((X_HL(y + e) - X_HL(y - e), 2 * e)).normalized(); return Vector((t.y, -t.x, 0)).normalized()
def head_lamp():
    """one dark case behind the lamp's outline: a wall straight back to a back plate 30 mm in; in the plate the rounded-square
    reflector bowl (inner) and the round projector bowl, each a cone to a flat bright floor; the plate round them painted (the
    smoked inner end, the divider, the corner lamp's clear and amber); over it two separate crowned lenses (the beams', the
    corner lamp's), their edge 3 mm inside the body's surface. No bulbs, no patterns"""
    from mathutils.geometry import tessellate_polygon
    p = Part('headlamp'); O = HL_OUT; din = lambda q: hl_din(q[1]); back = lambda q, dd: tuple(Vector(q) + din(q) * dd)
    R1 = [back(q, 30) for q in O]; C = mid(O)
    K.bands(p, [O, R1], ['dark'], lambda m: tuple(Vector(C) - Vector(m)))
    U = lambda q: (AT.lamp_s(q[1]), q[2])          # the lamp unrolled: (way along its face in plan, height)
    n = ROUND['lamp']; holes = []; hole3 = []
    for kind, (yc, zc, ry, rz, deep) in AT.HL_BOWLS.items():
        d = hl_din(yc); c = Vector((hlx(yc, zc), yc, zc)); u = Vector((-d.y, d.x, 0)).normalized(); sq = kind == 'reflector'
        def loop(sc, off):
            out = []
            for k in range(n):
                a = 2 * math.pi * (k + 0.5) / n; ca, sa = math.cos(a), math.sin(a)
                if sq: ca, sa = math.copysign(abs(ca) ** 0.45, ca), math.copysign(abs(sa) ** 0.45, sa)          # a rounded square
                out.append(tuple(c + u * (-ry * sc * ca) + Vector((0, 0, rz * sc * sa)) + d * off))
            return out
        h = loop(1.0, 30); fl = loop(0.58, deep); hole3.append(h)
        K.bands(p, [h, fl], ['painted.bowlwall'], lambda m, c=c, d=d: tuple(c + d * 30 - Vector(m) - d * 40)); p.face(fl, 'painted.bowl' if sq else 'painted.proj', tuple(-d))
    split = AT.HL_SPLIT
    # the plate split at the corner lamp's edge: its loop cut where y crosses `split`
    def cut(L, lo, hi):
        out = []
        for a, b in zip(L, L[1:] + L[:1]):
            ia, ib = lo <= a[1] <= hi, lo <= b[1] <= hi
            if ia: out.append(a)
            for lim in (lo, hi):
                if (a[1] - lim) * (b[1] - lim) < 0: out.append(lerp(a, b, (lim - a[1]) / (b[1] - a[1])))
        return out
    main = cut(R1, -1e9, split); corner = cut(R1, split, 1e9)
    uflat = lambda L: [Vector((AT.lamp_s(q[1]), q[2], 0)) for q in L]
    v3 = main + hole3[0] + hole3[1]
    for t in tessellate_polygon([uflat(main), uflat(hole3[0]), uflat(hole3[1])]): p.face([v3[i] for i in t], 'painted.hlcase', (-1, 0.2, 0))
    for t in tessellate_polygon([uflat(corner)]): p.face([corner[i] for i in t], 'painted.corner', (-0.6, 0.8, 0))
    # the lenses: 3 mm inside the outline, crowned
    E = [back(q, 3) for q in O]; E = [tuple(Vector(q) + (Vector(C) - Vector(q)).normalized() * 3) for q in E]
    for loop_, crown in ((cut(E, -1e9, split), 10.0), (cut(E, split, 1e9), 6.0)):
        c = mid(loop_); d = hl_din(c[1]); ap = tuple(Vector(c) - d * crown)
        for a, b in zip(loop_, loop_[1:] + loop_[:1]): p.face([a, b, ap], 'lens', tuple(-d))
    return p

# the tail (rear plate): tp() above, the tail's surface leaning back 21 degrees and falling away toward the corners in plan
def t_out(y, z):
    """the tail's outward normal there"""
    e = 2.0; a = Vector(tp(y + e, z)) - Vector(tp(y - e, z)); b = Vector(tp(y, z + e)) - Vector(tp(y, z - e)); n = a.cross(b).normalized()
    return n if n.x > 0 else -n
# the tail's layout (rear plate + the close-up): the boot lid's rear face runs down between the lamp housings, its edge from
# the deck's corner (y 606) in to the housing's sharp inner top corner (394, 904) and down its slanted inner side to the
# strip; the housing (its own part, body colour) holds the two round lamps (centres y 432 / 600, z 817, diameter 140), its
# outer top widely rounded; the smoked strip under it (z 697..739) runs out to the corner
A_EDGE = [(300.0, 697.0), (300.0, 739.0), (347.0, 822.0), (394.0, 904.0), (606.0, 958.0)]          # the lid's edge, from the strip up to the deck's corner
H_OUT = [(516.0, 904.0), (645.0, 904.0), (690.0, 892.0), (723.0, 859.0), (733.0, 825.0), (735.0, 790.0), (737.0, 739.0)]          # the housing's top and outer side
TL_LAMPS = [(432.0, 817.0), (600.0, 817.0)]
def _hit(c, a, poly):
    """where a ray from c at angle a (degrees, in the (y, z) plane) leaves the closed polygon"""
    d = (math.cos(math.radians(a)), math.sin(math.radians(a))); best = None
    for p, q in zip(poly, poly[1:] + poly[:1]):
        ex, ez = q[0] - p[0], q[1] - p[1]; den = d[0] * ez - d[1] * ex
        if abs(den) < 1e-9: continue
        t = ((p[0] - c[0]) * ez - (p[1] - c[1]) * ex) / den; u = ((p[0] - c[0]) * d[1] - (p[1] - c[1]) * d[0]) / den
        if t > 0 and -1e-6 <= u <= 1 + 1e-6 and (best is None or t < best): best = t
    return (c[0] + d[0] * best, c[1] + d[1] * best)
def tail_lamp():
    """the body-colour housing (its own part: the panel line round it): a box round each lamp, quads from the lamp's round
    hole out to the box (the boxes share their middle edge point for point); each lamp by the recipe: a dark rim, a red cup
    28 mm deep (wall and floor painted, brighter in the middle), a crowned clear lens; the smoked strip under them a painted
    plate 3 mm behind a flat lens"""
    p = Part('taillamp'); n = ROUND['lamp']; TE7 = (735.0, 790.0)
    boxes = [[(300.0, 739.0), (347.0, 822.0), (394.0, 904.0), (516.0, 904.0), (516.0, 739.0)], [(516.0, 739.0)] + H_OUT]
    for (yc, zc), box in zip(TL_LAMPS, boxes):
        angs = [360.0 * k / n for k in range(n)]
        corners = [(math.degrees(math.atan2(q[1] - zc, q[0] - yc)) % 360, q) for q in box]
        ring = sorted([(a, _hit((yc, zc), a, box)) for a in angs] + corners, key=lambda t: t[0])
        B3 = [P[CI['te']][7] if abs(q[0] - TE7[0]) + abs(q[1] - TE7[1]) < 0.5 else tp(*q) for _, q in ring]
        h3 = [tp(yc + 70 * math.cos(math.radians(a)), zc + 70 * math.sin(math.radians(a))) for a in angs]
        zip_band(p, B3, h3, 'paint', (1, 0.15, 0.35), True)
        A = t_out(yc, zc); c = Vector(tp(yc, zc)); sc = lambda L, s_, o: [tuple(c + (Vector(q) - c) * s_ - A * o) for q in L]
        r2 = sc(h3, 0.70, 28)          # (the wall's dark rim is painted: REAR chart)
        K.bands(p, [h3, r2], ['painted.tlwall'], lambda m: tuple(c - Vector(m) + A * 20)); p.face(r2, 'painted.tlred', tuple(A))
        l0 = sc(h3, 0.96, 1); ap = tuple(c + A * 6)
        for k in range(n): p.face([l0[k], l0[(k + 1) % n], ap], 'lens', tuple(A))
    S = [tp(300, 739), tp(737, 739), P[CI['te']][8], tp(300, 697)]
    A = t_out(520, 718); Sb = [tuple(Vector(q) - A * 3) for q in S]
    K.bands(p, [S, Sb], ['dark'], lambda m: tuple(Vector(mid(S)) - Vector(m))); p.face(Sb, 'painted.strip', tuple(A))
    Sl = [tuple(Vector(q) + (Vector(mid(S)) - Vector(q)).normalized() * 1.5) for q in S]; p.face(Sl, 'lens', tuple(A))
    return p
def tail_faces(boot, body):
    """the boot lid's rear face: a grid from the deck's rear edge (its four points) down to the strip, its columns closing on
    the lid's edge, the garnish a pad 3 mm proud at its foot; the tail panel above the housing: the band between the corner
    column and the housing's top"""
    E = [P[CI['te']][r] for r in range(9)]; rows = [904.0, 822.0, 739.0, 697.0]
    G = [[E[0]] + [tp(0.0, z) for z in rows]]
    for share, top in ((330 / 606, E[1]), (450 / 606, E[2]), (1.0, E[3])):
        G.append([top] + [tp(dict((zz, yy) for yy, zz in A_EDGE)[z] * share, z) for z in rows])
    boot.grid([c[:4] for c in G], 'paint', (1, 0, 0.38))
    boot.pocket([c[3:5] for c in G], 0, 3, 0, 1, [(-3, 0.0, 'paint'), (0, 0.02, 'paint')], tuple(-v for v in t_out(150, 718)), 'paint', (1, 0, 0.38))          # the garnish
    U = [E[3], E[4], E[5], E[6], E[7]]; Lo = [tp(394, 904)] + [tp(*q) for q in H_OUT[:5]] + [E[7]]
    zip_band(body, U, Lo, 'paint', (1, 0.4, 0.3), False)

# ------------------------------------------------------------------------------------------------ the rear bumper
# rear plate / side plate: its top a ledge under the strip (z 697), its rearmost line x 4648 at z 500..640 with the crease at
# 505, tucked under to z 345; on the side its top is the seam at z 600 forward to the arch, its foot rising to the arch. The
# plate recess (y +-187, z 380..540), the exhaust's cut-out on the car's left (y 250..548, up to z 375) with two tips
XR = pl([(0, 4640), (187, 4637), (240, 4635), (400, 4622), (520, 4608), (640, 4572), (700, 4530), (742, 4470)])
RB_Z = [None, 675.0, 600.0, 505.0, 440.0, 365.0, 345.0]
RB_SET = [None, 18.0, 3.0, 0.0, 22.0, 60.0, 125.0]
def rear_bumper():
    p = Part('bumperR', mirror=False)
    for side in (1, -1):
        G = []; keys = []
        for y in (0.0, 120.0, 240.0, 400.0, 560.0, 640.0, 700.0, 742.0):
            e = 2.0; t = Vector((XR(y + e) - XR(y - e) if y > 2 else 0.0, 2 * e)).normalized(); n = (t.y, -t.x) if y > 2 else (1.0, 0.0)          # outward: back and out
            col = [tp(y, 697.0) if y < 740 else P[CI['te']][8]]
            for m in range(1, 7): d = RB_SET[m]; col.append((XR(y) - n[0] * d, y - n[1] * d, RB_Z[m]))
            G.append(col); keys.append(y)
        Q = [P[CI['bs']][r] for r in (8, 9, 10, 11)]          # the side seam (x 4405): the body's own points
        G.append([Q[0], lerp(Q[0], Q[1], 25 / 195), lerp(Q[0], Q[1], 100 / 195), Q[1], Q[2], Q[3], (Q[3][0], Q[3][1] - 60, 326.0)]); keys.append(None)
        G = [[(q[0], q[1] * side, q[2]) for q in col] for col in G]
        S = Surf(G, list(range(len(G))), [None] + RB_Z[1:]); KY = pl([(y, k) for k, y in enumerate((0.0, 120.0, 240.0, 400.0, 560.0, 640.0, 700.0, 742.0))])
        blocks = {'plate': (0, 2, 2, 5)}
        if side == 1: blocks['pipe'] = (2, 4, 4, 6)
        inb = lambda i, j: any(a <= i < b and c <= j < d for a, b, c, d in blocks.values())
        p.grid(G, 'paint', lambda i, j: (1, 0.2 * side, 0.1) if i < 7 else (0.4, side, 0), skip=inb)
        rear = (1, 0.15 * side, 0)
        pr = [(KY(max(a, 0)), b) for a, b in rrect(-60, 187, 380, 540, (0, 16, 16, 0), 3) if a >= -0.5]
        pr = [(0.0, 540.0)] + [q for q in pr if q[0] > 0.01] + [(0.0, 380.0)]
        # the recess runs over the centre line in a part that is not mirrored: both halves' outlines meet on it
        O = [S.pt(a, b) for a, b in pr]; zip_band(p, S.ring(*blocks['plate'], open_at_k0=True), O, 'paint', rear, False)
        Fl = [(q[0] - 24, q[1] * 0.97, q[2] + (4 if q[2] < 450 else -4)) for q in O]; c = mid(O)          # 24 deep, its floor a shade of the paint: it reads in the band shading
        for k in range(len(O) - 1): a, b = O[k], O[k + 1]; m = mid([a, b]); p.face([a, b, Fl[k + 1], Fl[k]], 'paint', (0, c[1] - m[1], c[2] - m[2]))
        p.face(Fl, 'paint.shade', (1, 0, 0))
        if side == 1:          # the exhaust's cut-out: open at the bumper's foot, its top corners rounded
            k0, k1, m0, m1 = blocks['pipe']; Bd = [G[k0][m] for m in range(m1, m0 - 1, -1)] + [G[k][m0] for k in range(k0 + 1, k1 + 1)] + [G[k1][m] for m in range(m0 + 1, m1 + 1)]
            ou = [(KY(250), 345.0)] + [(KY(a), b) for a, b in rrect(250, 548, 300, 378, (24, 24, 0, 0), 3)][: 8] + [(KY(548), 345.0)]
            Ou = [S.pt(a, b) for a, b in ou]; zip_band(p, Bd, Ou, 'paint', (1, 0, -0.2), False)
            Bk = [(q[0] - 150, q[1], q[2]) for q in Ou]; c = mid(Ou)
            for k in range(len(Ou) - 1): a, b = Ou[k], Ou[k + 1]; m = mid([a, b]); p.face([a, b, Bk[k + 1], Bk[k]], 'dark', (0, c[1] - m[1], c[2] - m[2] if m[2] > 360 else -1))
            p.face(Bk, 'dark', (1, 0, 0))
            for yc in (333.0, 449.0):          # the tips: diameter 76, their ends at x 4592
                m_ = ROUND['pipe']; zc = 305.0; r0 = K.ring((4470, yc, zc), 'x', 38, m_); r1 = K.ring((4592, yc, zc), 'x', 38, m_); r2 = K.ring((4592, yc, zc), 'x', 31, m_); r3 = K.ring((4510, yc, zc), 'x', 31, m_)
                K.bands(p, [r0, r1], ['painted.silver'], lambda c, yc=yc: (0, c[1] - yc, c[2] - zc)); K.bands(p, [r1, r2], ['painted.silver'], lambda c: (1, 0, 0)); p.face(r2, 'dark', (1, 0, 0))          # the bore: a dark disc at the tip's end
    return p

# ------------------------------------------------------------------------------------------------ the rear wing (GT-R)
# side plate / dims: the stays sweep up from the deck (their foot x 4084..4495) in a long concave front edge to their heads
# (z 1190, x 4361..4540), standing 36 mm over the blade as its end plates; from behind they lean out a little going up
# (foot y 548..652, head y 582..606). The blade: an aerofoil, chord x 4312..4545, z 1107..1154, between the stays
WSTAY = [(None, 3975.0, 4405.0, 527.0, 586.0), (1060.0, 4045.0, 4462.0, 538.0, 590.0), (1100.0, 4115.0, 4490.0, 549.0, 594.0), (1140.0, 4195.0, 4506.0, 560.0, 598.0),
         (1170.0, 4272.0, 4512.0, 568.0, 601.0), (1190.0, 4335.0, 4505.0, 574.0, 603.0)]          # side and rear plates: the foot on the lid (inside its shut line, y 606)          # (z, front x, rear x, inner y, outer y)
WSEC = [(4282, 1111), (4300, 1126), (4350, 1137), (4430, 1139), (4500, 1137), (4514, 1149), (4518, 1140), (4440, 1109), (4350, 1093), (4295, 1097)]          # its tail kicked up into a small lip          # the blade's section (x, z): nose, top, tail, underside
def wing_part():
    p = Part('wing', mirror=False, hinge='boot')
    for side in (1, -1):
        Y = lambda q: (q[0], q[1] * side, q[2])
        # the stay: its inner and outer faces level by level, the front and rear edges, the head
        deck = lambda x: R3[1](min(x, 4405)) + 6          # the lid's top along the stay's foot
        pz = lambda k, x: deck(x) if k == 0 else WSTAY[k][0]
        for k in range(len(WSTAY) - 1):
            (_, f0, r0, i0, o0), (z1, f1, r1, i1, o1) = WSTAY[k], WSTAY[k + 1]; q = lambda x, y, z: Y((x, y, z))
            p.face([q(f0, i0, pz(k, f0)), q(r0, i0, pz(k, r0)), q(r1, i1, z1), q(f1, i1, z1)], 'paint', (0, -side, 0))
            p.face([q(f0, i0, pz(k, f0)), q(f0, o0, pz(k, f0)), q(f1, o1, z1), q(f1, i1, z1)], 'paint', (-1, 0, 0.6))
            p.face([q(r0, i0, pz(k, r0)), q(r0, o0, pz(k, r0)), q(r1, o1, z1), q(r1, i1, z1)], 'paint', (1, 0, 0))
        # the outer face: its outline round an oval recess (where the real one carries its lettering; left plain)
        oy = lambda z: pl([(pz(0, 4200), WSTAY[0][4])] + [(w[0], w[4]) for w in WSTAY[1:]])(z)
        rim = [(WSTAY[k][1], pz(k, WSTAY[k][1])) for k in range(len(WSTAY))] + [(WSTAY[k][2], pz(k, WSTAY[k][2])) for k in range(len(WSTAY) - 1, -1, -1)]
        no = 8; ov = [(4360 + 105 * math.cos(math.radians(180 - 360 * k / no)), 1114 + 34 * math.sin(math.radians(180 - 360 * k / no))) for k in range(no)]
        # 9 mm deep, its walls closing in 10 %, its floor a shade of the paint (paint.tone): it reads in the band shading
        oc = (4360.0, 1114.0); R3d = [Y((x, oy(z), z)) for x, z in rim]; O3 = [Y((x, oy(z), z)) for x, z in ov]; I3 = [Y((oc[0] + (x - oc[0]) * 0.9, oy(z) - 9, oc[1] + (z - oc[1]) * 0.86)) for x, z in ov]
        zip_band(p, R3d, O3, 'paint', (0, side, 0), True)
        for k in range(no): a_, b_ = ov[k], ov[(k + 1) % no]; p.face([O3[k], O3[(k + 1) % no], I3[(k + 1) % no], I3[k]], 'paint', ((oc[0] - (a_[0] + b_[0]) / 2) / 3, side * 10, oc[1] - (a_[1] + b_[1]) / 2))
        p.face(I3, 'paint.tone', (0, side, 0))
        z, f, r, i, o = WSTAY[-1]; p.face([Y((f, i, z)), Y((r, i, z)), Y((r, o, z)), Y((f, o, z))], 'paint', (0, 0, 1))
        # the blade, from the centre line to the stay's inner face
        yi = 553.0
        for ya, yb in (((-yi, yi),) if side == 1 else ()):          # one span from stay to stay: a straight blade
            for k in range(len(WSEC)):
                a, b = WSEC[k], WSEC[(k + 1) % len(WSEC)]; m = ((a[0] + b[0]) / 2 - 4430, 0, (a[1] + b[1]) / 2 - 1136)
                p.face([Y((a[0], ya, a[1])), Y((b[0], ya, b[1])), Y((b[0], yb, b[1])), Y((a[0], yb, a[1]))], 'paint', m)
    return p

def mirror_part(side):
    """the door mirror (dims: housing 200 wide, 128 tall, x 1804..1932, foot z 916, y 764..964): an egg-round housing fuller at its
    glass, tapering forward to a blunt nose, on a stalk from the sail in the glass's front corner"""
    p = Part('mirror_' + ('L' if side > 0 else 'R'), mirror=False, hinge='doorL' if side > 0 else 'doorR', mid_z=980.0); Y = lambda q: (q[0], q[1] * side, q[2]); n = ROUND['mirror']
    def oval(c, ry, rz, pw=2.4):
        out = []
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n; cy, sz = math.cos(a), math.sin(a); y = c[1] + ry * math.copysign(abs(cy) ** (2 / pw), cy); out.append((c[0] + (y - 864) * 0.12, y, c[2] + rz * math.copysign(abs(sz) ** (2 / pw), sz)))
        return out
    R = [oval((1928, 864, 995), 100, 63), oval((1888, 863, 994), 97, 61), oval((1846, 858, 991), 76, 47), oval((1814, 850, 988), 40, 25)]
    R = [[Y(q) for q in r] for r in R]; cc = lambda m: (m[0] - 1870, (m[1] - 862 * side), m[2] - 980)
    K.bands(p, R, ['paint'] * 3, cc); p.face(R[3], 'paint', (-1, 0, 0))
    sc = lambda k, dx: [Y((q[0] + dx, 864 + (q[1] * side - 864) * k, 995 + (q[2] - 995) * k)) for q in R[0]]
    Ga, Gb = sc(0.86, -3), sc(0.82, -8)
    K.bands(p, [R[0], Ga], ['paint'], lambda m: (1, 0, 0)); K.bands(p, [Ga, Gb], ['dark'], lambda m: (1, 0, 0)); p.face(Gb, 'painted.mirror', (1, 0, 0))
    S0 = [(1700, 745, 952), (1790, 745, 952), (1790, 752, 922), (1700, 752, 922)]; S1 = [(1810, 800, 1005), (1870, 800, 1005), (1870, 806, 977), (1810, 806, 977)]
    for k in range(4):
        q = [Y(S0[k]), Y(S0[(k + 1) % 4]), Y(S1[(k + 1) % 4]), Y(S1[k])]; m = mid(q); p.face(q, 'paint', (m[0] - 1790, 0, m[2] - 957))
    return p

# ------------------------------------------------------------------------------------------------ the whole car
def build(close=False):
    ROUND.update(ROUND_CLOSE if close else {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8, 'open': 2})
    parts = {n: Part(n) for n in ('body', 'bonnet', 'boot', 'ws', 'rs', 'qg', 'fender', 'skirt')}; ref = Part('ref'); door = parts['door'] = Part('door', mirror=False); body = parts['body']
    for i in range(len(COLS) - 1):
        for j in range(NR - 1):
            t = cell(i, j)
            if not t: continue
            q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]
            if any(v is None for v in q): continue
            parts[t[0]].face(q, t[1]); ref.face(q, 'paint')          # the whole skin in one piece too: where the shading normals come from
    # (the headliner, the roof rails' and the A-pillars' inner trim, the headers, the sail's inner panel and the belt's cap
    # are the interior kit's trim over the body: carlib/interior.py trim_parts on the curves cabin_trim() gives)
    # ---- the bonnet
    bon = parts['bonnet']; BG = bonnet_grid(); bon.grid(BG, 'paint', (0, 0, 1)); ref.grid(BG, 'paint', (0, 0, 1))
    parts['grille'] = grille_part(); parts['headlamp'] = head_lamp()
    # ---- the tail: the boot lid's rear face, the tail panel over the lamp housings, the housings
    boot = parts['boot']; tail_faces(boot, body); parts['taillamp'] = tail_lamp()
    # ---- panel gaps: every edge two panels share pulled back, then a return flange; the body's door opening gets a jamb
    panels = ['body', 'bonnet', 'boot', 'door', 'fender', 'skirt']; bk = {n: parts[n].bkeys() for n in panels + ['ws', 'rs', 'qg']}
    onring = lambda v: abs(v.co.y) > 600 and v.co.z < 760 and any(abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 2.5 for A in (ARCH_F, ARCH_R))
    onlamp = lambda v: _onpoly(v, LAMP_TOP, 3.5)          # the bonnet's and the wing's edge over a head lamp: no return flange (it hung behind the lens over the bowls' tops)
    for n in panels:
        others = set().union(*[set(bk[m]) for m in panels if m != n]) | (set(bk['rs']) if n == 'boot' else set())
        doorside = set(bk['door']) if n == 'body' else set()
        cut = {e for k, e in bk[n].items() if k in others}; jamb = {e for k, e in bk[n].items() if k in doorside}; bm = parts[n].bm
        CB.shrink(bm, list(bm.faces), GAP, lambda e: e in cut)
        if jamb: K.set_mat(_flange(bm, 55.0, lambda e: e in jamb), parts[n].L, 'paint')
        free = (lambda e: e in cut and e not in jamb) if n == 'body' else (lambda e: e not in jamb and not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05) and not (onring(e.verts[0]) and onring(e.verts[1])) and e.link_faces[0][parts[n].L] == b'paint' and not (onlamp(e.verts[0]) and onlamp(e.verts[1])))
        K.set_mat(_flange(bm, 14.0, free), parts[n].L, 'paint')
    # ---- glass: each opening's faces become a pane sunk in a seal (the door's glass in its black frame)
    OFFC = lambda e: not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05)
    def glaze(src, dst, seal, recess, seal_mat):
        fs = [f for f in src.bm.faces if f[src.L] == b'glass']; g, s = CB.glass_and_seal(fs, seal=seal, recess=recess, thick=0, glass='glass', seal_mat=seal_mat, e_pred=OFFC)
        if src is dst: bmesh.ops.delete(src.bm, geom=fs, context='FACES_ONLY')
        CB.join(dst.bm, g); CB.join(dst.bm, s); g.free(); s.free()
    glaze(parts['ws'], body, 16, 4, 'rubber'); glaze(parts['rs'], body, 16, 4, 'rubber'); glaze(parts['qg'], body, 26, 5, 'dark'); glaze(door, door, 24, 6, 'dark')
    # ---- the base chassis where a bolt-on panel covers it: the hinge post behind the front wing's rear edge, the sill under the door
    c0 = CI['sf']
    for r in range(5, 11): a, b = P[c0][r], P[c0][r + 1]; body.face([(a[0] - 4, a[1] - 3, a[2]), (b[0] - 4, b[1] - 3, b[2]), (b[0] - 4, b[1] - 58, b[2]), (a[0] - 4, a[1] - 58, a[2])], 'paint', (1, 0, 0))
    a, b = P[c0][11], P[CI['dr']][11]; a = (a[0] - 4, a[1], a[2]); T_ = lambda q, dy, z=None: (q[0], q[1] - dy, q[2] - 4 if z is None else z)
    body.face([T_(a, 3), T_(b, 3), T_(b, 58), T_(a, 58)], 'paint', (0, 0, 1)); body.face([T_(a, 16), T_(b, 16), T_(b, 16, 250), T_(a, 16, 250)], 'dark', (0, 1, 0))
    # ---- inner skins (simple): the door's inner panel, the lids' undersides
    def inner(part, loop, off, rim0):
        a = [tuple(q[k] + rim0[k] for k in range(3)) for q in loop]; b = [tuple(q[k] + off[k] for k in range(3)) for q in loop]; c = mid(loop)
        b = [tuple((q[k] + (c[k] + off[k] - q[k]) * 0.04) if not (k == 1 and abs(q[1]) < 0.01) else 0.0 for k in range(3)) for q in b]
        part.face(b, 'dark', tuple(off))
        for k in range(len(loop)):
            q = [a[k], a[(k + 1) % len(a)], b[(k + 1) % len(a)], b[k]]; m = mid(q)
            if abs(q[0][1]) < 0.01 and abs(q[1][1]) < 0.01: continue
            part.face(q, 'dark', tuple(m[i] - c[i] - off[i] * 0.5 for i in range(3)))
    c0, c1 = CI['sf'], CI['dr']
    dl = [P[c][5] for c in range(c0, c1 + 1)] + [P[c1][r] for r in range(6, 12)] + [P[c][11] for c in range(c1 - 1, c0 - 1, -1)] + [P[c0][r] for r in range(10, 5, -1)]
    inner(door, dl, (0, -110, 0), (0, -16, 0))
    bl_ = [g[0] for g in BG] + [BG[-1][k] for k in range(1, len(BT))] + [g[-1] for g in BG[-2::-1]] + [BG[0][k] for k in range(len(BT) - 2, 0, -1)]; inner(bon, bl_, (0, 0, -40), (0, 0, -14))
    c0, c1 = CI['b6'], CI['te']
    tl = [P[c][0] for c in range(c0, c1 + 1)] + [P[c1][r] for r in (1, 2, 3)] + [P[c][3] for c in range(c1 - 1, c0 - 1, -1)] + [P[c0][r] for r in (2, 1)]; inner(boot, tl, (0, 0, -34), (0, 0, -14))
    # ---- the body's dark insides: engine bay (its walls down to z 200: the front wells' inner wall), cabin, boot
    def tub(x0, x1, y, zf, top0, top1, front=True, back=True):
        body.face([(x0, 0, zf), (x1, 0, zf), (x1, y, zf), (x0, y, zf)], 'dark', (0, 0, 1)); body.face([(x0, y, zf), (x1, y, zf), (x1, y, top1), (x0, y, top0)], 'dark', (0, -1, 0))
        if front: body.face([(x0, 0, zf), (x0, y, zf), (x0, y, top0), (x0, 0, top0)], 'dark', (1, 0, 0))
        if back: body.face([(x1, 0, zf), (x1, y, zf), (x1, y, top1), (x1, 0, top1)], 'dark', (-1, 0, 0))
    tub(300, 1420, 640, 200, 740, 960); tub(4060, 4370, 585, 560, 995, 960)
    body.face([(1560, 0, 220), (3290, 0, 220), (3290, 790, 220), (1560, 790, 220)], 'dark', (0, 0, 1)); body.face([(1560, 0, 220), (1560, 790, 220), (1560, 730, 955), (1560, 0, 990)], 'dark', (1, 0, 0))
    body.face([(3290, 0, 220), (3290, 780, 220), (3290, 720, 960), (3290, 0, 960)], 'dark', (-1, 0, 0)); body.face([(3290, 0, 960), (3290, 720, 960), (4000, 560, 1020), (4030, 0, 1022)], 'dark', (0, 0, 1))
    body.face([(2890, 780, 220), (3290, 780, 220), (3290, 720, 960), (2890, 730, 955)], 'dark', (0, -1, 0))
    # ---- bumpers, then every arch: the flare's face out to the lip, the lip rolled in, the liner
    fb, _ = front_bumper(); parts['bumperF'] = fb; parts['bumperR'] = rear_bumper()
    for n in ('body', 'fender', 'skirt', 'bumperF', 'bumperR'):
        bm = parts[n].bm; L = parts[n].L
        for A in (ARCH_F, ARCH_R):
            on = lambda v: abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 2.5 and abs(v.co.y) > 600 and v.co.z < 760
            E_ = [e for e in bm.edges if len(e.link_faces) == 1 and on(e.verts[0]) and on(e.verts[1])]
            if not E_: continue
            inw = lambda v: Vector((0, 1 if v.co.y < 0 else -1, 0)); rad = lambda v: Vector((A[0] - v.co.x, 0, A[1] - v.co.z)).normalized()
            nf0, ne0 = CB.extrude_boundary(bm, E_, lambda v: inw(v) * 10 + rad(v) * 8); K.set_mat(nf0, L, 'paint')            # the lip rolled in
            nf2, _ = CB.extrude_boundary(bm, ne0, lambda v: inw(v) * 248 + Vector(((A[0] - v.co.x) * 0.04, 0, (A[1] - v.co.z) * 0.04))); K.set_mat(nf2, L, 'dark')          # the liner straight from the rolled lip
    rear_tub(body)
    parts['wing'] = wing_part(); parts['mirror_L'] = mirror_part(1); parts['mirror_R'] = mirror_part(-1)
    for n in ('ws', 'rs', 'qg'): del parts[n]
    door.name = 'door_L'; door.hinge = 'doorL'; parts['door_L'] = parts.pop('door'); parts['door_R'] = door.copy('door_R', True, 'doorR'); parts['bonnet'].hinge = 'bonnet'; parts['boot'].hinge = 'boot'
    decals(parts)
    for n in ('fender', 'skirt', 'headlamp', 'taillamp'):          # a left and a right part each: one socket a side
        a = parts.pop(n); a.name = n + '_L'; a.mirror = False; parts[a.name] = a; parts[n + '_R'] = a.copy(n + '_R', True)
    parts['_ref'] = ref
    return parts

def decal(part, pts2, to3, ray, mat, lift=1.5, rings=(1.0, 0.0), onto=None, flip=False):
    """a thin painted plate lying on a part's skin (the side marker, the boot's roundel): its outline (2D) scaled toward its
    middle in rings, each point dropped onto the skin along `ray` and lifted `lift` mm off it; a fan at the middle (two rings
    of scale 1 and k < 1: a band, a painted line). onto: drop it on that part's skin instead; flip: then turn it to the car's
    other side (y -> -y)"""
    from mathutils.bvhtree import BVHTree
    sk = (onto or part).bm; sk.normal_update(); tree = BVHTree.FromBMesh(sk); c2 = tuple(sum(q[k] for q in pts2) / len(pts2) for k in range(2)); fy = -1 if flip else 1
    def drop(q):
        p3 = Vector(K.B(to3(q))); d = Vector(K.B(ray)).normalized(); hit = tree.ray_cast(p3 - d * 600, d, 1500)
        if hit[0] is None: return None, None
        nrm = hit[1] if hit[1].dot(d) < 0 else -hit[1]; w = hit[0] + nrm * lift; return (w.x, -w.y * fy, w.z), (nrm.x, -nrm.y * fy, nrm.z)
    loops = []
    for k in rings:
        L_ = [drop((c2[0] + (q[0] - c2[0]) * k, c2[1] + (q[1] - c2[1]) * k)) for q in (pts2 if k > 0 else [c2])]
        if any(a is None for a, _ in L_): return
        loops.append(L_)
    for A, Bq in zip(loops, loops[1:]):
        n = len(A)
        for i in range(n):
            j = (i + 1) % n
            if len(Bq) == 1: part.face([A[i][0], A[j][0], Bq[0][0]], mat, A[i][1])
            else: part.face([A[i][0], A[j][0], Bq[j][0], Bq[i][0]], mat, A[i][1])
def decals(parts):
    """the amber side marker on the wing ahead of the door, the boot lid's plain roundel"""
    m = 8; oval = lambda cx, cz, rx, rz: [(cx + rx * math.cos(a), cz + rz * math.sin(a)) for a in [2 * math.pi * k / m for k in range(m)]]
    decal(parts['fender'], oval(1422, 690, 24, 9), lambda q: (q[0], 900, q[1]), (0, -1, 0), 'painted.marker', lift=2.0)
    pts = [(32 * math.cos(a), 812 + 32 * math.sin(a)) for a in [math.pi * (k / 6 - 0.5) for k in range(7)]]
    decal_half(parts['boot'], pts, lambda q: (4300, q[0], q[1]), (-1, 0, 0), 'painted.badge')
    # the high-mounted stop lamp: a thin red strip on the deck just ahead of its rear edge, under the wing (photo_rear34_blue)
    decal_half(parts['boot'], [(0.0, 4372.0), (194.0, 4372.0), (200.0, 4377.0), (200.0, 4387.0), (194.0, 4392.0), (0.0, 4392.0)], lambda q: (q[1], q[0], 1300.0), (0, 0, -1), 'painted.hstop', hint=(0, 0, 1))
    # the fuel lid (the car's right only, photo_rear34_blue): its line painted on the rear wing over the arch's front half, from
    # under the shoulder down to the waist crease; a ring dropped on the body's (left) skin, then turned over to the right
    lid = rrect(3390, 3530, 798, 938, (34, 22, 22, 22), 2, slant=0.12); fuel = Part('fuellid', mirror=False)
    decal(fuel, lid, lambda q: (q[0], 900, q[1]), (0, -1, 0), 'paint.tone', lift=1.5, rings=(1.0, 0.95), onto=parts['body'], flip=True)
    parts['fuellid'] = fuel
def decal_half(part, pts2, to3, ray, mat, lift=1.5, hint=(1, 0, 0.4)):
    """a round plate on a mirrored part's centre line: the half outline (first and last points on the centre line) fanned to its middle"""
    from mathutils.bvhtree import BVHTree
    part.bm.normal_update(); tree = BVHTree.FromBMesh(part.bm)
    def drop(q):
        p3 = Vector(K.B(to3(q))); d = Vector(K.B(ray)).normalized(); hit = tree.ray_cast(p3 - d * 600, d, 1500)
        if hit[0] is None: return None
        nrm = hit[1] if hit[1].dot(d) < 0 else -hit[1]; w = hit[0] + nrm * lift; return (w.x, -w.y, w.z)
    c = drop((0.0, sum(q[1] for q in pts2) / len(pts2))); L = [drop(q) for q in pts2]
    if c is None or any(q is None for q in L): return
    for a, b in zip(L, L[1:]): part.face([a, b, c], mat, hint)

def rear_tub(body):
    """the rear well's inner tub (dark): a box from the arch liner's inner end (y ~625) in to y 330, its top flat at z 710 so the
    multilink's space (90..300 mm inboard of the wheel, z 550..650) stays clear, a wall at y 330 down to z 200"""
    xc, zc, r0 = ARCH_R; r = (r0 + 5) * 0.97; y0, y1, ztop, zlow = 632.0, 330.0, 710.0, 200.0
    arc = [(xc - r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    xl, xr = arc[0][0], arc[-1][0]
    body.face([(xl, y0, ztop), (xr, y0, ztop)] + [(x, y0, z) for x, z in reversed(arc)], 'dark', (0, 1, 0))
    prof = [(xl, zlow), (xl, ztop), (xr, ztop), (xr, zlow)]
    for (xa, za), (xb, zb) in zip(prof, prof[1:]): body.face([(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], 'dark', (xc - (xa + xb) / 2, 0, zc - (za + zb) / 2))
    body.face([(x, y1, z) for x, z in prof], 'dark', (0, 1, 0))

def _flange(bm, depth, pred):
    """a return flange on the open edges passing pred -> its faces"""
    before = set(bm.faces); bm.normal_update(); E = CB.open_edges(bm, pred)
    if not E: return []
    nrm = {}
    for e in E:
        for v in e.verts:
            if v not in nrm:
                nv = Vector((0, 0, 0))
                for f in v.link_faces: nv += f.normal
                nrm[v] = nv.normalized()
    r = bmesh.ops.extrude_edge_only(bm, edges=E); old = {tuple(round(c, 3) for c in v.co): v for v in nrm}
    for v in [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]: v.co -= nrm[old[tuple(round(c, 3) for c in v.co)]] * depth
    return [f for f in bm.faces if f not in before]

HINGES = [  # the hinge line a -> b and the angle at full open about it (degrees, the car's numbers, right-hand rule: render/car/hinge.ts)
    {'name': 'doorL', 'kind': 'door', 'a': [1560, 800, 400], 'b': [1578, 770, 900], 'open': 62},
    {'name': 'doorR', 'kind': 'door', 'a': [1560, -800, 400], 'b': [1578, -770, 900], 'open': -62},
    {'name': 'bonnet', 'kind': 'bonnet', 'a': [1335, -600, 966], 'b': [1335, 600, 966], 'open': 48},
    {'name': 'boot', 'kind': 'boot', 'a': [4050, 600, 1022], 'b': [4050, -600, 1022], 'open': 62}]
ORDER = ['body', 'fuellid', 'bonnet', 'boot', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR', 'grille', 'headlamp_L', 'headlamp_R', 'taillamp_L', 'taillamp_R',
         'wing', 'mirror_L', 'mirror_R']
# the base chassis is `body`; every other object sits in a socket a tuning kit may fill with its own part (docs/systems/136)
SOCKETS = {'bonnet': 'bonnet', 'boot': 'boot', 'door_L': 'doorL', 'door_R': 'doorR', 'fender_L': 'fenderL', 'fender_R': 'fenderR', 'skirt_L': 'skirtL', 'skirt_R': 'skirtR', 'bumperF': 'bumperF', 'bumperR': 'bumperR',
           'grille': 'grille', 'headlamp_L': 'headlampL', 'headlamp_R': 'headlampR', 'taillamp_L': 'taillampL', 'taillamp_R': 'taillampR', 'wing': 'wing', 'mirror_L': 'mirrorL', 'mirror_R': 'mirrorR'}
STYLE = {'length': 0.93, 'wheelbase': 0.96, 'height': 0.95, 'width': 1.0, 'drop': 15.0}
# stock wheels: 17 x 9J ET30, 245/45 R17, twin five-spoke. `hubs` are the tyres' middles (track 1480 / 1490), anchored 'centre'
from carlib import wheels as WH
import n33v2_interior as IC          # the cabin from the shared interior kit (docs/systems/139 §2-2c)
def cabin_trim():
    """the curves the interior kit's trim follows (carlib/interior.py trim_parts), on the cage's outer skin, left side:
    the A-pillar between the windscreen's side edge (row 3) and the side glass's upper edge (row 4), sf..st; the roof's
    sections rows 0..4 from the windscreen's top (st) to the rear window's (gt), the rail band from row 3; the door's sail
    (row 4..5, sf..sa: its dark corner) and its belt (row 5, sf..dr); the door card's top inner face (n33v2_interior)"""
    C = lambda a, b: range(CI[a], CI[b] + 1)
    ap = [(P[c][3], P[c][4]) for c in C('sf', 'st')]
    roof = [[P[c][r] for r in range(5)] for c in C('st', 'gt')]
    sail = [P[CI['sf']][4], P[CI['sa']][4], P[CI['sa']][5], P[CI['sf']][5]]
    D = IC.CAB['door']; belt_y = D['y'] - (D['z1'] - D['z0']) * math.tan(math.radians(D['lean']))
    return {'apillar': ap, 'roof': roof, 'rail': 3, 'sail': sail, 'belt': [P[c][5] for c in C('sf', 'dr')], 'belt_y': belt_y, 'pillar_t': 24.0, 'rail_t': 18.0}
WSPEC = WH.spec('twin', 17, width=9.0, et=30.0, tyre=(245, 45), caliper='iron')
HUBS = {'FL': [950, 740, 326], 'FR': [950, -740, 326], 'RL': [3670, 745, 326], 'RR': [3670, -745, 326]}
CAR = {'car': 'n33', 'order': ORDER, 'sockets': SOCKETS, 'hinges': HINGES, 'cage_parts': ('body', 'bonnet', 'boot', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R'), 'crease': crease,
       'swatches': AT.SWATCHES, 'swatch_rgb': AT.RGB, 'len': 4640.0, 'wb': 2720.0, 'roof': 1362.0, 'belt': 930.0, 'arch_f': ARCH_F, 'arch_r': ARCH_R, 'hubs': HUBS,
       'suspension': {'preset': 'bnr33', 'front': {'type': 'multilink'}, 'rear': {'type': 'multilink'}},
       'smooth_ref': ('body', 'boot', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R'),          # the rounded panels take their normals from the smooth reference (no tone patches)
       'crease_parts': ('bumperF',), 'no_bevel': lambda n, e: n == 'bonnet' and all(v.co.x < 160 for v in e.verts)}
def objects(parts, lod='race', pose=None): return K.objects(parts, CAR, lod, pose)
def export(out_dir, style=STYLE):
    AT.paint(os.path.join(out_dir, 'atlas.png'))
    IC.paste(os.path.join(out_dir, 'atlas.png'))          # the interior kit's picture in its corner
    wheels = lambda d, hubs: WH.car_parts(d, hubs, WSPEC, AT.WHEEL_RECT, AT.N, anchor='centre')
    IC.CAB['trim'] = cabin_trim(); interior = lambda d, xf: IC.parts(d, xf, AT.N)
    return K.export(out_dir, CAR, build, AT.uv, 'atlas.png', style, wheels, interior)

if __name__ == '__main__':
    parts = build(); objs = objects(parts); c = K.tri_counts(objs); print('race', c, 'total', sum(c.values()))
    PKG = os.environ.get('N33_OUT') or os.path.join(ROOT, 'render', 'car', 'n33', 'pkg2')
    if '--export' in sys.argv: os.makedirs(PKG, exist_ok=True); d = export(PKG, None if os.environ.get('N33_REAL') else STYLE); print(json.dumps(d['budget']))
    if '--sheet' in sys.argv:
        import n33v2_block_sheet; n33v2_block_sheet.sheet(sys.modules['__main__'], parts)
