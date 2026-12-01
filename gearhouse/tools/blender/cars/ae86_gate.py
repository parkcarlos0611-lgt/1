# The AE86 gate (docs/systems/147 §10 G2, G5, G10 and §0-2 #1, #3): the model at the REAL proportions over the blueprint's
# four views, the face against the straight front photo (v2) and the blueprint's lamps, and the numbers.
#  - v2, the face on the photo: docs/reference/ae86/user/front_straight_white.jpg through a pinhole camera fitted to the
#    BODY's points only (the bonnet's lip, the roof's top, the tyres' contact, the wing's widest point at the lamps, the
#    mirrors; never the lamps), the head lamp glass (HL_GL) projected and compared both ways with the photo's lit glass
#    (mean / p95 mm at the face's scale); the overlay is the plate sheet's last tile
#  - plate sheet: every part's open (border) edges and material borders drawn over the blueprint's side, front, rear and
#    plan views (docs/reference/ae86/user/blueprint_levin_gtapex.jpg; each view on its own scales: 5.82 mm/px along,
#    the heights on the published 1335 / 1340: the drawing is ~4 % taller than long)
#  - the face first (§0-2 #1): the head lamp unit's outline (HL_OUT, its front-facing part) against the blueprint's lamp
#    (the light lens and the amber corner, the component under the lamp's middle, filled), both ways, mean / p95 mm;
#    the tail lamp's box against the blueprint's red, the same way. The blueprint is ~5.8 mm a pixel: about 3 mm is its floor
#  - hygiene (G5 + §0-2 #3): winding disagreements, zero-area faces; on the outer skin (paint faces within 2.5 mm of the
#    shading reference: the returns and jambs turn away inside the gaps) slivers (< 5 degrees) and faces under 150 mm²,
#    each listed with its place, per part
#  - triangles per part (race), the shell's total
#   python3.13 tools/blender/cars/ae86_gate.py [out_dir]        -> plate_sheet.jpg, gate.json
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import bpy, bmesh
from PIL import Image, ImageDraw
from scipy import ndimage
os.environ['AE86_NOREF'] = '1'
import ae86_block as M
ROOT = M.ROOT; BP = os.path.join(ROOT, 'docs', 'reference', 'ae86', 'user', 'blueprint_levin_gtapex.jpg')
OUT = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith('.py') else os.path.join(ROOT, 'docs', 'reference', 'ae86v2'); os.makedirs(OUT, exist_ok=True)
parts = M.build(); R = {}
SX = 4200 / 722.0; SZS = 1335 / 219.5; SY = 1630 / 283.0; SZF = 1340 / 225.0; SZR = 1335 / 219.0; SP = 4200 / 723.0
VIEWS = {'side': ((80, 95, 830, 345), lambda q: (89.5 + q[0] / SX, 330.5 - q[2] / SZS), lambda q: q[1] > 0),
         'front': ((890, 95, 1225, 335), lambda q: (1054.5 + q[1] / SY, 330.0 - q[2] / SZF), lambda q: q[0] < 1400),
         'rear': ((890, 515, 1225, 752), lambda q: (1054.5 - q[1] / SY, 748.0 - q[2] / SZR), lambda q: q[0] > 3700),
         'plan': ((80, 470, 830, 800), lambda q: (88.0 + q[0] / SP, 629.5 + q[1] / SP), lambda q: q[2] > 560)}
def edges_of(p):
    out = []
    for e in p.bm.edges:
        if len(e.link_faces) == 1 or (len(e.link_faces) == 2 and e.link_faces[0][p.L] != e.link_faces[1][p.L]):
            a, b = e.verts; A = (a.co.x, -a.co.y, a.co.z); B_ = (b.co.x, -b.co.y, b.co.z); out.append((A, B_))
            if p.mirror: out.append(((A[0], -A[1], A[2]), (B_[0], -B_[1], B_[2])))
    return out
EDG = []
for n, p in parts.items():
    if n.startswith('_') or n == 'engine': continue
    EDG += [(n, e) for e in edges_of(p)]
src = Image.open(BP).convert('RGB'); tiles = []; K = 3
for k, (box, f, keep) in VIEWS.items():
    im = src.crop(box).resize(((box[2] - box[0]) * K, (box[3] - box[1]) * K), Image.LANCZOS); im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), 0.4); d = ImageDraw.Draw(im)
    g = lambda q: ((f(q)[0] - box[0]) * K, (f(q)[1] - box[1]) * K)
    for n, (a, b) in EDG:
        if not (keep(a) and keep(b)): continue
        col = (220, 30, 30) if n.startswith(('headlamp', 'taillamp', 'grille')) else (20, 90, 220) if n.startswith(('bumper', 'bonnet', 'boot', 'door', 'fender', 'skirt', 'mirror')) else (20, 150, 60)
        d.line([g(a), g(b)], fill=col, width=1)
    d.text((6, 4), k + ' (blueprint, numbers only) + model edges: red lamps/garnish, blue bolt-on parts, green chassis', fill=(0, 0, 0)); tiles.append(im)
