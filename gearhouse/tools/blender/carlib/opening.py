# Openings cut in a panel (docs/systems/139 §4 `opening.py`, the method of docs/systems/129 §4): the panel's skin is
# given a back, prisms with rounded outlines are cut out of it (Blender's exact boolean), and the prisms' own sides
# and ends stay as the opening's walls and floor, in their materials. Then the mouths' edges are chamfered and the
# back dropped. An outline is drawn in a view's plane (front or rear view: (y, z); side view: (x, z)) and thrown onto
# the skin along that view's direction, so the numbers are the ones read off a square-on drawing or photograph.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from carlib.body import MATERIALS, mat_layer, cn_layer, material

SLOTS = MATERIALS + ['_back']
def rounded(corners, segs=2):
    """corners (a, b, radius) of a convex outline, anticlockwise or clockwise; each corner an arc of `segs` pieces"""
    out = []; n = len(corners)
    for i, (s, z, r) in enumerate(corners):
        p = Vector((s, z)); a = (Vector(corners[i - 1][:2]) - p).normalized(); b = (Vector(corners[(i + 1) % n][:2]) - p).normalized()
        if r <= 0: out.append((s, z)); continue
        half = a.angle(b) / 2; dist = r / math.tan(half); c = p + (a + b).normalized() * (r / math.sin(half)); p0, p1 = p + a * dist - c, p + b * dist - c
        a0 = math.atan2(p0.y, p0.x); da = math.atan2(p1.y, p1.x) - a0; da = (da + math.pi) % (2 * math.pi) - math.pi
        for q in range(segs + 1): t = a0 + da * q / segs; out.append((c.x + r * math.cos(t), c.y + r * math.sin(t)))
    return out
def rect(a0, a1, b0, b1, r): return [(a0, b0, r), (a1, b0, r), (a1, b1, r), (a0, b1, r)]
def circle(a, b, r, n=14): return [(a + r * math.cos(2 * math.pi * k / n), b + r * math.sin(2 * math.pi * k / n)) for k in range(n)]

VIEW = {'front': (Vector((1, 0, 0)), lambda a, b, t: Vector((t, a, b))), 'rear': (Vector((-1, 0, 0)), lambda a, b, t: Vector((t, a, b))),
        'left': (Vector((0, -1, 0)), lambda a, b, t: Vector((a, t, b))), 'right': (Vector((0, 1, 0)), lambda a, b, t: Vector((a, t, b)))}
def _indexed(bm, name):
    """a bmesh as an object whose material slots are the fixed list (so two objects' faces keep their materials through a boolean)"""
    L = mat_layer(bm)
    for f in bm.faces: f.material_index = SLOTS.index(f[L].decode() or 'paint')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for n in SLOTS: me.materials.append(material(n) if n != '_back' else None)
    return ob
