# The E46 v3 block's plate gate (docs/systems/147 §10 G2, G5, G9): the model at the REAL proportions over the four plates
# (feature lines drawn through each plate's camera: e46_block_sheet's projector), and the numbers:
#  - plan plate (a line drawing): the half width per 100 mm station against the drawing's outermost line, both sides
#    (the mirrors' zone left out): mean / worst mm
#  - side plate (a photograph, the car yellow): the top silhouette per 50 mm station between the arches (x 1100..3300,
#    the roof and glass) against the photograph's yellow-and-glass mask: mean / worst mm
#  - front and rear plates: the lamps', kidneys' and tail lamps' outlines of the model projected through the photograph's
#    fitted camera against the same outlines in measured.json (photo-crosschecked within ~10 mm) projected the same way:
#    mean / p95 mm on the plate (the plate's own pixels are not segmented: its lamps are clear glass on paint)
#  - hygiene: faces whose normal disagrees with their neighbours' winding (flipped), zero-area faces, per part
#  - triangles per part (race / close), the shell split into the chassis's skin, its structure and the bolt-on parts
#   python tools/blender/cars/e46v3_gate.py [out_dir]        -> block_sheet.jpg, gate.json
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw
import e46v3_block as M
import e46_block_sheet as SH
ROOT = M.ROOT; PD = os.path.join(ROOT, 'docs', 'reference', 'e46', 'plates'); MJ = json.load(open(os.path.join(ROOT, 'docs', 'reference', 'e46', 'measured.json')))
OUT = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith('.py') else os.path.join(ROOT, 'docs', 'reference', 'e46v3'); os.makedirs(OUT, exist_ok=True)
parts = M.build(); objs = M.objects(parts)
V, T, E = SH.car_mesh(objs); R = {}
Vn = np.array(V)

# the model's silhouettes rasterised like the plates (plan: 5 mm/px over x, y; side: 4 mm/px over x, z)
def raster(W, H, f):
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for t in T: d.polygon([f(V[i]) for i in t], fill=255)
    return np.asarray(m) > 0
skip_mirror = lambda: None
# ---- plan: half widths (the mirrors' zone x 1550..1800 left out)
plan = np.asarray(Image.open(os.path.join(PD, 'plan.png')).convert('L')) < 110
mp = raster(1000, 440, lambda p: ((p[0] + 200) / 5.0, (p[1] + 1100) / 5.0))
res = []
for x in range(150, 4400, 100):
    if 1550 <= x <= 1800: continue
    c = int(round((x + 200) / 5.0)); rows = np.nonzero(plan[40:430, c])[0] + 40; mr_ = np.nonzero(mp[:, c])[0]
    if len(rows) < 2 or len(mr_) < 2: continue
    res.append((x, (mr_[-1] - rows[-1]) * 5.0, (rows[0] - mr_[0]) * 5.0))
d = np.array([[a, b] for _, a, b in res]); R['plan_halfwidth_mm'] = {'mean': round(float(np.abs(d).mean()), 1), 'worst': round(float(np.abs(d).max()), 1),
    'worst_at_x': int(res[int(np.abs(d).max(axis=1).argmax())][0]), 'per_x': [[x, a, b] for x, a, b in res], 'note': 'model minus drawing (+ = model wider), left and right outermost lines at 5 mm/px; mirrors excluded'}

# ---- side: the top silhouette between the arches (the photograph's car: the yellow region joined to the door)
from scipy import ndimage
im = np.asarray(Image.open(os.path.join(PD, 'side.png')).convert('RGB')).astype(int); r_, g_, b_ = im[..., 0], im[..., 1], im[..., 2]
yellow = (r_ > 140) & (g_ > 100) & (b_ < 120) & (r_ - b_ > 80)
lab_, _ = ndimage.label(ndimage.binary_closing(yellow, iterations=1)); car = lab_ == lab_[int((1600 - 600) / 4), int((2000 + 200) / 4)]
ms = raster(1250, 425, lambda p: ((p[0] + 200) / 4.0, (1600 - p[2]) / 4.0))
res = []
for x in range(2200, 3301, 50):
    c = int(round((x + 200) / 4.0)); a = np.nonzero(car[:, c])[0]; b = np.nonzero(ms[:, c])[0]
    if not len(a) or not len(b): continue
    res.append((x, float((a[0] - b[0]) * 4.0)))
