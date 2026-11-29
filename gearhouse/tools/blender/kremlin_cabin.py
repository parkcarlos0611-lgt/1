# The large saloon's interior made in Blender (docs/systems/119 section 15), one part at a time, each against a
# photograph through a camera set where the photograph's stood. The layout's anchors are the first round's
# (render/car/s180/cabin.ts S180_CABIN: the dash's face, the wheel's centre and rake, the hip point), right-hand drive.
#   <venv>/bin/python tools/blender/kremlin_cabin.py <out dir> [race] [gate=<dir for pictures>] [items=dash,wheel,seats,doors]
# writes <out dir>/cabin.json (or cabin_race.json): parts with corner normals, the dials' places, the drawn seams.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from interior_lib import *
from cabin_paint import *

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

# ---- the cabin's picture (tools/blender/cabin_paint.py): the regions this cabin's parts take ---------------------------
def paint_sheet(cab):
    S = Sheet(1024, 1024); cab.sheet = S; R = {}
    # the finish band across the dash (a modulation: the trim's veneer or metal shows through), its vents painted in place
    hw = A['doorIn'][-1][1] - 18; b = R['band'] = S.region('band', 2 * hw + 16, 76, 0.62); wood(S, b, burr=1.2)
    a = lambda y: -y                                                                            # the eye's right is the car's right
    for y0, y1 in ((-150, -34), (34, 150)): slats(b, y0, -22, y1, 24, 4, rad=3, slat='#55585e')                 # the two middle vents either side of the clock
    b.rect(-30, -24, 30, 26, '#0a0a0c', 3)                                                      # the clock's and the hazard switch's surround (their faces are plates of their own)
    slats(b, a(hw - 30) , -18, a(hw - 154), 22, 4, rad=3, slat='#55585e'); slats(b, a(-(hw - 150)), -20, a(-(hw - 24)), 24, 4, rad=3, slat='#55585e')   # the passenger's end vent, the driver's
    for x in (a(hw - 166), a(-(hw - 162))): b.rect(x - 5, -12, x + 5, 16, '#141416', 2)          # their thumb wheels
    b.soften(0.7)
    c = R['clock'] = S.region('clock', 52, 44, 1.6); c.fill('#0a0a0c').rect(-22, 4, 22, 20, '#102a26', 2).rect(-9, 9, 9, 15, '#4fd0a8', 1).rect(-18, -18, 18, -3, '#b02a22', 2).poly([(-4, -13), (4, -13), (0, -6)], '#f0d8d0').soften(0.5)
    # the centre stack and the console unrolled down their middle line (a: to the eye's right, b: up the line)
    st = R['stack'] = S.region('stack', 2 * 184, STACK['len'], 1.12); st.fill('#131315'); sz = STACK['sz']; top = STACK['len'] / 2; B = lambda z: top - sz(z)
    st.rect(-94, B(-181), 94, B(-80), '#070708', 5).rect(-85, B(-176), 85, B(-84), '#0d3a35', 2)                       # the display in its frame
    st.disc(0, B(-128), 60, '#1d6a5c', 34).rect(-12, B(-138), 12, B(-116), '#9fd6c4', 5).soften(5)                         # a soft glow and a pale mark in its middle (no emblem)
    st.rect(-94, B(-181), 94, B(-80), None, 5, outline='#2c2d31', width=2.2); keys(st, -90, B(-200), 90, B(-184), 7, 1, '#303136')
    st.rect(-92, B(-222), 92, B(-204), '#0b0b0d', 2).rect(-22, B(-215), 22, B(-211), '#8a6a4a', 1)                       # the lid under the keys, a small bright bar where the name stood
    for sg in (-1, 1):
        x0, x1 = sorted((sg * 104, sg * 146)); st.rect(x0 - 3, B(-212), x1 + 3, B(-82), '#0a0a0c', 6).rect(x0 + 2, B(-100), x1 - 2, B(-85), '#16301c', 2).rect(x0 + 8, B(-95), x1 - 8, B(-90), '#8be06a', 1)   # a column of keys under a small green readout
        keys(st, x0, B(-120), x1, B(-103), 1, 1, '#303136'); keys(st, x0, B(-158), x1, B(-122), 2, 2, '#303136'); keys(st, x0, B(-190), x1, B(-160), 1, 2, '#303136')
        if sg > 0: st.disc((x0 + x1) / 2, B(-200), 10, '#3a3b40').disc((x0 + x1) / 2, B(-200), 6, '#1c1c1f')              # the volume's knob (the eye's right)
        else: keys(st, x0, B(-208), x1, B(-192), 1, 1, '#303136')
    # the finish panel sloping to the console, the tray's lid, the console's top (modulations: the part is the trim's finish)
    s0, s1, s2 = STACK['slope0'], STACK['slope1'], STACK['len']; wood_box(S, st, -96, top - s2, 96, top - s0 + 2)
    L = s1 - s0
    for t, w in ((0.24, 150), (0.56, 128)): st.rect(-w / 2 - 3, top - s0 - t * L - 8, w / 2 + 3, top - s0 - t * L + 8, '#8f959c', 2).rect(-w / 2, top - s0 - t * L - 5, w / 2, top - s0 - t * L + 5, '#050506', 1.5).rect(w / 2 - 18, top - s0 - t * L - 4, w / 2 - 4, top - s0 - t * L + 4, '#3a3b40', 1)
    for i in range(4): st.rect(-70 + i * 18, top - s0 - 0.74 * L - 3, -58 + i * 18, top - s0 - 0.74 * L + 3, '#9aa0a6', 1)
    st.rect(-78, top - s1 - 62, 78, top - s1 - 8, None, 5, outline='#06070a', width=2.2).rect(-30, top - s1 - 22, 30, top - s1 - 18, '#c0c4c8', 1)    # the tray's lid and its pull
    g = STACK['gate']; st.rect(26 - 50, top - g - 74, 26 + 50, top - g + 74, '#030304', 12)                               # the selector's well (its bright plate is a part of its own)
    st.rect(-104, top - g - 150, -8, top - g - 20, None, 5, outline='#06070a', width=2.0)                                  # a lid beside it
    for i in range(3): st.rect(-88 + i * 26, top - g - 190, -68 + i * 26, top - g - 172, '#0c0c0e', 2)                     # the seat heaters' switches behind it
    st.soften(0.55)
    gt = R['gate'] = S.region('gate', 96, 144, 1.5); gt.fill('#e6e8ea').rect(-44, -68, 44, 68, None, 9, outline='#9aa0a6', width=3)
    gt.line([(14, 46), (14, 26), (-4, 26), (-4, 4), (12, 4), (12, -20), (-8, -20), (-8, -46)], 9, '#050506').soften(0.5)
    # the instruments' panel: black, a pale blue ring's glow where each dial stands, a few soft tell-tales (the dials themselves are the game's)
    cl = R['cluster'] = S.region('cluster', 460, 200, 0.9); cl.fill('#060608')
    for dy, z, r in [(a, b + 48, c) for a, b, c in CLUSTER]: cl.disc(-dy, z, r + 5, '#1d2a3a').disc(-dy, z, r + 1.5, '#9fc4e6').disc(-dy, z, r - 1, '#08080a')
    for x, z, c in ((-58, 60, '#3fae4a'), (58, 60, '#3fae4a'), (-20, 52, '#c8a030'), (22, 52, '#b03a2a'), (150, 30, '#3fae4a'), (160, 6, '#c8a030')): cl.disc(x, z - 44, 4.5, c)
    cl.soften(1.2)
    # the wheel's keys, the pad's pressed line; the seats' and the cards' leather; the doors' cards
    k = R['wkeys'] = S.region('wkeys', 34, 44, 2.2); k.fill('#0d0d0f'); keys(k, -14, -19, 14, 19, 1, 3, '#26272b', mark='#a8acb2').soften(0.35)
    sp = R['seatpad'] = S.region('seatpad', 380, 520, 0.42); cloth(S, sp, pleats=5, seam=24, depth=0.2, weave=0.03)
    dv = R['defrost'] = S.region('defrost', 128, 46, 1.2); dv.fill('#18181b'); slats(dv, -58, -18, 58, 18, 7, vertical=True, ground='#040405', slat='#202124', rad=9, tab=False).soften(0.5)
    for nm, L in (('doorF', A['doorX'][1] - A['doorX'][0]), ('doorR', A['rearX'] + 10 - A['doorX'][1])):
        d = R[nm] = S.region(nm, L, A['beltZ'] - A['sillZ'], 0.36); door_picture(S, d, nm == 'doorF')
    S.pack(); S.save(os.path.join(OUT, 'cabin_skin.png'), os.path.join(OUT, 'cabin_skin.json')); cab.sheet_png = os.path.join(OUT, 'cabin_skin.png'); cab.R = R; return R
