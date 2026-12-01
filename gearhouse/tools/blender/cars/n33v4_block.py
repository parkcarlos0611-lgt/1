# The BCNR33 coupe (stock), v4: built from scratch by docs/systems/147 (the one car build rulebook), the E46 v3 way
# (tools/blender/cars/e46v3_block.py is the method's template): the base chassis and every bolt-on part made SEPARATELY,
# the FR Legends base-chassis way (147 §0-2, §4, §5). The chassis is a whole body with nothing bolted on (roof, pillars,
# quarters, tail panel, fixed glass, and behind every part its real structure: the front-mount intercooler, the bumper
# beams, crash cans, frame rail ends, tow eye, radiator support and core, the head lamp buckets, inner fenders, strut
# tops, firewall, the engine bay's closed dark box (no invented engine), the cabin box, the boot tub, the tail lamp
# buckets, wheel wells, door jambs, sills); every bolt-on part is its own mesh with its own border loop and grid (it
# shares no point with the chassis), each border pulled back (a 4 mm gap; bumpers 5) and turned in as a 14 mm return
# flange (none over a lamp). Lamps are assemblies (147 §5-2): the head lamp a dark bezel, a case wall, a back plate,
# a rounded-square reflector bowl and the second (smoked) bowl, the corner lamp, one smooth crowned lens; the tail lamps
# four round cups in body-colour housings over a smoked strip, each with its own crowned lens. The big rear wing on the
# boot lid. No cabin trim layer (the user's rule 2026-12-01: the shell's own cabin side is painted
# by the renderer, nothing laid over it); the cabin the shared interior kit (n33v4_interior.py).
#
# Every number is the car's (mm: x back from the nose, y to the car's LEFT, z up), at the real proportions; the FR
# Legends proportions are one transform at export (STYLE). Where numbers come from:
#   - the side's lines (rows): docs/reference/bnr33/plates/side.png, read every 50 mm (n33v2_block.py's measurement,
#     kept as numbers: the roof, glass, belt, shoulder, waist crease, bumper seam, lower character line, sill), widths
#     from plan.png, the tail from rear.png; the arch openings off the side plate (front 958/332 r 392, rear 3677/335
#     r 373; the paint ends at z ~730 / ~710 over the hubs: 147 R5 photo check 2026-12-01)
#   - the face: plates/front.png (photo_front_straight_white_stock) with its heights + FZ 48 (147 R4: the front plate is
#     read for the face only, its heights moved onto the side plate's): the head lamp's outline (refit n33v3), its two
#     bowls (reflector y 365..520, z 646..740; the smoked second bowl y 548..660), the corner lamp from y 672, the grille
#     opening, the upper ducts (y 190..395, z 505..585), the intake (y 0..345, z 336..488), the fog pockets (y 553..722,
#     z 358..461, the round amber lamp at y 669 z 413), the lip slots (y 480..700, z 262..302)
#   - the tail: plates/rear.png (four round lamps y 432 / 600, z 817, diameter 140; the smoked strip z 697..739; the
#     plate recess y +-187, z 380..540; the exhaust's cut-out on the car's left y 250..548 to z 378, two tips y 333 / 449,
#     z 305, diameter 76)
#   - published: wheelbase 2720, track 1480 / 1490, 245/45 R17 on 17 x 9J ET30, Brembo 4-piston front 324 x 30 mm vented
#     discs, 2-piston rear 300 x 22 vented (SPEC); the calipers black (side plate)
#   - ESTIMATED (EST: no bumper-off, engine bay or wheel well photo yet, 147 §2 R2 ⑦⑧⑨): the beam and rail sections,
#     the intercooler's core size, the radiator support's posts, strut top height, boot floor height
#   python tools/blender/cars/n33v4_block.py [--export]            N33V4_OUT=<dir> (default render/car/n33/pkg2, the game's BCNR33)
import bpy, bmesh, math, json, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from carlib import body as CB
from carlib import block as K
from carlib.block import Part, pl, row, lerp, mid
import n33v4_atlas as AT
GAP = 2.0; GAP_BUMPER = 2.5; FLANGE = 14.0; JAMB = 55.0

# ------------------------------------------------------------------------------------------------ the side's feature lines
# rows run along the car: 0 centre line, 1 2 across the screens, roof and deck, 3 the bonnet's shut line / the
# windscreen's side edge / the roof rail / the boot's shut line, 4 the wing's crest / the side glass's upper edge / behind
# the quarter glass the rear wing's deck line, 5 the belt line, 6 the shoulder's roll, 7 the waist crease (the widest line,
# over the arches the flares' top), 8 the bumpers' seam level (over a wheel: the arch's ring), 9 a line midway, 10 the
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
# behind the quarter glass row 4 is the rear wing's deck line, level to the tail, on a round arc between the boot's shut
# line (row 3) and the belt (row 5): the deck rolls over into the side in one convex sweep
_R4T = pl([(3441, 995), (3600, 1000), (3800, 1002), (3950, 998), (4250, 976), (4450, 950)])
def _r4(x):
    if x < 1680: return _R4F[0](x), _R4F[1](x)
    if x <= 3441: return R5[0](x) - _LEAN(x) * (_R4Z(x) - R5[1](x)), _R4Z(x)
    y3, z3, y5, z5 = R3[0](x), R3[1](x), R5[0](x), R5[1](x)
    z = min(max(_R4T(x), z5 + 8), z3 - 8); t = (z3 - z) / (z3 - z5)
    return y3 + (y5 - y3) * (1 - (1 - t) ** 2), z
R6 = row([(447, 832, 698), (600, 845, 765), (950, 858, 832), (1250, 840, 866), (1601, 805, 900), (2200, 803, 905), (2860, 804, 912), (3441, 820, 918), (3677, 845, 915), (3950, 826, 912), (4250, 760, 905), (4447, 698, 885)])
R7 = row([(463, 838, 677), (600, 884, 728), (950, 889, 768), (1250, 877, 774), (1560, 848, 780), (2200, 848, 780), (2850, 848, 783), (3100, 864, 785), (3400, 883, 786), (3677, 889, 786), (3950, 875, 785), (4250, 804, 780), (4405, 765, 784), (4458, 735, 790)])
Z8 = pl([(455, 634), (703, 630), (1213, 630), (1531, 625), (2870, 622), (3413, 599), (3941, 599), (4405, 600)])
Z9 = pl([(1297, 528), (1533, 528), (2835, 520), (3348, 510), (4405, 510)])
Z10 = pl([(1337, 432), (2797, 440), (3325, 458), (4405, 458)])
ZLOW = {11: 336.0, 12: 255.0, 13: 236.0}; DROP = {8: 2.0, 9: 3.0, 10: 5.0, 11: 12.0, 12: -10.0, 13: 70.0}          # 11 -> 12: the side skirt, standing out at its foot
# the arches: the ring the panels end on is the flare's top (the opening + LIP), the flare's face rolled in to the opening at export
LIP = 16.0
RING_F = (958.0, 332.0, 392.0 + LIP); RING_R = (3677.0, 335.0, 373.0 + LIP)
def ringpt(A, deg):
    x = A[0] - A[2] * math.cos(math.radians(deg)); return (x, R7[0](x) - 2.0, A[1] + A[2] * math.sin(math.radians(deg)))
def ring_deg(A, x): return math.degrees(math.acos(max(-1.0, min(1.0, (A[0] - x) / A[2]))))
def ring_at_z(A, z, back):
    dx = math.sqrt(max(A[2] ** 2 - (z - A[1]) ** 2, 0.0)); x = A[0] + (dx if back else -dx); return (x, R7[0](x) - 2.0, z)
AF8 = ring_at_z(RING_F, 632.0, False); AB8 = ring_at_z(RING_F, 630.0, True); QT8 = ring_at_z(RING_R, 605.0, False); B68 = ring_at_z(RING_R, 600.0, True)

def pt(r, x):
    """the skin's point on row r at x (rows are splines along the car: the loft's guide curves)"""
    if r == 0: return (x, 0.0, Z0(x))
    if r in (1, 2):
        z0 = Z0(x); z3 = R3[1](x); k = 0.12 if r == 1 else 0.5; return (x, (Y1 if r == 1 else Y2)(x), z0 - k * (z0 - z3))
    if r == 3: return (x, R3[0](x), R3[1](x))
    if r == 4: y, z = _r4(x); return (x, y, z)
    if r in (5, 6) and x < 1601:          # on the wing: two lines a third and two thirds of the way from the crest (row 4) down to the
        # waist crease (row 7), standing a little out of the chord (the E46's wing rows): an even section, easing into the
        # door's belt and shoulder lines over its last 300 mm (the plate's belt line hugged the crest there: a thin band, tone patches)
        t = (r - 4) / 3.0; y4, z4 = _r4(x); k = 7.0 if r == 5 else 5.0
        wy = y4 + (R7[0](x) - y4) * t + 0.5 * k; wz = z4 + (R7[1](x) - z4) * t + 0.85 * k; R = (R5, R6)[r - 5]
        w = min(max((x - 1300.0) / 301.0, 0.0), 1.0); w = w * w * (3 - 2 * w); return (x, wy + (R[0](x) - wy) * w, wz + (R[1](x) - wz) * w)
    if r in (5, 6, 7): R = (R5, R6, R7)[r - 5]; return (x, R[0](x), R[1](x))
    if r == 8:
        if AF8[0] < x < AB8[0]: return ringpt(RING_F, ring_deg(RING_F, x))
        if QT8[0] < x < B68[0]: return ringpt(RING_R, ring_deg(RING_R, x))
        return (x, R7[0](x) - DROP[8], Z8(x))
    z = Z9(x) if r == 9 else Z10(x) if r == 10 else ZLOW[r]
    return (x, R7[0](x) - DROP[r], z)

# ------------------------------------------------------------------------------------------------ the face (front plate + FZ)
# the head lamp: inner end y 309 (foot) .. 338 (top) along the grille's slanted pillar, its top under the bonnet's edge,
# the outer end round to y 801; in plan its face runs X_HL(y) and leans back with RAKE (side plate), the wrapped end upright
X_HL = pl([(307, 100), (420, 127), (520, 156), (658, 238), (720, 272), (760, 310), (783, 355), (796, 405), (801, 450)])
RAKE = 0.42
def hlx(y, z): return X_HL(y) + RAKE * (z - 650) * min(max((790 - y) / 40, 0), 1)
def hp(y, z): return (hlx(y, z), y, z)
BLEAD = [(112.0, 0.0, 754.0), (118.0, 150.0, 755.0), (134.0, 300.0, 755.0), hp(420, 758), hp(540, 760), hp(656, 756)]          # the bonnet's leading edge
def blead_at(y):
    for a, b in zip(BLEAD, BLEAD[1:]):
        if a[1] <= y <= b[1]: return lerp(a, b, (y - a[1]) / (b[1] - a[1]))
    return BLEAD[-1]
LEAD = {3: hp(656, 756), 4: hp(731, 741), 5: hp(767, 714), 6: hp(788, 693), 7: hp(799, 671), 8: hp(801, 651)}          # the wing's leading edge round the lamp's outer end
HL_OUT = [hp(309, 636), hp(324, 694), blead_at(338), BLEAD[3], BLEAD[4], LEAD[3], LEAD[4], LEAD[5], LEAD[6], LEAD[7], LEAD[8],
          hp(790, 647), hp(770, 643), hp(735, 639), hp(640, 636), hp(540, 635), hp(420, 635)]          # inner foot, up, along the top, round the end, back along the foot
# the bowls (front plate + FZ): the reflector a rounded square (y 365..520, z 646..740), the second bowl the smoked
# projector's (y 548..660); (y, z, half width, half height, the floor's depth behind the opening, squareness)
HL_BOWLS = [(442.0, 693.0, 70.0, 42.0, 24.0, 0.45), (602.0, 693.0, 52.0, 40.0, 26.0, 1.0)]
HL_PLATE = 13.0          # the case's back plate behind the opening (FRL look: no contact shadow in a lamp, 147 §5-2; kept shallow as the E46's, glass to floor >= 25 mm)
HL_SPLIT = 672.0         # the corner lamp's section begins here
def hl_din(y):
    """into the car, square to the head lamp's face in plan: it turns with the corner"""
    e = 3.0; t = Vector((X_HL(y + e) - X_HL(y - e), 2 * e, 0)).normalized(); return Vector((t.y, -t.x, 0)).normalized()
