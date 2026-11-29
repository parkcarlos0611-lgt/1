# The body's surface from the traced lines (docs/systems/117 §27 S1): the long feature lines as functions of x, the
# stations (rows) with their shears, and the grid of points. No bpy here: python tools/blender/n33w/shape.py writes
# render/car/n33/pkg/sections.json (every station's section, for S0's record) and prints the grid's size.
#
# Columns (centre line outward and down the side):
#   0 centre line   1 crown (half way to 2)   2 the bonnet's crease; on glass and roof a crown point
#   3 the bonnet's shut line; the screen's side edge; the roof panel's edge; the back window's side edge; the boot's side cut
#   4 the wing's crest; the A pillar's ridge; the roof rail; the C pillar's crest; the deck's shoulder
#   5 the door frame's outer (upper) edge and the quarter window's upper edge (on the belt elsewhere)
#   6 the belt: the wing's crest, the door's top, the quarter window's foot, the rear shoulder's crease
#   7 the shoulder's soft point   8 the waist crease   9 the widest point (the flares)   10 the lower crease
#   11 the door's foot   12 the skirt's foot   13 its tuck under
# Where the drawing gives no line, the value is DERIVED and listed in DERIVED below (docs/systems/117 §27 lists them).
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
HERE = os.path.dirname(__file__); OUT = 'render/car/n33/pkg'
T = json.load(open(os.path.join(OUT, 'traces.json')))

from carlib.curves import Curve, swap, branch, sstep, lerp, refit, FITS
def chain(*parts):
    """curves end to end: ((a0, a1), fn); between two parts the value runs straight; beyond the ends it holds"""
    def f(a):
        prev = None
        for (a0, a1), fn in parts:
            if a < a0:
                if prev is None: return fn(a0)
                p1, pf = prev; t = (a - p1) / (a0 - p1); return pf(p1) + (fn(a0) - pf(p1)) * t
            if a <= a1: return fn(a)
            prev = (a1, fn)
        return prev[1](prev[0])
    return f
S = lambda n: T['side'][n]['pts']; PL = lambda n: T['plan'][n]['pts']; FR = lambda n: T['front'][n]['pts']; RE = lambda n: [(abs(a), b) for a, b in T['rear'][n]['pts']]
cut = lambda pts, lo, hi, k=0: [p for p in pts if lo <= p[k] <= hi]

# ---- the arches: circles fitted to the drawing's inner ring (the opening's edge), and the flare's outer ring
AF, AR = T['arch']['front'], T['arch']['rear']
ARCH = {'F': dict(c=AF['lip']['centre'], r=AF['lip']['r'], flare=AF['flare']), 'R': dict(c=AR['lip']['centre'], r=AR['lip']['r'], flare=AR['flare'])}
def arch_z(a, x):
    (cx, cz), r = ARCH[a]['c'], ARCH[a]['r']; d = abs(x - cx); return cz + math.sqrt(r * r - d * d) if d < r else -1e9
def arch_x(a, ang):            # the lip at an angle from the tail-pointing axis (degrees, 90 = top)
    (cx, cz), r = ARCH[a]['c'], ARCH[a]['r']; return cx + r * math.cos(math.radians(ang))
def arch_x_at_z(a, z, side):   # where the lip passes height z (side -1: ahead of the wheel, +1: behind)
    (cx, cz), r = ARCH[a]['c'], ARCH[a]['r']; d = z - cz; return cx + side * (math.sqrt(max(0.0, r * r - d * d)) if d > 0 else r)

