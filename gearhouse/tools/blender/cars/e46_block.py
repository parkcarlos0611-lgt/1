# The E46 M3 coupe (stock M3) as a low-poly block: stage 2 of the pipeline (docs/decisions.md 2026-11-30 "FR Legends식
# 가벼운 제작", "블렌더 차 형상 규칙"; docs/systems/139 §2-2a pkg2; docs/systems/141 lamp recipe and part split).
# Every number is the car's (mm: x back from the nose, y to the car's LEFT, z up) and comes from
# docs/reference/e46/measured.json (sections, side lines, front_face, rear_face; photo_crosscheck wins where it differs).
# Method (carlib/block.py): one planned quad cage (rows run along the feature lines, columns across them), panels cut
# along the cage's own loops (gap + return flange), openings as inset loops, no booleans, nothing subdivided; the nose
# and the tail are built from the measured outlines. The model is made at the real proportions (the plates are checked
# against that); the FR Legends proportions are one transform at export (STYLE).
#   python tools/blender/cars/e46_block.py [--sheet] [--export]        E46_REAL=1: export the real proportions
import bpy, bmesh, math, json, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from carlib import body as CB
from carlib import block as K
from carlib.block import Part, pl, row, lerp, mid
import e46_atlas as AT
GAP = 2.0            # each panel edge pulled back by this: a 4 mm gap

# ------------------------------------------------------------------------------------------------ the cage's lines
# rows run along the car: 0 centre line, 1 and 2 across the screens / roof / deck, 3 the windscreen's side edge / the roof's
# outer line / the rear screen's side edge, 4 the bonnet's shut line / the pillar's crest / the roof's corner / the C-pillar's
# corner / the boot's shut line, 5 the side glass's upper edge, running on down the C-pillar's flank onto the rear wing's
# deck, 6 the belt line and the rear wing's deck edge, 7 the shoulder crease at handle height, 8 the shoulder's foot
# (over a wheel: the flare's top; behind the rear wheel: the bumper's seam), 9 10 11 the low concave band (its upper edge,
# its groove, its lower edge), 12 the tuck under it, 13 the door's bottom, 14 the skirt's bottom, 15 turned under
Z0 = pl([(1215, 966), (1260, 968), (1480, 1097), (1700, 1198), (1939, 1304), (2000, 1327), (2100, 1345), (2300, 1367), (2400, 1374), (2700, 1379), (2800, 1377), (3000, 1364), (3200, 1345), (3300, 1326),
         (3382, 1300), (3433, 1281), (3800, 1130), (3962, 1061), (4030, 1046), (4079, 1035), (4200, 1020), (4274, 1010), (4388, 985)])
R3 = row([(1440, 662, 975), (1590, 632, 1064), (1780, 585, 1176), (1965, 520, 1273), (2110, 500, 1322), (2400, 485, 1354), (2700, 484, 1359), (3000, 485, 1345), (3180, 486, 1314), (3340, 485, 1272),
          (3465, 514, 1220), (3606, 538, 1155), (3718, 556, 1102), (3835, 566, 1050), (3880, 570, 1040), (4100, 548, 1002), (4348, 525, 969)])
R4 = row([(305, 672, 714), (370, 685, 739), (430, 694, 755), (490, 700, 770), (550, 709, 779), (610, 715, 792), (670, 721, 803), (730, 724, 813), (850, 733, 829), (970, 739, 843), (1090, 742, 858),
          (1210, 742, 872), (1330, 736, 890), (1376, 730, 901), (1473, 707, 954), (1645, 665, 1062), (1840, 613, 1179), (2028, 556, 1270), (2180, 546, 1310), (2400, 535, 1338), (2640, 534, 1341),
          (2900, 540, 1330), (3040, 545, 1318), (3200, 553, 1288), (3345, 575, 1240), (3450, 600, 1185), (3600, 618, 1120), (3718, 628, 1070), (3840, 631, 1020), (3940, 628, 1005), (4040, 619, 996),
          (4140, 607, 987), (4240, 589, 981), (4340, 574, 968)])
_R5 = row([(1507, 742, 919), (1600, 716, 976), (1700, 689, 1045), (1840, 648, 1132), (1920, 625, 1179), (2000, 602, 1219), (2090, 583, 1252), (2160, 572, 1273), (2240, 565, 1287), (2400, 558, 1301),
           (2640, 557, 1303), (2769, 564, 1298), (2856, 578, 1279), (2960, 580, 1267), (3040, 590, 1250), (3120, 602, 1226), (3220, 620, 1189), (3364, 650, 1115), (3433, 680, 1050), (3600, 672, 1010),
           (3718, 670, 996), (3840, 668, 985), (4100, 650, 972), (4250, 628, 962), (4330, 612, 952)])
_R6 = row([(1510, 744, 908), (1600, 748, 910), (1760, 756, 913), (2000, 761, 920), (2400, 764, 930), (2700, 764, 940), (2834, 744, 973), (3100, 732, 973), (3390, 709, 974), (3470, 712, 962), (3600, 712, 952),
           (3840, 706, 948), (4100, 676, 942), (4250, 660, 935), (4312, 652, 925)])
# the shoulder crease (measured at handle height, set 4 mm out: the style's explicit line)
R7 = row([(357, 771, 590), (430, 768, 700), (520, 772, 745), (650, 777, 775), (754, 780, 785), (912, 788, 792), (1030, 798, 793), (1300, 822, 788), (1400, 831, 786), (1600, 834, 794), (1800, 836, 802),
          (2000, 838, 810), (2200, 839, 816), (2400, 839, 820), (2800, 835, 832), (3000, 826, 836), (3200, 816, 840), (3400, 805, 844), (3500, 798, 846), (3600, 789, 846), (3800, 768, 848), (4000, 744, 848),
          (4100, 730, 848), (4223, 715, 824)])
_R8M = row([(1014, 874, 625), (1290, 857, 700), (1400, 858, 716), (1600, 861, 716), (2000, 866, 720), (2400, 869, 712), (2800, 865, 711), (2950, 866, 705), (3255, 880, 615)])
_R8T = row([(3718, 875, 613), (3840, 838, 616), (4100, 768, 622), (4289, 720, 628)])
R9 = row([(1060, 862, 566), (1200, 856, 560), (1400, 860, 560), (1600, 864, 562), (2000, 870, 564), (2400, 873, 566), (2600, 874, 568), (3000, 866, 570), (3210, 874, 566)])
R11 = row([(1060, 860, 532), (1300, 855, 524), (1600, 864, 526), (2000, 871, 530), (2400, 873, 534), (2700, 871, 536), (3000, 864, 536), (3210, 872, 532)])
R12 = row([(1150, 848, 400), (1600, 846, 400), (2400, 850, 396), (2800, 846, 392), (3110, 852, 400)])
R13 = row([(1158, 852, 288), (1550, 857, 286), (2050, 857, 282), (2250, 857, 296), (2550, 857, 302), (3093, 855, 300)])
GROOVE = 6.0
RING_F = (754.0, 315.0, 405.0); RING_R = (3485.0, 298.0, 392.0); LIP = 26.0          # the flares' top lines: the measured lip circles (radius 379, 366) + the flare's face
_YF = pl([(349, 806), (418, 842), (522, 866), (649, 876), (789, 878), (912, 878), (1014, 874), (1072, 866), (1158, 852)])
_YR = pl([(3093, 855), (3130, 864), (3180, 876), (3255, 882), (3485, 883), (3606, 882), (3718, 875), (3800, 866), (3877, 852)])
def ringpt(A, deg, rear=False):
    x = A[0] - A[2] * math.cos(math.radians(deg)); return (x, (_YR if rear else _YF)(x), A[1] + A[2] * math.sin(math.radians(deg)))
def ring_at_z(A, z, back, rear=False):
    """the ring's point at a height, on its front or its back half"""
    dx = math.sqrt(max(A[2] ** 2 - (z - A[1]) ** 2, 0.0)); x = A[0] + (dx if back else -dx); return (x, (_YR if rear else _YF)(x), z)