d = np.array([b for _, b in res]); R['side_top_mm'] = {'mean': round(float(np.abs(d).mean()), 1), 'worst': round(float(np.abs(d).max()), 1), 'worst_at_x': int(res[int(np.abs(d).argmax())][0]),
    'per_x': res, 'note': 'model minus photograph (+ = model higher), the roof x 2200..3300 at 50 mm (ahead of it the photo top is the near edge of the bonnet or the A-pillar, not comparable); plates.json: this photograph roof reads 1344 against the measured 1379, 4 mm/px; the photographed car is lowered ~10-30 mm and seen from a little below the roof'}

# ---- front and rear: feature outlines through the photographs' cameras
def persp(C, X):
    def f(p): t = (X - C[0]) / (p[0] - C[0]); return np.array((C[1] + (p[1] - C[1]) * t, C[2] + (p[2] - C[2]) * t))
    return f
fp = persp((-7541, 19, 835), 150.0); rp = persp((15563, 0, 400), 4380.0)
def poly_dist(A, B):
    """each point of A (resampled every 4 mm) to the closed polyline B: distances"""
    def res_(L):
        out = []
        for a, b in zip(L, L[1:] + L[:1]):
            n = max(1, int(np.linalg.norm(b - a) / 4)); out += [a + (b - a) * k / n for k in range(n)]
        return np.array(out)
    A, B2 = res_(A), res_(B); return np.array([np.min(np.linalg.norm(B2 - a, axis=1)) for a in A])
def model_loop(part, kind):
    """a part's outer loop on the plate: its lens's (or surround's) open boundary, from the part's own built outline numbers"""
    if kind == 'hl': return [np.array(fp(q)) for q in M.K.inset(M.HL_OUT, 1.5)]
    if kind == 'kid': return [np.array(fp(q)) for q in M.K.inset(M.KIDNEY, 1.5)]
    if kind == 'tlb': return [np.array(rp(M.tp(y, z))) for y, z in M.TL_BODY]
    if kind == 'tll': return [np.array(rp(M.tp(y, z))) for y, z in M.TL_LID]
FF = MJ['front_face']; RF = MJ['rear_face']
ref = {'hl': [fp(q) for q in FF['headlamp_main_lens_L']] , 'kid': [fp(q) for q in FF['kidney_outer_L']], 'tlb': [rp(q) for q in RF['tail_lamp_body_part_L']], 'tll': [rp(q) for q in RF['tail_lamp_lid_part_L']]}
# the measured head lamp outline is the main lens only; the corner lamp's lens closes it at the outer end
ref['hl'] = [fp(q) for q in FF['headlamp_main_lens_L'][:2]] + [fp(q) for q in FF['corner_indicator_lens_L']] + [fp(q) for q in FF['headlamp_main_lens_L'][2:]]
# the built lens/case loops are made from these photo-corrected outlines: read them off the exported meshes instead (what the game draws)
def mesh_loop(names, mat, proj):
    pts = []
    for n in names:
        ob = objs[n]; me = ob.data
        for pg in me.polygons:
            if me.materials[pg.material_index].name.split('.')[0] != mat: continue
            pts += [proj((me.vertices[i].co.x, -me.vertices[i].co.y, me.vertices[i].co.z)) for i in pg.vertices]
    return np.array(pts)