# ---- side view: heights
ZC = chain(((123, 1398), Curve(S('bonnet_top'))), ((1398, 2060), Curve(S('screen'))), ((2060, 3203), Curve(S('roof'))), ((3203, 4050), Curve(S('backlight'))), ((4050, 4472), Curve(S('deck'))))
_zc = Curve(S('fender_crest')); Z_SIL = lambda x: _zc(x) if x >= 359 else _zc(359) - (359 - x) * 0.35
# the side view's upper wing line is the SILHOUETTE (the wing is highest inboard, by the bonnet's shut line); the corner
# line the plan draws (y ~745) lies lower, and must run into the door's belt (z ~900 at the door's front): DERIVED fall
Z_CREST = lambda x: Z_SIL(x) - 36.0 * sstep((x - 700) / 858)
# the belt's trace picks up the wing's rear and the door frame's foot at its ends: only the door's own top line is kept
Z_BELT = Curve([p for p in S('belt') if p[0] >= 1640 and p[1] < 945] + [(2870.0, 941.0)]); Z_RSH = Curve(S('rear_shoulder')); Z_RAIL = Curve(S('rail')); Z_AP = Curve(S('apillar'))
Z_WAIST = chain(((441, 639), Curve(S('waist_nose'))), ((1063, 1503), Curve(S('waist_front'))), ((1525, 2861), Curve(S('waist_door'))), ((2905, 4429), Curve(S('waist_rear'))))
Z_LOWER = Curve(S('lower_door')); Z_FOOT = Curve(S('door_bottom')); Z_SKIRT = Curve(S('skirt_bottom'))
Z_DLO = Curve(cut(branch(S('dlo_door'), 'max'), 1714, 2724)); Z_QTR = Curve(cut(branch(S('dlo_quarter'), 'max'), 2832, 3348))
Z_QFOOT = float(np.mean([z for x, z in branch(S('dlo_quarter'), 'min') if 2920 < x < 3300]))
Z_SEAM_F = Curve(S('bumperF_top')); Z_SEAM_R = Curve(S('bumperR_top')); Z_LAMP_TOP = Curve(cut(branch(S('lampF'), 'max'), 180, 450))
DOOR_F = Curve(swap([p for p in S('door_front') if p[1] <= 881] + [(1590.0, 941.0)])); DOOR_R = Curve(swap(S('door_rear')))
LAMPR_X = Curve(swap(S('lampR_front')))
X_LEAD, X_END, X_UP, X_TIP, X_A, X_H = 123.0, 4472.0, 4407.0, 3348.0, 1714.0, 2060.0
Z_UP = 690.0                # the rear bumper's corner piece: its top (side 'bumperR_up')
# ---- plan view: distances out
_of, _or = PL('outline_f'), PL('outline_r')
Y_OUT = Curve([p for p in _of if p[0] <= 1600] + [p for p in _or if 1930 <= p[0] <= 4500], 50)      # (the mirror left out)
Y_SHUT = Curve(PL('bonnet_shut')); Y_CREST = Curve(PL('fender_crest')); Y_CREASE = Curve(PL('bonnet_crease')); Y_SCREEN = Curve(PL('screen_side')); Y_RAIL = Curve(PL('rail'))
Y_BELT = Curve(PL('belt')); Y_RSH = Curve(PL('rear_shoulder')); Y_WAIST_R = Curve(PL('waist_rear'))
_dlo = PL('dlo_top'); Q0, Q1 = 2832.0, 3442.0      # the plan draws the quarter window 100 mm long: the side view's tip wins, the plan's shape is kept
Y_DLO = Curve([(x if x <= Q0 else Q0 + (x - Q0) * (X_TIP - Q0) / (Q1 - Q0), y) for x, y in _dlo], 60)
Y_BL = Curve(cut(branch(PL('backlight'), 'max'), 3330, 3850))
X_BONNET_REAR = Curve(swap(PL('bonnet_rear'))); X_BL_FOOT = Curve(swap(cut(PL('backlight'), 3860, 9999))); X_LEAD_PLAN = Curve(swap(cut(PL('bonnet_front'), 150, 9999)))
X_TAIL = Curve(swap(PL('tail'))); X_NOSE = Curve(swap(PL('nose')))
# ---- end views: the sections of the shoulders (front wing, rear quarter) and of the greenhouse
F_OUT = FR('side_out'); R_OUT = RE('side_out')

DERIVED = [
  'the roof rail\'s height over the doors: the centre line less 33 mm (front view); the side view\'s rail line merges with the roof outline there',
  'col 1 and the crowns of glass, roof and deck: a parabola between the centre line and the next traced line (the drawing has no section)',
  'cols 9-13 distance out along the doors and sill: the plan outline less 6/18/10/70 mm (the drawing shows no section under the waist)',
  'col 7 (the shoulder between belt and waist): at 0.62 out, 0.5 down, the proportion read off the front and rear views\' silhouettes',
  'the waist\'s distance out ahead of x 2900: the plan outline less 10 mm (the front view\'s silhouette at the waist); behind 3100 it is the plan\'s own line',
  'the deck\'s shoulder (cols 4-5 behind the back window) and the A pillar\'s ridge: fractions between their traced neighbours',
  'the screen\'s foot: the bonnet\'s traced rear arc carried back to the side view\'s screen foot (x 1398) and the pillar foot (1569)',
  'the bonnet\'s leading edge inside y 330: the side view\'s lip (x 123); the plan\'s line there is the bumper top',
  'the quarter window\'s upper edge behind x 3000: its distance out is taken in the C pillar\'s own surface (straight between rail and belt, as the pillar is behind the tip), its height from the side view',
  'the wing\'s corner line (cols 4-6 ahead of the door): the side view\'s silhouette less a fall growing to 36 mm at the door, so that it meets the door\'s belt; the drawing has no section of the wing',
  'the front bumper\'s face under z 455 and its lip: an envelope (the drawing shows the intake\'s inside there); openings are a later stage',
]