# ---- v2: the face on the straight front photo (see the head)
PH = os.path.join(ROOT, 'docs', 'reference', 'ae86', 'user', 'front_straight_white.jpg')
from scipy.optimize import least_squares
PA = np.asarray(Image.open(PH).convert('RGB')).astype(int); PL = PA.mean(axis=2); U0 = 600.5          # the body's middle (its silhouette, both sides)
_Z0 = [(x, M.Z0(x)) for x in range(1400, 3000, 50)]
def _cam(p):
    cx, f, cz, v0 = p; return lambda q: (U0 + f * q[1] / (q[0] - cx), v0 - f * (q[2] - cz) / (q[0] - cx))
def _res(p):          # (photo pixels read off the picture: the lip's foot row 425.5, the roof's top row 161, the tyres' contact row 667,
    cx, f, cz, v0 = p; P_ = _cam(p)          # the wing at the lamps 329.5 px each side of the middle, the mirrors 322.5)
    return [P_((M.hp(0, M.LIP_Z)[0], 0, M.LIP_Z))[1] - 425.5, min(v0 - f * (z - cz) / (x - cx) for x, z in _Z0) - 161.0, P_((825, 0, 0))[1] - 667.0,
            max(f * M.R7[0](x) / (x - cx) for x in range(330, 1000, 10)) - 329.5, 0.5 * (P_((1600, 930, 0))[0] - U0 - 322.5)]
_fit = least_squares(_res, [-5000, 2200, 1300, 150]); CAM = _fit.x; PCAM = _cam(CAM); MMPX = (-CAM[0] + 150.0) / CAM[1]
def _pmask(side):          # the lit glass of one unit (the image's left is the car's right), its rows inside the housing
    c0, c1 = (280, 470) if side < 0 else (731, 921); sub_ = PL[426:490, c0:c1]; m = sub_ > 60; m[:7] = False; m[57:] = False
    m = ndimage.binary_opening(m, np.ones((2, 2))); lab, n = ndimage.label(m); keep = np.zeros_like(m)
    for k in range(1, n + 1):
        if (lab == k).sum() > 200: keep |= lab == k
    keep = ndimage.binary_fill_holes(ndimage.binary_closing(keep, np.ones((3, 3)), iterations=2)); out = np.zeros(PL.shape, bool); out[426:490, c0:c1] = keep; return out
def _cmp_px(m, O):
    bd = m & ~ndimage.binary_erosion(m); P_ = np.array([(c, r) for r, c in zip(*np.nonzero(bd))], float)
    O_ = []
    for a, b in zip(O, O[1:] + O[:1]):
        n = max(1, int(math.dist(a, b) / 0.5)); O_ += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n)]
    O_ = np.array(O_); d1 = [np.min(np.hypot(O_[:, 0] - a[0], O_[:, 1] - a[1])) for a in P_]; d2 = [np.min(np.hypot(P_[:, 0] - a[0], P_[:, 1] - a[1])) for a in O_]
    dd = np.array(d1 + d2) * MMPX; return {'mean': round(float(dd.mean()), 1), 'p95': round(float(np.percentile(dd, 95)), 1)}
ph = Image.open(PH).convert('RGB'); dph = ImageDraw.Draw(ph); resp = {}
for side, sg in (('right', -1), ('left', 1)):
    m_ = _pmask(sg); O = [PCAM((q[0], sg * q[1], q[2])) for q in M.HL_GL]; resp[side] = _cmp_px(m_, O)
    for r, c in zip(*np.nonzero(m_ & ~ndimage.binary_erosion(m_))): ph.putpixel((int(c), int(r)), (0, 230, 0))
    dph.line(O + [O[0]], fill=(255, 0, 0), width=1)
    for L_ in (M.HL_OUT, M.tl_loop()) if False else (M.HL_OUT,):
        Q = [PCAM((q[0], sg * q[1], q[2])) for q in L_]; dph.line(Q + [Q[0]], fill=(255, 160, 0), width=1)
    for L_ in (M.TURN, M.SLOT_U, M.INTAKE):
        Q = [PCAM((M.fb_x(y, z), sg * y, z)) for y, z in L_]; dph.line(Q, fill=(60, 140, 255), width=1)
