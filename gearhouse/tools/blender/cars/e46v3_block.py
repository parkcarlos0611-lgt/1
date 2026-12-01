# The E46 M3 coupe (stock M3), v3: built from scratch by docs/systems/147 (the one car build rulebook), stage 3 "block":
# the base chassis and every bolt-on part made SEPARATELY, the FR Legends base-chassis way (147 §0-2, §4, §5): the chassis
# is a whole body with nothing bolted on (roof, pillars, quarters, tail panel, sills, fixed glass, and behind every part
# its real structure: radiator support and core face, bumper beams, frame rail ends, tow eyes, lamp buckets, the lamp
# shelf, inner fenders, strut tops, firewall, the engine bay's closed dark box (no invented engine: the engine workshop's
# mesh sits there), the cabin box, the boot tub, wheel wells, door jambs, the gutters under the lids); every bolt-on
# part is its own mesh with its own border loop and its own grid (it shares no point with the chassis), every border
# pulled back 2 mm (a 4 mm gap; bumpers 5 mm) and turned in as a 14 mm return flange (none over a lamp: 147 §5).
# Lamps are assemblies (147 §5-2): an opening 1.5 mm inside the panels' line, a dark bezel 6 mm, a case wall, a back
# plate, shallow bowls with a flat floor, one separate smooth crowned lens (a grid of rings, no fan).
# Flat colours only (147 §12 step 3: the user checks the block before any detail painting); the picture and the uvs are
# made for this geometry in the same run (e46v3_atlas.py).
#
# Every number is the car's (mm: x back from the nose, y to the car's LEFT, z up), at the real proportions; the FR
# Legends proportions are one transform at export (STYLE: length 0.93, wheelbase 0.96, height above the belt 0.95,
# width 1.00, 15 mm lower). Where numbers come from:
#   - docs/reference/e46/measured.json (from the user's 1:1 reference model, numbers only; photo_crosscheck wins): side
#     lines (belt, glass top, shoulder crease, lower swage band, door shut lines, sill), arch circles, sections, roof
#     profile, front_face (kidneys, head lamp lens outline, bowls, bumper top, bonnet front edge, intakes, fog lamp),
#     rear_face (tail lamp outlines, boot lid, rear bumper lines, exhaust cut-out and tips, plate recess), mirror
#   - the same 1:1 model's bumper frame extents (numbers only, read 2026-11-30): front beam x 100..250, z ~270..500,
#     to |y| ~620; rear beam x 4300..4424, z ~470..567, to |y| ~480; undercarriage z 108..452
#   - the feature lines' polylines below were distilled from those numbers for the first E46 block (rows of the side,
#     the tail's centre profile); kept as numbers
#   - ESTIMATED (no photo yet, 147 §14-2 ④⑤⑦: bumper-off front and rear, wheel wells): rail section, radiator support
#     posts, strut top height, boot floor height. Marked EST below; the user is asked for those photos
#   python tools/blender/cars/e46v3_block.py [--export]            E46V3_OUT=<dir> (default render/car/e46/pkg2: the game's E46 since 2026-11-30)
import bpy, bmesh, math, json, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from carlib import body as CB
from carlib import block as K
from carlib.block import Part, pl, row, lerp, mid
import e46v3_atlas as AT
GAP = 2.0; GAP_BUMPER = 2.5; FLANGE = 14.0; JAMB = 55.0

# ------------------------------------------------------------------------------------------------ the side's feature lines
# rows run along the car: 0 centre line, 1 2 across the screens, roof and deck, 3 the screens' side edge / the roof's
# outer line, 4 the bonnet's shut line / the A-pillar's crest / the roof's corner / the boot's shut line, 5 the side
# glass's upper edge (on the wing: its crest), 6 the belt line, 7 the shoulder crease, 8 the shoulder's foot (over a
# wheel the flare's top: the arch ring; behind the rear wheel the rear bumper's seam), 9 10 11 the low concave band,
# 12 the tuck under it, 13 the door's bottom, 14 the skirt's bottom, 15 turned under
Z0 = pl([(1215, 966), (1260, 968), (1480, 1097), (1700, 1198), (1939, 1304), (2000, 1327), (2100, 1345), (2300, 1367), (2400, 1374), (2700, 1379), (2800, 1377), (3000, 1364), (3200, 1345), (3300, 1326),
         (3382, 1300), (3433, 1281), (3800, 1130), (3962, 1061), (4030, 1046), (4079, 1035), (4200, 1020), (4274, 1010), (4388, 985)])
R1 = row([(1222, 220, 962), (1270, 220, 964), (1607, 205, 1148), (1945, 190, 1299), (2100, 195, 1341), (2400, 195, 1370), (2700, 195, 1375), (3000, 195, 1360), (3200, 195, 1341),
          (3372, 180, 1296), (3663, 185, 1178), (3955, 190, 1060), (4020, 200, 1043), (4200, 265, 1014), (4386, 288, 982)])
R2 = row([(1252, 465, 948), (1318, 465, 958), (1638, 432, 1139), (1958, 400, 1288), (2100, 385, 1332), (2400, 385, 1361), (2700, 385, 1366), (3000, 385, 1351), (3200, 385, 1332),
          (3352, 360, 1285), (3633, 380, 1171), (3915, 400, 1057), (3985, 405, 1040), (4190, 425, 1006), (4372, 440, 975)])
R3 = row([(1335, 640, 925), (1440, 662, 975), (1590, 632, 1064), (1780, 585, 1176), (1965, 520, 1273), (2110, 500, 1322), (2400, 485, 1354), (2700, 484, 1359), (3000, 485, 1345), (3180, 486, 1314), (3340, 485, 1272),
          (3465, 514, 1220), (3606, 538, 1155), (3718, 556, 1102), (3835, 566, 1050), (3880, 570, 1040), (4100, 548, 1002), (4348, 525, 969)])
R4 = row([(305, 672, 714), (370, 685, 739), (430, 694, 755), (490, 700, 770), (550, 709, 779), (610, 715, 792), (670, 721, 803), (730, 724, 813), (850, 733, 829), (970, 739, 843), (1090, 742, 858),
          (1210, 742, 872), (1330, 736, 890), (1376, 730, 901), (1473, 707, 954), (1645, 665, 1062), (1840, 613, 1179), (2028, 556, 1270), (2180, 546, 1310), (2400, 535, 1338), (2640, 534, 1341),
          (2900, 540, 1330), (3040, 545, 1318), (3200, 553, 1288), (3345, 575, 1240), (3450, 600, 1185), (3600, 618, 1120), (3718, 628, 1070), (3840, 631, 1020), (3940, 628, 1005), (4040, 619, 996),
          (4140, 607, 987), (4240, 589, 981), (4340, 574, 968)])
_R5 = [(1507, 742, 919), (1600, 716, 976), (1700, 689, 1045), (1840, 648, 1132), (1920, 625, 1179), (2000, 602, 1219), (2090, 583, 1252), (2160, 572, 1273), (2240, 565, 1287), (2400, 558, 1301),
       (2640, 557, 1303), (2769, 564, 1298), (2856, 578, 1279), (2960, 580, 1267), (3040, 590, 1250), (3120, 602, 1226), (3220, 620, 1189), (3364, 650, 1115), (3433, 680, 1050), (3600, 672, 1010),
       (3718, 670, 996), (3840, 668, 985), (4100, 650, 972), (4250, 628, 962), (4330, 612, 952)]
_R6 = [(1510, 744, 908), (1600, 748, 910), (1760, 756, 913), (2000, 761, 920), (2400, 764, 930), (2700, 764, 940), (2834, 744, 973), (3100, 732, 973), (3390, 709, 974), (3470, 712, 962), (3600, 712, 952),
       (3840, 706, 948), (4100, 676, 942), (4250, 660, 935), (4312, 652, 925)]
R7 = row([(357, 771, 590), (430, 768, 700), (520, 772, 745), (650, 777, 775), (754, 780, 785), (912, 788, 792), (1030, 798, 793), (1300, 822, 788), (1400, 831, 786), (1600, 834, 794), (1800, 836, 802),
          (2000, 838, 810), (2200, 839, 816), (2400, 839, 820), (2800, 835, 832), (3000, 826, 836), (3200, 816, 840), (3400, 805, 844), (3500, 798, 846), (3600, 789, 846), (3800, 768, 848), (4000, 744, 848),
          (4100, 730, 848), (4223, 715, 824)])
# the wing's crest rows (5, 6 ahead of the door): two lines between the shut line and the shoulder crease, standing a little
# out of the chord, running into the door's glass and belt lines at the door's front edge (no step across the gap)
def _wing(t, k): return [(x, R4[0](x) + (R7[0](x) - R4[0](x)) * t + 0.5 * k, R4[1](x) + (R7[1](x) - R4[1](x)) * t + 0.85 * k) for x in (360, 430, 522, 649, 789, 912, 1030, 1150, 1290)]
R5 = row(_wing(1 / 3, 7.0) + _R5); R6 = row(_wing(2 / 3, 5.0) + _R6)
_R8M = row([(1014, 874, 625), (1290, 857, 700), (1400, 858, 716), (1600, 861, 716), (2000, 866, 720), (2400, 869, 712), (2800, 865, 711), (2950, 866, 705), (3255, 880, 615)])
_R8T = row([(3718, 875, 613), (3840, 838, 616), (4100, 768, 622), (4289, 720, 628)])
R9 = row([(1060, 862, 566), (1200, 856, 560), (1400, 860, 560), (1600, 864, 562), (2000, 870, 564), (2400, 873, 566), (2600, 874, 568), (3000, 866, 570), (3210, 874, 566)])
R11 = row([(1060, 860, 532), (1300, 855, 524), (1600, 864, 526), (2000, 871, 530), (2400, 873, 534), (2700, 871, 536), (3000, 864, 536), (3210, 872, 532)])
R12 = row([(1150, 848, 400), (1600, 846, 400), (2400, 850, 396), (2800, 846, 392), (3110, 852, 400)])
R13 = row([(1158, 852, 288), (1550, 857, 286), (2050, 857, 282), (2250, 857, 296), (2550, 857, 302), (3093, 855, 300)])
GROOVE = 8.0          # the low swage: its lower wall faces up at n.z ~0.45, clear of the band tone step at 0.3 (6 mm sat on it: tone islands)
# the arches: the flare's top is the measured lip circle (front: centre 754/315, radius 379; rear 3485/298, 366) + the
# flare's face (26 mm); the lip is rolled in from it at export
RING_F = (754.0, 315.0, 405.0); RING_R = (3485.0, 298.0, 392.0); LIP = 26.0
_YF = pl([(349, 806), (418, 842), (522, 866), (649, 876), (789, 878), (912, 878), (1014, 874), (1072, 866), (1158, 852)])
_YR = pl([(3093, 855), (3130, 864), (3180, 876), (3255, 882), (3485, 883), (3606, 882), (3718, 875), (3800, 866), (3877, 852)])
def ringpt(A, deg, rear=False):
    x = A[0] - A[2] * math.cos(math.radians(deg)); return (x, (_YR if rear else _YF)(x), A[1] + A[2] * math.sin(math.radians(deg)))
def ring_deg(A, x): return math.degrees(math.acos(max(-1.0, min(1.0, (A[0] - x) / A[2]))))
def ring_at_z(A, z, back, rear=False):
    dx = math.sqrt(max(A[2] ** 2 - (z - A[1]) ** 2, 0.0)); x = A[0] + (dx if back else -dx); return (x, (_YR if rear else _YF)(x), z)
LEAD8 = (371.0, 780.0, 541.0); AF8 = ring_at_z(RING_F, 541, False)          # the wing's foot at the bumper's top, the arch's front at that height

def pt(r, x):
    """the skin's point on row r at x (rows are splines along the car: the loft's guide curves)"""
    if r == 0: return (x, 0.0, Z0(x))
    if r in (1, 2, 3, 4, 5, 6, 7): R = (R1, R2, R3, R4, R5, R6, R7)[r - 1]; return (x, R[0](x), R[1](x))
    if r == 8:
        if x <= AF8[0]: t = (x - LEAD8[0]) / (AF8[0] - LEAD8[0]); return lerp(LEAD8, AF8, min(max(t, 0), 1))
        if x < 1014: return ringpt(RING_F, ring_deg(RING_F, x))
        if x <= 3255: return (x, _R8M[0](x), _R8M[1](x))
        if x < 3718: return ringpt(RING_R, ring_deg(RING_R, x), True)
        return (x, _R8T[0](x), _R8T[1](x))
    if r in (9, 11): R = R9 if r == 9 else R11; return (x, R[0](x), R[1](x))
    if r == 10: return (x, (R9[0](x) + R11[0](x)) / 2 - GROOVE, (R9[1](x) + R11[1](x)) / 2)
    if r == 12: return (x, R12[0](x), R12[1](x))
    if r == 13: return (x, R13[0](x), R13[1](x))
    if r == 14: return (x, R13[0](x) - 3, 160.0)
    if r == 15: q = pt(14, x); return (q[0], q[1] - 60, q[2] - 8)
    raise KeyError(r)

# ------------------------------------------------------------------------------------------------ the columns (shut lines)
# each named column is an x per row (linear between the rows given, clamped beyond); a part's grid runs between named
# columns and puts its own stations between them (EDGE), so a part and the chassis follow the same line on their own grids
COLS = [('lead', {4: 305, 8: 371}), ('af', {4: 430, 8: 418}), ('ab', {4: 1030, 7: 1030, 8: 1014}),
        ('br', {0: 1240, 1: 1252, 2: 1298, 3: 1412, 4: 1440, 5: 1420, 6: 1462, 7: 1300, 8: 1290}),          # rows 0..4: the bonnet's rear edge = the cowl's front, ~20 mm ahead of the windscreen's base (sb)
        ('sb', {0: 1260, 1: 1270, 2: 1318, 3: 1440, 4: 1473, 5: 1507, 6: 1510, 7: 1420, 8: 1400, 9: 1391, 11: 1392, 12: 1404, 13: 1416}),
        ('sa', {0: 1480, 3: 1590, 4: 1645, 5: 1700}), ('st', {0: 1939, 1: 1945, 2: 1958, 3: 1965, 4: 2028, 5: 2090}),
        ('dg', {4: 2750, 5: 2769, 6: 2700, 7: 2727, 8: 2722, 9: 2700, 11: 2692, 12: 2648, 13: 2610}),
        ('qf', {0: 2856, 5: 2856, 6: 2834, 7: 2834, 13: 2800}),
        ('q2', {0: 3180, 3: 3180, 4: 3200, 5: 3220, 6: 3220, 7: 3240, 8: 3255}),
        ('q3', {0: 3382, 1: 3372, 2: 3352, 3: 3340, 4: 3345, 5: 3364, 6: 3390, 7: 3370, 8: 3364}),
        ('qt', {0: 3520, 3: 3465, 4: 3450, 5: 3433, 6: 3400, 7: 3470, 8: 3485}),
        ('b2', {0: 3830, 3: 3718}), ('gb', {0: 3962, 1: 3955, 2: 3915, 3: 3835, 4: 3840}),
        ('bl', {0: 4030, 1: 4020, 2: 3985, 3: 3880, 4: 3840}), ('dk', {0: 4200, 2: 4190, 3: 4100}), ('te', {0: 4388})]
