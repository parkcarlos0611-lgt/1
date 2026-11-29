# Shared Blender helpers for the cars' interiors (docs/systems/119 section 15, 117): each cabin part is a coarse cage
# made by an operation (a loft of sections, a lathe, a sweep, a mirrored cage, an outline pushed to a depth) and then
# finished the same way everywhere: optional subdivision with creases, a bevel on every hard edge (the narrow edge band
# of docs/systems/108), sharp edges by angle and weighted normals, so the flat faces stay flat and the edges read crisp
# and soft. A cabin is exported as triangles with their own corner normals, by named part with a colour, a gloss, a
# material kind and the bone it rides on; the dials' places and the drawn seams go with it.
# Everything here is written in the CAR's axes (mm: x from the nose back, y to the car's left, z up). The car's axes
# are left-handed, so a point is mirrored in y on its way into Blender (C) and back on its way out.
#   <venv>/bin/python tools/blender/<car>_cabin.py ...      (pip install bpy; see docs/systems/129)
import bpy, bmesh, math, json, os
from mathutils import Vector

RACE = {'on': False}                          # the race model: one bevel segment, one subdivision level less, fewer sides
def lod(close, race): return race if RACE['on'] else close
def C(p): return Vector((p[0], -p[1], p[2]))
def hexc(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
def unit(v): v = Vector(v); return v.normalized()
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vmul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def lerp(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))

class Frame:
    """a frame of the car: o + a x + b y + c z"""
    def __init__(s, o, x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1)): s.o, s.x, s.y, s.z = tuple(o), tuple(x), tuple(y), tuple(z)
    def at(s, p): return tuple(s.o[i] + s.x[i] * p[0] + s.y[i] * p[1] + s.z[i] * p[2] for i in range(3))
    def dir(s, p): return tuple(s.x[i] * p[0] + s.y[i] * p[1] + s.z[i] * p[2] for i in range(3))
def leaning(o, deg):
    """as render/car/interior/build.ts leaning: about the y axis, deg > 0 turns z toward +x"""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return Frame(o, (c, 0, -s), (0, 1, 0), (s, 0, c))
def turned(o, yaw=0, lean=0):
    """a panel's frame: x its outward normal (toward the seats at yaw 0, lean 0), y to the car's left, z up its face;
    lean > 0 tips its top away from the seats (toward the nose), yaw > 0 turns its face toward the car's right"""
    a, b = math.radians(lean), math.radians(yaw); n = (math.cos(a) * math.cos(b), -math.cos(a) * math.sin(b), math.sin(a))
    yv = (math.sin(b), math.cos(b), 0); zv = Vector(n).cross(Vector(yv)); zv = (zv.x, zv.y, zv.z)
    if zv[2] < 0: zv = (-zv[0], -zv[1], -zv[2])
    return Frame(o, n, yv, zv)
WORLD = Frame((0, 0, 0))

# ---- cages ----------------------------------------------------------------------------------------------------------
def loft(bm, rings, ring_closed=True, loop=False, caps=True, mat=0):
    """rings of points (car mm) joined into a skin; a ring of one point is a tip"""
    R = [[bm.verts.new(C(p)) for p in r] for r in rings]; fs = []
    def F(vs):
        vs = [v for i, v in enumerate(vs) if v is not vs[i - 1]]
        if len(set(vs)) < 3: return
        try: f = bm.faces.new(vs); f.material_index = mat; fs.append(f)
        except ValueError: pass
    for k in range(len(R) - (0 if loop else 1)):
        A, B = R[k], R[(k + 1) % len(R)]; n = max(len(A), len(B)); m = n if ring_closed else n - 1
        for i in range(m): F([A[i % len(A)], A[(i + 1) % len(A)], B[(i + 1) % len(B)], B[i % len(B)]])
    if caps and not loop and ring_closed:
        if len(R[0]) > 2: F(R[0][::-1])
        if len(R[-1]) > 2: F(R[-1])
    return fs
def box(bm, f, x0, x1, y0, y1, z0, z1, mat=0):
    r = lambda x: [f.at((x, y0, z0)), f.at((x, y1, z0)), f.at((x, y1, z1)), f.at((x, y0, z1))]; return loft(bm, [r(x0), r(x1)], mat=mat)
def ring(f, r, n, r2=None, turn=0.0, x=0.0):
    """n points round the frame's x axis in its y-z plane"""
    r2 = r if r2 is None else r2; return [f.at((x, math.cos((i + turn) / n * 2 * math.pi) * r, math.sin((i + turn) / n * 2 * math.pi) * r2)) for i in range(n)]
def lathe(bm, f, prof, segs, loop=False, caps=True, mat=0, turn=0.0):
    """a profile turned about the frame's x axis: (distance along x, radius) pairs; a radius of 0 is a tip"""
    return loft(bm, [[f.at((a, 0, 0))] if r <= 0 else ring(f, r, segs, turn=turn, x=a) for a, r in prof], loop=loop, caps=caps, mat=mat)
def sweep(bm, path, section, loop=False, caps=True, hint=(0, 0, 1), mat=0):
    """a section (pairs: across, up) swept along a path of car points; the section's frame is carried along the path"""
    n = len(path); rings = []; u = None
    for i in range(n):
        a = Vector(path[(i - 1) % n] if loop else path[max(0, i - 1)]); c = Vector(path[(i + 1) % n] if loop else path[min(n - 1, i + 1)]); d = (c - a).normalized()
        u = (u - d * u.dot(d)).normalized() if u is not None else (Vector(hint) - d * Vector(hint).dot(d)).normalized(); v = d.cross(u)
        sec = section(i / (n if loop else n - 1)) if callable(section) else section
        rings.append([tuple(Vector(path[i]) + v * s + u * t) for s, t in sec])
    return loft(bm, rings, loop=loop, caps=caps, mat=mat)
def rounded(pts, segs=2):
    """a closed outline (pairs) with a radius at each corner: (a, b, r) triples"""
    out = []; n = len(pts)
    for i, (s, z, r) in enumerate(pts):
        if r <= 0 or (RACE['on'] and r <= 8): out.append((s, z)); continue                  # the race model: small corners square
        p = Vector((s, z)); a = (Vector(pts[i - 1][:2]) - p).normalized(); b = (Vector(pts[(i + 1) % n][:2]) - p).normalized()
        h = a.angle(b) / 2; dist = r / math.tan(h); c = p + (a + b).normalized() * (r / math.sin(h)); p0, p1 = p + a * dist - c, p + b * dist - c
        a0 = math.atan2(p0.y, p0.x); da = (math.atan2(p1.y, p1.x) - a0 + math.pi) % (2 * math.pi) - math.pi
        for q in range(segs + 1): t = a0 + da * q / segs; out.append((c.x + r * math.cos(t), c.y + r * math.sin(t)))
    return out