def y_raw(j, x):
    y3 = Y3(x); y6 = Y6(x)
    if j == 0: return 0.0
    if j == 2: return Y2(x)
    if j == 1: return 0.5 * Y2(x)
    if j == 3: return y3
    if j == 4: return Y4(x)
    if j == 5: return Y5(x)
    if j == 6: return y6
    y8 = Y8(x)
    if j == 7: return lerp(y6, y8, 0.62)
    if j == 8: return y8
    yo = Y_OUT(x); return yo - (0, 6, 18, 10, 70)[j - 9]
def Y2(x): return chain(((150, 1333), Y_CREASE), ((1420, 9999), lambda x: 0.62 * Y3(x)))(x)
def Y3(x):
    roof = lambda x: Y_RAIL(x) - 50
    return chain(((302, 1491), Y_SHUT), ((1569, 2060), Y_SCREEN), ((2260, 3200), roof), ((3330, 3850), Y_BL), ((3960, 4302), Y_RAIL), ((4303, 9999), lambda x: Y_RAIL(4302)))(x)
def Y6(x): return chain(((347, 1558), Y_CREST), ((1569, 3400), Y_BELT), ((3461, 4423), Y_RSH))(x)
def Y5(x):
    if not X_A < x < X_TIP: return Y6(x)
    y = Y_DLO(x)
    if x > 3000:            # toward its tip the quarter window's upper edge must lie IN the pillar's surface (rail -> belt): the plan's line there is 100 mm long and remapped
        z4, z5, z6 = Z4(x), Z5(x), Z6(x); t = min(1.0, max(0.0, (z4 - z5) / max(1.0, z4 - z6))); y = lerp(y, lerp(Y4(x), Y6(x), t), sstep((x - 3000) / 270))
    return y
def Y4(x):
    if x <= 1558: return Y_CREST(x)
    if x < 2060: return lerp(Y3(x), Y5(x), 0.25)
    if x <= 3960: return lerp(lerp(Y3(2060), Y5(2060), 0.25), Y_RAIL(x), sstep((x - 2060) / 60))
    return lerp(Y3(x), Y6(x), 0.4)
def Y8(x): return chain(((0, 2900), lambda x: Y_OUT(x) - 10), ((3098, 4302), Y_WAIST_R), ((4400, 9999), lambda x: Y_OUT(x) - 5))(x)

def crown(x, y, ye, ze): zc = ZC(x); return zc - (zc - ze) * (y / ye) ** 2 if ye > 1 else zc
def Z6(x):
    if x <= 1558: return Z_CREST(x)
    return chain(((1558, 2850), Z_BELT), ((2895, 3300), lambda x: Z_QFOOT), ((3620, 4440), Z_RSH))(x)
def Z5(x):
    if x <= X_A or x >= X_TIP: return Z6(x)
    return chain(((1714, 2724), Z_DLO), ((2832, X_TIP), Z_QTR))(x)
def Z4(x):
    if x <= 1558: return Z_CREST(x)
    if x < 2060: return lerp(Z3(x), Z5(x), 0.25)
    if x <= 3960: return lerp(lerp(Z3(2060), Z5(2060), 0.25), Z_ROOFRAIL(x), sstep((x - 2060) / 60))
    return lerp(Z3(x), Z6(x), 0.12)
def Z_ROOFRAIL(x):
    # over the doors the side view's rail line runs into the roof's own outline, so the roof's fall to the rail is the
    # front view's (33 mm at y 505); behind x 3130 the C pillar's crest is the side view's own line
    return lerp(ZC(x) - 33, Z_RAIL(max(x, 3130)), sstep((x - 3130) / 120))
