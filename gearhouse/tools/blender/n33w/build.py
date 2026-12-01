# The N33's body as a whole-car asset (docs/systems/117 §27, 139): built from scratch from the traced lines.
#   <venv>/bin/python tools/blender/n33w/build.py <stage 1|2|3> <out dir for pictures> [export]
# Stage 1: shell + panels (gaps, return flanges). Stage 2: door assemblies and the body's jambs, closed pillars and
# roof. Stage 3: glass with seals, the lamp and grille recesses. Each stage builds on the one before.
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import shape as SH
from carlib import body as CL, surface as SF
import numpy as np
from carlib.body import GridBody, Car, take, flange, set_mat, mat_layer, shrink, open_edges, join, solid, glass_and_seal

STAGE = int(sys.argv[1]) if len(sys.argv) > 1 else 1; PIC = sys.argv[2] if len(sys.argv) > 2 else '.'; EXPORT = 'export' in sys.argv
LOD = 'close' if 'close' in sys.argv else 'race'; SUB = 1 if LOD == 'close' else 0; K2 = 2 if SUB else 1          # race: the cage itself; close: a column put between every two (sections twice as fine, edge bands); the rows are the same (the arches already step 11 degrees: under 2 mm off their circles)
GAP, RET = 2.0, 12.0          # half a panel gap; a panel edge's return flange
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

# ------------------------------------------------------------------------------------------------ the surface
R, X, P = SH.grid(0); tag = SH.tag_of(R); I = lambda n: SH.row_index(R, n)
def finish(Pg, sym=False, flip=False, band=17.0, rows=False, split=50.0):
    """a cage grid as the LOD's grid with its shading normals: (points, normals, columns per cage column, rows per cage row)"""
    A = np.asarray(Pg, float)
    if SUB:
        A, _ = SF.refine_cols(A, sym, band=band)
        if rows: A = SF.refine_rows(A)
    return A, SF.grid_normals(A, sym, split, flip)