def rrect(y0, y1, z0, z1, r, segs=2): return rounded([(y0, z0, r), (y1, z0, r), (y1, z1, r), (y0, z1, r)], segs)
def fillet(pts, deg=None):
    """an open line (pairs) with a radius at its inner corners: (a, b[, r]) -> pairs; an arc's steps by its turn (`deg` a step)"""
    out = []; n = len(pts); step = math.radians(deg or lod(15, 30))
    for i, q in enumerate(pts):
        r = q[2] if len(q) > 2 else 0
        if i in (0, n - 1) or r <= 0: out.append((q[0], q[1])); continue
        p = Vector(q[:2]); a = Vector(pts[i - 1][:2]) - p; b = Vector(pts[i + 1][:2]) - p; la, lb = a.length, b.length; a.normalize(); b.normalize(); ang = a.angle(b)
        if ang > math.pi - 0.03: out.append((q[0], q[1])); continue
        h = ang / 2; dist = min(r / math.tan(h), la * 0.48, lb * 0.48); rr = dist * math.tan(h); c = p + (a + b).normalized() * (rr / math.sin(h)); p0, p1 = p + a * dist - c, p + b * dist - c
        a0 = math.atan2(p0.y, p0.x); da = (math.atan2(p1.y, p1.x) - a0 + math.pi) % (2 * math.pi) - math.pi; k = max(1, math.ceil(abs(da) / step - 0.2))
        for j in range(k + 1): t = a0 + da * j / k; out.append((c.x + rr * math.cos(t), c.y + rr * math.sin(t)))
    return out
def grid(bm, rows, mat=0, loop=False):
    """rows of as many points each (car mm) joined into a sheet of quads; returns its faces by row and column"""
    R = [[bm.verts.new(C(p)) for p in r] for r in rows]; F = []
    for k in range(len(R) - (0 if loop else 1)):
        A, B = R[k], R[(k + 1) % len(R)]; row = []
        for i in range(len(A) - 1):
            try: f = bm.faces.new([A[i], A[i + 1], B[i + 1], B[i]]); f.material_index = mat(k, i) if callable(mat) else mat; row.append(f)
            except ValueError: row.append(None)
        F.append(row)
    return F
class Unroll:
    """a line in a plane (pairs) as a ruler: where along it (mm from its start) a point of the plane lies, and its normal there"""
    def __init__(s, pts):
        s.p = [Vector(q) for q in pts]; s.s = [0.0]
        for a, b in zip(s.p, s.p[1:]): s.s.append(s.s[-1] + (b - a).length)
    def along(s, q):
        q = Vector(q); best = (1e18, 0.0)
        for i in range(len(s.p) - 1):
            a, b = s.p[i], s.p[i + 1]; d = b - a; L = d.length_squared or 1; t = max(0, min(1, (q - a).dot(d) / L)); e = (q - a - d * t).length_squared
            if e < best[0]: best = (e, s.s[i] + (s.s[i + 1] - s.s[i]) * t)
        return best[1]
    def point(s, t):
        """the point `t` mm along the line"""
        for i in range(len(s.p) - 1):
            if t <= s.s[i + 1] or i == len(s.p) - 2: a = (t - s.s[i]) / max(1e-9, s.s[i + 1] - s.s[i]); q = s.p[i].lerp(s.p[i + 1], max(0, min(1, a))); return (q.x, q.y)
    def refined(s, more, gap=1.5):
        """the line with points added at the places `more` (mm along it), unless one stands within `gap` of it"""
        ts = list(s.s)
        for t in more:
            if 0 < t < s.s[-1] and all(abs(t - u) > gap for u in ts): ts.append(t)
        return Unroll([s.point(t) for t in sorted(ts)])
    def at(s, k):
        """the k-th point's left normal (the line's side its start-to-end turns its left to)"""
        d = (s.p[min(k + 1, len(s.p) - 1)] - s.p[max(k - 1, 0)]).normalized(); return (-d.y, d.x)
def planar(region, c, right, up, facing=None, fmin=0.3, slot=None, scale=(1.0, 1.0)):
    """a picture's region laid flat on a part: its middle `c`, its right and up as the eye sees them (car axes); only faces
    turned toward `facing` (default: right x up as the car's left-handed axes give it is not assumed: pass it) take it"""
    R, U = unit(right), unit(up); return {'region': region, 'fn': lambda p: ((Vector(p) - Vector(c)).dot(R) * scale[0], (Vector(p) - Vector(c)).dot(U) * scale[1]), 'facing': (unit(facing), fmin) if facing is not None else None, 'slot': slot}
def whole(half):
    """a half section (y >= 0 first point on the centre line) mirrored into a closed ring"""
    return list(half) + [(-a, c) for a, c in reversed(half[1:-1] if abs(half[-1][0]) < 1e-6 else half[1:])]
def slab(bm, f, outline, x0, x1, k1=1.0, mid=None, mat=0, centre=(0, 0)):
    """an outline in the frame's y-z plane pushed from x0 to x1 (its far face scaled by k1 about `centre`); `mid`: a ring between (x, scale)"""
    sc = lambda x, k: [f.at((x, centre[0] + (y - centre[0]) * k, centre[1] + (z - centre[1]) * k)) for y, z in outline]
    return loft(bm, [sc(x0, 1.0)] + ([sc(mid[0], mid[1])] if mid else []) + [sc(x1, k1)], mat=mat)

