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
        s.skin = skin; s.tree = BVHTree.FromBMesh(skin); s.sets = []; s.outlines = []; s.cups = bmesh.new(); s.THICK = 16.0
    def hit(s, view, a, b):
        d, at = VIEW[view]; o = at(a, b, 0) - d * 9000 + Vector((2340 if view in ('front', 'rear') else 0, 0, 0)) * 0
        o = at(a, b, 0); o = o - d * 9000 + (Vector((2300, 0, 0)) if view in ('front', 'rear') else Vector((0, 0, 0)))
        h = s.tree.ray_cast(o, d)[0]; return h
    def add(s, view, outline, depth, wall='trim_black', floor='trim_black', follow=False, mirror=True, new_set=False, kind=None, name=''):
        """a prism through the skin where the outline (in the view's plane) falls on it, `depth` deep; follow: its floor
        runs with the skin, else it is flat (square to the view). mirror: the other side's too. new_set: cut after the
        prisms before it (an opening inside an opening). -> the outline's points on the skin"""
        d, at = VIEW[view]; res = None
        for sg in ((1, -1) if mirror else (1,)):
            cb = bmesh.new(); s.sets.append(cb); L = mat_layer(cb)          # every prism is cut on its own
            if view in ('front', 'rear'): ol = [(a * sg, b) for a, b in outline]; dd = d
            else: ol = list(outline); dd = d * sg
            vw = view if sg > 0 or view in ('front', 'rear') else ('right' if view == 'left' else 'left')
            hits = [s.hit(vw, a, b) for a, b in ol]; good = [h for h in hits if h is not None]
            if not good: continue
            mean = sum((h.dot(dd) for h in good)) / len(good); pts = [h if h is not None else VIEW[vw][1](a, b, 0) + dd * (mean - VIEW[vw][1](a, b, 0).dot(dd)) for h, (a, b) in zip(hits, ol)]
            dep = sorted(p.dot(dd) for p in pts); med = dep[len(dep) // 2]
            pts = [p if abs(p.dot(dd) - med) < 70 else p + dd * (med - p.dot(dd)) for p in pts]          # a ray that slipped past the skin's edge onto something far behind: held at the others' depth
            deep = max(p.dot(dd) for p in pts) + depth; near = min(p.dot(dd) for p in pts) - 80; top = [cb.verts.new(p + dd * (near - p.dot(dd))) for p in pts]; bot = [cb.verts.new(p + (dd * depth if follow else dd * (deep - p.dot(dd)))) for p in pts]; n = len(pts); fs = []          # (both ends flat: a cap that follows the skin can fold over itself)
            for i in range(n): f = cb.faces.new([top[i], top[(i + 1) % n], bot[(i + 1) % n], bot[i]]); f[L] = wall.encode(); fs.append(f)
            f = cb.faces.new(top[::-1]); f[L] = wall.encode(); fs.append(f); f = cb.faces.new(bot); f[L] = floor.encode(); fs.append(f)          # (wound as one closed solid)
            vol = 0.0
            for f in fs:
                vs = [v.co for v in f.verts]
                for i in range(1, len(vs) - 1): vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6
            if vol < 0: bmesh.ops.reverse_faces(cb, faces=fs)          # every prism a solid facing out (an inside-out one would cut away everything else)
            if True:          # the opening's own walls and floor, from inside the skin's thickness down (a shallow step's too: the cut alone leaves its floor to the solver)
                cu = s.cups; Lc = mat_layer(cu); a = [cu.verts.new(p + dd * min(9.0, depth * 0.4)) for p in pts]; bb = [cu.verts.new(v.co) for v in bot]; cf = []
                for i in range(n): f = cu.faces.new([a[i], a[(i + 1) % n], bb[(i + 1) % n], bb[i]]); f[Lc] = wall.encode(); cf.append(f)
                f = cu.faces.new(bb[::-1]); f[Lc] = floor.encode(); cf.append(f); cen = sum((v.co for v in bb), Vector()) / n
                for f in cf:
                    f.normal_update(); f.smooth = False
                    if f.normal.dot((cen - dd * depth * 0.5) - f.calc_center_median()) < 0: f.normal_flip()          # they face into the opening
            if kind: s.outlines.append(dict(kind=kind, part=name, mirror='none', pts=[tuple(round(c, 1) for c in p) for p in pts], closed=True))
            if sg > 0: res = pts
        return res
    def cut(s, back=None, chamfer=4.0, skin_mats=('paint', 'trim_black', 'paint2')):
        """-> the skin with its openings (a new bmesh). back: the direction the skin is thickened in (default: against its normals)"""
        bm = s.skin.copy(); bm.normal_update(); L = mat_layer(bm); outer = list(bm.faces); E = [e for e in bm.edges if len(e.link_faces) == 1]
        tw = {v: bm.verts.new(v.co + (back(v) if back else -v.normal) * s.THICK) for v in list(bm.verts)}
        for f in outer: nf = bm.faces.new([tw[v] for v in reversed(f.verts)]); nf[L] = b'_back'
        for e in E:
            a, b = e.verts; nf = bm.faces.new([a, b, tw[b], tw[a]]); nf[L] = b'_back'
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.01); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        print('  cutter: solid', len(bm.faces), 'faces, open edges', sum(1 for e in bm.edges if len(e.link_faces) != 2), 'volume', round(bm.calc_volume(signed=True) / 1e6, 1))
        body = _indexed(bm, 'cut_body'); bm.free(); print('   body area before', round(sum(p.area for p in body.data.polygons) / 1e4))
        area = lambda: sum(p.area for p in body.data.polygons)
        for cb in s.sets:
            for attempt in (0, 1, 2, 3):          # the exact solver, the prism as built and turned inside out; then the float solver (the exact one returns nothing on some prisms)
                keep = body.data.copy(); a0 = area(); c = _indexed(cb, 'cutter'); m = body.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT' if attempt < 2 else 'FLOAT'; m.object = c
                bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(c)
                a1 = area()
                if len(body.data.polygons) and a1 > 0.6 * a0: break
                body.data = keep; bmesh.ops.reverse_faces(cb, faces=cb.faces[:])          # an inside-out prism cuts away everything else: turned, and cut again
                if attempt == 3: print('  opening: a prism failed to cut (area', round(a0 / 1e4), '->', round(a1 / 1e4), ')')
        out = bmesh.new(); out.from_mesh(body.data); bpy.data.objects.remove(body); Lo = mat_layer(out); cn_layer(out)
        import collections; print('  after cut:', collections.Counter(SLOTS[f.material_index] for f in out.faces))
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
        # the cut leaves the skin's faces in slivers round every opening: faces lying in one plane (within 1.5 degrees) are made one again
        bmesh.ops.dissolve_limit(out, angle_limit=math.radians(1.5), verts=out.verts[:], edges=out.edges[:], delimit={'MATERIAL'})
        from carlib.body import join
        join(out, s.cups); out.normal_update(); return out