PF, _ = (SF.refine_cols(np.asarray(P, float), True) if SUB else (np.asarray(P, float), None)); tagF = (lambda i, j: tag(i, j // K2))
G = GridBody(); G.grid(PF, tagF, N=SF.grid_normals(PF, True))
iEND, iLEAD = I('end'), 0

# ---- the front bumper: its profile (inset from the outline's foremost face, height) carried round the plan outline
def bumper_front():
    st = [(SH.X_NOSE(y), y) for y in (0, 120, 240, 340, 430, 500, 558)] + [(x, SH.Y_OUT(x)) for x in (150, 200, 260, 330, 400, 452, 540, 610, SH.arch_x_at_z('F', SH.Z_SEAM_F(600), -1))]
    prof = [(65, 583, 1), (16, 550, 1), (0, 533, 0), (0, 455, 0), (20, 300, 0), (30, 262, 0), (34, 176, 0), (48, 154, 0), (110, 150, 0)]
    rows = []
    for k, (x, y) in enumerate(st):
        a, b = st[max(k - 1, 0)], st[min(k + 1, len(st) - 1)]; t = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized(); n = Vector((t.y, -t.x, 0)) if k else Vector((1, 0, 0))
        w = 1.0 - SH.sstep((x - 150) / 300) if k >= 7 else 1.0; row = []
        for d, z, shelf in prof:
            dd = d * (w if shelf else 1.0); zz = z if not shelf else SH.lerp(SH.Z_SEAM_F(max(x, 75)), z, w) if z < 583 else SH.Z_SEAM_F(max(x, 75)); px, py = x + n.x * dd, y + n.y * dd
            xl = SH.arch_x_at_z('F', zz, -1)
            if px > xl: px, py = xl, SH.Y_OUT(xl) - (dd if d > 100 else 0)
            row.append((round(px, 2), round(max(py, 0.0), 2), round(zz, 2)))
        rows.append(row)
    return rows
BF = bumper_front(); _A, _N = finish(BF, band=12.0); G.grid(_A, lambda i, j: 'bumperF', N=_N)
# ---- the rear bumper
TAILD = CL.Curve(CL.swap([(4646.0 - x, z) for x, z in SH.S('tail') if z >= 698]))      # the tail face's inset by height
def bumper_rear():
    st = [(SH.X_TAIL(y), y) for y in (0, 150, 300, 420, 520, 600, 660, 700)] + [(x, SH.Y_OUT(x)) for x in (4500, 4455, SH.X_UP, 4310, 4210, 4100, SH.arch_x_at_z('R', SH.Z_SEAM_R(4000), 1))]
    prof = [(63, 690, 1), (16, 649, 0), (0, 627, 0), (6, 561, 0), (14, 512, 0), (4, 500, 0), (14, 467, 0), (47, 440, 0), (63, 407, 0), (66, 363, 0), (54, 340, 0), (55, 291, 0), (120, 286, 0)]
    rows = []
    for k, (x, y) in enumerate(st):
        a, b = st[max(k - 1, 0)], st[min(k + 1, len(st) - 1)]; t = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized(); n = Vector((t.y, -t.x, 0)) if k else Vector((-1, 0, 0))
        if n.x > 0 and k < 8: n = -n
        if k >= 8: n = Vector((0, -1, 0))
        w = 1.0 - SH.sstep((4560 - x) / 100); zmax = SH.Z_UP if x >= SH.X_UP - 1 else SH.Z_SEAM_R(x); row = []
        for d, z, shelf in prof:
            dd = d * (w if (shelf or k >= 8) else 1.0) if d < 100 else d; zz = min(z, zmax); px, py = x + n.x * dd, y + n.y * dd
            if z > zmax: px, py = x, y
            xl = SH.arch_x_at_z('R', zz, 1)
            if px < xl: px, py = xl, SH.Y_OUT(xl) - (dd if d > 100 else 0)
            row.append((round(px, 2), round(max(py, 0.0), 2), round(zz, 2)))
        rows.append(row)
    return rows
BR = bumper_rear(); _A, _N = finish(BR, flip=True, band=12.0); G.grid(_A, lambda i, j: 'bumperR', flip=True, N=_N)
# ---- the tail's face: from the deck's trailing edge and the lamps' front line round to the centre line
def tail_face():
    E = PF[iEND]; cols = [3, 4, 6, 7, 8, 9]; zc_ = [986, 955, 915, 830, 760, 692]; F = [0, 0.28, 0.55, 0.8, 0.95, 1.0]; rows = []; U = [2.9]
    top = [(SH.X_END, f * E[3 * K2][1], SH.lerp(E[0][2], E[3 * K2][2], f ** 2)) for f in F]; top[-1] = tuple(E[3 * K2]); rows.append(top)
    for c in range(3 * K2, 9 * K2 + 1):
        xo, yo, zo = E[c]; u = c / K2; z0 = float(np.interp(u, cols, zc_)); row = []
        if rows and abs(rows[-1][-1][2] - zo) < 0.5 and c > 3 * K2: continue          # the door frame's column lies on the belt here
        for f in F:
            z = SH.lerp(z0, zo, f); y = f * yo; x = SH.X_TAIL(min(y, 700)) - TAILD(min(max(z, 698), 990)); x = SH.lerp(x, xo, max(0.0, (f - 0.55) / 0.45) ** 2)
            row.append((round(x, 2), round(y, 2), round(z, 2)))
        row[-1] = tuple(E[c]); rows.append(row); U.append(u)
    return rows, U
TF, TU = tail_face(); _A, _N = finish(TF, sym=True, flip=True, band=0.0, rows=False)
G.grid(_A, lambda i, j: 'bootRear' if (j < 2 * K2 or (TU[i] < 6 and j < 4 * K2) or i == 0) else 'tail', flip=True, N=_N)
# ---- the nose's face between the bonnet's lip (and the lamp's top line) and the bumper's top: lamps and grille
def nose_face():
    top = [p for k, p in enumerate(P[0]) if k not in (5, 6, 10, 11, 12, 13)]; bot = [r[0] for r in BF]
    def at(poly, y):
        for a, b in zip(poly, poly[1:]):
            if a[1] <= y <= b[1] + 1e-6 and b[1] > a[1]: t = (y - a[1]) / (b[1] - a[1]); return tuple(SH.lerp(a[i], b[i], t) for i in range(3))
        return poly[-1] if y >= poly[-1][1] else poly[0]
    ymax = min(top[-1][1], bot[-1][1]); ys = sorted({0.0, 110.0, 220.0, 330.0, 440.0, 550.0, 657.0, 698.0, 774.0, 815.0, ymax})
    return [[at(top, y) for y in ys if y <= ymax], [at(bot, y) for y in ys if y <= ymax]], ys
NF, NY = nose_face()
G.grid([list(r) for r in zip(*NF)], lambda i, j: 'grille' if NY[i + 1] <= 331 else 'lampF', flip=True)
bm = G.bm; bm.normal_update()
print('surface: faces by panel', {t: len(G.faces(t)) for t in G.tags()})

# ------------------------------------------------------------------------------------------------ panels
car = Car(); centre = lambda e: all(abs(v.co.y) < 0.6 for v in e.verts); not_centre = lambda e: not centre(e)
def _arch_d(v): return min(abs(math.hypot(v.co.x - SH.ARCH[a]['c'][0], v.co.z - SH.ARCH[a]['c'][1]) - SH.ARCH[a]['r']) + (0 if v.co.z > SH.ARCH[a]['c'][1] - 40 else 99) for a in ('F', 'R'))
def on_arch0(e): return all(_arch_d(v) < 4.0 for v in e.verts)          # an edge on an arch's circle: it gets the rolled lip (26 mm in)
def near_arch0(e): return on_arch0(e) or any(_arch_d(v) < 4.0 and v.co.y < SH.Y_OUT(v.co.x) - 20 for v in e.verts)
LINE_KIND = dict(fender='panel', bonnet='bonnet', boot='boot', bumperF='bumper', bumperR='bumper', door='door')
BODY = ['cowl', 'roof', 'pillarA', 'pillarB', 'pillarC', 'rail', 'quarter', 'sill', 'tail']
def panel(name, tags, group='', mirror='weld', mats=None, gap=GAP, ret=RET):
    b = take(G.faces(*tags), 'paint', G.bm); L = mat_layer(b)
    if mats:           # per-tag materials: copy by matching face centres
        cen = {}
        for t, m in mats.items():
            for f in G.faces(t): c = f.calc_center_median(); cen[(round(c.x), round(c.y), round(c.z))] = m
        for f in b.faces:
            c = f.calc_center_median(); m = cen.get((round(c.x), round(c.y), round(c.z)))
            if m: f[L] = m.encode()
    if gap: shrink(b, list(b.faces), gap, not_centre)
    if name in LINE_KIND: car.lines += [dict(kind=LINE_KIND[name], part=name, mirror=mirror, pts=q, closed=c) for q, c in CL.outline(b, not_centre)]
    if ret:
        if name in ('fender', 'body'): flange(b, 26.0, 'paint', lambda e: not_centre(e) and on_arch0(e), direction=lambda v: Vector((0, -1, 0))); flange(b, ret, 'paint', lambda e: not_centre(e) and not near_arch0(e))
        else: flange(b, ret, 'paint', not_centre)
    car.add(name, b, group, mirror); return b
panel('body', BODY, mats={'cowl': 'trim_black', 'pillarB': 'trim_black'})
panel('fender', ['fender'], mirror='pair')
panel('bonnet', ['bonnet'], group='bonnet')
panel('boot', ['boot', 'bootRear'], group='boot')
panel('bumperF', ['bumperF'], gap=2.5); panel('bumperR', ['bumperR'], gap=2.5)
if STAGE == 1:
    panel('door', ['door', 'doorFrame'], group='door', mirror='pair', mats={'doorFrame': 'trim_black'})
    for nm, tg, mr in (('windscreen', 'windscreen', 'weld'), ('backlight', 'backlight', 'weld'), ('quarterGlass', 'quarterGlass', 'pair'), ('doorGlass', 'doorGlass', 'pair')):
        car.add(nm, take(G.faces(tg), 'glass', G.bm), 'door' if nm == 'doorGlass' else '', mr)
    car.add('nose', take(G.faces('grille', 'lampF'), 'lamp_house'))

# hinge axes (docs/systems/127 §6's form: two points of the axis, the open angle; the car's numbers, the left side's)
E6 = P[I('screenFoot')][6]; E11 = P[I('screenFoot')][11]
car.hinges = [
  dict(id='HINGE_door_L', group='door_L', kind='door', a=[1540.0, round(E6[1] - 45, 1), 360.0], b=[1556.0, round(E6[1] - 75, 1), 800.0], open=62, shut=0),
  dict(id='HINGE_door_R', group='door_R', kind='door', a=[1540.0, -round(E6[1] - 45, 1), 360.0], b=[1556.0, -round(E6[1] - 75, 1), 800.0], open=-62, shut=0),
  dict(id='HINGE_bonnet', group='bonnet', kind='bonnet', a=[1320.0, -500.0, 935.0], b=[1320.0, 500.0, 935.0], open=52, shut=0),
  dict(id='HINGE_boot', group='boot', kind='boot', a=[4075.0, -480.0, 1000.0], b=[4075.0, 480.0, 1000.0], open=-68, shut=0)]
car.meta = dict(stage=STAGE, arches={k: dict(centre=v['c'], r=v['r']) for k, v in SH.ARCH.items()}, wheelbase=2720, length=4675, width=1780, height=1360, derived=SH.DERIVED)
exec(open(os.path.join(HERE, 'stage23.py')).read()) if STAGE >= 2 else None
exec(open(os.path.join(HERE, 'face.py')).read()) if STAGE >= 5 else None
# ---- the drawn lines that are not panel edges: the character lines, as the finished grid's own columns
def column_line(c, i0, i1):
    q = [tuple(round(float(v), 1) for v in PF[i][c * K2]) for i in range(i0, i1 + 1) if tagF(min(i, len(PF) - 2), min(c * K2, len(PF[0]) - 2)) and np.linalg.norm(PF[i][c * K2] - PF[i][-1]) > 1]
    runs = [[]]
    for a in q:
        if runs[-1] and abs(a[0] - runs[-1][-1][0]) > 260: runs.append([])
        runs[-1].append(a)
    return [r for r in runs if len(r) > 2]
for nm, c, i0, i1 in (('waist', 8, 0, iEND), ('lower', 10, I('screenFoot'), I('archR0')), ('bonnetCrease', 2, 0, I('bonnetRear'))):
    car.lines += [dict(kind='crease', part=nm, mirror='pair', pts=q, closed=False) for q in column_line(c, i0, i1)]
# ---- the surface report (docs/systems/108 §4.2 on the finished grid; the arches against their circles)
rep = SF.fold_report(PF, tagF); arch_err = {}
for a in ('F', 'R'):
    (cx, cz), r = SH.ARCH[a]['c'], SH.ARCH[a]['r']; e = [PF[i][-1] for i in range(len(R)) if R[i][3] == a]; worst = 0.0
    for p, q in zip(e, e[1:]):
        worst = max(worst, abs(math.hypot(p[0] - cx, p[2] - cz) - r), abs(math.hypot((p[0] + q[0]) / 2 - cx, (p[2] + q[2]) / 2 - cz) - r))
    arch_err[a] = round(worst, 2)
json.dump(dict(note='the drawn lines, read off the finished surface\'s own edge loops (panel outlines before their flanges; character lines as grid columns); the left half, mirror: pair/weld', lines=car.lines), open('render/car/n33/pkg/lines_%s.json' % LOD, 'w'), separators=(',', ':'))
tot = {k: sum(d[k] for d in rep.values()) for k in ('flat', 'smooth', 'soft', 'mushy', 'crease', 'folds', 'flips')}
print('surface report', LOD, json.dumps(tot), 'arch edge off its circle (mm)', arch_err)
for k in sorted(rep): print('   %-13s' % k, json.dumps(rep[k]))
json.dump(dict(lod=LOD, grid=[len(PF), len(PF[0])], total=tot, panels=rep, arch_edge_off_circle_mm=arch_err, fits=[dict(n=n, rms=round(r, 2), max=round(m, 2)) for _, n, r, m in SH.FITS if m > 4]), open('render/car/n33/pkg/surface_%s.json' % LOD, 'w'), indent=1)

# ------------------------------------------------------------------------------------------------ pictures, export
# (the photographs' cameras were fitted, in tools/ref/n33_v4_gate.ts, in a frame whose y runs the other way: with them the car's left (+y: the exhaust's
#  side) shows on the wrong side. So the picture is taken through the camera mirrored in y and then turned left to right: the same view of the mirrored car)
CAMS = {'red': dict(persp=[-13600.0, -2.0, 450.0, 0.0, -0.0227, 0.0, 8.158], w=588, W=1176, H=786, flip=True), 'museum': dict(persp=[-2501.3, 3095.2, 1265.8, -0.6519, 0.1388, -0.0372, 7.3506], w=1280, W=1280, H=715, flip=True), 'rear_blue': dict(persp=[7169.6, -1722.1, 1165.0, 2.7038, 0.1357, -0.0043, 7.1870], w=900, W=900, H=600, flip=True)}
K = 0.5       # ortho pictures: pixels a millimetre
ORTHO = {'side': dict(ortho=((0, 1, 0), (2340, 0, 700), 5000), W=int(5000 * K), H=int(1500 * K)), 'plan': dict(ortho=((0, 0, -1), (2340, 0, 0), 5000), W=int(5000 * K), H=int(2000 * K)),
         'front': dict(ortho=((1, 0, 0), (0, 0, 700), 2000), W=int(2000 * K), H=int(1500 * K)), 'rear': dict(ortho=((-1, 0, 0), (0, 0, 700), 2000), W=int(2000 * K), H=int(1500 * K))}
objs = CL.build_objects(car); counts = CL.tri_counts(objs); print('triangles', sum(counts.values()), json.dumps(counts))
json.dump(dict(stage=STAGE, lod=LOD, total=sum(counts.values()), parts=counts), open(os.path.join(PIC, 'tris_s%d_%s.json' % (STAGE, LOD)), 'w'))
for a in sys.argv[3:]:           # view=<name>:<target x,y,z>:<azimuth deg>:<elevation deg>:<distance mm>[:<focal px at 1400 wide>]  a look-at close-up
    if a.startswith('view='):
        nm, tg, az, el, dist, *fo = a[5:].split(':'); tx, ty, tz = (float(v) for v in tg.split(',')); az, el, dist = math.radians(float(az)), math.radians(float(el)), float(dist)
        d = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), -math.sin(el)); CAMS[nm] = dict(persp=[tx - d[0] * dist, ty - d[1] * dist, tz - d[2] * dist, az, el, 0.0, math.log(float(fo[0]) if fo else 1500.0)], w=1400, W=1400, H=800); sys.argv.append(nm)