# ---- the cabin: parts, finishing, export -----------------------------------------------------------------------------
class Cabin:
    def __init__(s, name):
        s.name = name; s.objs = []; s.lines = []; s.anchors = {}; s.gate_only = []; s.sheet = None
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    def add(s, bm, name, col, gloss=0.15, kind='plain', bone='', bevel=0.0, segs=None, sub=0, crease=None, sharp=38, slots=None, toward=None, bevel_angle=38, group=None, recalc=True, paint=None, doubles=0.01, rest=None):
        """finish a cage and keep it as a part. `slots`: more (name, colour, gloss, kind) by material index (1..);
        `sub`: subdivision levels (an edge sharper than `crease` degrees keeps its line); `bevel`: mm on every edge sharper than `bevel_angle`;
        `toward`: an open sheet's facing (car axes)"""
        if doubles: bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=doubles)
        if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if toward is not None:
            t = C(toward); d = sum((f.normal * f.calc_area()).dot(t) for f in bm.faces)
            if d < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        for _ in range(1 + len(slots or [])): me.materials.append(None)                          # the slots, so the faces' material numbers stand
        bpy.context.view_layer.objects.active = ob
        if RACE['on']: sub = 0; bevel = bevel if bevel >= 7 and group not in ('seats', 'doors') else 0; segs = 1
        if sub:
            if crease is not None:
                a = me.attributes.new('crease_edge', 'FLOAT', 'EDGE'); b2 = bmesh.new(); b2.from_mesh(me); b2.edges.ensure_lookup_table()
                vals = [1.0 if (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(crease)) or len(e.link_faces) == 1 else 0.0 for e in b2.edges]; b2.free()
                a.data.foreach_set('value', vals)
            m = ob.modifiers.new('sub', 'SUBSURF'); m.levels = sub; m.render_levels = sub; bpy.ops.object.modifier_apply(modifier='sub')
        if bevel > 0:
            m = ob.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = segs if segs is not None else lod(2, 1); m.limit_method = 'ANGLE'; m.angle_limit = math.radians(bevel_angle); m.miter_outer = 'MITER_ARC'
            m.offset_type = 'OFFSET'; m.use_clamp_overlap = True; bpy.ops.object.modifier_apply(modifier='bev')
        b2 = bmesh.new(); b2.from_mesh(me); bmesh.ops.triangulate(b2, faces=b2.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
        for f in b2.faces: f.smooth = True
        b2.to_mesh(me); b2.free(); me.set_sharp_from_angle(angle=math.radians(sharp))
        w = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60; bpy.ops.object.modifier_apply(modifier='wn')
        ob['slots'] = json.dumps([[name, col, gloss, kind]] + [list(x) for x in (slots or [])]); ob['bone'] = bone; ob['group'] = group or name
        if paint:
            # the cabin's picture on the finished faces (tools/blender/cabin_paint.py): each face takes the first region it lies wholly in
            uv = me.uv_layers.new(name='skin'); W = rest.uv(-rest.w / 2 + 0.5, -rest.h / 2 + 0.5) if rest else s.sheet.WHITE
            for poly in me.polygons:
                P = [(me.vertices[v].co.x, -me.vertices[v].co.y, me.vertices[v].co.z) for v in poly.vertices]; nn = Vector((poly.normal.x, -poly.normal.y, poly.normal.z)); q = None
                for sp in paint:
                    if sp['slot'] is not None and sp['slot'] != poly.material_index: continue
                    if sp['facing'] and nn.dot(sp['facing'][0]) < sp['facing'][1]: continue
                    ab = [sp['fn'](p) for p in P]
                    if all(sp['region'].inside(a, b) for a, b in ab): q = [sp['region'].uv(max(-sp['region'].w / 2, min(sp['region'].w / 2, a)), max(-sp['region'].h / 2, min(sp['region'].h / 2, b))) for a, b in ab]; break
                for k, l in enumerate(poly.loop_indices): uv.data[l].uv = q[k] if q else W
        s.objs.append(ob); return ob
    def cut(s, ob_bm, cutter_bm):
        """a boolean difference between two cages (bmesh, before add): returns the cut cage; the cutter's faces keep their material index"""
        def mk(bm, nm):
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nm, me); bpy.context.collection.objects.link(o); return o
        a, c = mk(ob_bm, 'cutA'), mk(cutter_bm, 'cutB'); m = a.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c
        for i in range(8): a.data.materials.append(None); c.data.materials.append(None)
        bpy.context.view_layer.objects.active = a; bpy.ops.object.modifier_apply(modifier='cut'); bm = bmesh.new(); bm.from_mesh(a.data)
        bpy.data.objects.remove(a); bpy.data.objects.remove(c); return bm
    def line(s, pts, kind='trim', w=0.7, closed=False, bone='', part=''):
        s.lines.append({'kind': kind, 'pts': [[round(v, 1) for v in p] for p in pts], 'w': w, 'closed': closed, 'bone': bone, 'part': part})
    def count(s):
        by = {}
        for o in s.objs: o.data.calc_loop_triangles(); by[o['group']] = by.get(o['group'], 0) + len(o.data.loop_triangles)
        return by
    def export(s, path):
        """the cabin as a file for the game (render/car/interior/blender.ts): parts (name, colour, gloss, kind, bone) each
        with its corners once (v: x, y, z in tenths of a mm; n: the corner's normal in 127ths; t: where it lies on the
        cabin's picture, u and v (up) in 8192nds, in a part that takes the picture) and its triangles' corner indices (i),
        in the car's axes; the drawn seams; the anchors (the dials' places, the wheel, the levers)"""
        parts = {}
        for o in s.objs:
            me = o.data; me.calc_loop_triangles(); cn = me.corner_normals; slots = json.loads(o['slots']); uv = me.uv_layers.get('skin')
            for t in me.loop_triangles:
                nm, col, gloss, kind = slots[min(t.material_index, len(slots) - 1)]; key = (nm, col, gloss, kind, o['bone'], bool(uv))
                P = parts.setdefault(key, {'name': nm, 'col': col, 'gloss': gloss, 'kind': kind, 'bone': o['bone'], 'v': [], 'n': [], 'i': [], '_': {}, **({'t': []} if uv else {})})
                ls = list(t.loops); ls = [ls[0], ls[2], ls[1]]                                  # the mirror in y turns the winding
                for l in ls:
                    v = me.vertices[me.loops[l].vertex_index].co; nn = cn[l].vector
                    k = (round(v.x * 10), round(-v.y * 10), round(v.z * 10), round(nn.x * 127), round(-nn.y * 127), round(nn.z * 127)) + ((round(uv.data[l].uv[0] * 8192), round(uv.data[l].uv[1] * 8192)) if uv else ())
                    if k not in P['_']:
                        P['_'][k] = len(P['v']) // 3; P['v'] += k[:3]; P['n'] += k[3:6]
                        if uv: P['t'] += k[6:]
                    P['i'].append(P['_'][k])
        for P in parts.values(): del P['_']
        out = {'car': s.name, 'lod': 'race' if RACE['on'] else 'close', 'parts': list(parts.values()), 'lines': s.lines, 'anchors': s.anchors}
        json.dump(out, open(path, 'w'), separators=(',', ':')); n = sum(len(p['i']) // 3 for p in out['parts']); print('export', path, 'triangles', n, 'parts', len(out['parts']), 'bytes', os.path.getsize(path)); return n

# ---- parts ------------------------------------------------------------------------------------------------------------
def steering_wheel(cab, f, rim_r, tube, pad, spokes, col, pad_col=None, name='steerWheel', pad_depth=(-52, -6, 6), buttons=(), spoke_cols=None, rim_grip=None, horn=None, crown=0.0, keys=None):
    """the wheel about its centre (the frame's x up the column toward the driver, y the car's left, z up the wheel's face).
    rim: a sweep of an oval section (`tube`: half width in the wheel's plane, half depth along the column) round `rim_r`;
    `rim_grip`: (angle deg, half span deg, swell) thicker places on the rim. pad: an outline (y, z) pushed along the column
    (`pad_depth`: its back, its shoulder, its face). spokes: (inner (y, z), outer (y, z), inner width, outer width, depth, x) each,
    lofted from the pad's side to the rim. buttons: (y, z, w, h, colour) plates on the face"""
    n = lod(28, 20); sides = lod(7, 6); bm = bmesh.new(); path = [f.at((0, rim_r * math.cos(i / n * 2 * math.pi), rim_r * math.sin(i / n * 2 * math.pi))) for i in range(n)]
    def sec(t):
        k = 1.0
        for a, span, sw in (rim_grip or []):
            d = abs((t * 360 - a + 180) % 360 - 180); k = max(k, 1 + sw * max(0, 1 - (d / span) ** 2))
        return [(tube[0] * k * math.cos(j / sides * 2 * math.pi), tube[1] * k * math.sin(j / sides * 2 * math.pi)) for j in range(sides)]
    sweep(bm, path, sec, loop=True, hint=f.x); cab.add(bm, name + 'Rim', col, 0.25, 'leather', bone='wheel', sharp=60, group='wheel')
    bm = bmesh.new(); x0, x1, x2 = pad_depth; cy = sum(p[0] for p in pad) / len(pad); cz = sum(p[1] for p in pad) / len(pad)
    if crown:
        # a soft pad: its side rolls over a round shoulder into a face crowned to its middle (`crown` mm), no flat face and no hard edge
        sc = lambda x, k: [f.at((x, cy + (y - cy) * k, cz + (z - cz) * k)) for y, z in pad]; d = x2 - x1
        rings = [sc(x0, 0.95), sc(x1, 1.0), sc(x1 + d * 0.62, 0.985), sc(x2 - d * 0.08, 0.94), sc(x2 + crown * 0.38, 0.82)] + ([sc(x2 + crown * 0.74, 0.58), sc(x2 + crown * 0.93, 0.3)] if not RACE['on'] else [sc(x2 + crown * 0.85, 0.45)]) + [[f.at((x2 + crown, cy, cz))]]
        loft(bm, rings); cab.add(bm, name + 'Pad', pad_col or col, 0.2, 'leather', bone='wheel', sharp=60, group='wheel')
    else: slab(bm, f, pad, x0, x2, k1=0.9, mid=(x1, 1.0), centre=(cy, cz)); cab.add(bm, name + 'Pad', pad_col or col, 0.2, 'leather', bone='wheel', bevel=6, segs=1, bevel_angle=30, sharp=50, group='wheel')
    for i, (pi, po, wi, wo, th, x) in enumerate(spokes):
        bm = bmesh.new(); d = Vector((po[0] - pi[0], po[1] - pi[1])).normalized(); t = Vector((-d.y, d.x))
        r = lambda p, w, xx, thk: [f.at((xx + sx * thk / 2, p[0] + t.x * sy * w / 2, p[1] + t.y * sy * w / 2)) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        xi, xo = (x if isinstance(x, tuple) else (x, x)); loft(bm, [r(pi, wi, xi, th), r(lerp(pi, po, 0.5), (wi + wo) / 2 * 0.92, (xi + xo) / 2, th * 0.9), r(po, wo, xo, th * 0.8)])
        c = spoke_cols[i] if spoke_cols else (col, 0.2, 'leather'); cab.add(bm, name + 'Spokes' + ('Low' if c[2] != 'leather' else ''), c[0], c[1], c[2], bone='wheel', bevel=4, segs=1, sharp=45, group='wheel')
    for (y, z, w, h, bc) in buttons:
        if keys:                                                                               # a block of keys as a picture on a low plate
            bf = Frame(f.at((x2 - 3, y, z)), f.x, f.y, f.z); plate(cab, bf, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], name + 'Buttons', '#ffffff', 0.3, proud=3.5, back=-3, bevel=0, group='wheel', bone='wheel',
                  paint=[planar(keys, bf.at((3.5, 0, 0)), (0, -1, 0), f.z, scale=(keys.w / w, keys.h / h))], rest=keys)
        else: bm = bmesh.new(); slab(bm, f, rrect(y - w / 2, y + w / 2, z - h / 2, z + h / 2, min(w, h) * 0.25, 1), x2 - 4, x2 + 2.5); cab.add(bm, name + 'Buttons', bc, 0.3, bone='wheel', group='wheel')
    if horn:
        cab.line([f.at((x2 + 0.6, y, z)) for y, z in horn], w=0.7, closed=True, bone='wheel')

def column(cab, f, col, r=(36, 42, 64), length=300, stalks=((-1, 150, 14), (1, 150, 14)), name='steerWheelColumn', shroud=None):
    """the column's shroud behind the wheel (toward the dash) and its stalks: (side, length, thickness)"""
    bm = bmesh.new(); n = lod(12, 8)
    lathe(bm, f, [(-44, r[0]), (-70, r[1]), (-82, r[2]), (-length, r[2] + 4)] if not shroud else shroud, n); cab.add(bm, name, col, 0.15, sharp=50, group='wheel')
    for sg, L, th in stalks:
        bm = bmesh.new(); a = (-122, sg * 40, 6); b = (-104, sg * L, 22); d = unit(vsub(b, a))
        sweep(bm, [f.at(a), f.at(lerp(a, b, 0.7)), f.at(b)], lambda t: [(c * (th * (0.75 + 0.5 * t)), s * th * 0.55) for c, s in ((1, 1), (-1, 1), (-1, -1), (1, -1))], hint=f.x)
        cab.add(bm, 'steerWheelStalks', col, 0.15, group='wheel')

def vent(cab, f, w, h, slats=3, depth=22, name='dashVent', frame=None, r=6, col='#060607', slat_col='#34353a', group='dash', knob=True, vertical=False, bone='', flat=False, proud=2.0):
    """a vent in a face (the frame: x out of the face, y the car's left, z up; its origin the vent's middle): a dark recess
    with slats across it and a small tab in its middle. `frame`: ((y0, y1, z0, z1), colour, gloss, kind): the surround, a
    panel `proud` of the face from that rectangle in to the vent's mouth, so the recess is a real hole in it.
    `flat`: no recess (a grille drawn on a face that has no room behind it): a dark plate with the slats standing on it"""
    cs = lod(2, 1); o = rrect(-w / 2, w / 2, -h / 2, h / 2, r, cs); x0 = proud if frame else 0.6
    if flat: depth = 0.0
    bm = bmesh.new(); fl = [f.at((x0 - depth - (0.0 if not flat else 0.0), y * (0.94 if not flat else 1), z * (0.9 if not flat else 1))) for y, z in o]; mo = [f.at((x0, y, z)) for y, z in o]
    if not flat: loft(bm, [mo, fl], caps=False)
    bm.faces.new([bm.verts.new(C(p)) for p in fl])
    cab.add(bm, name, col, 0.1, toward=f.x, sharp=80, group=group, bone=bone, recalc=False)
    bm = bmesh.new(); a, b = (x0 - depth * 0.55, x0 - 2.0) if not flat else (x0 - 2, x0 + 1.6)
    if RACE['on']: slats = min(slats, 2); knob = False
    for i in range(slats):
        t = (i + 1) / (slats + 1) - 0.5
        if vertical: box(bm, f, a, b, t * w - 1.6, t * w + 1.6, -h / 2 + 3, h / 2 - 3)
        else: box(bm, f, a, b, -w / 2 + 3, w / 2 - 3, t * h - 1.6, t * h + 1.6)
    if knob: box(bm, f, x0 - 8, x0 - 1, -7, 7, -5, 5)
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if q.calc_center_median().dot(C(f.x)) < C(f.at((a + 0.01, 0, 0))).dot(C(f.x))], context='FACES')   # the slats' hidden backs
    cab.add(bm, name + 'Slats', slat_col, 0.25, sharp=60, group=group, bone=bone, recalc=False, toward=f.x)
    if frame:
        (y0, y1, z0, z1), fc, fg, fk = frame; oo = rrect(y0, y1, z0, z1, 4, cs); bm = bmesh.new()
        loft(bm, [[f.at((-3.0, y, z)) for y, z in oo], [f.at((proud, y, z)) for y, z in oo], mo], caps=False); cab.add(bm, name + 'Frame', fc, fg, fk, toward=f.x, sharp=40, group=group, bone=bone, recalc=False)

