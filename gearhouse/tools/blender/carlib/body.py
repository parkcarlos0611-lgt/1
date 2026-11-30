# The body library of the Blender-first cars (docs/systems/139 §4, 117 §27): a whole car's body built from lines traced
# off a blueprint. The surface is a grid: its rows run across the car at stations (a row may be sheared to follow a
# traced cut line), its columns are the car's long feature lines (each a traced curve: its height from the side view,
# its distance out from the plan). Panels are regions of that grid, split into objects with real gaps and return
# flanges; a door is an assembly (outer skin, shut faces, inner skin, frame, glass, seal, card); the body's openings get
# jambs; pillars and roof are closed volumes (outer skin, returns at each opening, inner trim).
# Everything is in the CAR's axes as numbers (mm: x from the nose back, y out from the centre line, z up) and is kept
# so in Blender (as tools/blender/n33_bumper.py does): the half y >= 0 is built, the other mirrored.
import bpy, bmesh, math, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from mathutils import Vector

from carlib.curves import Curve, swap, branch, sstep as smoothstep, lerp

# ---------------------------------------------------------------------------------------------------- the grid body
class GridBody:
    """rows x columns of points (mm); cells tagged with a panel name (None: no face); points at the same place are one"""
    def __init__(s): s.bm = bmesh.new(); s.keys = {}; s.tag = s.bm.faces.layers.string.new('panel'); s.cn = s.bm.loops.layers.float_vector.new('cn'); s.V = None
    def vert(s, p):
        k = (round(p[0] * 5), round(p[1] * 5), round(p[2] * 5)); v = s.keys.get(k)
        if v is None: v = s.bm.verts.new(p); s.keys[k] = v
        return v
    def face(s, pts, tag, flip=False):
        vs = []
        for p in pts:
            v = p if isinstance(p, bmesh.types.BMVert) else s.vert(p)
            if v not in vs: vs.append(v)
        if len(vs) < 3: return None
        if flip: vs.reverse()
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f[s.tag] = tag.encode(); f.smooth = True; return f
    def grid(s, P, tag_of, flip=False, N=None):
        """P[i][j]: points; tag_of(i, j): the cell's panel name or None. Rows run toward the tail, columns outward and
        down the side, so a cell's corners in order (i, j), (i+1, j), (i+1, j+1), (i, j+1) face outward. N: the cells'
        corner shading normals (surface.grid_normals), kept on the face corners (layer 'cn')"""
        for i in range(len(P) - 1):
            for j in range(len(P[0]) - 1):
                t = tag_of(i, j)
                if not t: continue
                q = [tuple(P[i][j]), tuple(P[i + 1][j]), tuple(P[i + 1][j + 1]), tuple(P[i][j + 1])]; f = s.face(q, t, flip)
                if f is None or N is None: continue
                for l in f.loops:
                    c = l.vert.co; k = min(range(4), key=lambda k: (c.x - q[k][0]) ** 2 + (c.y - q[k][1]) ** 2 + (c.z - q[k][2]) ** 2); v = N[i][j][k]
                    if v is not None: l[s.cn] = (float(v[0]), float(v[1]), float(v[2]))
    def faces(s, *tags): t = {x.encode() for x in tags}; return [f for f in s.bm.faces if f[s.tag] in t]
    def tags(s): return sorted({f[s.tag].decode() for f in s.bm.faces})

def sweep_profile(outline, profile, n_of=None):
    """a bumper-like skin: a profile (inset d from the outline's outermost face, height z) carried along a plan
    outline (points (x, y) from the centre line round the corner), inset along the outline's normal in plan.
    -> rows[k][m]: outline station k, profile point m"""
    O = [Vector((x, y, 0)) for x, y in outline]; rows = []
    for k, o in enumerate(O):
        t = (O[min(k + 1, len(O) - 1)] - O[max(k - 1, 0)]).normalized(); n = Vector((t.y, -t.x, 0))          # inward normal (toward the car's middle)
        if k == 0: n = Vector((1, 0, 0)) if n.x >= 0 else Vector((-1, 0, 0))                                    # square to the centre line
        rows.append([(o.x + n.x * d, o.y + n.y * d, z) for d, z in profile])
    return rows

