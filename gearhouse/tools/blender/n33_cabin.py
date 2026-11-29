# The N33's interior made in Blender (docs/systems/117, 119 section 15), one part at a time, each against the two dash
# photographs through cameras fitted to them. The cabin is the v4 body's (render/car/bodies.ts N33_CABIN: the dash's face,
# the wheel's centre and rake, the hip point, the doors' inside), right-hand drive.
#   <venv>/bin/python tools/blender/n33_cabin.py <out dir> [race] [gate=<dir for pictures>] [items=dash,wheel,seats,doors]
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from interior_lib import *

ARGS = [a for a in sys.argv[1:] if '=' not in a]; OPT = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a)
OUT = ARGS[0] if ARGS else '.'; RACE['on'] = 'race' in ARGS; ITEMS = OPT.get('items', 'dash,wheel,seats,doors').split(',')
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'bnr33', 'interior')
A = dict(dashX=1720, dashTopZ=925, wheel=(1990, -372, 845), rake=22, hip=(2410, -372, 505), recline=23, floorZ=200, half=780, sillZ=400, beltZ=918,
         doorX=(1530, 2855), rearX=3330, screenFootZ=948, tunnelHalf=110,
         cowl=[(0, 1428), (200, 1440), (300, 1456), (400, 1486), (500, 1538), (560, 1566), (612, 1590), (700, 1612)],
         doorIn=[(400, 812), (560, 818), (700, 815), (800, 790), (860, 756), (918, 708)])
DASHC, PLASTIC, PANEL, DARK, LEATHER, CLOTH = '#28292c', '#202124', '#1a1b1d', '#0c0c0e', '#19191b', '#232428'
SW = 125                                      # the centre stack's half width at its top
def cowl_x(y):
    Cw = A['cowl']; q = abs(y)
    for i in range(1, len(Cw)):
        if q <= Cw[i][0]: (y0, x0), (y1, x1) = Cw[i - 1], Cw[i]; return x0 + (x1 - x0) * (q - y0) / (y1 - y0)
    return Cw[-1][1]
def door_face(z):
    Dn = A['doorIn']
    for i in range(1, len(Dn)):
        if z <= Dn[i][0]: (z0, w0), (z1, w1) = Dn[i - 1], Dn[i]; return w0 + (w1 - w0) * (z - z0) / (z1 - z0)
    return Dn[-1][1]
D = Frame((A['dashX'], 0, A['dashTopZ'])); WY = A['wheel'][1]
POCKET = dict(half=196, foot=-112, back=-78)
# the cameras fitted to the photographs (the wheel's rim as an ellipse, the vents', the gauges' and the radio's corners)
CAMS = {'front': ({'eye': [2826, -340, 1018], 'at': [1888, -213, 810], 'fov': 40, 'hide': '^seat[LR]'}, 'dash_driver_front_whitegauges.jpg', 640, 480),
        '34': ({'eye': [2720, -590, 1047], 'at': [1947, -228, 712], 'fov': 42, 'roll': -0.5}, 'dash_driver_34_black.jpg', 1280, 853)}
def interp(tab, y):
    for i in range(1, len(tab)):
        if y >= tab[i][0]: (y0, *a), (y1, *b) = tab[i - 1], tab[i]; t = (y - y0) / (y1 - y0); return [a[k] + (b[k] - a[k]) * t for k in range(len(a))]
    return list(tab[-1][1:])
# the hood from the stack's left edge over the vents and up over the instruments to the driver's vent: (y, rise, rear reach, the wall under it)
HOOD = [(SW + 6, 2, 16, 12), (SW - 22, 20, 30, 20), (-SW + 4, 22, 32, 20), (WY + 200, 36, 40, POCKET['back']), (WY + 110, 64, 62, POCKET['back']), (WY - 20, 74, 72, POCKET['back']),
        (WY - 200, 42, 40, POCKET['back']), (WY - 236, 30, 30, 8), (WY - 316, 4, 14, 8)]

