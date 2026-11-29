# The N33's interior made in Blender (docs/systems/117, 119 section 15), one part at a time, each against the two dash
# photographs through cameras fitted to them. The cabin is the v4 body's (render/car/bodies.ts N33_CABIN: the dash's face,
# the wheel's centre and rake, the hip point, the doors' inside), right-hand drive.
#   <venv>/bin/python tools/blender/n33_cabin.py <out dir> [race] [gate=<dir for pictures>] [items=dash,wheel,seats,doors]
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from interior_lib import *
from cabin_paint import *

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

CLUSTER = [(168, -66, 17), (126, -68, 17), (-52, -44, 45), (58, -46, 45), (-128, -64, 20)]      # the oil's pressure and the water at the left, the rev counter, the speedometer, the fuel (across from the wheel's line, up, radius)
STACK = {}
def stack_line():
    """the centre stack's and the console's middle line in the dash's frame (x toward the seats, z up): from under the hood down the fascia
    (leaning toward the seats as it goes down), round into the console's top, which falls gently past the lever to the box between the seats"""
    fx = lambda z: 22 + (-z) * 0.11; e = lambda x, zabs: (x - A['dashX'], zabs - A['dashTopZ'])
    ctl = [(2, 8), (fx(-3), -3, 8), (fx(-412), -412, 34), (*e(1905, 461), 160), (*e(2160, 441), 400), e(2440, 431)]
    pts = fillet(ctl, deg=lod(10, 20)); U = Unroll(pts); STACK.update(fx=fx, pts=pts, U=U, len=U.s[-1], sz=lambda z: U.along((fx(z), z)), sx=lambda x: U.along((x - A['dashX'], 445 - A['dashTopZ'])), foot=U.along((fx(-412) + 6, -420)))
    return pts, U
def gauge_picture(r, a, b, R, at=-40, ring='#c9ccd0', needle='#e8452a'):
    """a small dial as a picture: a dark face, a pale ring of a scale, a needle at rest (it does not move)"""
    r.disc(a, b, R + 2.5, '#2a2b2f').disc(a, b, R, '#060607').arc(a, b, R * 0.78, -125, 125, R * 0.09, ring)
    t = math.radians(at); r.line([(a, b), (a + math.sin(t) * R * 0.72, b + math.cos(t) * R * 0.72)], R * 0.1, needle).disc(a, b, R * 0.14, '#111113')