CI = {n: i for i, (n, _) in enumerate(COLS)}
TE = {0: (4388, 0, 985), 1: (4386, 288, 982), 2: (4372, 440, 975), 3: (4348, 525, 969), 4: (4340, 574, 968), 5: (4330, 612, 952), 6: (4312, 652, 925), 7: (4223, 715, 824), 8: (4289, 720, 628)}
LEAD = {4: (305, 672, 714), 5: (320, 726, 690), 6: (337, 746, 666), 7: (357, 771, 582), 8: LEAD8}          # the wing's leading edge: on the lamp's outer end (HL_OUT 6, 7, 9), to the bumper's top
def colx(c, r):
    d = COLS[CI[c]][1]; ks = sorted(d)
    if r <= ks[0]: return float(d[ks[0]])
    if r >= ks[-1]: return float(d[ks[-1]])
    for a, b in zip(ks, ks[1:]):
        if a <= r <= b: return d[a] + (d[b] - d[a]) * (r - a) / (b - a)
def _zfix(r, back, A, rear=False):
    """a low row's point on an arch's edge (its height read from the row where it meets the circle)"""
    x = A[0] + (A[2] if back else -A[2]) * 0.8
    for _ in range(6): z = pt(r, x)[2] if r != 13 or not rear else 300.0; x = ring_at_z(A, z, back, rear)[0]
    return (x, pt(r, x)[1], z)
def colpt(c, r):
    """a named column's point on row r"""
    if c == 'lead' and r in LEAD: return LEAD[r]
    if c == 'te' and r in TE: return TE[r]
    if c == 'ab' and r >= 9: return _zfix(r, True, RING_F)
    if c == 'q2' and r >= 9: return _zfix(r, False, RING_R, True)
    if c == 'af' and r == 8: return AF8
    return pt(r, colx(c, r))

def _arc_segment(cA, cB, r): return r == 8 and ((cA, cB) == ('af', 'ab') or (cA, cB) == ('q2', 'b2'))
def segpt(cA, cB, r, s):
    """a point s of the way from column cA to cB on row r: x between the two columns' points; over an arch row 8 runs round the ring by angle"""
    if s <= 0: return colpt(cA, r)
    if s >= 1: return colpt(cB, r)
    if _arc_segment(cA, cB, r):
        A, rear = (RING_F, False) if cA == 'af' else (RING_R, True); d0 = ring_deg(A, colpt(cA, 8)[0]); d1 = ring_deg(A, colpt(cB, 8)[0])
        return ringpt(A, d0 + (d1 - d0) * s, rear)
    a, b = colpt(cA, r), colpt(cB, r); x = a[0] + (b[0] - a[0]) * s; q = pt(r, x)
    if r in (5, 6, 7) and cA == 'lead':          # the wing's tip beside the lamp: ruled from the lamp's edge, easing into the row
        w = s * s; return lerp(lerp(a, b, s), q, w)
    return q

def stations(cA, cB, rows, step=210.0, turn=14.0):
    """a segment's stations (s values, 0..1): curvature-driven (147 §6 T2): the cost of a stretch is its length / step plus
    its turning / turn degrees along the busiest of the given rows; stations equal in cost, neighbours' spacing ratio kept small"""
    best = None
    for r in rows:
        S = [k / 40 for k in range(41)]; P = [Vector(segpt(cA, cB, r, s)) for s in S]; c = [0.0]
        for k in range(1, 41):
            L = (P[k] - P[k - 1]).length; a = 0.0
            if 1 < k < 40:
                d0, d1 = P[k] - P[k - 1], P[k + 1] - P[k]
                if d0.length > 1e-6 and d1.length > 1e-6: a = math.degrees(d0.angle(d1))
            c.append(c[-1] + L / step + a / turn)
        if best is None or c[-1] > best[-1]: best = c
    n = max(1, math.ceil(best[-1] - 0.25)); out = [0.0]
    for j in range(1, n):
        t = best[-1] * j / n; k = next(i for i in range(41) if best[i] >= t); f = (t - best[k - 1]) / max(best[k] - best[k - 1], 1e-9); out.append((k - 1 + f) / 40)
    return out + [1.0]

class Grid:
    """a part's own grid over named columns: per segment its own stations (chosen once for the part), points from the rows"""
    def __init__(s, cols, rows, step=210.0): s.cols = cols; s.S = {(a, b): stations(a, b, rows, step) for a, b in zip(cols, cols[1:])}
    def line(s, r, c0=None, c1=None):
        i0 = s.cols.index(c0) if c0 else 0; i1 = s.cols.index(c1) if c1 else len(s.cols) - 1; out = []
        for a, b in zip(s.cols[i0:i1], s.cols[i0 + 1:i1 + 1]):
            out += [segpt(a, b, r, t) for t in s.S[(a, b)][:-1]]
        return out + [colpt(s.cols[i1], r)]
    def fill(s, p, r0, r1, c0, c1, mat, hint='out'):
        """the cells between rows r0..r1 and columns c0..c1; mat(band, column name) -> material or None"""
        for r in range(r0, r1):
            A, Bq = s.line(r, c0, c1), s.line(r + 1, c0, c1); seg = []
            i0 = s.cols.index(c0)
            for a, b in zip(s.cols[i0:s.cols.index(c1)], s.cols[i0 + 1:s.cols.index(c1) + 1]): seg += [a] * (len(s.S[(a, b)]) - 1)
            for k in range(len(A) - 1):
                m = mat(r, seg[k]) if callable(mat) else mat
                if m: p.face([A[k], A[k + 1], Bq[k + 1], Bq[k]], m, hint)
    def coarse_line(s, r, every=2):
        out = []
        for a, b in zip(s.cols, s.cols[1:]):
            T = s.S[(a, b)]; n = len(T) - 1; out += [segpt(a, b, r, T[k]) for k in sorted(set(list(range(0, n, every)) + [n]))[:-1]]
        return out + [colpt(s.cols[-1], r)]
    def cells(s, r0, r1, c0, c1, every=2, fine_top=True, fine_bot=False):
        """a flat panel's cells at a coarser spacing along the car (147 §7: no triangles where the panel is flat): within each
        segment every `every`-th station (the named columns always), and on the top row (fine_top: the band above keeps every
        station, e.g. over a crease) the skipped stations stay on the top edge (an n-gon, no T-junction). -> (points, column, row)"""
        i0 = s.cols.index(c0); out = []
        for a, b in zip(s.cols[i0:s.cols.index(c1)], s.cols[i0 + 1:s.cols.index(c1) + 1]):
            T = s.S[(a, b)]; n = len(T) - 1; keep = sorted(set(list(range(0, n, every)) + [n]))
            for r in range(r0, r1):
                for k0, k1 in zip(keep, keep[1:]):
                    top = [segpt(a, b, r, T[k]) for k in (range(k0, k1 + 1) if (fine_top and r == r0) else (k0, k1))]
                    bot = [segpt(a, b, r + 1, T[k]) for k in (range(k1, k0 - 1, -1) if (fine_bot and r == r1 - 1) else (k1, k0))]
                    out += [(q, a, r) for q in split_cell(top, bot)]
        return out
def split_cell(top, bot):
    """a cell with extra points on one long edge (top: left to right, bot: right to left), as clean faces: the long edge's
    first half fanned to the short edge's first corner, the rest to its second, one triangle between (no sliver from
    triangulating an n-gon with points in a line)"""
    if len(top) == 2 and len(bot) == 2: return [top + bot]
    if len(top) == 2: return [list(reversed(q)) for q in split_cell(bot, top)]
    if len(bot) != 2: return [top + bot]
    h = len(top) // 2; R_, L_ = bot          # bot runs right to left: R_ under the top's last point, L_ under its first
    out = [[top[i], top[i + 1], L_] for i in range(h)] + [[top[i], top[i + 1], R_] for i in range(h, len(top) - 1)]
    return out + [[top[h], R_, L_]]

# ------------------------------------------------------------------------------------------------ the face's outlines (front_face, rear_face)
# the head lamp's visible outline (headlamp_main_lens + corner_indicator_lens; the inner end read off the straight front
# photo, measured.json photo_crosscheck), from its inner low tip up and round
HL_OUT = [(114, 320, 594), (133, 358, 667), (148, 386, 693), (169, 432, 701), (230, 572, 706), (286, 686, 701), (320, 726, 690), (337, 746, 666), (356, 773, 602), (357, 771, 582), (344, 764, 577),
          (226, 625, 574), (199, 564, 575), (189, 544, 584), (183, 526, 592), (166, 476, 588), (159, 458, 577), (148, 425, 573), (139, 400, 581), (132, 378, 592)]
# refit 2026-11-30 to the straight front photo (plates/front.png, e46v3_photo.py: the lamp's pixels against the paint): the
# inner tip back to measured.json's lens tip (114, 311 / 133, 355: the smoked case's dark corner is lamp, the earlier
# read stopped at the reflector), every point snapped to the photo outline (mean 1.2 mm, p95 3.0 on the plate)
HL_BOWLS = [(431, 636, 60.0, 19.0), (580, 635, 60.0, 19.0)]          # photo: centres y 431 / 580, z 638, diameter ~133 (radius 60, 2 mm low: the ring stays inside the case plate's top edge); the floors' depth behind the opening
HL_PLATE = 12.0          # the case's back plate behind the opening
# the depth (a deviation from 147 §5-2's 60-99 mm reflectors and 25-35 mm case, kept to the rule "glass to bowl floor
# >= 25 mm": the lens crowns 9 mm out, so its middle is ~28 mm from the floors): the game's picture-space contact shadow
# darkens every pixel with a blocker more than 2 cm nearer toward the sun, and its occlusion one more than 5 cm nearer
# (render/live/renderer.ts AO_FS). A lamp inside deeper than 2 cm showed as black discs with lit crescents (in-game
# pictures 2026-11-30, and the block before it: its plate was also laid 30 mm behind the case's back by mistake, ~60 mm
# deep). Inside 2 cm the bowls keep their colours (147 §8-2: no black holes at phone size)
HL_SPLIT = 640.0          # the corner lamp's section begins here
def hl_din(y):
    """into the car, square to the head lamp's face in plan: it turns with the corner"""
    t = min(max((y - 560) / 200.0, 0), 1); v = Vector((1.0, -0.22 - 0.55 * t, 0)); return v.normalized()
TL_BODY = [(552, 897), (535, 880), (503, 780), (467, 700), (737, 701), (746, 714), (747, 744), (716, 824), (691, 870), (666, 889)]
TL_LID = [(518, 829), (411, 826), (395, 821), (385, 809), (363, 764), (350, 732), (354, 713), (368, 701), (462, 699)]
# the tail lamps (rear_face), their outer points snapped 2026-11-30 to the straight rear photo (plates/rear.png registered on
# the boot lid's lower shut gap, e46v3_photo.py; the points on the boot's shut line kept): mean 2.9 mm, p95 8.2 on the plate
KIDNEY = [(103, 236, 703), (95, 114, 709), (92, 52, 707), (84, 24, 697), (81, 13, 684), (67, 5, 602), (64, 12, 562), (68, 62, 541), (72, 122, 541), (77, 192, 545), (84, 245, 565), (91, 275, 626), (95, 281, 666), (98, 273, 686)]
XF = pl([(0, 12), (194, 13), (262, 16), (300, 26), (369, 40), (468, 93), (560, 128), (620, 151), (687, 200), (740, 255), (800, 345), (843, 418)])          # the bumper's face in plan
XT = pl([(0, 77), (120, 83), (240, 91), (300, 111), (360, 127), (480, 166), (600, 213), (660, 238), (720, 289), (780, 371), (843, 423)])        # the bumper's top line in plan
_TXC = pl([(600, 4400), (633, 4397), (660, 4393), (700, 4386), (790, 4369), (880, 4364), (935, 4368), (985, 4388)])          # the tail's centre profile
_TD = pl([(0, 0), (250, 7), (400, 20), (500, 37), (575, 50), (660, 80), (715, 140), (747, 190)])                                # how far the tail falls away from the centre in plan
def tp(y, z): return (_TXC(z) - _TD(abs(y)), y, z)
def B(k): return tp(*TL_BODY[k])          # a tail lamp's outline point on the tail (the panels round it share them)
def Ld(k): return tp(*TL_LID[k])
assert all(LEAD[r] == HL_OUT[k] for r, k in ((5, 6), (6, 7), (7, 9)))          # the wing's leading edge sits on the lamp's outline
ROUND = {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8, 'lens': (1.0, 0.6, 0.24)}

def facex(O):
    """the head lamp's face in plan: x as a function of y from its outline's upper points"""
    pts = sorted({q[1]: q[0] for q in O[:10]}.items()); return pl(pts)
def lens_grid(p, loop, din, crown, face=None, mat='lens', rings=None):
    """one smooth crowned lens (147 §5-2): rings of the edge loop scaled to its middle, kept on the lamp's curved face
    (face(y, z) -> x: the scaled point is moved by the face's bulge over its chord, exact on the edge), each lifted out
    of the face by crown * (1 - k^2): a smooth grid, closed by a small cap; no fan, no pyramid. rings: the scales (race: three,
    close: four; the crown's smooth normals carry the roundness between them)"""
    c = mid(loop); L = []; rings = rings or ROUND['lens']
    for k in rings:
        R = []
        for q in loop:
            b = Vector(c) + (Vector(q) - Vector(c)) * k
            if face: b.x += face(b.y, b.z) - (face(c[1], c[2]) + (face(q[1], q[2]) - face(c[1], c[2])) * k)
            R.append(tuple(b - din(b) * (crown * (1 - k * k))))
        L.append(R)
    K.bands(p, L, [mat] * (len(L) - 1), lambda m: tuple(-din(Vector(m))))
    p.face(L[-1], mat, tuple(-din(Vector(c))))