def bezel(cab, f, R, depth=14, lip=3.0, name='gaugeBezel', col='#151517', gloss=0.3, kind='plain', group='dash', flare=1.1, segs=None):
    """a dial's surround about the frame's x axis (out of the dial's face): a short tunnel from the face out to a rolled lip"""
    bm = bmesh.new(); lathe(bm, f, [(0.0, R), (depth, R * flare), (depth, R * flare + lip * 1.4), (-1.0, R * flare + lip * 1.6)], segs or (lod(20, 14) if R > 30 else lod(12, 10)), caps=False)
    cab.add(bm, name, col, gloss, kind, sharp=45, group=group, recalc=False, toward=None)

def plate(cab, f, outline, name, col, gloss=0.3, kind='plain', proud=3.0, back=-3.0, bevel=1.0, group='dash', bone='', k1=1.0, paint=None, rest=None):
    """a flat raised plate on a face (its back is open): a strip of buttons, a display, a lid, a finish panel"""
    bm = bmesh.new(); cy = sum(p[0] for p in outline) / len(outline); cz = sum(p[1] for p in outline) / len(outline)
    a = [f.at((back, y, z)) for y, z in outline]; b = [f.at((proud, cy + (y - cy) * k1, cz + (z - cz) * k1)) for y, z in outline]
    loft(bm, [a, b], caps=False); bm.faces.new([bm.verts.new(C(p)) for p in b])
    return cab.add(bm, name, col, gloss, kind, bevel=0 if (bevel < 2 or (RACE['on'] and bevel < 3)) else bevel, segs=1, group=group, bone=bone, toward=f.x, paint=paint, rest=rest)

