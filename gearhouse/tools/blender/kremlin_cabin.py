# The large saloon's interior made in Blender (docs/systems/119 section 15), one part at a time, each against a
# photograph through a camera set where the photograph's stood. The layout's anchors are the first round's
# (render/car/s180/cabin.ts S180_CABIN: the dash's face, the wheel's centre and rake, the hip point), right-hand drive.
#   <venv>/bin/python tools/blender/kremlin_cabin.py <out dir> [race] [gate=<dir for pictures>] [items=dash,wheel,seats,doors]
# writes <out dir>/cabin.json (or cabin_race.json): parts with corner normals, the dials' places, the drawn seams.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from interior_lib import *

ARGS = [a for a in sys.argv[1:] if '=' not in a]; OPT = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a)
OUT = ARGS[0] if ARGS else '.'; RACE['on'] = 'race' in ARGS; ITEMS = OPT.get('items', 'dash,wheel,seats,doors').split(',')
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'kremlin', 'interior')
# the anchors (car mm)
A = dict(dashX=1730, dashTopZ=985, wheel=(1930, -380, 900), rake=22, hip=(2330, -380, 560), recline=23, floorZ=265, half=838, sillZ=420, beltZ=1000,
         doorX=(1360, 2490), rearX=3380, cowl=[(0, 1292), (340, 1298), (545, 1324), (700, 1352), (760, 1368)], screenFootZ=1010,
         doorIn=[(420, 838), (520, 842), (690, 841), (850, 832), (940, 796), (1000, 760)])
LEATHER, DASHC, PLASTIC, DARK, FRAMEC, CHROME = '#1b1b1e', '#1e1e21', '#232326', '#0d0d0f', '#2a2b2f', ('#d4d8dc', 0.95, 'chrome')
FIN = ('#34404a', 0.7, 'finish')              # the finish panels: the formal trim's dark burr wood, the sporting one's dark metal (the game picks by trim)
SW = 158                                      # the centre stack's half width
def cowl_x(y):
    Cw = A['cowl']; q = abs(y)
    for i in range(1, len(Cw)):
        if q <= Cw[i][0]: (y0, x0), (y1, x1) = Cw[i - 1], Cw[i]; return x0 + (x1 - x0) * (q - y0) / (y1 - y0)
    return Cw[-1][1]
def door_face(z):
    D = A['doorIn']
    for i in range(1, len(D)):
        if z <= D[i][0]: (z0, w0), (z1, w1) = D[i - 1], D[i]; return w0 + (w1 - w0) * (z - z0) / (z1 - z0)
    return D[-1][1]
D = Frame((A['dashX'], 0, A['dashTopZ'])); WY = A['wheel'][1]
POCKET = dict(half=222, foot=-140, back=-70)
# the cameras fitted to the photographs (tools/blender/interior_lib.py fit_camera: the wheel's rim and the display's corners)
CAMS = {'rear': ({'eye': [2900, -760, 1080], 'at': [3480, 60, 620], 'fov': 58, 'cut_y': -700}, 'rear_seat_beige.webp', 800, 536), 'black': ({'eye': [2812, -195, 1228], 'at': [1981, -275, 858], 'fov': 38}, 'dash_black_driver_front.jpg', 736, 552),
        'grey': ({'eye': [2610, -740, 1024], 'at': [1960, -349, 815], 'fov': 46, 'roll': 7.9}, 'dash_royal_grey_rhd.jpg', 798, 600)}

