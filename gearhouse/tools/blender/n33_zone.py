# Trial (docs/systems/129 §7): one zone of the body shell (the bonnet and the front wing, nose corner included) built
# as a subdivision surface instead of typed points.
#   <venv>/bin/python tools/blender/n33_zone.py [out dir] [dissolve degrees] [subdivision levels]     (bpy as a Python module)
# In:  tools/blender/n33_zone_envelope.json  (tools/ref/n33_v4_gate.ts dump=... dumpsel=bonnet,wingF): the zone as drawn
#      now (its outline is the fit) and the main grid's points (the feature lines read off the blueprint)
# Out: <out>/zoneF.json  triangles: panel, positions, corner normals
# Steps: a coarse quad cage on the feature lines, both sides, welded on the centre line -> creases on the waist, the
# shut line and the bonnet's raised middle -> Catmull-Clark (one level, on the limit surface), the cage moved until the
# surface passes through the feature points -> the outline laid exactly on the current shell's -> limited dissolve of
# the flat parts down to the budget -> triangulate -> weighted normals.
import bpy, bmesh, json, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_point_line
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '../../render/car/n33/blender'); os.makedirs(OUT, exist_ok=True)
DISS = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0   # (dissolving the flat parts makes the two-tone edge wavy: off)
LEVEL = int(sys.argv[3]) if len(sys.argv) > 3 else 1         # 2: four times the triangles (to see what density alone buys)
ENV = json.load(open(os.path.join(HERE, 'n33_zone_envelope.json'))); G = ENV['grid']; FG = ENV['front']
BS, BC = [5, 7, 9, 11], [0, 1, 3, 5]         # the bumper's corner under the lamp (its grid's stations 5 .. 11, rows 0 .. 5): seam, shelf edge, the face's top, the pocket's top
ROWS = [0, 1, 2, 4, 6, 8, 12]                # the leading edge, the nose's roll, the arch's stations, the door's front edge
COLS = [0, 2, 3, 5, 7, 9, 11, 13]            # centre, raised middle and its ramp's foot, shut line, shoulder's break and foot, waist, lip
LCOLS = [13, 15, 17]                         # behind the arch: the lip down to the sill (rows 8 .. 12)
CREASE = {11: 1.0, 5: 0.3, 2: 0.4, 3: 0.4}   # column -> crease along it
def target(i, j):
    p = list(G[i][j])
    if (i, j) == (1, 11): p[1] = 872.0       # the typed shell has a 9 mm dent here (the waist's plan curve dips inside its neighbours)
    return Vector(p)

# ---- the cage
bm = bmesh.new(); vid = {}; tg = []
def vert(i, j, s):
    k = (i, j, 1 if j == 0 else s)
    if k not in vid: p = target(i, j); vid[k] = bm.verts.new((p.x, p.y * (1 if j == 0 else s), p.z)); tg.append(Vector(vid[k].co))
    return vid[k]
cr = bm.edges.layers.float.new('crease_edge')
for s in (1, -1):
    cells = [(ROWS[a], ROWS[a + 1], COLS[b], COLS[b + 1]) for a in range(len(ROWS) - 1) for b in range(len(COLS) - 1)]
    cells += [(ROWS[a], ROWS[a + 1], LCOLS[b], LCOLS[b + 1]) for a in range(5, 6) for b in range(2)]
    for i0, i1, j0, j1 in cells:
        q = [vert(i0, j0, s), vert(i1, j0, s), vert(i1, j1, s), vert(i0, j1, s)]
        f = bm.faces.new(q if s > 0 else q[::-1]); f.material_index = 0 if j1 <= 5 else 1; f.smooth = True
    for j, w in CREASE.items():
        for a in range(len(ROWS) - 1):
            e = bm.edges.get((vert(ROWS[a], j, s), vert(ROWS[a + 1], j, s)))
            if e: e[cr] = w
for s in (1, -1):        # the bumper's corner: an island of its own (the seam is a panel gap)
    def bv(a, c):
        k = ('b', a, c, s)
        if k not in vid: p = FG[a][c]; vid[k] = bm.verts.new((p[0], p[1] * s, p[2])); tg.append(Vector(vid[k].co))
        return vid[k]
    for a in range(3):
        for c in range(3):
            q = [bv(BS[a], BC[c]), bv(BS[a + 1], BC[c]), bv(BS[a + 1], BC[c + 1]), bv(BS[a], BC[c + 1])]; f = bm.faces.new(q[::-1] if s > 0 else q); f.material_index = 2; f.smooth = True; f.normal_update()
            if f.normal.dot(Vector((-1, 0.6 * s, 0.4))) < 0: f.normal_flip()
        bm.edges.get((bv(BS[a], 1), bv(BS[a + 1], 1)))[cr] = 0.5
bm.verts.index_update(); N = len(bm.verts); me = bpy.data.meshes.new('zone'); bm.to_mesh(me); bm.free()
for n in ('bonnet', 'wingF', 'bumperF'): me.materials.append(bpy.data.materials.new(n))
ob = bpy.data.objects.new('zone', me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = LEVEL; md.subdivision_type = 'CATMULL_CLARK'; md.use_limit_surface = True; md.boundary_smooth = 'PRESERVE_CORNERS'; md.use_creases = True
def limit():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); return [Vector(v.co) for v in ob.evaluated_get(dg).data.vertices[:N]]
for it in range(8):      # the cage moved until the limit surface passes through the feature points
    L = limit(); err = max((L[k] - tg[k]).length for k in range(N))
    for k in range(N): me.vertices[k].co += tg[k] - L[k]
    me.update()