COLS = [('lead', {4: 305}), ('n1', {4: 430}), ('a1', {4: 522}), ('a2', {4: 649}), ('a3', {4: 789}), ('a4', {4: 912}), ('a6', {4: 1030, 7: 1030, 8: 1014}),
        ('br', {0: 1215, 1: 1222, 2: 1252, 3: 1335, 4: 1376, 5: 1420, 6: 1462, 7: 1300, 8: 1290}),
        ('sb', {0: 1260, 1: 1270, 2: 1318, 3: 1440, 4: 1473, 5: 1507, 6: 1510, 7: 1420, 8: 1400, 9: 1391, 11: 1392, 12: 1404, 13: 1416}),
        ('sa', {0: 1480, 1: 1486, 2: 1515, 3: 1590, 4: 1645, 5: 1700}), ('s1', {0: 1700, 1: 1704, 2: 1725, 3: 1780, 4: 1840, 5: 1900}), ('st', {0: 1939, 1: 1945, 2: 1958, 3: 1965, 4: 2028, 5: 2090}),
        ('ra', {0: 2100, 3: 2110, 4: 2180, 5: 2240, 6: 2300}), ('r1', {0: 2480, 5: 2500}),
        ('dg', {0: 2740, 4: 2750, 5: 2769, 6: 2700, 7: 2727, 8: 2722, 9: 2700, 11: 2692, 12: 2648, 13: 2610}), ('qf', {0: 2856, 5: 2856, 6: 2834, 7: 2834, 13: 2800}), ('q1', {0: 3040, 6: 3040, 7: 2990, 13: 2950}),
        ('q2', {0: 3180, 3: 3180, 4: 3200, 5: 3220, 6: 3220, 7: 3240, 8: 3255}), ('q3', {0: 3382, 1: 3372, 2: 3352, 3: 3340, 4: 3345, 5: 3364, 6: 3390, 7: 3370, 8: 3364}),
        ('qt', {0: 3520, 3: 3465, 4: 3450, 5: 3433, 6: 3400, 7: 3470, 8: 3485}), ('b1', {0: 3680, 3: 3606}), ('b2', {0: 3830, 3: 3718}), ('gb', {0: 3962, 1: 3955, 2: 3915, 3: 3835, 4: 3840}),
        ('bl', {0: 4030, 1: 4020, 2: 3985, 3: 3880, 4: 3840}), ('dk', {0: 4200, 2: 4190, 3: 4100}), ('te', {0: 4388})]
CI = {n: i for i, (n, _) in enumerate(COLS)}
def colx(c, r):
    d = COLS[c][1]; ks = sorted(d)
    if r <= ks[0]: return float(d[ks[0]])
    if r >= ks[-1]: return float(d[ks[-1]])
    for a, b in zip(ks, ks[1:]):
        if a <= r <= b: return d[a] + (d[b] - d[a]) * (r - a) / (b - a)
OVER = {('lead', 4): (305, 672, 714), ('lead', 5): (322, 726, 689), ('lead', 6): (340, 748, 660), ('lead', 7): (357, 771, 590), ('lead', 8): (371, 780, 541),          # the wing's leading edge: round the lamp's outer end to the bumper's top
        ('br', 0): (1215, 0, 966), ('br', 1): (1222, 220, 962), ('br', 2): (1252, 465, 948), ('br', 3): (1335, 640, 925), ('br', 4): (1376, 730, 901), ('br', 5): (1420, 737, 904), ('br', 6): (1462, 741, 906),
        ('sb', 1): (1270, 220, 964), ('sb', 2): (1318, 465, 958), ('st', 1): (1945, 190, 1299), ('st', 2): (1958, 400, 1288),
        ('q3', 1): (3372, 180, 1296), ('q3', 2): (3352, 360, 1285), ('gb', 1): (3955, 190, 1060), ('gb', 2): (3915, 400, 1057),
        ('bl', 0): (4030, 0, 1046), ('bl', 1): (4020, 200, 1043), ('bl', 2): (3985, 405, 1040), ('dk', 0): (4200, 0, 1020), ('dk', 1): (4200, 265, 1014), ('dk', 2): (4190, 425, 1006),
        ('te', 0): (4388, 0, 985), ('te', 1): (4386, 288, 982), ('te', 2): (4372, 440, 975), ('te', 3): (4348, 525, 969), ('te', 4): (4340, 574, 968), ('te', 5): (4330, 612, 952), ('te', 6): (4312, 652, 925),
        ('te', 7): (4223, 715, 824), ('te', 8): (4289, 720, 628)}
ARCHPTS = {}
for n, deg in zip(('a1', 'a2', 'a3', 'a4'), (55, 75, 95, 113)): ARCHPTS[(n, 8)] = ringpt(RING_F, deg)
ARCHPTS[('n1', 8)] = ring_at_z(RING_F, 541, False); ARCHPTS[('a6', 8)] = ringpt(RING_F, 130)
for r, z in zip((9, 10, 11, 12, 13, 14), (566, 549, 532, 400, 288, 160)): ARCHPTS[('a6', r)] = ring_at_z(RING_F, z, True); ARCHPTS[('q2', r)] = ring_at_z(RING_R, z if r != 13 else 300, False, True)
ARCHPTS[('q2', 8)] = ringpt(RING_R, 54, True)
for n, deg in zip(('q3', 'qt', 'b1'), (72, 90, 108)): ARCHPTS[(n, 8)] = ringpt(RING_R, deg, True)
ARCHPTS[('b2', 8)] = ring_at_z(RING_R, 613, True, True)
NR = 16
def cage_point(c, r):
    n = COLS[c][0]
    if (n, r) in OVER: return tuple(float(v) for v in OVER[(n, r)])
    if (n, r) in ARCHPTS:
        p = ARCHPTS[(n, r)]
        if r == 10: return (p[0], p[1] - GROOVE, p[2])
        return p
    x = colx(c, r); front = c < CI['br']
    if r == 15: q = cage_point(c, 14); return (q[0], q[1] - 60, q[2] - 8)
    if r == 14: return (x, R13[0](x) - 3, 160.0)
    if r == 13: return (x, R13[0](x), R13[1](x))
    if r == 12: return (x, R12[0](x), R12[1](x))
    if r in (9, 11): R = R9 if r == 9 else R11; return (x, R[0](x), R[1](x))
    if r == 10: return (x, (R9[0](x) + R11[0](x)) / 2 - GROOVE, (R9[1](x) + R11[1](x)) / 2)
    if r == 8: R = _R8T if x > 3500 else _R8M; return (x, R[0](x), R[1](x))
    if r == 7: return (x, R7[0](x), R7[1](x))
    if r in (5, 6):
        if front:           # on the wing: two lines between the shut line and the crease, standing a little out of the chord (the wing's crest)
            a, b = cage_point(c, 4), cage_point(c, 7); t = (r - 4) / 3.0; q = lerp(a, b, t); k = 7.0 if r == 5 else 5.0; return (q[0], q[1] + 0.5 * k, q[2] + 0.85 * k)
        R = _R5 if r == 5 else _R6; return (x, R[0](x), R[1](x))
    if r == 4: return (x, R4[0](x), R4[1](x))
    if r == 3: return (x, R3[0](x), R3[1](x))
    if r == 0: return (x, 0.0, Z0(x))
    # rows 1 and 2
    if CI['sb'] < c < CI['st']:           # the windscreen: between its foot and its head, crowned along its length
        t = (colx(c, 0) - 1260) / (1939 - 1260); q = lerp(OVER[('sb', r)], OVER[('st', r)], t); return (q[0], q[1], q[2] + 4 * t * (1 - t) * 16)
    if CI['st'] < c < CI['q3']: return (x, 195.0 if r == 1 else 385.0, Z0(colx(c, 0)) - (4 if r == 1 else 13))
    if CI['q3'] < c < CI['gb']: t = (colx(c, 0) - 3382) / (3962 - 3382); return lerp(OVER[('q3', r)], OVER[('gb', r)], t)
    raise KeyError((n, r))
def has(c, r):
    """whether the cage has a point there (the bonnet has its own grid; the low rows run arch to arch only)"""
    if r <= 3: return c >= CI['br']
    if r <= 8: return True
    return CI['a6'] <= c <= CI['q2']
P = [[cage_point(c, r) if has(c, r) else None for r in range(NR)] for c in range(len(COLS))]

