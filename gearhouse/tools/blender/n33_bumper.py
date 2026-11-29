# Trial (docs/systems/129): the front bumper built with Blender's modelling operations instead of typed vertex lists.
#   <venv>/bin/python tools/blender/n33_bumper.py [out dir]     (bpy as a Python module; pip install bpy pillow numpy)
# In:  tools/blender/n33_bumper_envelope.json  the current bumper's skin (tools/ref/n33_v4_gate.ts dump=...), the envelope
# Out: <out>/bumperF.json (triangles: positions, corner normals, uvs, material class) and <out>/bumperF.png (baked 512²)
# Steps: sample the envelope into a clean surface -> a thick solid, mirrored -> cut the openings with boolean prisms whose
# outlines are rounded polygons laid on the surface -> bevel the mouths -> drop the back -> limited dissolve -> triangulate
# -> sharp edges + weighted normals -> smart UV project -> bake flat colours (emission) with Cycles.
import bpy, bmesh, json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '../../render/car/n33/blender'); os.makedirs(OUT, exist_ok=True)
ENV = json.load(open(os.path.join(HERE, 'n33_bumper_envelope.json')))
# materials: 0 paint, 1 back (dropped), 2 recess dark, 3 mesh (front), 4 lip, 5 fog pocket, 6 lip tray, 7 step wall, 8 step floor, 9 mesh (side)
PAINT, BACK, DARK, MESH, LIP, FOG, TRAY, STEPW, STEPF, MESHS = range(10)
FOG_C, FOG_R = (668.0, 359.0), 30.0      # the fog lamp's centre (y, z) and radius, read off the museum photograph

# ---- 1. the envelope as a depth field over (s along the plan curve, z) -------------------------------------------
skin = [t['p'] for t in ENV['tris'] if t['panel'] in ('bumperF', 'lipF', 'lipTray')]
V = [Vector(p[k:k + 3]) for p in skin for k in (0, 3, 6)]; bvh = BVHTree.FromPolygons(V, [(i, i + 1, i + 2) for i in range(0, len(V), 3)])
half = [(p[0], p[1]) for p in ENV['lipTop']] + [(780.0, 892.0)]
poly = np.array([(x, -y) for x, y in half[:0:-1]] + half)
seg = np.hypot(*np.diff(poly, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); tt = np.arange(0, cum[-1], 4.0)
dense = np.stack([np.interp(tt, cum, poly[:, 0]), np.interp(tt, cum, poly[:, 1])], 1)
k = 21; pad = np.concatenate([np.repeat(dense[:1], k, 0), dense, np.repeat(dense[-1:], k, 0)]); ker = np.ones(2 * k + 1) / (2 * k + 1)
sm = np.stack([np.convolve(pad[:, 0], ker, 'valid'), np.convolve(pad[:, 1], ker, 'valid')], 1)
tan = np.gradient(sm, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; nrm = np.stack([-tan[:, 1], tan[:, 0]], 1)
arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(sm, axis=0).T))]); arc -= np.interp(0.0, sm[:, 1], arc)   # s = 0 on the centre line
OFFS = 300.0
def ray(s):
    o = np.array([np.interp(s, arc, sm[:, 0]), np.interp(s, arc, sm[:, 1])]); n = np.array([np.interp(s, arc, nrm[:, 0]), np.interp(s, arc, nrm[:, 1])]); n /= np.linalg.norm(n); return o + n * OFFS, -n
def cast(s, z):
    o, d = ray(s); h = bvh.ray_cast(Vector((o[0], o[1], z)), Vector((d[0], d[1], 0)), OFFS + 220); return h[3] if h[0] is not None else None
SMAX = arc[-1] - 30; DS = 6.0; ss = np.arange(0, SMAX, DS); Z0, Z1 = 160.2, 589.8; zz = np.linspace(Z0, Z1, 64)
D = np.full((len(zz), len(ss)), np.nan)
for j, z in enumerate(zz):
    for i, s in enumerate(ss):
        h = cast(s, z)
        if h is not None: D[j, i] = h
known = ~np.isnan(D); send = np.array([ss[np.where(known[j])[0].max()] for j in range(len(zz))])
for j, z in enumerate(zz):   # the arch's edge, found to a fraction of a millimetre
    a, b = send[j], send[j] + DS
    for _ in range(12):
        m = (a + b) / 2
        if cast(m, z) is not None: a = m
        else: b = m
    send[j] = a