# ---------------------------------------------------------------------------------------------------- panel operations
def boundary_loops(bm, faces=None):
    """the open edges (of `faces`, or of the mesh) as ordered loops of verts: [(verts, closed)]"""
    fs = set(faces) if faces is not None else None
    def is_b(e):
        if fs is None: return len(e.link_faces) == 1
        return sum(1 for f in e.link_faces if f in fs) == 1
    E = [e for e in (bm.edges if fs is None else {e for f in fs for e in f.edges}) if is_b(e)]; nb = {}
    for e in E:
        a, b = e.verts; nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    seen = set(); loops = []
    for v0 in sorted(nb, key=lambda v: len(nb[v]) != 1):
        if v0 in seen: continue
        loop = [v0]; seen.add(v0); cur = v0
        while True:
            nx = [w for w in nb[cur] if w not in seen]
            if not nx: break
            cur = nx[0]; loop.append(cur); seen.add(cur)
        loops.append((loop, len(loop) > 2 and loop[0] in nb[loop[-1]]))
    return loops
def inward(bm, faces, v, e_pred=None):
    """at a boundary vert of a face set: the unit direction in the surface pointing into the set, and the scale that
    keeps a constant inset width at a corner (1 / sin of half the corner)"""
    fs = set(faces); es = [e for e in v.link_edges if sum(1 for f in e.link_faces if f in fs) == 1 and (e_pred is None or e_pred(e))]
    if not es: return None, 0
    d = Vector((0, 0, 0))
    for e in es:
        f = next(f for f in e.link_faces if f in fs); t = (e.verts[1].co - e.verts[0].co).normalized(); n = f.normal.cross(t)
        if n.dot(f.calc_center_median() - (e.verts[0].co + e.verts[1].co) / 2) < 0: n = -n
        d += n.normalized()
    l = d.length
    if l < 1e-6: return None, 0
    return d / l, min(3.0, len(es) / l)
def _inward_w(fs, v, e_pred, wf):
    """at a boundary vert: the move that sets each of its boundary edges in by that edge's own width wf(edge) (the two
    edges' offset lines met in the surface; one edge: straight in)"""
    es = [e for e in v.link_edges if sum(1 for f in e.link_faces if f in fs) == 1 and (e_pred is None or e_pred(e))]
    if not es: return None
    ns = []
    for e in es[:2]:
        f = next(f for f in e.link_faces if f in fs); t = (e.verts[1].co - e.verts[0].co).normalized(); n = f.normal.cross(t).normalized()
        if n.dot(f.calc_center_median() - (e.verts[0].co + e.verts[1].co) / 2) < 0: n = -n
        ns.append((n, float(wf(e))))
    if len(ns) == 1: return ns[0][0] * ns[0][1]
    (n1, w1), (n2, w2) = ns; c = n1.dot(n2)
    if 1 - c * c < 1e-4: return (n1 + n2).normalized() * ((w1 + w2) / 2)
    a = (w1 - c * w2) / (1 - c * c); b = (w2 - c * w1) / (1 - c * c); d = n1 * a + n2 * b
    m = 3.0 * max(w1, w2)
    return d if d.length <= m else d.normalized() * m
def shrink(bm, faces, w, e_pred=None):
    """the face set's boundary pulled in along the surface by w (half a panel gap); only edges passing e_pred. w may be
    a function of the boundary edge (a seal wider along one side): each edge then set in by its own width"""
    fs = list(faces); mv = {}
    bm.normal_update()
    if callable(w):
        fset = set(fs)
        for f in fs:
            for v in f.verts:
                if v in mv: continue
                d = _inward_w(fset, v, e_pred, w)
                if d is not None: mv[v] = d
        for v, d in mv.items(): v.co += d
        return list(mv)
    for f in fs:
        for v in f.verts:
            if v in mv: continue
            d, k = inward(bm, fs, v, e_pred)
            if d is not None: mv[v] = d * (w * k)
    for v, d in mv.items(): v.co += d
    return list(mv)