def seat(cab, f, name, col, recline, floor_dz, cushion, back, head, rail_col='#3a3b3f', posts=True, group='seats', seams=True, paint=None):
    """a front seat about its hip point (the frame: x back, y left, z up), from a mirrored cage, subdivided once.
    cushion: sections along x: (x, top z at the middle, underside z, bolster rise, half width, flat half width);
    back: sections up the back: (distance up, half width, bolster depth, thickness, flat half width); head: (foot s, top s, half width, depth)"""
    th = math.radians(recline); U = Vector((math.sin(th), 0, math.cos(th))); Bk = Vector((math.cos(th), 0, -math.sin(th))); pv = Vector((70, 0, -125))
    P = lambda s, y, d: tuple(pv + U * s + Vector((0, y, 0)) + Bk * d); sub = lod(1, 0); bev = lod(0, 9)
    bm = bmesh.new()
    loft(bm, [[f.at((x, y, z)) for y, z in whole([(0, zc), (pw, zc), (hw - 26, zc + bol), (hw, zc + bol * 0.35), (hw - 8, zb), (0, zb)])] for x, zc, zb, bol, hw, pw in cushion])
    xm = (cushion[0][0] + cushion[-1][0]) / 2; pc = paint and [planar(paint, f.at((xm, 0, cushion[1][1])), (0, -1, 0), (-1, 0, 0), (0, 0, 1), 0.45, scale=(1.0, paint.h / (cushion[-1][0] - cushion[0][0] + 20)))]
    cab.add(bm, name, col, 0.22, 'leather', sub=sub, crease=80, bevel=bev, segs=1, sharp=50, group=group, paint=pc)
    bm = bmesh.new()
    loft(bm, [[f.at(P(s, y, d)) for y, d in whole([(0, 0), (pw, 0), (hw - 26, -bol), (hw, -bol * 0.3), (hw - 30, t), (0, t)])] for s, hw, bol, t, pw in back])
    sm = (back[0][0] + back[-1][0]) / 2; pb = paint and [planar(paint, f.at(P(sm, 0, 0)), (0, -1, 0), tuple(U), f.dir(tuple(-Bk)), 0.45, scale=(1.0, paint.h / (back[-1][0] - back[0][0] + 20)))]
    cab.add(bm, name + 'Back', col, 0.22, 'leather', sub=sub, crease=80, bevel=bev, segs=1, sharp=50, group=group, paint=pb)
    if seams and not paint:
        (s0, hw0, _, _, pw0), (s1, hw1, _, _, pw1) = back[1], back[-2]
        cab.line([f.at(P(s0, pw0 + 6, -8)), f.at(P(s1, pw1 + 4, -8)), f.at(P(s1, -pw1 - 4, -8)), f.at(P(s0, -pw0 - 6, -8))], part=name + 'Back')
        for sg in (-1, 1): cab.line([f.at((cushion[1][0] + 10, sg * (cushion[1][5] + 6), cushion[1][1] + 6)), f.at((cushion[-1][0] - 30, sg * (cushion[-1][5] + 6), cushion[-2][1] + 6))], part=name)
    if head:
        s0, s1, hw, dp = head; bm = bmesh.new(); hr = lambda s, k, d0: [f.at(P(s, y * k, d0 + d * k)) for y, d in rrect(-hw, hw, 0, dp, dp * 0.36, 1)]
        loft(bm, [hr(s0, 0.82, 16), hr(s0 + 36, 1.0, 8), hr(s1 - 40, 1.0, 6), hr(s1, 0.8, 14)]); cab.add(bm, name + 'Head', col, 0.22, 'leather', sharp=62, group=group)
        if posts:
            top = back[-1][0]; bm = bmesh.new()
            for y in (-62, 62): sweep(bm, [f.at(P(top - 20, y, 46)), f.at(P(s0 + 20, y, 52))], [(5, 5), (-5, 5), (-5, -5), (5, -5)], hint=(0, 1, 0), caps=False)
            cab.add(bm, name + 'Rail', '#b9bcc1', 0.7, 'metal', group=group)
    bm = bmesh.new()
    for y in (-185, 185): box(bm, f, cushion[0][0] + 60, cushion[-1][0] - 30, y - 14, y + 14, floor_dz, cushion[1][2] + 6)
    cab.add(bm, name + 'Rail', rail_col, 0.4, 'metal', group=group)
    return P