def dash(cab):
    hw = A['doorIn'][-1][1] - 18; cz = A['screenFootZ'] - A['dashTopZ']; K = POCKET; s = -1
    # ---- the pad and the lower face: one loft across the car. Before the driver the band gives way to the instruments' pocket
    ys = sorted([-hw, WY - K['half'] - 12, WY - K['half'], WY, WY + K['half'], WY + K['half'] + 12, -SW - 2, 0, SW + 2, 420, hw])
    def prof(y):
        cx = cowl_x(y) - A['dashX']; pk = abs(y - WY) <= K['half'] + 1; top = cz + 7 * (1 - (y / hw) ** 2)
        P = [(cx, top), (-70, 12), (K['back'], 6), (K['back'], -14), (K['back'], -44), (K['back'], -50), (K['back'], K['foot']), (8, K['foot'] - 8), (20, -225), (-4, -310), (-130, -340), (cx, -340)] if pk else \
            [(cx, top), (-70, 12), (-8, 5), (8, -12), (6, -32), (-8, -40), (-8, -102), (10, -110), (20, -225), (-4, -310), (-130, -340), (cx, -340)]
        return [D.at((x, y, z)) for x, z in P]
    bm = bmesh.new(); loft(bm, [prof(y) for y in ys]); cab.add(bm, 'dash', DASHC, 0.18, 'leather', bevel=7, segs=1, group='dash')
    # ---- the brow over the instruments: the pad swelling up over the cluster in one smooth piece, its rear edge bowed to the driver
    def brow(t): return 60 * (1 - t * t) ** 0.8, 14 + 80 * (1 - t * t)
    bm = bmesh.new(); BW = 262; rings = []
    for t in (-1, -0.8, -0.45, 0, 0.45, 0.8, 1):
        h, xr = brow(t); y = WY + t * BW
        rings.append([D.at((x, y, z)) for x, z in [(-330, 10), (-240, 14 + h * 0.35), (xr - 80, 14 + h * 0.92), (xr - 22, 12 + h), (xr, 3 + h), (xr - 6, h - 9), (K['back'] - 2, h - 13), (K['back'] - 2, min(2, h - 15))]])
    loft(bm, rings); cab.add(bm, 'dashBinnacle', DASHC, 0.18, 'leather', sub=1, crease=62, bevel=0, sharp=42, group='dash')
    # ---- the instruments' panel, tipped to the eyes, and the three dials' tunnels on it
    U = unit((-36, 0, 150)); N = unit((150, 0, 36))
    def panel(y, z, lift=0): return vadd(D.at((-30 + (z - K['foot']) * (-36 / 150), y, z)), vmul(D.dir(tuple(N)), lift))
    bm = bmesh.new(); pts = [panel(WY + K['half'] - 1, K['foot']), panel(WY - K['half'] + 1, K['foot'])] + [panel(WY + t * BW * 0.84, brow(t)[0] - 16) for t in (-1, -0.7, -0.35, 0, 0.35, 0.7, 1)]
    bm.faces.new([bm.verts.new(C(p)) for p in pts]); cab.add(bm, 'gaugePanel', '#09090b', 0.25, toward=tuple(N), group='dash', recalc=False)
    dials = []
    for i, (dy, z, R) in enumerate([(116, -76, 50), (0, -64, 62), (-108, -78, 42)]):          # the rev counter at the left, the large speedometer, the fuel and the water
        c = panel(WY + dy, z, 2 if i != 1 else 5); gf = Frame(c, tuple(N), (0, 1, 0), tuple(U))
        bezel(cab, gf, R + 1.5, depth=16 if i == 1 else 12, lip=2.5, name='gaugeBezel', col='#111113', flare=1.07)
        bm = bmesh.new(); lathe(bm, gf, [(1.6, R - 0.4), (1.6, R + 2.2)], lod(20, 14), caps=False); cab.add(bm, 'gaugeRing', '#aeb4bc', 0.8, 'metal', sharp=50, group='dash', toward=tuple(N), recalc=False)
        dials.append({'c': [round(v, 1) for v in c], 'n': [round(v, 4) for v in N], 'up': [round(v, 4) for v in U], 'R': R})
    cab.anchors['dials'] = dials; cab.anchors['dashFrame'] = list(D.o)
    # ---- the finish band under the lip on the passenger's side with the vent at its end; the driver's vent in its finish bezel
    pv = hw - 92; plate(cab, Frame(D.at((-8, (SW + 2 + pv - 78) / 2, -71))), rrect(-(pv - 78 - SW - 2) / 2, (pv - 78 - SW - 2) / 2, -29, 29, 3, 1), 'dashBand', *FIN, proud=7, back=-1, bevel=1.5)
    vent(cab, Frame(D.at((-8, pv, -71))), 124, 40, slats=3, frame=((-78, 86, -29, 29), *FIN), proud=7)
    dv = -(hw - 88); vent(cab, Frame(D.at((6, dv, -82))), 128, 52, slats=3, frame=((-84, 84, -46, 44), *FIN), proud=5)
    # the defroster's grilles in the pad's corners, the seam of the lip, the glove box's lid, the knee panel's two round switches
    for sg in (-1, 1):
        y = sg * (hw - 110); x = cowl_x(y) - A['dashX'] + 110; pl = Frame(D.at((x, y, cz * 0.55 + 7)), unit((0.07, 0, 1)), (0, 1, 0), (-1, 0, 0.07)); vent(cab, pl, 120, 40, slats=4, knob=False, r=10, vertical=True, flat=True)
    cab.line([D.at((9, -hw, -34)), D.at((9, WY - K['half'] - 12, -34))], part='dash'); cab.line([D.at((9, WY + K['half'] + 12, -34)), D.at((9, -SW, -34))], part='dash'); cab.line([D.at((9, SW, -34)), D.at((9, hw, -34))], part='dash')
    cab.line([D.at((19, 250, -138)), D.at((19, hw - 60, -138)), D.at((21, hw - 60, -254)), D.at((21, 250, -254))], closed=True, part='dash')
    bm = bmesh.new(); lathe(bm, Frame(D.at((16, WY - 290, -166))), [(0, 21), (9, 21), (11, 15), (11, 0)], lod(14, 10)); cab.add(bm, 'dashStart', '#2a2b2e', 0.5, sharp=50, group='dash')