print(f'cage: {N} points, {len(me.polygons)} quads; fit error {err:.2f} -> {max((a - b).length for a, b in zip(limit(), tg)):.3f} mm')
dg = bpy.context.evaluated_depsgraph_get(); fine = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = fine

# ---- the outline laid on the current shell's (the top's and the bumper corner's each on its own)
key = lambda p: (round(p.x * 10), round(p.y * 10), round(p.z * 10))
corner = [Vector((p[0], p[1] * s, p[2])) for a in range(5, 12) for p in FG[a][:6] for s in (1, -1)]; inc = lambda p: any((p - q).length < 0.3 for q in corner)
TA = [(t['panel'], [Vector(t['p'][k:k + 3]) for k in (0, 3, 6)]) for t in ENV['tris']]
GRP = [[q for n, q in TA if n != 'bumperF'], [q for n, q in TA if n == 'bumperF' and all(inc(p) for p in q)]]; T = GRP[0] + GRP[1]
bm = bmesh.new(); bm.from_mesh(fine)
def onseg(p, SEG):
    best = None
    for a, b in SEG:
        q, f = intersect_point_line(p, a, b); q = a if f < 0 else b if f > 1 else q
        if best is None or (q - p).length < (best - p).length: best = q
    return best
for g, TG in enumerate(GRP):
    use = {}
    for t in TG:
        for a in range(3):
            k = tuple(sorted((key(t[a]), key(t[(a + 1) % 3])))); use.setdefault(k, [0, t[a], t[(a + 1) % 3]])[0] += 1
    SEG = [(a, b) for n, a, b in use.values() if n == 1]; BV = list({key(p): p for s in SEG for p in s}.values())
    ing = lambda e: (e.link_faces[0].material_index == 2) == (g == 1)
    mine = [v for v in bm.verts if any(e.is_boundary and ing(e) for e in v.link_edges)]
    pairs = sorted(((v.co - p).length, vi, pi) for vi, v in enumerate(mine) for pi, p in enumerate(BV)); gotV, gotP, moved = set(), set(), 0.0
    for d, vi, pi in pairs:
        if d > 30: break
        if vi in gotV or pi in gotP: continue
        gotV.add(vi); gotP.add(pi); mine[vi].co = BV[pi]; moved = max(moved, d)
    for vi, v in enumerate(mine):
        if vi not in gotV: v.co = onseg(v.co, SEG)
    left = [p for pi, p in enumerate(BV) if pi not in gotP]
    for p in left:       # a point of the shell's outline the surface has none at: its edge split there
        best = None
        for e in bm.edges:
            if not e.is_boundary or not ing(e): continue
            q, f = intersect_point_line(p, e.verts[0].co, e.verts[1].co)
            if 0.02 < f < 0.98 and (best is None or (q - p).length < best[0]): best = ((q - p).length, e, f)
        if best: ne, nv = bmesh.utils.edge_split(best[1], best[1].verts[0], best[2]); nv.co = p
    print(f'outline {g}: {len(TG)} typed triangles, {len(BV)} shell points, {len(mine)} of the surface; {len(gotV)} matched (moved up to {moved:.1f} mm), {len(left)} added by splitting')

# ---- how far the surface stands from the typed one
bvh = BVHTree.FromPolygons([p for t in T for p in t], [(i, i + 1, i + 2) for i in range(0, len(T) * 3, 3)])
dd = [bvh.find_nearest(v.co)[3] for v in bm.verts]; print(f'distance to the typed shell at the points: mean {sum(dd) / len(dd):.1f}, max {max(dd):.1f} mm')

# ---- the flat parts dissolved, triangles, normals
import math
q0 = sum(len(f.verts) - 2 for f in bm.faces)
if DISS > 0: bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(DISS), use_dissolve_boundaries=False, verts=[v for v in bm.verts if not any(e.is_boundary for e in v.link_edges)], edges=[e for e in bm.edges if not e.is_boundary], delimit={'MATERIAL'})
for f in bm.faces:
    if len(f.verts) > 4: print('n-gon', len(f.verts))
bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
for f in bm.faces: f.smooth = True
for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(35))
bm.to_mesh(fine); bm.free()
wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 50; wn.mode = 'FACE_AREA_WITH_ANGLE'
dg = bpy.context.evaluated_depsgraph_get(); dg.update(); m = ob.evaluated_get(dg).data; cn = m.corner_normals; r1 = lambda v: round(v, 1); r3 = lambda v: round(v, 4)
tris = [{'m': ('bonnet', 'wingF', 'bumperF')[p.material_index], 'p': [r1(c) for v in p.vertices for c in m.vertices[v].co], 'n': [r3(c) for l in p.loop_indices for c in cn[l].vector]} for p in m.polygons]
cut = [[r1(sum(p[k] for p in t) / 3) for k in range(3)] for t in GRP[1]]   # the bumper's typed triangles this replaces (their middles)
json.dump({'tris': tris, 'cut': cut}, open(os.path.join(OUT, 'zoneF.json'), 'w'), separators=(',', ':'))
print(f'zone: {q0} triangles subdivided -> {len(tris)} after dissolving at {DISS} deg (the typed zone: {len(T)}); bonnet {sum(t["m"] == "bonnet" for t in tris)}, wing {sum(t["m"] == "wingF" for t in tris)}, bumper corner {sum(t["m"] == "bumperF" for t in tris)}')