def Z3(x):
    if x <= 1491: y2, y3, y4 = Y2(x), Y3(x), Y_CREST(x); return lerp(Z2(x), Z_SIL(x), (y3 - y2) / max(1.0, y4 - y2)) + 3
    if x < 1569: return lerp(Z3(1491), Z_SIL(1558), (x - 1491) / 78)
    if x <= 2060: return max(Z_AP(max(x, 1624)), Z_SIL(1558)) if x > 1624 else lerp(Z_SIL(1558), Z_AP(1624), (x - 1569) / 55)
    if x <= 3960: return crown(x, Y3(x), Y4(x), Z4(x))
    return ZC(min(x, X_END)) - 6
def ZBON(x):
    # the bonnet's own top line; beside the screen its rear corners run on past the screen's foot (x 1398), at the slope it has there
    return ZC(x) if x <= 1398 else ZC(1398) + (ZC(1398) - ZC(1318)) / 80 * (x - 1398)
def Z2(x):
    drop = 41 * min(1.0, max(0.0, (x - 150) / 1183)); a = ZBON(max(x, X_LEAD)) - drop
    if x <= 1491: return a
    b = crown(x, Y2(x), Y3(x), Z3(x)); return lerp(a, b, sstep((x - 1491) / 90))
def floor_z(x):
    """under this the side belongs to a bumper (ahead of the front arch, behind the rear one)"""
    if x < arch_x_at_z('F', Z_SEAM_F(600), -1): return Z_SEAM_F(max(x, 75))
    if x > X_UP + 1: return Z_UP
    if x > arch_x_at_z('R', Z_SEAM_R(4000), 1) - 1: return Z_SEAM_R(min(max(x, 3998), 4407))
    return -1e9
def z_raw(j, x):
    if j == 0: return ZC(max(x, X_LEAD))
    if j == 1: return lerp(ZC(max(x, X_LEAD)), Z2(x), 0.25)
    if j == 2: return Z2(x)
    if j == 3: return Z3(x)
    if j == 4: return Z4(x)
    if j == 5: return Z5(x)
    if j == 6: return Z6(x)
    z8 = Z_WAIST(x)
    if j == 7: return lerp(Z6(x), z8, 0.5)
    if j == 8: return z8
    return (lerp(z8, Z_LOWER(x), 0.3), Z_LOWER(x), Z_FOOT(x), Z_SKIRT(x), Z_SKIRT(x) - 6)[j - 9]
# ---- every column fitted again as one smooth line between its real corners (the pieces above are traced lines joined
#      end to end with straight bridges: fine as data, kinked as a surface). The breaks are the corners the car has:
#      the screen's foot, the header, the back window's top and foot, the pillar feet, the quarter window's tip.
X0 = [123, 123, 123, 302, 356, 356, 356, 403, 441, 452, 452, 452, 452, 452]; XHI = 4473.0
ZB = {0: [1398, 2060, 3203, 4050], 1: [1398, 1491, 1581, 2060, 3203, 3960, 4050], 2: [150, 1491, 1581, 2060, 3203, 3960, 4050], 3: [1491, 1569, 1624, 2060, 3960], 4: [1558, 2060, 2120, 3960],
      5: [1558, 1714, 2724, 2832, 3348, 3430], 6: [1558, 2870, 2895], 7: [1558, 2870, 2895]}
YB = {1: [1333, 1420, 1569, 2060, 3273, 3850, 3960], 2: [1333, 1420, 1569, 2060, 3273, 3850, 3960], 3: [1491, 1569, 2060, 3273, 3850, 3960, 4302], 4: [1558, 2060, 2120, 3960], 5: [1714, 3348]}
_F = {}
def _fit(kind, j):
    k = (kind, j)
    if k not in _F:
        raw = (y_raw if kind == 'y' else z_raw); _F[k] = refit(lambda x: raw(j, x), X0[j], XHI, (YB if kind == 'y' else ZB).get(j, ()), knot=330.0)
    return _F[k]
def y_of(j, x): return 0.0 if j == 0 else _fit('y', j)(x)
def z_of(j, x):
    z = _fit('z', j)(x)
    return max(z, floor_z(x)) if j >= 9 else z