def wood_box(S, r, a0, b0, a1, b1):
    """a veneer's figure within a box of a region that holds other things"""
    t = Region(S, 'tmp', 0, 0, max(4, round((a1 - a0) * r.sx / r.k)), max(4, round((b1 - b0) * r.sy / r.k)), a1 - a0, b1 - b0); wood(S, t); r.im.paste(t.im.resize((round((a1 - a0) * r.sx), round((b1 - b0) * r.sy))), (round(r.X(a0)), round(r.Y(b1)))); r.d = ImageDraw.Draw(r.im)
def door_picture(S, d, front):
    """a door's card as a modulation of the trim's leather (a: toward the car's nose is the left on the car's left door; b: up from the sill):
    the finish strip under the glass, the handle's dark recess with its bright pull, a leather insert with its seam, the speaker's grille low at the front"""
    L, Hh = d.w, d.h; d.fill((255, 255, 255)); n = S.noise((d.im.height, d.im.width), 12 * d.k); d.shade(lambda Aa, Bb: 0.97 - 0.06 * (n - 0.5))
    zt = Hh / 2 - 50; x0 = -L / 2 + (150 if front else 50); x1 = L / 2 - 60
    d.rect(x0, zt - 19, x1, zt + 19, '#5a6068', 6); d.rect(x0 + 3, zt - 16, x1 - 3, zt + 16, '#8e959d', 5)                 # the finish strip: paler here, the veneer's own figure is its part's (a plate on the card)
    d.rect(x0 + 10, -Hh / 2 + 150, x1 - 40, zt - 120, None, 30, outline='#9a9a9a', width=3)                                # the insert's seam
    hx = -L / 2 + (350 if front else 130); d.rect(hx - 62, zt - 106, hx + 62, zt - 54, '#101012', 8).rect(hx - 34, zt - 88, hx + 34, zt - 72, '#f4f6f8', 4)
    if front: d.disc(-L / 2 + 150, -Hh / 2 + 150, 62, '#6a6a6c').disc(-L / 2 + 150, -Hh / 2 + 150, 54, '#3c3c3e').disc(-L / 2 + 150, -Hh / 2 + 150, 20, '#555557')
    d.soften(1.4)