def bench(cab, x0, x1, zc, fz, hr, am, back_top, col, name='seatRear', heads=(), group='seats', roll_k=1.0, mid_k=1.0, paint=None):
    """a rear bench (car mm): one cushion across the car from x0 to x1 (its top at zc, the floor at fz, half width hr), a
    dished place each side of a middle section `am` half wide; the back leaning up to back_top (x, z); head restraints:
    (y, half width, scale)"""
    def across(z, roll, mid): return [(0, z + mid * mid_k), (am - 14, z + mid * mid_k), (am + 14, z), (hr - 110, z), (hr - 46, z + roll * roll_k), (hr - 8, z + roll * 0.6 * roll_k)]
    def ring3(Rg, lowL, lowR, pt): return [pt(*q) for q in Rg] + [lowR, lowL] + [pt(-y, z) for y, z in reversed(Rg[1:])]
    sub = 0; bev = 9; bm = bmesh.new()
    cush = [(x0, zc - 110, 0, 0), (x0 + 16, zc - 30, 6, 4), (x0 + 60, zc + 8, 16, 8), (x0 + 250, zc, 30, 12), (x1 + 40, zc - 34, 14, 6)]
    loft(bm, [ring3(across(z, roll, mid), (x, -hr + 8, fz + 60), (x, hr - 8, fz + 60), lambda y, zz, x=x: (x, y, zz)) for x, z, roll, mid in cush])
    ym = (am + hr - 60) / 2; kw = paint and paint.w / (hr - 60 - am + 10)
    cab.add(bm, name, col, 0.22, 'leather', sub=sub, crease=80, bevel=bev, segs=1, sharp=50, group=group, paint=paint and [planar(paint, ((x0 + x1) / 2 + 20, sg * ym, zc), (0, -1, 0), (-1, 0, 0), (0, 0, 1), 0.45, scale=(kw, paint.h / (x1 - x0 + 30))) for sg in (-1, 1)])
    foot = Vector((x1 - 10, 0, zc - 20)); top = Vector((back_top[0], 0, back_top[1])); L = (top - foot).length; U = (top - foot).normalized(); Bk = Vector((U.z, 0, -U.x))
    P = lambda t, y, d: tuple(foot + U * (t * L) + Vector((0, y, 0)) + Bk * d)
    bm = bmesh.new(); loft(bm, [ring3(across(0, roll, mid), P(t, -hr + 8, th), P(t, hr - 8, th), lambda y, d, t=t: P(t, y, -d)) for t, roll, mid, th in [(0, 10, 4, 100), (0.14, 40, 8, 104), (0.6, 44, 10, 92), (0.92, 26, 8, 70), (1, 4, 0, 44)]])
    cab.add(bm, name + 'Back', col, 0.22, 'leather', sub=sub, crease=80, bevel=bev, segs=1, sharp=50, group=group, paint=paint and [planar(paint, P(0.52, sg * ym, 0), (0, -1, 0), tuple(U), tuple(-Bk), 0.45, scale=(kw, paint.h / (L * 0.9))) for sg in (-1, 1)])
    for sg in (() if paint else (-1, 1)):
        cab.line([P(0.1, sg * am, -12), P(0.9, sg * am, -12)], w=0.8, part=name + 'Back'); cab.line([(x0 + 60, sg * am, zc + 17), (x1, sg * am, zc + 2)], w=0.8, part=name)
        for t in (0.36, 0.68): cab.line([P(t, sg * (am + 14), -3), P(t, sg * (hr - 112), -3)], part=name + 'Back')
        cab.line([(x0 + 210, sg * (am + 14), zc + 2), (x0 + 210, sg * (hr - 112), zc + 2)], part=name)
    if not paint: cab.line([P(0.46, am, -12), P(0.46, -am, -12)], w=0.8, part=name + 'Back')
    else:
        for sg in (-1, 1): cab.line([P(0.1, sg * am, -12), P(0.9, sg * am, -12)], w=0.8, part=name + 'Back'); cab.line([(x0 + 60, sg * am, zc + 17), (x1, sg * am, zc + 2)], w=0.8, part=name)
    for y, hw, k in heads:
        bm = bmesh.new(); hrg = lambda t, w: [P(t, y + a * w, 10 + d * w) for a, d in rrect(-hw, hw, 0, 78, 26, 1)]
        loft(bm, [hrg(1.0, 0.9), hrg(1.05, 1.0), hrg(1.0 + 0.2 * k, 1.0), hrg(1.0 + 0.25 * k, 0.82)]); cab.add(bm, name + 'Head', col, 0.22, 'leather', sharp=62, group=group)
    return P

def console(cab, sections, name, col, gloss=0.12, kind='plain', bevel=8, group='console', sub=0):
    """the tunnel's cover: sections along the car: (x, top z, half width, foot z, shoulder mm)"""
    bm = bmesh.new(); loft(bm, [[(x, -hw, fz), (x, -hw + sh * 0.3, top - sh), (x, -hw + sh, top), (x, hw - sh, top), (x, hw - sh * 0.3, top - sh), (x, hw, fz)] for x, top, hw, fz, sh in sections])
    return cab.add(bm, name, col, gloss, kind, bevel=bevel, segs=1, group=group, sub=sub)