feat = {}
for k, names, mat, proj in (('hl', ['headlamp_L'], 'lens', fp), ('kid', ['grille'], 'painted', fp), ('tlb', ['taillamp_L'], 'lens', rp), ('tll', ['taillampLid_L'], 'lens', rp)):
    P = mesh_loop(names, mat, proj)
    if k == 'kid': P = P[P[:, 0] > 0]
    B = [np.array(q) for q in ref[k]]
    # the model's outline points: those of its lens/surround farthest from the loop's middle in each 10-degree sector
    c = np.mean(B, axis=0); ang = np.degrees(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])); out = []
    for a0 in range(-180, 180, 10):
        s = P[(ang >= a0) & (ang < a0 + 10)]
        if len(s): out.append(s[np.argmax(np.linalg.norm(s - c, axis=1))])
    dd = poly_dist(B, out) if len(out) > 2 else np.array([0.0])          # each measured outline point to the model's outline (its sector extremes in angle order)
    feat[k] = {'mean': round(float(dd.mean()), 1), 'p95': round(float(np.percentile(dd, 95)), 1)}
# the lamps against the photographs themselves (e46v3_photo.py: the lamp's pixels on the plate vs the model's outline through the
# same camera, both ways); the measured.json outlines the same way for reference. The sector-extreme numbers above for the
# lamps are kept only for comparison with the block report: they counted the head lamp's main/corner split line and the
# lens's inner points as outline (an error of the measure, not of the lamp)
import e46v3_photo as PH
R['face_lamps_vs_photo_mm'] = {'headlamp': PH.compare('hl', [M.HL_OUT]), 'taillamps': PH.compare('tl', [[M.tp(y, z) for y, z in M.TL_BODY], [M.tp(y, z) for y, z in M.TL_LID]]),
    'measured_json_headlamp': PH.compare('hl', [FF['headlamp_main_lens_L'], FF['corner_indicator_lens_L']]), 'measured_json_taillamps': PH.compare('tl', [RF['tail_lamp_body_part_L'], RF['tail_lamp_lid_part_L']]),
    'rear_plate_height_offset_mm': round(PH.DZ_REAR, 1),
    'note': 'G2 lamps: mean / p95 mm on the plate; both = photo outline to model and model to photo together. The rear plate is registered on the boot lid lower shut gap (a body line): its camera height is weakly determined (plates.json) and it reads the whole tail this much low'}
OUTD = os.environ.get('G2_SHEETS')
if OUTD: PH.sheet('hl', [M.HL_OUT], os.path.join(OUTD, 'g2_hl.png')); PH.sheet('tl', [[M.tp(y, z) for y, z in M.TL_BODY], [M.tp(y, z) for y, z in M.TL_LID]], os.path.join(OUTD, 'g2_tl.png'))
R['face_features_mm'] = dict(feat, note='model lens / kidney surround outer outline vs measured.json outlines (photo-crosschecked ~10 mm), both through the photo camera onto the plate plane; hl = head lamp, kid = kidney, tlb / tll = tail lamp on the quarter / on the lid')