# ------------------------------------------------------------------------------------------------ small helpers
def box(p, x0, x1, y0, y1, z0, z1, mat, skip=()):
    """an axis box's faces looking out ('x0' .. 'z1' left out); on a mirrored part a face on y 0 disappears by itself"""
    F = {'x0': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)), 'x1': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
         'y0': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)), 'y1': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
         'z0': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)), 'z1': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))}
    for k, (q, h) in F.items():
        if k not in skip: p.face(q, mat, h)
def quad(p, a, b, c, d, mat, hint): p.face([a, b, c, d], mat, hint)
def ring3(c, u, w, ru, rw, n, turn=0.5):
    return [tuple(Vector(c) + Vector(u) * (ru * math.cos(2 * math.pi * (k + turn) / n)) + Vector(w) * (rw * math.sin(2 * math.pi * (k + turn) / n))) for k in range(n)]

# ================================================================================================ THE BASE CHASSIS
def chassis():
    """the body with every bolt-on part off: its skin where no part covers it, its fixed glass, and its structure"""
    body = Part('body'); ws = Part('ws'); rs = Part('rs'); qg = Part('qg')
    G = Grid(['br', 'sb', 'sa', 'st', 'dg', 'qf', 'q2', 'q3', 'qt', 'b2', 'gb', 'bl', 'dk', 'te'], [0, 3, 4, 5])
    I = lambda c: G.cols.index(c)
    def top(r, c):           # bands 0..2
        i = I(c)
        if i < I('sb'): return 'rubber'          # the cowl strip: the windscreen's frame band (seal material), one dark piece with the seal
        if i < I('st'): return 'ws'
        if i < I('q3'): return 'paint'
        if i < I('gb'): return 'rs'
        return 'paint'
    def put(mat_of, r0, r1, c0, c1):
        for r in range(r0, r1):
            A, Bq = G.line(r, c0, c1), G.line(r + 1, c0, c1); seg = []; i0 = I(c0)
            for a, b in zip(G.cols[i0:I(c1)], G.cols[i0 + 1:I(c1) + 1]): seg += [a] * (len(G.S[(a, b)]) - 1)
            for k in range(len(A) - 1):
                m = mat_of(r, seg[k])
                if not m: continue
                q = [A[k], A[k + 1], Bq[k + 1], Bq[k]]
                if m == 'ws': ws.face(q, 'glass')
                elif m == 'rs': rs.face(q, 'glass')
                elif m == 'qg': qg.face(q, 'glass')
                else: body.face(q, m)
    put(top, 0, 3, 'br', 'st'); put(top, 0, 3, 'q3', 'bl')
    for q, _, _ in G.cells(0, 3, 'st', 'q3', fine_top=False, fine_bot=True): body.face(q, 'paint')          # the roof: its profile's radius ~3.5 m, every other station (chord sag under 2 mm)
    put(lambda r, c: 'paint', 3, 4, 'br', 'bl')          # the screens' side strips and pillars; the A-pillar's foot beside the cowl body colour (FRL: no black piece there)
    put(lambda r, c: 'paint', 4, 5, 'sb', 'te')          # the A-pillar's crest, the roof rail, the C-pillar, the rear wing's deck edge
    put(lambda r, c: 'painted.seal' if I(c) < I('qf') else 'qg' if I(c) < I('qt') else 'paint', 5, 6, 'dg', 'te')          # the B-pillar's black face, the quarter glass
    put(lambda r, c: 'paint', 6, 7, 'dg', 'te')
    for q, _, _ in G.cells(7, 8, 'dg', 'q2') + G.cells(7, 8, 'b2', 'dk'): body.face(q, 'paint')          # under the shoulder crease the quarter is flat: every other station
    put(lambda r, c: 'paint', 7, 8, 'q2', 'b2')          # over the rear arch: every station (the arch's ring)
    for q, _, _ in G.cells(8, 13, 'dg', 'q2', fine_top=False): body.face(q, 'paint')
    # the A-pillar's foot between the bonnet's rear corner and the windscreen's base (band 4, br..sb): body
    put(lambda r, c: 'paint', 4, 5, 'br', 'sb')
    # ---- the fixed glass: each opening's faces a pane sunk in a seal. The seal's band is the window's frame on the screen
    # (docs/systems/147 선 규칙): 28-30 mm (the real rubber with the glass's black frit border) reads as a clean dark band of
    # about two pixels at phone size; at 14-18 it fell under a pixel and broke into dashes along the quarter glass's foot
    OFFC = lambda e: not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05)
    # the windscreen's frame as FRL's: one even dark band, deeper along its base (with the cowl strip in front of it the
    # base reads about twice the sides, as the black frit and the dash's shadow do in the game) and a little at the top
    # (widths measured on the FRL picture: its frame is about 2.5-3 % of the screen's width, ours at 30 mm was 1.2 %)
    def ws_seal(e):
        a, b = e.verts[0].co, e.verts[1].co
        if abs(b.y - a.y) < abs(b.x - a.x): return 46.0          # the sides (up the A-pillars, seen at a slant)
        return 66.0 if (a.x + b.x) / 2 < 1600 else 52.0          # the base (raked: it shows at about half), the header
    for src, seal, sm in ((ws, ws_seal, 'rubber'), (rs, 32, 'rubber'), (qg, 28, 'dark')):
        g, s = CB.glass_and_seal(list(src.bm.faces), seal=seal, recess=4, thick=0, glass='glass', seal_mat=sm, e_pred=OFFC); CB.join(body.bm, g); CB.join(body.bm, s); g.free(); s.free()
    st = Part('body_struct')
    tail_panel(body, st)
    lamp_shelf(body, st)
    structure(st)
    return body, st

def tail_panel(body, st):
    """the tail between the boot lid, the bumper's top and the quarters' rear corners, round the tail lamps' outlines
    (rear_face): the strip under the lid, the corner round the lamp's wrapped end; each tail lamp sits in a dark pocket
    (its bucket) whose rim follows the lamp's outline"""
    E = [TE[r] for r in range(9)]; T = tp; rear = (1, 0, 0.1)
    body.face([E[4], E[5], B(9), B(0)], 'paint', rear); body.face([E[5], E[6], B(8), B(9)], 'paint', (1, 0.5, 0.2)); body.face([E[6], E[7], B(8)], 'paint', (1, 0.8, 0.2))
    body.face([T(0, 633), T(430, 633), T(430, 659), T(0, 659)], 'paint', rear); body.face([T(430, 633), E[8], B(4), B(3), Ld(8), T(430, 659)], 'paint', rear)
    D8 = colpt('dk', 8); D7 = colpt('dk', 7); Dm = lambda z: lerp(D7, D8, (D7[2] - z) / (D7[2] - D8[2]))
    LE = [E[7], B(6), B(5), B(4)]; DE = [D7, Dm(TL_BODY[6][1]), Dm(TL_BODY[5][1]), Dm(TL_BODY[4][1])]
    body.face([Dm(TL_BODY[6][1])] + G_line(7, 'dk', 'te') + [LE[1]], 'paint')          # under the row's own stations (no T-junction)
    for k in range(1, 3): body.face([DE[k], LE[k], LE[k + 1], DE[k + 1]], 'paint')
    body.face([DE[3], LE[3], E[8], D8], 'paint')
    # the lamp buckets: a dark tray 40 mm behind each lamp's outline (what is seen with the lamp off)
    for O in (TL_BODY, TL_LID):
        R0 = [T(y, z) for y, z in O]; R1 = [(q[0] - 40, q[1] - (12 if q[1] > 600 else 0), q[2]) for q in K.inset(R0, 6.0)]; c = mid(R0)
        K.bands(st, [R0, R1], ['dark'], lambda m: tuple(Vector(c) - Vector(m))); st.face(R1, 'dark', (1, 0, 0))

def lamp_shelf(body, st):
    """the body-colour shelf under each head lamp down to the bumper's top line (front photo: the lamps sit on it), its
    outer end to the wing's foot; with the lamp off its bucket shows (a dark box behind the outline)"""
    O = HL_OUT; low = [O[k] for k in (10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 0)]; top = [(XT(q[1]), q[1], 541.0) for q in low]
    for a, b, c, d in zip(low, low[1:], top[1:], top): body.face([a, b, c, d], 'paint', (-1, 0.3, 0.1))
    body.face([O[9], O[10], top[0], LEAD8], 'paint', (-1, 0.5, 0.1))
    # the bucket: the outline taken 70 mm back into the car, a back wall
    din = lambda q: hl_din(q[1]); R1 = [tuple(Vector(q) + din(q) * 70) for q in K.inset(O, 4.0)]; c = mid(O)
    K.bands(st, [O, R1], ['dark'], lambda m: tuple(Vector(c) - Vector(m)))
    st.face(R1, 'dark', (-1, 0.2, 0))