which = [a for a in sys.argv[3:] if a in CAMS or a in ORTHO or a == 'open']
for nm in which:
    if nm == 'open': continue
    c = CAMS.get(nm) or ORTHO[nm]; CL.render(os.path.join(PIC, 's%d_%s.png' % (STAGE, nm)), c, c['W'], c['H'], samples=10 if nm in ORTHO else 16)
    if nm in CAMS and 'ids' in sys.argv: CL.render_ids(os.path.join(PIC, 's%d_%s_id.png' % (STAGE, nm)), c, c['W'], c['H'])
    if c.get('flip'):
        from PIL import Image as _I
        for f_ in ('s%d_%s.png' % (STAGE, nm), 's%d_%s_id.png' % (STAGE, nm)):
            if os.path.exists(os.path.join(PIC, f_)) and (f_.endswith('_id.png') == False or 'ids' in sys.argv): _I.open(os.path.join(PIC, f_)).transpose(_I.FLIP_LEFT_RIGHT).save(os.path.join(PIC, f_))
if 'open' in which:
    objs = CL.build_objects(car, {'door_L': 62, 'door_R': -62, 'bonnet': 52, 'boot': -68})
    CL.render(os.path.join(PIC, 's%d_open.png' % STAGE), dict(persp=[-2600.0, 4600.0, 2500.0, -0.80, 0.33, 0.0, math.log(1500)], w=1400), 1400, 800, samples=24)
    CL.render(os.path.join(PIC, 's%d_open_rear.png' % STAGE), dict(persp=[6900.0, 3900.0, 2300.0, -2.42, 0.33, 0.0, math.log(1500)], w=1400), 1400, 800, samples=24)
    objs = CL.build_objects(car)
if EXPORT:
    d = CL.export(car, objs, 'render/car/n33/pkg/n33_body.json', 'render/car/n33/pkg/n33_body.png', 'n33'); print('export', len(d['tris']), 'triangles', os.path.getsize('render/car/n33/pkg/n33_body.json') // 1024, 'KB')