STACK = {}
def stack_line():
    """the centre stack's and the console's middle line in the dash's frame (x toward the seats, z up): from under the finish band down
    the fascia (leaning back a little to its top), round into the sloping finish panel, round again into the console's top"""
    sf = lambda z: 36 + (-z) * 0.05; cz = 560 - A['dashTopZ']; end = 2130 - 34 - A['dashX']
    ctl = [(8, -62), (30, -72), (sf(-80), -80, 5), (sf(-230), -230, 22), (150, -410, 60), (176, cz + 1, 40), (end, cz + 1)]
    pts = fillet(ctl, deg=lod(12, 24)); U = Unroll(pts); STACK.update(sf=sf, pts=pts, U=U, len=U.s[-1], sz=lambda z: U.along((sf(z), z)), slope0=U.along((sf(-230) + 9, -244)), slope1=U.along((140, -392)), gate=U.along((1915 - A['dashX'], cz)), cz=cz)
    return pts, U
CLUSTER = [(116, -76, 50), (0, -64, 62), (-108, -78, 42)]                                       # the rev counter at the left, the large speedometer, the fuel and the water (across from the wheel's line, up, radius)

def dash(cab):
    hw = A['doorIn'][-1][1] - 18; cz = A['screenFootZ'] - A['dashTopZ']; K = POCKET; R = cab.R
    # ---- the pad, the finish band and the lower face: ONE section swept across the car. The section is read from the photographs: the pad
    #      falls to the seats over a soft round edge, the finish band leans under it facing up and back, the lower face bulges and tucks under
    def sect(y, pocket=False):
        cx = cowl_x(y) - A['dashX']; top = cz + 7 * (1 - (y / hw) ** 2)
        if pocket: return fillet([(cx, top), (-150, 17), (K['back'] - 30, 10, 20), (K['back'], -6, 6), (K['back'], K['foot'], 5), (22, K['foot'] - 6, 6), (30, -168, 18), (36, -200, 60), (14, -300, 44), (-120, -338)])
        return fillet([(cx, top), (-130, 17), (-22, 12, 46), (12, -8, 7), (34, -74, 4), (27, -80, 3), (28, -108, 12), (36, -190, 80), (14, -300, 44), (-120, -338)])
    P = sect(0); band = [(-76 <= P[i][1] <= -7 and -76 <= P[i + 1][1] <= -7 and P[i][0] > 10) for i in range(len(P) - 1)]
    yl = [y for y in (hw, 700, 545, 340, 170, 0, -150) if y > WY + K['half']] + [WY + K['half']]; yr = [WY - K['half'], -hw]
    bm = bmesh.new(); at = lambda y, pk=False: [D.at((x, y, z)) for x, z in sect(y, pk)]
    for ys in (yl, yr): grid(bm, [at(y) for y in ys], mat=lambda k, i: 1 if band[i] else 0)
    grid(bm, [at(WY + K['half'], True), at(WY - K['half'], True)])
    for y, sg in ((WY + K['half'], 1), (WY - K['half'], -1)):                                    # the pocket's side walls
        f = bm.faces.new([bm.verts.new(C(p)) for p in at(y)[1:-1]]); f.material_index = 0
    bc = D.at((23, 0, -41)); bu = unit((-22, 0, 66)); bn = unit((66, 0, 22))
    cab.add(bm, 'dash', DASHC, 0.18, 'leather', toward=(0.5, 0, 0.6), sharp=40, group='dash', recalc=True, slots=[('dashBand', *FIN)],
            paint=[planar(R['band'], bc, (0, -1, 0), bu, bn, 0.5, slot=1)])
    # the clock and the hazard switch in the band's middle (faces of their own: they glow)
    cf = Frame(vadd(bc, vmul(bn, 0.8)), bn, (0, 1, 0), bu); bm = bmesh.new(); bm.faces.new([bm.verts.new(C(cf.at((0, y, z)))) for y, z in ((-26, -21), (26, -21), (26, 23), (-26, 23))])
    cab.add(bm, 'dashClimate', '#ffffff', 0.4, 'glow', toward=bn, group='dash', paint=[planar(R['clock'], cf.at((0, 0, 1)), (0, -1, 0), bu)])
    # ---- the brow over the instruments: the pad swelling up over the cluster, its rear edge a round roll bowed toward the driver
    def brow(t): return 60 * (1 - t * t) ** 0.8, 14 + 80 * (1 - t * t)
    bm = bmesh.new(); BW = 262; rows = []
    for t in lod((-1, -0.92, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 0.92, 1), (-1, -0.85, -0.5, 0, 0.5, 0.85, 1)):
        h, xr = brow(t); y = WY + t * BW; e = min(1.0, h / 14 + 0.02)
        rows.append([D.at((x, y, z)) for x, z in fillet([(-340, 12), (-230, 15 + h * 0.42, 260), (xr - 64, 15 + h * 1.0, 90), (xr, 6 + h * 0.86, 22 * e), (xr - 5, h - 12, 9 * e), (K['back'] - 2, h - 16, 3), (K['back'] - 2, min(0, h - 20))], deg=lod(15, 30) if e > 0.5 else 400)])
    n = max(len(r) for r in rows); rows = [r if len(r) == n else [r[round(i * (len(r) - 1) / (n - 1))] for i in range(n)] for r in rows]
    grid(bm, rows); cab.add(bm, 'dashBinnacle', DASHC, 0.18, 'leather', toward=(0.3, 0, 1), sharp=44, group='dash')
    # ---- the instruments' panel, tipped to the eyes: one dark face carrying the picture; the three dials' places on it
    U = unit((-36, 0, 150)); N = unit((150, 0, 36))
    def panel(y, z, lift=0): return vadd(D.at((-30 + (z - K['foot']) * (-36 / 150), y, z)), vmul(D.dir(tuple(N)), lift))
    bm = bmesh.new(); pts = [panel(WY + K['half'] - 1, K['foot']), panel(WY - K['half'] + 1, K['foot'])] + [panel(WY + t * BW * 0.84, brow(t)[0] - 16) for t in (-1, -0.7, -0.35, 0, 0.35, 0.7, 1)]
    bm.faces.new([bm.verts.new(C(p)) for p in pts]); cab.add(bm, 'gaugePanel', '#ffffff', 0.25, toward=tuple(N), group='dash', recalc=False, paint=[planar(R['cluster'], panel(WY, -48), (0, -1, 0), U)])
    dials = []
    for i, (dy, z, Rr) in enumerate(CLUSTER):
        c = panel(WY + dy, z, 2.5); dials.append({'c': [round(v, 1) for v in c], 'n': [round(v, 4) for v in N], 'up': [round(v, 4) for v in U], 'R': Rr})
    cab.anchors['dials'] = dials; cab.anchors['dashFrame'] = list(D.o)
    # the defroster's grilles in the pad's corners (pictures lying on the pad), the glove box's lid (a drawn seam)
    for sg in (-1, 1):
        y = sg * (hw - 110); x = cowl_x(y) - A['dashX'] + 110; pl = Frame(D.at((x, y, cz * 0.62 + 9)), unit((0.07, 0, 1)), (0, 1, 0), unit((-1, 0, 0.07))); bm = bmesh.new()
        bm.faces.new([bm.verts.new(C(pl.at((0, a, b)))) for a, b in rrect(-62, 62, -22, 22, 10, 1)]); cab.add(bm, 'dashVent', '#ffffff', 0.1, toward=pl.x, group='dash', paint=[planar(R['defrost'], pl.o, (0, -1, 0), pl.z)])
    cab.line([D.at((31, 250, -128)), D.at((36, hw - 60, -128)), D.at((27, hw - 60, -262)), D.at((27, 250, -262))], closed=True, part='dash')