def cell(i, j):
    """which part a cage cell belongs to, and its material"""
    I = lambda a, b: CI[a] <= i < CI[b]
    if j <= 2:
        if I('lead', 'br'): return None
        if I('br', 'sb'): return 'body', 'dark'
        if I('sb', 'st'): return 'ws', 'glass'
        if I('st', 'q3'): return 'body', 'paint'
        if I('q3', 'gb'): return 'rs', 'glass'
        if I('gb', 'bl'): return 'body', 'paint'
        return 'boot', 'paint'
    if j == 3: return None if I('lead', 'br') else ('boot', 'paint') if I('bl', 'te') else ('body', 'paint')
    if j == 4: return ('fender', 'paint') if I('lead', 'br') else ('body', 'paint')
    if j == 5:
        if I('lead', 'br'): return 'fender', 'paint'
        if I('sb', 'sa'): return 'door', 'dark'           # the mirror's sail in the glass's front corner
        if I('sa', 'dg'): return 'door', 'glass'
        if I('dg', 'qf'): return 'body', 'dark'           # the B-pillar's black face
        if I('qf', 'qt'): return 'qg', 'glass'
        return 'body', 'paint'
    if j == 7 and I('dk', 'te'): return None           # behind the arch, round the tail lamp's wrapped end: built from the lamp's edge (build), not across it
    if j <= 7: return ('fender', 'paint') if I('lead', 'sb') else ('door', 'paint') if I('sb', 'dg') else ('body', 'paint')
    if j <= 12: return ('fender', 'paint') if I('a6', 'sb') else ('door', 'paint') if I('sb', 'dg') else ('body', 'paint') if I('dg', 'q2') else None
    return ('skirt', 'paint') if I('a6', 'q2') else None

# the named character lines kept as creases whatever their angle: the shoulder crease, the low band's three lines
def _polyline(r, c0, c1): return [P[c][r] for c in range(CI[c0], CI[c1] + 1)]
CREASES = [_polyline(7, 'n1', 'te'), _polyline(9, 'a6', 'q2'), _polyline(10, 'a6', 'q2'), _polyline(11, 'a6', 'q2'), _polyline(5, 'lead', 'sb')]          # + the wing's crest (its tone changes on that line, not in patches)
def _near(v, line, tol=3.0):
    x, y, z = v.co.x, abs(v.co.y), v.co.z
    for a, b in zip(line, line[1:]):
        if a[0] - 2 <= x <= b[0] + 2:
            t = min(max((x - a[0]) / max(b[0] - a[0], 1e-6), 0), 1)
            if abs(a[1] + (b[1] - a[1]) * t - y) < tol + 1.5 and abs(a[2] + (b[2] - a[2]) * t - z) < tol: return True
    return False
def _onpoly(v, line, tol):
    """v within tol mm of the polyline (either side: |y|)"""
    q = Vector((v.co.x, abs(v.co.y), v.co.z))
    for a, b in zip(line, line[1:]):
        a, b = Vector(a), Vector(b); d = b - a; t = min(max((q - a).dot(d) / max(d.length_squared, 1e-9), 0), 1)
        if (a + d * t - q).length < tol: return True
    return False
def crease(e): return any(_near(e.verts[0], L) and _near(e.verts[1], L) for L in CREASES)

# ------------------------------------------------------------------------------------------------ the bonnet
ZC = pl([(93, 712), (135, 738), (300, 800), (500, 852), (754, 901), (1000, 940), (1215, 972)])          # its centre line, on the power dome
def bonnet_grid():
    """the bonnet's own grid: across it the centre line, the power dome's edge, the dome's foot, a line midway, the shut line (the
    cage's row 4); along it the wing's columns. Its leading edge runs over the kidneys and the lamps (front_face.bonnet_front_edge)"""
    cols = ['lead', 'n1', 'a1', 'a2', 'a3', 'a4', 'a6', 'br']; xc = [93, 250, 380, 560, 740, 890, 1040, 1215]; G = []
    for n, x0 in zip(cols, xc):
        s = P[CI[n]][4]; h = pl([(93, 0), (300, 9), (754, 16), (1215, 18)])(x0); yd = pl([(93, 205), (600, 250), (1215, 330)])(x0); z0 = ZC(x0)
        X = lambda y: x0 + (s[0] - x0) * (y / s[1]) ** 2.2
        yf = yd + 48; ym = (yf + s[1]) / 2; zf = z0 - h - (2 if n != 'lead' else 0)
        col = [(x0, 0.0, z0), (X(yd), yd, z0 - (1 if n != 'lead' else 0)), (X(yf), yf, zf), (X(ym), ym, (zf + s[2]) / 2 + (13 if n != 'lead' else 4)), s]
        if n == 'lead': col = [(93, 0, 712), (97, 205, 712), (104, 290, 706), (190, 463, 705), s]
        G.append(col)
    return G

# ------------------------------------------------------------------------------------------------ the front bumper (stock M3)
# front_face: bumper_top_line, front_bumper_openings (centre trapezoid intake, side opening with the fog lamp and the angled
# duct insert), plate_area, nose_centre_profile, bumper_bottom_lip
FB_Z = [540, 512, 405, 350, 298, 250, 215, 182]
FB_SET = [0, 0, 0, 4, 10, 30, 46, 82]           # set back from the face's line at each height (the lip tucks under)
FB_Y = [[0] * 8, [262, 262, 262, 262, 252, 215, 215, 215], [338, 338, 340, 330, 300, 247, 247, 247], [470, 470, 468, 444, 425, 400, 400, 400], [575, 575, 575, 575, 575, 560, 560, 560],
        [690, 690, 688, 690, 662, 650, 650, 650], [772] * 8]
XF = pl([(0, 12), (194, 13), (262, 16), (300, 26), (369, 40), (468, 93), (560, 128), (620, 151), (687, 200), (740, 255), (800, 345), (843, 418)])          # the face in plan (the plate band stands 10 mm proud of it)
XT = pl([(0, 77), (120, 83), (240, 91), (300, 111), (360, 127), (480, 166), (600, 213), (660, 238), (720, 289), (780, 371), (843, 423)])        # the top line in plan
def front_bumper():
    p = Part('bumperF'); G = []
    for k, ys in enumerate(FB_Y):
        col = []
        for m, z in enumerate(FB_Z):
            y = ys[m]; fade = 1 - (y / 843.0) ** 3
            x = XT(y) if m == 0 else XF(y) + FB_SET[m] * fade
            col.append((x, y, 541.0 if m == 0 and y < 300 else float(z)))
        G.append(col)
    end = []
    for m, z in enumerate(FB_Z): q = K_ring(RING_F, z, False); end.append((q[0], q[1] - (0 if m < 6 else (10, 40)[m - 6]), q[2]))
    G.append(end)
    # (stations, rows, steps (depth, inset, wall), floor, direction)
    holes = [(0, 1, 1, 2, [(-10, 0.0, 'paint'), (0, 0.03, 'paint')], 'paint', (1, 0, 0)),                    # the plate band: a pad standing proud
             (0, 2, 2, 5, [(70, 0.05, 'dark')], 'painted.mesh', (1, 0, 0)),                                   # the centre intake: a trapezoid, its mesh painted on the floor
             (3, 5, 2, 4, [(8, 0.04, 'paint'), (55, 0.06, 'dark')], 'painted.duct', (1, -0.3, 0))]             # the side opening: the duct insert's dark floor, the fog lamp standing in its outer end
    inhole = lambda i, j: any(a <= i < b and c <= j < d for a, b, c, d, _, _, _ in holes)
    p.grid(G, 'paint', lambda i, j: tuple(x - q for x, q in zip(G[i][j], (700, G[i][j][1] * 0.45, 400))), skip=inhole)
    for a, b, c, d, steps, floor, dv in holes: p.pocket(G, a, b, c, d, steps, dv, floor)
    # the fog lamp (fog_lens: centre y 625 z 347, 102 x 82, its front at x 161): a short bright bowl and a crowned lens
    n = ROUND['fog']; d = Vector((1, -0.6, 0)).normalized(); c = Vector((170, 628, 349)); u = Vector((-d.y, d.x, 0)); w = Vector((0, 0, 1))          # d: into the car, square to the bumper's face in plan there
    R = lambda ry, rz, off: [tuple(c + u * (ry * math.cos(a)) + w * (rz * math.sin(a)) + d * off) for a in [-2 * math.pi * k / n for k in range(n)]]
    r0, r1, r2, r3 = R(52, 42, 0), R(48, 38, 4), R(30, 24, 26), R(47, 37, 2)
    K.bands(p, [r0, r1], ['dark'], lambda m: tuple(-d)); K.bands(p, [r1, r2], ['painted.bowlwall'], lambda m: tuple(c - Vector(m) - d * 30)); p.face(r2, 'painted.bowl', tuple(-d))
    ap = tuple(c - d * 5)
    for k in range(n): p.face([r3[k], r3[(k + 1) % n], ap], 'lens', tuple(-d))
    return p
