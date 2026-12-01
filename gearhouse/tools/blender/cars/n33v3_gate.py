# The v3 modelling gate for the N33 (docs/systems/146 §4): numbers a part must pass before it replaces the package's part.
#  - front plate: each dark feature (head lamps, grille, intake, fog pockets, lip slot, upper duct) of the model, projected
#    through the photograph's camera (n33v2_block_sheet), against the photograph's dark region: mean and p95 boundary
#    distance in mm (the intake's reading includes the number plate in the photograph: not a gate number)
#  - plan plate: the half width per x zone against the drawing's outermost line (mean, worst mm)
#  - side plate: the top silhouette per x zone against the photograph (segmented on the plain wall; the wing and the wiper
#    stand in some zones)
#  - band-tone islands: per paint part and three suns, closed regions of one band tone under 25 cm2 inside one other
#    region (a patch in the game's three-tone shading)
#   python tools/blender/cars/n33v3_gate.py [module, default n33v3_front] [out.json]
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import bpy
from PIL import Image, ImageDraw
from scipy import ndimage
M = __import__(sys.argv[1] if len(sys.argv) > 1 else 'n33v3_front'); import n33v2_block_sheet as SH
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); PD = os.path.join(ROOT, 'docs', 'reference', 'bnr33', 'plates')
parts = M.build(); objs = M.objects(parts)

def car_tris():
    """(centroid x, triangle in the car's numbers, is a dark feature, part, material)"""
    out = []
    for n, ob in objs.items():
        me = ob.data; me.calc_loop_triangles(); W = ob.matrix_world; mats = [m.name.split('.')[0] for m in me.materials]
        V = [tuple(W @ v.co) for v in me.vertices]; V = [(v[0], -v[1], v[2]) for v in V]
        for t in me.loop_triangles:
            P = [V[i] for i in t.vertices]; m = mats[t.material_index] if mats else 'paint'
            out.append((sum(p[0] for p in P) / 3, P, m in ('dark', 'lens', 'painted', 'glass', 'rubber', 'lamp'), n, m))
    return out
TR = car_tris()
def raster(size, f, value=lambda t: 255, order=None):
    im = Image.new('L', size, 0); d = ImageDraw.Draw(im)
    for t in (order(TR) if order else TR): d.polygon([f(p) for p in t[1]], fill=value(t))
    return np.asarray(im)
def edge(m): return m ^ ndimage.binary_erosion(m)
def largest(m):
    lab, n = ndimage.label(m); return lab == (1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1))))) if n else m
R = {}
# ---- front plate
FZ = M.FZ; fp = SH.persp(SH.FRONT_CAM, SH.FRONT_X)
def fproj(p): q = fp(p); return ((q[0] + 1000) / 1.5, (1450 - (q[1] - FZ)) / 1.5)
img = Image.open(os.path.join(PD, 'front.png')).convert('RGB'); mm = raster(img.size, fproj, lambda t: 255 if t[2] else 100, lambda T: sorted(T, key=lambda t: -t[0]))
mfeat = mm == 255; pfeat = np.asarray(img).astype(int).mean(2) < 105
FEAT = {'head lamp L': (280, 860, 600, 800), 'head lamp R': (-860, -280, 600, 800), 'grille': (-300, 300, 640, 780), 'main intake': (-390, 390, 320, 520),
        'fog pocket L': (520, 770, 330, 490), 'fog pocket R': (-770, -520, 330, 490), 'lip slot L': (440, 740, 230, 330), 'upper duct L': (170, 420, 490, 610)}
R['front'] = {}
for name, (y0, y1, z0, z1) in FEAT.items():
    c0, c1 = sorted(((y0 + 1000) / 1.5, (y1 + 1000) / 1.5)); r0, r1 = sorted(((1450 - (z1 - FZ)) / 1.5, (1450 - (z0 - FZ)) / 1.5)); r0, r1, c0, c1 = int(r0), int(r1), int(c0), int(c1)
    A = largest(ndimage.binary_fill_holes(ndimage.binary_closing(ndimage.binary_opening(pfeat[r0:r1, c0:c1]), iterations=3)))
    B = largest(ndimage.binary_fill_holes(mfeat[r0:r1, c0:c1])); ea, eb = edge(A), edge(B)
    if not ea.any() or not eb.any(): R['front'][name] = None; continue
    dd = np.concatenate([ndimage.distance_transform_edt(~ea)[eb], ndimage.distance_transform_edt(~eb)[ea]]) * 1.5
    R['front'][name] = (round(float(dd.mean()), 1), round(float(np.percentile(dd, 95)), 1))