G_OPEN = [(0.0, 750.0), (298.0, 750.0), (285.0, 720.0), (272.0, 690.0), (262.0, 673.0), (250.0, 664.0), (232.0, 661.0), (0.0, 661.0)]          # the grille's opening (y, z)
def gx(y, z): return 60.0 + 36.0 * (min(y, 300) / 300.0) ** 2 + RAKE * (z - 626)          # the grille panel's face in plan, leaning back as the lamps
FB_OUT = pl([(0, 12), (190, 17), (345, 40), (393, 52), (490, 82), (550, 104), (640, 150), (718, 205), (750, 235), (800, 300), (842, 420)])          # the bumper's face in plan
_FBSET = pl([(205, 90), (215, 22), (258, 6), (328, 0), (499, 2), (595, 18)])          # its profile: set back with height (the shelf at the top, the lip's tuck)
def fb_nx(y):
    e = 2.0; t = Vector((FB_OUT(y + e) - FB_OUT(max(y - e, 0.0)), 2 * e if y > 2 else e)).normalized(); return abs(t.y)
def fb_x(y, z): return FB_OUT(y) + _FBSET(z) * fb_nx(y)

# ------------------------------------------------------------------------------------------------ the tail (rear plate)
_TXC = pl([(697, 4500), (757, 4498), (835, 4480), (914, 4458), (962, 4450)])          # the tail's centre profile
def tp(y, z): return (_TXC(z) - 45.0 * (min(abs(y), 760) / 744.0) ** 2.5, y, z)
TE = {0: (0, 962), 1: (330, 960), 2: (450, 959), 3: (606, 958), 4: (634, 950), 5: (655, 935), 6: (718, 872), 7: (735, 790), 8: (740, 697)}          # (6: on the lamp housing's rounded outer corner, so the housing's outer side IS the corner column)          # the tail's corner column (y, z on the tail)
A_EDGE = [(300.0, 697.0), (300.0, 739.0), (347.0, 822.0), (394.0, 904.0), (606.0, 958.0)]          # the boot lid's rear face's edge, from the strip up to the deck's corner
H_OUT = [(516.0, 904.0), (645.0, 904.0), (690.0, 892.0), (718.0, 872.0), (735.0, 790.0), (737.0, 739.0)]          # the lamp housing's top and outer side
TL_LAMPS = [(432.0, 817.0), (600.0, 817.0)]; TL_R = 70.0
TL_BOX = [[(300.0, 739.0), (347.0, 822.0), (394.0, 904.0), (516.0, 904.0), (516.0, 739.0)], [(516.0, 739.0)] + H_OUT]
TL_OUTLINE = [(300.0, 697.0), (300.0, 739.0), (347.0, 822.0), (394.0, 904.0)] + H_OUT + [(740.0, 697.0)]          # the whole lamp unit (housings and strip)

# ------------------------------------------------------------------------------------------------ the columns (shut lines)
COLS = [('lead', {3: 281}), ('af', {3: 600, 4: 640, 7: 660}), ('ab', {0: 1250, 7: 1240}),
        ('br', {0: 1398, 1: 1410, 2: 1458, 3: 1560, 4: 1560, 5: 1545, 6: 1530, 7: 1490, 8: 1475, 10: 1480, 11: 1500}),          # rows 0..3: the bonnet's rear edge = the cowl strip's front, ~20 mm ahead of the windscreen's base
        ('sf', {0: 1420, 1: 1432, 2: 1480, 3: 1620, 4: 1601, 5: 1601, 6: 1585, 7: 1545, 8: 1531, 9: 1533, 10: 1540, 11: 1575}),
        ('sa', {0: 1530, 1: 1540, 2: 1570, 3: 1690, 4: 1680}), ('st', {0: 2075, 1: 2080, 2: 2082, 3: 2100, 4: 2125}),
        ('bp', {0: 2700, 3: 2705, 4: 2716, 5: 2782}),          # the black B-pillar trim's front edge (side plate: 2718 at its head, 2782 at the belt)
        ('dr', {0: 2790, 4: 2790, 5: 2860, 6: 2880, 7: 2893, 8: 2870, 9: 2835, 10: 2797, 11: 2715}),
        ('gt', {0: 3222, 1: 3232, 2: 3270, 3: 3290, 4: 3250, 5: 3290, 6: 3230, 8: 3200}),
        ('qt', {0: 3441}), ('b6', {0: 4034, 1: 4025, 2: 3990, 3: 3960, 7: 3941}), ('dk', {0: 4220}), ('bs', {0: 4405}), ('te', {0: 4450})]
CI = {n: i for i, (n, _) in enumerate(COLS)}
OVER = {('qt', 4): (3428.0, 716.0, 995.0)}          # the quarter glass's rear corner, cut off as its rounding is
for r_, z_ in zip((8, 9, 10, 11), (700, 505, 440, 336)): OVER[('bs', r_)] = (4405.0, R7[0](4405) - (2, 3, 5, 12)[r_ - 8], float(z_))          # the rear bumper's side seam (side plate)
def colx(c, r):
    d = COLS[CI[c]][1]; ks = sorted(d)
    if r <= ks[0]: return float(d[ks[0]])
    if r >= ks[-1]: return float(d[ks[-1]])
    for a, b in zip(ks, ks[1:]):
        if a <= r <= b: return d[a] + (d[b] - d[a]) * (r - a) / (b - a)
def _zfix(r, back, A):
    """a low row's point on an arch's edge (its height the row's)"""
    q = ring_at_z(A, pt(r, A[0] + (A[2] if back else -A[2]) * 0.8)[2], back); return (q[0], pt(r, q[0])[1], q[2])
def colpt(c, r):
    """a named column's point on row r"""
    if c == 'lead' and r in LEAD: return LEAD[r]
    if c == 'te': y, z = TE[min(r, 8)]; return tp(y, z)
    if (c, r) in OVER: return OVER[(c, r)]
    if c == 'af' and r == 8: return AF8
    if c == 'ab' and r == 8: return AB8
    if c == 'ab' and r >= 9: return _zfix(r, True, RING_F)
    if c == 'qt' and r == 8: return QT8
    if c == 'qt' and r >= 9: return _zfix(r, False, RING_R)
    if c == 'b6' and r == 8: return B68
    if c == 'b6' and r >= 9: return _zfix(r, True, RING_R)
    return pt(r, colx(c, r))

def segpt(cA, cB, r, s):
    """a point s of the way from column cA to cB on row r: x between the two columns' points, on the row; where a column's
    point is not the row's own (the lamp's outline, the tail's corner, a seam's corner) the difference fades out linearly
    across the segment; over an arch row 8 runs round the ring by angle"""
    a, b = colpt(cA, r), colpt(cB, r)
    if s <= 0: return a
    if s >= 1: return b
    if r == 8 and ((cA, cB) in (('af', 'ab'), ('qt', 'b6'))):
        A = RING_F if cA == 'af' else RING_R; d0 = ring_deg(A, a[0]); d1 = ring_deg(A, b[0]); return ringpt(A, d0 + (d1 - d0) * s)
    x = a[0] + (b[0] - a[0]) * s; q = pt(r, x); pa = pt(r, a[0]); pb = pt(r, b[0])
    return tuple(q[k] + (a[k] - pa[k]) * (1 - s) + (b[k] - pb[k]) * s for k in range(3))

def stations(cA, cB, rows, step=210.0, turn=14.0):
    """a segment's stations (s values, 0..1): curvature-driven (147 §6 T2), equal in cost along the busiest row"""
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
    def segs(s, c0, c1):
        i0 = s.cols.index(c0); return list(zip(s.cols[i0:s.cols.index(c1)], s.cols[i0 + 1:s.cols.index(c1) + 1]))
    def line(s, r, c0=None, c1=None):
        out = []
        for a, b in s.segs(c0 or s.cols[0], c1 or s.cols[-1]): out += [segpt(a, b, r, t) for t in s.S[(a, b)][:-1]]
        return out + [colpt(c1 or s.cols[-1], r)]
    def fill(s, p, r0, r1, c0, c1, mat, hint='out'):
        """the cells between rows r0..r1 and columns c0..c1; mat(row, column name) -> material or None"""
        for r in range(r0, r1):
            A, Bq = s.line(r, c0, c1), s.line(r + 1, c0, c1); seg = []
            for a, b in s.segs(c0, c1): seg += [a] * (len(s.S[(a, b)]) - 1)
            for k in range(len(A) - 1):
                m = mat(r, seg[k]) if callable(mat) else mat
                if m: p.face([A[k], A[k + 1], Bq[k + 1], Bq[k]], m, hint)
    def coarse_line(s, r, c0=None, c1=None, every=2):
        out = []
        for a, b in s.segs(c0 or s.cols[0], c1 or s.cols[-1]):
            T = s.S[(a, b)]; n = len(T) - 1; out += [segpt(a, b, r, T[k]) for k in sorted(set(list(range(0, n, every)) + [n]))[:-1]]
        return out + [colpt(c1 or s.cols[-1], r)]
    def cells(s, r0, r1, c0, c1, every=2, fine_top=True, fine_bot=False):
        """a flat panel's cells at a coarser spacing along the car (147 §7): every `every`-th station (the named columns
        always); on the top row (fine_top) or the bottom row (fine_bot) the skipped stations kept (no T-junction). -> [(points, column, row)]"""
        out = []
        for a, b in s.segs(c0, c1):
            T = s.S[(a, b)]; n = len(T) - 1; keep = sorted(set(list(range(0, n, every)) + [n]))
            for r in range(r0, r1):
                for k0, k1 in zip(keep, keep[1:]):
                    top = [segpt(a, b, r, T[k]) for k in (range(k0, k1 + 1) if (fine_top and r == r0) else (k0, k1))]
                    bot = [segpt(a, b, r + 1, T[k]) for k in (range(k1, k0 - 1, -1) if (fine_bot and r == r1 - 1) else (k1, k0))]
                    out += [(q, a, r) for q in split_cell(top, bot)]
        return out
def split_cell(top, bot):
    """a cell with extra points on one long edge (top: left to right, bot: right to left), as clean faces"""
    if len(top) == 2 and len(bot) == 2: return [top + bot]
    if len(top) == 2: return [list(reversed(q)) for q in split_cell(bot, top)]
    if len(bot) != 2: return [top + bot]
    h = len(top) // 2; R_, L_ = bot
    out = [[top[i], top[i + 1], L_] for i in range(h)] + [[top[i], top[i + 1], R_] for i in range(h, len(top) - 1)]
    return out + [[top[h], R_, L_]]

ROUND = {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8, 'tl': 12, 'lens': (1.0, 0.6, 0.24)}

def lens_grid(p, loop, din, crown, face=None, mat='lens', rings=None):
    """one smooth crowned lens (147 §5-2): rings of the edge loop scaled to its middle, kept on the lamp's curved face
    (face(y, z) -> x), each lifted out by crown * (1 - k^2); closed by a small cap; no fan, no pyramid"""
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

def box(p, x0, x1, y0, y1, z0, z1, mat, skip=()):
    """an axis box's faces looking out ('x0' .. 'z1' left out); on a mirrored part a face on y 0 disappears by itself"""
    F = {'x0': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)), 'x1': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
         'y0': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)), 'y1': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
         'z0': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)), 'z1': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))}
    for k, (q, h) in F.items():
        if k not in skip: p.face(q, mat, h)
def poly_fill(p, pts, mat, hint, plane=(1, 2)):
    """a flat-ish polygon (points in order) as triangles from its 2D outline in two of its numbers"""
    from mathutils.geometry import tessellate_polygon
    for t in tessellate_polygon([[Vector((q[plane[0]], q[plane[1]], 0)) for q in pts]]): p.face([pts[i] for i in t], mat, hint)

# ================================================================================================ THE BASE CHASSIS
CH_COLS = ['br', 'sf', 'sa', 'st', 'bp', 'dr', 'gt', 'qt', 'b6', 'dk', 'bs', 'te']
_G = {}
def G_line(r, c0, c1):
    if 'g' not in _G: _G['g'] = Grid(CH_COLS, [0, 3, 4, 5])
    return _G['g'].line(r, c0, c1)