def paint_sheet(cab):
    S = Sheet(1024, 1024); cab.sheet = S; R = {}; BASE = '#1a1b1d'; KEY = '#3c3e44'
    # the centre stack and the console unrolled down their middle line (a: to the eye's right, b: up the line)
    st = R['stack'] = S.region('stack', 2 * 126, STACK['len'], 0.92); st.fill(BASE); top = STACK['len'] / 2; B = lambda z: top - STACK['sz'](z); a = lambda y: -y
    for y in (57, -57): st.rect(a(y) - 53, B(-75), a(y) + 53, B(-17), '#101012', 6); slats(st, a(y) - 47, B(-70), a(y) + 47, B(-22), 4, slat='#3a3c42', rad=5)        # the two vents under the hood
    for y, r, c in ((62, 11, '#34363b'), (-4, 12, '#b0261e'), (-52, 9, '#34363b')): st.disc(a(y), B(-101), r + 2.5, '#0c0c0e').disc(a(y), B(-101), r, c)                  # the round switches, the hazard's red one in the middle
    st.poly([(a(-4) - 5, B(-105)), (a(-4) + 5, B(-105)), (a(-4), B(-95))], '#f0d0c8').rect(a(-88) - 16, B(-110), a(-88) + 16, B(-92), '#102a1c', 2).rect(a(-88) - 9, B(-104), a(-88) + 9, B(-98), '#5fd08a', 1)
    st.rect(-98, B(-187), 98, B(-127), '#0e0e10', 4)                                              # the three small gauges in their panel
    for i, y in enumerate((62, 0, -62)): gauge_picture(st, a(y), B(-157), 24, at=(-70, -20, -100)[i])
    st.rect(-95, B(-235), 95, B(-193), '#101113', 3).rect(a(-18) - 50, B(-217), a(-18) + 50, B(-199), '#14261f', 2).rect(a(-18) - 30, B(-211), a(-18) - 4, B(-205), '#6fe0a0', 1)   # the climate's panel: its readout, its keys
    keys(st, -92, B(-233), 92, B(-220), 7, 1, KEY); keys(st, a(60) - 30, B(-217), a(60) + 30, B(-199), 2, 1, KEY)
    st.rect(-92, B(-301), 92, B(-251), '#0b0b0d', 3).rect(a(-12) - 46, B(-283), a(-12) + 46, B(-261), '#16364a', 2).rect(a(-12) - 30, B(-275), a(-12) + 10, B(-269), '#7fc4e8', 1)   # the radio: its display, its knob, its keys
    st.disc(a(70), B(-276), 14, '#34363b').disc(a(70), B(-276), 8, '#1a1b1d'); keys(st, a(-12) - 46, B(-298), a(-12) + 46, B(-286), 6, 1, KEY)
    st.disc(a(72), B(-362), 14, '#0c0c0e').disc(a(72), B(-362), 10, '#34363b').rect(a(-18) - 58, B(-396), a(-18) + 58, B(-336), '#0e0e10', 6).rect(a(-18) - 50, B(-350), a(-18) + 50, B(-346), '#2e3034', 1)   # the lighter, the lidded pocket
    # the console's top (a modulation of its plastic): the lever's surround, the handbrake's slot, the tray
    X = lambda x: top - STACK['sx'](x); st.rect(a(14) - 62, X(2020 + 78), a(14) + 62, X(2020 - 78), '#3a3a3c', 14).rect(a(14) - 50, X(2020 + 66), a(14) + 50, X(2020 - 66), '#0a0a0b', 10)
    st.rect(a(-64) - 22, X(2350), a(-64) + 22, X(2110), '#101011', 10).rect(a(44) - 36, X(2370), a(44) + 36, X(2210), '#2c2c2e', 9).rect(a(44) - 30, X(2364), a(44) + 30, X(2216), '#0c0c0d', 7)
    st.soften(0.6)
    # the instruments' panel: black, a soft pale ring where each dial stands (the dials themselves are the game's)
    cl = R['cluster'] = S.region('cluster', 400, 176, 0.9); cl.fill('#070708')
    for dy, z, r in CLUSTER: cl.disc(-dy, z + 31, r + 3.5, '#34363b').disc(-dy, z + 31, r + 1, '#0b0b0c')
    cl.soften(0.9)
    # the driver's vent in its pod, the mirrors' switches under it, the passenger's end vent, the defroster's grilles
    v = R['dvent'] = S.region('dvent', 88, 84, 1.5); v.fill('#151517'); slats(v, -31, -30, 31, 30, 4, slat='#3a3c42', rad=7).soften(0.5)
    w = R['switch'] = S.region('switch', 52, 64, 1.6); w.fill('#141416'); keys(w, -16, -24, 16, 22, 1, 2, KEY, gap=5).soften(0.4)
    pv = R['pvent'] = S.region('pvent', 60, 116, 1.4); pv.fill('#151517'); slats(pv, -20, -48, 20, 48, 6, slat='#3a3c42', rad=7, tab=False).soften(0.5)
    dv = R['defrost'] = S.region('defrost', 118, 50, 1.2); dv.fill('#232427'); slats(dv, -54, -20, 54, 20, 8, vertical=True, ground='#060607', slat='#232427', rad=16, tab=False).soften(0.5)
    # the wheel's horn pads (a field of soft dots), the seats' cloth, the doors' cards and their cloth panels
    h = R['horn'] = S.region('horn', 36, 32, 2.6); h.fill('#222326')
    for i in range(4):
        for j in range(3): h.disc(-11 + i * 7.3, -8 + j * 8, 1.6, '#0c0c0e')
    h.soften(0.4)
    sp = R['seatpad'] = S.region('seatpad', 380, 520, 0.42); cloth(S, sp, pleats=3, seam=26, depth=0.16, weave=0.045, vertical=True)
    dc = R['dcloth'] = S.region('dcloth', 420, 200, 0.5); cloth(S, dc, pleats=0, seam=8, depth=0.12, weave=0.05)
    d = R['door'] = S.region('door', A['doorX'][1] - A['doorX'][0], A['beltZ'] - A['sillZ'], 0.36); d.fill((255, 255, 255)); n = S.noise((d.im.height, d.im.width), 12 * d.k); d.shade(lambda Aa, Bb: 0.97 - 0.06 * (n - 0.5))
    L, Hh = d.w, d.h; az = A['hip'][2] + 170 - (A['sillZ'] + A['beltZ']) / 2
    d.disc(-L / 2 + 190, -Hh / 2 + 150, 84, '#77777a').disc(-L / 2 + 190, -Hh / 2 + 150, 74, '#48484b').disc(-L / 2 + 190, -Hh / 2 + 150, 26, '#606063')     # the speaker's grille low at the front
    d.rect(-L / 2 + 560 - 86, az + 150 - 30, -L / 2 + 560 + 86, az + 150 + 30, '#1c1c1e', 9).soften(1.4)                                                         # the handle's dark bezel
    S.pack(); S.save(os.path.join(OUT, 'cabin_skin.png'), os.path.join(OUT, 'cabin_skin.json')); cab.sheet_png = os.path.join(OUT, 'cabin_skin.png'); cab.R = R; return R