def stack(cab):
    UP = 20; fx = lambda z: 30 + (-z) * 0.05                                                   # the stack's face leans back a little to its top
    S = Frame((A['dashX'], 0, A['dashTopZ']))
    # ---- the stack standing proud of the dash: a rounded hood over the vents, its face, the foot running out to the console
    P = [(-150, UP - 6), (-20, UP + 2), (fx(UP - 10) - 6, UP), (fx(UP - 10), UP - 10), (fx(-226), -226), (60, -236), (104, -350), (104, -440), (-150, -440)]
    bm = bmesh.new(); loft(bm, [[S.at((x, y, z)) for x, z in P] for y in (-SW, SW)]); cab.add(bm, 'dashStack', FRAMEC, 0.2, 'leather', bevel=9, group='stack')
    face = lambda y, z, d=0.0: S.at((fx(z) + d, y, z)); FN = unit((1, 0, 0.05))
    pf = lambda y, z, d=0.0: Frame(face(y, z, d), tuple(FN), (0, 1, 0), tuple(unit((-0.05, 0, 1))))
    # the vents' row in its finish frame: two vents, between them the clock over the hazard switch
    for sg in (-1, 1): vent(cab, pf(sg * 88, -13), 100, 42, slats=3, group='stack', depth=18, frame=((-62, 62, -30, 28), *FIN), proud=2.5)
    plate(cab, pf(0, -1), rrect(-26, 26, -30, 28, 2, 1), 'dashStackTrim', *FIN, proud=2.5, back=-2, group='stack')
    plate(cab, pf(0, 9, 2.5), rrect(-22, 22, -8, 10, 2, 1), 'dashClimate', '#1d3530', 0.4, 'glow', proud=1.5, back=-1, group='stack')
    plate(cab, pf(0, -14, 2.5), rrect(-17, 17, -9, 7, 2, 1), 'dashHazard', '#a32a22', 0.4, proud=2, back=-1, group='stack')
    # the display's frame standing proud, the display, the row of buttons under it; a column of buttons each side under a small readout
    plate(cab, pf(0, -118), rrect(-102, 102, -76, 72, 7), 'dashStackFrame', '#18181b', 0.3, proud=7, back=-2, bevel=2.5, group='stack')
    plate(cab, pf(0, -106, 7), rrect(-88, 88, -52, 52, 3, 1), 'dashRadio', '#143a36', 0.55, 'glow', proud=0.8, back=-1, bevel=0, group='stack')
    plate(cab, pf(0, -178, 7), rrect(-90, 90, -9, 9, 2, 1), 'dashStackButtons', '#232427', 0.3, proud=1.5, back=-1, bevel=0.6, group='stack')
    for k in range(-3, 4): cab.line([face(k * 25.5 + 12.7, -187, 9), face(k * 25.5 + 12.7, -169, 9)], w=0.5, part='dashStack') if k < 3 else None
    for sg in (-1, 1):
        plate(cab, pf(sg * 136, -150), rrect(-19, 19, -74, 70, 4, 1), 'dashStackButtons', '#232427', 0.3, proud=3, back=-1, bevel=1, group='stack')
        plate(cab, pf(sg * 136, -64), rrect(-17, 17, -9, 9, 2, 1), 'dashClimate', '#2c6b3a', 0.4, 'glow', proud=3, back=-1, bevel=0.6, group='stack')
        for k in range(1, 7): cab.line([face(sg * 136 - 19, -80 - k * 20.4, 3.6), face(sg * 136 + 19, -80 - k * 20.4, 3.6)], w=0.5, part='dashStack')
    plate(cab, pf(0, -212), rrect(-102, 102, -11, 11, 3, 1), 'dashStackLid', '#101012', 0.35, proud=2.5, back=-1, group='stack')
    # the finish panel sloping down to the console with the two players' slots
    p0, p1 = (60, 0, -236), (104, 0, -350); L = math.hypot(44, 114); sl = unit((44, 0, -114)); sn = unit((114, 0, 44))
    AF = Frame(S.at(p0), tuple(sn), (0, 1, 0), tuple(-sl))                                    # its z runs up the slope
    plate(cab, AF, rrect(-SW + 44, SW - 44, -L + 6, -6, 5), 'dashStackTrim', *FIN, proud=3.5, back=-2, group='stack')
    for t, w, h in ((0.26, 150, 9), (0.62, 132, 8)): plate(cab, Frame(AF.at((3.5, 0, -t * L))), rrect(-w / 2, w / 2, -h / 2, h / 2, 2, 1), 'dashSlot', '#070708', 0.4, proud=0.8, back=-1, bevel=0, group='stack')
    plate(cab, Frame(AF.at((3.5, 0, -0.42 * L)), AF.x, AF.y, AF.z), rrect(-70, 70, -5, 5, 1.5, 1), 'dashStackButtons', '#1c1d20', 0.3, proud=1.2, back=-1, bevel=0, group='stack')