# ---- G4: band-tone islands (the game's three-tone band shading: tone steps at k = max(n.z, 0.4 n.sun) 0.3 and 0.62,
# render/live/renderer.ts bandLight), per exterior part and three suns: a closed region of one tone under 25 cm2 inside
# one other region (a patch). Every paint face of every part, the exported corner normals (what the game shades with)
SUNS = {'sun_left': (-0.35, 0.5, 0.8), 'sun_right': (-0.35, -0.5, 0.8), 'sun_front': (-0.8, 0.0, 0.6)}
def islands(P, N, I, amin=2500.0):
    k = np.round(P / 0.05).astype(np.int64); _, w = np.unique(k, axis=0, return_inverse=True); w = w.ravel(); T_ = w[I]
    area = np.linalg.norm(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), axis=1) / 2; Nt = N[I].mean(1); Nt /= np.maximum(np.linalg.norm(Nt, axis=1, keepdims=True), 1e-9)
    E_ = {}
    for f, t in enumerate(T_):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E_.setdefault((min(a, b), max(a, b)), []).append(f)
    out = {}
    for key, sun in SUNS.items():
        s_ = np.array(sun) / np.linalg.norm(sun); tn = np.digitize(np.maximum(Nt[:, 2], 0.4 * (Nt @ s_)), [0.3, 0.62]); par = list(range(len(T_)))
        def find(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for fs in E_.values():
            for a, b in zip(fs, fs[1:]):
                if tn[a] == tn[b]: par[find(a)] = find(b)
        roots = [find(i) for i in range(len(T_))]; A = {}; nb = {}; op = set(); Cn = {}; ctr = P[I].mean(1)
        for r, a, c in zip(roots, area, ctr): A[r] = A.get(r, 0) + a; Cn[r] = Cn.get(r, 0) + a * c
        for fs in E_.values():
            if len(fs) == 1: op.add(roots[fs[0]]); continue
            for a in fs:
                for b in fs:
                    if roots[a] != roots[b]: nb.setdefault(roots[a], set()).add(roots[b])
        out[key] = [[round(A[r] / 100.0, 1)] + [int(v) for v in Cn[r] / A[r]] for r in A if A[r] < amin and r not in op and len(nb.get(r, ())) == 1]          # [cm2, x, y, z]
    return out
def tone_islands(objs):
    res = {}
    for n in M.SKIN:
        me = objs[n].data; me.calc_loop_triangles(); cn = me.corner_normals; mats = [m.name for m in me.materials]; P = []; N = []
        for t in me.loop_triangles:
            if mats[t.material_index] != 'paint': continue
            for l in t.loops: c = me.vertices[me.loops[l].vertex_index].co; P.append((c.x, -c.y, c.z)); v = cn[l].vector; N.append((v.x, -v.y, v.z))
        r = islands(np.array(P), np.array(N), np.arange(len(P)).reshape(-1, 3)); res[n] = {k: len(v) for k, v in r.items()}
        if any(r.values()): res[n]['areas_cm2'] = {k: v for k, v in r.items() if v}
    return res
def gap_continuity(objs):
    """one continuous surface across the panel gaps: every paint corner of a skin part against the nearest paint corner of
    another skin part within 9 mm (across a 4-5 mm gap): the angle between their shading normals, and how often the band
    tone differs between them (three suns). The flanges (turned in) are left out: only corners whose face looks the
    same way as the other side's face (within 12 degrees: the same side of any crease) count"""
    from scipy.spatial import cKDTree
    pts = []; nrm = []; fn = []; own = []
    for pi, n in enumerate(M.SKIN):
        me = objs[n].data; cn = me.corner_normals; mats = [m.name for m in me.materials]
        for pg in me.polygons:
            if mats[pg.material_index] != 'paint': continue
            for l in pg.loop_indices:
                c = me.vertices[me.loops[l].vertex_index].co; v = cn[l].vector; pts.append((c.x, -c.y, c.z)); nrm.append((v.x, -v.y, v.z)); fn.append((pg.normal.x, -pg.normal.y, pg.normal.z)); own.append(pi)
    P_ = np.array(pts); N_ = np.array(nrm); F_ = np.array(fn); O_ = np.array(own); tr = cKDTree(P_); ang = []; jump = 0; pairs = {}
    S_ = [np.array(v) / np.linalg.norm(v) for v in SUNS.values()]
    tone = lambda n_: [int(np.digitize(max(n_[2], 0.4 * float(n_ @ s_)), [0.3, 0.62])) for s_ in S_]
    for i, j in tr.query_pairs(9.0):
        if O_[i] == O_[j] or F_[i] @ F_[j] < math.cos(math.radians(12)): continue
        a = math.degrees(math.acos(max(-1.0, min(1.0, float(N_[i] @ N_[j]))))); ang.append(a); k = (M.SKIN[min(O_[i], O_[j])], M.SKIN[max(O_[i], O_[j])]); pairs.setdefault(k, []).append(a)
        if os.environ.get('GAPDBG') and a > 8: print('GAP', k, P_[i].round(), N_[i].round(2), N_[j].round(2), round(a, 1))
        if tone(N_[i]) != tone(N_[j]): jump += 1
    ang = np.array(ang)
    return {'corner_pairs': len(ang), 'angle_deg_mean': round(float(ang.mean()), 2), 'angle_deg_p95': round(float(np.percentile(ang, 95)), 2), 'angle_deg_max': round(float(ang.max()), 1),
            'tone_differs_pairs': jump, 'per_pair_p95': {'%s|%s' % k: round(float(np.percentile(v, 95)), 1) for k, v in sorted(pairs.items()) if len(v) > 4}}
R['gap_continuity'] = gap_continuity(objs)
R['tone_islands_G4'] = tone_islands(objs); R['tone_islands_G4']['total'] = sum(v[k] for v in R['tone_islands_G4'].values() for k in SUNS)
if os.environ.get('G4_ONLY'): json.dump({**R['tone_islands_G4'], 'gap': R['gap_continuity']}, open(os.path.join(OUT, 'g4.json'), 'w'), indent=1); sys.exit(0)

# ---- hygiene
hyg = {}
for n, ob in objs.items():
    me = ob.data; zero = sum(1 for p in me.polygons if p.area < 1e-3); bad = 0
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a, b = e.link_faces; va = [v for v in a.verts]; i = va.index(e.verts[0]); j = va.index(e.verts[1])
            fwd_a = (j - i) % len(va) == 1; vb = [v for v in b.verts]; i2 = vb.index(e.verts[0]); j2 = vb.index(e.verts[1]); fwd_b = (j2 - i2) % len(vb) == 1
            if fwd_a == fwd_b: bad += 1
    bm.free()
    me.calc_loop_triangles(); thin = 0; mats_ = [m.name for m in me.materials]
    for t in me.loop_triangles:
        if mats_[t.material_index] != 'paint': continue
        P3 = [me.vertices[i].co for i in t.vertices]
        if min(math.degrees((P3[(k + 1) % 3] - P3[k]).angle(P3[(k + 2) % 3] - P3[k], 0)) for k in range(3)) < 5: thin += 1
    if zero or bad or thin: hyg[n] = {'zero_area': zero, 'winding_mismatch_edges': bad, 'paint_slivers_under_5deg': thin}
R['hygiene'] = hyg or 'clean'

# ---- triangles
tri = M.K.tri_counts(objs)
struct = M.chassis()[1]; sb = struct.bm.copy(); import bmesh; bmesh.ops.triangulate(sb, faces=sb.faces); n_struct = len(sb.faces) * 2; sb.free()
R['tris_race'] = dict(tri, total=sum(tri.values()), body_structure_approx=n_struct, body_skin_approx=tri['body'] - n_struct)
cl = M.K.tri_counts(M.objects(M.build(True), 'close')); R['tris_close'] = dict(cl, total=sum(cl.values()))
json.dump(R, open(os.path.join(OUT, 'gate.json'), 'w'), indent=1)
print(json.dumps(R, indent=1))

# ---- the sheet: the model's lines over the four plates (real proportions)
objs = M.objects(M.build()); V, T, E = SH.car_mesh(objs); P_ = lambda n: Image.open(os.path.join(PD, n))
front = SH.draw(P_('front.png'), 2.0, V, T, E, lambda p: (-7541, 19, 835), lambda p: ((fp(p)[0] + 1100) / 2.0, (1500 - fp(p)[1]) / 2.0), 2, 2)
rear = SH.draw(P_('rear.png'), 4.0, V, T, E, lambda p: (15563, 0, 400), lambda p: ((1100 - rp(p)[0]) / 4.0, (1500 - rp(p)[1]) / 4.0), 4, 2)
side = SH.draw(P_('side.png'), 4.0, V, T, E, lambda p: (p[0], 6000, p[2]), lambda p: ((p[0] + 200) / 4.0, (1600 - p[2]) / 4.0), 2, 2)
plan_ = SH.draw(P_('plan.png'), 5.0, V, T, E, lambda p: (p[0], p[1], 6000), lambda p: ((p[0] + 200) / 5.0, (p[1] + 1100) / 5.0), 2, 2)
W = 2500; pad = 12; lab = 34; fit = lambda im, w: im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
r1 = [fit(side, W)]; r2 = [fit(front, 1100), fit(rear, 700), fit(plan_, W - 1100 - 700 - 2 * pad)]
H = lab + r1[0].height + pad + lab + max(i.height for i in r2) + pad + 60
S = Image.new('RGB', (W, H), (245, 245, 245)); d = ImageDraw.Draw(S)
pl_, sd_, ff = R['plan_halfwidth_mm'], R['side_top_mm'], R['face_features_mm']
d.text((8, 8), 'SIDE  model lines over side.png, real proportions (blue: creases/panel edges, red: outline, orange: lamp/grille/glass edges). Roof top silhouette x2200..3300: mean %.1f mm, worst %.1f mm at x %d' % (sd_['mean'], sd_['worst'], sd_['worst_at_x']), fill=(20, 20, 20))
S.paste(r1[0], (0, lab)); y = lab + r1[0].height + pad; x = 0
fl = R['face_lamps_vs_photo_mm']
for im, s in zip(r2, ('FRONT  photo camera onto x 150. head lamp vs photo %.1f/%.1f, kidney %.1f/%.1f mm (mean/p95)' % (fl['headlamp']['both']['mean'], fl['headlamp']['both']['p95'], ff['kid']['mean'], ff['kid']['p95']),
                      'REAR  onto x 4380. tail lamps vs photo %.1f/%.1f (plate +%.0f mm)' % (fl['taillamps']['both']['mean'], fl['taillamps']['both']['p95'], fl['rear_plate_height_offset_mm']),
                      'PLAN  half width: mean %.1f mm, worst %.1f mm at x %d' % (pl_['mean'], pl_['worst'], pl_['worst_at_x']))):
    d.text((x + 8, y + 8), s, fill=(20, 20, 20)); S.paste(im, (x, y + lab)); x += im.width + pad
tr = R['tris_race']; d.text((8, H - 50), 'race triangles: shell %d (chassis skin ~%d, chassis structure ~%d, bolt-on parts %d), wheels and interior counted apart.  close: %d' % (
    tr['total'], tr['body_skin_approx'], tr['body_structure_approx'], tr['total'] - tr['body'], R['tris_close']['total']), fill=(20, 20, 20))
# the lamps over the photographs at 6x / 10x (green: the photo's lamp outline read by colour, red: the model's)
import tempfile
td = tempfile.mkdtemp(); hl_ = Image.open(PH.sheet('hl', [M.HL_OUT], os.path.join(td, 'hl.png'))); tl_ = Image.open(PH.sheet('tl', [[M.tp(y, z) for y, z in M.TL_BODY], [M.tp(y, z) for y, z in M.TL_LID]], os.path.join(td, 'tl.png')))
hl_ = fit(hl_, 1400); tl_ = tl_.resize((round(tl_.width * hl_.height / tl_.height), hl_.height), Image.LANCZOS)
S2 = Image.new('RGB', (W, H + lab + hl_.height + 20), (245, 245, 245)); S2.paste(S, (0, 0)); d2 = ImageDraw.Draw(S2)
d2.text((8, H + 8), 'G2 LAMPS vs the photographs (green: lamp pixels by colour, red: model outline through the photo camera). head %.1f/%.1f mm, tail %.1f/%.1f mm (mean/p95, rear plate +%.0f mm on the boot lid gap)' % (
    fl['headlamp']['both']['mean'], fl['headlamp']['both']['p95'], fl['taillamps']['both']['mean'], fl['taillamps']['both']['p95'], fl['rear_plate_height_offset_mm']), fill=(20, 20, 20))
S2.paste(hl_, (0, H + lab)); S2.paste(tl_, (hl_.width + pad, H + lab))
S2.save(os.path.join(OUT, 'plate_sheet.jpg'), quality=86); print('sheet', os.path.join(OUT, 'plate_sheet.jpg'))