F = np.where(known, D, np.nanmean(D))
for _ in range(4000):      # the openings (and what lies past the arch): filled smoothly from the skin round them
    P_ = np.pad(F, 1, mode='edge'); F = np.where(known, D, (P_[:-2, 1:-1] + P_[2:, 1:-1] + P_[1:-1, :-2] + P_[1:-1, 2:]) / 4)
def depth(s, z):
    fs = min(max(abs(s) / DS, 0), len(ss) - 1.001); fz = min(max((z - Z0) / (Z1 - Z0) * (len(zz) - 1), 0), len(zz) - 1.001); i, j = int(fs), int(fz); u, v = fs - i, fz - j
    return F[j, i] * (1 - u) * (1 - v) + F[j, i + 1] * u * (1 - v) + F[j + 1, i] * (1 - u) * v + F[j + 1, i + 1] * u * v
def surf(s, z, back=0.0):
    o, d = ray(abs(s)); t = depth(s, z) + back; p = Vector((o[0] + d[0] * t, (o[1] + d[1] * t) * (1 if s >= 0 else -1), z)); return p
def sdir(s): o, d = ray(abs(s)); return Vector((d[0], d[1] * (1 if s >= 0 else -1), 0))
def s_end(z): return float(np.interp(z, zz, send))
def s_of(z, y=None, x=None):
    a, b = 0.0, s_end(z)
    for _ in range(40):
        m = (a + b) / 2; p = surf(m, z)
        if (p.y < y if y is not None else p.x < x): a = m
        else: b = m
    return (a + b) / 2

# ---- 2. the base: a coarse grid on the creases, thick, mirrored ---------------------------------------------------
ROWS = [Z0, 172.0, 265.0, 320.0, 380.0, 444.0, 500.0, 550.0, Z1]
ycols = [0.0, 158.0, 333.0, 404.0, 500.0, 592.0, 680.0, 748.0, 790.0]; xcols = [403.0, 474.0]
def cols(z):
    c = [s_of(z, y=y) for y in ycols] + [s_of(z, x=x) for x in xcols]; e = s_end(z); return c + [(c[-1] + e) / 2, e]
bm = bmesh.new(); THICK = 160.0
grid = [[(bm.verts.new(surf(s, z)), bm.verts.new(surf(s, z, THICK))) for s in cols(z)] for z in ROWS]; NC = len(grid[0])
def face(vs, mat):
    f = bm.faces.new(vs); f.material_index = mat; return f
for j in range(len(ROWS) - 1):
    for i in range(NC - 1):
        face([grid[j][i][0], grid[j][i + 1][0], grid[j + 1][i + 1][0], grid[j + 1][i][0]], LIP if ROWS[j + 1] <= 265.0 else PAINT)
        face([grid[j][i][1], grid[j + 1][i][1], grid[j + 1][i + 1][1], grid[j][i + 1][1]], BACK)
    face([grid[j][NC - 1][0], grid[j][NC - 1][1], grid[j + 1][NC - 1][1], grid[j + 1][NC - 1][0]], BACK)
for i in range(NC - 1):
    face([grid[0][i][0], grid[0][i][1], grid[0][i + 1][1], grid[0][i + 1][0]], BACK); face([grid[-1][i][0], grid[-1][i + 1][0], grid[-1][i + 1][1], grid[-1][i][1]], BACK)
bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis='Y', merge_dist=0.05); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
MATS = []
for n in ('paint', 'back', 'dark', 'mesh', 'lip', 'fog', 'tray', 'stepw', 'stepf', 'meshs'): MATS.append(bpy.data.materials.new(n))
def obj_from(bm_, name):
    me = bpy.data.meshes.new(name); bm_.to_mesh(me); bm_.free(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for m in MATS: me.materials.append(m)
    return ob
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
body = obj_from(bm, 'bumperF')

# ---- 3. the openings: rounded outlines laid on the surface, cut as prisms -----------------------------------------
def rounded(corners, segs):
    """corners (s, z, radius) of a convex polygon in the surface's own (s, z); each corner an arc of `segs` pieces"""
    out = []; n = len(corners)
    for i, (s, z, r) in enumerate(corners):
        p = Vector((s, z)); a = (Vector(corners[i - 1][:2]) - p).normalized(); b = (Vector(corners[(i + 1) % n][:2]) - p).normalized()
        half_ = a.angle(b) / 2; dist = r / math.tan(half_); c = p + (a + b).normalized() * (r / math.sin(half_)); p0, p1 = p + a * dist - c, p + b * dist - c
        a0 = math.atan2(p0.y, p0.x); da = math.atan2(p1.y, p1.x) - a0; da = (da + math.pi) % (2 * math.pi) - math.pi
        for q in range(segs + 1): t = a0 + da * q / segs; out.append((c.x + r * math.cos(t), c.y + r * math.sin(t)))
    return out
def rect(s0, s1, z0, z1, r): return [(s0, z0, r), (s1, z0, r), (s1, z1, r), (s0, z1, r)]
def prism(cb, outline, depth_, wall, floor, follow=False):
    pts = [surf(s, z) for s, z in outline]; ds = [sdir(s) for s, z in outline]; d = sum(ds, Vector()).normalized()
    top = [cb.verts.new(p - d * 90) for p in pts]; deep = max(p.dot(d) for p in pts) + depth_
    bot = [cb.verts.new(p + (d * depth_ if follow else d * (deep - p.dot(d)))) for p in pts]; n = len(pts); fs = []
    for i in range(n): fs.append(face_c(cb, [top[i], top[(i + 1) % n], bot[(i + 1) % n], bot[i]], wall))
    fs.append(face_c(cb, top, wall)); fs.append(face_c(cb, bot[::-1], floor)); bmesh.ops.recalc_face_normals(cb, faces=fs)
def face_c(cb, vs, mat): f = cb.faces.new(vs); f.material_index = mat; return f
def both(cb, outline, *a, **k):
    prism(cb, outline, *a, **k); prism(cb, [(-s, z) for s, z in outline][::-1], *a, **k)
def cut(cb):
    c = obj_from(cb, 'cutter'); m = body.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = c
    bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(c)
sy = lambda y, z: s_of(z, y=y); sx = lambda x, z: s_of(z, x=x)
A = bmesh.new()
it, ib = sy(346, 458), sy(381, 262)
prism(A, rounded([(-ib, 262, 20), (ib, 262, 20), (it, 458, 24), (-it, 458, 24)], 2), 50, DARK, MESH)                      # the intake: wider at its foot
both(A, rounded(rect(sy(176, 498), sy(364, 498), 478, 518, 9), 1), 26, DARK, DARK)                                        # the bar ducts over it
both(A, rounded(rect(sy(410, 357), sy(750, 357), 276, 438, 22), 2), 8, STEPW, STEPF, follow=True)                         # the pocket's shallow surround
both(A, rounded(rect(sx(420, 368), sx(546, 368), 290, 446, 13), 2), 26, DARK, MESHS)                                      # the upright duct ahead of the wheel
both(A, rounded(rect(sy(598, 215), sy(716, 215), 198, 232, 8), 1), 20, DARK, DARK)                                        # the brake slot in the lip
prism(A, rounded(rect(-sy(372, 218), sy(372, 218), 186, 250, 10), 1), 9, TRAY, TRAY, follow=True)                         # the lip's centre tray
cut(A)
B = bmesh.new()
both(B, rounded(rect(sy(438, 359), sy(572, 359), 298, 420, 11), 1), 48, DARK, MESH)                                       # the pocket's inner half: mesh
both(B, rounded(rect(sy(602, 359), sy(732, 359), 298, 420, 11), 1), 48, DARK, FOG)                                        # its outer half: the fog lamp's
cut(B)

# ---- 4. bevel the mouths, drop the back, tidy, triangulate, normals -----------------------------------------------
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == BACK], context='FACES')
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.02)
def mouth(e):
    m = sorted(f.material_index for f in e.link_faces)
    return len(m) == 2 and ((m[0] == PAINT and m[1] in (DARK, STEPW)) or m == [DARK, STEPF])
edges = [e for e in bm.edges if mouth(e)]
bmesh.ops.bevel(bm, geom=edges, offset=4.5, offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES', clamp_overlap=True, material=-1)
bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(2.5), verts=bm.verts[:], edges=bm.edges[:], delimit={'MATERIAL'})
bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
for f in bm.faces: f.smooth = True
bm.to_mesh(body.data); bm.free(); me = body.data
me.set_sharp_from_angle(angle=math.radians(38))
bpy.context.view_layer.objects.active = body; body.select_set(True)
w = body.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60; bpy.ops.object.modifier_apply(modifier='wn')