def K_ring(A, z, back, rear=False): return ring_at_z(A, z, back, rear)

# ------------------------------------------------------------------------------------------------ the rear bumper
# rear_face: rear_bumper_top_line, tail_profile_y0 / y500, rear_bumper_concave_band (its outline is the face in plan),
# exhaust_cutout (the black panel) and the four tips
RB_OUT = [(0, 4468), (40, 4468), (200, 4463), (390, 4451), (540, 4426), (680, 4383), (738, 4340), (772, 4270), (806, 4100), (840, 3960), (866, 3840)]          # (y, x): its rearmost line in plan
RB_ROWS = [(633, 71), (604, 6), (585, 0), (548, 13), (470, 19), (392, 19), (318, 62), (215, 128)]          # (z, set in from that line)
def rear_bumper():
    p = Part('bumperR'); n = len(RB_OUT); G = []
    for k, (y, x) in enumerate(RB_OUT):
        a = RB_OUT[max(k - 1, 0)]; b = RB_OUT[min(k + 1, n - 1)]; t = Vector((b[1] - a[1], b[0] - a[0])).normalized(); nx, ny = (-1.0, 0.0) if k <= 1 else (-abs(t.y), -abs(t.x))
        col = []
        for m, (z, d) in enumerate(RB_ROWS):
            side = pl([(3840, 0.3), (4100, 0.35), (4270, 0.7), (4340, 1.0)])(x) if k >= 6 else 1.0; d = d * side
            if k >= 8: z = (pl([(3840, 616), (4100, 622)])(x), 596, 580, 548, 470, 392, 318, 215 - (4100 - x) * 0.06)[m]          # the side: its top the seam, its foot rising a little to the arch
            col.append((x + nx * d, y + ny * d, float(z)))
        G.append(col)
    end = []
    for m in range(len(RB_ROWS)):
        z = G[-1][m][2]; q = ring_at_z(RING_R, max(z, 300.0), True, True) if m < 7 else (3877.0, 838.0, z)
        end.append((q[0], min(q[1], G[-1][m][1] + 8) - (0, 0, 0, 0, 0, 0, 6, 40)[m], z))
    G.append(end)
    cut = lambda i, j: 1 <= i < 4 and j >= 6
    p.grid(G, 'paint', lambda i, j: (G[i][j][0] - 4000, G[i][j][1] * 0.5, G[i][j][2] - 420), skip=cut)
    # the exhaust's black panel (exhaust_cutout: y 40..540, z 210..313, 130 mm in): a pocket in the valance
    H = p.pocket(G, 1, 4, 6, 7, [(118, 0.03, 'dark')], (-1, 0, 0), 'dark')
    for yc, zc in ((252, 271), (329, 270)):          # the tips: outer diameter 70, their ends at x 4415
        m_ = ROUND['pipe']; r0 = K.ring((4300, yc, zc), 'x', 35, m_); r1 = K.ring((4415, yc, zc), 'x', 35, m_); r2 = K.ring((4415, yc, zc), 'x', 29, m_); r3 = K.ring((4340, yc, zc), 'x', 29, m_)
        K.bands(p, [r0, r1], ['painted.silver'], lambda c: (0, c[1] - yc, c[2] - zc)); K.bands(p, [r1, r2], ['painted.silver'], lambda c: (1, 0, 0)); K.bands(p, [r2, r3], ['dark'], lambda c: (0, yc - c[1], zc - c[2])); p.face(r3, 'dark', (1, 0, 0))
    return p

# ------------------------------------------------------------------------------------------------ lamps (docs/systems/141 "등화류 만드는 법")
ROUND = {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8}; ROUND_CLOSE = {'lamp': 18, 'pipe': 12, 'fog': 12, 'mirror': 10}
# the head lamp's visible outline (front_face: headlamp_main_lens + corner_indicator_lens), from its inner low tip up and round
HL_OUT, HL_BOWLS, HL_SPLIT = AT.HL_OUT, AT.HL_BOWLS, AT.HL_SPLIT
HL_TOP = HL_OUT[:11]          # the outline from its inner foot over the top to the outer end: the bonnet's and the wing's edge          # the visible outline (front_face), the bowls (photo_crosscheck), where the corner lamp's lens begins
def head_lamp():
    """one dark case behind the lamp's own outline: a wall straight back to a back plate 30 mm in, in the plate a round
    shallow bowl a beam (a cone to a flat bright floor), the plate between and round them the dark ridge, the corner lamp's
    end a pale flat back; over it two separate crowned lenses (the beams', the corner lamp's), their edge 3 mm inside the
    body's surface. No bulbs, no patterns. The body-colour strip under the lamp down to the bumper's top belongs to it"""
    from mathutils.geometry import tessellate_polygon
    p = Part('headlamp'); n = ROUND['lamp']
    def din(q):           # into the car, square to the lamp's face in plan: it turns with the corner
        a, b = AT.hl_din(q[1]); return Vector((a, b, 0))
    O = HL_OUT; back = lambda q, d: tuple(Vector(q) + din(q) * d)
    R1 = [back(q, 30) for q in O]; C = mid(O)
    K.bands(p, [O, R1], ['dark'], lambda m: tuple(Vector(C) - Vector(m)))
    # the back plate with the bowls' holes, split at the corner lamp
    plane_x = lambda y, z: pl([(q[1], q[0]) for q in sorted([O[0], O[2], O[3], O[4], O[5], O[6], O[9]], key=lambda q: q[1])])(y)
    holes = []; hole3 = []
    for (yc, zc, r, deep) in HL_BOWLS:
        c = (plane_x(yc, zc), yc, zc); d = din(c); u = Vector((-d.y, d.x, 0)).normalized()
        h = [tuple(Vector(c) + u * (-r * math.cos(a)) + Vector((0, 0, r * math.sin(a))) + d * 30) for a in [2 * math.pi * (k + 0.5) / n for k in range(n)]]
        fl = [tuple(Vector(c) + u * (-r * 0.55 * math.cos(a)) + Vector((0, 0, r * 0.55 * math.sin(a))) + d * deep) for a in [2 * math.pi * (k + 0.5) / n for k in range(n)]]
        hole3.append(h); K.bands(p, [h, fl], ['painted.bowlwall'], lambda m, c=c, d=d: tuple(Vector(c) + d * 30 - Vector(m) - d * 40)); p.face(fl, 'painted.bowl', tuple(-d))
    main = K.clip(R1, 1, None, HL_SPLIT); corner = K.clip(R1, 1, HL_SPLIT, None)
    v3 = main + hole3[0] + hole3[1]; flat = lambda L: [Vector((q[1], q[2], 0)) for q in L]
    for t in tessellate_polygon([flat(main), flat(hole3[0]), flat(hole3[1])]): p.face([v3[i] for i in t], 'painted.hlcase', (-1, 0.2, 0))          # the case's face: painted (its eyebrow, its tone)
    p.face(corner, 'painted.corner', (-0.7, 0.7, 0))
    # the lenses: 3 mm inside the outline, crowned
    E = [back(q, 3) for q in K.inset(O, 3.0)]
    for loop, crown in ((K.clip(E, 1, None, HL_SPLIT), 9.0), (K.clip(E, 1, HL_SPLIT, None), 5.0)):
        c = mid(loop); d = din(c); ap = tuple(Vector(c) - d * crown)
        for a, b in zip(loop, loop[1:] + loop[:1]): p.face([a, b, ap], 'lens', tuple(-d))
    # the strip under the lamp: from the lamp's lower outline down to the bumper's top line
    low = [O[k] for k in (10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 0)]; top = [(XT(q[1]), q[1], 541.0) for q in low]          # each point straight down to the bumper's top line: quads, no fans
    for a, b, c, d in zip(low, low[1:], top[1:], top): p.face([a, b, c, d], 'paint', (-1, 0.3, 0.1))
    p.face([O[9], O[10], top[0], (371, 780, 541)], 'paint', (-1, 0.5, 0.1))          # the outer end: lamp to the wing's leading edge at the bumper's top (no dark wedge)
    return p