def extrude_boundary(bm, edges, move, tag_layer=None, tag=None, mat=None):
    """the edges extruded as a flange: each new vert moved by move(old vert) (a Vector); -> (new faces, new edges)"""
    r = bmesh.ops.extrude_edge_only(bm, edges=edges); nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]; nf = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]; ne = [g for g in r['geom'] if isinstance(g, bmesh.types.BMEdge) and all(v in set(nv) for v in g.verts)]
    for v in nv: v.co += move(v)
    for f in nf:
        f.smooth = True
        if tag_layer is not None and tag is not None: f[tag_layer] = tag.encode()
        if mat is not None: f.material_index = mat
    return nf, ne
def outline(bm, pred=None):
    """the mesh's open edges (passing pred) as smooth-running polylines: [(points, closed)]. A panel's outline read
    before its flange is made is the drawn panel line: it lies on the finished surface's own edge loop"""
    E = [e for e in bm.edges if len(e.link_faces) == 1 and (pred is None or pred(e))]; nb = {}
    for e in E:
        a, b = e.verts; nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    seen = set(); out = []
    for v0 in sorted(nb, key=lambda v: len(nb[v]) != 1):
        if v0 in seen: continue
        loop = [v0]; seen.add(v0); cur = v0
        while True:
            nx = [w for w in nb[cur] if w not in seen]
            if not nx: break
            cur = nx[0]; loop.append(cur); seen.add(cur)
        if len(loop) > 1: out.append(([tuple(round(c, 1) for c in v.co) for v in loop], len(loop) > 2 and loop[0] in nb[loop[-1]]))
    return out
def open_edges(bm, pred=None): return [e for e in bm.edges if len(e.link_faces) == 1 and (pred is None or pred(e))]

MATERIALS = ['paint', 'paint2', 'chrome', 'glass', 'glass_tint', 'rubber', 'trim_black', 'trim_satin', 'lamp_lens', 'lamp_house', 'glow', 'carbon', 'mesh', 'mirror', 'metal', 'tyre', 'interior_trim', 'interior_door', 'interior_head']
SWATCH = {'paint': '#ffffff', 'paint2': '#d8d8d8', 'chrome': '#d4d8dc', 'glass': '#1b2227', 'glass_tint': '#12171b', 'rubber': '#0c0c0d', 'trim_black': '#141416', 'trim_satin': '#3a3b3f', 'lamp_lens': '#c8ccd0', 'lamp_house': '#101012', 'glow': '#ffd9a0', 'carbon': '#1a1b1e',
          'mesh': '#0a0a0b', 'mirror': '#aab4bd', 'metal': '#6a6d72', 'tyre': '#0e0e0f', 'interior_trim': '#2a2b30', 'interior_door': '#232428', 'interior_head': '#3b3c41'}

class Car:
    """the car as named objects; each a bmesh in the car's numbers, with a material slot name per face (layer 'mat'),
    a hinge group, and whether it is mirrored to the other side at export"""
    def __init__(s): s.parts = {}; s.hinges = []; s.meta = {}; s.lines = []
    def add(s, name, bm, group='', mirror='weld'):
        """mirror: 'weld' (a centre part: its other half joined on), 'pair' (a left part with a right twin), 'none'"""
        s.parts[name] = dict(bm=bm, group=group, mirror=mirror); return bm
    def new(s, name, group='', mirror='weld'):
        bm = bmesh.new(); bm.faces.layers.string.new('mat'); return s.add(name, bm, group, mirror)

def mat_layer(bm): return bm.faces.layers.string.get('mat') or bm.faces.layers.string.new('mat')
def set_mat(bm, faces, name):
    assert name in MATERIALS, name; L = mat_layer(bm)
    for f in faces: f[L] = name.encode()
def cn_layer(bm, make=True): return bm.loops.layers.float_vector.get('cn') or (bm.loops.layers.float_vector.new('cn') if make else None)
def take(faces, mat="paint", src=None):
    """the faces copied out of a bmesh into a new one (their verts kept welded), with a material; src: the bmesh they
    come from, to carry their corner shading normals (layer 'cn') along"""
    bm = bmesh.new(); L = mat_layer(bm); C = cn_layer(bm); Cs = cn_layer(src, False) if src is not None else None; vm = {}
    for f in faces:
        vs = []
        for v in f.verts:
            if v not in vm: vm[v] = bm.verts.new(v.co)
            vs.append(vm[v])
        try: nf = bm.faces.new(vs)
        except ValueError: continue
        nf.smooth = True; nf[L] = mat.encode()
        if Cs is not None:
            for l0, l1 in zip(f.loops, nf.loops): l1[C] = l0[Cs]
    bm.normal_update(); return bm