# ---- plan plate
plan = np.asarray(Image.open(os.path.join(PD, 'plan.png')).convert('L')).astype(int); Hp, Wp = plan.shape
mp = raster((Wp, Hp), lambda p: ((p[0] + 150) / 5.0, (p[1] + 1000) / 5.0)) > 0; dark = plan < 140; xp = -150 + np.arange(Wp) * 5.0
def hw(m, c): r = np.nonzero(m[:, c])[0]; return (r[-1] - r[0]) * 2.5 if len(r) > 1 else np.nan
hp_ = np.array([hw(dark, c) for c in range(Wp)]); hm = np.array([hw(mp, c) for c in range(Wp)])
R['plan_halfwidth'] = {}
for name, x0, x1 in (('front bumper corners', 0, 300), ('front bumper side / lamp', 300, 600), ('front wing', 600, 1500), ('door (mirrors)', 1500, 2900), ('rear quarter', 2900, 4100), ('rear bumper corners', 4100, 4640)):
    s = (xp >= x0) & (xp <= x1) & ~np.isnan(hp_) & ~np.isnan(hm); d = (hm - hp_)[s]
    R['plan_halfwidth'][name] = (round(float(np.abs(d).mean()), 1), round(float(d[np.argmax(np.abs(d))]), 1)) if s.any() else None
# ---- side plate (top silhouette)
side = np.asarray(Image.open(os.path.join(PD, 'side.png')).convert('RGB')).astype(int); H, W_ = side.shape[:2]
bg = np.median(np.concatenate([side[:, :25], side[:, -25:]], 1), 1); car = largest(ndimage.binary_fill_holes(ndimage.binary_closing(np.abs(side - bg[:, None, :]).max(2) > 16, iterations=2)))
ms = raster((W_, H), lambda p: ((p[0] + 150) / 3.5, (1600 - p[2]) / 3.5)) > 0; xs = -150 + np.arange(W_) * 3.5
def top(m): return np.array([1600 - np.nonzero(m[:, c])[0][0] * 3.5 if m[:, c].any() else np.nan for c in range(m.shape[1])])
tp, tm = top(car), top(ms); R['side_top'] = {}
for name, x0, x1 in (('bonnet front', 420, 900), ('bonnet rear / cowl (wiper)', 900, 1450), ('windscreen', 1450, 2150), ('roof', 2150, 2900), ('C-pillar / rear screen', 2900, 3900)):
    s = (xs >= x0) & (xs <= x1) & ~np.isnan(tp) & ~np.isnan(tm); d = (tm - tp)[s]; R['side_top'][name] = (round(float(np.abs(d).mean()), 1), round(float(d[np.argmax(np.abs(d))]), 1))
# ---- band-tone islands
SUNS = {'sun_left': (-0.35, 0.5, 0.8), 'sun_right': (-0.35, -0.5, 0.8), 'sun_front': (-0.8, 0.0, 0.6)}
def islands(P, N, I, amin=2500.0):
    k = np.round(P / 0.05).astype(np.int64); _, w = np.unique(k, axis=0, return_inverse=True); w = w.ravel(); T = w[I]
    area = np.linalg.norm(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), axis=1) / 2; Nt = N[I].mean(1); Nt /= np.maximum(np.linalg.norm(Nt, axis=1, keepdims=True), 1e-9)
    E = {}
    for f, t in enumerate(T):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E.setdefault((min(a, b), max(a, b)), []).append(f)
    out = {}
    for key, sun in SUNS.items():
        s = np.array(sun) / np.linalg.norm(sun); tn = np.digitize(np.maximum(Nt[:, 2], 0.4 * (Nt @ s)), [0.3, 0.62]); par = list(range(len(T)))
        def find(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for fs in E.values():
            for a, b in zip(fs, fs[1:]):
                if tn[a] == tn[b]: par[find(a)] = find(b)
        roots = [find(i) for i in range(len(T))]; A = {}; nb = {}; op = set()
        for r, a in zip(roots, area): A[r] = A.get(r, 0) + a
        for fs in E.values():
            if len(fs) == 1: op.add(roots[fs[0]]); continue
            for a in fs:
                for b in fs:
                    if roots[a] != roots[b]: nb.setdefault(roots[a], set()).add(roots[b])
        out[key] = sum(1 for r, a in A.items() if a < amin and r not in op and len(nb.get(r, ())) == 1)
    return out
R['tone_islands'] = {}
for n, ob in objs.items():
    me = ob.data; me.calc_loop_triangles(); cn = me.corner_normals; mats = [m.name for m in me.materials]; P = []; N = []
    for t in me.loop_triangles:
        if mats[t.material_index] != 'paint': continue
        for l in t.loops: c = me.vertices[me.loops[l].vertex_index].co; P.append((c.x, -c.y, c.z)); v = cn[l].vector; N.append((v.x, -v.y, v.z))
    if not P: continue
    r = islands(np.array(P), np.array(N), np.arange(len(P)).reshape(-1, 3))
    if any(r.values()): R['tone_islands'][n] = r
print(json.dumps(R, indent=1))
if len(sys.argv) > 2: json.dump(R, open(sys.argv[2], 'w'), indent=1)