def structure(body):
    """the chassis behind the parts (147 §4 C2..C6). Left half (the body is mirrored). Paint = body colour (pressed steel),
    dark = black plastic / shadowed boxes, painted.alu = the bumper beams, painted.core = the radiator's face"""
    b = body
    # ---- front: bumper beam on crash cans to the frame rails' ends (1:1 model's frame extents; section EST)
    box(b, 150, 195, 0, 540, 330, 430, 'painted.alu', skip=('z0',))                                 # the beam (aluminium), across the car
    box(b, 195, 300, 360, 470, 345, 420, 'painted.alu', skip=('x0', 'z0'))                  # the crash can
    box(b, 300, 1240, 360, 470, 300, 440, 'paint', skip=('x1', 'z0'))                        # the frame rail (to the firewall)
    box(b, 165, 195, 380, 440, 300, 330, 'dark', skip=('z0', 'x1'))                                       # the tow eye's boss under the beam
    # the radiator support (black plastic): posts, top bar under the bonnet's front, bottom bar, the lamps' inner walls
    box(b, 300, 340, 470, 560, 260, 660, 'painted.plastic', skip=('z0', 'z1'))                           # the post beside the radiator
    box(b, 280, 380, 0, 660, 640, 680, 'painted.plastic', skip=('z0',))                             # the top bar (latch)
    box(b, 300, 340, 0, 560, 230, 270, 'painted.plastic', skip=('z0',))                             # the bottom bar
    box(b, 340, 360, 0, 470, 270, 640, 'painted.core', skip=('x1', 'z0', 'z1'))                    # the radiator's core face (fins painted later)
    box(b, 360, 470, 0, 470, 270, 640, 'dark', skip=('x0', 'z0'))                            # behind it: the fan's shroud, dark
    # ---- the engine bay: a closed dark box (floor, walls); its sides are the inner fenders (body colour above the rail)
    b.face([(380, 0, 200), (1240, 0, 200), (1240, 640, 200), (380, 640, 200)], 'dark', (0, 0, 1))                    # the bay's floor (the undertray's top)
    b.face([(380, 640, 200), (1240, 640, 200), (1240, 640, 440), (380, 640, 440)], 'dark', (0, -1, 0))              # the inner fender's low wall (wheel side behind the liner)
    apron = [(380, 640, 440), (1240, 640, 440), (1240, 690, 850), (980, 680, 790), (760, 670, 760), (470, 650, 690)]           # the inner fender's upper wall (paint), up to the apron rail
    b.face(apron, 'paint', (0, -1, 0.3))
    box(b, 470, 1300, 630, 690, 680, 740, 'paint', skip=('z0',))                                    # the apron rail the wing bolts to (EST section)
    # the strut tower top: a raised dome on the inner fender over the front wheel (EST height)
    st = [(690, 560, 790), (830, 560, 790), (850, 640, 780), (850, 700, 700), (670, 700, 700), (670, 640, 780)]
    b.face(st, 'paint', (0, 0, 1)); b.face([(670, 640, 440), (850, 640, 440), (850, 640, 780), (670, 640, 780)], 'paint', (0, -1, 0))
    for a, c in zip(st, st[1:] + st[:1]): b.face([a, c, (c[0], min(c[1], 640.0), 600), (a[0], min(a[1], 640.0), 600)], 'paint', tuple(Vector(mid([a, c])) - Vector((760, 640, 600))))
    # the firewall (dark) from the bay floor to the cowl, the cowl's plenum box under the wipers
    b.face([(1240, 0, 200), (1240, 700, 200), (1240, 720, 880), (1240, 0, 940)], 'dark', (-1, 0, 0))
    box(b, 1215, 1300, 0, 640, 860, 900, 'dark', skip=('z1', 'y0', 'z0'))
    # the headlamp buckets' backs (the support's lamp walls) and the shelf's under side
    b.face([(400, 300, 560), (400, 700, 560), (400, 700, 690), (400, 300, 690)], 'painted.plastic', (-1, 0, 0))
    # the front wheel well: the liner's inner wall (beside the engine bay) and its top, dark
    xc, zc, r0 = RING_F; r = (r0 - LIP - 3) * 0.96
    arc = [(xc - r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    b.face([(x, 645, z) for x, z in arc] + [(arc[-1][0], 645, 200), (arc[0][0], 645, 200)], 'dark', (0, 1, 0))
    # ---- the doors' openings: the A-pillar's hinge post, the B-pillar's jamb, the sill's step, the scuff plate
    hp = [colpt('sb', r) for r in range(7, 14)]
    for a, c in zip(hp, hp[1:]): b.face([(a[0] - 4, a[1] - 3, a[2]), (c[0] - 4, c[1] - 3, c[2]), (c[0] - 4, 700, c[2]), (a[0] - 4, 700, a[2])], 'paint', (1, 0, 0))
    bp = [colpt('dg', r) for r in range(6, 14)]
    for a, c in zip(bp, bp[1:]): b.face([(a[0] + 4, a[1] - 3, a[2]), (c[0] + 4, c[1] - 3, c[2]), (c[0] + 4, 700, c[2]), (a[0] + 4, 700, a[2])], 'paint', (-1, 0, 0))
    s0, s1 = colpt('sb', 13), colpt('dg', 13)
    b.face([(s0[0], 830, 296), (s1[0], 830, 296), (s1[0], 690, 300), (s0[0], 690, 300)], 'painted.scuff', (0, 0, 1))          # the sill's top (the step)
    b.face([(s0[0], 695, 200), (s1[0], 695, 200), (s1[0], 695, 300), (s0[0], 695, 300)], 'dark', (0, -1, 0))          # the sill's inner wall from the cabin floor to the step (no view down past the carpet's edge to the rocker)
    # ---- the sill (rocker) under the skirt: body colour, its jamb step, down to the floor
    a6 = colpt('ab', 13)[0] + 10; q2 = colpt('q2', 13)[0] - 10
    b.face([(a6, 830, 296), (s0[0], 830, 296), (s0[0], 830, 165), (a6, 830, 165)], 'paint', (0, 1, 0)); b.face([(s1[0], 830, 296), (q2, 830, 296), (q2, 830, 165), (s1[0], 830, 165)], 'paint', (0, 1, 0))
    b.face([(s0[0], 830, 296), (s1[0], 830, 296), (s1[0], 830, 165), (s0[0], 830, 165)], 'paint', (0, 1, 0))
    b.face([(a6, 830, 165), (q2, 830, 165), (q2, 700, 165), (a6, 700, 165)], 'dark', (0, 0, -1))
    # ---- the underbody: one dark floor, nose to tail, between the sills (z 150..200)
    b.face([(300, 0, 170), (4300, 0, 170), (4300, 700, 170), (300, 700, 170)], 'dark', (0, 0, -1))
    # ---- the cabin box (dark) round the interior kit (e46_interior.py: floor 245): floor, firewall's cabin face, the
    # quarter's inner wall, the wall behind the rear seat, the deck under the parcel shelf; the headliner, the A-pillar's inside
    b.face([(1440, 0, 200), (3590, 0, 200), (3590, 780, 200), (1440, 780, 200)], 'dark', (0, 0, 1))
    b.face([(1440, 0, 200), (1440, 780, 200), (1440, 720, 900), (1440, 0, 950)], 'dark', (1, 0, 0))
    b.face([(3590, 0, 200), (3590, 760, 200), (3590, 660, 972), (3590, 0, 972)], 'dark', (-1, 0, 0)); b.face([(3590, 0, 972), (3590, 660, 972), (3900, 540, 1004), (3950, 0, 1008)], 'dark', (0, 0, 1))
    b.face([(2740, 780, 200), (3590, 760, 200), (3590, 660, 972), (2740, 740, 930)], 'dark', (0, -1, 0))
    # the deck's outer strip beside the parcel shelf: from the deck's edge down to the quarter's inside at the shoulder
    # crease (the inner skin's foot): no hole there past the shelf's end to the quarter's back (body colour) from the seat
    q7a, q7b = pt(7, 3590), pt(7, 3900)
    b.face([(3590, 660, 972), (3900, 540, 1004), (q7b[0], q7b[1] - 12, q7b[2]), (q7a[0], q7a[1] - 12, q7a[2])], 'dark', (0, -0.3, 1))
    # (the headliner, the roof rails' and the A-pillars' inner trim, the headers, the sail's inner panel and the belt's cap
    # are the interior kit's trim over the body: carlib/interior.py trim_parts on the curves cabin_trim() gives)
    # ---- the rear wheel's tub: from the arch liner's end in to y 300, its top flat at z 705 (the multilink's space clear)
    xc, zc, r0 = RING_R; r = (r0 - LIP - 3) * 0.96; y0, y1, ztop, zlow = 625.0, 300.0, 705.0, 200.0
    arc = [(xc - r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]; xl, xr = arc[0][0], arc[-1][0]
    b.face([(xl, y0, ztop), (xr, y0, ztop)] + [(x, y0, z) for x, z in reversed(arc)], 'dark', (0, 1, 0))
    prof = [(xl, zlow), (xl, ztop), (xr, ztop), (xr, zlow)]
    for (xa, za), (xb, zb) in zip(prof, prof[1:]): b.face([(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], 'dark', (xc - (xa + xb) / 2, 0, zc - (za + zb) / 2))
    b.face([(x, y1, z) for x, z in prof], 'dark', (0, 1, 0))
    # ---- the boot: its gutter under the lid's edge (paint, a channel), the tub (dark floor, walls), the rear panel's inside
    gl = G_line(4, 'bl', 'te')[:-1]          # the boot's shut line along the deck
    for a, c in zip(gl, gl[1:]):
        b.face([(a[0], a[1] - 4, a[2] - 2), (c[0], c[1] - 4, c[2] - 2), (c[0], c[1] - 4, c[2] - 34), (a[0], a[1] - 4, a[2] - 34)], 'paint', (0, 1, 0))
        b.face([(a[0], a[1] - 4, a[2] - 34), (c[0], c[1] - 4, c[2] - 34), (c[0], c[1] - 30, c[2] - 34), (a[0], a[1] - 30, a[2] - 34)], 'paint', (0, 0, 1))
    b.face([(3900, 0, 480), (4270, 0, 480), (4270, 520, 480), (3900, 560, 480)], 'painted.carpet', (0, 0, 1))         # the boot floor (EST height)
    b.face([(3900, 560, 480), (4270, 520, 480), (4250, 520, 950), (3900, 560, 980)], 'painted.carpet', (0, -1, 0))
    b.face([(4270, 0, 480), (4270, 520, 480), (4270, 520, 650), (4270, 0, 650)], 'paint', (-1, 0, 0))               # the rear panel's inside
    b.face([(3900, 0, 480), (3900, 560, 480), (3900, 560, 980), (3900, 0, 1004)], 'painted.carpet', (1, 0, 0))     # the boot's front wall (behind the rear seat's back)
    # ---- rear: the beam (1:1 model frame: x 4300..4424, z 470..567) on the rails, the rear panel down to the floor
    box(b, 4320, 4375, 0, 480, 470, 560, 'painted.alu', skip=('z0',))
    box(b, 4180, 4320, 380, 470, 300, 430, 'paint', skip=('x0', 'z0', 'z1'))           # the rear frame rail's end (EST section; ahead of x 4180 it is boxed in under the boot floor, never seen)
    TL = [tp(0, 633), tp(430, 633)]
    b.face([TL[0], TL[1], (4280, 430, 625), (4300, 0, 625)], 'paint', (0, 0, 1))                                      # the ledge under the bumper's top line
    b.face([(4300, 0, 625), (4280, 430, 625), (4280, 430, 300), (4300, 0, 300)], 'paint', (1, 0, 0))                # the rear panel (seen with the bumper off)
    b.face([(4280, 430, 625), (4230, 700, 625), (4230, 700, 300), (4280, 430, 300)], 'paint', (1, 0.5, 0))
    b.face([(4300, 0, 300), (4280, 430, 300), (4230, 700, 300), (3900, 700, 300), (3900, 0, 300)], 'dark', (0, 0, -1))
    # the quarter's lower rear corner behind the bumper's side (the arch's back to the panel): body colour
    b.face([(3725, 860, 605), (4280, 712, 620), (4230, 700, 300), (3880, 820, 300)], 'paint', (0.2, 1, 0))
    # ---- the front corner behind the bumper's side: the wing's foot to the arch (dark splash shield)
    b.face([(380, 700, 530), (440, 760, 530), (440, 760, 200), (380, 700, 200)], 'dark', (-0.3, 1, 0))
_G = {}
def G_line(r, c0, c1):
    if 'g' not in _G: _G['g'] = Grid(['br', 'sb', 'sa', 'st', 'dg', 'qf', 'q2', 'q3', 'qt', 'b2', 'gb', 'bl', 'dk', 'te'], [0, 3, 4, 5])
    return _G['g'].line(r, c0, c1)

# ================================================================================================ THE PARTS
def fender():
    """the front wing (left): bands 4..7 from its leading edge round the lamp to the door, over the arch; bands 8..12 behind the arch"""
    p = Part('fender_L', mirror=False); G = Grid(['lead', 'af', 'ab', 'br', 'sb'], [4, 7, 8], step=180)
    G.fill(p, 4, 5, 'lead', 'br', 'paint'); G.fill(p, 5, 8, 'lead', 'sb', 'paint'); G.fill(p, 8, 13, 'ab', 'sb', 'paint')
    p.face([LEAD[4], HL_OUT[5], HL_OUT[6]], 'paint', (-1, 0.3, 0.6))          # the wing's tip over the lamp's top corner
    return p
def door():
    """the door (left): the outer skin from the belt to the sill, the frameless glass above it (its front corner the mirror's
    dark sail), the inner skin and edges (the door card comes from the interior kit, on the same hinge)"""
    p = Part('door_L', mirror=False, hinge='doorL'); G = Grid(['sb', 'sa', 'st', 'dg'], [5, 6, 7, 13])
    G.fill(p, 5, 6, 'sb', 'dg', lambda r, c: 'painted.seal' if c == 'sb' else 'glass')
    G.fill(p, 6, 7, 'sb', 'dg', 'paint')
    for q, _, _ in G.cells(7, 13, 'sb', 'dg'): p.face(q, 'paint')          # under the shoulder crease the door is flat: every other station
    out = G.line(6) + [colpt('dg', r) for r in range(7, 14)] + G.coarse_line(13)[-2::-1] + [colpt('sb', r) for r in range(12, 6, -1)]
    inner(p, out, (0, -110, 0), (0, -16, 0))
    return p
def skirt():
    p = Part('skirt_L', mirror=False); G = Grid(['ab', 'br', 'sb', 'sa', 'st', 'dg', 'qf', 'q2'], [13], step=260)
    G.fill(p, 13, 15, 'ab', 'q2', lambda r, c: 'paint' if r == 13 else 'painted.plastic'); return p

def inner(part, loop, off, rim0, front=None):
    """a panel's inner skin (dark): the loop's ring moved by rim0 (its edge face) and by off (the inner panel)"""
    O_ = lambda q: front[1] if front and q[0] < front[0] else off; R_ = lambda q: front[2] if front and q[0] < front[0] else rim0
    a = [tuple(q[k] + R_(q)[k] for k in range(3)) for q in loop]; bb = [tuple(q[k] + O_(q)[k] for k in range(3)) for q in loop]; c = mid(loop)
    bb = [tuple((q[k] + (c[k] + off[k] - q[k]) * 0.04) if not (k == 1 and abs(q[1]) < 0.01) else 0.0 for k in range(3)) for q in bb]
    part.face(bb, 'dark', tuple(off))
    for k in range(len(loop)):
        q = [a[k], a[(k + 1) % len(a)], bb[(k + 1) % len(a)], bb[k]]; m = mid(q)
        if abs(q[0][1]) < 0.01 and abs(q[1][1]) < 0.01: continue
        part.face(q, 'dark', tuple(m[i] - c[i] - off[i] * 0.5 for i in range(3)))

# ---- the bonnet (with the nose round the kidneys: on this car the kidneys and the nose panel lift with it)
ZC = pl([(93, 712), (135, 738), (300, 800), (500, 852), (754, 901), (1000, 940), (1215, 972), (1240, 975)])
_B4 = pl([(93, 305), (250, 430), (380, 522), (560, 649), (740, 789), (890, 912), (1040, 1030), (1240, 1440)])
# the bonnet's rear edge (photos: it runs up to the windscreen's base, only the seal and a thin dark cowl line between):
# the cowl's front line in plan, ~20 mm ahead of the windscreen's base on rows 0..3 (sb), ~30 mm at the A-pillar's foot;
# the chassis's 'br' column is the same line (2026-11-30: a wide black cowl strip and a black wedge at the A-pillar's foot
# showed between the old bonnet edge at x 1215 and the glass)
BON_REAR = 1240.0
COWL = pl([(0, 1240), (220, 1252), (465, 1298), (655, 1412), (715, 1440)])
def bon_col(x0):
    """the bonnet's section at x0 (on the centre line): centre, the power dome's edge and foot, a line midway, the shut line (row 4 at _B4(x0))"""
    s = pt(4, _B4(x0)) if x0 > 93 else LEAD[4]; h = pl([(93, 0), (300, 9), (754, 16), (1240, 18)])(x0); yd = pl([(93, 205), (600, 250), (1240, 335)])(x0); z0 = ZC(x0)
    X = (lambda y: COWL(y)) if x0 >= BON_REAR else (lambda y: x0 + (s[0] - x0) * (y / s[1]) ** 2.2)
    yf = yd + 48; ym = (yf + s[1]) / 2; zf = z0 - h - (2 if x0 > 93 else 0)
    if x0 <= 93: return [(93, 0, 712), (97, 205, 712), (104, 290, 706), (190, 463, 705), s]
    if x0 >= BON_REAR:          # the rear edge tucked 3 mm under the cowl strip's front edge all across (the dome fades out over the last
        # station): from any angle the windscreen's frame band shows its full, even depth above the bonnet's line (2026-11-30:
        # the crowned edge stood 8 mm over the cowl in the middle and 15 mm under it at the corners: a black wedge each side)
        # its last point on the windscreen's corner (row 3), so the edge from there to the shut line's end (row 4) runs on
        # the A-pillar foot's own front edge, no step for a dark sliver under the frame's corner
        return [(X(y), y, cowl_z(y) - 3) for y in (0.0, yd, yf, colpt('br', 3)[1] - 2)] + [s]
    return [(x0, 0.0, z0), (X(yd), yd, z0 - 1), (X(yf), yf, zf), (X(ym), ym, (zf + s[2]) / 2 + 13), s]
def cowl_z(y):
    """the body's height at the cowl strip's front edge (the 'br' line, rows 0..3) at half-width y"""
    P = [colpt('br', r) for r in range(4)]
    for a, b in zip(P, P[1:]):
        if y <= b[1]: return a[2] + (b[2] - a[2]) * max(0.0, (y - a[1]) / (b[1] - a[1]))
    return P[-1][2]
def bonnet():
    """its own grid (147 §5-5: one smooth group, no creases): across it the centre line, the power dome's edge and foot, a line
    midway, the shut line (row 4); its stations its own. Its leading edge runs over the kidneys and the lamps"""
    p = Part('bonnet', hinge='bonnet'); xs = [93, 170, 250, 330, 420, 540, 660, 780, 900, 1020, 1130, BON_REAR]; BG = [bon_col(x0) for x0 in xs]          # dense where the nose curves down, ~120 mm over the flat crown
    p.grid(BG, 'paint', (0, 0, 1))
    KO = KIDNEY; HO = HL_OUT
    # the nose: body colour round the kidney's outline, down to the bumper's top line (front photo); its faces near-flat
    p.face([BG[0][2], HO[2], HO[1], KO[12]], 'paint', (-1, 0.3, 0.1)); p.face([BG[0][1], BG[0][2], KO[12], KO[13], KO[0]], 'paint', (-1, 0.2, 0.2))
    p.face([KO[12], HO[1], HO[0], (XT(HO[0][1]), HO[0][1], 541.0), (90, 262, 548), KO[10], KO[11]], 'paint', (-1, 0.2, 0))
    p.face([BG[0][0], BG[0][1], KO[0], KO[1], (92, 0, 708)], 'paint', (-1, 0, 0.3)); p.face([BG[0][2], BG[0][3], HO[3], HO[2]], 'paint', (-1, 0, 0.5)); p.face([BG[0][3], BG[0][4], HO[5], HO[4], HO[3]], 'paint', (-1, 0, 0.5))
    p.face([KO[1], KO[2], (KO[2][0], 0.0, KO[2][2]), (92, 0, 708)], 'paint', (-1, 0, 0.2))
    for k in range(2, 6): a, c = KO[k], KO[k + 1]; p.face([a, c, (c[0], 0.0, c[2]), (a[0], 0.0, a[2])], 'paint', (-1, 0, 0))
    L = [KO[6], KO[7], KO[8], KO[9], KO[10], (90.0, 262.0, 548.0), (XT(HO[0][1]), HO[0][1], 541.0)]; Bq = [(XT(q[1]), q[1], 541.0) for q in L]
    p.face([(KO[6][0], 0.0, KO[6][2]), KO[6], Bq[0], (XT(0.0), 0.0, 541.0)], 'paint', (-1, 0, 1))
    for i in range(len(L) - 1): p.face([L[i], L[i + 1], Bq[i + 1], Bq[i]], 'paint', (-1, 0, 1))
    # the inner skin: a dark frame 34 mm under, sloping back at the leading edge
    bl_ = [g[0] for g in BG] + [BG[-1][k] for k in (1, 2, 3, 4)] + [g[4] for g in BG[-2::-1]] + [BG[0][k] for k in (3, 2, 1)]
    inner(p, bl_, (0, 0, -34), (0, 0, -14), (400, (60, 0, -16), (10, 0, -6)))
    return p

def grille():
    """the kidneys (147 §5-3): each a surround (painted silver) standing proud, the opening sunk 35 mm, a dark wall, a floor
    for the slats' picture (flat dark at the block stage); they lift with the bonnet"""
    p = Part('grille', hinge='bonnet'); O = KIDNEY
    I = [tuple(q) for q in K.inset(O, 18.0)]; ys = [q[1] for q in O]; yc = (min(ys) + max(ys)) / 2; I = [(q[0], yc + (q[1] - yc) * 0.96, q[2]) for q in I]
    base = [(q[0] + 7, q[1], q[2]) for q in K.inset(O, 1.5)]; O2 = [(q[0] - 4, q[1], q[2]) for q in K.inset(O, 1.5)]; I2 = [(q[0] - 2, q[1], q[2]) for q in I]; F = [(q[0] + 36, q[1], q[2]) for q in K.inset(I, 2.0)]; C = mid(O)
    K.bands(p, [base, O2], ['painted.silver'], lambda m: tuple(Vector(m) - Vector(C))); K.bands(p, [O2, I2], ['painted.silver'], lambda m: (-1, 0, 0)); K.bands(p, [I2, F], ['dark'], lambda m: tuple(Vector(C) - Vector(m)))
    p.face(F, 'painted.slats', (-1, 0, 0))
    return p

def head_lamp():
    """the head lamp assembly (147 §5-2, left): the case's mouth 1.5 mm inside the outline, a dark bezel 6 mm, the case wall
    HL_PLATE back to a back plate, two shallow bowls (a cone to a flat floor: the beams; centres y 431 / 580), the corner lamp's
    section a pale flat back; one separate smooth lens over all of it, crowned 9 mm, its edge on the face"""
    from mathutils.geometry import tessellate_polygon
    p = Part('headlamp_L', mirror=False); n = ROUND['lamp']; O = HL_OUT; din = lambda q: hl_din(q[1]); C = mid(O)
    back = lambda q, d: tuple(Vector(q) + din(q) * d)
    M0 = [back(q, 1.0) for q in K.inset(O, 1.5)]; R1 = [back(q, HL_PLATE) for q in K.inset(O, 9.0)]
    K.bands(p, [M0, R1], ['painted.bezel'], lambda m: tuple(Vector(C) - Vector(m)))          # the bezel and the case wall in one band: from the front it reads as the photo's black rim (~7 mm)
    plane_x = pl([(q[1], q[0]) for q in sorted([R1[k] for k in (0, 2, 3, 4, 5, 6, 9)], key=lambda q: q[1])])
    holes = []
    for bi, (yc, zc, r, deep) in enumerate(HL_BOWLS):          # inner: the high beam's reflector (a bright floor); outer: the projector (147 §8-2: a darker lens blob, still a step over black)
        c = (plane_x(yc), yc, zc); d = din(c); u = Vector((-d.y, d.x, 0)).normalized()
        h = [tuple(Vector(c) + u * (-r * math.cos(a)) + Vector((0, 0, r * math.sin(a)))) for a in [2 * math.pi * (k + 0.5) / n for k in range(n)]]
        fl = [tuple(Vector(c) + u * (-r * 0.66 * math.cos(a)) + Vector((0, 0, r * 0.66 * math.sin(a))) + d * (deep - HL_PLATE)) for a in [2 * math.pi * (k + 0.5) / n for k in range(n)]]
        holes.append(h); K.bands(p, [h, fl], ['painted.bowlwall'], lambda m, c=c, d=d: tuple(Vector(c) - Vector(m) - d * 15)); p.face(fl, 'painted.' + ('bowl', 'proj')[bi], tuple(-d))
    main = K.clip(R1, 1, None, HL_SPLIT); corner = K.clip(R1, 1, HL_SPLIT, None); v3 = main + holes[0] + holes[1]; flat = lambda L: [Vector((q[1], q[2], 0)) for q in L]
    for t in tessellate_polygon([flat(main), flat(holes[0]), flat(holes[1])]): p.face([v3[i] for i in t], 'painted.hlcase', (-1, 0.2, 0))
    ci = [tuple(q) for q in K.inset(corner, 16.0)]          # the corner lamp: a clear rim round a soft amber blob (the indicator's reflector behind clear glass)
    K.bands(p, [corner, ci], ['painted.corner'], lambda m: (-0.7, 0.7, 0)); p.face(ci, 'painted.amber', (-0.7, 0.7, 0))
    E = [back(q, 2.0) for q in K.inset(O, 3.0)]; fx = facex(O)
    lens_grid(p, E, din, 9.0, lambda y, z: fx(y))
    return p

def tail_lamp(name, outline, bands_, hinge=None):
    """a tail lamp (147 §5-2): a dark tray 28 mm deep behind the outline (mouth 1.5 mm in, a dark bezel), flat colour band
    plates 3 mm behind the glass (clear above, red below: the rear photo), one nearly flat lens crowned 5 mm"""
    p = Part(name, mirror=False, hinge=hinge); O = [tp(y, z) for y, z in outline]; C = mid(O)
    def dn(q): t = min(max((q[1] - 600) / 150.0, 0), 1); return Vector((-1, -0.25 - 0.9 * t, 0)).normalized()
    bk = lambda L, d: [tuple(Vector(q) + dn(q) * d) for q in L]
    M0 = bk(K.inset(O, 1.5), 1); R1 = bk(K.inset(O, 7.0), 28)
    K.bands(p, [M0, R1], ['dark'], lambda m: tuple(Vector(C) - Vector(m))); p.face(R1, 'dark', (1, 0.3, 0))          # the bezel and the tray's wall in one band
    plate = bk(K.inset(O, 6.0), 4)
    for z0, z1, sw in bands_:
        q = K.clip(plate, 2, z0 + 1.5 if z0 else None, z1 - 1.5 if z1 else None)
        if len(q) >= 3: p.face(q, 'painted.' + sw, (1, 0.3, 0))
    E = bk(K.inset(O, 3.0), 1.0)
    lens_grid(p, E, dn, 5.0, lambda y, z: tp(y, z)[0])
    return p
TL_BODY_BANDS = [(None, 815, 'red'), (815, None, 'clear')]
TL_LID_BANDS = [(None, 768, 'red'), (768, 807, 'clear'), (807, None, 'red')]

def boot():
    """the boot lid: its own grid over the deck (rows 0..3 from the shut line back), its rear face down to z 659 with the
    plate recess and the lid lamps' openings (rear_face), its inner skin"""
    p = Part('boot', hinge='boot'); G = Grid(['bl', 'dk', 'te'], [0, 3], step=190); G.fill(p, 0, 4, 'bl', 'te', 'paint')
    E = [TE[r] for r in range(9)]; T = tp; rear = (1, 0, 0.1)
    edge = pl([(659, 430), (695, 462), (830, 523), (860, 535), (968, 574)])
    p.face([T(0, 862), T(288, 862), E[1], E[0]], 'paint', rear); p.face([T(288, 862), T(351, 862), E[2], E[1]], 'paint', rear); p.face([T(351, 862), T(edge(862), 862), E[4], E[3], E[2]], 'paint', rear)
    p.face([T(288, 830), T(351, 830), T(351, 862), T(288, 862)], 'paint', rear); p.face([T(351, 830), Ld(1), Ld(0), T(edge(862), 862), T(351, 862)], 'paint', rear)
    p.face([T(288, 695), Ld(6), Ld(5), Ld(4), Ld(3), Ld(2), Ld(1), T(351, 830), T(288, 830)], 'paint', rear)
    p.face([T(0, 659), T(430, 659), Ld(8), Ld(7), Ld(6), T(288, 695), T(0, 695)], 'paint', rear)
    p.pocket([[T(0, 695), T(0, 862)], [T(288, 695), T(288, 862)]], 0, 1, 0, 1, [(14, 0.03, 'paint')], (-1, 0, 0), 'paint', rear)          # the plate recess (half width 288, z 690..850)
    tl = G.line(0) + [colpt('te', r) for r in (1, 2, 3, 4)] + G.line(4)[-2::-1] + [colpt('bl', r) for r in (3, 2, 1)]
    inner(p, tl, (0, 0, -34), (0, 0, -14))
    return p

def fillet(poly, radii, step=60.0, arc=(3, 5)):
    """a closed (y, z) polygon with each corner k rounded by radii[k] (0: kept sharp): straight runs split every `step` mm,
    each arc by its own count (arc[0] under 30 mm radius, else arc[1]) -> points in order"""
    n = len(poly); out = []; P = [Vector((q[0], q[1])) for q in poly]
    T = []
    for k in range(n):
        a, b, c = P[k - 1], P[k], P[(k + 1) % n]; r = radii[k]
        if r <= 0: T.append((b, b, None)); continue
        u, v = (a - b).normalized(), (c - b).normalized(); half = u.angle(v) / 2; t = r / math.tan(half); ctr = b + (u + v).normalized() * (r / math.sin(half))
        T.append((b + u * t, b + v * t, ctr))
    for k in range(n):
        s0, s1, ctr = T[k]
        if ctr is None: out.append(s0)
        else:
            a0 = math.atan2(*(s0 - ctr).yx); a1 = math.atan2(*(s1 - ctr).yx); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi; m = arc[0] if radii[k] < 30 else arc[1]
            out += [ctr + Vector((math.cos(a0 + da * i / m), math.sin(a0 + da * i / m))) * radii[k] for i in range(m + 1)]
        e0 = T[k][1]; e1 = T[(k + 1) % n][0]; L = (e1 - e0).length; m = max(1, round(L / step))
        out += [e0 + (e1 - e0) * i / m for i in range(1, m)]
    q = []
    for v in out:
        if not q or (v - q[-1]).length > 2.0: q.append(v)
    if (q[0] - q[-1]).length <= 2.0: q.pop()
    return [(v.x, v.y) for v in q]

def round_hole(p, G, i0, i1, j0, j1, outline, xs, steps, floor, d, extras):
    """147 §5 common: a hole with a ROUND outline in a grid. The block of cells [i0, i1) x [j0, j1) is left out; its border
    loop and the round outline (inside it by >= 6 mm) are paired square to the outline: each loop gets a point
    where the other has one (border points on the grid's straight edges, outline points on the surface xs(y, z)), and the band
    between them is quads. The cells outside the block take the border's new points on their shared edges (extras: an n-gon,
    no T-junction). Then the walls (steps: depth, inset fraction, material) along d and the floor. A block on the centre line
    is a half hole (its loops run into their mirror image)."""
    ring_ = [(i, j0) for i in range(i0, i1)] + [(i1, j) for j in range(j0, j1)] + [(i, j1) for i in range(i1, i0, -1)] + [(i0, j) for j in range(j1, j0, -1)]
    Bp = [Vector(G[i][j]) for i, j in ring_]; half = i0 == 0 and abs(G[0][j0][1]) < 0.01
    O = [Vector((xs(y, z), y, z)) for y, z in outline]; cy = sum(v.y for v in O) / len(O); cz = sum(v.z for v in O) / len(O)
    # pairing (147 §5 common, no slivers): each outline point looks straight out of the outline (its normal in y, z) to the
    # border, which takes a point there; each border corner takes the outline's nearest point. Pairs in order round the
    # border; on the centre line of a half hole the pairs go by height
    n = len(O); Y = lambda v: Vector((v.y, v.z)); nb = len(Bp)
    def hit(o, dv):
        best = None
        for k in range(nb):
            a_, b_ = Y(Bp[k]), Y(Bp[(k + 1) % nb]); e = b_ - a_; den = dv.x * (-e.y) - dv.y * (-e.x)
            if abs(den) < 1e-9: continue
            w = a_ - o; t = (w.x * (-e.y) - w.y * (-e.x)) / den; u = (dv.x * w.y - dv.y * w.x) / den
            if t > 0 and -1e-6 <= u <= 1 + 1e-6 and (best is None or t < best[0]): best = (t, k, min(max(u, 0.0), 1.0))
        return best
    pairs = []
    for i in range(n):
        o = O[i]
        if half and abs(o.y) < 0.01:
            zs = [(abs(Bp[k].z - o.z), k) for k in range(nb) if abs(Bp[k].y) < 0.01]; k = min(zs)[1]
            if abs(Bp[k].z - o.z) < 1.0: pairs.append((k + 0.0, Bp[k].copy(), o.copy(), None)); continue
            # between two centre border points: a point on the centre line at the outline point's height
            for k2 in range(nb):
                a_, b_ = Bp[k2], Bp[(k2 + 1) % nb]
                if abs(a_.y) < 0.01 and abs(b_.y) < 0.01 and min(a_.z, b_.z) < o.z < max(a_.z, b_.z):
                    u = (o.z - a_.z) / (b_.z - a_.z); pairs.append((k2 + u, a_.lerp(b_, u), o.copy(), (k2, u))); break
            continue
        tg = Y(O[(i + 1) % n]) - Y(O[i - 1]); nv = Vector((tg.y, -tg.x)).normalized()
        if nv.dot(Y(o) - Vector((cy, cz))) < 0: nv = -nv
        h = hit(Y(o), nv)
        if h is None: continue
        t, k, u = h; L_ = (Bp[(k + 1) % nb] - Bp[k]).length
        if u * L_ < 14.0: u = 0.0          # within 14 mm of a border corner: the corner itself (no sliver beside it)
        elif (1 - u) * L_ < 14.0: u = 1.0
        pairs.append((k + u, Bp[k].lerp(Bp[(k + 1) % nb], u), o.copy(), (k, u)))
    have = [pp[0] % nb for pp in pairs]
    for k in range(nb):
        if any(abs(k - h_) < 1e-4 or abs(k - h_ + nb) < 1e-4 for h_ in have): continue
        b_ = Bp[k]; j = min(range(n), key=lambda i: (Y(O[i]) - Y(b_)).length)
        if half and abs(b_.y) < 0.01: j = min([i for i in range(n) if abs(O[i].y) < 0.01] or [j], key=lambda i: abs(O[i].z - b_.z))
        pairs.append((float(k), b_.copy(), O[j].copy(), None))
    pairs.sort(key=lambda pp: pp[0])
    BB, OO = [], []
    for key, b_, o_, ins in pairs:
        if ins is not None and ins[1] > 1e-4 and ins[1] < 1 - 1e-4: extras.setdefault((ring_[ins[0]], ring_[(ins[0] + 1) % nb]), []).append((ins[1], tuple(b_)))
        elif ins is not None:          # landed on a corner: use the corner itself
            kk = ins[0] if ins[1] <= 1e-4 else (ins[0] + 1) % nb; b_ = Bp[kk].copy()
        if half and abs(b_.y) < 0.01: o_.y = 0.0
        if BB and (b_ - BB[-1]).length < 0.5 and (o_ - OO[-1]).length < 0.5: continue
        BB.append(b_); OO.append(o_)
    hint = lambda q: tuple(-x for x in d)
    def band(L0, L1, mat, h):
        for k in range(len(L0)):
            q = [L0[k], L0[(k + 1) % len(L0)], L1[(k + 1) % len(L0)], L1[k]]
            if half and abs(q[0].y) < 0.01 and abs(q[1].y) < 0.01: continue
            p.face([tuple(v) for v in q], mat, h(q))
    band(BB, OO, 'paint', lambda q: tuple(-x for x in d))
    c = Vector((sum(v.x for v in OO) / len(OO), cy, cz)); H = OO
    for depth, inset, wall in steps:
        N = [Vector((v.x + d[0] * depth + (c.x - v.x) * inset, 0.0 if half and abs(v.y) < 0.01 else v.y + d[1] * depth + (cy - v.y) * inset, v.z + (cz - v.z) * inset)) for v in H]
        band(H, N, wall, lambda q: tuple(c - (q[0] + q[1]) / 2)); H = N
    p.face([tuple(v) for v in H], floor, hint(None))

FB_Z0 = [540, 512, 405, 350, 298, 250, 215, 182]; FB_SET0 = [0, 0, 0, 4, 10, 30, 46, 82]
_SET = pl(list(zip(FB_Z0[::-1], FB_SET0[::-1])))          # the bumper's face set back with height (the 1:1 model's rows): its profile
def fb_x(y, z): return XF(y) + _SET(z) * (1 - (y / 843.0) ** 3)
# the openings (front_bumper_openings.centre_intake, side_opening_L; photo_front_base_yellow): the centre intake a trapezoid,
# flat top z 401 to y 349, its sides falling in to y 276 at the bottom z 249, the top corners rounded 18 mm, the bottom 55;
# the side opening's top z 401..393 from y 468 to 687, its inner end leaning in to y 425 at z 300, its outer end round about
# the fog lamp (rounded 40 / 28 mm)
INTAKE = fillet([(0.0, 401.0), (349.0, 401.0), (276.0, 249.0), (0.0, 249.0)], [0, 18, 55, 0], step=120.0, arc=(2, 4))
SIDE_OP = fillet([(470.0, 396.0), (650.0, 401.0), (690.0, 362.0), (680.0, 300.0), (425.0, 300.0)], [16, 30, 26, 22, 18], step=120.0, arc=(2, 3))

def front_bumper():
    """the stock M3 front bumper (front_face: top line, centre trapezoid intake, side openings with the fog lamp and the duct
    insert, the lip): its own grid (stations y, rows z), the end column on the arch's front; the openings are round outlines
    banded into the grid (round_hole), not grid rectangles"""
    p = Part('bumperF'); FB_Z = [540, 512, 418, 350, 284, 232, 210, 182]
    FB_Y = [[0] * 8, [262, 262, 262, 262, 252, 215, 215, 215], [338, 338, 362, 338, 312, 292, 247, 247], [470, 470, 452, 428, 410, 400, 400, 400], [575, 575, 575, 575, 575, 560, 560, 560],
            [690, 690, 702, 704, 700, 650, 650, 650], [740] * 8, [790] * 8, [815] * 8]
    G = []
    for ys in FB_Y:
        col = []
        for m, z in enumerate(FB_Z):
            y = ys[m]; x = XT(y) if m == 0 else fb_x(y, z); col.append((x, y, 541.0 if m == 0 and y < 300 else float(z)))
        G.append(col)
    end = []
    for m, z in enumerate(FB_Z): q = ring_at_z(RING_F, z, False); end.append((q[0], q[1] - (0 if m < 6 else (10, 40)[m - 6]), q[2]))
    G.append(end); _RAW['bumperF'] = G
    blocks = [(0, 2, 2, 5), (3, 5, 2, 4)]
    inb = lambda i, j: any(a <= i < b and c <= j < d for a, b, c, d in blocks)
    extras = {}
    round_hole(p, G, 0, 2, 2, 5, INTAKE, fb_x, [(60, 0.06, 'dark')], 'painted.mesh', (1, 0, 0), extras)
    dS = Vector((1, -0.3, 0)).normalized()
    round_hole(p, G, 3, 5, 2, 4, SIDE_OP, fb_x, [(55, 0.07, 'dark')], 'painted.duct', tuple(dS), extras)
    # the cells round the openings take the border's new points (n-gons); the rest is the plain grid
    cell_e = {}
    for (a, b), pts in extras.items():
        (ia, ja), (ib, jb) = a, b
        if ja == jb:          # a row edge: the cell above (top border) or below (bottom border) of the block
            i = min(ia, ib); cells = [(i, ja - 1), (i, ja)]
        else:
            j = min(ja, jb); cells = [(ia - 1, j), (ia, j)]
        for c in cells:
            if 0 <= c[0] < len(G) - 1 and 0 <= c[1] < len(G[0]) - 1 and not inb(*c): cell_e.setdefault(c, {})[(a, b)] = pts
    hint = lambda i, j: tuple(x - q for x, q in zip(G[i][j], (700, G[i][j][1] * 0.45, 400)))
    p.grid(G, 'paint', hint, skip=lambda i, j: inb(i, j) or (i, j) in cell_e)
    for (i, j), E in cell_e.items():          # a fan from the cell's middle (on the bumper's face): no sliver from points in a line
        cor = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; loop = []
        for k in range(4):
            a, b = cor[k], cor[(k + 1) % 4]; loop.append(G[a[0]][a[1]])
            if (a, b) in E: loop += [q for t, q in sorted(E[(a, b)])]
            elif (b, a) in E: loop += [q for t, q in sorted(E[(b, a)], reverse=True)]
        if len(E) == 1:          # one edge with new points: fanned from the cell's far corners (split_cell)
            (a, b), = E.keys(); k0 = cor.index(a) if a in cor else 0; ka = cor.index(a); kb = cor.index(b)
            k = ka if (kb - ka) % 4 == 1 else kb; c4 = [G[q[0]][q[1]] for q in cor[k:] + cor[:k]]; e_ = sorted(E[(a, b)]) if k == ka else sorted(E[(a, b)], reverse=True)
            for q in split_cell([c4[0]] + [q for t, q in e_] + [c4[1]], [c4[2], c4[3]]): p.face(q, 'paint', hint(i, j))
            continue
        cy_ = sum(q[1] for q in loop) / len(loop); cz_ = sum(q[2] for q in loop) / len(loop); m_ = (fb_x(cy_, cz_), cy_, cz_)
        for k in range(len(loop)): p.face([loop[k], loop[(k + 1) % len(loop)], m_], 'paint', hint(i, j))
    # the fog lamp (fog_lens: centre y 625 z 347, 102 x 82, front x 161): a dark rim, a bright bowl, a crowned lens
    n = ROUND['fog']; d = Vector((1, -0.6, 0)).normalized(); c = Vector((170, 628, 349)); u = Vector((-d.y, d.x, 0)); w = Vector((0, 0, 1))
    R = lambda ry, rz, off: [tuple(c + u * (ry * math.cos(a)) + w * (rz * math.sin(a)) + d * off) for a in [-2 * math.pi * k / n for k in range(n)]]
    r0, r1, r2 = R(52, 42, 0), R(48, 38, 4), R(30, 24, 26)
    K.bands(p, [r0, r1], ['dark'], lambda m: tuple(-d)); K.bands(p, [r1, r2], ['painted.bowlwall'], lambda m: tuple(c - Vector(m) - d * 30)); p.face(r2, 'painted.bowl', tuple(-d))
    lens_grid(p, R(47, 37, 2), lambda q: d, 4.0, None, 'lens', (1.0, 0.6, 0.25))
    return p

RB_OUT = [(0, 4468), (40, 4468), (200, 4463), (390, 4451), (540, 4426), (680, 4383), (738, 4340), (772, 4270), (806, 4100), (840, 3960), (866, 3840)]
RB_ROWS = [(633, 71), (604, 6), (585, 0), (548, 13), (470, 19), (392, 19), (318, 62), (215, 128)]
def rear_bumper():
    """the rear bumper (rear_face: top line, the concave band, the exhaust's black panel), its side to the arch's back"""
    p = Part('bumperR'); n = len(RB_OUT); G = []
    for k, (y, x) in enumerate(RB_OUT):
        a = RB_OUT[max(k - 1, 0)]; b = RB_OUT[min(k + 1, n - 1)]; t = Vector((b[1] - a[1], b[0] - a[0])).normalized(); nx, ny = (-1.0, 0.0) if k <= 1 else (-abs(t.y), -abs(t.x))
        col = []
        for m, (z, d) in enumerate(RB_ROWS):
            side = pl([(3840, 0.3), (4100, 0.35), (4270, 0.7), (4340, 1.0)])(x) if k >= 6 else 1.0; d = d * side
            if k >= 8: z = (pl([(3840, 616), (4100, 622)])(x), 596, 580, 548, 470, 392, 318, 215 - (4100 - x) * 0.06)[m]
            col.append((x + nx * d, y + ny * d, float(z)))
        G.append(col)
    end = []
    for m in range(len(RB_ROWS)):
        z = G[-1][m][2]; q = ring_at_z(RING_R, max(z, 300.0), True, True) if m < 7 else (3877.0, 838.0, z)
        end.append((q[0], min(q[1], G[-1][m][1] + 8) - (0, 0, 0, 0, 0, 0, 6, 40)[m], z))
    G.append(end); _RAW['bumperR'] = G
    # the exhaust (rear_face.rear_bumper_outline: the bumper's lower edge notched up round each pair of tips, y 205..380 to
    # z ~320; exhaust_cutout: a black panel behind it, y 39..540, z 211..313, ~150 mm in): one cell (y 200..390, z 318 down)
    # left out, its three sides turned in as dark walls to the panel; the panel one flat dark face
    cut = lambda i, j: i == 2 and j == 6
    p.grid(G, 'paint', lambda i, j: (G[i][j][0] - 4000, G[i][j][1] * 0.5, G[i][j][2] - 420), skip=cut)
    XP = 4250.0; a0, a1, b1, b0 = G[2][7], G[2][6], G[3][6], G[3][7]
    back = lambda q: (XP + 6, q[1], q[2])
    for u, v in ((a0, a1), (a1, b1), (b1, b0)):
        m_ = mid([u, v]); p.face([u, v, back(v), back(u)], 'dark', (0, 300 - m_[1], 260 - m_[2]))
    p.face([(XP, 39.0, 224.0), (XP, 540.0, 224.0), (XP, 540.0, 313.0), (XP, 39.0, 313.0)], 'dark', (1, 0, 0))          # its foot kept over the bumper's lower edge (z 215)
    return p

def exhaust():
    """the exhaust's tips (147 §5-13: named exhaust_*, so render/live/exhaust.ts finds them for the smoke and backfire): the left
    pair (rear_face: centres y 252 / 329, z 271, outer diameter ~70, ends x 4415), each a turned pipe with a dark bore, run
    in from x 4160 through the black panel: render/live/exhaust.ts takes a pair as one pipe along its longest extent, so the
    pipes must be longer than the pair is wide (or the smoke leaves sideways)"""
    p = Part('exhaust_L', mirror=False)
    for yc, zc in ((252, 271), (329, 270)):
        m_ = ROUND['pipe']; r0 = K.ring((4160, yc, zc), 'x', 35, m_); r1 = K.ring((4415, yc, zc), 'x', 35, m_); r2 = K.ring((4415, yc, zc), 'x', 29, m_); r3 = K.ring((4340, yc, zc), 'x', 29, m_)
        K.bands(p, [r0, r1], ['painted.tip'], lambda c: (0, c[1] - yc, c[2] - zc)); K.bands(p, [r1, r2], ['painted.tip'], lambda c: (1, 0, 0)); K.bands(p, [r2, r3], ['dark'], lambda c: (0, yc - c[1], zc - c[2])); p.face(r3, 'dark', (1, 0, 0))
    return p

def mirror_part():
    """the door mirror (body.mirror_L: housing x 1599..1783, y 755..945, z 915..1037): housing, a body-colour rim, a dark seal,
    the glass sunk in it (flat mid grey), the stalk from the sail"""
    p = Part('mirror_L', mirror=False, hinge='doorL', mid_z=978.0); n = ROUND['mirror']
    def oval(c, ry, rz, pw=2.5):
        out = []
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n; cy, sz = math.cos(a), math.sin(a); y = c[1] + ry * math.copysign(abs(cy) ** (2 / pw), cy); out.append((c[0] + (y - 853) * 0.42, y, c[2] + rz * math.copysign(abs(sz) ** (2 / pw), sz)))
        return out
    R = [oval((1742, 853, 978), 90, 57), oval((1700, 852, 978), 88, 55), oval((1650, 846, 975), 66, 42), oval((1622, 838, 972), 30, 20)]
    K.bands(p, R, ['paint'] * 3, lambda m: (m[0] - 1690, m[1] - 850, m[2] - 978)); p.face(R[3], 'paint', (-1, 0, 0))
    sc = lambda k, dx: [(q[0] - dx, 853 + (q[1] - 853) * k, 978 + (q[2] - 978) * k) for q in R[0]]
    Ga, Gb = sc(0.86, 3), sc(0.82, 8)
    K.bands(p, [R[0], Ga], ['paint'], lambda m: (1, 0, 0)); K.bands(p, [Ga, Gb], ['dark'], lambda m: (1, 0, 0)); p.face(Gb, 'painted.mirror', (1, 0, 0))
    S0 = [(1560, 748, 938), (1650, 752, 940), (1650, 756, 914), (1560, 752, 912)]; S1 = [(1640, 790, 956), (1715, 792, 956), (1715, 794, 930), (1640, 792, 930)]
    for k in range(4): q = [S0[k], S0[(k + 1) % 4], S1[(k + 1) % 4], S1[k]]; m = mid(q); p.face(q, 'paint', (m[0] - 1640, 0, m[2] - 935))
    return p

def lip_spoiler():
    """the boot lid's lip (rear_face.boot_lip_spoiler: x 4278..4394, z 979..1025, half width 578)"""
    p = Part('wing', hinge='boot'); S = []
    for y, dx, dz, k in ((0, 0, 0, 1.0), (300, -6, -3, 1.0), (500, -30, -12, 0.8), (578, -52, -20, 0.45)):
        S.append([(4290 + dx, y, 1003 + dz * 0.6 + 2), (4350 + dx, y, 1003 + dz + 18 * k), (4394 + dx, y, 1003 + dz + 23 * k), (4392 + dx, y, 985 + dz + 6 * k)])
    for a, b in zip(S, S[1:]):
        for k in range(3): p.face([a[k], a[k + 1], b[k + 1], b[k]], 'paint', ((0, 0, 1), (0, 0, 1), (1, 0, 0))[k])
    p.face(S[-1], 'paint', (0, 1, 0))
    for a, b in zip(S, S[1:]): p.face([a[3], a[0], b[0], b[3]], 'dark', (0, 0, -1))
    return p

# ================================================================================================ the shared shading reference
# 147 §6 normals: every exterior part takes its shading normals from ONE smooth reference skin of the whole car, so the
# wing, door, quarter, bonnet and bumpers shade as one continuous surface across their gaps (each part's own weighted
# normals gave tone patches and gloss streaks where two grids meet). The reference is the loft itself (the rows are its
# guide curves) on one dense grid over every named column (the shut lines are just grid lines there: no gaps, no flanges,
# no pockets), the bonnet's own sections welded to it on the shut line (row 4), and the bumpers' grids with their holes
# filled. It is split only on the declared character lines (crease), at more than 38 degrees, and where glass meets paint.
_RAW = {}
REF_COLS = ['lead', 'af', 'ab', 'br', 'sb', 'sa', 'st', 'dg', 'qf', 'q2', 'q3', 'qt', 'b2', 'gb', 'bl', 'dk', 'te']
def _inv(f, X, a, b):
    for _ in range(50):
        m = (a + b) / 2
        if f(m) < X: a = m
        else: b = m
    return (a + b) / 2
def shading_ref():
    p = Part('_ref'); G = Grid(REF_COLS, [0, 3, 4, 5, 7, 8], step=60.0); I = REF_COLS.index
    def top(r, c):
        i = I(c)
        if i < I('sb'): return 'dark'
        if i < I('st'): return 'glass'
        if r < 3 and I('q3') <= i < I('gb'): return 'glass'
        return 'paint'
    def side(r, c):
        i = I(c)
        if r == 5 and I('sb') <= i < I('sa'): return 'dark'
        if r == 5 and I('sa') <= i < I('dg'): return 'glass'
        if r == 5 and I('dg') <= i < I('qf'): return 'dark'
        if r == 5 and I('qf') <= i < I('qt'): return 'glass'
        return 'paint'
    G.fill(p, 0, 4, 'br', 'te', top); G.fill(p, 4, 7, 'lead', 'te', side); G.fill(p, 7, 8, 'lead', 'dk', 'paint'); G.fill(p, 8, 14, 'ab', 'q2', 'paint')
    # the bonnet: its sections at the loft's own row-4 stations (welded on the shut line), dense along the car
    X4 = [q[0] for q in G.line(4, 'lead', 'br')]; BG = [bon_col(93)] + [bon_col(_inv(_B4, X, 93.0, BON_REAR)) for X in X4[1:]]
    p.grid(BG, 'paint', (0, 0, 1))
    for n in ('bumperF', 'bumperR'):
        if n in _RAW: p.grid(_RAW[n], 'paint', lambda i, j, g=_RAW[n], n=n: tuple(x - q for x, q in zip(g[i][j], (700, g[i][j][1] * 0.45, 400) if n == 'bumperF' else (4000, -g[i][j][1] * 0.5, 420))))
    return p

# ================================================================================================ finishing: gaps, flanges, arches
def _near_poly(v, line, tol, closed=True):
    q = Vector((v.co.x, abs(v.co.y), v.co.z)); L = list(line) + ([line[0]] if closed else [])
    for a, b in zip(L, L[1:]):
        a, b = Vector(a), Vector(b); d = b - a; t = min(max((q - a).dot(d) / max(d.length_squared, 1e-9), 0), 1)
        if (a + d * t - q).length < tol: return True
    return False
LAMP_LINES = [HL_OUT, KIDNEY, [tp(y, z) for y, z in TL_BODY], [tp(y, z) for y, z in TL_LID]]
def on_lamp(e, tol=3.5): return any(_near_poly(e.verts[0], L, tol) and _near_poly(e.verts[1], L, tol) for L in LAMP_LINES)
def on_ring(v):
    return abs(v.co.y) > 600 and v.co.z < 760 and any(abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 4.0 for A in (RING_F, RING_R))
def centre(e): return abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05
def gap_and_flange(part, gap=GAP, flange=FLANGE, jamb=None):
    """147 §5: the part's whole border pulled back (half the gap) along its surface, then turned in as a return flange (none
    on the centre line, on an arch's edge (it gets the lip), or over a lamp's outline); jamb(e): a deeper flange (the door's opening)"""
    bm = part.bm; L = part.L; bm.normal_update()
    E = [e for e in bm.edges if len(e.link_faces) == 1 and not centre(e) and not (on_ring(e.verts[0]) and on_ring(e.verts[1]))]
    paint = [e for e in E if e.link_faces[0][L] in (b'paint',)]
    # the cabin's openings (docs/systems/147 §5-11): an edge on a fixed glass's seal or round the door's glass above the belt
    # turns its flange in as rubber, not paint (it stands through the cabin's inner skin: a dark lip, no body-colour line)
    gk = lambda co: (round(co.x, 1), round(co.y, 1), round(co.z, 1))
    sealv = {gk(v.co) for f in bm.faces if f[L] in (b'rubber', b'dark', b'glass') for v in f.verts}
    def cabin_edge(e):
        c = (e.verts[0].co + e.verts[1].co) / 2
        return (gk(e.verts[0].co) in sealv and gk(e.verts[1].co) in sealv) or (c.z > 905 and 1380 < c.x < 2870)
    cab = {e for e in paint if cabin_edge(e)}
    CB.shrink(bm, list(bm.faces), gap, lambda e: e in set(paint))
    deep = [e for e in paint if jamb and jamb(e)]; free = [e for e in paint if e not in deep and not on_lamp(e, 16.0)]          # 16 mm: the panels' corners at a lamp's end too
    if deep:          # the door opening's jamb: body colour below the belt; above it (round the side glass, up the A-pillar and along
        # the roof rail) the door's weatherstrip covers the pinch flange, as on the real car (from the driver's seat the
        # painted flange showed as a body-colour strip beside the pillar's trim)
        fs = _flange(bm, JAMB, lambda e: e in set(deep)); up = lambda f: f.calc_center_median().z > (840 if f.calc_center_median().x < 1560 else 905)          # at the A-pillar's foot from 840: the corner over the dash's end (body colour there from the seat)
        K.set_mat([f for f in fs if not up(f)], L, 'paint'); K.set_mat([f for f in fs if up(f)], L, 'rubber')
    fc = [e for e in free if e in cab]; fp = [e for e in free if e not in cab]
    if fp: K.set_mat(_flange(bm, flange, lambda e: e in set(fp)), L, 'paint')
    if fc: K.set_mat(_flange(bm, flange, lambda e: e in set(fc)), L, 'rubber')
def _flange(bm, depth, pred):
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
def arch_lip(part):
    """every arch edge: the flare's face leaning out to the lip (the measured lip circle), the lip rolled in, the dark liner"""
    bm = part.bm; L = part.L
    for A in (RING_F, RING_R):
        on = lambda v: abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 4.0 and abs(v.co.y) > 600 and v.co.z < 760
        E_ = [e for e in bm.edges if len(e.link_faces) == 1 and on(e.verts[0]) and on(e.verts[1])]
        if not E_: continue
        inw = lambda v: Vector((0, 1 if v.co.y < 0 else -1, 0)); rad = lambda v: Vector((A[0] - v.co.x, 0, A[1] - v.co.z)).normalized()
        nf0, ne0 = CB.extrude_boundary(bm, E_, lambda v: rad(v) * LIP - inw(v) * 4); K.set_mat(nf0, L, 'paint')
        nf1, ne1 = CB.extrude_boundary(bm, ne0, lambda v: inw(v) * 16 + rad(v) * 3); K.set_mat(nf1, L, 'paint')
        nf2, _ = CB.extrude_boundary(bm, ne1, lambda v: inw(v) * 230 + Vector(((A[0] - v.co.x) * 0.04, 0, (A[1] - v.co.z) * 0.04))); K.set_mat(nf2, L, 'dark')

def consistent(part):
    """147 §6 / G5: one winding over each connected piece (neighbours agree), each piece turned the way most of its area
    already looked (the faces were laid looking along their hints)"""
    bm = part.bm; bm.normal_update(); old = {f: f.normal.copy() for f in bm.faces}
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    seen = set()
    for f0 in bm.faces:
        if f0 in seen: continue
        isl = []; st = [f0]; seen.add(f0)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                if len(e.link_faces) != 2: continue
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        vote = sum(f.calc_area() * (1 if f.normal.dot(old[f]) > 0 else -1) for f in isl)
        if vote < 0:
            for f in isl: f.normal_flip()
    bm.normal_update()

# ================================================================================================ painted plates (147 §8-1)
def decal(part, pts2, to3, ray, mat, lift=1.5, rings=(1.0, 0.0), half=False):
    """a thin painted plate lying on a part's skin (badges, the gill): its outline (2D, in the chart's own numbers) scaled
    toward its middle in rings, each point dropped onto the skin along `ray` (car numbers) and lifted `lift` mm off it along
    the skin's normal; quads between the rings, a fan at the middle. half: the outline's first and last points lie on the
    centre line (a mirrored part's half badge)"""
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
        if any(a is None for a, _ in L_): print('decal missed its part:', part.name, mat); return
        loops.append(L_)
    for A, Bq in zip(loops, loops[1:]):
        n = len(A)
        for i in range(n if not half else n - 1):
            j = (i + 1) % n
            if len(Bq) == 1: part.face([A[i][0], A[j][0], Bq[0][0]], mat, A[i][1])
            else: part.face([A[i][0], A[j][0], Bq[j][0], Bq[i][0]], mat, A[i][1])
def decals(P):
    """the painted plates on the skin (e46v3_atlas paints them, from the same numbers): the bonnet's and the boot lid's
    roundels (plain discs, no mark), the M gill behind the front wheel and the side strip under it on the wing"""
    m = ROUND['lamp'] // 2 + 2
    half = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in [math.pi * (k / m - 0.5) for k in range(m + 1)]]          # (y, along) from the centre line round and back
    xn, rn = AT.NOSE_ROUNDEL; zb, rb = AT.BOOT_ROUNDEL
    decal(P['bonnet'], [(y, xn + a) for y, a in half(rn)], lambda q: (q[1], q[0], 1200), (0, 0, -1), 'painted.badge', half=True)
    decal(P['boot'], [(y, zb + a) for y, a in half(rb)], lambda q: (4300, q[0], q[1]), (-1, 0, 0), 'painted.badge', half=True)
    decal(P['fender_L'], AT.GILL, lambda q: (q[0], 900, q[1]), (0, -1, 0), 'painted.gill', lift=2.5)          # lifted clear of the chord's sag over the wing's curve
    decal(P['fender_L'], AT.STRIP, lambda q: (q[0], 900, q[1]), (0, -1, 0), 'painted.strip')

# ================================================================================================ the whole car
def build(close=False):
    ROUND.update({'lamp': 18, 'pipe': 12, 'fog': 12, 'mirror': 10, 'lens': (1.0, 0.72, 0.42, 0.16)} if close else {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8, 'lens': (1.0, 0.6, 0.24)})
    body, struct = chassis()
    P = {'body': body, 'bonnet': bonnet(), 'grille': grille(), 'boot': boot(), 'bumperF': front_bumper(), 'bumperR': rear_bumper(), 'wing': lip_spoiler()}
    for n, f in (('fender', fender), ('door', door), ('skirt', skirt), ('headlamp', head_lamp), ('mirror', mirror_part), ('exhaust', exhaust)): P[n + '_L'] = f()
    P['taillamp_L'] = tail_lamp('taillamp_L', TL_BODY, TL_BODY_BANDS); P['taillampLid_L'] = tail_lamp('taillampLid_L', TL_LID, TL_LID_BANDS, hinge='boot')
    door_open = lambda e: all(abs(v.co.y) > 600 and 1380 < v.co.x < 2760 and v.co.z < 1320 for v in e.verts) and any(v.co.z > 280 for v in e.verts)
    for n in ('body', 'bonnet', 'boot', 'fender_L', 'door_L', 'skirt_L', 'bumperF', 'bumperR'):
        gap_and_flange(P[n], GAP_BUMPER if n.startswith('bumper') else GAP, jamb=door_open if n == 'body' else None)
    for n in ('body', 'fender_L', 'skirt_L', 'bumperF', 'bumperR'): arch_lip(P[n])
    CB.join(body.bm, struct.bm)          # the structure behind the parts: no gap, no flange (it is not a panel edge)
    for p in P.values(): consistent(p)
    decals(P)
    for n in ('fender', 'door', 'skirt', 'headlamp', 'mirror', 'exhaust', 'taillamp', 'taillampLid'):
        a = P[n + '_L']; h = {'door': 'doorR', 'mirror': 'doorR'}.get(n); P[n + '_R'] = a.copy(n + '_R', True, h)
    if not os.environ.get('E46V3_NOREF'): P['_ref'] = shading_ref()
    return P

HINGES = [{'name': 'doorL', 'kind': 'door', 'a': [1428, 812, 340], 'b': [1442, 790, 860], 'open': 62},
          {'name': 'doorR', 'kind': 'door', 'a': [1428, -812, 340], 'b': [1442, -790, 860], 'open': -62},
          {'name': 'bonnet', 'kind': 'bonnet', 'a': [1440, -600, 945], 'b': [1440, 600, 945], 'open': 48},
          {'name': 'boot', 'kind': 'boot', 'a': [3890, 600, 1030], 'b': [3890, -600, 1030], 'open': 62}]
ORDER = ['body', 'bonnet', 'grille', 'boot', 'wing', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR', 'headlamp_L', 'headlamp_R',
         'taillamp_L', 'taillamp_R', 'taillampLid_L', 'taillampLid_R', 'mirror_L', 'mirror_R', 'exhaust_L', 'exhaust_R']
SOCKETS = {'bonnet': 'bonnet', 'boot': 'boot', 'door_L': 'doorL', 'door_R': 'doorR', 'fender_L': 'fenderL', 'fender_R': 'fenderR', 'skirt_L': 'skirtL', 'skirt_R': 'skirtR', 'bumperF': 'bumperF', 'bumperR': 'bumperR',
           'grille': 'grille', 'headlamp_L': 'headlampL', 'headlamp_R': 'headlampR', 'taillamp_L': 'taillampL', 'taillamp_R': 'taillampR', 'taillampLid_L': 'taillampLidL', 'taillampLid_R': 'taillampLidR',
           'wing': 'wing', 'mirror_L': 'mirrorL', 'mirror_R': 'mirrorR', 'exhaust_L': 'exhaustL', 'exhaust_R': 'exhaustR'}
STYLE = {'length': 0.93, 'wheelbase': 0.96, 'height': 0.95, 'width': 1.0, 'drop': 15.0}
from carlib import wheels as WH
import e46_interior as IC          # the stock M3 cabin from the shared interior kit (LHD, sport seats, console 'stack': vents, radio, the three climate knobs)
WSPEC = {'F': WH.spec('multi', 18, 8.0, 47, (225, 45)), 'R': WH.spec('multi', 18, 9.0, 26, (255, 40))}          # stock M3: 225/45 R18 8J front, 255/40 R18 9J rear
def _hub(x, outer, s, side): d = WH.dims(s); return [x, side * (outer - d['outerY']), round(d['tyreR'])]
HUBS = {'FL': _hub(754, 866, WSPEC['F'], 1), 'FR': _hub(754, 866, WSPEC['F'], -1), 'RL': _hub(3485, 872, WSPEC['R'], 1), 'RR': _hub(3485, 872, WSPEC['R'], -1)}
CAR = {'car': 'e46', 'order': ORDER, 'sockets': SOCKETS, 'hinges': HINGES, 'cage_parts': (), 'crease': None,
       'swatches': AT.SWATCHES, 'swatch_rgb': AT.RGB, 'len': 4470.0, 'wb': 2731.0, 'roof': 1379.0, 'belt': 930.0, 'arch_f': RING_F, 'arch_r': RING_R, 'hubs': HUBS,
       'crease_parts': ('body', 'fender_L', 'fender_R', 'door_L', 'door_R', 'bumperF', 'bumperR', 'boot', 'skirt_L', 'skirt_R'),
       'suspension': {'preset': 'f355', 'front': {'type': 'macpherson'}, 'rear': {'type': 'multilink'},
                      'look': {'arms': '#2a2c30', 'armGloss': 0.35, 'armKind': 'tube', 'upright': '#a2a5a9', 'spring': '#3a64a8', 'damper': '#2a2c30', 'caliper': '#3a3d42'}},
       'slots': {'plateF': {'at': [0, 0, 465], 'n': [-1, 0, 0], 'w': 520, 'h': 110}, 'plateR': {'at': [4370, 0, 772], 'n': [1, 0, 0], 'w': 520, 'h': 110}}}
# the named character lines kept as creases whatever their angle (147 §6): the shoulder crease, the low band's three lines, the wing's crest
def _cline(r, x0, x1, n=60): return [pt(r, x0 + (x1 - x0) * k / n) for k in range(n + 1)]
CREASES = [_cline(7, 430, 4100), _cline(9, 1100, 3200), _cline(10, 1100, 3200), _cline(11, 1100, 3200), _cline(5, 600, 1500)]
def crease(e):
    return any(_near_poly(e.verts[0], L_, 3.0, False) and _near_poly(e.verts[1], L_, 3.0, False) for L_ in CREASES)
CAR['crease'] = crease
SKIN = ('body', 'bonnet', 'boot', 'fender_L', 'fender_R', 'door_L', 'door_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR')
CAR['cage_parts'] = SKIN; CAR['smooth_ref'] = SKIN; CAR['ref_mats'] = True          # every exterior panel: normals from the one smooth reference (angle-averaged)
# 147 §5-2 / §8-2: a lamp's inside (case, bezel, bowls, colour plates, the fog lamp's bowl) reads by its colours, not by the
# light: every one of its painted and dark faces shades with the lamp's own forward normal (turning with the corner), so
# the band shading paints it as one flat picture (no dark half-moons on the bowls' upper walls, no stray tones on the
# case's plate). The lens keeps its smooth crowned normals
def _lamp_out(n, y):
    s = 1.0 if y > 0 else -1.0; a = abs(y)
    if n.startswith('headlamp'): t = min(max((a - 560) / 200.0, 0), 1); return Vector((-1.0, s * (0.22 + 0.55 * t), 0.0)).normalized()
    if n.startswith('taillamp'): t = min(max((a - 600) / 150.0, 0), 1); return Vector((1.0, s * (0.25 + 0.9 * t), 0.0)).normalized()
    return Vector((-1.0, s * 0.6, 0.0)).normalized()          # the fog lamp
FOG_C = (170.0, 628.0, 349.0)
def normal_fix(n, me):
    if not (n.startswith('headlamp') or n.startswith('taillamp') or n == 'bumperF'): return
    mats = [m.name.split('.')[0] for m in me.materials]; cn = me.corner_normals; out = [c.vector.copy() for c in cn]; hit = False
    for pg in me.polygons:
        if mats[pg.material_index] not in ('painted', 'dark'): continue
        c = pg.center; yc = -c.y
        if n == 'bumperF' and math.dist((c.x, abs(yc), c.z), FOG_C) > 62: continue
        d = _lamp_out(n, yc); d_bl = Vector((d.x, -d.y, d.z)); hit = True
        for l in pg.loop_indices: out[l] = d_bl
    if hit: me.normals_split_custom_set([tuple(v) for v in out])
CAR['normal_fix'] = normal_fix
def objects(parts, lod='race', pose=None): return K.objects(parts, CAR, lod, pose)
def cabin_trim():
    """the cabin's inner skin (carlib/interior.py skin_parts, docs/systems/147 §5-11 "안쪽 덮개는 얇은 연속 껍질 하나"): the
    chassis's own skin grid (its stations, br..bl, rows 0..7) offset 6 mm into the cabin as one smooth sheet with holes at
    the windscreen, the rear window, the door's glass and the quarter glass, its edges 8 mm over their seals; zones per
    cell: the headliner (roof) lighter, the rail band over the door and the quarter glass black, the A, B and C pillars and the
    quarter's inside under the glass dark; the deck strip from the rear window's foot to the boot's shut line black. The door's sheet (on its hinge): the mirror sail's inside (rows 5..6, sb..sa)
    and the belt's top from the glass's inner edge to the door card's top (e46_interior)"""
    cols = ['br', 'sb', 'sa', 'st', 'dg', 'qf', 'q2', 'q3', 'qt', 'b2', 'gb', 'bl']; rows = list(range(8))
    R = [G_line(r, 'br', 'bl') for r in rows]; g = _G['g']; seg = []
    for a, b in zip(cols, cols[1:]): seg += [a] * (len(g.S[(a, b)]) - 1)
    # the roof's body cells take every other station on rows 0..2 (chassis(): cells(..., every=2)): the sheet's points there
    # on the same chords, or the chord's sag (up to ~8 mm near the headers) stood through the 6 mm skin as body-colour spots
    k0 = 0
    for a, b in zip(cols, cols[1:]):
        T = g.S[(a, b)]; n = len(T) - 1
        if a in ('st', 'dg', 'qf', 'q2'):
            keep = sorted(set(list(range(0, n, 2)) + [n]))
            for r in (0, 1, 2):
                for k in range(n):
                    if k in keep: continue
                    lo = max(q for q in keep if q < k); hi = min(q for q in keep if q > k); t = (T[k] - T[lo]) / (T[hi] - T[lo])
                    R[r][k0 + k] = lerp(R[r][k0 + lo], R[r][k0 + hi], t)
        k0 += n
    roof, cpil = ('st', 'dg', 'qf', 'q2'), ('q3', 'qt', 'b2')
    def zone(band, a):
        if a == 'gb': return 'edge' if band <= 3 else None          # the deck under the rear window's foot (behind the shelf)
        if band <= 2: return 'liner' if a in roof else None
        if band == 3: return 'pillar' if a in ('br', 'sb', 'sa') + cpil else 'liner'
        if band == 4: return 'pillar' if a in ('br', 'sb', 'sa') + cpil else 'edge'          # the rail over the side glass: black (through the glass from outside it is the window's dark frame, as the old rail trim was)
        if band == 5: return 'pillar' if a in ('dg', 'qt', 'b2') else None
        if band == 6: return 'pillar' if cols.index(a) >= cols.index('dg') else None
        return None
    body = {'part': 'body', 'rows': R, 'zone': [[zone(band, a) for a in seg] for band in rows[:-1]]}
    # the door: the sail and the belt's cap (row 6 lifted 5 mm clear of the door's own top: 147 선 규칙, no hatched band),
    # flat across to 125 mm in, then down to the door card's top outer edge (its sill cap carries on inward from there)
    G = Grid(['sb', 'sa', 'st', 'dg'], [5, 6, 7, 13]); r5, r6 = G.line(5, 'sb', 'dg'), G.line(6, 'sb', 'dg')
    D = IC.CAB['door']; belt_y = D['y'] - (D['z1'] - D['z0']) * math.tan(math.radians(D['lean']))
    r6u = [(p[0], p[1] - 5.0, p[2] + 5.0) for p in r6]; rm = [(p[0], p[1] - 125.0, p[2]) for p in r6u]; rc = [(p[0], belt_y, D['z1']) for p in r6]
    nd = len(G.S[('sb', 'sa')]) - 1
    door = {'part': 'door', 'rows': [r5, r6u, rm, rc], 'offset': [5.0, 0.0, 0.0, 0.0], 'over': 0.0, 'in_z': 1100.0,
            'zone': [['pillar' if k < nd else None for k in range(len(r5) - 1)], ['edge'] * (len(r5) - 1), ['edge'] * (len(r5) - 1)]}
    return {'skin': {'offset': 6.0, 'over': 8.0, 'sheets': [body, door]}}
def export(out_dir, style=STYLE):
    AT.paint(os.path.join(out_dir, 'atlas.png'), sys.modules[__name__]); IC.paste(os.path.join(out_dir, 'atlas.png'))
    wheels = lambda d, hubs: WH.car_parts(d, hubs, WSPEC, AT.WHEEL_RECT, AT.N, anchor='mount')
    IC.CAB['trim'] = cabin_trim(); interior = lambda d, xf: IC.parts(d, xf, AT.N)
    d = K.export(out_dir, CAR, build, AT.uv, 'atlas.png', style, wheels, interior)
    # the look trial's picture (render/live/carstyle.ts, docs/systems/143 §8): the same charts painted flat and crisp, named in car.json
    AT.paint_frl(os.path.join(out_dir, 'atlas.png'), os.path.join(out_dir, 'atlas_frl.png'), sys.modules[__name__])
    cj = os.path.join(out_dir, 'car.json'); doc = json.load(open(cj)); doc['texture_frl'] = 'atlas_frl.png'; json.dump(doc, open(cj, 'w'), indent=1)
    return d

if __name__ == '__main__':
    parts = build(); objs = objects(parts); c = K.tri_counts(objs); print('race', json.dumps(c), 'total', sum(c.values()))
    if '--export' in sys.argv:
        PKG = os.environ.get('E46V3_OUT') or os.path.join(ROOT, 'render', 'car', 'e46', 'pkg2'); os.makedirs(PKG, exist_ok=True)
        d = export(PKG, None if os.environ.get('E46_REAL') else STYLE); print(json.dumps(d['budget']))