def join(dst, src):
    """src's faces added to dst (no welding)"""
    Ld, Ls = mat_layer(dst), mat_layer(src); Cd, Cs = cn_layer(dst), cn_layer(src, False); vm = {}; out = []
    for f in src.faces:
        vs = []
        for v in f.verts:
            if v not in vm: vm[v] = dst.verts.new(v.co)
            vs.append(vm[v])
        try: nf = dst.faces.new(vs)
        except ValueError: continue
        nf.smooth = f.smooth; nf[Ld] = f[Ls]; out.append(nf)
        if Cs is not None:
            for l0, l1 in zip(f.loops, nf.loops): l1[Cd] = l0[Cs]
    return out
def flange(bm, depth, mat='paint', pred=None, direction=None, lip=0.0, lip_mat=None):
    """a return flange on the mesh's open edges (passing pred): pushed in by depth against the surface normal (or along
    direction(vert)); then, if lip, a second band turned into the opening by lip (a seal's seat). -> the last open edges"""
    bm.normal_update(); E = open_edges(bm, pred)
    if not E: return []
    fs = set(bm.faces); nrm = {}
    for e in E:
        for v in e.verts:
            if v not in nrm:
                n = Vector((0, 0, 0))
                for f in v.link_faces: n += f.normal
                nrm[v] = n.normalized()
    src = {}
    r = bmesh.ops.extrude_edge_only(bm, edges=E); nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]; nf = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
    old = {tuple(round(c, 3) for c in v.co): v for v in nrm}
    for v in nv:
        o = old[tuple(round(c, 3) for c in v.co)]; src[v] = o; v.co += (direction(o) if direction else -nrm[o]) * depth
    set_mat(bm, nf, mat)
    for f in nf: f.smooth = True
    ne = [e for e in bm.edges if len(e.link_faces) == 1 and all(v in src for v in e.verts)]
    if lip:
        bm.normal_update(); mv = {}
        for v in src:
            d, k = inward(bm, nf, v, lambda e: e in set(ne)); mv[v] = d * (-lip * k) if d is not None else Vector((0, 0, 0))          # away from the flange's faces: into the opening
        r = bmesh.ops.extrude_edge_only(bm, edges=ne); nv2 = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]; nf2 = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
        o2 = {tuple(round(c, 3) for c in v.co): v for v in src}
        for v in nv2: v.co += mv[o2[tuple(round(c, 3) for c in v.co)]]
        set_mat(bm, nf2, lip_mat or mat)
        for f in nf2: f.smooth = True
        ne = [e for e in bm.edges if len(e.link_faces) == 1 and all(v in set(nv2) for v in e.verts)]
    return ne
def glass_and_seal(src_faces, seal=14.0, recess=4.0, thick=4.0, glass='glass', seal_mat='rubber', e_pred=None, src=None):
    """a pane in an opening of the grid: the opening's faces copied, their edge pulled in by the seal's width and the
    pane sunk by recess; the seal is the band from the opening's edge down to the pane. -> (glass bmesh, seal bmesh)"""
    g = take(src_faces, glass, src); g.normal_update(); rim0 = {v: v.co.copy() for v in g.verts if any(len(e.link_faces) == 1 for e in v.link_edges)}
    nrm = {v: v.normal.copy() for v in g.verts}
    shrink(g, list(g.faces), seal, e_pred)
    for v in g.verts: v.co -= nrm[v] * recess
    s = bmesh.new(); L = mat_layer(s)
    for e in [e for e in g.edges if len(e.link_faces) == 1]:
        a, b = e.verts
        if a not in rim0 or b not in rim0 or (rim0[a] - a.co).length < 0.5 and (rim0[b] - b.co).length < 0.5: continue
        f = e.link_faces[0]; q = [s.verts.new(rim0[a]), s.verts.new(rim0[b]), s.verts.new(b.co), s.verts.new(a.co)]
        nf = s.faces.new(q); nf.normal_update()
        if nf.normal.dot(f.normal) < 0: nf.normal_flip()
        nf[L] = seal_mat.encode(); nf.smooth = True
    bmesh.ops.remove_doubles(s, verts=s.verts, dist=0.05)
    if thick:           # the pane's inner face: a real sheet
        tw = {v: g.verts.new(v.co - nrm[v] * thick) for v in list(g.verts)}; Lg = mat_layer(g)
        for f in list(g.faces):
            nf = g.faces.new([tw[v] for v in reversed(f.verts)]); nf.smooth = True; nf[Lg] = glass.encode()
    return g, s
