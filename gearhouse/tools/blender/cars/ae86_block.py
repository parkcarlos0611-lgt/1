# The AE86 (three-door hatchback GT-Apex, fixed head lamps, the later face), built from scratch by docs/systems/147 and its
# §0-2 (the method as improved after the E46 v3 and the BCNR33 v4): the E46 v3 / BCNR33 v4 way (n33v4_block.py is the
# template): the base chassis and every bolt-on part made SEPARATELY, the FR Legends base-chassis way (147 §4, §5).
# 147 §0-2 applied here: the face's outlines first (HL_OUT, G_SLOT, the bumper's openings: gated on the front plate before
# the body, ae86_gate.py); rows only on lines (the bonnet's shut line, the crest, the belt, the shoulder, the waist, the
# two-tone line, the sill) with big flat panels between; the two-tone split (the black lower body under the waist's
# lower line, the black bumpers, mirrors and sill) on grid rows as materials (`painted.lower`), never painted lines; the
# engine bay with a readable twin-cam block (no black box); the solid library wheel (carlib/wheels.py `disc4`).
# No cabin trim layer (147 §5-11): the shell's own cabin side is painted by the renderer (cabin_paint).
#
# Every number is the car's (mm: x back from the nose, y to the car's LEFT, z up), at the real proportions; the FR
# Legends proportions are one transform at export (STYLE). Where numbers come from:
#   - SPEC (published): length 4200 (to the rear bumper), width 1630, height 1335, wheelbase 2400, track 1355 / 1365,
#     185/60 R14 on the 14 inch alloy disc wheel; 4A-GE 1587 cc twin cam (the engine bay photo)
#   - BP: docs/reference/ae86/user/blueprint_levin_gtapex.jpg, read as numbers only (side: 5.82 mm/px along, the heights
#     from the 1335 height (the drawing is ~4 % taller than long: each view scaled on its own); front and rear views:
#     width 1630 over 283 px, the heights on the 1340 dimension; plan: half widths every 100 mm). The features read on
#     it: the bonnet line, the windscreen, the roof, the hatch glass and its spoiler lip, the tail, the belt (DLO foot
#     z ~935), the waist line (the stripe's top, z ~705), the two-tone line (z ~600: the bumpers' tops), the arches
#     (front hub x ~825, rear ~3225; the openings r ~340 / 345), the door's shut lines (front 1400, rear 2770), the
#     quarter glass, the head lamp band (z 613..730: lamps y 352..792 and the centre garnish), the bumpers' openings
#     (upper slot y 0..330 z 496..528, turn lamps y 388..578, lower intake z 335..425), the tail lamps (y 304..772,
#     z 702..866), the centre garnish on the hatch (y +-300 down to the bumper)
#   - PH: front34_red.jpg (the later face: clear head lamp band, the centre garnish clear with a dark slot, red strip under
#     the lamps, the black bumper's slot and amber turn lamps), rear34_red.png (tail lamps: amber outer, red, a clear bar;
#     the black garnish between them on the hatch; the exhaust under the bumper on the car's left), front34_white.jpg
#   - ESTIMATED (EST: no bumper-off, engine bay depth or wheel well photo, 147 §2 R2 ⑦⑨): the beam and rail sections, the
#     radiator support, the strut top height, the hatch floor, the engine block's sizes (from the bay photo by eye: cam
#     cover ~440 x 260, the plenum on the car's right), the wheel's offset (ET 25) and the brake discs (front 242 vented,
#     rear 230 solid)
#   python tools/blender/cars/ae86_block.py [--export]            AE86_OUT=<dir> (default render/car/ae86/pkg2)
import bpy, bmesh, math, json, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from carlib import body as CB
from carlib import block as K
from carlib.block import Part, pl, row, lerp, mid
import ae86_atlas as AT
GAP = 2.0; GAP_BUMPER = 2.5; FLANGE = 10.0; JAMB = 50.0          # 147 §0-2 #8: 10 mm returns (the seam is the drawn line's)
LOWER = 'painted.lower'          # the two-tone's black (lower body, bumpers, sill, mirrors): a fixed colour whatever the paint
def TWO_TONE(r): return LOWER if r in (8, 10) else 'paint'          # rows 8..9 the moulding's black band, 9..10 the stripe, 10..11 the black lower body

# ------------------------------------------------------------------------------------------------ the tail (BP rear + side + plan)
# v2: the tail stands where the blueprint has it (side: the lamp's face x ~4116..4139 at z 700..840, the spoiler's tip x
# ~4040 at z 988; plan: the lamps' tops ~4050..4110), ~70 mm further back than v1, and its corners wrap round to the side
# (side view: the lamp seen from x ~4040 to 4148; rear34_red2: the lamp turns round the corner): a gentle bow across the
# middle, a round corner (radius 110) from y 666 to the side
_TXC = pl([(530, 4152), (600, 4150), (700, 4142), (790, 4132), (866, 4114), (940, 4085), (988, 4045)])          # the tail's centre profile
WRAP_R = 110.0; WRAP_Y0 = 666.0
def wrap(y):
    y = abs(y); a = 15.0 * (min(y, WRAP_Y0) / WRAP_Y0) ** 2
    if y > WRAP_Y0: d = min(y - WRAP_Y0, WRAP_R); a += WRAP_R - math.sqrt(WRAP_R ** 2 - d * d)
    return a
def tp(y, z): return (_TXC(z) - wrap(y), y, z)
# the side rows' ends on the tail; rows 8 / 9: the black band's top / the rear bumper's top (the stripe's top)
TE = {0: (0, 988), 1: (220, 988), 2: (430, 987), 3: (635, 985), 4: (680, 975), 5: (727, 950), 6: (762, 866), 7: (772, 700), 8: (774, 625), 9: (775, 590)}
def te_x(k): return tp(*TE[k])[0]

# ------------------------------------------------------------------------------------------------ the side's feature lines
# rows run along the car: 0 the centre line, 1 2 across the screens, roof and hatch, 3 the bonnet's shut line / the
# windscreen's side edge / the roof's edge / the hatch's side edge, 4 the wing's top (midway to the crest) / the side
# glass's top / behind the quarter glass the hatch side's lower edge, 5 the crest on the wing / the belt (the glass's
# foot), 6 the shoulder's roll, 7 the waist line (the widest), 8 the two-tone line and the bumpers' tops (over a wheel:
# the arch's ring), 9 10 lower lines, 11 the door's bottom, 12 the sill's bottom, 13 turned under
Z0 = pl([(150, 786), (300, 808), (600, 850), (900, 891), (1200, 929), (1340, 947), (1390, 957), (1600, 1083), (1800, 1196), (1950, 1278), (2000, 1295), (2100, 1318),
         (2300, 1332), (2500, 1335), (2650, 1330), (2780, 1316), (3000, 1262), (3300, 1180), (3600, 1094), (3825, 1024), (3880, 1022), (3940, 1015), (4000, 1003), (te_x(0), 988)])
Y1 = pl([(1300, 250), (2000, 185), (2500, 180), (3000, 200), (3800, 220), (4045, 220)])
Y2 = pl([(1300, 470), (2000, 350), (2500, 345), (3000, 380), (3800, 420), (4045, 430)])
R3 = row([(150, 700, 784), (600, 702, 834), (1000, 705, 878), (1340, 705, 914), (1390, 697, 944), (1600, 640, 1074), (1800, 582, 1182), (1990, 522, 1278), (2100, 508, 1302),
          (2400, 505, 1314), (2700, 508, 1305), (2780, 512, 1296), (3000, 545, 1243), (3300, 590, 1162), (3600, 624, 1076), (3825, 638, 1012), (3900, 640, 1006), (3980, 639, 997), (te_x(3), 635, 985)])
R5 = row([(285, 790, 770), (600, 797, 821), (1000, 800, 866), (1300, 797, 902), (1420, 782, 928), (1520, 770, 936), (2200, 768, 939), (2700, 768, 941), (3200, 765, 946),
          (3600, 752, 950), (3800, 742, 952), (3950, 735, 951), (te_x(5), 727, 950)])
R6 = row([(330, 802, 735), (600, 806, 772), (1000, 808, 815), (1300, 806, 848), (1520, 800, 875), (2200, 800, 878), (2700, 800, 880), (3200, 797, 885), (3600, 788, 888),
          (3850, 778, 881), (3980, 770, 872), (te_x(6), 762, 866)])
R7 = row([(330, 806, 690), (600, 812, 700), (1000, 816, 704), (1400, 812, 705), (2200, 812, 708), (2800, 812, 710), (3225, 818, 712), (3700, 812, 712), (3900, 800, 709), (4000, 790, 705), (te_x(7), 772, 700)])
# v2 the two-tone (PH rear34_red2, the door read at its own scale: belt 938 .. bottom 258; BP side: the grey from z ~556; the
# user: the black too tall): row 8 the side moulding's black band's top (in front of the front arch the bumper's top, the
# lamp's foot), row 9 its foot = the body-colour stripe's top (the rear bumper's top), row 10 the stripe's foot = the black
# lower body's top (~40 % of the door, as the photo; v1 had ~50 %)
Z8 = pl([(330, 590), (500, 600), (700, 614), (1000, 625), (4060, 625)])
Z9 = pl([(330, 590), (4060, 590)]); Z10 = pl([(330, 530), (4060, 530)])
ZLOW = {11: 258.0, 12: 205.0, 13: 190.0}; DROP = {8: 2.0, 9: 3.0, 10: 5.0, 11: 14.0, 12: 8.0, 13: 60.0}
_R4Z = pl([(1420, 942), (1500, 988), (1600, 1048), (1800, 1160), (1990, 1262), (2100, 1286), (2400, 1296), (2700, 1288), (2790, 1280), (3000, 1222), (3300, 1143),
           (3600, 1055), (3780, 1004)])
LEAN = 0.58          # the side glass's lean in: mm inward a mm of height (front view: belt 768 at 935, the glass's top ~560 at 1296)
_R4T = pl([(3780, 1004), (3900, 993), (te_x(4), 975)])
def _r4(x):
    """row 4: on the wing midway between the shut line and the crest (a level ledge), then the side glass's top, behind the
    quarter glass the hatch side's lower edge: a convex arc between rows 3 and 5"""
    y3, z3, y5, z5 = R3[0](x), R3[1](x), R5[0](x), R5[1](x)
    front = ((y3 + y5) / 2, (z3 + z5) / 2 + 3.0)
    if x >= 3780:
        z = min(max(_R4T(x), z5 + 8), z3 - 8); t = (z3 - z) / (z3 - z5); return y3 + (y5 - y3) * (1 - (1 - t) ** 2), z
    z = _R4Z(x); cab = (y5 - LEAN * (z - z5), z)
    w = min(max((x - 1380.0) / 90.0, 0.0), 1.0); w = w * w * (3 - 2 * w)
    return front[0] + (cab[0] - front[0]) * w, front[1] + (cab[1] - front[1]) * w
# the arches (BP): the ring the panels end on is the opening + LIP (the black lip rolled in at export)
LIP = 44.0          # v2: the black arch flare's band (PH rear34_red2: ~60 mm proud flares round both arches)
FLARE_OUT = 12.0          # how far the flare's lower edge stands out of the body side
RING_F = (825.0, 289.0, 340.0 + LIP); RING_R = (3225.0, 289.0, 345.0 + LIP)
def ringpt(A, deg):
    x = A[0] - A[2] * math.cos(math.radians(deg)); return (x, R7[0](x) - 2.0, A[1] + A[2] * math.sin(math.radians(deg)))