def chassis():
    """the body with every bolt-on part off: its skin where no part covers it, its fixed glass, and its structure"""
    body = Part('body'); ws = Part('ws'); rs = Part('rs'); qg = Part('qg')
    G = Grid(CH_COLS, [0, 3, 4, 5]); _G['g'] = G; I = lambda c: G.cols.index(c)
    def put(mat_of, r0, r1, c0, c1):
        for r in range(r0, r1):
            A, Bq = G.line(r, c0, c1), G.line(r + 1, c0, c1); seg = []
            for a, b in G.segs(c0, c1): seg += [a] * (len(G.S[(a, b)]) - 1)
            for k in range(len(A) - 1):
                m = mat_of(r, seg[k])
                if not m: continue
                q = [A[k], A[k + 1], Bq[k + 1], Bq[k]]
                if m == 'ws': ws.face(q, 'glass')
                elif m == 'rs': rs.face(q, 'glass')
                elif m == 'qg': qg.face(q, 'glass')
                else: body.face(q, m)
    put(lambda r, c: 'rubber' if I(c) < I('sf') else 'ws', 0, 3, 'br', 'st')          # the cowl strip (the windscreen frame's rubber), the windscreen
    for q, _, _ in G.cells(0, 3, 'st', 'gt', fine_top=False, fine_bot=True): body.face(q, 'paint')          # the roof: every other station
    put(lambda r, c: 'rs' if r < 2 else 'paint', 0, 3, 'gt', 'b6')          # the rear window (rows 0..2), the C-pillar's strip beside it
    put(lambda r, c: 'paint', 3, 4, 'br', 'te')          # the A-pillar's foot and the pillar, the roof rail, the C-pillar, the deck's side strip
    put(lambda r, c: 'paint', 4, 5, 'br', 'sf')          # the A-pillar foot's lower corner between the wing's end and the door (rows 4 and 5 close up there)
    put(lambda r, c: 'qg' if I(c) < I('qt') else 'paint', 4, 5, 'dr', 'te')          # the quarter glass, the sail behind it
    put(lambda r, c: 'paint', 5, 7, 'dr', 'te')
    for q, _, _ in G.cells(7, 8, 'dr', 'qt') + G.cells(7, 8, 'b6', 'te'): body.face(q, 'paint')
    put(lambda r, c: 'paint', 7, 8, 'qt', 'b6')          # over the rear arch: every station (the ring)
    for q, _, _ in G.cells(8, 11, 'dr', 'qt', fine_top=False): body.face(q, 'paint')
    put(lambda r, c: 'paint', 8, 11, 'b6', 'bs')          # behind the rear arch down to the sill line
    # ---- the fixed glass: each opening's faces a pane sunk in its seal (147 §5-10: the windscreen's frame one dark rubber
    # band, sides 46, base 66, header 52, the cowl strip in front of it the same rubber; side and rear seals 28..32)
    OFFC = lambda e: not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05)
    def ws_seal(e):
        a, b = e.verts[0].co, e.verts[1].co
        if abs(b.y - a.y) < abs(b.x - a.x): return 46.0
        return 66.0 if (a.x + b.x) / 2 < 1700 else 52.0
    for src, seal, sm in ((ws, ws_seal, 'rubber'), (rs, 32, 'rubber'), (qg, 28, 'dark')):
        g, s = CB.glass_and_seal(list(src.bm.faces), seal=seal, recess=4, thick=0, glass='glass', seal_mat=sm, e_pred=OFFC); CB.join(body.bm, g); CB.join(body.bm, s); g.free(); s.free()
    st = Part('body_struct')
    tail_panel(body, st)
    lamp_buckets(st)
    structure(st)
    return body, st

def tail_panel(body, st):
    """the tail panel above the lamp housings, between the boot lid's edge and the quarter's corner column; the lamp
    units' buckets (dark trays behind their outlines: what is seen with a lamp off)"""
    E = [colpt('te', r) for r in range(9)]
    top = [tp(*A_EDGE[3]), E[3], E[4], E[5], E[6]]          # E[6] is the housing's outer top corner (718, 872)
    low = [tp(*q) for q in H_OUT[:3]][::-1]          # (690, 892) .. (516, 904)
    poly_fill(body, top + low, 'paint', (1, 0.3, 0.3))
    # the bucket: the unit's outline taken 40 mm back into the car
    R0 = [tp(*q) for q in TL_OUTLINE]; R1 = [(q[0] - 40, q[1] - (10 if q[1] > 640 else 0), q[2]) for q in K.inset(R0, 6.0)]; c = mid(R0)
    K.bands(st, [R0, R1], ['dark'], lambda m: tuple(Vector(c) - Vector(m))); poly_fill(st, R1, 'dark', (1, 0, 0))

def lamp_buckets(st):
    """the head lamp's bucket: its outline taken 70 mm back into the car, a back wall (seen with the lamp off)"""
    O = HL_OUT; din = lambda q: hl_din(q[1]); R1 = [tuple(Vector(q) + din(q) * 70) for q in K.inset(O, 4.0)]; c = mid(O)
    K.bands(st, [O, R1], ['dark'], lambda m: tuple(Vector(c) - Vector(m)))
    poly_fill(st, R1, 'dark', (-1, 0.2, 0))

