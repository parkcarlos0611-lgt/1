# The low-poly block method's shared tools (docs/decisions.md 2026-11-30 "블렌더 차 형상 규칙", docs/systems/139 §2-2a):
# a part built face by face from planned loops (no booleans, nothing subdivided), finished as an object (creases split,
# weighted normals, the cage panels' normals taken from the un-cut skin so shading runs on across panel gaps), the close-up
# model as the same cage with bevels on its visible creases, the stylized proportions, and the pkg2 export.
# A car's script holds only its numbers and its build. All numbers are the car's (mm: x back from the nose, y to the
# car's LEFT, z up); Blender holds X = x, Y = -y, Z = z.
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix
from scipy.interpolate import PchipInterpolator

SLOTS = ['paint', 'glass', 'rubber', 'chrome', 'lamp', 'dark', 'painted', 'lens']
SHARP = 38.0          # two faces meeting at more than this: a crease (the corner normals split); less: one smooth panel
BEVEL = 4.5           # the close-up model: the width of the bevel that takes a visible crease's place (mm)
B = lambda p: Vector((p[0], -p[1], p[2]))          # the car's numbers -> Blender
def mat_layer(bm): return bm.faces.layers.string.get('mat') or bm.faces.layers.string.new('mat')
def set_mat(faces, L, name):
    for f in faces: f[L] = name.encode(); f.smooth = True

class Part:
    """a part being built: faces through points given in the car's numbers, welded by position. A face's material is a
    slot ('paint') or a slot and a swatch of the car's picture ('painted.red')"""
    def __init__(s, name, mirror=True, hinge=None, mid_z=560.0):
        s.name = name; s.mirror = mirror; s.hinge = hinge; s.bm = bmesh.new(); s.L = mat_layer(s.bm); s.keys = {}; s.mid_z = mid_z
    def v(s, p):
        k = (round(p[0] * 10), round(p[1] * 10), round(p[2] * 10)); w = s.keys.get(k)
        if w is None or not w.is_valid: w = s.bm.verts.new(B(p)); s.keys[k] = w
        return w
    def face(s, pts, mat='paint', hint='out'):
        """a face through the points, looking along `hint` (a direction, or 'out': away from the car's long axis)"""
        vs = []
        for p in pts:
            w = s.v(p)
            if w not in vs: vs.append(w)
        if len(vs) < 3: return None
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.normal_update(); c = f.calc_center_median()
        h = Vector((0, c.y, c.z - s.mid_z)) if hint == 'out' else B(hint)
        if f.normal.dot(h) < 0: f.normal_flip()
        f[s.L] = mat.encode(); f.smooth = True; return f
    def grid(s, G, mat='paint', hint='out', skip=None):
        for i in range(len(G) - 1):
            for j in range(len(G[0]) - 1):
                if skip and skip(i, j): continue
                m = mat(i, j) if callable(mat) else mat
                if m: s.face([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], m, hint(i, j) if callable(hint) else hint)
    def pocket(s, G, i0, i1, j0, j1, steps, d, floor='dark', hint=None):
        """the block of cells [i0, i1) x [j0, j1) of a grid as a stepped pocket (or a raised pad): each step (depth along d,
        inset toward the block's middle, its wall's material) is one more loop inside the last; the floor closes it.
        A negative depth stands proud. Points on the centre line stay on it (the pocket runs into its mirror image)."""
        H = {(i, j): G[i][j] for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)}
        ring_ = [(i, j0) for i in range(i0, i1)] + [(i1, j) for j in range(j0, j1)] + [(i, j1) for i in range(i1, i0, -1)] + [(i0, j) for j in range(j1, j0, -1)]
        for depth, inset, wall in steps:
            pts = list(H.values()); c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
            N = {q: tuple((p[k] + (c[k] - p[k]) * inset + d[k] * depth) if not (k == 1 and abs(p[1]) < 0.01) else 0.0 for k in range(3)) for q, p in H.items()}
            for a, b in zip(ring_, ring_[1:] + ring_[:1]):
                pa, pb = H[a], H[b]; m = [(pa[k] + pb[k]) / 2 for k in range(3)]
                if abs(pa[1]) < 0.01 and abs(pb[1]) < 0.01: continue
                h = tuple(c[k] - m[k] for k in range(3)) if depth > 0 else tuple(-x for x in d) if depth == 0 else tuple(m[k] - c[k] for k in range(3))
                s.face([pa, pb, N[b], N[a]], wall, h)
            H = N
        if floor:
            for i in range(i0, i1):
                for j in range(j0, j1): s.face([H[(i, j)], H[(i + 1, j)], H[(i + 1, j + 1)], H[(i, j + 1)]], floor, hint or tuple(-x for x in d))
        return H
    def bkeys(s):
        """the open edges by where they are"""
        k = lambda v: (round(v.co.x * 10), round(v.co.y * 10), round(v.co.z * 10))
        return {frozenset((k(e.verts[0]), k(e.verts[1]))): e for e in s.bm.edges if len(e.link_faces) == 1}
    def copy(s, name, flip=False, hinge=None):
        """the part again under another name; flip: its mirror image (the car's other side)"""
        b = Part(name, mirror=False, hinge=hinge if hinge is not None else s.hinge); b.bm.free(); b.bm = s.bm.copy(); b.L = mat_layer(b.bm)
        if flip:
            for v in b.bm.verts: v.co.y = -v.co.y
            for f in b.bm.faces: f.normal_flip()
        return b