def ring_deg(A, x): return math.degrees(math.acos(max(-1.0, min(1.0, (A[0] - x) / A[2]))))
def ring_at_z(A, z, back):
    dx = math.sqrt(max(A[2] ** 2 - (z - A[1]) ** 2, 0.0)); x = A[0] + (dx if back else -dx); return (x, R7[0](x) - 2.0, z)
AF8 = ring_at_z(RING_F, Z8(600.0), False); AB8 = ring_at_z(RING_F, Z8(1010.0), True); QT8 = ring_at_z(RING_R, Z8(3030.0), False); B68 = ring_at_z(RING_R, Z8(3420.0), True)          # (v2: on row 8's own height)

def pt(r, x):
    """the skin's point on row r at x (rows are splines along the car: the loft's guide curves)"""
    if r == 0: return (x, 0.0, Z0(x))
    if r in (1, 2):
        z0 = Z0(x); z3 = R3[1](x); k = 0.12 if r == 1 else 0.5; return (x, (Y1 if r == 1 else Y2)(x), z0 - k * (z0 - z3))
    if r == 3: return (x, R3[0](x), R3[1](x))
    if r == 4: y, z = _r4(x); return (x, y, z)
    if r in (5, 6, 7): R = (R5, R6, R7)[r - 5]; return (x, R[0](x), R[1](x))
    if r == 8:
        if AF8[0] < x < AB8[0]: return ringpt(RING_F, ring_deg(RING_F, x))
        if QT8[0] < x < B68[0]: return ringpt(RING_R, ring_deg(RING_R, x))
        return (x, R7[0](x) - DROP[8], Z8(x))
    z = Z9(x) if r == 9 else Z10(x) if r == 10 else ZLOW[r]
    return (x, R7[0](x) - DROP[r], z)

# ------------------------------------------------------------------------------------------------ the face (147 §0-2 #1: first)
# v2: the face fitted to the STRAIGHT FRONT PHOTO (PH front_straight_white.jpg) through a pinhole camera fitted to the body's
# own points only (the bonnet's lip, the roof's top, the tyres' contact, the wing's width at the lamps, the mirrors:
# ae86_gate.py; ~4.27 m away, ~2.24 mm a pixel at the face), every lamp edge read off the photo and taken back onto the face:
#   the unit (its housing) y 318..790 (round the corner), z 592..722 (a black housing strip ~20 mm under the bonnet's lip, the
#   glass y 323.., z 598..703); the main lamp (its chrome frame) y 330..576, z 606..692; the outer clear lamp 586..676; the
#   amber corner from 680 round the end; the grille between the units y +-318 (black, fine slats, a small clear lamp at each
#   end y 224..300 z 613..690); under the units the bumper's body-colour top roll z ~594..561, then the black bumper
#   (turn lamps y 432..654 z 492..542, the upper slot y 0..336 z 503..542, the lower intake y 0..512 z 387..435, the lip
#   to z ~300). v1's face was read off the blueprint's front view (5.8 mm a pixel): the grille was 40 mm too wide, the
#   lamps ~20 mm too high and the main lamp too narrow.
# the face's plan (BP plan: straight across the middle, the corners turning back from y ~650): a slight bow across the
# grille and the main lamps, the outer lamp turned ~15 deg, the amber corner wrapping round onto the side to x 330
F_X = pl([(0, 106), (200, 108), (341, 112), (480, 119), (610, 130), (660, 140), (700, 152), (728, 168), (745, 188), (756, 210), (768, 240), (781, 276), (792, 330)])
RAKE = 0.35
def hlx(y, z): return F_X(y) + RAKE * (z - 670) * min(max((786 - y) / 40, 0), 1)
def hp(y, z): return (hlx(y, z), y, z)
HL_OUT = [hp(339, 588), hp(339, 722), hp(480, 722), hp(610, 722), hp(700, 721), hp(728, 720), hp(741, 718), hp(749, 714), hp(752, 708),
          hp(752, 592), hp(750, 589), hp(747, 588), hp(728, 588), hp(660, 588), hp(480, 588)]          # the housing: inner foot, up, along the top, round the end, back along the foot
HL_GL = [hp(344, 595), hp(344, 704), hp(480, 704), hp(610, 704), hp(700, 703), hp(728, 702), hp(736, 700), hp(745, 697), hp(748, 692),
         hp(748, 599), hp(746, 596), hp(743, 595), hp(728, 595), hp(660, 595), hp(480, 595)]          # the glass inside it (the same points' order; ae86_gate.py's photo fit)
# the bowls (PH): the main lamp a wide rounded rectangle, the outer clear lamp; (y, z, half width, half height, the floor's
# depth behind the opening, squareness)
HL_BOWLS = [(479.0, 648.0, 127.0, 42.0, 22.0, 0.30), (670.0, 648.0, 42.0, 42.0, 22.0, 0.42)]
HL_PLATE = 12.0
HL_SPLIT = 718.0         # the amber corner lamp from here round the end
def hl_din(y):
    """into the car, square to the lamp band's face in plan: it turns with the corner"""
    e = 3.0; t = Vector((F_X(y + e) - F_X(y - e), 2 * e, 0)).normalized(); return Vector((t.y, -t.x, 0)).normalized()
LIP_Z = 728.0          # the bonnet's front lip's foot (it stands over the lamps and the grille)
BLEAD = [hp(0, 786), hp(200, 786), hp(400, 786), hp(600, 785), hp(700, 784)]          # the bonnet's leading edge (its lip's top)
LEAD = {3: hp(700, 784), 4: hp(740, 780), 5: (285.0, 790.0, 770.0), 6: hp(752, 708), 7: hp(752, 650), 8: hp(752, 592)}          # the wing's front edge: the corner above the lamp, the lamp's end
G_BAND = [(0.0, 722.0), (337.0, 722.0), (337.0, 588.0), (0.0, 588.0)]          # the grille (y, z)
G_SLOT = [(0.0, 700.0), (212.0, 700.0), (222.0, 694.0), (222.0, 651.0), (212.0, 645.0), (0.0, 645.0)]          # its slatted opening (sunk)
G_LAMP = (238.0, 318.0, 609.0, 692.0)          # the small clear lamp at each end of the grille (y0, y1, z0, z1; painted)
def gx(y, z): return hlx(y, z)
FB_OUT = pl([(0, 0), (300, 4), (500, 14), (620, 33), (700, 60), (760, 105), (795, 170), (812, 260), (818, 330)])          # the bumper's face in plan
_FBSET = pl([(262, 40), (270, 16), (285, -6), (330, -6), (355, 0), (465, 0), (550, 0.5), (578, 3)])          # (the lower lip stands a little proud: PH)          # its profile: set back with height
def fb_nx(y):
    e = 2.0; t = Vector((FB_OUT(y + e) - FB_OUT(max(y - e, 0.0)), 2 * e if y > 2 else e)).normalized(); return abs(t.y)
def fb_x(y, z): return FB_OUT(y) + _FBSET(z) * fb_nx(y)

TL_OUT = [(304.0, 694.0), (304.0, 861.0), (762.0, 861.0), (766.0, 694.0)]          # v2: the outer end round the corner (wrap)          # the tail lamp (BP rear: red y 300..722 z 690..855, the amber end a little further: PH)
HATCH_Y = 635.0; HATCH_Z = 867.0; TONGUE_Y = 300.0; TONGUE_Z = 594.0          # the hatch's rear face: full width down to 872, the garnish between the lamps to the bumper

# ------------------------------------------------------------------------------------------------ the columns (shut lines)
COLS = [('lead', {3: 206}), ('af', {3: 600, 7: 646}), ('ab', {0: 1004, 7: 1004}),          # af / ab: the front arch's ends at row 8 (columns kept upright over it: no skewed cells)
        ('br', {0: 1340, 1: 1345, 2: 1355, 3: 1365, 4: 1380, 5: 1385, 6: 1372, 7: 1365, 8: 1362, 10: 1364, 11: 1370}),          # rows 0..3: the bonnet's rear edge = the cowl strip's front
        ('sf', {0: 1390, 1: 1395, 2: 1405, 3: 1420, 4: 1420, 5: 1420, 6: 1402, 7: 1396, 8: 1398, 9: 1400, 10: 1402, 11: 1405}),
        ('sa', {0: 1480, 1: 1490, 2: 1500, 3: 1530, 4: 1530}), ('st', {0: 1995, 1: 2000, 2: 2002, 3: 1995, 4: 2010}),
        ('bp', {0: 2600, 3: 2640, 4: 2665, 5: 2700}),          # the door glass's rear (the black sash's front)
        ('dr', {0: 2720, 4: 2745, 5: 2760, 6: 2765, 7: 2768, 8: 2770, 9: 2768, 10: 2765, 11: 2755}),
        ('gt', {0: 2945, 1: 2945, 2: 2943, 3: 2940, 4: 2850, 5: 2855, 6: 2830, 8: 2815}),          # rows 0..3 the roof's rear (the hatch's shut line, BP plan ~2934, kit ~2960), row 4 the quarter glass's front
        ('qt', {0: 3036}), ('b6', {0: 3404}),          # the rear arch's ends at row 8, upright above it (rows 9+: the ring)
        ('qg', {0: 3828, 3: 3828, 4: 3780, 5: 3720, 7: 3720, 8: 3560}),          # the hatch glass's foot, the quarter glass's rear corner
        ('bs', {0: 3960, 7: 3960, 8: 3700}), ('te', {0: 4005})]
CI = {n: i for i, (n, _) in enumerate(COLS)}
OVER = {}
for r_ in (8, 9, 10, 11): OVER[('bs', r_)] = (3700.0, R7[0](3700) - DROP[r_], float(Z8(3700) if r_ == 8 else Z9(3700) if r_ == 9 else Z10(3700) if r_ == 10 else ZLOW[11]))          # the rear bumper's side seam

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
    if c == 'te': y, z = TE[min(r, 9)]; return tp(y, z)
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
    # 147 §0-2 #3: no crowd of stations at a kink by a segment's end (a row bending there drew five stations within 20 mm:
    # sliver triangles down the whole column): stations closer than MIN_STEP mm along the car are dropped
    L = max(abs(segpt(cA, cB, r, 1.0)[0] - segpt(cA, cB, r, 0.0)[0]) for r in rows); keep = [0.0]
    for t in out[1:]:
        if (t - keep[-1]) * L >= MIN_STEP and (1.0 - t) * L >= MIN_STEP: keep.append(t)
    return keep + [1.0]
MIN_STEP = 45.0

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
CH_COLS = ['br', 'sf', 'sa', 'st', 'bp', 'dr', 'gt', 'qt', 'b6', 'qg', 'bs', 'te']
_G = {}
def G_line(r, c0, c1):
    if 'g' not in _G: _G['g'] = Grid(CH_COLS, [0, 3, 4, 5])
    return _G['g'].line(r, c0, c1)