# the tail lamps (rear_face: tail_lamp_body_part, tail_lamp_lid_part), rear view outlines (y, z); x from the tail's surface
TL_BODY, TL_LID = AT.TL_BODY, AT.TL_LID
_TXC = pl([(600, 4400), (633, 4397), (660, 4393), (700, 4386), (790, 4369), (880, 4364), (935, 4368), (985, 4388)])          # the tail's centre profile (boot_lid_centre_profile, its ledge left to the plate recess)
_TD = pl([(0, 0), (250, 7), (400, 20), (500, 37), (575, 50), (660, 80), (715, 140), (747, 190)])                                # how far the tail falls away from the centre in plan (tail_profile_y500, the lamps' corners)
def tp(y, z): return (_TXC(z) - _TD(abs(y)), y, z)
def tail_lamp(name, outline, bands_, hinge=None):
    """a tail lamp by the recipe: a dark tray 28 mm deep behind the outline, band plates 3 mm behind the glass (each a flat
    colour: the clear part above, the red below), a nearly flat clear lens 2 mm inside (crowned 5 mm)"""
    p = Part(name, hinge=hinge); O = [tp(y, z) for y, z in outline]; C = mid(O)
    def dn(q): t = min(max((q[1] - 600) / 150.0, 0), 1); return Vector((-1, -0.25 - 0.9 * t, 0)).normalized()          # into the car: the lamp wraps the corner
    back = lambda L, d: [tuple(Vector(q) + dn(q) * d) for q in L]
    R1 = back(K.inset(O, 7.0), 28)
    K.bands(p, [O, R1], ['dark'], lambda m: tuple(Vector(C) - Vector(m))); p.face(R1, 'dark', (1, 0.3, 0))
    plate = back(K.inset(O, 5.0), 3)
    for z0, z1, sw in bands_:
        q = K.clip(plate, 2, z0 + 1.5 if z0 else None, z1 - 1.5 if z1 else None)
        if len(q) >= 3: p.face(q, 'painted.' + sw, (1, 0.3, 0))
    E = K.inset(O, 2.0); c = mid(E); ap = tuple(Vector(c) - dn(c) * 5); E = back(E, 1)
    for a, b in zip(E, E[1:] + E[:1]): p.face([a, b, ap], 'lens', (1, 0.3, 0))
    return p

def kidney(p):
    """a kidney grille (front_face.kidney_outer / kidney_opening): the surround (painted silver, no chrome reflections: doc 141) standing 6 mm proud, the opening inside it
    (e46_atlas.kidney_open: the photo's surround, wider at the sides) sunk 35 mm, its eleven slats painted on the floor (e46_atlas: silver-grey bars on black, the top shaded)"""
    O = AT.KIDNEY
    I = AT.kidney_open(O, inset=K.inset); base = [(q[0] + 7, q[1], q[2]) for q in O]; O2 = [(q[0] - 1, q[1], q[2]) for q in O]; I2 = [(q[0] - 1, q[1], q[2]) for q in I]; F = [(q[0] + 36, q[1], q[2]) for q in K.inset(I, 2.0)]; C = mid(O)
    K.bands(p, [base, O2], ['painted.silver'], lambda m: tuple(Vector(m) - Vector(C))); K.bands(p, [O2, I2], ['painted.silver'], lambda m: (-1, 0, 0)); K.bands(p, [I2, F], ['dark'], lambda m: tuple(Vector(C) - Vector(m)))
    p.face(F, 'painted.slats', (-1, 0, 0))
    return O

def nose_panel(bon, KO):
    """the body-colour nose round the kidneys (front photo): the divider between them and the strip under them down to the
    bumper's top line, so nothing dark shows through between the kidneys, the lamps and the bumper"""
    for k in range(3, 6): a, b = KO[k], KO[k + 1]; bon.face([a, b, (b[0], 0.0, b[2]), (a[0], 0.0, a[2])], 'paint', (-1, 0, 0))
    L = [KO[6], KO[7], KO[8], KO[9], KO[10], (90.0, 262.0, 548.0), (XT(HL_OUT[0][1]), HL_OUT[0][1], 541.0)]; Bq = [(XT(q[1]), q[1], 541.0) for q in L]
    bon.face([(KO[6][0], 0.0, KO[6][2]), KO[6], Bq[0], (XT(0.0), 0.0, 541.0)], 'paint', (-1, 0, 1))
    for i in range(len(L) - 1): bon.face([L[i], L[i + 1], Bq[i + 1], Bq[i]], 'paint', (-1, 0, 1))

def mirror_part(side):
    """the door mirror (body.mirror_L: housing x 1599..1783, y 755..945, z 915..1037): a housing fuller at its glass and
    tapering forward to a blunt nose, swept back toward its outer end, on a stalk from the sail in the glass's front corner"""
    p = Part('mirror_' + ('L' if side > 0 else 'R'), mirror=False, hinge='doorL' if side > 0 else 'doorR', mid_z=978.0); Y = lambda q: (q[0], q[1] * side, q[2]); n = ROUND['mirror']
    def oval(c, ry, rz, pw=2.5):
        out = []
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n; cy, sz = math.cos(a), math.sin(a); y = c[1] + ry * math.copysign(abs(cy) ** (2 / pw), cy); out.append((c[0] + (y - 853) * 0.42, y, c[2] + rz * math.copysign(abs(sz) ** (2 / pw), sz)))
        return out
    R = [oval((1742, 853, 978), 90, 57), oval((1700, 852, 978), 88, 55), oval((1650, 846, 975), 66, 42), oval((1622, 838, 972), 30, 20)]
    R = [[Y(q) for q in r] for r in R]; cc = lambda m: (m[0] - 1690, (m[1] - 850 * side) * 1.0, m[2] - 978)
    K.bands(p, R, ['paint'] * 3, cc); p.face(R[3], 'paint', (-1, 0, 0))
    sc = lambda k, dx: [Y((q[0] - dx, 853 + (q[1] * side - 853) * k, 978 + (q[2] - 978) * k)) for q in R[0]]
    Ga, Gb = sc(0.86, 3), sc(0.82, 8)          # the housing's body-colour rim round the glass, a thin dark seal, the glass sunk in it
    K.bands(p, [R[0], Ga], ['paint'], lambda m: (1, 0, 0)); K.bands(p, [Ga, Gb], ['dark'], lambda m: (1, 0, 0)); p.face(Gb, 'painted.mirror', (1, 0, 0))          # the glass: a flat mid grey (no reflections)
    S0 = [(1560, 748, 938), (1650, 752, 940), (1650, 756, 914), (1560, 752, 912)]; S1 = [(1640, 790, 956), (1715, 792, 956), (1715, 794, 930), (1640, 792, 930)]
    for k in range(4):
        q = [Y(S0[k]), Y(S0[(k + 1) % 4]), Y(S1[(k + 1) % 4]), Y(S1[k])]; m = mid(q); p.face(q, 'paint', (m[0] - 1640, 0, m[2] - 935))
    return p

def lip_spoiler():
    """the boot lid's lip (rear_face.boot_lip_spoiler: x 4278..4394, z 979..1025, half width 578): a wedge section swept across the lid's rear edge"""
    p = Part('wing', hinge='boot'); S = []
    for y, dx, dz, k in ((0, 0, 0, 1.0), (300, -6, -3, 1.0), (500, -30, -12, 0.8), (578, -52, -20, 0.45)):
        S.append([(4290 + dx, y, 1003 + dz * 0.6), (4350 + dx, y, 1003 + dz + 18 * k), (4394 + dx, y, 1003 + dz + 23 * k), (4392 + dx, y, 985 + dz + 6 * k)])
    for a, b in zip(S, S[1:]):
        for k in range(3): p.face([a[k], a[k + 1], b[k + 1], b[k]], 'paint', ((0, 0, 1), (0, 0, 1), (1, 0, 0))[k])
    p.face(S[-1], 'paint', (0, 1, 0))
    return p