def pl(pts):
    xs = [p[0] for p in pts]; f = PchipInterpolator(xs, [p[1] for p in pts])
    return lambda x: float(f(min(max(x, xs[0]), xs[-1])))
def row(pts): return pl([(p[0], p[1]) for p in pts]), pl([(p[0], p[2]) for p in pts])
def lerp(a, b, t): return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
def mid(pts): return tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))

def zipper(p, A, Bq, mat, hint, closed=True):
    """the band between two loops (closed) or two chains (open) running the same way (any counts): triangles, each advanced by its share"""
    na, nb = len(A), len(Bq)
    if closed:
        k0 = min(range(nb), key=lambda k: sum((A[0][i] - Bq[k][i]) ** 2 for i in range(3))); Bq = Bq[k0:] + Bq[:k0]; ea, eb = na, nb; ia = lambda i: i % na; ib = lambda j: j % nb
    else: ea, eb = na - 1, nb - 1; ia = lambda i: min(i, na - 1); ib = lambda j: min(j, nb - 1)
    i = j = 0
    while i < ea or j < eb:
        if j >= eb or (i < ea and (i + 1) * eb <= (j + 1) * ea): p.face([A[ia(i)], A[ia(i + 1)], Bq[ib(j)]], mat, hint); i += 1
        else: p.face([A[ia(i)], Bq[ib(j + 1)], Bq[ib(j)]], mat, hint); j += 1
def bands(p, loops, mats, hint_of, closed=True):
    """quads between successive loops of the same count; hint_of(middle of the quad) -> the way it looks"""
    for (ra, rb), m in zip(zip(loops, loops[1:]), mats):
        n = len(ra)
        for k in range(n if closed else n - 1):
            q = [ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]]; p.face(q, m, hint_of(mid(q)))
def ring(c, ax, r, n, turn=0.0, rz=None):
    """n points round a circle (an ellipse with rz) about the axis ax ('x' or 'y') at centre c"""
    out = []
    for k in range(n):
        a = 2 * math.pi * (k + turn) / n; out.append((c[0], c[1] + r * math.cos(a), c[2] + (rz or r) * math.sin(a)) if ax == 'x' else (c[0] + r * math.cos(a), c[1], c[2] + (rz or r) * math.sin(a)))
    return out
def clip(poly, k, lo=None, hi=None):
    """a polygon cut to lo <= its k-th number <= hi"""
    def cut(P, lim, keep):
        out = []
        for a, b in zip(P, P[1:] + P[:1]):
            ia, ib_ = keep(a[k]), keep(b[k])
            if ia: out.append(a)
            if ia != ib_: t = (lim - a[k]) / (b[k] - a[k]); out.append(lerp(a, b, t))
        return out
    if lo is not None: poly = cut(poly, lo, lambda v: v >= lo)
    if hi is not None and poly: poly = cut(poly, hi, lambda v: v <= hi)
    return poly
def inset(loop, w, plane=(1, 2)):
    """a closed loop moved in by w toward its inside, seen in the plane of two of its numbers (rounded corners clamp)"""
    a, b = plane; n = len(loop); out = []
    area = sum(loop[i][a] * loop[(i + 1) % n][b] - loop[(i + 1) % n][a] * loop[i][b] for i in range(n)); sg = 1.0 if area > 0 else -1.0
    for i in range(n):
        p0, p1, p2 = loop[i - 1], loop[i], loop[(i + 1) % n]
        d1 = Vector((p1[a] - p0[a], p1[b] - p0[b])); d2 = Vector((p2[a] - p1[a], p2[b] - p1[b]))
        if d1.length < 1e-6: d1 = d2
        if d2.length < 1e-6: d2 = d1
        n1 = Vector((-d1.y, d1.x)).normalized() * sg; n2 = Vector((-d2.y, d2.x)).normalized() * sg; m = n1 + n2
        m = m.normalized() * min(1.0 / max(m.length / 2, 0.45), 2.2) if m.length > 1e-6 else n1
        q = list(p1); q[a] += m.x * w; q[b] += m.y * w; out.append(tuple(q))
    return out