def dash(cab):
    hw = A['doorIn'][-1][1] - 18; cz = A['screenFootZ'] - A['dashTopZ']; K = POCKET; R = cab.R
    # ---- the pad and the face: ONE section swept across the car, read from the photographs: the broad pad rolls over a large soft radius
    #      into a face that leans toward the seats, a shadow gap over the glove box, the lower face bulging a little and tucking under
    def sect(y, pocket=False):
        cx = cowl_x(y) - A['dashX']; top = cz + 6 * (1 - (y / hw) ** 2)
        if pocket: return fillet([(cx, top), (-150, 9), (K['back'] - 30, 4, 20), (K['back'], -8, 6), (K['back'], K['foot'], 5), (14, K['foot'] - 8, 6), (26, -150, 14), (30, -230, 60), (6, -300, 40), (-120, -330)])
        return fillet([(cx, top), (-120, 9), (-12, 2, 52), (17, -70, 90), (24, -126, 6), (13, -134, 3), (25, -148, 5), (30, -230, 60), (6, -300, 40), (-120, -330)])
    yl = [y for y in (hw, 612, 500, 400, 300, 150, -100) if y > WY + K['half'] and y <= hw] + [WY + K['half']]; yr = [WY - K['half'], -500, -560, -612, -hw]
    if RACE['on']: yl = [y for y in yl if y not in (500, 150)]; yr = [y for y in yr if y != -560]
    bm = bmesh.new(); at = lambda y, pk=False: [D.at((x, y, z)) for x, z in sect(y, pk)]
    for ys in (yl, yr): grid(bm, [at(y) for y in ys])
    grid(bm, [at(WY + K['half'], True), at(WY - K['half'], True)])
    for y in (WY + K['half'], WY - K['half']):                                                  # the pocket's side walls: between the two sections, down to the pocket's foot
        bm.faces.new([bm.verts.new(C(D.at((x, y, z)))) for x, z in [q for q in sect(y)[1:] if q[1] >= K['foot'] - 9] + [q for q in reversed(sect(y, True)[1:]) if q[1] >= K['foot'] - 9]])
    cab.add(bm, 'dash', DASHC, 0.15, 'leather', toward=(0.5, 0, 0.6), sharp=40, group='dash')
    # ---- the hood: one piece from the stack's left shoulder over the vents, rising over the instruments, down to the driver's vent; its rear edge a round roll
    rows = []; ys = [h[0] for h in HOOD]; st = sorted(set(ys + ([(ys[i] + ys[i + 1]) / 2 for i in range(len(ys) - 1)] if not RACE['on'] else [])), reverse=True)
    def hood_at(y):
        for i in range(1, len(HOOD)):
            if y >= HOOD[i][0]: t = (y - HOOD[i - 1][0]) / (HOOD[i][0] - HOOD[i - 1][0]); t2 = t * t * (3 - 2 * t); return [HOOD[i - 1][k] + (HOOD[i][k] - HOOD[i - 1][k]) * (t2 if k < 3 else (0 if t < 0.5 else 1)) for k in (1, 2, 3)]
        return list(HOOD[-1][1:])
    for y in st:
        h, xr, back = hood_at(y); e = min(1.0, h / 16 + 0.05)
        rows.append([D.at((x, y, z)) for x, z in fillet([(-300, 5), (-200, 7 + h * 0.66, 220), (xr - 76, 9 + h, 90), (xr, h * 0.74, 18 * e), (xr - 5, h * 0.74 - 17, 7 * e), (back + 1, h * 0.74 - 22, 3), (back + 1, min(-2, h * 0.74 - 26))], deg=lod(15, 30) if e > 0.5 else 400)])
    n = max(len(r) for r in rows); rows = [r if len(r) == n else [r[round(i * (len(r) - 1) / (n - 1))] for i in range(n)] for r in rows]
    bm = bmesh.new(); grid(bm, rows); cab.add(bm, 'dashBinnacle', DASHC, 0.15, 'leather', toward=(0.3, 0, 1), sharp=44, group='dash')
    # ---- the instruments' panel tipped to the eyes: one dark face carrying the picture, the window's rounded surround, the five dials' places
    U = unit((-36, 0, 150)); N = unit((150, 0, 36))
    def panel(y, z, lift=0): return vadd(D.at((-36 + (z - K['foot']) * (-36 / 150), y, z)), vmul(tuple(N), lift))
    bm = bmesh.new(); pts = [panel(WY + K['half'] - 1, K['foot']), panel(WY - K['half'] + 1, K['foot']), panel(WY - K['half'] + 1, 20), panel(WY - 100, 44), panel(WY, 50), panel(WY + 100, 44), panel(WY + K['half'] - 1, 20)]
    bm.faces.new([bm.verts.new(C(p)) for p in pts]); cab.add(bm, 'gaugePanel', '#ffffff', 0.25, toward=tuple(N), group='dash', recalc=False, paint=[planar(R['cluster'], panel(WY, -31), (0, -1, 0), U)])
    win = rounded([(-188, -100, 26), (188, -100, 26), (188, 22, 40), (-188, 22, 40)], lod(3, 2)); wi = [(y * 0.955, -39 + (z + 39) * 0.9) for y, z in win]
    bm = bmesh.new(); pf = Frame(panel(WY, 0, 0), tuple(N), (0, 1, 0), tuple(U))
    loft(bm, [[pf.at((30, y * 1.03, z * 1.06 - 2)) for y, z in win], [pf.at((26, y, z)) for y, z in win], [pf.at((4, y, z)) for y, z in wi]], caps=False); cab.add(bm, 'gaugeCowl', PANEL, 0.2, toward=tuple(N), sharp=40, group='dash', recalc=False)
    cab.anchors['dials'] = [{'c': [round(v, 1) for v in panel(WY + dy, z, 2.5)], 'n': [round(v, 4) for v in N], 'up': [round(v, 4) for v in U], 'R': Rr} for dy, z, Rr in CLUSTER]
    # ---- pictures on low plates: the driver's vent in its pod, the mirrors' switches under it, the passenger's end vent; the pad's grilles lying on it
    def pic(c, w, h, reg, name, proud=5, nrm=(1, 0, 0.12)):
        fr = turned(c, 0, math.degrees(math.atan2(nrm[2], nrm[0]))); plate(cab, fr, rrect(-w / 2, w / 2, -h / 2, h / 2, 9, lod(2, 1)), name, '#ffffff', 0.2, proud=proud, back=-4, bevel=0, paint=[planar(reg, fr.at((proud, 0, 0)), (0, -1, 0), fr.z, fr.x, 0.5)], rest=reg)
    dv = WY - 266; pic(D.at((14, dv, -58)), 88, 84, R['dvent'], 'dashVent', 6); pic(D.at((26, dv + 14, -196)), 52, 64, R['switch'], 'dashSwitches', 4, (1, 0, 0))
    pic(D.at((14, hw - 60, -66)), 60, 116, R['pvent'], 'dashVent', 5)
    for sg in (-1, 1):
        y = sg * (hw - 120); x = cowl_x(y) - A['dashX'] + 96; pl = Frame(D.at((x, y, cz * 0.6 + 8)), unit((0.06, 0, 1)), (0, 1, 0), unit((-1, 0, 0.06))); bm = bmesh.new()
        bm.faces.new([bm.verts.new(C(pl.at((0, a, b)))) for a, b in rrect(-57, 57, -23, 23, 16, lod(2, 1))]); cab.add(bm, 'dashVent', '#ffffff', 0.1, toward=pl.x, group='dash', paint=[planar(R['defrost'], pl.o, (0, -1, 0), pl.z)], rest=R['defrost'])
    # the passenger's air bag lid drawn on the pad, the glove box's lid on the face
    cab.line([D.at((x, y, 10.5 - 0.03 * x)) for x, y in ((-70, 150), (-70, 520), (-110, 548), (-250, 548), (-272, 520), (-272, 150))], closed=True, part='dash')
    cab.line([D.at((27, SW + 30, -152)), D.at((27, hw - 40, -152)), D.at((30, hw - 40, -236)), D.at((30, SW + 30, -236))], closed=True, part='dash')