# ------------------------------------------------------------------------------------------------ the whole car
def build(close=False):
    ROUND.update(ROUND_CLOSE if close else {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8})
    parts = {n: Part(n) for n in ('body', 'bonnet', 'boot', 'ws', 'rs', 'qg', 'fender', 'skirt', 'grille')}; ref = Part('ref'); door = parts['door'] = Part('door', mirror=False); body = parts['body']
    for i in range(len(COLS) - 1):
        for j in range(NR - 1):
            t = cell(i, j)
            if not t: continue
            q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]; parts[t[0]].face(q, t[1]); ref.face(q, 'paint')          # the whole skin in one piece too: where the shading normals come from
    # ---- the headliner: the roof's cage again 14 mm under it, looking down, the interior photos' mid grey (from the 운전석 view the
    # roof's inside was body colour). Seen only from inside, so every other column and row of the roof's cells (st..q2, rows 0..4):
    # the roof is convex, so the coarser chords only sink a few mm further under it
    hl = lambda i, j: (P[i][j][0], P[i][j][1], P[i][j][2] - 14)
    for i0, i1 in ((CI['st'], CI['r1']), (CI['r1'], CI['qf']), (CI['qf'], CI['q2'])):
        for j0, j1 in ((0, 2), (2, 4)): body.face([hl(i0, j0), hl(i1, j0), hl(i1, j1), hl(i0, j1)], 'painted.liner', (0, 0, -1))
    body.face([hl(CI['q2'], 0), hl(CI['q2'] + 1, 0), hl(CI['q2'] + 1, 3), hl(CI['q2'], 3)], 'painted.liner', (0, 0, -1))
    # ---- the bonnet: its own grid, the wedge between kidney and lamp, the kidneys (they open with it)
    bon = parts['bonnet']; BG = bonnet_grid(); bon.grid(BG, 'paint', (0, 0, 1)); ref.grid(BG, 'paint', (0, 0, 1))
    gr = parts['grille']; gr.hinge = 'bonnet'; KO = kidney(gr)
    bon.face([BG[0][2], HL_OUT[2], HL_OUT[1], KO[12]], 'paint', (-1, 0.3, 0.1)); bon.face([BG[0][1], BG[0][2], KO[12], KO[13], KO[0]], 'paint', (-1, 0.2, 0.2))          # the nose beside the kidney: two near-flat faces (one 7-gon was 14 mm out of plane: a fold and dotted lines)
    bon.face([KO[12], HL_OUT[1], HL_OUT[0], (XT(HL_OUT[0][1]), HL_OUT[0][1], 541.0), (90, 262, 548), KO[10], KO[11]], 'paint', (-1, 0.2, 0))
    bon.face([BG[0][0], BG[0][1], KO[0], KO[1], (92, 0, 708)], 'paint', (-1, 0, 0.3)); bon.face([BG[0][2], BG[0][3], HL_OUT[3], HL_OUT[2]], 'paint', (-1, 0, 0.5)); bon.face([BG[0][3], BG[0][4], HL_OUT[5], HL_OUT[4], HL_OUT[3]], 'paint', (-1, 0, 0.5))
    nose_panel(bon, KO)
    parts['headlamp'] = head_lamp()
    # ---- the tail: the boot lid's rear face with the plate recess, the tail panel round the lamps (rear_face)
    E = [P[CI['te']][r] for r in range(9)]; boot = parts['boot']; rear = (1, 0, 0.1)
    edge = pl([(659, 430), (695, 462), (830, 523), (860, 535), (968, 574)])          # the lid's side edge (boot_lid_rear_view)
    T = lambda y, z: tp(y, z)
    boot.face([T(0, 862), T(288, 862), E[1], E[0]], 'paint', rear); boot.face([T(288, 862), T(351, 862), E[2], E[1]], 'paint', rear); boot.face([T(351, 862), T(edge(862), 862), E[4], E[3], E[2]], 'paint', rear)
    boot.face([T(288, 830), T(351, 830), T(351, 862), T(288, 862)], 'paint', rear); boot.face([T(351, 830), T(410, 825), T(518, 829), T(edge(862), 862), T(351, 862)], 'paint', rear)
    boot.face([T(288, 695), T(351, 712), T(351, 732), T(363, 764), T(385, 808), T(398, 821), T(410, 825), T(351, 830), T(288, 830)], 'paint', rear)          # between the recess and the lid's lamp
    boot.face([T(0, 659), T(430, 659), T(462, 699), T(368, 701), T(351, 712), T(288, 695), T(0, 695)], 'paint', rear)
    RG = [[T(0, 695), T(0, 862)], [T(288, 695), T(288, 862)]]
    boot.pocket(RG, 0, 1, 0, 1, [(14, 0.03, 'paint')], (-1, 0, 0), 'paint', rear)          # the plate recess (plate_recess_boot_lid: half width 288, z 690..850, 10..15 deep, the ledge over it)
    body.face([E[4], E[5], T(666, 891), T(552, 897)], 'paint', rear); body.face([E[5], E[6], T(691, 870), T(666, 891)], 'paint', (1, 0.5, 0.2)); body.face([E[6], E[7], T(691, 870)], 'paint', (1, 0.8, 0.2))
    body.face([T(0, 633), T(430, 633), T(430, 659), T(0, 659)], 'paint', rear); body.face([T(430, 633), E[8], T(738, 699), T(467, 700), T(462, 699), T(430, 659)], 'paint', rear)
    D8 = P[CI['dk']][8]; D7 = P[CI['dk']][7]          # the rear wing's side behind the arch, round the lamp's wrapped end: strips from the column ahead to the lamp's
    Dm = lambda z: lerp(D7, D8, (D7[2] - z) / (D7[2] - D8[2]))          # edge, so no face folds over the lamp (its side return meets the wing on a clean edge)
    LE = [E[7], T(743, 744), T(747, 714), T(738, 699)]; DE = [D7, Dm(744), Dm(714), Dm(699)]
    for k in range(3): body.face([DE[k], LE[k], LE[k + 1], DE[k + 1]], 'paint')
    body.face([DE[3], LE[3], E[8], D8], 'paint')
    parts['taillamp'] = tail_lamp('taillamp', TL_BODY, AT.TL_BODY_BANDS)
    parts['taillampLid'] = tail_lamp('taillampLid', TL_LID, AT.TL_LID_BANDS, hinge='boot')
    # ---- panel gaps: every edge two panels share pulled back, then a return flange; the body's door opening gets a jamb
    panels = ['body', 'bonnet', 'boot', 'door', 'fender', 'skirt']; bk = {n: parts[n].bkeys() for n in panels + ['ws', 'rs', 'qg']}
    onring = lambda v: abs(v.co.y) > 600 and v.co.z < 760 and any(abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 2.5 for A in (RING_F, RING_R))
    onlamp = lambda v: _onpoly(v, HL_TOP, 1.5)          # the bonnet's edge over a head lamp: no return flange (it hung behind the lens over the bowls' tops)
    for n in panels:
        others = set().union(*[set(bk[m]) for m in panels if m != n]) | (set(bk['rs']) if n == 'boot' else set())
        doorside = set(bk['door']) if n == 'body' else set()
        cut = {e for k, e in bk[n].items() if k in others}; jamb = {e for k, e in bk[n].items() if k in doorside}; bm = parts[n].bm
        CB.shrink(bm, list(bm.faces), GAP, lambda e: e in cut)
        if jamb: K.set_mat(_flange(bm, 55.0, lambda e: e in jamb), parts[n].L, 'paint')
        free = (lambda e: e in cut and e not in jamb) if n == 'body' else (lambda e: e not in jamb and not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05) and not (onring(e.verts[0]) and onring(e.verts[1])) and e.link_faces[0][parts[n].L] == b'paint' and not (onlamp(e.verts[0]) and onlamp(e.verts[1])))
        K.set_mat(_flange(bm, 14.0, free), parts[n].L, 'paint')
    # ---- glass: each opening's faces become a pane sunk in a seal (the door's glass is frameless: a thin dark seal)
    OFFC = lambda e: not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05)
    def glaze(src, dst, seal, recess, seal_mat):
        fs = [f for f in src.bm.faces if f[src.L] == b'glass']; g, s = CB.glass_and_seal(fs, seal=seal, recess=recess, thick=0, glass='glass', seal_mat=seal_mat, e_pred=OFFC)
        if src is dst: bmesh.ops.delete(src.bm, geom=fs, context='FACES_ONLY')
        CB.join(dst.bm, g); CB.join(dst.bm, s); g.free(); s.free()
    glaze(parts['ws'], body, 18, 4, 'rubber'); glaze(parts['rs'], body, 18, 4, 'rubber'); glaze(parts['qg'], body, 14, 4, 'dark'); glaze(door, door, 9, 4, 'dark')
    # ---- the base chassis where a bolt-on panel covers it: the hinge post behind the front wing's rear edge, the sill under the door (behind the skirt)
    c0 = CI['sb']
    for r in range(7, 13): a, b = P[c0][r], P[c0][r + 1]; body.face([(a[0] - 4, a[1] - 3, a[2]), (b[0] - 4, b[1] - 3, b[2]), (b[0] - 4, b[1] - 58, b[2]), (a[0] - 4, a[1] - 58, a[2])], 'paint', (1, 0, 0))
    a, b = P[c0][13], P[CI['dg']][13]; a = (a[0] - 4, a[1], a[2]); T_ = lambda q, dy, z=None: (q[0], q[1] - dy, q[2] - 4 if z is None else z)
    body.face([T_(a, 3), T_(b, 3), T_(b, 58), T_(a, 58)], 'paint', (0, 0, 1)); body.face([T_(a, 16), T_(b, 16), T_(b, 16, 170), T_(a, 16, 170)], 'dark', (0, 1, 0))
    # ---- inner skins (simple): the door's inner panel, the lids' undersides
    def inner(part, loop, off, rim0, front=None):
        """front: (x below which, its offset, its rim): the lid's leading edge, whose inner skin slopes back instead of dropping in front of the lamps and kidneys"""
        O_ = lambda q: front[1] if front and q[0] < front[0] else off; R_ = lambda q: front[2] if front and q[0] < front[0] else rim0
        a = [tuple(q[k] + R_(q)[k] for k in range(3)) for q in loop]; b = [tuple(q[k] + O_(q)[k] for k in range(3)) for q in loop]; c = mid(loop)
        b = [tuple((q[k] + (c[k] + off[k] - q[k]) * 0.04) if not (k == 1 and abs(q[1]) < 0.01) else 0.0 for k in range(3)) for q in b]
        part.face(b, 'dark', tuple(off))
        for k in range(len(loop)):
            q = [a[k], a[(k + 1) % len(a)], b[(k + 1) % len(a)], b[k]]; m = mid(q)
            if abs(q[0][1]) < 0.01 and abs(q[1][1]) < 0.01: continue
            part.face(q, 'dark', tuple(m[i] - c[i] - off[i] * 0.5 for i in range(3)))
    c0, c1 = CI['sb'], CI['dg']
    dl = [P[c][6] for c in range(c0, c1 + 1)] + [P[c1][r] for r in range(7, 14)] + [P[c][13] for c in range(c1 - 1, c0 - 1, -1)] + [P[c0][r] for r in range(12, 6, -1)]
    inner(door, dl, (0, -110, 0), (0, -16, 0))
    bl_ = [g[0] for g in BG] + [BG[-1][k] for k in (1, 2, 3, 4)] + [g[4] for g in BG[-2::-1]] + [BG[0][k] for k in (3, 2, 1)]; inner(bon, bl_, (0, 0, -34), (0, 0, -14), (400, (60, 0, -16), (10, 0, -6)))
    c0, c1 = CI['bl'], CI['te']
    tl = [P[c][0] for c in range(c0, c1 + 1)] + [P[c1][r] for r in (1, 2, 3, 4)] + [P[c][4] for c in range(c1 - 1, c0 - 1, -1)] + [P[c0][r] for r in (3, 2, 1)]; inner(boot, tl, (0, 0, -34), (0, 0, -14))
    # ---- the body's dark insides, so nothing is seen through: engine bay, cabin, boot (the real ones come later as sub-assets)
    def tub(x0, x1, y, zf, top0, top1, front=True, back=True):
        body.face([(x0, 0, zf), (x1, 0, zf), (x1, y, zf), (x0, y, zf)], 'dark', (0, 0, 1)); body.face([(x0, y, zf), (x1, y, zf), (x1, y, top1), (x0, y, top0)], 'dark', (0, -1, 0))
        if front: body.face([(x0, 0, zf), (x0, y, zf), (x0, y, top0), (x0, 0, top0)], 'dark', (1, 0, 0))
        if back: body.face([(x0, 0, zf), (x0, y, zf), (x0, y, top0), (x0, 0, top0)][:0] or [(x1, 0, zf), (x1, y, zf), (x1, y, top1), (x1, 0, top1)], 'dark', (-1, 0, 0))
    tub(330, 1240, 640, 200, 690, 900); tub(3990, 4290, 430, 480, 1000, 940)          # the engine tub's walls down to z 200: the front wells' inner wall below the hub
    # the cabin's dark box round the interior kit's parts (e46_interior.py): the floor under its carpet (z 245), the firewall
    # behind the dash, the quarter's inner wall behind the door, the back wall behind the rear seat's back, the deck under the parcel shelf
    body.face([(1440, 0, 200), (3590, 0, 200), (3590, 780, 200), (1440, 780, 200)], 'dark', (0, 0, 1)); body.face([(1440, 0, 200), (1440, 780, 200), (1440, 720, 900), (1440, 0, 950)], 'dark', (1, 0, 0))
    body.face([(3590, 0, 200), (3590, 760, 200), (3590, 660, 972), (3590, 0, 972)], 'dark', (-1, 0, 0)); body.face([(3590, 0, 972), (3590, 660, 972), (3900, 540, 1004), (3950, 0, 1008)], 'dark', (0, 0, 1))
    body.face([(2740, 780, 200), (3590, 760, 200), (3590, 660, 972), (2740, 740, 930)], 'dark', (0, -1, 0))
    # ---- bumpers, then every arch: the flare's face down to the lip (the measured lip circle), the lip rolled in, the liner
    parts['bumperF'] = front_bumper(); parts['bumperR'] = rear_bumper()
    for n in ('body', 'fender', 'skirt', 'bumperF', 'bumperR'):
        bm = parts[n].bm; L = parts[n].L
        for A in (RING_F, RING_R):
            on = lambda v: abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 2.5 and abs(v.co.y) > 600 and v.co.z < 760
            E_ = [e for e in bm.edges if len(e.link_faces) == 1 and on(e.verts[0]) and on(e.verts[1])]
            if not E_: continue
            inw = lambda v: Vector((0, 1 if v.co.y < 0 else -1, 0)); rad = lambda v: Vector((A[0] - v.co.x, 0, A[1] - v.co.z)).normalized()
            nf0, ne0 = CB.extrude_boundary(bm, E_, lambda v: rad(v) * LIP - inw(v) * 4); K.set_mat(nf0, L, 'paint')            # the flare's face, leaning out to the lip
            nf1, ne1 = CB.extrude_boundary(bm, ne0, lambda v: inw(v) * 16 + rad(v) * 3); K.set_mat(nf1, L, 'paint')             # the lip rolled in
            nf2, _ = CB.extrude_boundary(bm, ne1, lambda v: inw(v) * 240 + Vector(((A[0] - v.co.x) * 0.04, 0, (A[1] - v.co.z) * 0.04))); K.set_mat(nf2, L, 'dark')
    rear_tub(body)
    parts['wing'] = lip_spoiler(); parts['mirror_L'] = mirror_part(1); parts['mirror_R'] = mirror_part(-1)
    for n in ('ws', 'rs', 'qg'): del parts[n]
    door.name = 'door_L'; door.hinge = 'doorL'; parts['door_L'] = parts.pop('door'); parts['door_R'] = door.copy('door_R', True, 'doorR'); parts['bonnet'].hinge = 'bonnet'; parts['boot'].hinge = 'boot'
    decals(parts)
    for n in ('fender', 'skirt', 'headlamp', 'taillamp', 'taillampLid'):          # a left and a right part each: one socket a side
        a = parts.pop(n); a.name = n + '_L'; a.mirror = False; parts[a.name] = a; parts[n + '_R'] = a.copy(n + '_R', True)
    parts['_ref'] = ref
    return parts