# ------------------------------------------------------------------------------------------------ finishing
COLOUR = {'paint': (0.62, 0.63, 0.65), 'glass': (0.10, 0.13, 0.16), 'rubber': (0.03, 0.03, 0.03), 'chrome': (0.78, 0.79, 0.80), 'lamp': (0.86, 0.87, 0.88), 'dark': (0.07, 0.07, 0.08), 'painted': (0.25, 0.25, 0.27), 'lens': (0.75, 0.80, 0.84)}
_M = {}
def material(n, colour=None):
    if n in _M: return _M[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = tuple(colour or COLOUR[n.split('.')[0]]) + (1,)
    b.inputs['Roughness'].default_value = 0.5 if n in ('glass', 'chrome') else 0.7; b.inputs['Metallic'].default_value = 0.8 if n == 'chrome' else 0.0
    if n in ('lens',): b.inputs['Alpha'].default_value = 0.25
    _M[n] = m; return m

def _hard(e, crease):
    fl = e.link_faces
    if len(fl) != 2: return False
    return math.degrees(fl[0].normal.angle(fl[1].normal, 0)) > SHARP or fl[0].material_index != fl[1].material_index or bool(crease and crease(e))
def reference(ref_part, crease=None, weighted=True, mats=False):
    """the reference the cage's panels take their shading normals from: the whole skin in one piece (no gaps, no flanges,
    no pockets), not subdivided, its creases (the angle, and the car's named character lines) split, weighted normals:
    big faces stay flat (weighted=False: plain angle-averaged normals, for a rounded crest that must shade as one sweep). -> (tree, verts, triangles, the triangles' corner normals)"""
    from mathutils.bvhtree import BVHTree
    bm = ref_part.bm.copy(); bm.normal_update(); Lm = mat_layer(bm)
    mat_edge = (lambda e: len(e.link_faces) == 2 and e.link_faces[0][Lm].split(b'.')[0] != e.link_faces[1][Lm].split(b'.')[0]) if mats else (lambda e: False)          # mats: split where the reference's own materials meet (glass on paint)
    for v in bm.verts:
        if abs(v.co.y) < 1.0: v.co.y = 0.0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02); bm.normal_update()
    for f in bm.faces: f.material_index = 0; f.smooth = True
    for e in bm.edges: e.smooth = not (_hard(e, crease) or mat_edge(e))
    me = bpy.data.meshes.new('ref'); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('ref', me); bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new('mirror', 'MIRROR'); md.use_axis = (False, True, False); md.use_clip = True; md.merge_threshold = 0.05
    if weighted: wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 60; wn.mode = 'FACE_AREA_WITH_ANGLE'
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); cn = m.corner_normals
    V = [v.co.copy() for v in m.vertices]; T = [tuple(t.vertices) for t in m.loop_triangles]; CN = [[cn[l].vector.copy() for l in t.loops] for t in m.loop_triangles]
    e.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return BVHTree.FromPolygons(V, T), V, T, CN
def clean_normals(me, ref, reach=12.0, turn=24.0):
    """the mesh's corner normals taken from the reference wherever a paint or glass face lies on the skin (within `reach` mm and
    `turn` degrees of it): one smooth field across panel gaps, flat where the skin is flat; elsewhere its own stay"""
    from mathutils.interpolate import poly_3d_calc
    tree, V, T, CN = ref; cn = me.corner_normals; out = [c.vector.copy() for c in cn]; lim = math.cos(math.radians(turn)); ok = (SLOTS.index('paint'), SLOTS.index('glass'))
    for pg in me.polygons:
        if pg.material_index not in ok: continue
        for l in pg.loop_indices:
            v = me.vertices[me.loops[l].vertex_index].co; loc, _, i, d = tree.find_nearest(v + (pg.center - v) * 0.2, reach)
            if i is None: continue
            w = poly_3d_calc([V[k] for k in T[i]], loc); n = (CN[i][0] * w[0] + CN[i][1] * w[1] + CN[i][2] * w[2]).normalized()
            if n.dot(pg.normal) > lim: out[l] = n
    me.normals_split_custom_set([tuple(n) for n in out])