def stack(cab):
    # ---- the centre stack and the console as ONE surface swept down their middle line: a flat face carrying the picture between two round
    #      shoulders; the fascia narrows at its foot and curves into the console, which runs back past the lever to the box between the seats
    pts, U = stack_line(); R = cab.R; S = D
    T = [(0, 109, 123), (STACK['sz'](-292), 109, 123), (STACK['sz'](-334), 90, 104), (STACK['foot'], 90, 104), (STACK['sx'](1960), 92, 106), (STACK['len'], 96, 110)]
    U = U.refined([t[0] for t in T] + [STACK['sz'](-150), STACK['sx'](2100), STACK['sx'](2280)]); pts = [(q.x, q.y) for q in U.p]
    def widths(s):
        for i in range(1, len(T)):
            if s <= T[i][0]: t = (s - T[i - 1][0]) / max(1e-6, T[i][0] - T[i - 1][0]); t = t * t * (3 - 2 * t); return T[i - 1][1] + (T[i][1] - T[i - 1][1]) * t, T[i - 1][2] + (T[i][2] - T[i - 1][2]) * t
        return T[-1][1], T[-1][2]
    rows = []; low = []
    for k, (x, z) in enumerate(pts):
        w, W = widths(U.s[k]); nx, nz = U.at(k); nx, nz = (nx, nz) if nx + nz * 0.3 > 0 else (-nx, -nz); r = W - w
        half = [(W, -70), (W, -r), (W - r * 0.08, -r * 0.6), (W - r * 0.3, -r * 0.29), (W - r * 0.62, -r * 0.07), (w, 0)] if not RACE['on'] else [(W, -70), (W, -r), (W - r * 0.3, -r * 0.29), (w, 0)]
        sec = half + [(-a, h) for a, h in reversed(half)]; rows.append([S.at((x + nx * h, a, z + nz * h)) for a, h in sec]); low.append(U.s[k] >= STACK['foot'] - 1)
    m = len(rows[0]) // 2 - 1; bm = bmesh.new(); grid(bm, rows, mat=lambda k, i: (2 if low[k] and low[k + 1] else 1) if i == m else (3 if low[k] and low[k + 1] else 0))
    def unroll(p): q = (Vector(p) - Vector(S.o)); return (-q.y, STACK['len'] / 2 - U.along((q.x, q.z)))
    spec = lambda slot: {'region': R['stack'], 'fn': unroll, 'facing': None, 'slot': slot}
    cab.add(bm, 'dashStack', PANEL, 0.2, toward=(1, 0, 0.6), sharp=40, group='stack', slots=[('dashStackFace', '#ffffff', 0.25, 'plain'), ('tunnelTop', PLASTIC, 0.12, 'plain'), ('tunnel', PLASTIC, 0.12, 'plain')], paint=[spec(1), spec(2)])
    # the faces that glow at night, just proud of the picture: the three small gauges' panel, the climate's readout, the radio's display
    FN = unit((1, 0, 0.11)); FU = unit((-0.11, 0, 1))
    for nm, y, z, w, h in (('gaugeConsoleFace', 0, -157, 190, 54), ('dashClimate', -18, -208, 100, 18), ('dashRadio', -12, -272, 92, 22)):
        c = S.at((STACK['fx'](z) + 0.8, y, z)); bm = bmesh.new(); bm.faces.new([bm.verts.new(C(vadd(c, vadd(vmul((0, 1, 0), a), vmul(FU, b))))) for a, b in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))])
        cab.add(bm, nm, '#ffffff', 0.4, 'glow', toward=FN, group='stack', paint=[spec(None)])

