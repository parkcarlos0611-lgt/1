# The BCNR33 v4 gate (docs/systems/147 §10 G2, G4, G5, G10): the model at the REAL proportions over the plates, and the numbers.
#  - plate sheet: every part's open (border) edges and the chassis's glass edges drawn over the side, front (+FZ), rear and
#    plan plates through their px maps (plates.json), for the line-by-line look
#  - head lamp against the front photograph (G2): the plate's dark lamp (the smoked case against the white paint, the
#    component under the lamp's middle, filled) against the model's outline HL_OUT (+FZ back to the plate's heights): both
#    ways, mean / p95 mm on the plate
#  - tail lamps against the rear photograph: the red cups' pixels' radius about each centre against the model's 70 mm
#  - hygiene (G5): faces whose winding disagrees with a neighbour, zero-area faces, slivers (< 5 degrees) on paint, per part
#  - triangles per part (race), the shell's total
#   python tools/blender/cars/n33v4_gate.py [out_dir]        -> plate_sheet.jpg, gate.json
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector
from PIL import Image, ImageDraw
from scipy import ndimage
import n33v4_block as M
ROOT = M.ROOT; PD = os.path.join(ROOT, 'docs', 'reference', 'bnr33', 'plates')
OUT = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith('.py') else os.path.join(ROOT, 'docs', 'reference', 'bnr33v4'); os.makedirs(OUT, exist_ok=True)
FZ = 48.0
os.environ['N33V4_NOREF'] = '1'; parts = M.build(); R = {}
# ---- the border edges of every part (both sides), in the car's numbers
def edges_of(p):
    out = []
    for e in p.bm.edges:
        if len(e.link_faces) == 1 or (len(e.link_faces) == 2 and e.link_faces[0][p.L].split(b'.')[0] != e.link_faces[1][p.L].split(b'.')[0]):
            a, b = e.verts; A = (a.co.x, -a.co.y, a.co.z); B_ = (b.co.x, -b.co.y, b.co.z); out.append((A, B_))
            if p.mirror: out.append(((A[0], -A[1], A[2]), (B_[0], -B_[1], B_[2])))
    return out
EDG = []
for n, p in parts.items():
    if n.startswith('_'): continue
    EDG += [(n, e) for e in edges_of(p)]
PL = {'side': (lambda q: ((q[0] + 150) / 3.5, (1600 - q[2]) / 3.5), lambda q: q[1] > 0),
      'front': (lambda q: ((q[1] + 1000) / 1.5, (1450 - (q[2] - FZ)) / 1.5), lambda q: q[0] < 1300),
      'rear': (lambda q: ((1000 - q[1]) / 3.5, (1450 - q[2]) / 3.5), lambda q: q[0] > 3700),
      'plan': (lambda q: ((q[0] + 150) / 5.0, (q[1] + 1000) / 5.0), lambda q: q[2] > 500)}
tiles = []
for k, (f, keep) in PL.items():
    im = Image.open(os.path.join(PD, k + '.png')).convert('RGB'); im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), 0.35); d = ImageDraw.Draw(im)
    for n, (a, b) in EDG:
        if not (keep(a) and keep(b)): continue
        col = (220, 30, 30) if n.startswith(('headlamp', 'taillamp', 'grille')) else (20, 90, 220) if n.startswith(('bumper', 'bonnet', 'boot', 'door', 'fender', 'skirt', 'wing')) else (20, 150, 60)
        d.line([f(a), f(b)], fill=col, width=1)
    tiles.append(im)
W = max(t.width for t in tiles); H = sum(t.height for t in tiles) + 10 * len(tiles); sheet = Image.new('RGB', (W, H), (250, 250, 250)); y = 0
for t in tiles: sheet.paste(t, (0, y)); y += t.height + 10
sheet.save(os.path.join(OUT, 'plate_sheet.jpg'), quality=84)
# ---- the head lamp against the front photograph
im = np.asarray(Image.open(os.path.join(PD, 'front.png')).convert('L')).astype(float)
box = (470, 590, 860, 1200)          # rows, cols over the car's left lamp (image right)
dark = im[box[0]:box[1], box[2]:box[3]] < 110
lab, _ = ndimage.label(ndimage.binary_opening(dark, iterations=2)); c0 = lab[(535 - box[0]), (1020 - box[2])]
mask = ndimage.binary_fill_holes(ndimage.binary_closing(lab == c0, iterations=2)) if c0 else dark
bd = mask & ~ndimage.binary_erosion(mask)
P_ = [(-1000 + (c + box[2]) * 1.5, 1450 - (r + box[0]) * 1.5 + FZ) for r, c in zip(*np.nonzero(bd))]          # (y, z) car numbers
O = [(q[1], q[2]) for q in M.HL_OUT]; O_ = []
for a, b in zip(O, O[1:] + O[:1]):
    n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 2)); O_ += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n)]
def dist(A, B): Bn = np.array(B); return [float(np.min(np.hypot(Bn[:, 0] - a[0], Bn[:, 1] - a[1]))) for a in A]
d1 = dist(P_, O_); d2 = dist(O_, P_); dd = np.array(d1 + d2)
R['headlamp_vs_photo_mm'] = {'mean': round(float(dd.mean()), 1), 'p95': round(float(np.percentile(dd, 95)), 1), 'photo_px': len(P_)}
# ---- the tail lamps against the rear photograph: the red cups' radius about each centre
im = np.asarray(Image.open(os.path.join(PD, 'rear.png')).convert('RGB')).astype(int); red = (im[..., 0] - im[..., 1] > 60) & (im[..., 0] > 90)
rr = []
for yc, zc in M.TL_LAMPS:
    for s in (1, -1):
        c = (1000 - s * yc) / 3.5; r_ = (1450 - zc) / 3.5; ys, xs = np.nonzero(red[int(r_ - 30):int(r_ + 30), int(c - 30):int(c + 30)])
        if len(xs): rr.append(float(np.sqrt(len(xs) / math.pi) * 3.5))
R['taillamp_red_radius_mm'] = {'photo': [round(v) for v in rr], 'model_cup': M.TL_R, 'note': 'the photo red disc is the lens inside the dark rim (~6 mm)'}
# ---- hygiene and triangles
objs = M.objects(parts); hy = {}
for n, ob in objs.items():
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); flip = zero = sliver = 0
    for e in bm.edges:
        if len(e.link_faces) == 2:
            f, g = e.link_faces; a, b = e.verts
            if (f.loops[0].vert, ) and (list(f.verts).index(a) - list(f.verts).index(b)) % len(f.verts) == (list(g.verts).index(a) - list(g.verts).index(b)) % len(g.verts): flip += 1
    for f in bm.faces:
        if f.calc_area() < 1e-4: zero += 1
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.material_index != 0: continue
        vs = [v.co for v in f.verts]; ang = [math.degrees((vs[(i + 1) % 3] - vs[i]).angle(vs[(i + 2) % 3] - vs[i], 0)) for i in range(3)]
        if min(ang) < 5: sliver += 1
    bm.free(); hy[n] = {'winding': flip, 'zero_area': zero, 'paint_slivers': sliver}
R['hygiene'] = hy
me = {n: (ob.data.calc_loop_triangles() or len(ob.data.loop_triangles)) for n, ob in objs.items()}; R['tris_race'] = dict(me, total=sum(me.values()))
json.dump(R, open(os.path.join(OUT, 'gate.json'), 'w'), indent=1); print(json.dumps({k: v for k, v in R.items() if k != 'hygiene'})); print({n: h for n, h in hy.items() if any(h.values())})