NC = 14
def point(j, x, inside_arch=None):
    if j == 5 and (x >= X_TIP or x <= X_A): j = 6          # the door frame's line runs on the belt there: one point
    y, z = y_of(j, x), z_of(j, x)
    if x < 160 and j <= 2: z = 700.0 + 2.5 * j          # the bonnet's lip (side view: 'nose' top)
    if j >= 9:
        fl = floor_z(x)
        if fl > 0 and z <= fl + 0.01: y = Y_OUT(x)            # on a bumper's seam: one point
        if inside_arch:
            za = arch_z(inside_arch, x)
            if z < za: y, z = Y_OUT(x), za
    return (round(x, 2), round(y, 2), round(z, 2))

# ---- the stations. A key row gives x per column for its top part (cols 0..6) and/or its side part (cols 7..13);
#      a part it does not give is spread evenly between the neighbouring rows that give it
def const(v): return lambda j: v
def rows():
    R = []                                      # (name, top fn or None, side fn or None, arch)
    def lead(j):
        if j <= 2: y = y_of(j, 150 if j else 123); return 123.0 if y < 1 else lerp(123.0, 150.0, min(1.0, y / 330))
        if j == 3: return 302.0
        return 356.0
    zs = lambda j, x0: z_of(j, x0)
    R.append(('lead', lead, lambda j: 403.0 if j == 7 else 441.0 if j == 8 else 452.0, None))
    R.append(('f1', None, const(540.0), None)); R.append(('f2', None, const(610.0), None))
    xa0 = arch_x_at_z('F', Z_SEAM_F(600), -1); a0 = math.degrees(math.acos((xa0 - ARCH['F']['c'][0]) / ARCH['F']['r']))
    AF_ = [a0, 121, 110, 99, 88, 77, 66, 55, 44, 33, 22, 11, 0]
    for k, ang in enumerate(AF_): R.append(('archF%d' % k, None, const(arch_x('F', ang)), 'F' if 0 < k < len(AF_) - 1 else 'Fend'))
    def sb_top(j):
        if j <= 3: y = min(y_of(j, 1480), 693.0); t = (y / 693.0) ** 2; return X_BONNET_REAR(y) + lerp(1398 - X_BONNET_REAR(0), 1569 - X_BONNET_REAR(693), t)
        return 1569.0 if j < 6 else 1590.0
    def sb_side(j): return DOOR_F(z_of(j, 1540)) if j <= 11 else DOOR_F(z_of(11, 1540))
    R.append(('bonnetRear', lambda j: X_BONNET_REAR(min(y_of(j, 1400), 693.0)) if j <= 3 else 1520.0, None, None))
    R.append(('screenFoot', sb_top, sb_side, None))
    R.append(('aFoot', const(X_A), const(X_A), None))
    for x in (1830, 1950): R.append(('s%d' % x, const(x), const(x), None))
    R.append(('header', const(X_H), const(X_H), None))
    for x in (2180, 2300, 2420, 2540, 2640): R.append(('r%d' % x, const(x), const(x), None))
    def b2_side(j): return DOOR_R(z_of(j, 2850)) if j <= 11 else DOOR_R(z_of(11, 2850))
    R.append(('glassRear', lambda j: 2722.0 if j <= 4 else 2724.0 if j == 5 else 2771.0, lambda j: b2_side(j) - 97, None))
    R.append(('doorRear', lambda j: 2765.0 if j <= 5 else 2868.0, b2_side, None))
    R.append(('quarterFront', lambda j: 2832.0 if j <= 5 else 2893.0, lambda j: b2_side(j) + 62, None))
    for x in (2950, 3060, 3170): R.append(('q%d' % x, const(x), lambda j, x=x: max(x, b2_side(j) + 62 + (x - 2893)) if j > 6 else x, None))
    R.append(('backTop', const(3273.0), None, None))
    angs = [180, 167, None, 143, 132, 121, 110, 99, 88, 77, 66, 55, 44]
    for k, ang in enumerate(angs):
        if ang is None: R.append(('quarterTip', const(X_TIP), const(X_TIP), 'R'))
        else: R.append(('archR%d' % k, None, const(arch_x('R', ang)), 'R' if k else 'Rend'))
    xa1 = arch_x_at_z('R', Z_SEAM_R(4000), 1)
    R.append(('backFoot', lambda j: X_BL_FOOT(min(y_of(j, 3950), 580.0)) if j <= 3 else 3960.0, const(xa1), 'Rend'))
    for x in (4100, 4210, 4310): R.append(('d%d' % x, const(x), const(x), None))
    R.append(('upright', None, const(X_UP), None))
    R.append(('end', lambda j: X_END if j <= 3 else 4473.0, lambda j: LAMPR_X(min(max(z_of(j, 4440), 700), 990)) if j <= 8 else 4455.0, None))
    # x per column for every row
    n = len(R); X = [[None] * NC for _ in R]
    for i, (nm, top, side, arch) in enumerate(R):
        for j in range(NC):
            f = top if j <= 6 else side
            if f: X[i][j] = float(f(j))
    for j in range(NC):
        i = 0
        while i < n:
            if X[i][j] is None:
                a = i - 1; b = i
                while X[b][j] is None: b += 1
                for k in range(i, b): X[k][j] = lerp(X[a][j], X[b][j], (k - a) / (b - a))
                i = b
            else: i += 1
    for i in range(n):           # the door frame's column runs on the belt ahead of the A pillar's foot and behind the quarter window's tip: one point there
        if X[i][6] <= X_A or X[i][5] >= X_TIP or X[i][5] <= X_A: X[i][5] = X[i][6]
    return R, X