def chassis():
    """the body with every bolt-on part off: its skin where no part covers it, its fixed glass, and its structure"""
    body = Part('body'); ws = Part('ws'); qg = Part('qg')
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
                elif m == 'qg': qg.face(q, 'glass')
                else: body.face(q, m)
    put(lambda r, c: 'rubber' if I(c) < I('sf') else 'ws', 0, 3, 'br', 'st')          # the cowl strip (the windscreen frame's rubber), the windscreen
    for q, _, _ in G.cells(0, 3, 'st', 'gt', fine_top=False, fine_bot=True): body.face(q, 'paint')          # the roof: every other station
    put(lambda r, c: 'paint', 3, 4, 'br', 'te')          # the A-pillar, the roof's edge, beside the hatch the strip over the quarter glass
    put(lambda r, c: 'paint', 4, 5, 'br', 'sf')          # the A-pillar's foot
    put(lambda r, c: 'painted.seal' if I(c) < I('gt') else 'qg' if I(c) < I('qg') else 'paint', 4, 5, 'dr', 'te')          # the black B-pillar, the quarter glass, the quarter's top behind it
    put(lambda r, c: 'paint', 5, 7, 'dr', 'te')
    for q, _, _ in G.cells(7, 8, 'dr', 'qt') + G.cells(7, 8, 'b6', 'te'): body.face(q, 'paint')
    put(lambda r, c: 'paint', 7, 8, 'qt', 'b6')          # over the rear arch: every station (the ring)
    for r in (8, 9, 10):          # the two-tone (v2): the moulding's black band, the body-colour stripe, the black lower body
        for q, _, _ in G.cells(r, r + 1, 'dr', 'qt', fine_top=False): body.face(q, TWO_TONE(r))
    put(lambda r, c: TWO_TONE(r), 8, 11, 'b6', 'bs')
    put(lambda r, c: LOWER, 8, 9, 'bs', 'te')          # behind the rear bumper's side the black band runs on round the corner into the tail's band under the lamps
    OFFC = lambda e: not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05)
    def ws_seal(e):
        a, b = e.verts[0].co, e.verts[1].co
        if abs(b.y - a.y) < abs(b.x - a.x): return 44.0
        return 62.0 if (a.x + b.x) / 2 < 1700 else 50.0          # 147 §5-10: the frame ~2.7 % of the glass's width, as the E46's
    for src, seal, sm in ((ws, ws_seal, 'rubber'), (qg, 28, 'dark')):
        g, s = CB.glass_and_seal(list(src.bm.faces), seal=seal, recess=4, thick=0, glass='glass', seal_mat=sm, e_pred=OFFC); CB.join(body.bm, g); CB.join(body.bm, s); g.free(); s.free()
    st = Part('body_struct')
    tail_panel(body, st)
    lamp_buckets(st)
    structure(st)
    return body, st

def tail_panel(body, st):
    """the tail's body panels round the hatch and the lamps: beside the hatch's rear face above the lamp (body colour), the
    black under the lamps down to the bumper's top; the lamp's bucket (a dark tray 30 mm behind its outline)"""
    TL = tl_loop(); top = TL[:TL_N]; foot = TL[TL_N:]          # (top: inner end out; foot: outer end in)
    up = [tp(HATCH_Y, 985.0)] + [tp(*TE[k]) for k in (4, 5, 6)] + [q for q in reversed(top) if q[1] > HATCH_Y + 1] + [tp(HATCH_Y, top[0][2])]          # beside the hatch above the lamp, the corner beside it
    poly_fill(body, up, 'paint', (1, 0.3, 0.3))
    low = [tp(304.0, TE[9][1]), tp(*TE[9]), tp(*TE[8]), tp(*TE[7])] + foot
    poly_fill(body, low, LOWER, (1, 0.1, 0))
    N = lambda q: t_out(q[1], q[2]); R1 = [tuple(Vector(q) - N(q) * 30) for q in K.inset(TL, 6.0)]; c = mid(TL)
    K.bands(st, [TL, R1], ['dark'], lambda m: tuple(Vector(c) - Vector(m)))
    for k in range(TL_N - 1): a_, b_ = R1[k], R1[k + 1]; d_, e_ = R1[-1 - k], R1[-2 - k]; st.face([a_, b_, e_, d_], 'dark', tuple(N(a_)))
    # the gap between the garnish and the lamp: a dark wall
    st.face([tp(300, TONGUE_Z), tp(304, TONGUE_Z), (tp(304, 860)[0] - 30, 304, 860), (tp(300, 860)[0] - 30, 300, 860)], 'dark', (1, 0, 0))

def lamp_buckets(st):
    """the head lamp's bucket: its outline taken 60 mm back into the car, a back wall (seen with the lamp off)"""
    O = HL_OUT; din = lambda q: hl_din(q[1]); R1 = [tuple(Vector(q) + din(q) * 60) for q in K.inset(O, 4.0)]; c = mid(O)
    K.bands(st, [O, R1], ['dark'], lambda m: tuple(Vector(c) - Vector(m)))
    poly_fill(st, R1, 'dark', (-1, 0.2, 0))
    # behind the centre garnish: the radiator support's face (seen with the garnish off)
    st.face([(gx(0, 586) + 60, 0, 586), (gx(337, 586) + 60, 337, 586), (gx(337, 722) + 60, 337, 722), (gx(0, 722) + 60, 0, 722)], 'painted.plastic', (-1, 0, 0))