def dash(cab):
    hw = A['doorIn'][-1][1] - 18; cz = A['screenFootZ'] - A['dashTopZ']; K = POCKET
    ys = sorted([-hw, WY - K['half'] - 12, WY - K['half'], WY, WY + K['half'], WY + K['half'] + 12, -SW + 20, 0, SW + 10, 300, 480, hw])
    def prof(y):
        cx = cowl_x(y) - A['dashX']; pk = abs(y - WY) <= K['half'] + 1; top = cz + 6 * (1 - (y / hw) ** 2)
        P = [(cx, top), (-90, 8), (K['back'], 2), (K['back'], -20), (K['back'], -50), (K['back'], -80), (K['back'], K['foot']), (14, K['foot'] - 10), (30, -230), (6, -300), (-120, -330), (cx, -330)] if pk else \
            [(cx, top), (-90, 8), (-12, 0), (8, -14), (16, -70), (24, -128), (12, -136), (26, -150), (30, -230), (6, -300), (-120, -330), (cx, -330)]
        return [D.at((x, y, z)) for x, z in P]
    bm = bmesh.new(); loft(bm, [prof(y) for y in ys]); cab.add(bm, 'dash', DASHC, 0.15, 'leather', bevel=9, segs=1, group='dash')
    # ---- the hood: one piece from the stack's left shoulder over the vents, rising over the instruments, down to the driver's vent
    bm = bmesh.new(); rings = []
    for y, h, xr, back in HOOD:
        rings.append([D.at((x, y, z)) for x, z in [(-300, 4), (-200, 6 + h * 0.66), (xr - 100, 8 + h), (xr, h * 0.74), (xr - 5, h * 0.74 - 19), (back + 1, h * 0.74 - 22), (back + 1, min(-2, h * 0.74 - 24))]])
    loft(bm, rings); cab.add(bm, 'dashBinnacle', DASHC, 0.15, 'leather', sub=1, crease=58, sharp=42, group='dash')
    # ---- the instruments' panel tipped to the eyes, its five dials: two small ones at the left, the speedometer and the rev counter, a small one at the right
    U = unit((-36, 0, 150)); N = unit((150, 0, 36))
    def panel(y, z, lift=0): return vadd(D.at((-36 + (z - K['foot']) * (-36 / 150), y, z)), vmul(tuple(N), lift))
    bm = bmesh.new(); pts = [panel(WY + K['half'] - 1, K['foot']), panel(WY - K['half'] + 1, K['foot']), panel(WY - K['half'] + 1, 20), panel(WY - 100, 44), panel(WY, 50), panel(WY + 100, 44), panel(WY + K['half'] - 1, 20)]
    bm.faces.new([bm.verts.new(C(p)) for p in pts]); cab.add(bm, 'gaugePanel', '#09090b', 0.25, toward=tuple(N), group='dash', recalc=False)
    # the window's surround: a dark frame standing off the panel with rounded ends (the photograph: the cluster's own bezel)
    win = rounded([(-188, -100, 26), (188, -100, 26), (188, 22, 40), (-188, 22, 40)], lod(3, 2)); wi = [(y * 0.955, -39 + (z + 39) * 0.9) for y, z in win]
    bm = bmesh.new(); pf = Frame(panel(WY, 0, 0), tuple(N), (0, 1, 0), tuple(U))
    loft(bm, [[pf.at((30, y * 1.03, z * 1.06 - 2)) for y, z in win], [pf.at((26, y, z)) for y, z in win], [pf.at((4, y, z)) for y, z in wi]], caps=False); cab.add(bm, 'gaugeCowl', PANEL, 0.2, toward=tuple(N), sharp=40, group='dash', recalc=False)
    dials = []
    for i, (dy, z, R) in enumerate([(168, -66, 17), (126, -68, 17), (-52, -44, 45), (58, -46, 45), (-128, -64, 20)]):   # in the gauge set's order: the two small ones, the rev counter, the speedometer, the right one
        c = panel(WY + dy, z, 3); gf = Frame(c, tuple(N), (0, 1, 0), tuple(U))
        bezel(cab, gf, R + 1, depth=10 if R > 30 else 7, lip=2.2, name='gaugeBezel', col='#121214', flare=1.06)
        dials.append({'c': [round(v, 1) for v in c], 'n': [round(v, 4) for v in N], 'up': [round(v, 4) for v in U], 'R': R})
    cab.anchors['dials'] = dials
    # ---- the driver's vent in its pod beside the instruments, the mirrors' switch panel under it; the passenger's end vent; the pad's grilles
    dv = WY - 266; vent(cab, Frame(D.at((10, dv, -58))), 62, 60, slats=3, frame=((-44, 44, -42, 42), PANEL, 0.2, 'plain'), proud=6, r=8)
    plate(cab, Frame(D.at((24, dv + 14, -150))), rrect(-26, 26, -34, 30, 5, 1), 'dashSwitches', '#141416', 0.3, proud=4, back=-2, bevel=2)
    for k in (-1, 1): plate(cab, Frame(D.at((28, dv + 14, -150 + k * 15))), rrect(-12, 12, -8, 8, 2, 1), 'dashStackButtons', '#2a2b2f', 0.3, proud=2.5, back=-1, bevel=0)
    pv = hw - 60; vent(cab, Frame(D.at((16, pv, -72))), 40, 96, slats=4, frame=((-30, 30, -58, 58), PANEL, 0.2, 'plain'), proud=5, r=8, knob=False)
    for sg in (-1, 1):
        y = sg * (hw - 120); x = cowl_x(y) - A['dashX'] + 96; vent(cab, Frame(D.at((x, y, cz * 0.6 + 6)), unit((0.06, 0, 1)), (0, 1, 0), (-1, 0, 0.06)), 110, 44, slats=5, knob=False, r=18, vertical=True, flat=True)
    # the passenger's air bag lid drawn on the pad, the glove box's lid on the face
    cab.line([D.at((x, y, 9 - 0.02 * x)) for x, y in ((-70, 150), (-70, 520), (-110, 548), (-250, 548), (-272, 520), (-272, 150))], closed=True, part='dash')
    cab.line([D.at((27, SW + 30, -150)), D.at((27, hw - 40, -150)), D.at((30, hw - 40, -232)), D.at((30, SW + 30, -232))], closed=True, part='dash')
    plate(cab, Frame(D.at((27, 380, -160))), rrect(-22, 22, -6, 6, 2, 1), 'dashSwitches', '#141416', 0.3, proud=3, back=-1, bevel=0)