def grid(sub=0):
    """sub: rows put between the cage's rows, each evaluated on the fitted lines themselves (and on the arch circles)"""
    R, X = rows(); P = []
    for _ in range(sub):
        R2, X2 = [], []
        for i in range(len(R)):
            R2.append(R[i]); X2.append(X[i])
            if i + 1 < len(R):
                a, b = R[i][3], R[i + 1][3]; arch = 'F' if (a in ('F', 'Fend') and b in ('F', 'Fend')) else 'R' if (a in ('R', 'Rend') and b in ('R', 'Rend')) else None
                R2.append((R[i][0] + '+', None, None, arch)); X2.append([(u + v) / 2 for u, v in zip(X[i], X[i + 1])])
        R, X = R2, X2
    for i, (nm, top, side, arch) in enumerate(R):
        P.append([point(j, X[i][j], arch if arch in ('F', 'R') else None) for j in range(NC)])
    return R, X, P
def row_index(R, name): return [r[0] for r in R].index(name)
def tag_of(R):
    I = lambda n: row_index(R, n); iBR, iSB, iA, iH, iB1, iB2, iQ1, iBT, iQT, iBB, iUP, iEND = (I(n) for n in ('bonnetRear', 'screenFoot', 'aFoot', 'header', 'glassRear', 'doorRear', 'quarterFront', 'backTop', 'quarterTip', 'backFoot', 'upright', 'end'))
    iAR0 = I('archR0')
    def tag(i, j):
        if j <= 2: return 'bonnet' if i < iBR else 'cowl' if i < iSB else 'windscreen' if i < iH else 'roof' if i < iBT else 'backlight' if i < iBB else 'boot'
        if j == 3: return 'fender' if i < iSB else 'pillarA' if i < iH else 'roof' if i < iBT else 'pillarC' if i < iBB else 'quarter'
        if j == 4: return None if i < iSB else 'pillarA' if i < iH else 'rail' if i < iQT else 'pillarC' if i < iBB else 'quarter'
        if j == 5: return None if i < iA else 'doorGlass' if i < iB1 else 'doorFrame' if i < iB2 else 'pillarB' if i < iQ1 else 'quarterGlass' if i < iQT else None
        if i >= iUP and j >= 9: return None
        if j <= 10: return 'fender' if i < iSB else 'door' if i < iB2 else 'quarter'
        return 'fender' if i < iSB else 'sill' if i < iAR0 else 'quarter'
    return tag
if __name__ == '__main__':
    R, X, P = grid(); print(len(R), 'rows x', NC, 'cols')
    json.dump(dict(note='each station: its name and its section, the points (x, y, z) of columns 0..13 (see tools/blender/n33w/shape.py)', derived=DERIVED, arches={k: dict(centre=v['c'], r=v['r']) for k, v in ARCH.items()},
                   stations=[dict(name=r[0], pts=p) for r, p in zip(R, P)]), open(os.path.join(OUT, 'sections.json'), 'w'), separators=(',', ':'))
    for r, p in zip(R, P): print('%-13s' % r[0], ' '.join('%4d,%3d,%4d' % q for q in p[:9]), '|', ' '.join('%4d,%3d' % (q[0], q[2]) for q in p[9:]))