R['face_vs_photo'] = {'headlamp_glass_mm': resp, 'camera': {'x': round(float(CAM[0])), 'f_px': round(float(CAM[1]), 1), 'z': round(float(CAM[2])), 'horizon_row': round(float(CAM[3]), 1),
                      'fit_residual_px': [round(float(v), 1) for v in _fit.fun]}, 'mm_per_px_at_face': round(float(MMPX), 3),
                      'note': 'the camera fitted to the body only (lip, roof, tyres, wing, mirrors), never the lamps; red the glass, orange the housing, blue the bumper openings, green the photo\'s lit glass'}
pt_ = ph.crop((240, 380, 960, 660)).resize((1440, 560), Image.LANCZOS); ImageDraw.Draw(pt_).text((6, 4), 'v2 face on the straight front photo (front_straight_white.jpg): red glass, orange housing, blue bumper openings, green the photo\'s lit glass', fill=(255, 255, 0)); tiles.append(pt_)
W = max(t.width for t in tiles); H = sum(t.height for t in tiles) + 10 * len(tiles); sheet = Image.new('RGB', (W, H), (250, 250, 250)); y = 0
for t in tiles: sheet.paste(t, (0, y)); y += t.height + 10
sheet.save(os.path.join(OUT, 'plate_sheet.jpg'), quality=84)
# ---- the face first: the head lamp against the blueprint's front view (both lamps), the tail lamp against its rear view
A = np.asarray(src).astype(int); L_ = A.mean(axis=2)
def outline_pts(O):
    out = []
    for a, b in zip(O, O[1:] + O[:1]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 2)); out += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n)]
    return out
def compare(mask_px, to_mm, model):
    bd = mask_px & ~ndimage.binary_erosion(mask_px); P_ = [to_mm(c, r) for r, c in zip(*np.nonzero(bd))]; O_ = outline_pts(model)
    Bn = np.array(O_); Pn = np.array(P_)
    d1 = [float(np.min(np.hypot(Bn[:, 0] - a[0], Bn[:, 1] - a[1]))) for a in P_]; d2 = [float(np.min(np.hypot(Pn[:, 0] - a[0], Pn[:, 1] - a[1]))) for a in O_]
    dd = np.array(d1 + d2); return {'mean': round(float(dd.mean()), 1), 'p95': round(float(np.percentile(dd, 95)), 1), 'px': len(P_)}
from carlib import block as K_
def lens2(O, w): return [(q[1], q[2]) for q in K_.inset([(0.0, a, b) for a, b in O], w)]
HLf = [(q[1], q[2]) for q in M.HL_GL if q[1] <= 746.0] + [(746.0, 595.0)]          # v2: the glass's front-facing part (the wrap is the side's): the drawing's light glass
res = {}
for side, sg in (('left', 1), ('right', -1)):
    y0, y1 = 330.0, 800.0; c0 = int(1054.5 + sg * y0 / SY); c1 = int(1054.5 + sg * y1 / SY); c0, c1 = min(c0, c1), max(c0, c1); r0, r1 = int(330 - 760 / SZF), int(330 - 590 / SZF)
    sub = A[r0:r1, c0:c1]; lum = sub.mean(axis=2); amber = (sub[..., 0] > 170) & (sub[..., 2] < 110)
    lamp = ((lum > 200) | amber); lab, nl = ndimage.label(lamp)
    # the unit: every light or amber piece inside its frame (the main lamp, the outer clear lamp, the corner), joined across
    # the drawing's thin section lines between them, filled
    rows_ = slice(int(330 - 728 / SZF) - r0, int(330 - 612 / SZF) - r0); keep = np.zeros_like(lamp)
    for k in range(1, nl + 1):
        m = lab == k
        if m.sum() > 8 and m[rows_].sum() > 0.8 * m.sum(): keep |= m
    m_ = ndimage.binary_fill_holes(ndimage.binary_closing(keep, structure=np.ones((3, 5)), iterations=1))
    res[side] = compare(m_, lambda c, r: (sg * ((c + c0) - 1054.5) * SY, (330 - (r + r0)) * SZF), HLf)
R['headlamp_vs_blueprint_mm'] = res
# the face's edges read straight off the drawing (one pixel is ~5.8 mm): the glass's light runs across z 670 and down y 480
# (left lamp) against the model's glass (inside its bezel) and its bowls' sections
row = L_[int(330 - 670 / SZF), :]; col = L_[:, int(1054.5 + 480 / SY)]
runs = lambda v, idx, f: [(round(f(idx[a])), round(f(idx[b - 1] + 1))) for a, b in _runs(v)]
def _runs(v):
    out = []; a = None
    for i, x in enumerate(list(v) + [False]):
        if x and a is None: a = i
        if not x and a is not None:
            if i - a >= 2: out.append((a, i))
            a = None
    return out