def stack(cab):
    S = D; fx = lambda z: 22 + (-z) * 0.11                                                      # the fascia leans back toward the seats as it goes down
    hwz = lambda z: SW - 2 if z > -300 else SW - 2 - (-(z + 300)) * 0.2
    zz = [-2, -300, -420]; P = lambda y, z: S.at((fx(z), y, z))
    bm = bmesh.new(); out = rounded([(SW - 2, -2, 18), (SW - 2, -300, 4), (SW - 22, -330, 10), (SW - 22, -420, 8), (-SW + 22, -420, 8), (-SW + 22, -330, 10), (-SW + 2, -300, 4), (-SW + 2, -2, 18)], lod(2, 1))
    loft(bm, [[S.at((fx(z) - 60, y, z)) for y, z in out], [P(y, z) for y, z in out]]); cab.add(bm, 'dashStack', PANEL, 0.2, bevel=5, segs=1, group='stack')
    FN = unit((1, 0, 0.11)); FU = unit((-0.11, 0, 1)); pf = lambda y, z, d=0.0: Frame(S.at((fx(z) + d, y, z)), tuple(FN), (0, 1, 0), tuple(FU))
    # two vents side by side under the hood; a row of small round switches with the hazard's red one in the middle
    for sg in (-1, 1): vent(cab, pf(sg * 57, -46), 96, 50, slats=3, group='stack', depth=20, r=7, frame=((-54, 54, -30, 30), '#151517', 0.2, 'plain'), proud=2.5)
    for y, r, col in ((62, 11, '#2a2b2f'), (-4, 12, '#b0261e'), (-52, 9, '#2a2b2f')):
        bm = bmesh.new(); lathe(bm, pf(y, -101), [(0, r + 3), (3, r + 2), (6, r - 1), (6, 0)], lod(10, 8)); cab.add(bm, 'dashHazard' if col == '#b0261e' else 'dashStackButtons', col, 0.4, sharp=50, group='stack')
    plate(cab, pf(-88, -101), rrect(-16, 16, -9, 9, 2, 1), 'dashClimate', '#1c3a2a', 0.4, 'glow', proud=1.5, back=-1, bevel=0, group='stack')
    # the three small gauges in their panel
    plate(cab, pf(0, -157), rrect(-98, 98, -30, 30, 4, 1), 'dashStackTrim', '#141416', 0.25, proud=3, back=-2, bevel=2, group='stack'); sub = []
    for y in (62, 0, -62):
        gf = pf(y, -157, 3); bezel(cab, gf, 24, depth=8, lip=2.0, name='gaugeBezel', col='#0e0e10', flare=1.05, group='stack')
        sub.append({'c': [round(v, 1) for v in gf.at((1.5, 0, 0))], 'n': [round(v, 4) for v in FN], 'up': [round(v, 4) for v in FU], 'R': 24})
    cab.anchors['stackDials'] = sub
    # the climate's panel (its readout and two rows of keys), the radio (its display, a knob, the keys)
    plate(cab, pf(0, -214), rrect(-95, 95, -21, 21, 3, 1), 'dashClimate', '#17181a', 0.3, proud=3, back=-2, bevel=2, group='stack')
    plate(cab, pf(-18, -208, 3), rrect(-50, 50, -9, 9, 2, 1), 'dashClimate', '#20362f', 0.4, 'glow', proud=1.2, back=-1, bevel=0, group='stack')
    for k in range(-3, 4): cab.line([S.at((fx(-226) + 3.6, k * 24 + 12, -232)), S.at((fx(-226) + 3.6, k * 24 + 12, -220))], w=0.5, part='dashStack')
    cab.line([S.at((fx(-219) + 3.6, -90, -219)), S.at((fx(-219) + 3.6, 90, -219))], w=0.5, part='dashStack')
    plate(cab, pf(0, -276), rrect(-92, 92, -25, 25, 3, 1), 'dashRadio', '#101113', 0.4, proud=3.5, back=-2, bevel=2, group='stack')
    plate(cab, pf(-12, -272, 3.5), rrect(-46, 46, -11, 11, 2, 1), 'dashRadio', '#27506a', 0.5, 'glow', proud=1.2, back=-1, bevel=0, group='stack')
    bm = bmesh.new(); lathe(bm, pf(70, -276, 3.5), [(0, 14), (7, 13), (7, 0)], lod(10, 8)); cab.add(bm, 'dashStackButtons', '#2a2b2f', 0.5, sharp=50, group='stack')
    # the foot: the lighter at the left, the lidded pocket
    bm = bmesh.new(); lathe(bm, pf(72, -362), [(0, 13), (5, 12), (5, 0)], lod(10, 8)); cab.add(bm, 'dashStackButtons', '#2a2b2f', 0.5, sharp=50, group='stack')
    plate(cab, pf(-18, -366), rrect(-58, 58, -30, 30, 6, 1), 'dashStackLid', '#17181a', 0.3, proud=3, back=-2, bevel=2, group='stack')
    cab.line([S.at((fx(-350) + 3.6, 30, -350)), S.at((fx(-350) + 3.6, -66, -350))], w=0.6, part='dashStack')