def solid(bm, thick, inner_mat, rim_mat=None, direction=None, rim_pred=None):
    """a skin given an inner face `thick` behind it (against its normals, or along direction(vert)) and a rim joining
    the two at its open edges (those passing rim_pred): a closed volume where the skin's edge is all rim"""
    bm.normal_update(); L = mat_layer(bm); outer = list(bm.faces); nrm = {v: v.normal.copy() for v in bm.verts}; E = open_edges(bm); twin = {}
    for v in list(bm.verts): twin[v] = bm.verts.new(v.co + (direction(v) if direction else -nrm[v]) * thick)
    for f in outer:
        nf = bm.faces.new([twin[v] for v in reversed(f.verts)]); nf.smooth = True; nf[L] = inner_mat.encode()
    for e in E:
        if rim_pred is not None and not rim_pred(e): continue
        a, b = e.verts; f = e.link_faces[0]; nf = bm.faces.new([a, b, twin[b], twin[a]]); nf.normal_update()
        c = nf.calc_center_median() - f.calc_center_median()
        if nf.normal.dot(c) < 0: nf.normal_flip()
        nf.smooth = True; nf[L] = (rim_mat or inner_mat).encode()
    return twin

# ---------------------------------------------------------------------------------------------------- objects, finish
def mirrored(bm, weld=True):
    """the half joined to its mirror image in y (welded on the centre line if weld)"""
    out = bm.copy(); L = mat_layer(out); C = cn_layer(out); src = list(out.faces); vm = {}
    for f in src:
        vs = []
        for v in f.verts:
            if v not in vm: vm[v] = out.verts.new((v.co.x, -v.co.y, v.co.z))
            vs.append(vm[v])
        try: nf = out.faces.new(list(reversed(vs)))
        except ValueError: continue
        nf.smooth = f.smooth; nf[L] = f[L]; cn = {vm[l.vert]: l[C] for l in f.loops}
        for l in nf.loops: c = cn[l.vert]; l[C] = (c[0], -c[1], c[2])
    if weld: bmesh.ops.remove_doubles(out, verts=[v for v in out.verts if abs(v.co.y) < 0.3], dist=0.7)
    return out
def flipped(bm):
    """a left part's right twin"""
    out = bm.copy(); C = cn_layer(out)
    for v in out.verts: v.co.y = -v.co.y
    for f in out.faces:
        f.normal_flip()
        for l in f.loops: c = l[C]; l[C] = (c[0], -c[1], c[2])
    return out
def to_object(name, bm, sharp=32.0, weighted=True, crease_edges=None, tint=None):
    """a bmesh as a finished object: triangulated, edges sharper than `sharp` degrees split, face-weighted normals
    (flat panels stay flat, the narrow bands carry the turn: docs/systems/108)"""
    bm = bm.copy(); L = mat_layer(bm); names = sorted({f[L].decode() or 'paint' for f in bm.faces}); idx = {n: i for i, n in enumerate(names)}
    for f in bm.faces: f.material_index = idx[f[L].decode() or 'paint']
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for n in names: me.materials.append(material(n, (tint or {}).get(n)))
    me.set_sharp_from_angle(angle=math.radians(sharp))
    if weighted:
        w = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60; w.mode = 'FACE_AREA_WITH_ANGLE'
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='wn')
    at = me.attributes.get('cn')            # the grid's own shading normals win over the triangles' (surface.grid_normals)
    if at is not None and len(me.loops):
        cn = np.zeros(len(me.loops) * 3); at.data.foreach_get('vector', cn); cn = cn.reshape(-1, 3); use = (cn ** 2).sum(1) > 0.25
        if use.any():
            base = np.array([c.vector[:] for c in me.corner_normals]); base[use] = cn[use] / np.linalg.norm(cn[use], axis=1)[:, None]; me.normals_split_custom_set(base.tolist())
    ob['slots'] = json.dumps(names); return ob