def centre_console(cab):
    GY = -26; th = 132; x0 = A['dashX'] + 104; zs = A['dashTopZ'] - 350; cz = 560; kx = 1915; bx0, bx1 = 2130, 2750; lid = A['hip'][2] + 135; fz = A['floorZ']
    console(cab, [(A['dashX'] - 300, zs + 70, SW, fz, 12), (x0 - 4, zs - 60, SW, fz, 12), (x0 + 60, cz + 8, th, fz, 12), (kx - 60, cz, th, fz, 12), (bx0 - 20, cz, th, fz, 12), (bx1 + 70, 400, th - 20, fz, 12), (bx1 + 220, 340, th - 40, fz, 12)], 'tunnel', FRAMEC, 0.12, 'leather')
    # the finish on its top round the selector's gate, sloping up to the stack's foot
    bm = bmesh.new(); hw = th - 20
    loft(bm, [[(x, -hw, z), (x, hw, z), (x, hw, z + 5), (x, -hw, z + 5)] for x, z in ((x0 + 2, zs - 52), (x0 + 60, cz + 9), (bx0 - 34, cz + 1))]); cab.add(bm, 'consoleTrim', *FIN, bevel=1.5, segs=1, group='console')
    G = Frame((kx, GY, cz + 6), (0, 0, 1), (0, 1, 0), (-1, 0, 0))                               # the gate's plate: its x up, its z toward the nose
    plate(cab, G, rrect(-46, 46, -70, 70, 10), 'shifterGate', *CHROME, proud=6.5, back=-1, bevel=1, group='console')
    cab.line([(kx + a, GY + b, cz + 13.2) for a, b in ((-46, 14), (-26, 14), (-26, -4), (-4, -4), (-4, 12), (20, 12), (20, -8), (46, -8))], w=3.2, part='shifterGate')
    plate(cab, Frame(((kx + 70 + bx0 - 34) / 2, 30, cz + 6), (0, 0, 1), (0, 1, 0), (-1, 0, 0)), rrect(-50, 50, -16, 16, 3, 1), 'dashSwitches', DARK, 0.3, proud=2.5, back=0, bevel=0.8, group='console')
    # the selector: a bright stem, the leather grip with its bright collar
    foot = (kx - 44, GY + 14, cz + 8); tip = (kx - 64, GY + 14, cz + 102); ax = unit(vsub(tip, foot)); LF = Frame(foot, tuple(ax), (0, 1, 0), tuple(Vector(ax).cross(Vector((0, 1, 0))))); Ln = math.dist(foot, tip)
    bm = bmesh.new(); lathe(bm, LF, [(0, 6.5), (Ln - 22, 6.5)], lod(8, 6)); cab.add(bm, 'shifterLever', *CHROME, bone='lever', group='console')
    bm = bmesh.new(); lathe(bm, LF, [(Ln - 26, 11), (Ln - 22, 13), (Ln - 10, 19), (Ln + 18, 25), (Ln + 40, 22), (Ln + 50, 12), (Ln + 52, 0)], lod(12, 8)); cab.add(bm, 'shifterKnob', LEATHER, 0.3, 'leather', bone='lever', sharp=50, group='console')
    cab.anchors['lever'] = {'pivot': list(foot), 'knob': [round(v, 1) for v in vadd(tip, vmul(tuple(ax), 24))]}
    # the box between the seats: a padded leather lid, the rear passengers' vents on its end
    bm = bmesh.new(); loft(bm, [[(x, -hw2, cz - 60), (x, -hw2, z - 14), (x, -hw2 + 14, z), (x, hw2 - 14, z), (x, hw2, z - 14), (x, hw2, cz - 60)] for x, z, hw2 in ((bx0, cz + 40, th - 8), (bx0 + 46, lid, th - 10), (bx1 - 24, lid, th - 10), (bx1, cz - 20, th - 8))])
    cab.add(bm, 'consoleBox', LEATHER, 0.2, 'leather', bevel=9, group='console')
    cab.line([(bx0 + 52, -th + 26, lid + 1), (bx1 - 30, -th + 26, lid + 1), (bx1 - 30, th - 26, lid + 1), (bx0 + 52, th - 26, lid + 1)], closed=True, part='consoleBox')
    vent(cab, Frame((bx1 + 12, 0, cz + 50), unit((1, 0, 0.3)), (0, 1, 0), unit((-0.3, 0, 1))), 150, 56, slats=3, group='console')