def centre_console(cab):
    th = A['tunnelHalf']; fz = A['floorZ']
    # the tunnel's sides under the swept console (round shoulders), running back under the box between the seats
    def tun(x, top, hw2, sh=14): return [(x, sg * a, b) for sg, pp in ((-1, [(hw2, fz), (hw2, top - sh), (hw2 - sh * 0.3, top - sh * 0.3), (hw2 - sh, top)]), (1, [(hw2 - sh, top), (hw2 - sh * 0.3, top - sh * 0.3), (hw2, top - sh), (hw2, fz)])) for a, b in pp]
    bm = bmesh.new(); grid(bm, [tun(x, top, hw2) for x, top, hw2 in ((A['dashX'] - 200, 500, 108), (A['dashX'] + 60, 470, 106), (1905, 446, 108), (2160, 426, th + 2), (2440, 416, th + 2), (2850, 416, th - 8), (2950, 330, th - 20))])
    cab.add(bm, 'tunnel', PLASTIC, 0.12, toward=(0, 0, 1), sharp=40, group='console')
    # the lever's tall leather gaiter and its knob; the handbrake's lever beside it on the driver's side in its own gaiter
    sx, sy = 2020, 14; sz = A['dashTopZ'] + STACK['U'].point(STACK['sx'](sx))[1]
    pv, kn = gaiter(cab, Frame((sx, sy, sz)), (50, 44), (-22, 0, 152), (-30, 0, 200), knob_prof=None, col=LEATHER, knob_col='#151517')
    cab.anchors['lever'] = {'pivot': [sx, sy, sz - 40], 'knob': [round(v, 1) for v in kn]}
    hp = (2330, -64, 446); tip = (2118, -64, 548); ax = unit(vsub(tip, hp)); HF = Frame(hp, tuple(ax), (0, 1, 0), tuple(Vector(ax).cross(Vector((0, 1, 0))))); Ln = math.dist(hp, tip)
    bm = bmesh.new(); loft(bm, [[HF.at((a, y * w, z * h)) for y, z in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for a, w, h in ((-10, 30, 26), (40, 26, 24), (110, 19, 19), (126, 16, 16))]); cab.add(bm, 'handbrakeBoot', LEATHER, 0.2, 'leather', bone='handbrake', sharp=35, group='console')
    bm = bmesh.new(); lathe(bm, HF, [(120, 13.5), (Ln - 8, 14.5), (Ln, 12), (Ln + 6, 7), (Ln + 13, 6.5), (Ln + 13, 0)], lod(10, 7)); cab.add(bm, 'handbrakeLever', '#151517', 0.3, 'leather', bone='handbrake', sharp=50, group='console')
    cab.anchors['handbrake'] = {'pivot': list(hp), 'grip': [round(v, 1) for v in HF.at((Ln - 50, 0, 0))], 'max': 0.42}
    # the box between the seats: a padded lid crowned across and along
    bx0, bx1, lid, hw2 = 2440, 2850, 505, th - 4; bm = bmesh.new()
    def box_sec(x, z, k): return [(x, a * sg, b) for sg, pp in ((-1, fillet([(hw2 * k, 400), (hw2 * k, z - 3, 20), (0, z + 4)])), (1, list(reversed(fillet([(hw2 * k, 400), (hw2 * k, z - 3, 20), (0, z + 4)])))[1:])) for a, b in pp]
    grid(bm, [box_sec(x, z, k) for x, z, k in ((bx0, 426, 0.96), (bx0 + 12, lid - 24, 0.98), (bx0 + 44, lid, 1), (bx1 - 40, lid, 1), (bx1 - 8, lid - 22, 0.98), (bx1, 420, 0.96))])
    cab.add(bm, 'consoleBox', PLASTIC, 0.15, toward=(0, 0, 1), sharp=44, group='console')
    cab.line([(bx0 + 50, -th + 26, lid + 1.5), (bx1 - 46, -th + 26, lid + 1.5), (bx1 - 46, th - 26, lid + 1.5), (bx0 + 50, th - 26, lid + 1.5)], closed=True, part='consoleBox')

def wheel(cab):
    # the two photographs (0.8 px a mm at the wheel in the straight-on one): a thick leather rim 370 across; a broad pad round a
    # round boss, a deep horn spoke each side at the rim's middle (its dotted horn pad), two spokes down to the lower corners, an opening at the foot
    f = leaning(A['wheel'], -A['rake']); R = 167.5
    pad = rounded([(-76, 42, 22), (76, 42, 22), (102, 12, 18), (94, -50, 22), (58, -102, 28), (-58, -102, 28), (-94, -50, 22), (-102, 12, 18)], lod(3, 2))
    spokes = [((sg * 96, -2), (sg * 153, 2), 70, 54, 26, (-18, -4)) for sg in (-1, 1)] + [((sg * 68, -80), (sg * 104, -131), 50, 42, 22, (-20, -4)) for sg in (-1, 1)]
    btn = [(sg * 118, 0, 36, 32, '#222326') for sg in (-1, 1)]
    steering_wheel(cab, f, R, (17, 18.5), pad, spokes, LEATHER, buttons=btn, pad_depth=(-58, -12, 3), crown=14, keys=cab.R['horn'], rim_grip=[(0, 40, 0.05), (180, 40, 0.05)],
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
             [(0, 236, 36, 120, 140), (150, 252, 72, 128, 140), (400, 250, 68, 116, 140), (560, 236, 40, 96, 130), (650, 198, 12, 80, 100)], (700, 880, 118, 100), paint=cab.R['seatpad'])
    bench(cab, 2900, 3290, A['floorZ'] + 215, A['floorZ'], 610, 100, (3445, 905), CLOTH, heads=[], roll_k=1.2, mid_k=2.5, paint=cab.R['seatpad'])

def doors(cab):
    # the doors' trim (the catalogue's picture: a cloth panel let into the card, the inner handle in its dark bezel, the armrest with the
    # pull's hollow; the photograph: the window switches on the armrest, the bin low at the card's rear)
    az = A['hip'][2] + 170; d0, d1 = A['doorX']
    for sg, nm in ((1, 'doorCardL'), (-1, 'doorCardR')):
        door_trim(cab, nm, sg, d0 + 10, d1 - 10, door_face, A['sillZ'], A['beltZ'], PLASTIC,
                  [(x, az + r, 66 * k, 64) for x, r, k in ((d0 + 330, 0, 0.4), (d0 + 400, 0, 1), (d1 - 360, 10, 1), (d1 - 280, 16, 0.4))],
                  inserts=[(d0 + 300, d1 - 200, az + 60, A['beltZ'] - 70, '#3b3d44', 0.1, 'canvas', 3)], handle=(d0 + 560, az + 150, 150),
                  plates=[(d0 + 520, az, 130, 46, '#121214', 0.3, 'plain', 56)], pocket=(d1 - 420, d1 - 120, A['sillZ'] + 30, A['sillZ'] + 170), paint=cab.R['door'], strip=cab.R['dcloth'], pull=('#2a2b2e', 0.4, 'plain'))

def build():
    cab = Cabin('n33'); stack_line(); paint_sheet(cab)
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
            cam, ph, W, H = CAMS[k]; out = os.path.join(g, 'n33_%s.png' % k); render(cab, cam, out, min(W, 800), round(H * min(W, 800) / W), hide=OPT.get('hide'), only=OPT.get('only'), exposure=float(OPT.get('exp', 1.9)), world=1.1, sun=1.6); rows.append((os.path.join(REF, ph), out))
        sheet(rows, os.path.join(g, OPT.get('sheet', 'n33_sheet.png')))