class Cutter:
    def __init__(s, skin):
        """skin: the panel's bmesh (both sides of the car, open at its edges)"""
        s.skin = skin; s.tree = BVHTree.FromBMesh(skin); s.sets = [bmesh.new()]; s.outlines = []
    def hit(s, view, a, b):
        d, at = VIEW[view]; o = at(a, b, 0) - d * 9000 + Vector((2340 if view in ('front', 'rear') else 0, 0, 0)) * 0
        o = at(a, b, 0); o = o - d * 9000 + (Vector((2300, 0, 0)) if view in ('front', 'rear') else Vector((0, 0, 0)))
        h = s.tree.ray_cast(o, d)[0]; return h
    def add(s, view, outline, depth, wall='trim_black', floor='trim_black', follow=False, mirror=True, new_set=False, kind=None, name=''):
        """a prism through the skin where the outline (in the view's plane) falls on it, `depth` deep; follow: its floor
        runs with the skin, else it is flat (square to the view). mirror: the other side's too. new_set: cut after the
        prisms before it (an opening inside an opening). -> the outline's points on the skin"""
        if new_set: s.sets.append(bmesh.new())
        cb = s.sets[-1]; L = mat_layer(cb); d, at = VIEW[view]; res = None
        for sg in ((1, -1) if mirror else (1,)):
            if view in ('front', 'rear'): ol = [(a * sg, b) for a, b in outline]; dd = d
            else: ol = list(outline); dd = d * sg
            vw = view if sg > 0 or view in ('front', 'rear') else ('right' if view == 'left' else 'left')
            hits = [s.hit(vw, a, b) for a, b in ol]; good = [h for h in hits if h is not None]
            if not good: continue
            mean = sum((h.dot(dd) for h in good)) / len(good); pts = [h if h is not None else VIEW[vw][1](a, b, 0) + dd * (mean - VIEW[vw][1](a, b, 0).dot(dd)) for h, (a, b) in zip(hits, ol)]
            deep = max(p.dot(dd) for p in pts) + depth; top = [cb.verts.new(p - dd * 80) for p in pts]; bot = [cb.verts.new(p + (dd * depth if follow else dd * (deep - p.dot(dd)))) for p in pts]; n = len(pts); fs = []
            for i in range(n): f = cb.faces.new([top[i], top[(i + 1) % n], bot[(i + 1) % n], bot[i]]); f[L] = wall.encode(); fs.append(f)
            f = cb.faces.new(top); f[L] = wall.encode(); fs.append(f); f = cb.faces.new(bot[::-1]); f[L] = floor.encode(); fs.append(f)
            bmesh.ops.recalc_face_normals(cb, faces=fs)
            if kind: s.outlines.append(dict(kind=kind, part=name, mirror='none', pts=[tuple(round(c, 1) for c in p) for p in pts], closed=True))
            if sg > 0: res = pts
        return res
    def cut(s, thick=140.0, back=None, chamfer=4.0, skin_mats=('paint', 'trim_black', 'paint2')):
        """-> the skin with its openings (a new bmesh). back: the direction the skin is thickened in (default: against its normals)"""
        bm = s.skin.copy(); bm.normal_update(); L = mat_layer(bm); outer = list(bm.faces); E = [e for e in bm.edges if len(e.link_faces) == 1]
        tw = {v: bm.verts.new(v.co + (back(v) if back else -v.normal) * thick) for v in list(bm.verts)}
        for f in outer: nf = bm.faces.new([tw[v] for v in reversed(f.verts)]); nf[L] = b'_back'
        for e in E:
            a, b = e.verts; nf = bm.faces.new([a, b, tw[b], tw[a]]); nf[L] = b'_back'
        bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f[L] == b'_back'])
        body = _indexed(bm, 'cut_body'); bm.free()
        for cb in s.sets:
            if not len(cb.faces): continue
            c = _indexed(cb, 'cutter'); m = body.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c
            bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(c)
        out = bmesh.new(); out.from_mesh(body.data); bpy.data.objects.remove(body); Lo = mat_layer(out); cn_layer(out)
        for f in out.faces: f[Lo] = SLOTS[f.material_index].encode(); f.smooth = True
        bmesh.ops.delete(out, geom=[f for f in out.faces if f[Lo] == b'_back'], context='FACES'); bmesh.ops.remove_doubles(out, verts=out.verts[:], dist=0.02)
        if chamfer > 0:
            sk = {m.encode() for m in skin_mats}
            def mouth(e):
                if len(e.link_faces) != 2: return False
                a, b = (f[Lo] for f in e.link_faces); return (a in sk) != (b in sk) or (a in sk and b in sk and a != b and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.6)
            ed = [e for e in out.edges if mouth(e)]
            if ed: bmesh.ops.bevel(out, geom=ed, offset=chamfer, offset_type='OFFSET', segments=1, profile=0.5, affect='EDGES', clamp_overlap=True, material=-1)
            for f in out.faces: f.smooth = True
        out.normal_update(); return out