cs = np.arange(int(1054.5 + 330 / SY), int(1054.5 + 800 / SY)); rs = np.arange(int(330 - 760 / SZF), int(330 - 590 / SZF))
R['face_edges_mm'] = {'blueprint_glass_runs_y_at_z670': runs(row[cs] > 200, cs, lambda c: (c - 1054.5) * SY),
                      'blueprint_glass_z_at_y480': runs(col[rs] > 200, rs, lambda r: (330 - r) * SZF)[::-1],
                      'model_glass_y': [round(min(q[0] for q in HLf)), round(max(q[0] for q in HLf))], 'model_glass_z': [round(min(q[1] for q in HLf)), round(max(q[1] for q in HLf))],
                      'model_bowls_y': [[round(b[0] - b[2]), round(b[0] + b[2])] for b in M.HL_BOWLS], 'model_amber_from_y': M.HL_SPLIT,
                      'note': 'the drawing ~5.8 mm a pixel; the right lamp is crossed by the watermark (its numbers worse for that)'}
TL = lens2(list(M.TL_OUT), 4.0); res = {}          # inside its 4 mm bezel: the drawing's red
for side, sg in (('left', 1), ('right', -1)):
    c0 = int(1054.5 - sg * 280 / SY); c1 = int(1054.5 - sg * 800 / SY); c0, c1 = min(c0, c1), max(c0, c1); r0, r1 = int(748 - 900 / SZR), int(748 - 660 / SZR)
    sub = A[r0:r1, c0:c1]; red = (sub[..., 0] > 150) & (sub[..., 1] < 90); red = ndimage.binary_fill_holes(ndimage.binary_closing(red, iterations=2))
    lab, _ = ndimage.label(red); sizes = ndimage.sum(red, lab, range(1, lab.max() + 1)); m_ = lab == (int(np.argmax(sizes)) + 1)
    res[side] = compare(m_, lambda c, r: (-sg * ((c + c0) - 1054.5) * SY, (748 - (r + r0)) * SZR), TL)
R['taillamp_vs_blueprint_mm'] = res
# ---- hygiene (G5, §0-2 #3) and triangles
objs = M.objects(parts); hy = {}; small = []
# the outer skin (§0-2 #3 counts the faces ON it: the returns, jambs and seals turn away inside the gaps by design)
from mathutils.bvhtree import BVHTree
from mathutils import Vector
_rp = M.shading_ref(); _rb = _rp.bm.copy(); TREE = BVHTree.FromBMesh(_rb)
def on_skin(c):
    q = Vector((c.x, -abs(c.y), c.z)); hit = TREE.find_nearest(q, 6.0); return hit[0] is not None and hit[3] < 2.5
for n, ob in objs.items():
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); flip = zero = sliver = tiny = 0
    for e in bm.edges:
        if len(e.link_faces) == 2:
            f, g = e.link_faces; a, b = e.verts; fv, gv = list(f.verts), list(g.verts)
            if (fv.index(a) - fv.index(b)) % len(fv) == (gv.index(a) - gv.index(b)) % len(gv): flip += 1
    for f in bm.faces:
        if f.calc_area() < 1e-4: zero += 1
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.material_index != 0: continue
        vs = [v.co for v in f.verts]; ang = [math.degrees((vs[(i + 1) % 3] - vs[i]).angle(vs[(i + 2) % 3] - vs[i], 0)) for i in range(3)]
        if not on_skin(f.calc_center_median()): continue
        if min(ang) < 5: sliver += 1; c = f.calc_center_median(); small.append((n, 'sliver', round(c.x), round(-c.y), round(c.z), round(min(ang), 1)))
        if f.calc_area() < 150.0:
            tiny += 1; c = f.calc_center_median(); small.append((n, 'small', round(c.x), round(-c.y), round(c.z), round(f.calc_area())))
    bm.free(); hy[n] = {'winding': flip, 'zero_area': zero, 'skin_slivers': sliver, 'skin_under_150mm2': tiny}
R['hygiene'] = hy; R['skin_flaws'] = small[:60]
me = {n: (ob.data.calc_loop_triangles() or len(ob.data.loop_triangles)) for n, ob in objs.items()}
R['tris_race'] = dict(me, total=sum(me.values()), shell=sum(v for k, v in me.items() if k != 'engine'))
json.dump(R, open(os.path.join(OUT, 'gate.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in R.items() if k not in ('hygiene', 'skin_flaws')})); print({n: h for n, h in hy.items() if any(h.values())}); print(small[:60])