def wheel(cab):
    # the black cabin's photograph, straight on (0.82 px a mm at the wheel): a thick leather rim 380 across; a large pad, widest a
    # little above its middle, narrowing to a rounded foot; a broad spoke each side at the rim's middle carrying the switches;
    # two spokes down to the lower corners in the trim's finish, a small opening between each and the side spoke, a wide one at the foot
    f = leaning(A['wheel'], -A['rake']); R = 174.5
    pad = rounded([(-100, 50, 16), (100, 50, 16), (129, 20, 14), (119, -42, 18), (66, -110, 22), (-66, -110, 22), (-119, -42, 18), (-129, 20, 14)], 1)
    spokes = [((sg * 120, 10), (sg * 166, 12), 74, 60, 18, (-16, -6)) for sg in (-1, 1)] + [((sg * 92, -78), (sg * 117, -122), 54, 46, 16, (-18, -6)) for sg in (-1, 1)]
    btn = [(sg * 113, 16, 30, 34, '#0e0e10') for sg in (-1, 1)] + [(sg * 100, -44, 26, 38, '#0e0e10') for sg in (-1, 1)]
    steering_wheel(cab, f, R, (15.5, 17), pad, spokes, LEATHER, buttons=btn, spoke_cols=[(LEATHER, 0.2, 'leather')] * 2 + [FIN] * 2, pad_depth=(-52, -8, 6),
                   horn=rounded([(-78, 34, 12), (78, 34, 12), (100, 8, 10), (92, -40, 14), (52, -92, 16), (-52, -92, 16), (-92, -40, 14), (-100, 8, 10)], 2))
    column(cab, f, PLASTIC, stalks=((-1, 168, 13), (1, 168, 13)))
    cab.anchors['wheel'] = {'centre': list(A['wheel']), 'rake': A['rake'], 'rimR': R, 'grip': 16, 'logo': [round(v, 1) for v in f.at((6.5, 0, -6))]}