def decal(part, pts2, to3, ray, mat, lift=1.5, rings=(1.0, 0.0), half=False):
    """a thin painted plate lying on a part's skin (badges, the gill): its outline (2D, in the chart's own numbers) scaled
    toward its middle in rings, each point dropped onto the skin along `ray` (car numbers) and lifted `lift` mm off it along
    the skin's normal; quads between the rings, a fan at the middle. half: the outline's first and last points lie on
    the centre line (a mirrored part's half badge)"""
    from mathutils.bvhtree import BVHTree
    part.bm.normal_update(); tree = BVHTree.FromBMesh(part.bm); c2 = tuple(sum(q[k] for q in pts2) / len(pts2) for k in range(2))
    if half: c2 = (0.0, c2[1])
    def drop(q):
        p3 = Vector(K.B(to3(q))); d = Vector(K.B(ray)).normalized(); hit = tree.ray_cast(p3 - d * 600, d, 1500)
        if hit[0] is None: return None, None
        nrm = hit[1] if hit[1].dot(d) < 0 else -hit[1]; w = hit[0] + nrm * lift; return (w.x, -w.y, w.z), (nrm.x, -nrm.y, nrm.z)
    loops = []
    for k in rings:
        L_ = [drop((c2[0] + (q[0] - c2[0]) * k, c2[1] + (q[1] - c2[1]) * k)) for q in (pts2 if k > 0 else [c2])]
        if any(a is None for a, _ in L_): return
        loops.append(L_)
    for A, Bq in zip(loops, loops[1:]):
        n = len(A)
        for i in range(n if not half else n - 1):
            j = (i + 1) % n
            if len(Bq) == 1:
                if half and i == n - 1: continue
                part.face([A[i][0], A[j][0], Bq[0][0]], mat, A[i][1])
            else: part.face([A[i][0], A[j][0], Bq[j][0], Bq[i][0]], mat, A[i][1])