def bevel(bm, skip=None):
    """the close-up model's only addition to the race cage: a visible crease between two painted faces becomes a narrow bevel
    (one face wide), shaded smooth into both: a rounded edge by its normals. Nothing is subdivided"""
    E = []
    for e in bm.edges:
        fl = e.link_faces
        if len(fl) != 2 or e.smooth or fl[0].material_index != 0 or fl[1].material_index != 0 or e.calc_length() < 30 or (skip and skip(e)): continue
        if SHARP < math.degrees(fl[0].normal.angle(fl[1].normal, 0)) <= 110: E.append(e)
    if not E: return
    r = bmesh.ops.bevel(bm, geom=E, offset=BEVEL, offset_type='OFFSET', segments=1, profile=0.5, affect='EDGES', clamp_overlap=True)
    for f in r['faces']:
        f.smooth = True; f.material_index = 0
        for e in f.edges: e.smooth = True

def objects(parts, C, lod='race', pose=None):
    """the parts as Blender objects, finished meshes: the mirrored ones made whole, creases split, weighted normals, the cage's
    panels' normals cleaned against the reference skin; the close-up model the same cage with its visible creases bevelled.
    C: the car's settings (order, hinges, cage_parts, crease(edge) -> bool, swatches); pose: {hinge: 0..1}"""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    crease = C.get('crease'); rm = bool(C.get('ref_mats')); ref = reference(parts['_ref'], crease, True, rm) if '_ref' in parts else None; out = {}; SW = C.get('swatches', [])
    ref_s = reference(parts['_ref'], crease, False, rm) if ref and C.get('smooth_ref') else None          # C['smooth_ref']: the parts that take the smooth reference
    for n in C['order']:
        p = parts[n]; bm = p.bm.copy(); bm.normal_update(); L = mat_layer(bm); sw = bm.faces.layers.int.new('sw')
        if p.mirror:          # the half meets its mirror image on the centre plane: nothing lies in that plane
            for v in bm.verts:
                if abs(v.co.y) < 1.0: v.co.y = 0.0
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.y == 0.0 for v in f.verts)], context='FACES')
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02); bm.normal_update()
        for f in bm.faces:
            m = (f[L].decode() or 'paint').split('.'); f.material_index = SLOTS.index(m[0]); f.smooth = True; f[sw] = SW.index(m[1]) + 1 if len(m) > 1 else 0
        for e in bm.edges: e.smooth = not _hard(e, crease if n in C['cage_parts'] or n in C.get('crease_parts', ()) else None)          # C['crease_parts']: other parts whose named lines are creases too
        if lod == 'close': bevel(bm, (lambda e, n=n: C['no_bevel'](n, e)) if C.get('no_bevel') else None); bm.normal_update()          # C['no_bevel'](part, edge): creases left sharp (short faces a bevel would fold)
        me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(ob)
        for m in SLOTS: me.materials.append(material(m))
        if p.mirror: md = ob.modifiers.new('mirror', 'MIRROR'); md.use_axis = (False, True, False); md.use_clip = True; md.merge_threshold = 0.05
        wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 60; wn.mode = 'FACE_AREA_WITH_ANGLE'
        dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); ob.modifiers.clear(); ob.data = me2; bpy.data.meshes.remove(me); me2.name = n
        if ref and n in C['cage_parts']: clean_normals(me2, ref_s if ref_s and n in C.get('smooth_ref', ()) else ref)
        if C.get('normal_fix'): C['normal_fix'](n, me2)          # C['normal_fix'](part, mesh): a car's own corner normals (e.g. a lamp's inside shaded as one flat picture)
        ob['hinge'] = p.hinge or ''; out[n] = ob
    S = Matrix.Diagonal((1, -1, 1, 1))
    for h in C['hinges']:
        t = (pose or {}).get(h['name'], 0)
        if not t: continue
        a, b = Vector(h['a']), Vector(h['b']); R = Matrix.Translation(a) @ Matrix.Rotation(math.radians(h['open'] * t), 4, (b - a).normalized()) @ Matrix.Translation(-a)
        for n, ob in out.items():
            if ob['hinge'] == h['name']: ob.matrix_world = S @ R @ S
    bpy.context.view_layer.update(); return out