_MATS = {}
PAINT = '#b9bdc3'
def hexc(h): return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))
def material(n, tint=None):
    """the preview material of a slot; tint: a colour for this part's use of it (a lamp zone's preview: the game takes the picture from the atlas)"""
    k = (n, tint)
    if k in _MATS: return _MATS[k]
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; col = hexc(tint or (PAINT if n == 'paint' else SWATCH[n]))
    b.inputs['Base Color'].default_value = col + (1,); b.inputs['Roughness'].default_value = 0.42 if n in ('paint', 'paint2') else 0.2 if n.startswith('glass') or n in ('chrome', 'mirror') else 0.8
    b.inputs['Metallic'].default_value = 0.9 if n in ('chrome', 'mirror') else 0.25 if n == 'paint' else 0.0
    _MATS[k] = m; return m
def build_objects(car, pose=None):
    """every part as objects (the paired parts twice); pose: {hinge group: degrees open}. -> {name: object}"""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    out = {}; from mathutils import Matrix
    for name, p in car.parts.items():
        if len(p['bm'].faces) == 0: continue
        tn = p.get('tint'); sh = p.get('sharp', 32.0)
        if p['mirror'] == 'weld': out[name] = to_object(name, mirrored(p['bm']), sh, tint=tn)
        elif p['mirror'] == 'pair':
            out[name + '_L'] = to_object(name + '_L', p['bm'], sh, tint=tn); out[name + '_R'] = to_object(name + '_R', flipped(p['bm']), sh, tint=tn)
        else: out[name] = to_object(name, p['bm'], sh, tint=tn)
    for h in car.hinges:
        ang = (pose or {}).get(h['group'], 0)
        if not ang: continue
        a, b = Vector(h['a']), Vector(h['b']); M = Matrix.Translation(a) @ Matrix.Rotation(math.radians(ang), 4, (b - a).normalized()) @ Matrix.Translation(-a)
        for name, o in out.items():
            base = name[:-2] if name.endswith(('_L', '_R')) else name; p = car.parts.get(base)
            g = p['group'] + (name[-2:] if p['mirror'] == 'pair' else '') if p and p['group'] else ''
            if g == h['group']: o.matrix_world = M
    return out
def tri_counts(objs):
    c = {}
    for n, o in objs.items(): o.data.calc_loop_triangles(); c[n] = len(o.data.loop_triangles)
    return c

# ---------------------------------------------------------------------------------------------------- pictures
def set_camera(cam, W, H):
    """cam: {'persp': [ex, ey, ez, yaw, pitch, roll, log focal px]} (tools/ref/n33_v4_gate.ts's cameras, the car's
    numbers) or {'ortho': (forward, at, mm across)}"""
    from mathutils import Matrix
    sc = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.type in ('CAMERA', 'LIGHT')]: bpy.data.objects.remove(o)
    cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co; cd.clip_start = 50; cd.clip_end = 60000
    if 'persp' in cam:
        ex, ey, ez, yaw, pitch, roll, lf = cam['persp']; f = math.exp(lf); fwd = Vector((math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch)))
        r0 = fwd.cross(Vector((0, 0, 1))).normalized(); u0 = r0.cross(fwd); cr, sr = math.cos(roll), math.sin(roll); right = r0 * cr + u0 * sr; up = u0 * cr - r0 * sr
        cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = f / cam.get('w', W) * 36; eye = Vector((ex, ey, ez))
    else:
        fwd, at, span = cam['ortho']; fwd = Vector(fwd).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized() if abs(fwd.z) < 0.99 else Vector((1, 0, 0)); up = right.cross(fwd)
        cd.type = 'ORTHO'; cd.ortho_scale = span; eye = Vector(at) - fwd * 20000
    M = Matrix((right, up, -fwd)).transposed().to_4x4(); M.translation = eye; co.matrix_world = M
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    return fwd, right, up
def render(out, cam, W, H, samples=12, light=(-0.35, -0.45, 0.82), flat=False):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 3
    sc.view_settings.view_transform = 'Standard'; sc.unit_settings.scale_length = 0.001; sc.render.film_transparent = False
    fwd, right, up = set_camera(cam, W, H)
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.80, 0.79, 0.75, 1); bg.inputs[1].default_value = 0.75
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = 2.4; ld.angle = math.radians(20); lo = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo)
    lv = (right * light[0] * -1 + up * light[2] - fwd * 0.6).normalized() if 'persp' in cam else Vector((-fwd.x * 0.5 + 0.2, -fwd.y * 0.5 - 0.3, 0.8)).normalized()
    lo.rotation_euler = lv.to_track_quat('Z', 'Y').to_euler()
    sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)

