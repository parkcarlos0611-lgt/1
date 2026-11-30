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
R['face_features_mm'] = dict(feat, note='model lens / kidney surround outer outline vs measured.json outlines (photo-crosschecked ~10 mm), both through the photo camera onto the plate plane; hl = head lamp, kid = kidney, tlb / tll = tail lamp on the quarter / on the lid')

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
    if zero or bad: hyg[n] = {'zero_area': zero, 'winding_mismatch_edges': bad}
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
for im, s in zip(r2, ('FRONT  photo camera onto x 150. lamp %.1f/%.1f, kidney %.1f/%.1f mm (mean/p95)' % (ff['hl']['mean'], ff['hl']['p95'], ff['kid']['mean'], ff['kid']['p95']),
                      'REAR  onto x 4380. tail %.1f/%.1f, lid %.1f/%.1f' % (ff['tlb']['mean'], ff['tlb']['p95'], ff['tll']['mean'], ff['tll']['p95']),
                      'PLAN  half width: mean %.1f mm, worst %.1f mm at x %d' % (pl_['mean'], pl_['worst'], pl_['worst_at_x']))):
    d.text((x + 8, y + 8), s, fill=(20, 20, 20)); S.paste(im, (x, y + lab)); x += im.width + pad
tr = R['tris_race']; d.text((8, H - 50), 'race triangles: shell %d (chassis skin ~%d, chassis structure ~%d, bolt-on parts %d), wheels and interior counted apart.  close: %d' % (
    tr['total'], tr['body_skin_approx'], tr['body_structure_approx'], tr['total'] - tr['body'], R['tris_close']['total']), fill=(20, 20, 20))
S.save(os.path.join(OUT, 'plate_sheet.jpg'), quality=86); print('sheet', os.path.join(OUT, 'plate_sheet.jpg'))