def centre_console(cab):
    th = A['tunnelHalf']; fz = A['floorZ']; zf = A['dashTopZ'] - 420; x0 = A['dashX'] + 22 + 46
    console(cab, [(A['dashX'] - 280, zf + 40, th - 6, fz, 14), (x0, zf, th - 6, fz, 14), (x0 + 110, 462, th, fz, 16), (2160, 440, th, fz, 16), (2420, 432, th, fz, 16), (2440, 470, th, fz, 16), (2470, 505, th - 4, fz, 16), (2800, 505, th - 4, fz, 16), (2850, 440, th - 10, fz, 16)],
            'tunnel', PLASTIC, 0.12, bevel=6)
    # the lever's surround and its tall leather gaiter, the knob; the handbrake's lever beside it on the driver's side in its own gaiter
    sx, sy, sz = 2020, 14, 455
    G = Frame((sx, sy, sz), (0, 0, 1), (0, 1, 0), (-1, 0, 0))
    bm = bmesh.new(); o = rrect(-62, 62, -78, 78, 14, 1); i2 = rrect(-48, 48, -64, 64, 10, 1)
    loft(bm, [[G.at((-6, y, z)) for y, z in o], [G.at((5, y * 0.97, z * 0.97)) for y, z in o], [G.at((5, y, z)) for y, z in i2], [G.at((-2, y, z)) for y, z in i2]], caps=False); cab.add(bm, 'shifterBase', PANEL, 0.25, toward=(0, 0, 1), sharp=40, group='console', recalc=False)
    pv, kn = gaiter(cab, Frame((sx, sy, sz)), (62, 46), (-22, 0, 152), (-30, 0, 200), knob_prof=None, col=LEATHER, knob_col='#151517')
    cab.anchors['lever'] = {'pivot': [sx, sy, sz - 40], 'knob': [round(v, 1) for v in kn]}
    hp = (2330, -64, 452); tip = (2118, -64, 548); ax = unit(vsub(tip, hp)); HF = Frame(hp, tuple(ax), (0, 1, 0), tuple(Vector(ax).cross(Vector((0, 1, 0))))); Ln = math.dist(hp, tip)
    bm = bmesh.new(); loft(bm, [[HF.at((a, y * w, z * h)) for y, z in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for a, w, h in ((-10, 30, 26), (40, 26, 24), (110, 19, 19), (126, 16, 16))]); cab.add(bm, 'handbrakeBoot', LEATHER, 0.2, 'leather', bone='handbrake', sharp=35, group='console')
    bm = bmesh.new(); lathe(bm, HF, [(120, 13.5), (Ln - 8, 14.5), (Ln, 12), (Ln + 6, 7), (Ln + 13, 6.5), (Ln + 13, 0)], lod(10, 7)); cab.add(bm, 'handbrakeLever', '#151517', 0.3, 'leather', bone='handbrake', sharp=50, group='console')
    cab.anchors['handbrake'] = {'pivot': list(hp), 'grip': [round(v, 1) for v in HF.at((Ln - 50, 0, 0))], 'max': 0.42}
    # the tray beside the handbrake, the box's lid between the seats' backs
    T = Frame((2290, 44, 436), (0, 0, 1), (0, 1, 0), (-1, 0, 0)); bm = bmesh.new(); o = rrect(-36, 36, -80, 80, 9, 1)
    loft(bm, [[T.at((1.5, y, z)) for y, z in o], [T.at((-26, y * 0.92, z * 0.96)) for y, z in o]], caps=False); bm.faces.new([bm.verts.new(C(T.at((-26, y * 0.92, z * 0.96)))) for y, z in o]); cab.add(bm, 'consoleTray', '#121214', 0.15, toward=(0, 0, 1), sharp=50, group='console', recalc=False)
    cab.line([(2476, -th + 20, 506), (2794, -th + 20, 506), (2794, th - 20, 506), (2476, th - 20, 506)], closed=True, part='tunnel')

def wheel(cab):
    # the two photographs (0.8 px a mm at the wheel in the straight-on one): a thick leather rim 370 across; a broad pad round a
    # round boss, a deep horn spoke each side at the rim's middle (its dotted horn pad), two spokes down to the lower corners, an opening at the foot
    f = leaning(A['wheel'], -A['rake']); R = 167.5
    pad = rounded([(-76, 42, 16), (76, 42, 16), (102, 12, 12), (94, -50, 16), (58, -102, 20), (-58, -102, 20), (-94, -50, 16), (-102, 12, 12)], 1)
    spokes = [((sg * 96, -2), (sg * 153, 2), 70, 54, 26, (-18, -4)) for sg in (-1, 1)] + [((sg * 68, -80), (sg * 104, -131), 50, 42, 22, (-20, -4)) for sg in (-1, 1)]
    btn = [(sg * 118, 0, 36, 32, '#222326') for sg in (-1, 1)]
    steering_wheel(cab, f, R, (17, 18.5), pad, spokes, LEATHER, buttons=btn, pad_depth=(-58, -10, 8), rim_grip=[(0, 40, 0.05), (180, 40, 0.05)],
                   horn=[(46 * math.cos(i / 16 * 2 * math.pi), -8 + 46 * math.sin(i / 16 * 2 * math.pi)) for i in range(16)])
    column(cab, f, PLASTIC, r=(38, 46, 70), stalks=((-1, 160, 13), (1, 160, 13)))
    cab.anchors['wheel'] = {'centre': list(A['wheel']), 'rake': A['rake'], 'rimR': R, 'grip': 17.5, 'logo': [round(v, 1) for v in f.at((8.6, 0, -8))]}

def seats(cab):
    # the front seats (the catalogue's picture and the photographs show the cushions): sports seats with deep sides on the cushion
    # and the back, a separate head restraint; the two rear places of the 2+2 either side of the tunnel's hump
    fdz = A['floorZ'] - A['hip'][2]
    for side, nm in ((-1, 'seatR'), (1, 'seatL')):
        seat(cab, Frame((A['hip'][0], side * abs(A['hip'][1]), A['hip'][2])), nm, CLOTH, A['recline'], fdz,
             [(-460, -82, -170, 10, 236, 150), (-400, -62, -195, 36, 250, 150), (-60, -88, -200, 50, 250, 150), (100, -104, -195, 30, 240, 150)],
             [(0, 236, 36, 120, 140), (150, 252, 72, 128, 140), (400, 250, 68, 116, 140), (560, 236, 40, 96, 130), (650, 198, 12, 80, 100)], (700, 880, 118, 100))
    bench(cab, 2900, 3290, A['floorZ'] + 215, A['floorZ'], 610, 100, (3445, 905), CLOTH, heads=[], roll_k=1.2, mid_k=2.5)

def doors(cab):
    # the doors' trim (the catalogue's picture: a cloth panel let into the card, the inner handle in its dark bezel, the armrest with the
    # pull's hollow; the photograph: the window switches on the armrest, the bin low at the card's rear)
    az = A['hip'][2] + 170; d0, d1 = A['doorX']
    for sg, nm in ((1, 'doorCardL'), (-1, 'doorCardR')):
        door_trim(cab, nm, sg, d0 + 10, d1 - 10, door_face, A['sillZ'], A['beltZ'], PLASTIC,
                  [(x, az + r, 66 * k, 64) for x, r, k in ((d0 + 330, 0, 0.4), (d0 + 400, 0, 1), (d1 - 360, 10, 1), (d1 - 280, 16, 0.4))],
                  inserts=[(d0 + 300, d1 - 200, az + 60, A['beltZ'] - 70, '#3b3d44', 0.1, 'canvas', 3)], handle=(d0 + 560, az + 150, 150),
                  plates=[(d0 + 520, az, 130, 46, '#121214', 0.3, 'plain', 56)], pocket=(d1 - 420, d1 - 120, A['sillZ'] + 30, A['sillZ'] + 170))

def build():
    cab = Cabin('n33')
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
        for k in OPT.get('cams', 'front,34').split(','):
            cam, ph, W, H = CAMS[k]; out = os.path.join(g, 'n33_%s.png' % k); render(cab, cam, out, min(W, 800), round(H * min(W, 800) / W), hide=OPT.get('hide'), only=OPT.get('only'), exposure=float(OPT.get('exp', 2.3))); rows.append((os.path.join(REF, ph), out))
        sheet(rows, os.path.join(g, OPT.get('sheet', 'n33_sheet.png')))