def stack(cab):
    # ---- the centre stack and the console's front as ONE surface swept down their middle line: a flat face carrying the picture, and each
    #      side a leather pillar: a round pad that swells beside the display and narrows, curving, into the console's side (the photographs)
    pts, U = stack_line(); R = cab.R; S = Frame((A['dashX'], 0, A['dashTopZ']))
    T = [(0, 150, 152), (STACK['sz'](-84), 150, 156), (STACK['sz'](-104), 150, 176), (STACK['sz'](-150), 150, 182), (STACK['sz'](-196), 150, 180), (STACK['sz'](-214), 138, 176), (STACK['sz'](-226), 108, 166), (STACK['slope0'], 97, 156), (STACK['slope1'], 96, 134), (STACK['len'], 100, 132)]
    U = U.refined([t[0] for t in T] + [STACK['sz'](-127), STACK['sz'](-173), (STACK['slope0'] + STACK['slope1']) / 2]); pts = [(q.x, q.y) for q in U.p]
    def widths(s):
        """the face's half width and the whole's at `s` along the line"""
        for i in range(1, len(T)):
            if s <= T[i][0]: t = (s - T[i - 1][0]) / max(1e-6, T[i][0] - T[i - 1][0]); t = t * t * (3 - 2 * t); return T[i - 1][1] + (T[i][1] - T[i - 1][1]) * t, T[i - 1][2] + (T[i][2] - T[i - 1][2]) * t
        return T[-1][1], T[-1][2]
    rows = []; finish = []
    for k, (x, z) in enumerate(pts):
        w, W = widths(U.s[k]); nx, nz = U.at(k); nx, nz = (nx, nz) if nx * 1 + nz * 0.3 > 0 else (-nx, -nz); pw = W - w; e = min(1.0, max(0.0, (pw - 3) / 16))
        half = [(W, -70), (W, -22 * e - 4), (W - 3 - 3 * e, -6 * e - 1), (w + pw * 0.62, 6.5 * e), (w + pw * 0.3, 7 * e), (w + 2.5, 3.2 * e), (w, 0)]
        if RACE['on']: half = [half[0], half[1], half[3], half[5], half[6]]
        sec = half + [(-a, h) for a, h in reversed(half)]; rows.append([S.at((x + nx * h, a, z + nz * h)) for a, h in sec]); finish.append(U.s[k] >= STACK['slope0'] - 1)
    m = len(rows[0]) // 2 - 1; bm = bmesh.new(); grid(bm, rows, mat=lambda k, i: (2 if finish[k] and finish[k + 1] else 1) if i == m else 0)
    def unroll(p): q = (Vector(p) - Vector(S.o)); return (-q.y, STACK['len'] / 2 - U.along((q.x, q.z)))
    spec = lambda slot: {'region': R['stack'], 'fn': unroll, 'facing': None, 'slot': slot}
    cab.add(bm, 'dashStack', FRAMEC, 0.2, 'leather', toward=(1, 0, 0.6), sharp=40, group='stack', slots=[('dashStackFace', '#ffffff', 0.3, 'plain'), ('dashStackTrim', *FIN)], paint=[spec(1), spec(2)])
    # the display: a face of its own just proud of the picture (it glows at night)
    FN = unit((1, 0, 0.05)); FU = unit((-0.05, 0, 1)); c = S.at((STACK['sf'](-130) + 0.8, 0, -130)); bm = bmesh.new()
    bm.faces.new([bm.verts.new(C(vadd(c, vadd(vmul((0, 1, 0), a), vmul(FU, b))))) for a, b in ((-85, -46), (85, -46), (85, 46), (-85, 46))])
    cab.add(bm, 'dashRadio', '#ffffff', 0.55, 'glow', toward=FN, group='stack', paint=[spec(None)])