def decals(parts):
    """the painted plates on the skin: the bonnet's and the boot lid's roundels (plain discs, no mark), the gill behind the
    front wheel and the side strip under it on the wing (e46_atlas paints them)"""
    m = ROUND['lamp'] // 2 + 2
    half = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in [math.pi * (k / m - 0.5) for k in range(m + 1)]]          # (y, along) from the centre line round and back
    decal(parts['bonnet'], [(y, 190 + a) for y, a in half(41)], lambda q: (q[1], q[0], 1200), (0, 0, -1), 'painted.badge', half=True)
    decal(parts['boot'], [(y, 935 + a) for y, a in half(36)], lambda q: (4300, q[0], q[1]), (-1, 0, 0), 'painted.badge', half=True)
    gill = [(1150, 734), (1260, 736), (1372, 738), (1386, 724), (1378, 694), (1260, 691), (1150, 688), (1134, 698), (1130, 712), (1134, 726)]
    decal(parts['fender'], gill, lambda q: (q[0], 900, q[1]), (0, -1, 0), 'painted.gill', lift=2.5)          # one fan over the wing's curve: lifted clear of the chord's sag
    strip = [(1222, 533), (1280, 533), (1338, 533), (1338, 521), (1280, 521), (1222, 521)]
    decal(parts['fender'], strip, lambda q: (q[0], 900, q[1]), (0, -1, 0), 'painted.strip')

def rear_tub(body):
    """the rear well's inner tub (dark): a box from the arch liner's inner end (y ~625, radius ~348) in to y 300, its top flat
    at z 705 over the whole arch so the multilink's space (90..300 mm inboard of the wheel, z 550..650) stays clear, a
    step face at the liner's end from its arc up to that top, a wall at y 300 down to z 200: nothing is seen through to
    the cabin, the quarter's inside or the other side"""
    xc, zc, r0 = RING_R; r = (r0 - LIP - 3) * 0.96; y0, y1, ztop, zlow = 625.0, 300.0, 705.0, 200.0
    arc = [(xc - r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    xl, xr = arc[0][0], arc[-1][0]
    body.face([(xl, y0, ztop), (xr, y0, ztop)] + [(x, y0, z) for x, z in reversed(arc)], 'dark', (0, 1, 0))          # the step from the liner's end up to the top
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
    {'name': 'doorL', 'kind': 'door', 'a': [1428, 812, 340], 'b': [1442, 790, 860], 'open': 62},
    {'name': 'doorR', 'kind': 'door', 'a': [1428, -812, 340], 'b': [1442, -790, 860], 'open': -62},
    {'name': 'bonnet', 'kind': 'bonnet', 'a': [1330, -600, 925], 'b': [1330, 600, 925], 'open': 48},
    {'name': 'boot', 'kind': 'boot', 'a': [3890, 600, 1030], 'b': [3890, -600, 1030], 'open': 62}]
ORDER = ['body', 'bonnet', 'boot', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR', 'grille', 'headlamp_L', 'headlamp_R', 'taillamp_L', 'taillamp_R',
         'taillampLid_L', 'taillampLid_R', 'wing', 'mirror_L', 'mirror_R']
# the base chassis is `body`; every other object sits in a socket a tuning kit may fill with its own part (docs/systems/136)
SOCKETS = {'bonnet': 'bonnet', 'boot': 'boot', 'door_L': 'doorL', 'door_R': 'doorR', 'fender_L': 'fenderL', 'fender_R': 'fenderR', 'skirt_L': 'skirtL', 'skirt_R': 'skirtR', 'bumperF': 'bumperF', 'bumperR': 'bumperR',
           'grille': 'grille', 'headlamp_L': 'headlampL', 'headlamp_R': 'headlampR', 'taillamp_L': 'taillampL', 'taillamp_R': 'taillampR', 'taillampLid_L': 'taillampLidL', 'taillampLid_R': 'taillampLidR',
           'wing': 'wing', 'mirror_L': 'mirrorL', 'mirror_R': 'mirrorR'}
STYLE = {'length': 0.93, 'wheelbase': 0.96, 'height': 0.95, 'width': 1.0, 'drop': 15.0}
# stock M3 wheels and tyres: 225/45 R18 on 8J front, 255/40 R18 on 9J rear; the tyres' outer faces sit just inside the arch lips
from carlib import wheels as WH
import e46_interior as IC          # the cabin from the shared interior kit (docs/systems/139 §2-2c)
WSPEC = {'F': WH.spec('multi', 18, 8.0, 47, (225, 45)), 'R': WH.spec('multi', 18, 9.0, 26, (255, 40))}
def _hub(x, outer, s, side): d = WH.dims(s); return [x, side * (outer - d['outerY']), round(d['tyreR'])]
HUBS = {'FL': _hub(754, 866, WSPEC['F'], 1), 'FR': _hub(754, 866, WSPEC['F'], -1), 'RL': _hub(3485, 872, WSPEC['R'], 1), 'RR': _hub(3485, 872, WSPEC['R'], -1)}          # y: the mounting face
CAR = {'car': 'e46', 'order': ORDER, 'sockets': SOCKETS, 'hinges': HINGES, 'cage_parts': ('body', 'bonnet', 'boot', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R'), 'crease': crease,
       'swatches': AT.SWATCHES, 'swatch_rgb': AT.RGB, 'len': 4470.0, 'wb': 2731.0, 'roof': 1379.0, 'belt': 930.0, 'arch_f': RING_F, 'arch_r': RING_R, 'hubs': HUBS,
       'suspension': {'preset': 'f355', 'front': {'type': 'macpherson'}, 'rear': {'type': 'multilink'},          # docs/systems/139 §2-3c: the rig lays its points about the wheels
                      'look': {'arms': '#2a2c30', 'armGloss': 0.35, 'armKind': 'tube', 'upright': '#a2a5a9', 'spring': '#3a64a8', 'damper': '#2a2c30', 'caliper': '#3a3d42'}},
       'no_bevel': lambda n, e: n == 'bonnet' and all(v.co.x < 130 for v in e.verts),          # the nose's narrow faces round the kidneys: a bevel turned some over
       'smooth_ref': ('fender_L', 'fender_R'),          # the wing's crest takes its normals from a smooth reference (no tone patches), creases still split
       'slots': {'plateF': {'at': [0, 0, 465], 'n': [-1, 0, 0], 'w': 520, 'h': 110}, 'plateR': {'at': [4370, 0, 772], 'n': [1, 0, 0], 'w': 520, 'h': 110}}}
def objects(parts, lod='race', pose=None): return K.objects(parts, CAR, lod, pose)
def export(out_dir, style=STYLE):
    AT.paint(os.path.join(out_dir, 'atlas.png'))
    IC.paste(os.path.join(out_dir, 'atlas.png'))          # the interior kit's picture in its corner
    wheels = lambda d, hubs: WH.car_parts(d, hubs, WSPEC, AT.WHEEL_RECT, AT.N, anchor='mount')
    interior = lambda d, xf: IC.parts(d, xf, AT.N)
    return K.export(out_dir, CAR, build, AT.uv, 'atlas.png', style, wheels, interior)

if __name__ == '__main__':
    parts = build(); objs = objects(parts); c = K.tri_counts(objs); print('race', c, 'total', sum(c.values()))
    PKG = os.environ.get('E46_OUT') or os.path.join(ROOT, 'render', 'car', 'e46', 'pkg2_v2')          # the game's E46 is now e46v3_block.py's (render/car/e46/pkg2, 2026-11-30): this older build writes beside it
    if '--export' in sys.argv: os.makedirs(PKG, exist_ok=True); d = export(PKG, None if os.environ.get('E46_REAL') else STYLE); print(json.dumps(d['budget']))
    if '--sheet' in sys.argv:
        import e46_block_sheet; e46_block_sheet.sheet(sys.modules['__main__'], parts)