def structure(b):
    """the chassis behind the parts (147 §4 C2..C6). Left half (the body is mirrored). Paint = body colour (pressed steel),
    dark = black boxes, painted.alu = the beams, painted.core = a core's face. Sections EST (no bumper-off photo)"""
    # ---- front: the bumper's reinforcement on its stays to the frame rails (EST), the tow eye
    box(b, 70, 110, 0, 640, 440, 520, 'painted.alu', skip=('z0',))
    box(b, 110, 230, 420, 480, 450, 510, 'painted.alu', skip=('x0', 'z0'))
    box(b, 230, 1380, 400, 480, 280, 400, 'paint', skip=('x1', 'z0'))
    box(b, 220, 232, 400, 480, 280, 440, 'paint', skip=('x1', 'z0'))
    box(b, 90, 130, 330, 370, 300, 330, 'dark', skip=('z0', 'x1'))
    # the radiator support: posts, top bar under the bonnet's lip, bottom bar, the core, the fan's shroud
    box(b, 250, 285, 480, 560, 300, 730, 'painted.plastic', skip=('z0', 'z1'))
    box(b, 230, 330, 0, 640, 730, 760, 'paint', skip=('z0',))
    box(b, 250, 285, 0, 520, 290, 330, 'paint', skip=('z0',))
    box(b, 285, 300, 0, 470, 330, 700, 'painted.core', skip=('x1', 'z0', 'z1'))
    box(b, 300, 380, 0, 470, 330, 700, 'dark', skip=('x0', 'z0'))
    # ---- the engine bay's floor, the inner fenders (body colour), the apron rail, the strut towers, the firewall
    b.face([(380, 0, 200), (1380, 0, 200), (1380, 600, 200), (380, 600, 200)], 'dark', (0, 0, 1))
    b.face([(380, 600, 200), (1380, 600, 200), (1380, 600, 420), (380, 600, 420)], 'dark', (0, -1, 0))
    apron = [(330, 600, 420), (1380, 600, 420), (1380, 680, 890), (1100, 680, 860), (800, 678, 815), (330, 670, 760)]
    b.face(apron, 'paint', (0, -1, 0.3))
    rail = [(x, R3[1](x) - 40.0) for x in (330, 600, 900, 1150, 1380)]          # the apron rail the wing bolts to: 40 under the shut line
    for (xa, za), (xb, zb) in zip(rail, rail[1:]):
        b.face([(xa, 640, za), (xb, 640, zb), (xb, 698, zb), (xa, 698, za)], 'paint', (0, 0, 1)); b.face([(xa, 640, za - 46), (xb, 640, zb - 46), (xb, 640, zb), (xa, 640, za)], 'paint', (0, -1, 0))
    sp = [(740, 540, 800), (910, 540, 800), (930, 600, 790), (930, 660, 740), (740, 660, 740), (720, 600, 790)]          # the strut tower's top (EST height; the bay photo: a round top beside the cam cover)
    b.face(sp, 'paint', (0, 0, 1))
    for a, c in zip(sp, sp[1:] + sp[:1]): b.face([a, c, (c[0], min(c[1], 600.0), 420), (a[0], min(a[1], 600.0), 420)], 'paint', tuple(Vector(mid([a, c])) - Vector((825, 600, 600))))
    b.face([(1380, 0, 200), (1380, 680, 200), (1380, 690, 900), (1380, 0, 950)], 'dark', (-1, 0, 0))
    box(b, 1340, 1395, 0, 660, 905, 950, 'dark', skip=('z1', 'y0', 'z0'))
    b.face([(1340, 0, 950), (1395, 0, 950), (1395, 660, 935), (1340, 660, 935)], 'dark', (0, 0, 1))
    # the front wheel well: the liner's inner wall (beside the engine bay), dark
    xc, zc, r0 = RING_F; r = (r0 - LIP - 3) * 0.96
    arc = [(xc - r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    b.face([(x, 605, z) for x, z in arc] + [(arc[-1][0], 605, 200), (arc[0][0], 605, 200)], 'dark', (0, 1, 0))
    # ---- the doors' openings: the hinge post behind the wing's rear edge, the B-pillar's jamb, the sill's step
    hp_ = [colpt('sf', r) for r in range(5, 12)]
    for a, c in zip(hp_, hp_[1:]):          # (dark over 720: the kick panel and the dash's end cover it; from the seat it showed body colour by the A-pillar's foot)
        b.face([(a[0] - 4, a[1] - 3, a[2]), (c[0] - 4, c[1] - 3, c[2]), (c[0] - 4, 690, c[2]), (a[0] - 4, 690, a[2])], 'dark' if min(a[2], c[2]) > 720 else 'paint', (1, 0, 0))
    bp_ = [colpt('dr', r) for r in range(5, 12)]
    for a, c in zip(bp_, bp_[1:]): b.face([(a[0] + 4, a[1] - 3, a[2]), (c[0] + 4, c[1] - 3, c[2]), (c[0] + 4, 690, c[2]), (a[0] + 4, 690, a[2])], 'dark' if min(a[2], c[2]) > 600 else 'paint', (-1, 0, 0))          # (v2: dark over 600: looking back from the seat it showed body colour behind the door card)
    s0, s1 = colpt('sf', 11), colpt('dr', 11)
    b.face([(s0[0], 790, 254), (s1[0], 790, 254), (s1[0], 680, 258), (s0[0], 680, 258)], 'painted.scuff', (0, 0, 1))
    a6 = colpt('ab', 11)[0] + 10; q2 = colpt('qt', 11)[0] - 10
    b.face([(a6, 790, 254), (q2, 790, 254), (q2, 790, 200), (a6, 790, 200)], LOWER, (0, 1, 0))
    b.face([(a6, 790, 200), (q2, 790, 200), (q2, 680, 200), (a6, 680, 200)], 'dark', (0, 0, -1))
    # ---- the underbody: one dark floor between the bumpers' tucked feet
    b.face([(230, 0, 200), (4000, 0, 200), (4000, 600, 200), (230, 600, 200)], 'dark', (0, 0, -1))
    # ---- the cabin box (dark) round the interior kit (ae86_interior: floor 250)
    b.face([(1380, 0, 215), (2950, 0, 215), (2950, 760, 215), (1380, 760, 215)], 'dark', (0, 0, 1))
    b.face([(2950, 760, 215), (3420, 700, 215), (3420, 700, 940), (2950, 735, 930)], 'dark', (0, -1, 0))
    # ---- the rear wheel's tub: from the arch liner's end in to y 360, its top flat at z 640
    xc, zc, r0 = RING_R; r = (r0 - LIP + 5) * 0.97; y0, y1, ztop, zlow = 600.0, 360.0, 640.0, 200.0
    arc = [(xc - r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(0, 181, 15)]; xl, xr = arc[0][0], arc[-1][0]
    b.face([(xl, y0, ztop), (xr, y0, ztop)] + [(x, y0, z) for x, z in reversed(arc)], 'dark', (0, 1, 0))
    prof = [(xl, zlow), (xl, ztop), (xr, ztop), (xr, zlow)]
    for (xa, za), (xb, zb) in zip(prof, prof[1:]): b.face([(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], 'dark', (xc - (xa + xb) / 2, 0, zc - (za + zb) / 2))
    b.face([(x, y1, z) for x, z in prof], 'dark', (0, 1, 0))
    # ---- the hatch's opening: the luggage floor (EST height), its side walls, the back panel's inside, the gutter
    b.face([(3380, 0, 560), (4030, 0, 560), (4030, 700, 560), (3380, 700, 560)], 'painted.carpet', (0, 0, 1))
    b.face([(3380, 700, 560), (4030, 700, 560), (3990, 650, 960), (3380, 700, 960)], 'painted.carpet', (0, -1, 0))
    gl = G_line(3, 'gt', 'te')[:-1]
    for a, c in zip(gl, gl[1:]):
        b.face([(a[0], a[1] - 4, a[2] - 2), (c[0], c[1] - 4, c[2] - 2), (c[0], c[1] - 4, c[2] - 30), (a[0], a[1] - 4, a[2] - 30)], 'rubber', (0, 1, 0))          # (v2: the weatherstrip, not body colour: it showed from the seat)
        b.face([(a[0], a[1] - 4, a[2] - 30), (c[0], c[1] - 4, c[2] - 30), (c[0], c[1] - 26, c[2] - 30), (a[0], a[1] - 26, a[2] - 30)], 'rubber', (0, 0, 1))
    xb_ = tp(0, HATCH_Z)[0] - 24          # inside the garnish everywhere (the tail leans: at 610 it stood behind the garnish's top and showed through it)
    b.face([(xb_, 0, 560), (xb_, 300, 560), (xb_, 300, 866), (xb_, 0, 866)], 'paint', (1, 0, 0))          # the back panel seen through the garnish's opening
    b.face([(xb_, 0, 560), (4030, 0, 560), (4030, 300, 560), (xb_, 300, 560)], 'paint', (0, 0, 1))
    # ---- rear: the bumper's reinforcement (EST), the rails' ends, the floor under the boot
    box(b, xb_ + 10, xb_ + 50, 0, 600, 440, 520, 'painted.alu', skip=('z0',))
    box(b, 3700, xb_ + 10, 380, 460, 300, 420, 'paint', skip=('x0', 'z0', 'z1'))
    b.face([(xb_ + 50, 0, 300), (xb_ + 50, 740, 300), (3600, 740, 300), (3600, 0, 300)], 'dark', (0, 0, -1))
    b.face([(3700, 760, 590), (4030, 772, 590), (4030, 772, 330), (3700, 760, 330)], LOWER, (0, 1, 0))          # the quarter's corner behind the bumper's side
    # ---- the front corner behind the bumper's side: a dark splash shield
    b.face([(330, 680, 600), (480, 780, 600), (480, 780, 220), (330, 680, 220)], 'dark', (-0.3, 1, 0))

def engine():
    """147 §0-2 #7: the engine bay is never a black box. The twin-cam four's readable masses (docs/reference/ae86/user/
    engine_bay_4age.jpg read by eye, sizes EST): the long cam cover along the car (dark, a lighter middle strip over the
    plug wells), the intake plenum on the car's right (aluminium) with its runners, the exhaust side's heat shield on the
    left, the block under them; the battery box at the front left, the washer tank front right, the brake booster on the
    firewall (right-hand drive). Whole car (not mirrored: the masses differ side to side). The engine workshop's mesh takes
    this place later (the same BAY)"""
    e = Part('engine', mirror=False)
    box(e, 560, 1020, -110, 150, 540, 700, 'painted.block', skip=('z0',))          # the block and head
    box(e, 570, 1010, -95, 135, 700, 772, 'painted.camcover', skip=('z0',))         # the cam cover
    box(e, 580, 1000, -18, 58, 772, 784, 'painted.plugs', skip=('z0',))            # the plug wells' strip
    box(e, 620, 980, -330, -190, 600, 742, 'painted.alu', skip=('z0',))            # the plenum
    for k in range(4):          # its four runners into the head
        x0 = 640 + k * 90; box(e, x0, x0 + 46, -190, -110, 610, 668, 'painted.alu', skip=('z0',))
    box(e, 380, 620, -330, -250, 630, 690, 'painted.hose', skip=('z0',))          # the intake duct forward to the air box
    box(e, 600, 980, 150, 260, 520, 690, 'painted.shield', skip=('z0',))          # the exhaust side's heat shield
    box(e, 400, 600, 430, 610, 520, 720, 'painted.battery', skip=('z0',))         # the battery
    box(e, 400, 560, -610, -470, 520, 700, 'painted.tank', skip=('z0',))          # the washer tank
    n = 12; c = (1330.0, -480.0, 760.0)
    R0 = [(c[0], c[1] + 120 * math.cos(2 * math.pi * k / n), c[2] + 120 * math.sin(2 * math.pi * k / n)) for k in range(n)]; R1 = [(1250.0, q[1], q[2]) for q in R0]
    K.bands(e, [R0, R1], ['painted.block'] * 1, lambda m: (0, m[1] - c[1], m[2] - c[2])); e.face(R1, 'painted.block', (-1, 0, 0))          # the brake booster
    return e

# ================================================================================================ THE PARTS
def fender():
    """the front wing (left): its top ledge from the bonnet's shut line (row 3) to the crest, the side down to the bumper's
    top and the arch, behind the arch to the door's bottom (the two-tone's black under row 8); the corner over the lamp's
    end (front facing, between the bonnet's lip and the crest)"""
    p = Part('fender_L', mirror=False); G = Grid(['lead', 'af', 'ab', 'br', 'sf'], [3, 4, 7, 8], step=180)
    G.fill(p, 3, 5, 'lead', 'br', 'paint'); G.fill(p, 5, 8, 'lead', 'sf', 'paint'); G.fill(p, 8, 11, 'ab', 'sf', lambda r, c: TWO_TONE(r))
    patch = [LEAD[3], LEAD[4], LEAD[5], LEAD[6]] + [HL_OUT[k] for k in (7, 6, 5, 4)]
    poly_fill(p, patch, 'paint', (-1, 0.3, 0.2))
    return p
def door():
    """the door (left): the glass between the black mirror sail and the black sash, the skin below the belt, black under
    the two-tone line, the inner skin (the door card is the interior kit's)"""
    p = Part('door_L', mirror=False, hinge='doorL'); G = Grid(['sf', 'sa', 'st', 'bp', 'dr'], [4, 5, 6, 11])
    gl = Part('_dg')
    G.fill(gl, 4, 5, 'sa', 'bp', 'glass')
    G.fill(p, 4, 5, 'sf', 'sa', 'painted.seal'); G.fill(p, 4, 5, 'bp', 'dr', 'painted.seal')
    G.fill(p, 5, 8, 'sf', 'dr', 'paint')
    G.fill(p, 8, 11, 'sf', 'dr', lambda r, c: TWO_TONE(r))          # (every station: coarse cells under the thin stripe rows fanned into slivers)
    g, s = CB.glass_and_seal(list(gl.bm.faces), seal=28, recess=4, thick=0, glass='glass', seal_mat='dark'); CB.join(p.bm, g); CB.join(p.bm, s); g.free(); s.free()
    out = G.line(5) + [colpt('dr', r) for r in range(6, 12)] + G.coarse_line(11)[-2::-1] + [colpt('sf', r) for r in range(10, 5, -1)]
    inner(p, out, (0, -100, 0), (0, -14, 0))
    return p
def skirt():
    """the sill (rocker) under the doors, black: the two-tone's lowest band, turned under"""
    p = Part('skirt_L', mirror=False); G = Grid(['ab', 'sf', 'dr', 'qt'], [11], step=260)
    G.fill(p, 11, 13, 'ab', 'qt', lambda r, c: LOWER if r == 11 else 'dark'); return p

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

# ---- the bonnet: its own grid; each section from the centre line (x0) to its shut point on row 3; its front lip stands
# down over the lamp band (z 786 -> 733) on the face's plane
_BX0 = pl([(206, 150), (480, 440), (900, 872), (1365, 1340)])          # the section's centre x by its shut point's x
BT = [0.0, 0.229, 0.457, 0.640, 0.823, 1.0]
BLEAD = [hp(700 * t, 786 - 2 * t) for t in BT]
LIPB = [hp(700 * t, LIP_Z) for t in BT]
def cowl_pt(y):
    """the cowl strip's front edge (the 'br' column rows 0..3) at half-width y"""
    P = [colpt('br', r) for r in range(4)]
    for a, b in zip(P, P[1:]):
        if y <= b[1]: return lerp(a, b, max(0.0, (y - a[1]) / (b[1] - a[1])))
    return P[-1]
def bon_col(s, last=False):
    if last: return [(q[0], q[1], q[2] - 3) for q in (cowl_pt(s[1] * t) for t in BT[:-1])] + [(s[0], s[1], s[2] - 3)]
    x0 = _BX0(s[0]); z0 = Z0(x0)
    return [(x0 + (s[0] - x0) * t ** 2.2, s[1] * t, z0 + (s[2] - z0) * t * t) for t in BT[:-1]] + [s]
def bonnet_grid(step=150.0):
    G = Grid(['lead', 'af', 'ab', 'br'], [3], step=step); L = G.line(3)
    return [list(BLEAD)] + [bon_col(q) for q in L[1:-1]] + [bon_col(L[-1], True)]
def bonnet():
    """147 §5-5: one smooth group, its front lip down over the lamps and the garnish, its rear edge tucked 3 mm under the
    cowl strip, a dark inner frame"""
    p = Part('bonnet', hinge='bonnet'); BG = bonnet_grid(); p.grid(BG, 'paint', (0, 0, 1))
    p.grid([BLEAD, LIPB], 'paint', (-1, 0, 0.35))
    bl_ = [LIPB[0]] + [g[0] for g in BG[1:]] + [BG[-1][k] for k in range(1, len(BT))] + [g[-1] for g in BG[-2:0:-1]] + [LIPB[k] for k in range(len(BT) - 1, 0, -1)]
    inner(p, bl_, (0, 0, -32), (0, 0, -10), (260, (40, 0, 0), (10, 0, 0)))
    return p

def grille():
    """the centre garnish between the lamps (PH front34_red: a smoked clear panel flush with the lamps, a dark slot in its
    middle), the slot sunk 35 mm with dark walls, its vanes painted on the floor"""
    p = Part('grille'); F = lambda y, z: (gx(y, z), y, z)
    band = list(G_BAND) + list(G_SLOT[::-1])
    poly_fill(p, [F(*q) for q in band], 'painted.garnish', (-1, 0.1, 0))
    O = [F(y, z) for y, z in G_SLOT]; c = mid(O); Fl = [(q[0] + 35, q[1] * 0.97, q[2] + (2 if q[2] < 670 else -2)) for q in O]
    for k in range(len(O) - 1):
        a, b = O[k], O[k + 1]; m = mid([a, b]); p.face([a, b, Fl[k + 1], Fl[k]], 'dark', (0, c[1] - m[1] if abs(a[2] - b[2]) > 5 else 0, c[2] - m[2]))
    p.face(Fl, 'painted.slot', (-1, 0, 0))
    return p

def head_lamp():
    """the head lamp assembly (147 §5-2, left): a dark bezel 6 mm, the case back to its plate, two shallow bowls (the main
    lamp's wide rounded rectangle, the outer clear lamp), the amber corner round the end; one smooth lens over it all"""
    from mathutils.geometry import tessellate_polygon
    p = Part('headlamp_L', mirror=False); n = ROUND['lamp']; O = HL_OUT; din = lambda q: hl_din(q[1]); C = mid(O)
    back = lambda q, d: tuple(Vector(q) + din(q) * d)
    M0 = [back(q, 1.0) for q in K.inset(O, 1.5)]; Gl = [back(q, 2.0) for q in HL_GL]; R1 = [back(q, HL_PLATE) for q in K.inset(HL_GL, 3.0)]
    K.bands(p, [M0, Gl, R1], ['painted.bezel', 'painted.bezel'], lambda m: tuple(Vector(C) - Vector(m)))          # the black housing (thick over the glass: PH), into the case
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
        holes.append(h); K.bands(p, [h, fl], ['painted.bowlwall'], lambda m, c=c, d=d: tuple(c - Vector(m) - d * 15)); p.face(fl, 'painted.' + ('bowl', 'bowl2')[bi], tuple(-d))
    main = K.clip(R1, 1, None, HL_SPLIT); corner = K.clip(R1, 1, HL_SPLIT, None); v3 = main + holes[0] + holes[1]; flat = lambda L: [Vector((q[1], q[2], 0)) for q in L]
    for t in tessellate_polygon([flat(main), flat(holes[0]), flat(holes[1])]): p.face([v3[i] for i in t], 'painted.hlcase', (-1, 0.2, 0))
    ci = [tuple(q) for q in K.inset(corner, 9.0)]          # the corner lamp: a clear rim round an amber block
    K.bands(p, [corner, ci], ['painted.corner'], lambda m: (-0.6, 0.8, 0)); p.face(ci, 'painted.amber', (-0.6, 0.8, 0))
    E = [back(q, 2.5) for q in K.inset(HL_GL, 1.0)]
    lens_grid(p, E, din, 6.0, lambda y, z: hlx(y, z))
    return p

def t_out(y, z):
    """the tail's outward normal there"""
    e = 2.0; a = Vector(tp(y + e, z)) - Vector(tp(y - e, z)); b = Vector(tp(y, z + e)) - Vector(tp(y, z - e)); n = a.cross(b).normalized()
    return n if n.x > 0 else -n
def tail_lamp():
    """the tail lamp (147 §5-2, left; PH rear34_red / red2 / silver): one wide unit on the tail (y 304..765, z 694..861)
    wrapping round the corner onto the side (v2: BP side shows it from x ~4040 to 4148), a dark bezel, a tray 22 mm deep
    square to the tail's face at each point, its sections painted on the tray's floor (amber outer, red, a clear bar, red:
    ae86_atlas REAR), a lens over it that follows the wrap"""
    p = Part('taillamp_L', mirror=False)
    O = tl_loop(); N = lambda q: t_out(q[1], q[2]); c = Vector(mid(O))
    S1 = [tuple(Vector(q) - N(q) * 1.0) for q in K.inset(O, 4.0)]; S2 = [tuple(Vector(q) - N(q) * 22.0) for q in K.inset(O, 9.0)]
    K.bands(p, [O, S1], ['painted.bezel'], lambda m: tuple(N(m))); K.bands(p, [S1, S2], ['painted.tlwall'], lambda m: tuple(c - Vector(m) + N(m) * 20))
    for k in range(len(S2) // 2 - 1):          # the floor: strips across (the loop is the top edge out, then the foot back)
        a, b = S2[k], S2[k + 1]; d_, e_ = S2[-1 - k], S2[-2 - k]; p.face([a, b, e_, d_], 'painted.tlfloor', tuple(N(mid([a, b, d_]))))
    E = [tuple(Vector(q) - N(q) * 0.5) for q in K.inset(O, 2.5)]
    lens_grid(p, E, lambda q: -N(q), 4.0, lambda y, z: tp(y, z)[0], 'lens', (1.0, 0.5))
    return p
TL_N = 7          # the outline's points along its top and foot (the wrap needs them)
def tl_loop():
    """the tail lamp's outline on the tail: its top edge from the inner end out round the corner, its foot back"""
    (y0, z0), (_, z1), (y1t, _), (y1b, _) = TL_OUT; ys = lambda y1: [y0 + (y1 - y0) * (1 - math.cos(math.pi / 2 * k / (TL_N - 1))) for k in range(TL_N)]
    return [tp(y, z1) for y in ys(y1t)] + [tp(y, z0) for y in reversed(ys(y1b))]

# ---- the hatch (v2). BP plan (the glass's light pane x 3073..3805, half width 510 at its head and 607..625 at its foot, a
# ~17 mm dark frame round it; the hatch's shut line across the roof at x ~2934; kit plan the same: shut line ~2960, glass
# ~3075), BP rear (the glass nearly from C-pillar to C-pillar, its corners rounded), PH rear34_silver / red2 (the large pane
# in a black rubber surround, rounded corners, one wiper; the GT-Apex's black spoiler lip at the glass's foot)
HG_X0 = 3045.0; HG_X1 = 3815.0          # the glass's head and foot (with its rubber)
HG_M0 = 28.0; HG_M1 = 22.0              # the body-colour strip left beside it to the hatch's edge (row 3): head, foot
HG_R0 = 60.0; HG_R1 = 95.0              # its corners' radii in plan: head, foot
HG_SEAL = 34.0                          # the rubber surround's width
HG_G = [0.0, 0.3, 0.573, 0.8, 1.0]      # the glass's columns: fractions of its half width (0.573: at the foot = the garnish's edge TONGUE_Y on the tail)
def _r3y(x): return pt(3, x)[1]
def hatch_z(x, y):
    """the hatch's skin: its cross-section at x through rows 0..3 (a smooth monotone curve in y), held on at the edge"""
    from scipy.interpolate import PchipInterpolator
    P = [pt(r, x) for r in range(4)]; ys = [q[1] for q in P]; zs = [q[2] for q in P]
    return float(PchipInterpolator(ys, zs)(min(max(y, 0.0), ys[-1])))
def hatch_pt(x, y): return (x, y, hatch_z(x, y))
def glass_edge(x):
    """the glass's half width at x (its rubber's outer edge), its plan corners rounded"""
    t = (x - HG_X0) / (HG_X1 - HG_X0); ye = _r3y(x) - (HG_M0 + (HG_M1 - HG_M0) * t)
    if x < HG_X0 + HG_R0: d = HG_X0 + HG_R0 - x; return ye - HG_R0 + math.sqrt(max(HG_R0 ** 2 - d * d, 0.0))
    if x > HG_X1 - HG_R1: d = x - (HG_X1 - HG_R1); return ye - HG_R1 + math.sqrt(max(HG_R1 ** 2 - d * d, 0.0))
    return ye
def hatch_xs():
    """the hatch's stations along the car: the body's own on its side edge (row 3: no crack along the shut line), the glass's
    corners' arcs, the deck's"""
    keep = {round(colx('gt', 0), 1), round(te_x(0), 1)}          # the glass's own stations win over the body's near them (147 §0-2 #3: no slivers)
    for a in (0, 40, 70, 90):
        a = math.radians(a); keep.add(round(HG_X0 + HG_R0 * (1 - math.cos(a)), 1)); keep.add(round(HG_X1 - HG_R1 * (1 - math.cos(a)), 1))
    body = [round(q[0], 1) for q in G_line(3, 'gt', 'te')]
    xs = sorted(keep | {x for x in body if min(abs(x - k) for k in keep) > 30.0})
    return xs
def hatch_cols(x):
    """the cross-section's points at x: the glass's columns (inside its head and foot) and the strip; outside the glass the
    same fractions of the half width as at its head / foot"""
    ys = []
    if HG_X0 <= x <= HG_X1: ge = glass_edge(x); ys = [ge * g for g in HG_G] + [_r3y(x)]
    else:
        x_ = HG_X0 if x < HG_X0 else HG_X1; ge = glass_edge(x_); r3 = _r3y(x_); k = _r3y(x) / r3
        ys = [ge * g * k for g in HG_G] + [_r3y(x)]
    out = [hatch_pt(x, y) for y in ys]; out[-1] = pt(3, x); out[0] = pt(0, x)
    if x >= te_x(0) - 0.5: out = [tp(y, _tail_top(y)) for y in _tail_ys()]
    return out
def _tail_ys():
    ge = glass_edge(HG_X1); r3 = _r3y(HG_X1); k = TE[3][0] / r3; return [ge * g * k for g in HG_G] + [TE[3][0]]
def _tail_top(y): return pl([(TE[k][0], TE[k][1]) for k in range(4)])(y)
def hatch():
    """the hatch (socket `boot`): the wide glass with rounded corners in its black rubber surround, the narrow body-colour
    strips beside it, the head strip under the roof's rear, the deck behind the glass with the black spoiler lip, the rear
    face down to the lamps' top and between the lamps the black garnish with the licence plate's recess; one wiper; a dark
    inner frame"""
    p = Part('boot', hinge='boot'); gl = Part('_hg')
    XS = hatch_xs(); C = [hatch_cols(x) for x in XS]; ng = len(HG_G)
    for i in range(len(XS) - 1):
        a, b = C[i], C[i + 1]; inside = HG_X0 <= XS[i] and XS[i + 1] <= HG_X1
        for j in range(len(a) - 1):
            q = [a[j], b[j], b[j + 1], a[j + 1]]
            if inside and j < ng - 1: gl.face(q, 'glass', (0, 0, 1))
            else: p.face(q, 'paint', (0, 0, 1))
    OFFC = lambda e: not (abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05)
    g, s_ = CB.glass_and_seal(list(gl.bm.faces), seal=HG_SEAL, recess=5, thick=0, glass='glass', seal_mat='rubber', e_pred=OFFC); CB.join(p.bm, g); CB.join(p.bm, s_); g.free(); s_.free()
    ys = _tail_ys()
    cols = [[tp(y, _tail_top(y)), tp(y, 940.0), tp(y, HATCH_Z)] for y in ys]
    p.grid(cols, 'paint', lambda i, j: tuple(t_out(ys[i] + 1, 920)))
    # the garnish between the lamps (black), the licence plate's recess in it (PH rear34_red2 / silver: the plate on the
    # black panel between the lamps; 330 x 165 plate, the recess 370 x 175)
    gy = [0.0, PLATE_R[0], TONGUE_Y]; gz = [HATCH_Z, PLATE_R[2], PLATE_R[1], TONGUE_Z]
    tg = [[tp(y, z) for z in gz] for y in gy]
    p.grid(tg, LOWER, lambda i, j: tuple(t_out(gy[i] + 1, 700)), skip=lambda i, j: i == 0 and j == 1)
    p.pocket(tg, 0, 1, 1, 2, [(PLATE_R[3], 0.0, 'dark')], (-1, 0, 0), floor=LOWER, hint=(1, 0, 0))
    # the inner frame: the boundary loop (centre line, the tail's edge across, the side edge, the head edge back)
    dl = [C[i][0] for i in range(len(XS))] + [q for q in C[-1][1:]] + [C[i][-1] for i in range(len(XS) - 2, -1, -1)] + [q for q in C[0][-2:0:-1]]
    inner(p, dl, (0, 0, -30), (0, 0, -12))
    face = [tp(0, 980), tp(HATCH_Y - 10, 980), tp(HATCH_Y - 10, HATCH_Z + 6), tp(TONGUE_Y - 8, HATCH_Z + 6), tp(TONGUE_Y - 8, TONGUE_Z + 8), tp(0, TONGUE_Z + 8)]
    poly_fill(p, [(q[0] - 28 - PLATE_R[3], q[1], q[2]) for q in face], 'dark', (-1, 0, 0))
    spoiler(p)
    # made whole here (the one wiper is not symmetric)
    full = CB.mirrored(p.bm, weld=True); p.bm.free(); p.bm = full; p.L = CB.mat_layer(full); p.keys = {}; p.mirror = False
    wiper(p)
    return p
PLATE_R = (185.0, 690.0, 856.0, 22.0)          # the plate recess: half width, foot, head, depth

def spoiler(p):
    """the GT-Apex's black spoiler lip on the deck behind the glass (PH rear34_silver; BP side: the lip's tip x ~4040 at
    z ~988; kit side view: the lip kicks up at its rear edge): from the glass's foot back over the deck, rising to +22 mm at its
    trailing edge, which stands 15 mm past the deck's end, a 30 mm tall rear face, its underside back to the deck"""
    x0 = HG_X1 + 18.0; x1 = te_x(0) + 40.0; ys = [0.0, 160.0, 320.0, 450.0, _r3y(te_x(0) - 1.0) - 18.0]
    top = lambda x, y, k: (x, y, hatch_z(min(x, te_x(0) - 1.0), y) + 2.0 + 40.0 * k ** 1.8)          # (the kit's side view: the lip kicks up over the roof's line and past the tail)
    S = []
    for y in ys:
        yy = min(y, _r3y(x0) - 18.0) if y == ys[-1] else y
        col = [top(x0, yy, 0.0)] + [top(x0 + (x1 - x0) * k, y if k > 0.3 else yy, k) for k in (0.35, 0.7, 1.0)]
        e = col[-1]; col += [(e[0] + 4.0, e[1], e[2] - 26.0), (x1 - 70.0, e[1], hatch_z(min(x1 - 70.0, te_x(0) - 1.0), y) + 1.0)]
        S.append(col)
    p.grid(S, LOWER, (0, 0, 1))
    end = S[-1]; poly_fill(p, end, LOWER, (0, 1, 0), plane=(0, 2))
def front_wipers():
    """the windscreen's two wipers parked along its foot (PH front34_white2 / front_straight_white: two black blades low on the
    glass; right-hand drive: both pivots toward the right, the blades pointing left), slim dark boxes lying on the glass"""
    p = Part('wipers', mirror=False)
    foot = [colpt('sf', r) for r in range(4)]; head = [colpt('sa', r) for r in range(4)]
    def on(y, up, out):
        y_ = abs(y); k = next((i for i in range(3) if foot[i][1] <= y_ <= foot[i + 1][1]), 2); t = (y_ - foot[k][1]) / max(foot[k + 1][1] - foot[k][1], 1e-6)
        a = Vector(lerp(foot[k], foot[k + 1], t)); b = Vector(lerp(head[k], head[k + 1], t)); u = (b - a).normalized()
        n = u.cross(Vector((0, 1, 0))).normalized()
        if n.z < 0: n = -n
        q = a + u * up + n * out; return (q.x, -q.y if y < 0 else q.y, q.z)
    for y0, y1 in ((-560.0, -120.0), (-40.0, 400.0)):
        for (u0, u1, w, h, fr) in ((0.0, 1.0, 9.0, 10.0, 0.0), (0.0, 0.35, 7.0, 16.0, 0.0)):          # the blade, the arm's root over the pivot
            ya, yb = y0 + (y1 - y0) * u0, y0 + (y1 - y0) * u1
            lo = [on(ya, 40.0 - w, 3.0), on(yb, 52.0 - w, 3.0), on(yb, 52.0 + w, 3.0), on(ya, 40.0 + w, 3.0)]
            hi = [on(ya, 40.0 - w, 3.0 + h), on(yb, 52.0 - w, 3.0 + h), on(yb, 52.0 + w, 3.0 + h), on(ya, 40.0 + w, 3.0 + h)]
            p.face(hi, 'dark', (0, 0, 1))
            for k in range(4): q = [lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]]; m = mid(q); c = mid(lo); p.face(q, 'dark', (m[0] - c[0], m[1] - c[1], m[2] - c[2]))
    return p
def wiper(p):
    """the rear wiper (one, PH rear34_silver / red2): its pivot under the glass's foot right of the centre, the arm and blade
    lying on the glass up to the left; a slim dark box (its silhouette on the glass reads at a phone's size)"""
    a = (HG_X1 - 40.0, -120.0); b = (HG_X1 - 330.0, 380.0)
    def on(x, y, up): return (x, y, hatch_z(x, abs(y)) + up)
    d = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized(); n = Vector((-d.y, d.x, 0)) * 7.0
    for (u0, u1, w, h) in ((0.0, 0.45, 7.0, 14.0), (0.12, 1.0, 9.0, 10.0)):          # the arm, the blade
        A = Vector((a[0], a[1], 0)) + (Vector((b[0], b[1], 0)) - Vector((a[0], a[1], 0))) * u0; B = Vector((a[0], a[1], 0)) + (Vector((b[0], b[1], 0)) - Vector((a[0], a[1], 0))) * u1
        nn = n * (w / 7.0); lo = [on(A.x - nn.x, A.y - nn.y, 3), on(B.x - nn.x, B.y - nn.y, 3), on(B.x + nn.x, B.y + nn.y, 3), on(A.x + nn.x, A.y + nn.y, 3)]
        hi = [(q[0], q[1], q[2] + h) for q in lo]
        p.face(hi, 'dark', (0, 0, 1))
        for k in range(4): q = [lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]]; m = mid(q); c = mid(lo); p.face(q, 'dark', (m[0] - c[0], m[1] - c[1], 0))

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
    band(BB, OO, LOWER, lambda q: tuple(-x for x in d))          # (the bumper is black resin)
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

# the bumper's openings (BP front + PH front34_red), round outlines banded into its grid (147 §5)
SLOT_U = fillet([(0.0, 528.0), (358.0, 528.0), (358.0, 486.0), (0.0, 486.0)], [0, 10, 10, 0], step=110.0, arc=(2, 2))
TURN = fillet([(460.0, 528.0), (697.0, 528.0), (697.0, 472.0), (460.0, 472.0)], [8, 8, 8, 8], step=100.0, arc=(2, 2))
INTAKE = fillet([(0.0, 414.0), (543.0, 414.0), (543.0, 363.0), (0.0, 363.0)], [0, 14, 14, 0], step=110.0, arc=(2, 3))
# v2 (the user: too thick; PH front_straight_white: a body-colour band ~40 mm under the lamps, then the black bumper):
# top (the lamp band's foot), the shelf's front edge, the band's foot (body colour above), round the slots, round the
# intake, the lip, its foot (~282: v1 went to 262 / 212 and read heavy), turned under
FB_Z = [None, 578.0, 550.0, 465.0, 425.0, 355.0, 285.0, 270.0, 262.0]
FB_PAINT = 2          # rows 0..1 body colour
FB_DD = (0, 0, 0, 0, 0, 0, 4, 14, 50)          # on the side: the lip's tuck
FB_YS = [0.0, 180.0, 372.0, 430.0, 580.0, 718.0, 745.0, 765.0, 778.0]
_RAW = {}
def front_bumper():
    """the front bumper (black resin): its own grid (columns across the face, round the corner, along the side to the arch;
    rows by height), its top a shelf from the lamp band's foot out to its face; the upper slot, the turn lamps' pockets and
    the lower intake banded in (round_hole)"""
    p = Part('bumperF')
    G = []
    for y in FB_YS:
        T = (gx(y, 588.0), y, 588.0) if y < 339 else hp(y, 588.0)
        G.append([tuple(float(v) for v in T)] + [(fb_x(y, z), y, z) for z in FB_Z[1:]])
    for k, ys in enumerate((800.0, 812.0)):          # round the corner: the tops on the lamp's foot as it turns to the side
        T = hp((747.0, 750.0)[k], 588.0); e = 2.0; t = Vector((FB_OUT(ys + e) - FB_OUT(ys - e), 2 * e)).normalized(); nx, ny = -t.y, t.x
        col = [T]
        for m, z in enumerate(FB_Z[1:], 1): dd = _FBSET(z) if m >= 3 else (3.0, 1.0)[m - 1]; col.append((FB_OUT(ys) - nx * dd, ys - ny * dd, z))
        G.append(col)
    gsf = Grid(['lead', 'af'], [8], step=170); seam = gsf.line(8)
    for T in [q for q in seam[:-1] if q[0] < AF8[0] - 25.0]:          # along the side to the arch: the tops on the wing's foot (row 8) (none within 25 mm of the arch's end: a sliver)
        x = T[0]; y0 = R7[0](max(x, 330.0)) - 2.0; col = [T]
        for m, z in enumerate(FB_Z[1:], 1):
            dd = FB_DD[m]; zz = (T[2] + FB_Z[2]) / 2 if m == 1 else z; col.append((x - (0.6 if m >= 6 else 0.0) * dd, y0 - dd, zz))
        G.append(col)
    end = [AF8]
    for m, z in enumerate(FB_Z[1:], 1):
        q = ring_at_z(RING_F, (AF8[2] + FB_Z[2]) / 2 if m == 1 else z, False); end.append((q[0], q[1] - FB_DD[m], q[2]))
    G.append(end); _RAW['bumperF'] = G
    blocks = [(0, 2, 2, 3), (3, 5, 2, 3), (0, 4, 4, 5)]
    inb = lambda i, j: any(a <= i < b and c <= j < d for a, b, c, d in blocks)
    extras = {}
    round_hole(p, G, 0, 2, 2, 3, SLOT_U, fb_x, [(40, 0.05, 'dark')], 'painted.bslot', (1, 0, 0), extras)
    round_hole(p, G, 3, 5, 2, 3, TURN, fb_x, [(8, 0.02, 'dark')], 'painted.turn', (1, 0, 0), extras)
    round_hole(p, G, 0, 4, 4, 5, INTAKE, fb_x, [(45, 0.03, 'dark')], 'painted.mesh', (1, 0, 0), extras)
    cell_e = {}
    for (a, b), pts in extras.items():
        (ia, ja), (ib, jb) = a, b
        cells = [(min(ia, ib), ja - 1), (min(ia, ib), ja)] if ja == jb else [(ia - 1, min(ja, jb)), (ia, min(ja, jb))]
        for c in cells:
            if 0 <= c[0] < len(G) - 1 and 0 <= c[1] < len(G[0]) - 1 and not inb(*c): cell_e.setdefault(c, {})[(a, b)] = pts
    hint = lambda i, j: tuple(x - q for x, q in zip(G[i][j], (700, G[i][j][1] * 0.45, 420)))
    p.grid(G, lambda i, j: 'paint' if j < FB_PAINT else LOWER, hint, skip=lambda i, j: inb(i, j) or (i, j) in cell_e)
    for (i, j), E in cell_e.items():
        cor = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; loop = []
        for k in range(4):
            a, b = cor[k], cor[(k + 1) % 4]; loop.append(G[a[0]][a[1]])
            if (a, b) in E: loop += [q for t, q in sorted(E[(a, b)])]
            elif (b, a) in E: loop += [q for t, q in sorted(E[(b, a)], reverse=True)]
        if len(E) == 1:
            (a, b), = E.keys(); ka = cor.index(a); kb = cor.index(b)
            k = ka if (kb - ka) % 4 == 1 else kb; c4 = [G[q[0]][q[1]] for q in cor[k:] + cor[:k]]; e_ = sorted(E[(a, b)]) if k == ka else sorted(E[(a, b)], reverse=True)
            for q in split_cell([c4[0]] + [q for t, q in e_] + [c4[1]], [c4[2], c4[3]]): p.face(q, 'paint' if j < FB_PAINT else LOWER, hint(i, j))
            continue
        cy_ = sum(q[1] for q in loop) / len(loop); cz_ = sum(q[2] for q in loop) / len(loop); m_ = (fb_x(cy_, cz_), cy_, cz_)
        for k in range(len(loop)): p.face([loop[k], loop[(k + 1) % len(loop)], m_], 'paint' if j < FB_PAINT else LOWER, hint(i, j))
    # the turn lamps' lens over the pocket
    Lz = [(fb_x(y, z) - 1.0, y, z) for y, z in _inset2(TURN, 2.0)]
    p.face(Lz, 'lens', (-1, 0, 0))
    return p
def _inset2(loop, w):
    """a closed (y, z) loop moved in by w"""
    return [(q[1], q[2]) for q in K.inset([(0.0, a, b) for a, b in loop], w)]

# ---- the rear bumper (black resin; BP rear + side): its top a deep shelf from the tail's foot (z 600) out to its face
# (x 4200), the face down to its lip and tucked under; on the side to the seam behind the rear arch (x 3700)
XR = pl([(0, 4200), (400, 4197), (600, 4188), (700, 4168), (760, 4135), (800, 4075), (815, 4000)])
# v2 (the user: the bumpers too thick): the top at the stripe's top (590: the tail now stands ~70 mm further back, so the
# shelf is ~50 mm, not ~130), its top band body colour down to the stripe's foot (530: PH rear34_red2, the red moulding on
# the black bumper), the face's foot 340 (BP side ~323 + the lip), tucked under to 318
RB_Z = [590.0, 587.0, 560.0, 530.0, 440.0, 360.0, 318.0]
RB_PAINT = 3          # rows 0..2 (the shelf, its rounded edge, the band) body colour
_RBSET = pl([(318, 48), (360, 6), (440, 0), (560, 0), (587, 3)])
RB_YS = [0.0, 150.0, 304.0, 450.0, 600.0, 700.0, 760.0, 772.0]
def rear_bumper():
    p = Part('bumperR', mirror=False); seam = [colpt('bs', r) for r in (9, 10, 11)]
    def seam_at(z):
        for a, b in zip(seam, seam[1:]):
            if b[2] <= z <= a[2]: return lerp(a, b, (a[2] - z) / (a[2] - b[2]))
        return seam[-1] if z < seam[-1][2] else seam[0]
    for side in (1, -1):
        G = []
        for y in RB_YS:
            e = 2.0; t = Vector((XR(y + e) - XR(y - e) if y > 2 else 0.0, 2 * e)).normalized(); n = (t.y, -t.x) if y > 2 else (1.0, 0.0)
            col = [tp(y, RB_Z[0]) if y < 772 else tp(*TE[9])]
            for z in RB_Z[1:]: d = _RBSET(z); col.append((XR(y) - n[0] * d, y - n[1] * d, z))
            G.append(col)
        G.append([seam_at(max(z, 300.0)) if k else seam[0] for k, z in enumerate(RB_Z)])
        G = [[(q[0], q[1] * side, q[2]) for q in col] for col in G]
        p.grid(G, lambda i, j: 'paint' if j < RB_PAINT else LOWER, lambda i, j: (1, 0.25 * side, 0.1) if i < len(RB_YS) - 1 else (0.3, side, 0))
    return p

def exhaust():
    """the exhaust's tip (147 §5-13, named exhaust_*: render/live/exhaust.ts): one pipe under the rear bumper on the car's
    left (BP rear, PH rear34_red: y ~470, z ~245, diameter 56), run in from x 3900 to 4185 (longer than wide: the smoke backward)"""
    p = Part('exhaust_L', mirror=False); yc, zc = 470.0, 245.0; m_ = ROUND['pipe']
    r0 = K.ring((3900, yc, zc), 'x', 28, m_); r1 = K.ring((4185, yc, zc), 'x', 28, m_); r2 = K.ring((4185, yc, zc), 'x', 23, m_); r3 = K.ring((4130, yc, zc), 'x', 23, m_)
    K.bands(p, [r0, r1], ['painted.tip'], lambda c: (0, c[1] - yc, c[2] - zc)); K.bands(p, [r1, r2], ['painted.tip'], lambda c: (1, 0, 0)); K.bands(p, [r2, r3], ['dark'], lambda c: (0, yc - c[1], zc - c[2])); p.face(r3, 'dark', (1, 0, 0))
    return p

def mirror_part():
    """the door mirror (black; BP front: y 770..930, z 900..1000; side: x ~1520..1620): a square-ish housing, the glass sunk
    in a dark seal, on a foot from the sail"""
    p = Part('mirror_L', mirror=False, hinge='doorL', mid_z=950.0); n = ROUND['mirror']
    def oval(c, ry, rz, pw=3.2):
        out = []
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n; cy, sz = math.cos(a), math.sin(a); y = c[1] + ry * math.copysign(abs(cy) ** (2 / pw), cy); out.append((c[0] + (y - 860) * 0.10, y, c[2] + rz * math.copysign(abs(sz) ** (2 / pw), sz)))
        return out
    R = [oval((1620, 858, 955), 72, 46), oval((1588, 857, 954), 70, 45), oval((1555, 852, 952), 54, 34), oval((1532, 846, 950), 28, 18)]
    K.bands(p, R, [LOWER] * 3, lambda m: (m[0] - 1580, m[1] - 856, m[2] - 952)); p.face(R[3], LOWER, (-1, 0, 0))
    sc = lambda k, dx: [(q[0] + dx, 858 + (q[1] - 858) * k, 955 + (q[2] - 955) * k) for q in R[0]]
    Ga, Gb = sc(0.88, -2), sc(0.84, -7)
    K.bands(p, [R[0], Ga], [LOWER], lambda m: (1, 0, 0)); K.bands(p, [Ga, Gb], ['dark'], lambda m: (1, 0, 0)); p.face(Gb, 'painted.mirror', (1, 0, 0))
    S0 = [(1450, 762, 952), (1520, 762, 952), (1520, 768, 930), (1450, 768, 930)]; S1 = [(1530, 800, 965), (1580, 800, 965), (1580, 805, 942), (1530, 805, 942)]
    for k in range(4): q = [S0[k], S0[(k + 1) % 4], S1[(k + 1) % 4], S1[k]]; m = mid(q); p.face(q, LOWER, (m[0] - 1515, 0, m[2] - 948))
    return p

# ================================================================================================ the shared shading reference
REF_COLS = ['lead', 'af', 'ab', 'br', 'sf', 'sa', 'st', 'bp', 'dr', 'gt', 'qt', 'b6', 'qg', 'bs', 'te']
def shading_ref():
    """147 §6 normals, §0-2 #2: one smooth reference skin of the whole car, to every part's end (the loft on one dense grid
    over every named column, the bonnet's sections welded on its shut line, the front bumper's grid)"""
    p = Part('_ref'); G = Grid(REF_COLS, [0, 3, 4, 5, 7, 8], step=60.0); I = REF_COLS.index
    def top(r, c):
        i = I(c)
        if i < I('sf'): return 'dark'
        if i < I('st'): return 'glass'
        if r < 3 and I('gt') <= i < I('qg'): return 'glass'
        return 'paint'
    def side(r, c):
        i = I(c)
        if r == 4 and I('sf') <= i < I('sa'): return 'dark'
        if r == 4 and I('sa') <= i < I('bp'): return 'glass'
        if r == 4 and I('bp') <= i < I('gt'): return 'dark'
        if r == 4 and I('gt') <= i < I('qg'): return 'glass'
        return 'paint'
    G.fill(p, 0, 3, 'br', 'te', top); G.fill(p, 3, 8, 'lead', 'te', side); G.fill(p, 8, 13, 'ab', 'qt', 'paint'); G.fill(p, 8, 11, 'b6', 'bs', 'paint')
    p.grid(bonnet_grid(60.0), 'paint', (0, 0, 1))
    if 'bumperF' in _RAW: g = _RAW['bumperF']; p.grid(g, 'paint', lambda i, j: tuple(x - q for x, q in zip(g[i][j], (700, g[i][j][1] * 0.45, 420))))
    return p

# ================================================================================================ finishing: gaps, flanges, arches
def _near_poly(v, line, tol, closed=True):
    q = Vector((v.co.x, abs(v.co.y), v.co.z)); L = list(line) + ([line[0]] if closed else [])
    for a, b in zip(L, L[1:]):
        a, b = Vector(a), Vector(b); d = b - a; t = min(max((q - a).dot(d) / max(d.length_squared, 1e-9), 0), 1)
        if (a + d * t - q).length < tol: return True
    return False
LAMP_LINES = [HL_OUT, tl_loop()]
def on_lamp(e, tol=3.5): return any(_near_poly(e.verts[0], L, tol) and _near_poly(e.verts[1], L, tol) for L in LAMP_LINES)
def on_ring(v):
    return abs(v.co.y) > 600 and v.co.z < 700 and any(abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 4.0 for A in (RING_F, RING_R))
def centre(e): return abs(e.verts[0].co.y) < 0.05 and abs(e.verts[1].co.y) < 0.05
def gap_and_flange(part, gap=GAP, flange=FLANGE, jamb=None, seal=None):
    """147 §5: the part's whole border pulled back (half the gap) along its surface, then turned in as a return flange (none
    on the centre line, on an arch's edge (it gets the lip), or over a lamp's outline); jamb(e): the door opening's deeper flange;
    seal (mm): the door's glass edges up the A- and B-pillars (its seal's and sails' dark edges over the belt) turned in as
    rubber this deep: from the driver's seat the line of sight through the door gap beside the pillar's jamb flange was a
    bright hairline (147 §5-11 "껍데기는 안에서 닫혀야 한다")"""
    bm = part.bm; L = part.L; bm.normal_update()
    E = [e for e in bm.edges if len(e.link_faces) == 1 and not centre(e) and not (on_ring(e.verts[0]) and on_ring(e.verts[1]))]
    paint = [e for e in E if e.link_faces[0][L] in (b'paint', LOWER.encode())]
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
        fs = _flange(bm, JAMB, lambda e: e in set(deep)); K.set_mat([f for f in fs if f.calc_center_median().z <= 930], L, 'paint'); K.set_mat([f for f in fs if f.calc_center_median().z > 930], L, 'rubber')
    # the cabin's openings (147 §5-11, the BCNR33's rule): a free edge round the glass over the belt (the body's, the door's)
    # turns its flange in as rubber, not paint (from the seat a paint flange showed as a silver line along the door top);
    # the two-tone's black edges turn in black (147 §0-2 #4: the return in its edge's own colour)
    def cab(e):
        c = (e.verts[0].co + e.verts[1].co) / 2; return part.name in ('body', 'door_L', 'boot') and 1350.0 < c.x < 4100.0 and c.z > 900.0          # v2: the hatch's and its opening's too (from the seat looking back they showed as body-colour slivers along the hatch glass and the C-pillar)
    low = lambda e: e.link_faces[0][L] == LOWER.encode()
    fc = [e for e in free if cab(e)]; fl = [e for e in free if not cab(e) and low(e)]; fp = [e for e in free if not cab(e) and not low(e)]
    if fp:
        fs_ = _flange(bm, flange, lambda e: e in set(fp)); K.set_mat(fs_, L, 'paint')
        if part.name == 'fender_L':          # v2: the wing's rear top return beside the A-pillar's foot dark (from the seat it showed body colour by the windscreen's corner)
            K.set_mat([f for f in fs_ if f.calc_center_median().x > 1250 and f.calc_center_median().z > 850], L, 'dark')
    if fl: K.set_mat(_flange(bm, flange, lambda e: e in set(fl)), L, LOWER)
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
        on = lambda v: abs(math.hypot(v.co.x - A[0], v.co.z - A[1]) - A[2]) < 4.0 and abs(v.co.y) > 600 and v.co.z < 700
        E_ = [e for e in bm.edges if len(e.link_faces) == 1 and on(e.verts[0]) and on(e.verts[1])]
        if not E_: continue
        inw = lambda v: Vector((0, 1 if v.co.y < 0 else -1, 0)); rad = lambda v: Vector((A[0] - v.co.x, 0, A[1] - v.co.z)).normalized()
        nf0, ne0 = CB.extrude_boundary(bm, E_, lambda v: rad(v) * LIP - inw(v) * FLARE_OUT); K.set_mat(nf0, L, LOWER)          # the flare's face, standing out to its lower edge
        nf1, ne1 = CB.extrude_boundary(bm, ne0, lambda v: inw(v) * (16 + FLARE_OUT) + rad(v) * 3); K.set_mat(nf1, L, LOWER)          # its edge rolled in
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


# ================================================================================================ the whole car
def build(close=False):
    ROUND.update({'lamp': 18, 'pipe': 12, 'fog': 12, 'mirror': 10, 'tl': 18, 'lens': (1.0, 0.72, 0.42, 0.16)} if close else {'lamp': 12, 'pipe': 8, 'fog': 8, 'mirror': 8, 'tl': 10, 'lens': (1.0, 0.6, 0.24)})
    _RAW.clear(); _G.clear()
    body, struct = chassis()
    P = {'body': body, 'bonnet': bonnet(), 'grille': grille(), 'boot': hatch(), 'bumperF': front_bumper(), 'bumperR': rear_bumper(), 'exhaust_L': exhaust(), 'engine': engine(), 'wipers': front_wipers()}
    for n, f in (('fender', fender), ('door', door), ('skirt', skirt), ('headlamp', head_lamp), ('mirror', mirror_part), ('taillamp', tail_lamp)): P[n + '_L'] = f()
    door_open = lambda e: all(abs(v.co.y) > 600 and 1380 < v.co.x < 2800 and v.co.z < 1310 for v in e.verts) and any(v.co.z > 262 for v in e.verts)
    for n in ('body', 'bonnet', 'boot', 'fender_L', 'door_L', 'skirt_L', 'bumperF', 'bumperR', 'grille'):
        gap_and_flange(P[n], GAP_BUMPER if n.startswith('bumper') else GAP, jamb=door_open if n == 'body' else None, seal=24.0 if n == 'door_L' else None)
    for n in ('body', 'fender_L', 'skirt_L', 'bumperF'): arch_lip(P[n])
    CB.join(body.bm, struct.bm)
    for p in P.values(): consistent(p)
    for n in ('fender', 'door', 'skirt', 'headlamp', 'mirror', 'taillamp'):
        a = P[n + '_L']; h = {'door': 'doorR', 'mirror': 'doorR'}.get(n); P[n + '_R'] = a.copy(n + '_R', True, h)
    if not os.environ.get('AE86_NOREF'): P['_ref'] = shading_ref()
    return P

HINGES = [{'name': 'doorL', 'kind': 'door', 'a': [1405, 790, 300], 'b': [1410, 770, 900], 'open': 62},
          {'name': 'doorR', 'kind': 'door', 'a': [1405, -790, 300], 'b': [1410, -770, 900], 'open': -62},
          {'name': 'bonnet', 'kind': 'bonnet', 'a': [1320, -600, 915], 'b': [1320, 600, 915], 'open': 48},
          {'name': 'boot', 'kind': 'boot', 'a': [2945, 500, 1290], 'b': [2945, -500, 1290], 'open': 58}]
ORDER = ['body', 'engine', 'wipers', 'bonnet', 'grille', 'boot', 'door_L', 'door_R', 'fender_L', 'fender_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR', 'headlamp_L', 'headlamp_R',
         'taillamp_L', 'taillamp_R', 'mirror_L', 'mirror_R', 'exhaust_L']
SOCKETS = {'bonnet': 'bonnet', 'boot': 'boot', 'door_L': 'doorL', 'door_R': 'doorR', 'fender_L': 'fenderL', 'fender_R': 'fenderR', 'skirt_L': 'skirtL', 'skirt_R': 'skirtR', 'bumperF': 'bumperF', 'bumperR': 'bumperR',
           'grille': 'grille', 'headlamp_L': 'headlampL', 'headlamp_R': 'headlampR', 'taillamp_L': 'taillampL', 'taillamp_R': 'taillampR', 'mirror_L': 'mirrorL', 'mirror_R': 'mirrorR', 'exhaust_L': 'exhaustL'}
# 147 §3: the default factors; the drop 35 (not 15): the stock car stands high, its arch gap ~51 front / 56 rear over its 578 mm
# tyres (BP), over doc 108 §4.1's 0..25; 35 mm brings it to ~16 / ~21 with the arches and wheels unchanged
STYLE = {'length': 0.93, 'wheelbase': 0.96, 'height': 0.95, 'width': 1.0, 'drop': 35.0}
from carlib import wheels as WH
import ae86_interior as IC
# 147 §5-12: the stock 14 inch four-slot disc wheel (PH wheel_stock_4hole), 185/60 R14 (SPEC), 5.5J, ET 25 (EST); the solid
# library design (§0-2 #6); discs front 242 vented (radius 121), rear 230 solid (115) (EST), one-piston iron calipers behind the axle
WSPEC = {'F': WH.spec('disc4', 14, 5.5, 25, (185, 60), caliper='iron', caliper_deg=20.0, disc=121.0), 'R': WH.spec('disc4', 14, 5.5, 25, (185, 60), caliper='iron', caliper_deg=20.0, disc=115.0)}
# the library's other period wheels for this car (the tuning screens' choices when they take package wheels): the bronze
# six-spoke and the stock fifteen-spoke, both 14 inch
OPTIONS = {'six': WH.spec('six', 14, 7.0, 0, (185, 60), caliper='iron', caliper_deg=20.0, disc=121.0), 'fifteen': WH.spec('fifteen', 14, 5.5, 25, (185, 60), caliper='iron', caliper_deg=20.0, disc=121.0)}
# the mounting faces: the stock car's tyres sit ~48 mm inside its flares (track 1355 / 1365); for the FR Legends stance the
# tyre's outer face is put ~6 mm inside the flare (147 §3: -15..+5), the track ~1490
HUB_Y = 745.0
HUBS = {'FL': [825, HUB_Y, 289], 'FR': [825, -HUB_Y, 289], 'RL': [3225, HUB_Y, 289], 'RR': [3225, -HUB_Y, 289]}
CAR = {'car': 'ae86', 'order': ORDER, 'sockets': SOCKETS, 'hinges': HINGES, 'cage_parts': (), 'crease': None,
       'swatches': AT.SWATCHES, 'swatch_rgb': AT.RGB, 'len': 4200.0, 'wb': 2400.0, 'roof': 1335.0, 'belt': 938.0, 'arch_f': RING_F, 'arch_r': RING_R, 'hubs': HUBS,
       'crease_parts': ('body', 'fender_L', 'fender_R', 'door_L', 'door_R', 'bumperF', 'bumperR', 'boot', 'skirt_L', 'skirt_R'),
       'suspension': {'preset': 'f355', 'front': {'type': 'macpherson'}, 'rear': {'type': 'multilink'}},
       'slots': {'plateF': {'at': [4, 0, 425], 'n': [-1, 0, 0], 'w': 330, 'h': 165}, 'plateR': {'at': [4110, 0, 773], 'n': [1, 0, 0], 'w': 330, 'h': 165}}}
# the named character lines kept as creases whatever their angle (147 §6): the crest / belt, the waist line, the hatch
# side's lower edge behind the quarter glass
def _cline(r, x0, x1, n=60): return [pt(r, x0 + (x1 - x0) * k / n) for k in range(n + 1)]
CREASES = [_cline(5, 300, 3980), _cline(7, 340, 4020), _cline(4, 3780, 4000), _cline(3, 220, 1360)]
def crease(e): return any(_near_poly(e.verts[0], L_, 3.0, False) and _near_poly(e.verts[1], L_, 3.0, False) for L_ in CREASES)
CAR['crease'] = crease
SKIN = ('body', 'bonnet', 'boot', 'fender_L', 'fender_R', 'door_L', 'door_R', 'skirt_L', 'skirt_R', 'bumperF', 'bumperR')
CAR['cage_parts'] = SKIN; CAR['smooth_ref'] = SKIN; CAR['ref_mats'] = True
def _lamp_out(n, y, z):
    s = 1.0 if y > 0 else -1.0
    if n.startswith('headlamp'): d = hl_din(abs(y)); return Vector((-d.x, s * -d.y, 0.0)).normalized()
    t = t_out(abs(y), z); return Vector((t.x, s * t.y, t.z)).normalized()
def normal_fix(n, me):
    """147 §5-2 / §8-2: a lamp's inside reads by its colours: its painted and dark faces shade with the lamp's own forward normal"""
    if not (n.startswith('headlamp') or n.startswith('taillamp')): return
    mats = [m.name.split('.')[0] for m in me.materials]; cn = me.corner_normals; out = [c.vector.copy() for c in cn]; hit = False
    for pg in me.polygons:
        if mats[pg.material_index] not in ('painted', 'dark'): continue
        c = pg.center; d = _lamp_out(n, -c.y, c.z); d_bl = Vector((d.x, -d.y, d.z)); hit = True
        for l in pg.loop_indices: out[l] = d_bl
    if hit: me.normals_split_custom_set([tuple(v) for v in out])
CAR['normal_fix'] = normal_fix
def objects(parts, lod='race', pose=None): return K.objects(parts, CAR, lod, pose)
def cabin_paint(xf):
    """the cabin's inside painted, not lined (147 §5-11): the renderer draws the inner side of the body's and the doors' own
    skin in trim tones: the headliner over the side glass's top (the roof's edge ~1300 against the roof's 1335), black under
    the belt (~938: the door tops), charcoal between. x: from the bonnet's rear (1330: the A-pillars' feet stand ahead of the windscreen's
    centre foot) to the quarter glass's rear (the hatch behind the roof is another part); the quarter's inside behind the B-pillar to the quarter glass's rear (3780) is the body's
    own skin and painted with it"""
    P = lambda x, z: xf((x, 0.0, z))
    return {'x0': P(1330.0, 938.0)[0], 'x1': P(4100.0, 938.0)[0], 'belt': P(2400.0, 938.0)[2], 'rail': P(2400.0, 1288.0)[2],
            'parts': ['body', 'door_L', 'door_R', 'boot']}          # v2: the hatch's inside too, back to the tail (it showed body colour from the seat)
def export(out_dir, style=STYLE):
    AT.paint(os.path.join(out_dir, 'atlas.png'), sys.modules[__name__]); IC.paste(os.path.join(out_dir, 'atlas.png'))
    wheels = lambda d, hubs: WH.car_parts(d, hubs, WSPEC, AT.WHEEL_RECT, AT.N, anchor='mount')
    def interior(d, xf):
        rows, meta = IC.parts(d, xf, AT.N); meta['paint'] = cabin_paint(xf); return rows, meta
    d = K.export(out_dir, CAR, build, AT.uv, 'atlas.png', style, wheels, interior)
    AT.paint_frl(os.path.join(out_dir, 'atlas.png'), os.path.join(out_dir, 'atlas_frl.png'), sys.modules[__name__])
    cj = os.path.join(out_dir, 'car.json'); doc = json.load(open(cj)); doc['texture_frl'] = 'atlas_frl.png'
    doc['wheel_options'] = {k: {'design': s['design'], 'rim': s['rim'], 'width': s['width'], 'et': s['et'], 'tyre': list(s['tyre'])} for k, s in OPTIONS.items()}
    json.dump(doc, open(cj, 'w'), indent=1)
    return d

if __name__ == '__main__':
    parts = build(); objs = objects(parts); c = K.tri_counts(objs); print('race', json.dumps(c), 'total', sum(c.values()))
    if '--export' in sys.argv:
        PKG = os.environ.get('AE86_OUT') or os.path.join(ROOT, 'render', 'car', 'ae86', 'pkg2'); os.makedirs(PKG, exist_ok=True)
        d = export(PKG, None if os.environ.get('AE86_REAL') else STYLE); print(json.dumps(d['budget']))