def centre_console(cab):
    GY = -26; th = 132; cz = 560; kx = 1915; bx0, bx1 = 2130, 2750; lid = A['hip'][2] + 135; fz = A['floorZ']; R = cab.R
    # the tunnel's sides under the swept console (round shoulders), running back under the box between the seats
    def tun(x, top, hw2, sh): return [(x, sg * a, b) for sg, pp in ((-1, [(hw2, fz), (hw2, top - sh), (hw2 - sh * 0.3, top - sh * 0.3), (hw2 - sh, top)]), (1, [(hw2 - sh, top), (hw2 - sh * 0.3, top - sh * 0.3), (hw2, top - sh), (hw2, fz)])) for a, b in pp]
    bm = bmesh.new(); grid(bm, [tun(x, top, hw2, 14) for x, top, hw2 in ((A['dashX'] - 200, 560, 150), (A['dashX'] + 150, 540, 136), (kx - 30, cz - 16, th + 2), (bx0 - 20, cz - 16, th + 2), (bx1 + 70, 400, th - 20), (bx1 + 220, 340, th - 40))])
    cab.add(bm, 'tunnel', FRAMEC, 0.12, 'leather', toward=(0, 0, 1), sharp=40, group='console')
    # the selector's bright gate plate (a picture), the stem and the leather grip with its bright collar
    G = Frame((kx, GY, cz + 2.2), (0, 0, 1), (0, 1, 0), (-1, 0, 0)); bm = bmesh.new(); bm.faces.new([bm.verts.new(C(G.at((0, y, z)))) for y, z in rrect(-46, 46, -70, 70, 10, lod(2, 1))])
    cab.add(bm, 'shifterGate', '#ffffff', 0.9, 'chrome', toward=(0, 0, 1), group='console', paint=[planar(R['gate'], G.o, (0, -1, 0), (-1, 0, 0))])
    foot = (kx - 44, GY + 14, cz + 2); tip = (kx - 64, GY + 14, cz + 102); ax = unit(vsub(tip, foot)); LF = Frame(foot, tuple(ax), (0, 1, 0), tuple(Vector(ax).cross(Vector((0, 1, 0))))); Ln = math.dist(foot, tip)
    bm = bmesh.new(); lathe(bm, LF, [(0, 6.5), (Ln - 22, 6.5)], lod(8, 6)); cab.add(bm, 'shifterLever', *CHROME, bone='lever', group='console')
    bm = bmesh.new(); lathe(bm, LF, [(Ln - 26, 11), (Ln - 22, 13), (Ln - 10, 19), (Ln + 18, 25), (Ln + 40, 22), (Ln + 50, 12), (Ln + 52, 0)], lod(12, 8)); cab.add(bm, 'shifterKnob', LEATHER, 0.3, 'leather', bone='lever', sharp=50, group='console')
    cab.anchors['lever'] = {'pivot': list(foot), 'knob': [round(v, 1) for v in vadd(tip, vmul(tuple(ax), 24))]}
    # the box between the seats: a padded leather lid crowned across and along, the rear passengers' vents drawn on its end
    bm = bmesh.new(); hw2 = th - 8
    def box_sec(x, z, k): return [(x, a * sg, b) for sg, pp in ((-1, fillet([(hw2 * k, cz - 60), (hw2 * k, z - 4, 22), (0, z + 5)])), (1, list(reversed(fillet([(hw2 * k, cz - 60), (hw2 * k, z - 4, 22), (0, z + 5)])))[1:])) for a, b in pp]
    grid(bm, [box_sec(x, z, k) for x, z, k in ((bx0, cz - 20, 0.96), (bx0 + 14, lid - 26, 0.98), (bx0 + 50, lid, 1), (bx1 - 40, lid, 1), (bx1 - 8, lid - 22, 0.98), (bx1, cz - 40, 0.96))])
    cab.add(bm, 'consoleBox', LEATHER, 0.2, 'leather', toward=(0, 0, 1), sharp=44, group='console')
    cab.line([(bx0 + 56, -th + 34, lid + 1.5), (bx1 - 46, -th + 34, lid + 1.5), (bx1 - 46, th - 34, lid + 1.5), (bx0 + 56, th - 34, lid + 1.5)], closed=True, part='consoleBox')
    vf = Frame((bx1 + 6, 0, cz + 30), unit((1, 0, 0.25)), (0, 1, 0), unit((-0.25, 0, 1))); bm = bmesh.new(); bm.faces.new([bm.verts.new(C(vf.at((0, a, b)))) for a, b in ((-98, -52), (98, -52), (98, 46), (-98, 46))])
    cab.add(bm, 'consoleVent', '#ffffff', 0.1, toward=vf.x, group='console', paint=[planar(R['defrost'], vf.o, (0, -1, 0), vf.z)])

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
    cab = Cabin('kremlin'); stack_line(); paint_sheet(cab)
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
            cam, ph, W, H = CAMS[k]; out = os.path.join(g, 'kremlin_%s.png' % k); render(cab, cam, out, W, H, hide=OPT.get('hide'), only=OPT.get('only'), exposure=float(OPT.get('exp', 2.6))); rows.append((os.path.join(REF, ph), out))
        sheet(rows, os.path.join(g, OPT.get('sheet', 'kremlin_sheet.png')))