def tri_counts(objs):
    out = {}
    for n, ob in objs.items(): ob.data.calc_loop_triangles(); out[n] = len(ob.data.loop_triangles)
    return out
def swatch_of(me):
    a = me.attributes.get('sw'); return [d.value for d in a.data] if a else [0] * len(me.polygons)
def show_swatches(objs, C):
    """for Blender's own pictures: each painted face given a material of its swatch's colour"""
    SW = C.get('swatches', []); col = C.get('swatch_rgb', {})
    for ob in objs.values():
        me = ob.data; sw = swatch_of(me); slot = {}
        for pg in me.polygons:
            k = sw[pg.index]
            if not k: continue
            nm = SW[k - 1]
            if nm not in slot: me.materials.append(material('painted.' + nm, tuple((c / 255.0) ** 2.2 for c in col.get(nm, (128, 128, 128))))); slot[nm] = len(me.materials) - 1
            pg.material_index = slot[nm]
    return objs

# ------------------------------------------------------------------------------------------------ export (pkg2)
def stylizer(S, C):
    """FR Legends' proportions as one transform of the finished car (docs/systems/141; the factors a car's own): shorter, most
    of it out of the overhangs, and lower, most of it out of the greenhouse, with the body `drop` mm lower on its wheels. The
    wheel arches are carried whole (no stretch along the car inside an arch's span, none in height under the belt), so arches
    and wheels keep their size and every round lamp stays round; the width is the car's. -> sx, sz, kx, kz (the maps and
    their slopes); the wheels take sx only"""
    if not S: one = lambda v: 1.0; return (lambda x: x), (lambda z: z), one, one
    AF, AR, LEN, WB, ROOF, BELT = C['arch_f'], C['arch_r'], C['len'], C['wb'], C['roof'], C['belt']
    f0, f1, r0, r1 = AF[0] - AF[2], AF[0] + AF[2], AR[0] - AR[2], AR[0] + AR[2]
    b = 1 - WB * (1 - S['wheelbase']) / (r0 - f1); a = 1 - (LEN * (1 - S['length']) - WB * (1 - S['wheelbase'])) / (f0 + LEN - r1)
    xs = [0.0, f0, f1, r0, r1, LEN]; ks = [a, 1.0, b, 1.0, a]; X0 = [0.0]
    for i in range(5): X0.append(X0[-1] + (xs[i + 1] - xs[i]) * ks[i])
    seg = lambda x: max(i for i in range(5) if x >= xs[i] or i == 0)
    sx = lambda x: X0[seg(x)] + (x - xs[seg(x)]) * ks[seg(x)]; kx = lambda x: ks[seg(x)]
    d = S.get('drop', 0.0); k = (ROOF * S['height'] - (BELT - d)) / (ROOF - BELT)
    sz = lambda z: z - d if z <= BELT else BELT - d + (z - BELT) * k; kz = lambda z: 1.0 if z <= BELT else k
    return sx, sz, kx, kz