def gaiter(cab, f, base, top, knob, name='shifter', col='#17171a', knob_col='#1c1c1f', bone='lever', sides=None, knob_prof=None, metal=None):
    """a lever in a leather gaiter: the gaiter a four-sided cone from its frame on the console (`base`: half sizes x, y) up
    to the lever's neck (`top`: a point of the frame), the knob a turned profile on the lever's end (`knob`: a point)"""
    bm = bmesh.new(); bx, by = base; t = Vector(top); kn = Vector(knob); ax = (kn - t).normalized(); n = sides or lod(8, 6)
    r0 = [f.at((bx * c, by * s2, 0)) for c, s2 in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; r1 = [f.at((top[0] + 11 * c, top[1] + 11 * s2, top[2])) for c, s2 in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    mid = [f.at(lerp((bx * c * 0.62, by * s2 * 0.62, 0), (top[0], top[1], top[2]), 0.45)) for c, s2 in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    loft(bm, [r0, mid, r1]); cab.add(bm, name + 'Boot', col, 0.2, 'leather', bone=bone, sharp=30, group='console')
    kf = Frame(f.at(tuple(t)), tuple(f.dir(tuple(ax))), f.dir((0, 1, 0)), tuple(Vector(f.dir(tuple(ax))).cross(Vector(f.dir((0, 1, 0))))))
    L = (kn - t).length; bm = bmesh.new(); lathe(bm, kf, [(0, 6), (L - 34, 6)], 6); cab.add(bm, name + 'Lever', *(metal or ('#c9ccd1', 0.9, 'chrome')), bone=bone, group='console')
    bm = bmesh.new(); lathe(bm, kf, knob_prof or [(L - 36, 11), (L - 22, 19), (L, 24), (L + 16, 20), (L + 24, 0)], n); cab.add(bm, name + 'Knob', knob_col, 0.3, 'leather', bone=bone, sharp=50, group='console')
    return f.at(tuple(t)), f.at(tuple(kn + ax * 10))

def door_trim(cab, name, sg, x0, x1, face, z_sill, z_belt, col, armrest, group='doors', bone='', pocket=None, inserts=(), plates=(), handle=None, arm_col=None, paint=None, strip=None, pull=('#d4d8dc', 0.95, 'chrome')):
    """a door's inner trim: `face(z)` the door's inside half width, sg the side (1 the car's left). The card: a flat panel
    from the sill up to a rolled top under the glass, its ends turned out to the shut faces; `armrest`: sections
    (x, z, reach, drop) lofted along the door; `inserts`: (x0, x1, z0, z1, colour, gloss, kind, proud) panels laid on the
    card; `plates`: (x, z, w, h, colour, gloss, kind, reach) small plates on the armrest's top (switches);
    `handle`: (x, z, w) the inner handle: a dark recess plate with a bright pull; `pocket`: (x0, x1, z0, z1) a bin at its foot"""
    Y = lambda z, d: sg * (face(z) - d); zs = [z_sill, z_sill + 40, (z_sill + z_belt) / 2, z_belt - 70, z_belt - 30, z_belt - 8, z_belt]; ds = [12, 18, 20, 22, 32, 34, 14]
    bm = bmesh.new(); xs = [x0, x0 + 24, x1 - 24, x1]
    loft(bm, [[(x, Y(z, d if 0 < i < 3 else -6), z) for z, d in zip(zs, ds)] for i, x in enumerate(xs)], ring_closed=False, caps=False)
    cab.add(bm, name, col, 0.15, 'leather', toward=(0, -sg, 0), sharp=30, group=group, bone=bone, recalc=False, paint=paint and [planar(paint, ((x0 + x1) / 2, 0, (z_sill + z_belt) / 2), (1, 0, 0), (0, 0, 1), scale=(paint.w / (x1 - x0 + 12), 1.0))])
    bm = bmesh.new(); loft(bm, [[(x, Y(z, 16), z + 4), (x, Y(z, 20 + r * 0.8), z + 4), (x, Y(z, 20 + r), z - 6), (x, Y(z, 20 + r), z - dr * 0.5), (x, Y(z, 18 + r * 0.5), z - dr), (x, Y(z, 16), z - dr - 16)] for x, z, r, dr in armrest])
    cab.add(bm, name, arm_col or col, 0.15, 'leather', bevel=7, segs=1, group=group, bone=bone)
    def lay(a0, a1, z0, z1, d, proud, r=8):
        zm = (z0 + z1) / 2; fr = Frame(((a0 + a1) / 2, Y(zm, d), zm), (0, -sg, 0), (sg, 0, 0), (0, 0, 1)); return fr, rrect(-(a1 - a0) / 2, (a1 - a0) / 2, -(z1 - z0) / 2, (z1 - z0) / 2, r, 1)
    for a0, a1, z0, z1, ic, ig, ik, proud in inserts:
        fr, o = lay(a0, a1, z0, z1, 21, proud); o = o if not strip else rrect(-(a1 - a0) / 2, (a1 - a0) / 2, -(z1 - z0) / 2, (z1 - z0) / 2, 8, lod(2, 1))
        plate(cab, fr, o, name, ic, ig, ik, proud=proud, back=-3, bevel=0, group=group, bone=bone, paint=strip and [planar(strip, fr.o, (1, 0, 0), (0, 0, 1), scale=(strip.w / (a1 - a0 + 4), strip.h / (z1 - z0 + 4)))])
    if handle:
        hx, hz, hwd = handle
        if not paint: fr, o = lay(hx - hwd / 2, hx + hwd / 2, hz - 26, hz + 26, 26, 3, r=6); plate(cab, fr, o, name, '#0e0e10', 0.2, proud=3, back=-2, bevel=0, group=group, bone=bone)
        fr2, o2 = lay(hx - hwd * 0.3, hx + hwd * 0.3, hz - 9, hz + 9, 29 if not paint else 25, 5, r=4); plate(cab, fr2, o2, name, *pull, proud=5, back=-1, bevel=0, group=group, bone=bone)
    for px, pz, w, h, pc, pg, pk, reach in plates:
        fr = Frame((px, Y(pz, reach), pz), (0, 0, 1), (sg, 0, 0), (0, sg, 0)) if False else Frame((px, Y(pz, reach), pz + 4), (0, 0, 1), (0, 1, 0), (-1, 0, 0))
        plate(cab, fr, rrect(-h / 2, h / 2, -w / 2, w / 2, 4, 1), name, pc, pg, pk, proud=3, back=-1, bevel=0, group=group, bone=bone)
    if pocket:
        a0, a1, z0, z1 = pocket; bm = bmesh.new(); loft(bm, [[(x, Y(z0, 14), z0), (x, Y(z0, 14), z1 - 16), (x, Y(z0, 14 + r), z1), (x, Y(z0, 18 + r), z0 + 10)] for x, r in ((a0, 14), (a0 + 40, 42), (a1 - 40, 42), (a1, 14))])
        cab.add(bm, name, col, 0.15, 'leather', bevel=5, segs=1, group=group, bone=bone)

# ---- the gate: a camera where a photograph's stood, a soft render, the sheet -----------------------------------------
def camera_axes(cam):
    """eye, at (car mm), fov (vertical, degrees), roll -> forward, right, up in Blender's axes"""
    e, a = C(cam['eye']), C(cam['at']); fw = (a - e).normalized(); r = fw.cross(Vector((0, 0, 1))).normalized(); u = r.cross(fw); ro = math.radians(cam.get('roll', 0))
    return e, fw, r * math.cos(ro) + u * math.sin(ro), u * math.cos(ro) - r * math.sin(ro)
def render(cab, cam, out, W, H, samples=24, exposure=0.0, hide=None, only=None, lines=True, light=(-0.35, 0.3, 0.88), world=0.55, sun=2.6):
    import re
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = exposure; sc.render.film_transparent = False
    sc.unit_settings.scale_length = 0.001
    for o in [o for o in bpy.data.objects if o.type in ('CAMERA', 'LIGHT') or o.name.startswith('gateLine')]: bpy.data.objects.remove(o)
    e, fw, r, u = camera_axes(cam); cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co
    from mathutils import Matrix
    M = Matrix((r, u, -fw)).transposed().to_4x4(); M.translation = e; co.matrix_world = M; cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(cam['fov']); cd.clip_start = 20; cd.clip_end = 20000
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.78, 0.76, 0.70, 1); bg.inputs[1].default_value = world
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = sun; ld.angle = math.radians(25); lo = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo); lv = C(light).normalized(); lo.rotation_euler = lv.to_track_quat('Z', 'Y').to_euler()
    mats = {}; img = bpy.data.images.load(cab.sheet_png) if getattr(cab, 'sheet_png', None) else None
    def mat(col, gloss, kind, tex=False):
        k = (col, gloss, kind, tex)
        if k in mats: return mats[k]
        m = bpy.data.materials.new('m'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = tuple(v ** 2.2 for v in hexc(col)) + (1,)
        b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = max(0.25, 0.95 - gloss * 0.6); b.inputs['Metallic'].default_value = 0.9 if kind == 'chrome' else 0.0
        if kind == 'glow': b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = 0.6
        if tex and img:
            t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; u = m.node_tree.nodes.new('ShaderNodeUVMap'); u.uv_map = 'skin'; m.node_tree.links.new(u.outputs[0], t.inputs[0])
            x = m.node_tree.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1.0; x.inputs[6].default_value = c; m.node_tree.links.new(t.outputs[0], x.inputs[7]); m.node_tree.links.new(x.outputs[2], b.inputs['Base Color'])
            if kind == 'glow': m.node_tree.links.new(x.outputs[2], b.inputs['Emission Color'])
        mats[k] = m; return m
    for o in cab.objs:
        mi = [0] * len(o.data.polygons); o.data.polygons.foreach_get('material_index', mi); o.data.materials.clear()          # (clearing the slots resets the faces' numbers)
        for nm, col, gloss, kind in json.loads(o['slots']): o.data.materials.append(mat(col, gloss, kind, bool(o.data.uv_layers.get('skin'))))
        o.data.polygons.foreach_set('material_index', mi)
        nm = json.loads(o['slots'])[0][0]; o.hide_render = bool((hide and re.search(hide, nm)) or (only and not re.search(only, nm)) or (cam.get('hide') and re.search(cam['hide'], nm)))
        if 'cut_y' in cam and all((-v.co.y < cam['cut_y']) == (cam['cut_y'] < 0) for v in o.data.vertices): o.hide_render = True          # the near side's trim out of the way (a photograph through an open door)
    if lines:
        lm = bpy.data.materials.new('line'); lm.use_nodes = True; lm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1)
        for i, L in enumerate(cab.lines):
            if (hide and L.get('part') and re.search(hide, L['part'])) or (only and not re.search(only, L.get('part') or 'x')): continue
            cu = bpy.data.curves.new('gateLine', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(L['pts']) - 1); sp.use_cyclic_u = L['closed']
            for p, q in zip(sp.points, L['pts']): v = C(q); p.co = (v.x, v.y, v.z, 1)
            cu.bevel_depth = 0.9 * L['w']; cu.bevel_resolution = 0; ob = bpy.data.objects.new('gateLine%d' % i, cu); sc.collection.objects.link(ob); cu.materials.append(lm)
    sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)
    for o in [o for o in bpy.data.objects if o.name.startswith('gateLine')]: bpy.data.objects.remove(o)