# ---- 5. UVs and the baked picture ---------------------------------------------------------------------------------
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.012); bpy.ops.object.mode_set(mode='OBJECT')
RES = 512; img = bpy.data.images.new('bumperF', RES, RES, alpha=False); img.generated_color = (1, 1, 1, 1)
rgb = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + (1,)
def setup(mat, build):
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0], out.inputs['Surface'])
    N = lambda t, **k: [n := nt.nodes.new(t), [setattr(n, a, v) for a, v in k.items()]][0]; L = nt.links.new
    def M(op, a, b=None):
        n = N('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    def mix(f, c0, c1):
        n = N('ShaderNodeMix', data_type='RGBA'); L(f, n.inputs[0]); n.inputs[6].default_value = c0 if isinstance(c0, tuple) else (0, 0, 0, 1); n.inputs[7].default_value = c1 if isinstance(c1, tuple) else (0, 0, 0, 1)
        for sock, c in ((6, c0), (7, c1)):
            if not isinstance(c, tuple): L(c, n.inputs[sock])
        return n.outputs[2]
    co = N('ShaderNodeSeparateXYZ'); L(N('ShaderNodeTexCoord').outputs['Object'], co.inputs[0])
    c = build(co.outputs, M, mix)
    if isinstance(c, tuple): em.inputs[0].default_value = c
    else: L(c, em.inputs[0])
    t = N('ShaderNodeTexImage'); t.image = img; nt.nodes.active = t
def weave(a, b, pitch, wire):
    def f(o, M, mix):
        ay = M('ABSOLUTE', o[a]); u = M('DIVIDE', M('ADD', ay, o[b]), pitch); v = M('DIVIDE', M('SUBTRACT', ay, o[b]), pitch)
        d = M('MINIMUM', M('ABSOLUTE', M('SUBTRACT', M('FRACT', u), 0.5)), M('ABSOLUTE', M('SUBTRACT', M('FRACT', v), 0.5)))
        return mix(M('LESS_THAN', d, wire), rgb('#0e0f11'), rgb('#555a61'))
    return f
def fog(o, M, mix):
    dy = M('SUBTRACT', M('ABSOLUTE', o[1]), FOG_C[0]); dz = M('SUBTRACT', o[2], FOG_C[1]); r = M('SQRT', M('ADD', M('MULTIPLY', dy, dy), M('MULTIPLY', dz, dz)))
    hy = M('SUBTRACT', dy, -9.0); hz = M('SUBTRACT', dz, 10.0); h = M('SQRT', M('ADD', M('MULTIPLY', hy, hy), M('MULTIPLY', hz, hz)))
    lens = mix(M('LESS_THAN', h, 7.0), mix(M('LESS_THAN', r, FOG_R * 0.55), rgb('#e58a17'), rgb('#f2a531')), rgb('#ffe2a0'))
    return mix(M('LESS_THAN', r, FOG_R + 5), rgb('#1d1e21'), mix(M('LESS_THAN', r, FOG_R), rgb('#08080a'), lens))
flat = lambda h: (lambda o, M, mix: rgb(h))
for i, b in enumerate([flat('#ffffff'), flat('#000000'), flat('#17181a'), weave(1, 2, 15.0, 0.11), flat('#3b3e44'), fog, flat('#26282c'), flat('#ffffff'), flat('#ffffff'), weave(0, 2, 15.0, 0.11)]): setup(MATS[i], b)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 16; sc.render.bake.margin = 6
sc.view_settings.view_transform = 'Standard'
bpy.ops.object.bake(type='EMIT')
img.filepath_raw = os.path.join(OUT, 'bumperF.png'); img.file_format = 'PNG'; img.save()
from PIL import Image
Image.open(os.path.join(OUT, 'bumperF.png')).convert('RGB').save(os.path.join(OUT, 'bumperF.png'), optimize=True)

# ---- 6. out -------------------------------------------------------------------------------------------------------
me = body.data; me.calc_loop_triangles(); uv = me.uv_layers.active.data; cn = me.corner_normals; CLS = ['paint', '', 'dark', 'mesh', 'lip', 'fog', 'tray', 'paint', 'paint', 'mesh']
tris = []; by = {}
for t in me.loop_triangles:
    c = CLS[t.material_index]; by[c] = by.get(c, 0) + 1
    tris.append({'m': c, 'p': [round(v, 2) for l in t.loops for v in me.vertices[me.loops[l].vertex_index].co], 'n': [round(v, 3) for l in t.loops for v in cn[l].vector], 'uv': [round(v, 4) for l in t.loops for v in uv[l].uv]})
json.dump({'texture': 'bumperF.png', 'tris': tris}, open(os.path.join(OUT, 'bumperF.json'), 'w'), separators=(',', ':'))
print('triangles', len(tris), by, 'vertices', len(me.vertices))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ.get('BL_SCRATCH', '/tmp'), 'n33_bumper.blend'))