def seats(cab):
    # the front seats (the rear seat photographs show their backs, the black cabin's their cushions): broad and flat with low
    # sides, the head restraint apart on two posts; the rear bench with its folding armrest's section and three head restraints
    fdz = A['floorZ'] - A['hip'][2]
    for side, nm in ((-1, 'seatR'), (1, 'seatL')):
        seat(cab, Frame((A['hip'][0], side * abs(A['hip'][1]), A['hip'][2])), nm, LEATHER, A['recline'], fdz,
             [(-470, -92, -178, 6, 258, 176), (-420, -68, -205, 20, 266, 180), (-60, -92, -210, 30, 266, 180), (110, -108, -205, 18, 256, 176)],
             [(0, 256, 20, 124, 176), (140, 264, 42, 126, 176), (420, 262, 36, 112, 172), (600, 246, 18, 94, 150), (668, 214, 4, 78, 110)], (716, 896, 128, 104))
    hr = 640; am = 118
    bench(cab, 2940, 3420, A['floorZ'] + 250, A['floorZ'], hr, am, (3680, 1040), LEATHER, heads=[(-(hr + am) / 2 + 10, 150, 1), (0, 108, 0.72), ((hr + am) / 2 - 10, 150, 1)])

def doors(cab):
    # the doors' trim (the rear seat photographs, the black cabin's right edge): the finish strip under the glass, the armrest with its
    # finish pull, the bright inner handle in its recess, the switches' panel on the armrest (the front door's a long finish oval)
    az = A['hip'][2] + 200; sz = A['beltZ'] - 50
    for nm, d0, d1 in (('doorFCard', A['doorX'][0], A['doorX'][1]), ('doorRCard', A['doorX'][1], A['rearX'] + 10)):
        fr = nm == 'doorFCard'; xa = d0 + (330 if fr else 110); xb = d1 - (90 if fr else 130); rise = (0, 0, 0, 10) if fr else (0, 0, 34, 70)
        for sg in (-1, 1):
            door_trim(cab, nm, sg, d0 + 6, d1 - 6, door_face, A['sillZ'], A['beltZ'], LEATHER,
                      [(x, az + rise[i], 74 * (0.45 if i in (0, 3) else 1), 70) for i, x in enumerate((xa, xa + 70, xb - 60, xb))],
                      inserts=[(d0 + (150 if fr else 50), d1 - 60, sz - 19, sz + 19, *FIN, 4)], handle=(xa + 20, sz - 78, 120),
                      plates=[(xa + 170, az, 190 if fr else 120, 54, *FIN, 62), (xa + 170, az + 3, 120 if fr else 70, 30, '#101012', 0.3, 'plain', 62)],
                      pocket=(d0 + 180, d1 - 170, A['sillZ'] + 60, A['sillZ'] + 190) if fr else None)

def build():
    cab = Cabin('kremlin')
    if 'dash' in ITEMS: dash(cab); stack(cab); centre_console(cab)
    if 'wheel' in ITEMS: wheel(cab)
    if 'seats' in ITEMS: seats(cab)
    if 'doors' in ITEMS: doors(cab)
    return cab

if __name__ == '__main__':
    cab = build(); by = cab.count(); print('triangles', sum(by.values()), by)
    os.makedirs(OUT, exist_ok=True); cab.export(os.path.join(OUT, 'cabin_race.json' if RACE['on'] else 'cabin.json'))
    if 'gate' in OPT:
        g = OPT['gate']; os.makedirs(g, exist_ok=True); rows = []
        for k in OPT.get('cams', 'black,grey').split(','):
            cam, ph, W, H = CAMS[k]; out = os.path.join(g, 'kremlin_%s.png' % k); render(cab, cam, out, W, H, hide=OPT.get('hide'), only=OPT.get('only'), exposure=float(OPT.get('exp', 1.6))); rows.append((os.path.join(REF, ph), out))
        sheet(rows, os.path.join(g, OPT.get('sheet', 'kremlin_sheet.png')))