def structure(b):
    """the chassis behind the parts (147 §4 C2..C6). Left half (the body is mirrored). Paint = body colour (pressed steel),
    dark = black plastic / shadowed boxes, painted.alu = the beams, painted.core = a core's face"""
    # ---- front: the intercooler (turbo car, 147 C2) behind the intake, the bumper beam over it on crash cans to the rails (EST sections)
    box(b, 112, 170, 0, 335, 336, 496, 'painted.core', skip=('x1', 'z0'))                         # the intercooler's core (fins painted)
    box(b, 112, 170, 335, 390, 330, 504, 'painted.alu', skip=('z0',))                           # its end tank, the pipe's start behind
    box(b, 170, 300, 340, 380, 420, 470, 'painted.alu', skip=('x0',))
    box(b, 190, 232, 0, 610, 512, 590, 'painted.alu', skip=('z0',))                                # the bumper beam (reinforcement), across the car
    box(b, 232, 330, 380, 470, 500, 580, 'painted.alu', skip=('x0', 'z0'))                         # the crash can
    box(b, 330, 1400, 380, 470, 300, 440, 'paint', skip=('x1', 'z0'))                              # the frame rail (to the firewall)
    box(b, 300, 330, 380, 470, 300, 500, 'paint', skip=('x1', 'z0'))                               # the rail's end plate
    box(b, 200, 232, 400, 450, 300, 335, 'dark', skip=('z0', 'x1'))                                # the tow eye's boss
    # the radiator support: posts, top bar (latch) under the bonnet's front, bottom bar, the core and the fan's shroud
    box(b, 360, 400, 470, 560, 260, 700, 'painted.plastic', skip=('z0', 'z1'))
    box(b, 340, 450, 0, 680, 700, 735, 'painted.plastic', skip=('z0',))
    box(b, 360, 400, 0, 560, 230, 270, 'painted.plastic', skip=('z0',))
    box(b, 400, 420, 0, 470, 270, 700, 'painted.core', skip=('x1', 'z0', 'z1'))
    box(b, 420, 520, 0, 470, 270, 700, 'dark', skip=('x0', 'z0'))
    # ---- the engine bay: a closed dark box (floor, walls); its sides the inner fenders (body colour above the rail)
    b.face([(460, 0, 200), (1400, 0, 200), (1400, 640, 200), (460, 640, 200)], 'dark', (0, 0, 1))
    b.face([(460, 640, 200), (1400, 640, 200), (1400, 640, 440), (460, 640, 440)], 'dark', (0, -1, 0))
    apron = [(460, 640, 440), (1400, 640, 440), (1400, 690, 900), (1100, 690, 870), (800, 680, 810), (560, 665, 740)]
    b.face(apron, 'paint', (0, -1, 0.3))
    rail = [(x, R3[1](x) - 46.0) for x in (560, 800, 1050, 1300, 1450)]          # the apron rail the wing bolts to (EST section): 46 under the shut line all along (at a fixed 880 it stood through the bonnet's edge)
    for (xa, za), (xb, zb) in zip(rail, rail[1:]):
        b.face([(xa, 640, za), (xb, 640, zb), (xb, 700, zb), (xa, 700, za)], 'paint', (0, 0, 1)); b.face([(xa, 640, za - 50), (xb, 640, zb - 50), (xb, 640, zb), (xa, 640, za)], 'paint', (0, -1, 0))
    sp = [(880, 560, 860), (1040, 560, 860), (1060, 640, 850), (1060, 700, 770), (860, 700, 770), (860, 640, 850)]          # the strut tower's top (EST height)
    b.face(sp, 'paint', (0, 0, 1)); b.face([(860, 640, 440), (1060, 640, 440), (1060, 640, 850), (860, 640, 850)], 'paint', (0, -1, 0))
    for a, c in zip(sp, sp[1:] + sp[:1]): b.face([a, c, (c[0], min(c[1], 640.0), 640), (a[0], min(a[1], 640.0), 640)], 'paint', tuple(Vector(mid([a, c])) - Vector((960, 640, 640))))
    # the firewall (dark) from the bay's floor to the cowl, the plenum box under the cowl strip
    b.face([(1400, 0, 200), (1400, 700, 200), (1400, 720, 940), (1400, 0, 970)], 'dark', (-1, 0, 0))
    box(b, 1380, 1460, 0, 660, 940, 972, 'dark', skip=('z1', 'y0', 'z0'))
    b.face([(1380, 0, 972), (1460, 0, 972), (1460, 660, 972), (1380, 660, 972)], 'dark', (0, 0, 1))
    # the head lamps' bucket backs on the support, the bay's front under the latch bar
    b.face([(330, 300, 600), (330, 720, 600), (330, 720, 700), (330, 300, 700)], 'painted.plastic', (-1, 0, 0))
    # the front wheel well: the liner's inner wall (beside the engine bay), dark
    xc, zc, r0 = RING_F; r = (r0 - LIP - 3) * 0.96
    arc = [(xc - r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    b.face([(x, 645, z) for x, z in arc] + [(arc[-1][0], 645, 200), (arc[0][0], 645, 200)], 'dark', (0, 1, 0))
    # ---- the doors' openings: the hinge post behind the wing's rear edge, the B-pillar's jamb, the sill's step
    hp_ = [colpt('sf', r) for r in range(5, 12)]
    for a, c in zip(hp_, hp_[1:]): b.face([(a[0] - 4, a[1] - 3, a[2]), (c[0] - 4, c[1] - 3, c[2]), (c[0] - 4, 700, c[2]), (a[0] - 4, 700, a[2])], 'paint', (1, 0, 0))
    bp_ = [colpt('dr', r) for r in range(5, 12)]
    for a, c in zip(bp_, bp_[1:]): b.face([(a[0] + 4, a[1] - 3, a[2]), (c[0] + 4, c[1] - 3, c[2]), (c[0] + 4, 700, c[2]), (a[0] + 4, 700, a[2])], 'paint', (-1, 0, 0))
    s0, s1 = colpt('sf', 11), colpt('dr', 11)
    b.face([(s0[0], 826, 332), (s1[0], 826, 332), (s1[0], 690, 336), (s0[0], 690, 336)], 'painted.scuff', (0, 0, 1))          # the sill's top (the step)
    # ---- the sill (rocker) under the skirt: body colour, down to the floor
    a6 = colpt('ab', 11)[0] + 10; q2 = colpt('qt', 11)[0] - 10
    b.face([(a6, 826, 332), (q2, 826, 332), (q2, 826, 200), (a6, 826, 200)], 'paint', (0, 1, 0))
    b.face([(a6, 826, 200), (q2, 826, 200), (q2, 700, 200), (a6, 700, 200)], 'dark', (0, 0, -1))
    # ---- the underbody: one dark floor, nose to tail, between the sills
    b.face([(330, 0, 200), (4320, 0, 200), (4320, 640, 200), (330, 640, 200)], 'dark', (0, 0, -1))          # (kept inside the bumpers' tucked feet: seen from above behind the car it showed as a black slab)
    # ---- the cabin box (dark) round the interior kit (n33v4_interior: floor 270): floor, the dash's wall, the quarter's
    # inner wall, the wall behind the rear seat, the deck under the parcel shelf (above the belt the shell's own inside)
    b.face([(1400, 0, 220), (3290, 0, 220), (3290, 790, 220), (1400, 790, 220)], 'dark', (0, 0, 1))
    b.face([(3290, 0, 220), (3290, 780, 220), (3290, 720, 960), (3290, 0, 960)], 'dark', (-1, 0, 0)); b.face([(3290, 0, 960), (3290, 720, 960), (4000, 560, 1020), (4030, 0, 1022)], 'dark', (0, 0, 1))
    b.face([(2890, 790, 220), (3290, 780, 220), (3290, 720, 960), (2890, 728, 950)], 'dark', (0, -1, 0))
    # ---- the rear wheel's tub: from the arch liner's end in to y 330, its top flat at z 710 (the multilink's space clear)
    xc, zc, r0 = RING_R; r = (r0 - LIP + 5) * 0.97; y0, y1, ztop, zlow = 632.0, 330.0, 710.0, 200.0
    arc = [(xc - r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]; xl, xr = arc[0][0], arc[-1][0]
    b.face([(xl, y0, ztop), (xr, y0, ztop)] + [(x, y0, z) for x, z in reversed(arc)], 'dark', (0, 1, 0))
    prof = [(xl, zlow), (xl, ztop), (xr, ztop), (xr, zlow)]
    for (xa, za), (xb, zb) in zip(prof, prof[1:]): b.face([(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], 'dark', (xc - (xa + xb) / 2, 0, zc - (za + zb) / 2))
    b.face([(x, y1, z) for x, z in prof], 'dark', (0, 1, 0))
    # ---- the boot: its gutter under the lid's edge (a channel along the shut line), the tub, the rear panel's inside
    gl = G_line(3, 'b6', 'te')[:-1]
    for a, c in zip(gl, gl[1:]):
        b.face([(a[0], a[1] - 4, a[2] - 2), (c[0], c[1] - 4, c[2] - 2), (c[0], c[1] - 4, c[2] - 34), (a[0], a[1] - 4, a[2] - 34)], 'paint', (0, 1, 0))
        b.face([(a[0], a[1] - 4, a[2] - 34), (c[0], c[1] - 4, c[2] - 34), (c[0], c[1] - 30, c[2] - 34), (a[0], a[1] - 30, a[2] - 34)], 'paint', (0, 0, 1))
    b.face([(4060, 0, 560), (4440, 0, 560), (4440, 560, 560), (4060, 580, 560)], 'painted.carpet', (0, 0, 1))          # the boot floor (EST height)
    b.face([(4060, 580, 560), (4440, 560, 560), (4400, 560, 960), (4060, 580, 990)], 'painted.carpet', (0, -1, 0))
    b.face([(4060, 0, 560), (4060, 580, 560), (4060, 580, 995), (4060, 0, 1022)], 'painted.carpet', (1, 0, 0))
    # ---- rear: the rear panel under the lid's opening (seen with the lid or the bumper off), the beam (EST), the rails' ends
    zt = 690.0; xr_ = tp(0, zt)[0] - 6
    b.face([(4440, 0, 560), (4440, 560, 560), (xr_ - 4, 560, zt), (xr_, 0, zt)], 'paint', (-1, 0, 0.4))          # the boot's back wall up to the opening's lower lip
    b.face([(xr_, 0, zt), (xr_ - 4, 560, zt), (xr_ - 4, 560, 330), (xr_, 0, 330)], 'paint', (1, 0, 0))            # the rear panel (seen with the bumper off)
    b.face([(xr_ - 4, 560, zt), (4440, 742, zt), (4440, 742, 330), (xr_ - 4, 560, 330)], 'paint', (1, 0.6, 0))
    box(b, xr_, xr_ + 50, 0, 560, 470, 570, 'painted.alu', skip=('z0',))
    box(b, 4380, xr_, 380, 470, 330, 450, 'paint', skip=('x0', 'z0', 'z1'))
    b.face([(xr_, 0, 330), (xr_ - 4, 560, 330), (4440, 742, 330), (3990, 742, 330), (3990, 0, 330)], 'dark', (0, 0, -1))
    b.face([(4405, 752, 700), (4440, 742, 700), (4440, 742, 330), (4405, 752, 330)], 'paint', (0, 1, 0))          # the quarter's corner behind the bumper's side
    # ---- the front corner behind the bumper's side: a dark splash shield from the wing's foot to the arch
    b.face([(450, 700, 640), (640, 790, 640), (640, 790, 230), (450, 700, 230)], 'dark', (-0.3, 1, 0))

# ================================================================================================ THE PARTS
def fender():
    """the front wing (left): its top band from the bonnet's shut line (row 3) to the crest, down to the bumper's seam and
    the arch, behind the arch to the door's bottom"""
    p = Part('fender_L', mirror=False); G = Grid(['lead', 'af', 'ab', 'br', 'sf'], [3, 4, 7, 8], step=180)
    G.fill(p, 3, 5, 'lead', 'br', 'paint'); G.fill(p, 5, 8, 'lead', 'sf', 'paint'); G.fill(p, 8, 11, 'ab', 'sf', 'paint')          # (rows 4 and 5 meet at the door's front top corner: band 4-5 ends at br, no sliver)
    return p
def door():
    """the door (left): the outer skin from the glass's top to its bottom: the glass (its front corner the mirror's dark sail,
    its rear the black B-pillar trim), the skin below the belt, the inner skin (the door card is the interior kit's)"""
    p = Part('door_L', mirror=False, hinge='doorL'); G = Grid(['sf', 'sa', 'st', 'bp', 'dr'], [4, 5, 6, 11])
    gl = Part('_dg')
    G.fill(gl, 4, 5, 'sa', 'bp', 'glass')
    G.fill(p, 4, 5, 'sf', 'sa', 'painted.seal'); G.fill(p, 4, 5, 'bp', 'dr', 'painted.seal')
    G.fill(p, 5, 7, 'sf', 'dr', 'paint')
    for q, _, _ in G.cells(7, 11, 'sf', 'dr'): p.face(q, 'paint')
    g, s = CB.glass_and_seal(list(gl.bm.faces), seal=28, recess=4, thick=0, glass='glass', seal_mat='dark'); CB.join(p.bm, g); CB.join(p.bm, s); g.free(); s.free()
    out = G.line(5) + [colpt('dr', r) for r in range(6, 12)] + G.coarse_line(11)[-2::-1] + [colpt('sf', r) for r in range(10, 5, -1)]
    inner(p, out, (0, -110, 0), (0, -16, 0))
    return p
def skirt():
    p = Part('skirt_L', mirror=False); G = Grid(['ab', 'sf', 'dr', 'qt'], [11], step=260)
    G.fill(p, 11, 13, 'ab', 'qt', lambda r, c: 'paint' if r == 11 else 'painted.plastic'); return p

def inner(part, loop, off, rim0, front=None):
    """a panel's inner skin (dark): the loop's ring moved by rim0 (its edge face) and by off (the inner panel)"""
    O_ = lambda q: front[1] if front and q[0] < front[0] else off; R_ = lambda q: front[2] if front and q[0] < front[0] else rim0
    a = [tuple(q[k] + R_(q)[k] for k in range(3)) for q in loop]; bb = [tuple(q[k] + O_(q)[k] for k in range(3)) for q in loop]; c = mid(loop)
    bb = [tuple((q[k] + (c[k] + off[k] - q[k]) * 0.04) if not (k == 1 and abs(q[1]) < 0.01) else 0.0 for k in range(3)) for q in bb]
    poly_fill(part, bb, 'dark', tuple(off), plane=(0, 2) if abs(off[1]) > abs(off[2]) else (0, 1))
    for k in range(len(loop)):
        q = [a[k], a[(k + 1) % len(a)], bb[(k + 1) % len(a)], bb[k]]; m = mid(q)
        if abs(q[0][1]) < 0.01 and abs(q[1][1]) < 0.01: continue
        part.face(q, 'dark', tuple(m[i] - c[i] - off[i] * 0.5 for i in range(3)))

# ---- the bonnet: its own grid; each section from the centre line (x0) to its shut point on row 3, bowed back toward it
_BX0 = pl([(281, 112), (380, 250), (520, 420), (640, 640), (870, 870), (1050, 1050), (1250, 1250), (1560, 1398)])          # the section's centre x by its shut point's x (side plate)
BT = [0.0, 0.229, 0.457, 0.640, 0.823, 1.0]          # across it: shares of the way to its shut line
def cowl_pt(y):
    """the cowl strip's front edge (the 'br' column rows 0..3) at half-width y"""
    P = [colpt('br', r) for r in range(4)]
    for a, b in zip(P, P[1:]):
        if y <= b[1]: return lerp(a, b, max(0.0, (y - a[1]) / (b[1] - a[1])))
    return P[-1]
def bon_col(s, last=False):
    """the bonnet's section ending at shut point s (on row 3); last: the rear edge, on the cowl strip's front line 3 mm under it"""
    if last: return [(q[0], q[1], q[2] - 3) for q in (cowl_pt(s[1] * t) for t in BT[:-1])] + [(s[0], s[1], s[2] - 3)]
    x0 = _BX0(s[0]); z0 = Z0(x0)
    return [(x0 + (s[0] - x0) * t ** 2.2, s[1] * t, z0 + (s[2] - z0) * t * t) for t in BT[:-1]] + [s]
def bonnet_grid(step=130.0):
    G = Grid(['lead', 'af', 'ab', 'br'], [3], step=step); L = G.line(3)
    return [list(BLEAD)] + [bon_col(q) for q in L[1:-1]] + [bon_col(L[-1], True)]
def bonnet():
    """147 §5-5: one smooth group (no creases), its leading edge over the grille and the lamps, its rear edge tucked 3 mm
    under the cowl strip all across, a dark inner frame"""
    p = Part('bonnet', hinge='bonnet'); BG = bonnet_grid(); p.grid(BG, 'paint', (0, 0, 1))
    bl_ = [g[0] for g in BG] + [BG[-1][k] for k in range(1, len(BT))] + [g[-1] for g in BG[-2::-1]] + [BG[0][k] for k in range(len(BT) - 2, 0, -1)]
    inner(p, bl_, (0, 0, -36), (0, 0, -14), (400, (60, 0, -16), (10, 0, -6)))
    return p

def grille():
    """the grille (147 §5-3): the body-colour band round it (the slanted pillar to the lamp's inner end, the strip under it
    down to the bumper's top), the opening sunk 42 mm, dark walls, the mesh painted on its floor, a plain shield plate
    (no lettering) 8 mm off the mesh"""
    p = Part('grille'); F = lambda y, z: (gx(y, z), y, z)
    band = [F(0.0, 626.0), F(150.0, 626.0), hp(309, 630), HL_OUT[0], HL_OUT[1], HL_OUT[2]] + [F(y, z) for y, z in G_OPEN[1:]]
    poly_fill(p, band, 'paint', (-1, 0.1, 0))
    O = [F(y, z) for y, z in G_OPEN]; c = mid(O); Fl = [(q[0] + 42, q[1] * 0.97, q[2] + (2 if q[2] < 700 else -2)) for q in O]
    for k in range(len(O) - 1): a, b = O[k], O[k + 1]; m = mid([a, b]); p.face([a, b, Fl[k + 1], Fl[k]], 'dark', (0, c[1] - m[1] if abs(a[2] - b[2]) > 5 else 0, c[2] - m[2]))
    p.face(Fl, 'painted.grille', (-1, 0, 0))
    E = [(0, 725), (20, 725), (32, 718), (35, 700), (33, 672), (26, 658), (14, 653), (0, 652)]
    p.face([(gx(0, z) + 34, y, z) for y, z in E], 'painted.emblem', (-1, 0, 0))
    return p

def head_lamp():
    """the head lamp assembly (147 §5-2, left): the case's mouth 1.5 mm inside the outline, a dark bezel 6 mm, the case wall
    back to a back plate, two shallow bowls (the reflector's rounded square, the smoked second bowl; a cone to a flat floor),
    the corner lamp's section; one separate smooth lens over all of it, crowned 8 mm, its edge on the face"""
    from mathutils.geometry import tessellate_polygon
    p = Part('headlamp_L', mirror=False); n = ROUND['lamp']; O = HL_OUT; din = lambda q: hl_din(q[1]); C = mid(O)
    back = lambda q, d: tuple(Vector(q) + din(q) * d)
    M0 = [back(q, 1.0) for q in K.inset(O, 1.5)]; R1 = [back(q, HL_PLATE) for q in K.inset(O, 8.0)]
    K.bands(p, [M0, R1], ['painted.bezel'], lambda m: tuple(Vector(C) - Vector(m)))
    holes = []
    for bi, (yc, zc, ry, rz, deep, sq) in enumerate(HL_BOWLS):
        d = hl_din(yc); c = Vector(hp(yc, zc)) + d * HL_PLATE; u = Vector((-d.y, d.x, 0)).normalized()
        def loop(sc, off):
            out = []
            for k in range(n):
                a = 2 * math.pi * (k + 0.5) / n; ca, sa = math.cos(a), math.sin(a)
                if sq < 1: ca, sa = math.copysign(abs(ca) ** sq, ca), math.copysign(abs(sa) ** sq, sa)
                out.append(tuple(c + u * (-ry * sc * ca) + Vector((0, 0, rz * sc * sa)) + d * off))
            return out
        h = loop(1.0, 0.0); fl = loop(0.62, deep - HL_PLATE)
        holes.append(h); K.bands(p, [h, fl], ['painted.bowlwall'], lambda m, c=c, d=d: tuple(c - Vector(m) - d * 15)); p.face(fl, 'painted.' + ('bowl', 'proj')[bi], tuple(-d))
    main = K.clip(R1, 1, None, HL_SPLIT); corner = K.clip(R1, 1, HL_SPLIT, None); v3 = main + holes[0] + holes[1]; flat = lambda L: [Vector((q[1], q[2], 0)) for q in L]
    for t in tessellate_polygon([flat(main), flat(holes[0]), flat(holes[1])]): p.face([v3[i] for i in t], 'painted.hlcase', (-1, 0.2, 0))
    ci = [tuple(q) for q in K.inset(corner, 14.0)]          # the corner lamp: a clear rim round a soft amber blob
    K.bands(p, [corner, ci], ['painted.corner'], lambda m: (-0.6, 0.8, 0)); p.face(ci, 'painted.amber', (-0.6, 0.8, 0))
    E = [back(q, 2.0) for q in K.inset(O, 3.0)]
    lens_grid(p, E, din, 8.0, lambda y, z: hlx(y, z))
    return p

def t_out(y, z):
    """the tail's outward normal there"""
    e = 2.0; a = Vector(tp(y + e, z)) - Vector(tp(y - e, z)); b = Vector(tp(y, z + e)) - Vector(tp(y, z - e)); n = a.cross(b).normalized()
    return n if n.x > 0 else -n
def _hit(c, a, poly):
    """where a ray from c at angle a (degrees, in the (y, z) plane) leaves the closed polygon"""
    d = (math.cos(math.radians(a)), math.sin(math.radians(a))); best = None
    for p_, q in zip(poly, poly[1:] + poly[:1]):
        ex, ez = q[0] - p_[0], q[1] - p_[1]; den = d[0] * ez - d[1] * ex
        if abs(den) < 1e-9: continue
        t = ((p_[0] - c[0]) * ez - (p_[1] - c[1]) * ex) / den; u = ((p_[0] - c[0]) * d[1] - (p_[1] - c[1]) * d[0]) / den
        if t > 0 and -1e-6 <= u <= 1 + 1e-6 and (best is None or t < best): best = t
    return (c[0] + d[0] * best, c[1] + d[1] * best)
def tail_lamp():
    """the tail lamp unit (147 §5-2, left): the body-colour housing (a box round each round lamp, quads from the box out to
    the lamp's round hole, paired by angle: no zipper), each lamp a dark bezel ring, a red cup 24 mm deep and a crowned lens;
    the smoked strip under them a painted plate 3 mm behind a flat lens"""
    p = Part('taillamp_L', mirror=False); n = ROUND['tl']
    for (yc, zc), bx in zip(TL_LAMPS, TL_BOX):
        angs = sorted(set([360.0 * k / n for k in range(n)] + [math.degrees(math.atan2(q[1] - zc, q[0] - yc)) % 360 for q in bx]))
        B3 = [tp(*_hit((yc, zc), a, bx)) for a in angs]
        h3 = [tp(yc + TL_R * math.cos(math.radians(a)), zc + TL_R * math.sin(math.radians(a))) for a in angs]
        K.bands(p, [B3, h3], ['paint'], lambda m: tuple(t_out(m[1], m[2])))
        A = t_out(yc, zc); c = Vector(tp(yc, zc)); sc = lambda L, s_, o: [tuple(c + (Vector(q) - c) * s_ - A * o) for q in L]
        b1 = sc(h3, 0.92, 4); b2 = sc(h3, 0.70, 24)
        K.bands(p, [h3, b1], ['painted.bezel'], lambda m: tuple(c - Vector(m) + A * 20)); K.bands(p, [b1, b2], ['painted.tlwall'], lambda m: tuple(c - Vector(m) + A * 20)); p.face(b2, 'painted.tlred', tuple(A))
        circ = [tp(yc + (TL_R - 3) * math.cos(2 * math.pi * k / n), zc + (TL_R - 3) * math.sin(2 * math.pi * k / n)) for k in range(n)]
        lens_grid(p, [tuple(Vector(q) - A * 1.0) for q in circ], lambda q, A=A: -A, 5.0, None, 'lens', (1.0, 0.5) if n < 14 else (1.0, 0.6, 0.25))
    S = [tp(300, 739), tp(737, 739), tp(740, 697), tp(300, 697)]
    A = t_out(520, 718); Sb = [tuple(Vector(q) - A * 3) for q in K.inset(S, 1.5)]
    K.bands(p, [S, Sb], ['dark'], lambda m: tuple(Vector(mid(S)) - Vector(m))); p.face(Sb, 'painted.strip', tuple(A))
    p.face([tuple(Vector(q) + A * 0.5) for q in K.inset(S, 2.5)], 'lens', tuple(A))
    return p

def boot():
    """the boot lid: its own grid over the deck (rows 0..3 from its front shut line back), its rear face down between the
    lamp units to the strip (the garnish a pad 3 mm proud at its foot), its inner skin"""
    p = Part('boot', hinge='boot'); G = Grid(['b6', 'dk', 'te'], [0, 3], step=190); G.fill(p, 0, 3, 'b6', 'te', 'paint')
    E = [colpt('te', r) for r in range(4)]; rows = [904.0, 822.0, 739.0, 697.0]; ed = dict((z, y) for y, z in A_EDGE)
    C = [[E[0]] + [tp(0.0, z) for z in rows]]
    for share, top in ((330 / 606, E[1]), (450 / 606, E[2]), (1.0, E[3])):
        C.append([top] + [tp(ed[z] * share, z) for z in rows])
    p.grid([c[:4] for c in C], 'paint', (1, 0, 0.38))
    p.pocket([c[3:5] for c in C], 0, 3, 0, 1, [(-3, 0.0, 'paint'), (0, 0.02, 'paint')], tuple(-v for v in t_out(150, 718)), 'paint', (1, 0, 0.38))          # the garnish
    tl = G.line(0) + [colpt('te', r) for r in (1, 2, 3)] + G.line(3)[-2::-1] + [colpt('b6', r) for r in (2, 1)]
    inner(p, tl, (0, 0, -34), (0, 0, -14))
    return p

def fillet(poly, radii, step=60.0, arc=(3, 5)):
    """a closed (y, z) polygon with each corner k rounded by radii[k] (0: sharp)"""
    n = len(poly); out = []; P = [Vector((q[0], q[1])) for q in poly]; T = []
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
    """147 §5 common: a hole with a ROUND outline in a grid (the E46 v3 method): the block of cells [i0, i1) x [j0, j1) left
    out, its border loop and the outline paired square to the outline (quads, no slivers), the cells outside taking the
    border's new points (extras); then the walls (steps: depth, inset, material) along d and the floor. A block on the
    centre line is a half hole"""
    ring_ = [(i, j0) for i in range(i0, i1)] + [(i1, j) for j in range(j0, j1)] + [(i, j1) for i in range(i1, i0, -1)] + [(i0, j) for j in range(j1, j0, -1)]
    Bp = [Vector(G[i][j]) for i, j in ring_]; half = i0 == 0 and abs(G[0][j0][1]) < 0.01
    O = [Vector((xs(y, z), y, z)) for y, z in outline]; cy = sum(v.y for v in O) / len(O); cz = sum(v.z for v in O) / len(O)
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
        if u * L_ < 14.0: u = 0.0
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
        if ins is not None and 1e-4 < ins[1] < 1 - 1e-4: extras.setdefault((ring_[ins[0]], ring_[(ins[0] + 1) % nb]), []).append((ins[1], tuple(b_)))
        elif ins is not None: kk = ins[0] if ins[1] <= 1e-4 else (ins[0] + 1) % nb; b_ = Bp[kk].copy()
        if half and abs(b_.y) < 0.01: o_.y = 0.0
        if BB and (b_ - BB[-1]).length < 0.5 and (o_ - OO[-1]).length < 0.5: continue
        BB.append(b_); OO.append(o_)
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
    poly_fill(p, [tuple(v) for v in H], floor, tuple(-x for x in d))
    return H

# the openings (front plate + FZ, photo_front_straight_white_stock)
DUCT = fillet([(192.0, 585.0), (393.0, 585.0), (393.0, 506.0), (192.0, 506.0)], [12, 12, 12, 12], step=90.0, arc=(2, 3))
INTAKE = fillet([(0.0, 488.0), (345.0, 488.0), (350.0, 336.0), (0.0, 336.0)], [0, 30, 24, 0], step=110.0, arc=(2, 3))
FOG_OP = fillet([(553.0, 461.0), (710.0, 461.0), (722.0, 358.0), (553.0, 358.0)], [16, 22, 26, 14], step=90.0, arc=(2, 3))
SLOT = fillet([(480.0, 302.0), (700.0, 302.0), (700.0, 262.0), (480.0, 262.0)], [16, 16, 16, 16], step=110.0, arc=(2, 2))
FOG_C = (669.0, 413.0)          # the round amber fog lamp (y, z), diameter ~80 with its rim
FB_Z = [None, 595.0, 499.0, 328.0, 258.0, 215.0, 205.0]          # the bumper's rows: the top (lamp foot / grille band / the wing's seam), the shelf's front edge, the face's upper line, the lip's crease, the lip, its foot, turned under
FB_YS = [0.0, 150.0, 309.0, 420.0, 465.0, 540.0, 640.0, 735.0, 790.0]
_RAW = {}
def front_bumper():
    """the stock front bumper (front plate): its own grid (columns: stations across the face, round the corner, along the
    side to the arch; rows: heights), the openings round outlines banded into it (round_hole), the round fog lamp in its pocket"""
    p = Part('bumperF'); foot = pl([(q[1], q[2]) for q in sorted([HL_OUT[0]] + HL_OUT[11:], key=lambda q: q[1])])
    G = []
    for y in FB_YS:
        T = (gx(y, 626.0), y, 626.0) if y < 300 else hp(y, foot(y))
        G.append([tuple(float(v) for v in T)] + [(fb_x(y, z), y, z) for z in FB_Z[1:]])
    # round the corner: the face (plan FB_OUT, y 812 / 830) under the lamp's wrapped end; then along the side to the arch,
    # their tops on the wing's seam (row 8, lead .. af: the same points), the side face R7 - DROP, tucked under at the foot
    for k, ys in enumerate((812.0, 830.0)):
        T = lerp(HL_OUT[11], HL_OUT[10], (k + 1) / 3.0); e = 2.0; t = Vector((FB_OUT(ys + e) - FB_OUT(ys - e), 2 * e)).normalized(); nx, ny = -t.y, t.x
        col = [T]
        for m, z in enumerate(FB_Z[1:], 1): dd = _FBSET(z) if m >= 3 else (6.0, 1.0)[m - 1]; col.append((FB_OUT(ys) - nx * dd, ys - ny * dd, z))
        G.append(col)
    gsf = Grid(['lead', 'af'], [8], step=110); seam = gsf.line(8)
    for T in seam[:-1]:
        x = T[0]; y0 = R7[0](max(x, 463.0)) - 2.0; col = [T]
        for m, z in enumerate(FB_Z[1:], 1): dd = (0, 0, 0, 0, 4, 14, 50)[m]; col.append((x - (0.6 if m >= 4 else 0.0) * dd, y0 - dd, z))
        G.append(col)
    end = [AF8] + [ (lambda q, m: (q[0], q[1] - (0, 0, 0, 0, 4, 14, 50)[m], q[2]))(ring_at_z(RING_F, z, False), m) for m, z in enumerate(FB_Z[1:], 1)]
    G.append(end); _RAW['bumperF'] = G
    blocks = [(1, 3, 1, 2), (0, 3, 2, 3), (5, 7, 2, 3), (4, 7, 3, 5)]
    inb = lambda i, j: any(a <= i < b and c <= j < d for a, b, c, d in blocks)
    extras = {}
    round_hole(p, G, 1, 3, 1, 2, DUCT, fb_x, [(40, 0.05, 'dark')], 'painted.duct', (1, 0, 0), extras)
    round_hole(p, G, 0, 3, 2, 3, INTAKE, fb_x, [(70, 0.03, 'dark')], 'painted.mesh', (1, 0, 0), extras)
    dfog = Vector((1, -0.45, 0)).normalized()
    round_hole(p, G, 5, 7, 2, 3, FOG_OP, fb_x, [(40, 0.04, 'dark')], 'painted.fogpocket', tuple(dfog), extras)
    dl = Vector((0.9, -0.3, -0.25)).normalized()
    round_hole(p, G, 4, 7, 3, 5, SLOT, fb_x, [(35, 0.05, 'dark')], 'dark', tuple(dl), extras)
    cell_e = {}
    for (a, b), pts in extras.items():
        (ia, ja), (ib, jb) = a, b
        cells = [(min(ia, ib), ja - 1), (min(ia, ib), ja)] if ja == jb else [(ia - 1, min(ja, jb)), (ia, min(ja, jb))]
        for c in cells:
            if 0 <= c[0] < len(G) - 1 and 0 <= c[1] < len(G[0]) - 1 and not inb(*c): cell_e.setdefault(c, {})[(a, b)] = pts
    hint = lambda i, j: tuple(x - q for x, q in zip(G[i][j], (700, G[i][j][1] * 0.45, 420)))
    p.grid(G, 'paint', hint, skip=lambda i, j: inb(i, j) or (i, j) in cell_e)
    for (i, j), E in cell_e.items():
        cor = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; loop = []
        for k in range(4):
            a, b = cor[k], cor[(k + 1) % 4]; loop.append(G[a[0]][a[1]])
            if (a, b) in E: loop += [q for t, q in sorted(E[(a, b)])]
            elif (b, a) in E: loop += [q for t, q in sorted(E[(b, a)], reverse=True)]
        if len(E) == 1:
            (a, b), = E.keys(); ka = cor.index(a); kb = cor.index(b)
            k = ka if (kb - ka) % 4 == 1 else kb; c4 = [G[q[0]][q[1]] for q in cor[k:] + cor[:k]]; e_ = sorted(E[(a, b)]) if k == ka else sorted(E[(a, b)], reverse=True)
            for q in split_cell([c4[0]] + [q for t, q in e_] + [c4[1]], [c4[2], c4[3]]): p.face(q, 'paint', hint(i, j))
            continue
        cy_ = sum(q[1] for q in loop) / len(loop); cz_ = sum(q[2] for q in loop) / len(loop); m_ = (fb_x(cy_, cz_), cy_, cz_)
        for k in range(len(loop)): p.face([loop[k], loop[(k + 1) % len(loop)], m_], 'paint', hint(i, j))
    # the fog lamp: a dark rim, a short bright bowl, a crowned amber lens, standing in the pocket's floor
    n = ROUND['fog']; c = Vector((fb_x(*FOG_C), FOG_C[0], FOG_C[1])) + dfog * 34; u = Vector((-dfog.y, dfog.x, 0)).normalized(); w = Vector((0, 0, 1))
    R = lambda r, off: [tuple(c + u * (r * math.cos(a)) + w * (r * math.sin(a)) + dfog * off) for a in [-2 * math.pi * k / n for k in range(n)]]
    r0, r1, r2 = R(40, 0), R(36, 2), R(22, 14)
    K.bands(p, [r0, r1], ['dark'], lambda m: tuple(-dfog)); K.bands(p, [r1, r2], ['painted.fogwall'], lambda m: tuple(c - Vector(m) - dfog * 30)); p.face(r2, 'painted.fog', tuple(-dfog))
    lens_grid(p, R(35, 1), lambda q: dfog, 5.0, None, 'lens', (1.0, 0.6, 0.25))
    return p

# ---- the rear bumper (rear plate / side plate): its top a ledge under the strip (z 697) out to its face (XR), the face down
# to the crease (505) and tucked under; on the side to the seam at x 4405. The plate recess (y +-187, z 380..540, 24 deep),
# the exhaust's cut-out on the car's left (y 250..548, z up to 378, open at the foot) with the black panel behind it
XR = pl([(0, 4640), (187, 4637), (240, 4635), (400, 4622), (520, 4608), (640, 4572), (700, 4530), (742, 4470)])
RB_Z = [697.0, 675.0, 600.0, 540.0, 505.0, 440.0, 380.0, 345.0, 330.0]
_RBSET = pl([(330, 160), (345, 125), (380, 80), (440, 22), (505, 0), (540, 0), (600, 3), (675, 18)])
RB_YS = [0.0, 120.0, 187.0, 250.0, 400.0, 548.0, 640.0, 700.0, 742.0]
def rear_bumper():
    p = Part('bumperR', mirror=False); seam = [colpt('bs', r) for r in (8, 9, 10, 11)]
    def seam_at(z):
        for a, b in zip(seam, seam[1:]):
            if b[2] <= z <= a[2]: return lerp(a, b, (a[2] - z) / (a[2] - b[2]))
        return seam[-1] if z < seam[-1][2] else seam[0]
    for side in (1, -1):
        G = []
        for y in RB_YS:
            e = 2.0; t = Vector((XR(y + e) - XR(y - e) if y > 2 else 0.0, 2 * e)).normalized(); n = (t.y, -t.x) if y > 2 else (1.0, 0.0)
            col = [tp(y, 697.0) if y < 740 else colpt('te', 8)]
            for z in RB_Z[1:]: d = _RBSET(z); col.append((XR(y) - n[0] * d, y - n[1] * d, z))
            G.append(col)
        sc = []
        for m, z in enumerate(RB_Z):
            q = seam_at(max(z, 336.0)); sc.append((q[0], q[1] - (60.0 if z < 336 else 0.0), z if z >= 336 else 326.0))
        G.append(sc)
        G = [[(q[0], q[1] * side, q[2]) for q in col] for col in G]
        skip = lambda i, j: (i < 2 and 3 <= j < 6) or (side == 1 and 3 <= i < 5 and j >= 6)          # the plate recess; the exhaust's notch (left)
        p.grid(G, 'paint', lambda i, j: (1, 0.25 * side, 0.1) if i < 8 else (0.3, side, 0), skip=skip)
        p.pocket([c[3:7] for c in G[0:3]], 0, 2, 0, 3, [(24, 0.03, 'paint')], (-1, 0, 0), 'paint.shade', (1, 0, 0))
        if side == 1:
            XP = 4470.0; a0, a1, a2 = G[3][8], G[3][6], None
            ring_ = [G[3][8], G[3][7], G[3][6], G[4][6], G[5][6], G[5][7], G[5][8]]
            for u, v in zip(ring_, ring_[1:]):
                m_ = mid([u, v]); p.face([u, v, (XP, v[1], v[2]), (XP, u[1], u[2])], 'dark', (0, 400 - m_[1], 300 - m_[2]))
            p.face([(XP, 250.0, 330.0), (XP, 548.0, 330.0), (XP, 548.0, 380.0), (XP, 250.0, 380.0)], 'dark', (1, 0, 0))
    return p

def exhaust():
    """the exhaust's tips (147 §5-13, named exhaust_*: render/live/exhaust.ts finds them for the smoke and backfire): the
    left pair (rear plate: y 333 / 449, z 305, outer diameter 76, ends x 4592), each a turned pipe with a dark bore, run in
    from x 4300 through the black panel (longer than the pair is wide, so the smoke leaves backward)"""
    p = Part('exhaust_L', mirror=False)
    for yc in (333.0, 449.0):
        zc = 305.0; m_ = ROUND['pipe']; r0 = K.ring((4300, yc, zc), 'x', 38, m_); r1 = K.ring((4592, yc, zc), 'x', 38, m_); r2 = K.ring((4592, yc, zc), 'x', 31, m_); r3 = K.ring((4530, yc, zc), 'x', 31, m_)
        K.bands(p, [r0, r1], ['painted.tip'], lambda c, yc=yc: (0, c[1] - yc, c[2] - zc)); K.bands(p, [r1, r2], ['painted.tip'], lambda c: (1, 0, 0)); K.bands(p, [r2, r3], ['dark'], lambda c, yc=yc: (0, yc - c[1], zc - c[2])); p.face(r3, 'dark', (1, 0, 0))
    return p

def mirror_part():
    """the door mirror (dims: housing 200 wide, 128 tall, x 1804..1932, foot z 916): an egg-round housing fuller at its glass,
    a body-colour rim, a dark seal, the glass sunk in it, on a stalk from the sail"""
    p = Part('mirror_L', mirror=False, hinge='doorL', mid_z=980.0); n = ROUND['mirror']
    def oval(c, ry, rz, pw=2.4):
        out = []
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n; cy, sz = math.cos(a), math.sin(a); y = c[1] + ry * math.copysign(abs(cy) ** (2 / pw), cy); out.append((c[0] + (y - 864) * 0.12, y, c[2] + rz * math.copysign(abs(sz) ** (2 / pw), sz)))
        return out
    R = [oval((1928, 864, 995), 100, 63), oval((1888, 863, 994), 97, 61), oval((1846, 858, 991), 76, 47), oval((1814, 850, 988), 40, 25)]
    K.bands(p, R, ['paint'] * 3, lambda m: (m[0] - 1870, m[1] - 862, m[2] - 980)); p.face(R[3], 'paint', (-1, 0, 0))
    sc = lambda k, dx: [(q[0] + dx, 864 + (q[1] - 864) * k, 995 + (q[2] - 995) * k) for q in R[0]]
    Ga, Gb = sc(0.86, -3), sc(0.82, -8)
    K.bands(p, [R[0], Ga], ['paint'], lambda m: (1, 0, 0)); K.bands(p, [Ga, Gb], ['dark'], lambda m: (1, 0, 0)); p.face(Gb, 'painted.mirror', (1, 0, 0))
    S0 = [(1700, 745, 952), (1790, 745, 952), (1790, 752, 922), (1700, 752, 922)]; S1 = [(1810, 800, 1005), (1870, 800, 1005), (1870, 806, 977), (1810, 806, 977)]
    for k in range(4): q = [S0[k], S0[(k + 1) % 4], S1[(k + 1) % 4], S1[k]]; m = mid(q); p.face(q, 'paint', (m[0] - 1790, 0, m[2] - 957))
    return p

# ---- the rear wing (side and rear plates): the stays sweep up from the lid in a long concave front edge to their heads
# (z 1190, x 4361..4540), standing over the blade as its end plates, leaning out a little going up; the blade an aerofoil
# (chord x 4282..4518, z 1093..1149, its tail kicked up into a small lip) between them
WSTAY = [(None, 3975.0, 4405.0, 527.0, 586.0), (1060.0, 4045.0, 4462.0, 538.0, 590.0), (1100.0, 4115.0, 4490.0, 549.0, 594.0), (1140.0, 4195.0, 4506.0, 560.0, 598.0),
         (1170.0, 4272.0, 4512.0, 568.0, 601.0), (1190.0, 4335.0, 4505.0, 574.0, 603.0)]          # (z, front x, rear x, inner y, outer y)
WSEC = [(4282, 1111), (4300, 1126), (4350, 1137), (4430, 1139), (4500, 1137), (4514, 1149), (4518, 1140), (4440, 1109), (4350, 1093), (4295, 1097)]
def wing_part():
    p = Part('wing', mirror=False, hinge='boot')
    for side in (1, -1):
        Y = lambda q: (q[0], q[1] * side, q[2])
        deck = lambda x: R3[1](min(x, 4405)) + 6
        pz = lambda k, x: deck(x) if k == 0 else WSTAY[k][0]
        for k in range(len(WSTAY) - 1):
            (_, f0, r0, i0, o0), (z1, f1, r1, i1, o1) = WSTAY[k], WSTAY[k + 1]; q = lambda x, y, z: Y((x, y, z))
            p.face([q(f0, i0, pz(k, f0)), q(r0, i0, pz(k, r0)), q(r1, i1, z1), q(f1, i1, z1)], 'paint', (0, -side, 0))
            p.face([q(f0, i0, pz(k, f0)), q(f0, o0, pz(k, f0)), q(f1, o1, z1), q(f1, i1, z1)], 'paint', (-1, 0, 0.6))
            p.face([q(r0, i0, pz(k, r0)), q(r0, o0, pz(k, r0)), q(r1, o1, z1), q(r1, i1, z1)], 'paint', (1, 0, 0))
        oy = lambda z: pl([(pz(0, 4200), WSTAY[0][4])] + [(w[0], w[4]) for w in WSTAY[1:]])(z)
        rim = [(WSTAY[k][1], pz(k, WSTAY[k][1])) for k in range(len(WSTAY))] + [(WSTAY[k][2], pz(k, WSTAY[k][2])) for k in range(len(WSTAY) - 1, -1, -1)]
        R3d = [Y((x, oy(z), z)) for x, z in rim]
        poly_fill(p, R3d, 'paint', (0, side, 0), plane=(0, 2))          # the stay's outer face (plain: no lettering)
        z, f, r, i, o = WSTAY[-1]; p.face([Y((f, i, z)), Y((r, i, z)), Y((r, o, z)), Y((f, o, z))], 'paint', (0, 0, 1))
        if side == 1:
            yi = 553.0
            for k in range(len(WSEC)):
                a, b = WSEC[k], WSEC[(k + 1) % len(WSEC)]; m = ((a[0] + b[0]) / 2 - 4430, 0, (a[1] + b[1]) / 2 - 1120)
                p.face([(a[0], -yi, a[1]), (b[0], -yi, b[1]), (b[0], yi, b[1]), (a[0], yi, a[1])], 'paint', m)
    return p

# ================================================================================================ the shared shading reference
REF_COLS = ['lead', 'af', 'ab', 'br', 'sf', 'sa', 'st', 'bp', 'dr', 'gt', 'qt', 'b6', 'dk', 'bs', 'te']
def shading_ref():
    """147 §6 normals: one smooth reference skin of the whole car (the loft on one dense grid over every named column, the
    bonnet's sections welded on its shut line, the bumpers' grids): every exterior part takes its shading normals from it"""
    p = Part('_ref'); G = Grid(REF_COLS, [0, 3, 4, 5, 7, 8], step=60.0); I = REF_COLS.index
    def top(r, c):
        i = I(c)
        if i < I('sf'): return 'dark'
        if i < I('st'): return 'glass'
        if r < 2 and I('gt') <= i < I('b6'): return 'glass'
        return 'paint'
    def side(r, c):
        i = I(c)
        if r == 4 and I('sf') <= i < I('sa'): return 'dark'
        if r == 4 and I('sa') <= i < I('bp'): return 'glass'
        if r == 4 and I('bp') <= i < I('dr'): return 'dark'
        if r == 4 and I('dr') <= i < I('qt'): return 'glass'
        return 'paint'
    G.fill(p, 0, 3, 'br', 'te', top); G.fill(p, 3, 8, 'lead', 'te', side); G.fill(p, 8, 13, 'ab', 'qt', 'paint'); G.fill(p, 8, 11, 'b6', 'bs', 'paint')
    L = G.line(3, 'lead', 'br'); BG = [list(BLEAD)] + [bon_col(q) for q in L[1:-1]] + [bon_col(L[-1], True)]
    p.grid(BG, 'paint', (0, 0, 1))
    if 'bumperF' in _RAW: g = _RAW['bumperF']; p.grid(g, 'paint', lambda i, j: tuple(x - q for x, q in zip(g[i][j], (700, g[i][j][1] * 0.45, 420))))
    return p

# ================================================================================================ finishing: gaps, flanges, arches
def _near_poly(v, line, tol, closed=True):
    q = Vector((v.co.x, abs(v.co.y), v.co.z)); L = list(line) + ([line[0]] if closed else [])
    for a, b in zip(L, L[1:]):
        a, b = Vector(a), Vector(b); d = b - a; t = min(max((q - a).dot(d) / max(d.length_squared, 1e-9), 0), 1)
        if (a + d * t - q).length < tol: return True
    return False
LAMP_LINES = [HL_OUT, [tp(*q) for q in TL_OUTLINE]]
def on_lamp(e, tol=3.5): return any(_near_poly(e.verts[0], L, tol) and _near_poly(e.verts[1], L, tol) for L in LAMP_LINES)
def on_ring(v):
    return abs(v.co.y) > 600 and v.co.z < 780 and any(abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 4.0 for A in (RING_F, RING_R))
def centre(e): return abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05
def gap_and_flange(part, gap=GAP, flange=FLANGE, jamb=None, seal=None):
    """147 §5: the part's whole border pulled back (half the gap) along its surface, then turned in as a return flange (none
    on the centre line, on an arch's edge (it gets the lip), or over a lamp's outline); jamb(e): the door opening's deeper flange;
    seal (mm): the door's glass edges up the A- and B-pillars (its seal's and sails' dark edges over the belt) turned in as
    rubber this deep: from the driver's seat the line of sight through the door gap beside the pillar's jamb flange was a
    bright hairline (147 §5-11 "껍데기는 안에서 닫혀야 한다")"""
    bm = part.bm; L = part.L; bm.normal_update()
    E = [e for e in bm.edges if len(e.link_faces) == 1 and not centre(e) and not (on_ring(e.verts[0]) and on_ring(e.verts[1]))]
    paint = [e for e in E if e.link_faces[0][L] in (b'paint',)]
    def steep(e):
        d = e.verts[1].co - e.verts[0].co; return abs(d.z) > 0.3 * abs(d.x) and min(v.co.z for v in e.verts) > 940
    sl = [e for e in E if seal and e.link_faces[0][L] in (b'dark', b'painted.seal') and steep(e)]
    # an edge on a fixed glass's seal is no panel gap: not pulled back (a 1 mm slit there let the sky through along the A-pillar)
    gk = lambda co: (round(co.x, 1), round(co.y, 1), round(co.z, 1))
    sealv = {gk(v.co) for f in bm.faces if f[L] in (b'rubber', b'dark', b'glass') for v in f.verts}
    def on_seal(e):          # the body's own fixed glass round the cabin only (no other part's look changes)
        c = (e.verts[0].co + e.verts[1].co) / 2
        return part.name == 'body' and 1350.0 < c.x < 4100.0 and c.z > 900.0 and gk(e.verts[0].co) in sealv and gk(e.verts[1].co) in sealv
    on_c = {v: v.co.copy() for v in bm.verts if abs(v.co.y) < 0.05}
    CB.shrink(bm, list(bm.faces), gap, lambda e: e in set(paint) and not on_seal(e))
    for v, co in on_c.items():          # a mirrored part's centre points: on the centre plane, pulled back only as their neighbour (the
        # shrink took a centre point for a corner and moved it far along the edge's inward line: a V notch under the grille)
        v.co = Vector((v.co.x, 0.0, v.co.z)) if (v.co - co).length <= gap * 1.5 else co
    deep = [e for e in paint if jamb and jamb(e)]; free = [e for e in paint if e not in deep and not on_lamp(e, 16.0)]
    if deep:          # the door opening's jamb: body colour below the belt; above it the weatherstrip (rubber)
        fs = _flange(bm, JAMB, lambda e: e in set(deep)); K.set_mat([f for f in fs if f.calc_center_median().z <= 935], L, 'paint'); K.set_mat([f for f in fs if f.calc_center_median().z > 935], L, 'rubber')
    # the cabin's openings (147 §5-11): a free edge round the glass over the belt (the body's, the door's) turns its flange in
    # as rubber, not paint: from the seat the flange's face showed as a silver line along the door top and the C-pillar
    def cab(e):
        c = (e.verts[0].co + e.verts[1].co) / 2; return part.name in ('body', 'door_L') and 1350.0 < c.x < 4100.0 and c.z > 900.0
    fc = [e for e in free if cab(e)]; fp = [e for e in free if not cab(e)]
    if fp: K.set_mat(_flange(bm, flange, lambda e: e in set(fp)), L, 'paint')
    if fc: K.set_mat(_flange(bm, flange, lambda e: e in set(fc)), L, 'rubber')
    if sl: K.set_mat(_flange(bm, seal, lambda e: e in set(sl)), L, 'rubber')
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
    """every arch edge: the flare's face leaning in to the lip (the measured opening), the lip rolled in, the dark liner"""
    bm = part.bm; L = part.L
    for A in (RING_F, RING_R):
        on = lambda v: abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 4.0 and abs(v.co.y) > 600 and v.co.z < 780
        E_ = [e for e in bm.edges if len(e.link_faces) == 1 and on(e.verts[0]) and on(e.verts[1])]
        if not E_: continue
        inw = lambda v: Vector((0, 1 if v.co.y < 0 else -1, 0)); rad = lambda v: Vector((A[0] - v.co.x, 0, A[1] - v.co.z)).normalized()
        nf0, ne0 = CB.extrude_boundary(bm, E_, lambda v: rad(v) * LIP - inw(v) * 4); K.set_mat(nf0, L, 'paint')
        nf1, ne1 = CB.extrude_boundary(bm, ne0, lambda v: inw(v) * 16 + rad(v) * 3); K.set_mat(nf1, L, 'paint')
        nf2, _ = CB.extrude_boundary(bm, ne1, lambda v: inw(v) * 230 + Vector(((A[0] - v.co.x) * 0.04, 0, (A[1] - v.co.z) * 0.04))); K.set_mat(nf2, L, 'dark')

def consistent(part):
    """147 §6 / G5: one winding over each connected piece, each piece turned the way most of its area already looked"""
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
def decal(part, pts2, to3, ray, mat, lift=1.5, rings=(1.0, 0.0), half=False, onto=None, flip=False):
    """a thin painted plate lying on a part's skin (a marker, a roundel, the fuel lid's line): its outline (2D) scaled toward
    its middle in rings, each point dropped onto the skin along `ray` and lifted `lift` mm off it. half: the outline's ends on
    the centre line. onto: drop it on that part's skin instead; flip: then turn it to the car's other side"""
    from mathutils.bvhtree import BVHTree
    sk = (onto or part).bm; sk.normal_update(); tree = BVHTree.FromBMesh(sk); c2 = tuple(sum(q[k] for q in pts2) / len(pts2) for k in range(2)); fy = -1 if flip else 1
    if half: c2 = (0.0, c2[1])
    def drop(q):
        p3 = Vector(K.B(to3(q))); d = Vector(K.B(ray)).normalized(); hit = tree.ray_cast(p3 - d * 600, d, 1500)
        if hit[0] is None: return None, None
        nrm = hit[1] if hit[1].dot(d) < 0 else -hit[1]; w = hit[0] + nrm * lift; return (w.x, -w.y * fy, w.z), (nrm.x, -nrm.y * fy, nrm.z)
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
    """the amber side marker on the wing, the boot lid's plain roundel, the high stop lamp, the fuel lid's line (right side)"""
    m = 8; oval = lambda cx, cz, rx, rz: [(cx + rx * math.cos(a), cz + rz * math.sin(a)) for a in [2 * math.pi * k / m for k in range(m)]]
    decal(P['fender_L'], oval(*AT.MARKER), lambda q: (q[0], 900, q[1]), (0, -1, 0), 'painted.marker', lift=2.0)
    mm = 7; half = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in [math.pi * (k / mm - 0.5) for k in range(mm + 1)]]
    zb, rb = AT.BOOT_ROUNDEL
    decal(P['boot'], [(y, zb + a) for y, a in half(rb)], lambda q: (4300, q[0], q[1]), (-1, 0, 0), 'painted.badge', half=True)
    lid = AT.FUEL_LID; fuel = Part('fuellid', mirror=False)
    decal(fuel, lid, lambda q: (q[0], 900, q[1]), (0, -1, 0), 'paint.tone', lift=1.5, rings=(1.0, 0.94), onto=P['body'], flip=True)
    P['fuellid'] = fuel

# ================================================================================================ the cabin's trim
# none (the user's rule 2026-12-01, after the E46's separate pieces and then its thin inner skin were both turned down: "no
# layer laid over it, just paint"): the shell's own cabin side is left clean and closed (the cabin box, the door's inner
# skin, the glass seals) for the renderer to paint in trim tones (cabin_paint, car.json interior.paint); no trim part is made here

# ================================================================================================ the whole car
def build(close=False):
    ROUND.update({'lamp': 18, 'pipe': 12, 'fog': 12, 'mirror': 10, 'tl': 18, 'lens': (1.0, 0.72, 0.42, 0.16)} if close else {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8, 'tl': 10, 'lens': (1.0, 0.6, 0.24)})
    body, struct = chassis()
    P = {'body': body, 'bonnet': bonnet(), 'grille': grille(), 'boot': boot(), 'bumperF': front_bumper(), 'bumperR': rear_bumper(), 'wing': wing_part(), 'exhaust_L': exhaust()}
    for n, f in (('fender', fender), ('door', door), ('skirt', skirt), ('headlamp', head_lamp), ('mirror', mirror_part), ('taillamp', tail_lamp)): P[n + '_L'] = f()
    door_open = lambda e: all(abs(v.co.y) > 600 and 1500 < v.co.x < 2920 and v.co.z < 1330 for v in e.verts) and any(v.co.z > 340 for v in e.verts)
    for n in ('body', 'bonnet', 'boot', 'fender_L', 'door_L', 'skirt_L', 'bumperF', 'bumperR', 'grille'):
        gap_and_flange(P[n], GAP_BUMPER if n.startswith('bumper') else GAP, jamb=door_open if n == 'body' else None, seal=24.0 if n == 'door_L' else None)
    for n in ('body', 'fender_L', 'skirt_L', 'bumperF'): arch_lip(P[n])
    CB.join(body.bm, struct.bm)
    for p in P.values(): consistent(p)
    decals(P)
    for n in ('fender', 'door', 'skirt', 'headlamp', 'mirror', 'taillamp'):
        a = P[n + '_L']; h = {'door': 'doorR', 'mirror': 'doorR'}.get(n); P[n + '_R'] = a.copy(n + '_R', True, h)
    if not os.environ.get('N33V4_NOREF'): P['_ref'] = shading_ref()
    return P

HINGES = [{'name': 'doorL', 'kind': 'door', 'a': [1560, 800, 400], 'b': [1578, 770, 900], 'open': 62},
          {'name': 'doorR', 'kind': 'door', 'a': [1560, -800, 400], 'b': [1578, -770, 900], 'open': -62},
          {'name': 'bonnet', 'kind': 'bonnet', 'a': [1500, -600, 950], 'b': [1500, 600, 950], 'open': 48},
          {'name': 'boot', 'kind': 'boot', 'a': [4050, 600, 1022], 'b': [4050, -600, 1022], 'open': 62}]
ORDER = ['body', 'fuellid', 'bonnet', 'grille', 'boot', 'wing', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR', 'headlamp_L', 'headlamp_R',
         'taillamp_L', 'taillamp_R', 'mirror_L', 'mirror_R', 'exhaust_L']
SOCKETS = {'bonnet': 'bonnet', 'boot': 'boot', 'door_L': 'doorL', 'door_R': 'doorR', 'fender_L': 'fenderL', 'fender_R': 'fenderR', 'skirt_L': 'skirtL', 'skirt_R': 'skirtR', 'bumperF': 'bumperF', 'bumperR': 'bumperR',
           'grille': 'grille', 'headlamp_L': 'headlampL', 'headlamp_R': 'headlampR', 'taillamp_L': 'taillampL', 'taillamp_R': 'taillampR', 'wing': 'wing', 'mirror_L': 'mirrorL', 'mirror_R': 'mirrorR', 'exhaust_L': 'exhaustL'}
# 147 §3: the default factors; the drop 30 (not 15): the stock car's arch gap is 72 mm front / 50 rear over its 652 mm
# tyres (side plate), far over doc 108 §4.1's 0..25; 30 mm brings it to ~42 / ~20 with the arches and wheels unchanged
STYLE = {'length': 0.93, 'wheelbase': 0.96, 'height': 0.95, 'width': 1.0, 'drop': 30.0}
from carlib import wheels as WH
import n33v4_interior as IC
# 147 §5-12: stock 17 x 9J ET30, 245/45 R17, the twin five-spoke; Brembo discs front 324 (radius 162), rear 300 (150)
# (SPEC), the calipers black ('iron'), forward of the axle a little low (side plate: ~190 degrees from straight back)
WSPEC = {'F': WH.spec('twin', 17, 9.0, 30, (245, 45), caliper='iron', caliper_deg=190.0, disc=162.0), 'R': WH.spec('twin', 17, 9.0, 30, (245, 45), caliper='iron', caliper_deg=190.0, disc=150.0)}
HUB_Y = 780.0          # the mounting faces: the tyre's outer face ~12 mm inside the waist crease (147 §3 -15..+5)
HUBS = {'FL': [958, HUB_Y, 326], 'FR': [958, -HUB_Y, 326], 'RL': [3677, HUB_Y, 326], 'RR': [3677, -HUB_Y, 326]}
CAR = {'car': 'n33', 'order': ORDER, 'sockets': SOCKETS, 'hinges': HINGES, 'cage_parts': (), 'crease': None,
       'swatches': AT.SWATCHES, 'swatch_rgb': AT.RGB, 'len': 4640.0, 'wb': 2720.0, 'roof': 1362.0, 'belt': 940.0, 'arch_f': RING_F, 'arch_r': RING_R, 'hubs': HUBS,
       'crease_parts': ('body', 'fender_L', 'fender_R', 'door_L', 'door_R', 'bumperF', 'bumperR', 'boot', 'skirt_L', 'skirt_R'),
       'suspension': {'preset': 'bnr33', 'front': {'type': 'multilink'}, 'rear': {'type': 'multilink'}},
       'slots': {'plateF': {'at': [40, 0, 440], 'n': [-1, 0, 0], 'w': 330, 'h': 165}, 'plateR': {'at': [4615, 0, 460], 'n': [1, 0, 0], 'w': 330, 'h': 165}}}
# the named character lines kept as creases whatever their angle (147 §6): the waist crease, the lower character line,
# the belt, the shoulder, the rear wing's deck line behind the quarter glass
def _cline(r, x0, x1, n=60): return [pt(r, x0 + (x1 - x0) * k / n) for k in range(n + 1)]
CREASES = [_cline(7, 470, 4440), _cline(10, 1260, 3330), _cline(5, 1601, 3441), _cline(6, 1601, 4440), _cline(4, 3441, 4400)]
def crease(e): return any(_near_poly(e.verts[0], L_, 3.0, False) and _near_poly(e.verts[1], L_, 3.0, False) for L_ in CREASES)
CAR['crease'] = crease
SKIN = ('body', 'bonnet', 'boot', 'fender_L', 'fender_R', 'door_L', 'door_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR')
CAR['cage_parts'] = SKIN; CAR['smooth_ref'] = SKIN; CAR['ref_mats'] = True
# 147 §5-2 / §8-2: a lamp's inside reads by its colours: its painted and dark faces shade with the lamp's own forward normal
def _lamp_out(n, y, z):
    s = 1.0 if y > 0 else -1.0
    if n.startswith('headlamp'): d = hl_din(abs(y)); return Vector((-d.x, s * -d.y, 0.0)).normalized()
    if n.startswith('taillamp'): t = t_out(abs(y), z); return Vector((t.x, s * t.y, t.z)).normalized()
    return Vector((-1.0, s * 0.45, 0.0)).normalized()
def normal_fix(n, me):
    if not (n.startswith('headlamp') or n.startswith('taillamp') or n == 'bumperF'): return
    mats = [m.name.split('.')[0] for m in me.materials]; cn = me.corner_normals; out = [c.vector.copy() for c in cn]; hit = False
    fc = Vector((fb_x(*FOG_C), FOG_C[0], FOG_C[1]))
    for pg in me.polygons:
        if mats[pg.material_index] not in ('painted', 'dark'): continue
        c = pg.center; yc = -c.y
        if n == 'bumperF' and (Vector((c.x, abs(yc), c.z)) - fc).length > 70: continue
        d = _lamp_out(n, yc, c.z); d_bl = Vector((d.x, -d.y, d.z)); hit = True
        for l in pg.loop_indices: out[l] = d_bl
    if hit: me.normals_split_custom_set([tuple(v) for v in out])
CAR['normal_fix'] = normal_fix
def objects(parts, lod='race', pose=None): return K.objects(parts, CAR, lod, pose)
def cabin_paint(xf):
    """the cabin's inside painted, not lined (docs/systems/147 §5-11 "안쪽은 덧대지 않고 차체 안쪽 면을 칠한다"): the
    renderer draws the inner side of the body's and the doors' own skin in trim tones by zone (render/car/mesh.ts CabPaint):
    the headliner over the side glass's top (the roof rail, R4 ~1300 against the roof's 1360), black under the belt (R5 ~945:
    the door tops), charcoal between (the A, B and C pillars, the quarters' insides under their glass). x: the windscreen's
    foot on the centre line (1398..1420, the A-pillars' feet behind it) to the rear window's (b6, 4034); the bonnet and the
    boot lid are other parts, never painted inside"""
    P = lambda x, z: xf((x, 0.0, z))
    return {'x0': P(1400.0, 945.0)[0], 'x1': P(4040.0, 945.0)[0], 'belt': P(2400.0, 945.0)[2], 'rail': P(2400.0, 1295.0)[2],
            'parts': ['body', 'door_L', 'door_R']}
def export(out_dir, style=STYLE):
    AT.paint(os.path.join(out_dir, 'atlas.png'), sys.modules[__name__]); IC.paste(os.path.join(out_dir, 'atlas.png'))
    wheels = lambda d, hubs: WH.car_parts(d, hubs, WSPEC, AT.WHEEL_RECT, AT.N, anchor='mount')
    IC.CAB.pop('trim', None)          # no trim layer (see above): the body's own inner side is painted (cabin_paint)
    def interior(d, xf):
        rows, meta = IC.parts(d, xf, AT.N); meta['paint'] = cabin_paint(xf); return rows, meta
    d = K.export(out_dir, CAR, build, AT.uv, 'atlas.png', style, wheels, interior)
    AT.paint_frl(os.path.join(out_dir, 'atlas.png'), os.path.join(out_dir, 'atlas_frl.png'), sys.modules[__name__])
    cj = os.path.join(out_dir, 'car.json'); doc = json.load(open(cj)); doc['texture_frl'] = 'atlas_frl.png'; json.dump(doc, open(cj, 'w'), indent=1)
    return d

if __name__ == '__main__':
    parts = build(); objs = objects(parts); c = K.tri_counts(objs); print('race', json.dumps(c), 'total', sum(c.values()))
    if '--export' in sys.argv:
        PKG = os.environ.get('N33V4_OUT') or os.path.join(ROOT, 'render', 'car', 'n33', 'pkg2'); os.makedirs(PKG, exist_ok=True)
        d = export(PKG, None if os.environ.get('N33_REAL') else STYLE); print(json.dumps(d['budget']))