def sheet(rows, out, width=560, labels=('photo', 'model', 'overlay 50%')):
    """rows of (photo path, model picture path[, crop box]) -> photo | model | overlay"""
    from PIL import Image, ImageDraw
    R = []
    for row in rows:
        p = Image.open(row[0]).convert('RGB'); m = Image.open(row[1]).convert('RGB').resize(p.size, Image.LANCZOS)
        if len(row) > 2 and row[2]: p, m = p.crop(row[2]), m.crop(row[2])
        k = width / p.width; size = (width, round(p.height * k)); p, m = p.resize(size, Image.LANCZOS), m.resize(size, Image.LANCZOS)
        im = Image.new('RGB', (size[0] * 3 + 16, size[1] + 22), (24, 24, 26)); d = ImageDraw.Draw(im)
        for i, (a, t) in enumerate([(p, labels[0]), (m, labels[1]), (Image.blend(p, m, 0.5), labels[2])]): im.paste(a, (i * (size[0] + 8), 22)); d.text((i * (size[0] + 8) + 4, 5), t, fill=(230, 230, 230))
        R.append(im)
    S = Image.new('RGB', (max(r.width for r in R), sum(r.height for r in R) + 8 * (len(R) - 1)), (24, 24, 26)); y = 0
    for r in R: S.paste(r, (0, y)); y += r.height + 8
    S.save(out); print(out, S.size)

def project(cam, p, W, H):
    e, fw, r, u = camera_axes(cam); d = C(p) - e; z = d.dot(fw); foc = H / 2 / math.tan(math.radians(cam['fov']) / 2); return (W / 2 + foc * d.dot(r) / z, H / 2 - foc * d.dot(u) / z)
def unproject(cam, px, py, W, H, plane_p, plane_n):
    """the car point a photograph's pixel shows on a plane (a point and a normal, car axes)"""
    e, fw, r, u = camera_axes(cam); foc = H / 2 / math.tan(math.radians(cam['fov']) / 2); d = fw + r * ((px - W / 2) / foc) - u * ((py - H / 2) / foc)
    n = C(plane_n); t = (C(plane_p) - e).dot(n) / d.dot(n); q = e + d * t; return (round(q.x, 1), round(-q.y, 1), round(q.z, 1))
def fit_camera(pairs, W, H, guess, free=('eye', 'at', 'fov'), iters=60):
    """a camera fitted to landmarks: pairs of ((x, y, z) car mm, (px, py)); Gauss-Newton on the eye, the aim and the field of view"""
    import numpy as np
    keys = [(k, i) for k in ('eye', 'at') if k in free for i in range(3)] + ([('fov', None)] if 'fov' in free else []) + ([('roll', None)] if 'roll' in free else [])
    cam = {'eye': list(guess['eye']), 'at': list(guess['at']), 'fov': guess['fov'], 'roll': guess.get('roll', 0)}
    def get(c): return np.array([c[k][i] if i is not None else c[k] for k, i in keys], float)
    def put(v):
        c = {'eye': list(cam['eye']), 'at': list(cam['at']), 'fov': cam['fov'], 'roll': cam['roll']}
        for (k, i), x in zip(keys, v):
            if i is None: c[k] = float(x)
            else: c[k][i] = float(x)
        return c
    def res(v):
        c = put(v); return np.array([d for P, q in pairs for d in (project(c, P, W, H)[0] - q[0], project(c, P, W, H)[1] - q[1])])
    v = get(cam); lam = 1e-2; step = np.array([5.0 if i is not None else 0.2 for k, i in keys])
    for _ in range(iters):
        r0 = res(v); J = np.stack([(res(v + np.eye(len(v))[j] * step[j]) - r0) / step[j] for j in range(len(v))], 1)
        dv = np.linalg.solve(J.T @ J + lam * np.diag(np.diag(J.T @ J) + 1e-9), -J.T @ r0)
        if np.linalg.norm(res(v + dv)) < np.linalg.norm(r0): v = v + dv; lam *= 0.5
        else: lam *= 4
    c = put(v); r = res(v).reshape(-1, 2); c['rms'] = float(np.sqrt((r ** 2).sum(1).mean())); c['eye'] = [round(x, 1) for x in c['eye']]; c['at'] = [round(x, 1) for x in c['at']]; c['fov'] = round(c['fov'], 2)
    return c