def render_ids(out, cam, W, H):
    """a flat picture in which every (object, material) has its own colour: its colour steps are the model's part and
    material edges (the lines laid over a photograph in a gate picture)"""
    import random
    sc = bpy.context.scene; keep = []; rnd = random.Random(7)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        for sl in o.material_slots:
            keep.append((sl, sl.material)); m = bpy.data.materials.new('id'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (rnd.random(), rnd.random(), rnd.random(), 1); o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs[0]); sl.material = m
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.view_settings.view_transform = 'Standard'; set_camera(cam, W, H); wbg = sc.world.node_tree.nodes['Background'].inputs[1].default_value; sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.0
    sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); sc.world.node_tree.nodes['Background'].inputs[1].default_value = wbg
    for sl, m in keep: sl.material = m
# ---------------------------------------------------------------------------------------------------- export
def export(car, objs, out_json, out_png, name):
    """the intermediate model in render/car/external.ts's part-file form (each triangle: material, corners, corner
    normals, corners on the picture), with the part and hinge tables beside it. The picture is a sheet of flat swatches,
    one per material slot (paint white: the game multiplies its colour in); atlas painting is a later stage"""
    from PIL import Image
    names = [m for m in MATERIALS]; n = len(names); cols = 8; cell = 16; rows = (n + cols - 1) // cols; im = Image.new('RGB', (cols * cell, rows * cell), (255, 255, 255)); uvc = {}
    for i, m in enumerate(names):
        cx, cy = i % cols, i // cols; c = tuple(int(SWATCH[m][k:k + 2], 16) for k in (1, 3, 5)); im.paste(c, (cx * cell, cy * cell, cx * cell + cell, cy * cell + cell))
        uvc[m] = ((cx + 0.5) / cols, 1 - (cy + 0.5) / rows)
    im.save(out_png); tris = []; parts = []
    for pn, o in objs.items():
        me = o.data; me.calc_loop_triangles(); cn = me.corner_normals; slots = json.loads(o['slots']); M = o.matrix_world; N = M.to_3x3(); t0 = len(tris)
        base = pn[:-2] if pn.endswith(('_L', '_R')) else pn; p = car.parts[base]; grp = p['group'] + (pn[-2:] if p['mirror'] == 'pair' and p['group'] else '')
        for t in me.loop_triangles:
            m = slots[t.material_index]; u, v = uvc[m]
            tris.append({'m': m, 'part': pn, 'p': [round(c, 1) for l in t.loops for c in (M @ me.vertices[me.loops[l].vertex_index].co)], 'n': [round(c, 3) for l in t.loops for c in (N @ cn[l].vector)], 'uv': [round(u, 4), round(v, 4)] * 3})
        parts.append({'name': pn, 'group': grp, 'materials': slots, 'tris': len(tris) - t0})
    doc = {'version': 0, 'car': name, 'units': 'mm', 'axes': 'x-back y-out z-up', 'texture': os.path.basename(out_png), 'parts': parts, 'hinges': car.hinges, 'meta': car.meta, 'lines': car.lines, 'tris': tris}
    json.dump(doc, open(out_json, 'w'), separators=(',', ':')); return doc