def export(out_dir, C, build, uv, texture=None, style=None, wheels=None, interior=None):
    """render/car/pkg.ts's package: car.json (parts: name, file, mat, hinge, socket; hinges; close: the same for the close-up
    model; sockets; stylize) and one file a part and material (positions, normals, uvs, indices; the car's numbers).
    build(close) -> parts; uv(part, slot, swatch name or None, normal, middle, point) -> (u, v), on the car as measured: the
    stylized proportions are put on last. wheels(out_dir, hubs) -> {lod: [part rows]} (the wheel library's car_parts);
    interior(out_dir, xf) -> ({lod: [part rows]}, meta): the interior kit's car_parts, xf the same stylize transform for points"""
    sx, sz, kx, kz = stylizer(style, C); wy = (style or {}).get('width', 1.0); SP = lambda q, wheel=False: [round(sx(q[0]), 1), round(q[1] * wy, 1), round(q[2] if wheel else sz(q[2]), 1)]
    SW = C.get('swatches', []); SOCKETS = C['sockets']; os.makedirs(out_dir, exist_ok=True)
    doc = {'version': 2, 'car': C['car'], 'units': 'mm', 'axes': 'x back from the nose, y to the car\'s left, z up', 'length': round(sx(C['len']) - sx(0)), 'materials': SLOTS + (['cutout'] if wheels else []),
        'hinges': [dict(h, a=SP(h['a']), b=SP(h['b'])) for h in C['hinges']], 'parts': [], 'close': {'parts': []},
        'hubs': {k: SP(v, True) for k, v in C['hubs'].items()},
        'slots': {k: dict(v, at=SP(v['at'])) for k, v in C.get('slots', {}).items()},
        'sockets': {}, **({'suspension': C['suspension']} if C.get('suspension') else {}), 'stylize': ({k: style[k] for k in ('length', 'wheelbase', 'height', 'width', 'drop')} if style else None), 'budget': {}}
    for o, sk in SOCKETS.items(): doc['sockets'][sk] = {'object': o, 'parts': []}
    for lod in ('race', 'close'):
        objs = objects(build(lod == 'close'), C, lod); budget = {}
        for n in C['order']:
            ob = objs[n]; me = ob.data; me.calc_loop_triangles(); cn = me.corner_normals; sw = swatch_of(me)
            for mi, mat in enumerate(SLOTS):
                idx = {}; pos = []; nor = []; uvs = []; ind = []
                for t in me.loop_triangles:
                    if t.material_index != mi: continue
                    tri = []; pg = me.polygons[t.polygon_index]; pc = (pg.center.x, -pg.center.y, pg.center.z); pn = (pg.normal.x, -pg.normal.y, pg.normal.z); ax, az = kx(pc[0]), kz(pc[2]); s_ = SW[sw[pg.index] - 1] if sw[pg.index] else None
                    for l in t.loops:
                        c = me.vertices[me.loops[l].vertex_index].co; nv = cn[l].vector; w = uv(n, mat, s_, pn, pc, (c.x, -c.y, c.z)); w = [round(w[0], 5), round(w[1], 5)]; k = (me.loops[l].vertex_index, round(nv.x, 2), round(nv.y, 2), round(nv.z, 2), w[0], w[1]); i = idx.get(k)
                        if i is None:
                            i = idx[k] = len(pos) // 3; pos += SP((c.x, -c.y, c.z)); ns = Vector((nv.x / ax, -nv.y / wy, nv.z / az)).normalized(); nor += [round(ns.x, 3), round(ns.y, 3), round(ns.z, 3)]; uvs += w
                        tri.append(i)
                    ind += [tri[0], tri[2], tri[1]]           # Y is turned over: so is the winding
                if not ind: continue
                name = n if mat == 'paint' else n + '_' + mat; fn = '%s_%s.json' % (lod, name)
                json.dump({'positions': pos, 'normals': nor, 'uvs': uvs, 'indices': ind}, open(os.path.join(out_dir, fn), 'w'), separators=(',', ':'))
                ent = {'name': name, 'file': fn, 'mat': mat if texture or mat != 'painted' else 'dark', 'tris': len(ind) // 3}
                if ob['hinge']: ent['hinge'] = ob['hinge']
                if n in SOCKETS: ent['socket'] = SOCKETS[n]
                if lod == 'race' and n in SOCKETS: doc['sockets'][SOCKETS[n]]['parts'].append(name)
                (doc['parts'] if lod == 'race' else doc['close']['parts']).append(ent); budget[n] = budget.get(n, 0) + len(ind) // 3
        doc['budget'][lod] = dict(budget, total=sum(budget.values()))
    if wheels:
        rows = wheels(out_dir, doc['hubs']); doc['sockets']['wheels'] = {'object': 'wheels', 'parts': [r['name'] for r in rows['race']]}
        for lod in ('race', 'close'): (doc['parts'] if lod == 'race' else doc['close']['parts']).extend(rows[lod]); doc['budget'][lod]['wheels'] = sum(r['tris'] for r in rows[lod])          # counted apart from the shell's total
    if interior:
        rows, meta = interior(out_dir, lambda q: tuple(SP(q))); doc['interior'] = meta
        for r in rows['race']:
            if r.get('socket'): doc['sockets'].setdefault(r['socket'], {'object': r['socket'], 'parts': []})['parts'].append(r['name'])          # the trim over the body's inside has none: it is the chassis's
        for lod in ('race', 'close'): (doc['parts'] if lod == 'race' else doc['close']['parts']).extend(rows[lod]); doc['budget'][lod]['interior'] = sum(r['tris'] for r in rows[lod])          # counted apart, as the wheels
    if texture: doc['texture'] = texture
    keep = {p['file'] for p in doc['parts'] + doc['close']['parts']} | {'car.json', texture}
    for fn in os.listdir(out_dir):
        if fn not in keep and (fn.startswith('race_') or fn.startswith('close_')): os.remove(os.path.join(out_dir, fn))          # part files of an older split
    json.dump(doc, open(os.path.join(out_dir, 'car.json'), 'w'), indent=1); return doc
