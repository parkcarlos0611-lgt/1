# The protagonist's head, second build (docs/systems/149 §8-2 S1b, docs/systems/150 §1): an anime head made the way
# the anime 3D games make theirs, matched to the user's style picture (docs/reference/protagonist/user_style_ref.png):
#   - the skull: a signed distance shape (a cranium ellipsoid smooth-joined to a lower face lofted from front, side and
#     jaw profiles read off the picture, a small nose ridge), sampled as a clean quad grid on rays from the head's middle;
#     the grid's rows and columns are placed on the features (brow, eyes, nose tip, mouth, chin; the face's middle, the
#     eyes' inner, middle and outer columns, the cheek, the jaw's turn), then triangulated in bmesh;
#   - the face's normals: taken from an ellipsoid proxy (a "data transfer" from a sphere-like shape), so the two-tone
#     shade falls as one clean shape across the face, with no blotches under the nose or the cheek;
#   - the face: painted, not modelled. An expression atlas (3 x 2 cells of 512 px) drawn here as vectors at twice the
#     size and reduced: anime eyes (tall iris with a gradient, pupil, two highlights, a thick upper lash with an outer
#     flick, a lower lash hint), brows, the nose's small shade, mouths; neutral, smile, angry, surprised, blink, talk;
#   - the hair (docs/systems/149 §8-3): about 18 large plate clumps flowing out of a whorl on the crown, in three layers
#     (the scalp's own hair-coloured, inflated cap; big mid plates fanned round the head; the bangs and the locks by
#     the ears over them), each a bent plate with a flat diamond section whose ridge faces out and up, tapering to a
#     point; laid out to the picture's silhouette from the front, three-quarter and side;
#   - ears: a rim round a hollow; the neck a slim smooth tube in the skin's shade (both on the atlas's plain corners).
#   python3.13 tools/blender/chars/protag_head.py [out dir]      (default render/char/protag/head)
# Writes char.json (render/char/charpkg.ts), one file a part and level of detail, and face.png. Runs as plain Python
# with the bpy module (bmesh, mathutils), or inside Blender, where it also leaves the two models in the scene.
#
# Modelling space: metres, F forward (the face's way), R the head's right, Z up, the chin's bottom at Z 0. The export
# turns it onto the cars' axes (render/car/pkg.ts): x back from the face (mm, 0 at the foremost point), y to the left,
# z up (the neck's foot at z 0); each triangle wound so its cross product points out.
import math, json, os, sys
import bpy, bmesh  # the bpy module brings mathutils and bmesh with it
from mathutils import Vector, geometry
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else os.path.join(ROOT, 'render', 'char', 'protag', 'head')

# ---------------------------------------------------------------------------------------------------------------------
# The shape. Read off the picture's front head (430 px chin to skull top = 0.22 m): face half width 0.072 at the eyes,
# eyes at 0.45 of the skull's height, ears from the eyes' line to the nose, a short narrow lower face with a soft point.
# ---------------------------------------------------------------------------------------------------------------------
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k * 0.25
def ellipsoid(p, c, r):
    q = Vector(((p.x - c[0]) / r[0], (p.y - c[1]) / r[1], (p.z - c[2]) / r[2])); k0 = q.length
    k1 = Vector(((p.x - c[0]) / r[0] ** 2, (p.y - c[1]) / r[1] ** 2, (p.z - c[2]) / r[2] ** 2)).length or 1e-9
    return k0 * (k0 - 1.0) / k1
def table(T, z):
    """a smooth reading of a profile table [(z, value)]: Catmull-Rom through its rows, flat past its ends"""
    if z <= T[0][0]: return T[0][1]
    if z >= T[-1][0]: return T[-1][1]
    for i in range(len(T) - 1):
        if T[i][0] <= z <= T[i + 1][0]:
            p0 = T[max(0, i - 1)][1]; p1 = T[i][1]; p2 = T[i + 1][1]; p3 = T[min(len(T) - 1, i + 2)][1]; t = (z - T[i][0]) / (T[i + 1][0] - T[i][0])
            return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
# the lower face's sections, read off the picture (its face 0.140 m across at the eyes; chin Z 0, mouth 0.0255, nose
# tip 0.043, eyes 0.084, brows 0.119): half width (the front view: a jaw wide down to the mouth, then a quick turn to a
# soft, flat-bottomed chin), the front (the side view; the eyes a little in from the brow), the back (the jaw's
# underside, rising from the chin to under the ear), the front's squareness (the face's front plane)
HALF = [(-0.004, 0.0110), (0.000, 0.0190), (0.0076, 0.0315), (0.015, 0.0430), (0.023, 0.0530), (0.035, 0.0630), (0.050, 0.0700),
        (0.065, 0.0750), (0.084, 0.0770), (0.100, 0.0775), (0.120, 0.0775), (0.140, 0.0775)]
FRONT = [(-0.004, 0.062), (0.000, 0.068), (0.010, 0.075), (0.025, 0.078), (0.043, 0.080), (0.060, 0.081), (0.084, 0.080),
         (0.105, 0.084), (0.125, 0.088), (0.140, 0.090)]
BACK = [(-0.004, 0.058), (0.000, 0.050), (0.008, 0.030), (0.016, 0.010), (0.026, -0.010), (0.040, -0.026), (0.060, -0.040),
        (0.080, -0.050), (0.100, -0.056), (0.140, -0.060)]
SQ = [(-0.004, 2.0), (0.010, 2.3), (0.030, 2.8), (0.055, 4.0), (0.075, 5.2), (0.098, 5.2), (0.118, 4.2), (0.140, 3.0)]
CRANIUM = ((-0.014, 0.0, 0.134), (0.101, 0.080, 0.088))   # no wider than the face at the eyes: the picture's face is 0.31 eye widths a side
NOSE = (Vector((0.079, 0.0, 0.074)), Vector((0.091, 0.0, 0.046)), 0.0015, 0.0040)   # bridge root, tip, their radii
ZMAX = 0.140
def lower_face(p):
    z = min(max(p.z, -0.004), ZMAX); w, f, b, n = table(HALF, z), table(FRONT, z), table(BACK, z), table(SQ, z)
    m = b + (f - b) * 0.42
    if p.x >= m: u = (p.x - m) / (f - m); e = n
    else: u = (m - p.x) / (m - b); e = 2.1
    v = abs(p.y) / w; rho = (abs(u) ** e + v ** e) ** (1.0 / e); d = (rho - 1.0) * min(w, f - m) * 0.9
    if p.z < -0.004: d = max(d, -0.004 - p.z)
    if p.z > ZMAX: d = max(d, p.z - ZMAX)
    return d
def nose(p):
    a, b, ra, rb = NOSE; ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.dot(ab))); c = a + ab * t
    q = p - c; q.y *= 1.35; return q.length - (ra + (rb - ra) * t)
def head_sdf(p):
    d = smin(ellipsoid(p, *CRANIUM), lower_face(p), 0.022)
    return smin(d, nose(p), 0.007)

C0 = Vector((0.0, 0.0, 0.095))       # the rays' origin: inside both the cranium and the face
def ray_hit(d):
    """the head's surface along the ray from C0 in direction d (first crossing outward)"""
    t0, t1 = 0.0, 0.004
    while t1 < 0.3 and head_sdf(C0 + d * t1) < 0: t0, t1 = t1, t1 + 0.004
    for _ in range(30):
        tm = (t0 + t1) / 2
        if head_sdf(C0 + d * tm) < 0: t0 = tm
        else: t1 = tm
    return C0 + d * ((t0 + t1) / 2)
def ray_dir(th, ph): return Vector((math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph)))

# the ellipsoid proxy whose normals the face takes (wide across, so the face's front stays mostly one tone)
PROXY = ((-0.030, 0.0, 0.090), (0.112, 0.082, 0.150))
def proxy_n(p):
    c, r = PROXY; return Vector(((p.x - c[0]) / r[0] ** 2, (p.y - c[1]) / r[1] ** 2, (p.z - c[2]) / r[2] ** 2)).normalized()

# the hair's line on the skull: below it skin, above it the hair's cap (by azimuth, degrees from the face)
HAIRLINE = [(0, 0.154), (30, 0.151), (55, 0.143), (72, 0.124), (84, 0.096), (96, 0.092), (110, 0.095), (125, 0.075), (145, 0.045), (180, 0.035)]
def hairline(th): return table([(math.radians(a), z) for a, z in HAIRLINE], abs(th))
def inflate(p, th):
    """how far the hair's cap stands off the skull: more on the crown and the back (the picture's big hair)"""
    up = max(0.0, min(1.0, (p.z - 0.10) / 0.12)); back = max(0.0, min(1.0, (abs(th) - math.radians(60)) / math.radians(90)))
    return 0.007 + 0.008 * up + 0.008 * back

# ---------------------------------------------------------------------------------------------------------------------
class Part:
    """one material's triangles: each corner its point, normal and (face) cell uv; region for a face half"""
    def __init__(s, name, mat, region=None): s.name, s.mat, s.region, s.T = name, mat, region, []
    def tri(s, a, b, c, out, normals=None, uv=None):
        """a triangle wound so its normal points away from `out`'s inside point"""
        n = (b - a).cross(c - a)
        if n.length < 1e-12: return
        if n.dot((a + b + c) / 3 - out) < 0: b, c = c, b; normals = normals and [normals[0], normals[2], normals[1]]; uv = uv and [uv[0], uv[2], uv[1]]
        fn = (b - a).cross(c - a).normalized(); s.T.append(([a.copy(), b.copy(), c.copy()], normals or [fn, fn, fn], uv))

# the atlas's cell covers the face seen from the front: R -0.08..0.08, Z 0.155 (top) .. -0.005
CELL_R, CELL_TOP, CELL_H = 0.08, 0.155, 0.16
SPLIT = 0.058                      # the face's halves: the eyes' cells above (lower lids at 0.068), the mouth's below (nose tip 0.043)
SWATCH_SKIN, SWATCH_SHADE = (0.015, 0.985), (0.985, 0.985)     # plain corners of every cell: the skin, the neck's shade
def face_uv(p): return ((CELL_R - p.y) / (2 * CELL_R), (CELL_TOP - p.z) / CELL_H)   # the head's right shows on the picture's left

def skull(close):
    """the skull's grid: columns by azimuth (dense across the face; the eyes' inner corners at 14, middles at 29, outer
    corners at 48 degrees), rows by elevation from C0 (on the features)"""
    cols = [0, 7, 14, 21, 29, 38, 48, 59, 71, 84, 100, 120, 145, 180] if close else [0, 12, 26, 42, 60, 82, 110, 145, 180]
    TH = sorted(set([math.radians(a) for a in cols] + [-math.radians(a) for a in cols if 0 < a < 180]))
    # rows on the features, seen from C0: chin -54, mouth -42, nose tip -30, eyes -7, brows 17
    rows = ([-74, -64, -58, -54, -48, -42, -36, -30, -24, -17, -12, -7, -2, 4, 10, 17, 25, 36, 50, 66] if close else
            [-68, -57, -46, -35, -24, -12, 0, 14, 30, 50, 70])
    PH = [math.radians(a) for a in rows]
    bm = bmesh.new(); grid = []
    for ph in PH:
        row = []
        for th in TH:
            p = ray_hit(ray_dir(th, ph)); v = bm.verts.new(p); row.append(v)
        grid.append(row)
    top = bm.verts.new(ray_hit(Vector((0, 0, 1)))); bot = bm.verts.new(ray_hit(Vector((0, 0, -1))))
    nT = len(TH)
    for i in range(len(PH) - 1):
        for k in range(nT):
            k2 = (k + 1) % nT; bm.faces.new((grid[i][k], grid[i][k2], grid[i + 1][k2], grid[i + 1][k]))
    for k in range(nT):
        k2 = (k + 1) % nT; bm.faces.new((grid[-1][k], grid[-1][k2], top)); bm.faces.new((bot, grid[0][k2], grid[0][k]))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - C0) < 0: f.normal_flip()
    bm.normal_update()
    # hair cover: a face is hair when its middle is over the hairline; a vertex every face round it covers is inflated
    def th_of(p): return math.atan2(p.y, p.x)
    bm.verts.index_update(); bm.faces.index_update()
    hairf = {f.index: (lambda c: c.z > hairline(th_of(c)))(f.calc_center_median()) for f in bm.faces}
    real_n = {v.index: v.normal.copy() for v in bm.verts}
    for v in bm.verts:
        if v.link_faces and all(hairf[f.index] for f in v.link_faces):
            d = (v.co - C0).normalized(); v.co = v.co + d * inflate(v.co, th_of(v.co))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) == 4], quad_method='BEAUTY')
    bm.faces.index_update()
    eyes, mouth, hair = Part('face_eyes', 'face', 'eyes'), Part('face_mouth', 'face', 'mouth'), Part('hair', 'hair')
    for f in bm.faces:
        pts = [v.co.copy() for v in f.verts]; c = sum(pts, Vector()) / 3
        if c.z > hairline(th_of(c)) and all(c2.z > hairline(th_of(c2)) - 0.004 for c2 in pts):
            hair.tri(*pts, C0); continue
        nn, uv = [], []
        for v in f.verts:
            r = real_n[v.index]; w = max(0.0, min(1.0, (r.z + 0.85) / 0.4))     # the jaw's underside keeps its own normal
            nn.append((proxy_n(v.co) * w + r * (1 - w)).normalized())
        front = all(abs(th_of(p)) < math.radians(80) and p.z > -0.002 and (p - C0).normalized().z > math.sin(math.radians(-60)) for p in pts)
        uv = [face_uv(p) for p in pts] if front else [SWATCH_SKIN] * 3
        (eyes if c.z > SPLIT else mouth).tri(*pts, C0, nn, uv)
    bm.free(); return eyes, mouth, hair

def ears(close, eyes, mouth):
    """each ear: a rim round a hollow, standing off the skull's side more at the back; smooth normals, the skin's swatch"""
    E = [(-0.010, 0.088), (-0.020, 0.093), (-0.031, 0.090), (-0.038, 0.078), (-0.037, 0.062), (-0.030, 0.049), (-0.022, 0.040), (-0.013, 0.039)]
    if not close: E = E[::2]
    for side in (1, -1):
        def on(F, z, out):
            q = Vector((F, side * 0.04, z))
            while head_sdf(q) < 0: q.y += side * 0.001
            back = max(0.0, (-0.010 - F) / 0.028); return q + Vector((0, side * (out * (0.35 + 0.65 * back) - 0.002), 0))
        rim = [on(F, z, 0.030) for F, z in E]; hollow = on(-0.022, 0.067, 0.010); root = [on(F, z, 0.0) for F, z in E]
        mid = Vector((-0.024, side * 0.03, 0.066)); n_out = Vector((-0.25, side, 0.0)).normalized()
        for j in range(len(E)):
            j2 = (j + 1) % len(E); part = eyes if (rim[j].z + rim[j2].z) / 2 > SPLIT else mouth
            sm = lambda p: ((p - mid).normalized() * 0.5 + n_out * 0.5).normalized()
            part.tri(root[j], root[j2], rim[j2], mid, [sm(root[j]), sm(root[j2]), sm(rim[j2])], [SWATCH_SKIN] * 3)
            part.tri(root[j], rim[j2], rim[j], mid, [sm(root[j]), sm(rim[j2]), sm(rim[j])], [SWATCH_SKIN] * 3)
            part.tri(rim[j], rim[j2], hollow, mid - n_out * 0.05, [n_out, n_out, n_out], [SWATCH_SHADE] * 3)

def neck(close, mouth):
    """a slim tube from under the jaw down to the collar, in the skin's shade (the chin's shadow, as the picture has it)"""
    n = 10 if close else 6; ctr = Vector((-0.014, 0, 0)); rx, ry = 0.040, 0.039
    ring = lambda z, s: [Vector((ctr.x + rx * s * math.cos(2 * math.pi * k / n), ry * s * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
    A, B = ring(-0.045, 1.08), ring(0.040, 1.0)
    for k in range(n):
        k2 = (k + 1) % n; na = lambda p: Vector((p.x - ctr.x, p.y, 0)).normalized(); inn = Vector((ctr.x, 0, 0.0))
        mouth.tri(A[k], A[k2], B[k2], inn, [na(A[k]), na(A[k2]), na(B[k2])], [SWATCH_SHADE] * 3)
        mouth.tri(A[k], B[k2], B[k], inn, [na(A[k]), na(B[k2]), na(B[k])], [SWATCH_SHADE] * 3)

# ---------------------------------------------------------------------------------------------------------------------
# The hair (docs/systems/149 §8-3): few, large plate clumps in three layers, every one flowing out of the crown's whorl,
# shaped to the picture's silhouette from the front, three-quarter and side:
#   - the base: the scalp's own hair-coloured cap, inflated (skull() above);
#   - the mid layer: big plates radiating from the whorl like a sunburst: tall ones on top, two a side out past the face
#     (twice its width, as the picture has it), the back sweeping back and down, the nape's point;
#   - the front layer: the bangs (a long middle lock down between the brows, one each way out of it, the forehead seen
#     between them), the sideburn locks down in front of the ears and the low temple locks behind them.
# Each clump is a bent plate: a flat diamond section (wide across, thin through) swept along a bezier from its root on
# the cap to its tip, tapering to a point; its ridge faces out and up, so the two upper facets take the light (one
# brighter) and the underside stays dark. Each row: (tip F R Z, root pull toward the whorl 0..1, half width, half
# thickness, bulge, the way its broad side faces: 'f' forward (seen broad from the front), 'r' out from the head
# (lying on it), 's' to the side (the back's, broad from the side)). A bang's tip F None: just in front of the forehead there.
# ---------------------------------------------------------------------------------------------------------------------
WHORL = Vector((-0.040, -0.012, 0.236))
CLUMPS = [
    # the mid layer: the top's tall plates (the tallest a little to the head's left, as the picture has it), leaning
    # apart, not a crown: their heights and leans differ; broad seen from the front
    ((-0.010, 0.025, 0.294), 0.30, 0.054, 0.016, 0.014, 'f'), ((0.000, 0.108, 0.262), 0.30, 0.052, 0.016, 0.014, 'f'),
    ((-0.115, 0.010, 0.276), 0.25, 0.054, 0.016, 0.012, 's'), ((0.002, -0.080, 0.274), 0.30, 0.052, 0.016, 0.014, 'f'),
    # the sides: an upper plate out and up, a middle one straight out (the face's width twice over); broad from the front
    ((0.010, 0.170, 0.222), 0.35, 0.056, 0.016, 0.014, 'f'), ((-0.010, 0.176, 0.148), 0.40, 0.054, 0.016, 0.012, 'f'),
    ((0.005, -0.168, 0.228), 0.35, 0.056, 0.016, 0.014, 'f'), ((-0.012, -0.174, 0.156), 0.40, 0.054, 0.016, 0.012, 'f'),
    # the back: back and a little up, back and down, the nape's point; broad from the side
    ((-0.195, 0.065, 0.222), 0.30, 0.060, 0.017, 0.014, 's'), ((-0.190, -0.075, 0.170), 0.35, 0.060, 0.017, 0.012, 's'),
    ((-0.150, 0.010, 0.060), 0.50, 0.058, 0.016, 0.010, 's'),
    # the front layer: the bangs, lying on the forehead (broad outward)
    ((None, -0.004, 0.100), 0.55, 0.044, 0.011, 0.020, 'r'), ((None, 0.042, 0.114), 0.55, 0.040, 0.011, 0.020, 'r'),
    ((None, -0.048, 0.116), 0.55, 0.040, 0.011, 0.020, 'r'), ((None, 0.080, 0.128), 0.50, 0.036, 0.011, 0.016, 'r'),
    ((None, -0.084, 0.130), 0.50, 0.036, 0.011, 0.016, 'r'),
    # the sideburn locks in front of the ears, and the low temple locks out and down behind them
    ((0.030, 0.088, 0.048), 0.65, 0.030, 0.010, 0.006, 'r'), ((0.030, -0.088, 0.048), 0.65, 0.030, 0.010, 0.006, 'r'),
    ((-0.045, 0.152, 0.075), 0.55, 0.040, 0.012, 0.008, 'f'), ((-0.045, -0.152, 0.075), 0.55, 0.040, 0.012, 0.008, 'f'),
]
def front_at(R, z):
    """the head's front surface F at (R, z): scanned in from ahead"""
    F = 0.2
    while F > -0.1 and head_sdf(Vector((F, R, z))) > 0: F -= 0.0005
    return F
def cap_at(d):
    """the hair cap's surface along the ray from C0 in direction d"""
    p = ray_hit(d); th = math.atan2(p.y, p.x)
    return p + d * (inflate(p, th) if p.z > hairline(th) else 0.0)
def clump(part, tip, pull, w0, h0, bulge, way, close):
    """one plate: rooted on the cap between the whorl and the tip's way, swept out to the tip"""
    dt = (tip - C0).normalized(); dw = (WHORL - C0).normalized(); d0 = (dt * (1 - pull) + dw * pull).normalized()
    root = cap_at(d0) + d0 * (0.004 if way == 'r' else -0.012)   # the mid layer sunk a little into the cap, the front layer lying on it
    L = (tip - root).length; out0 = (root - C0).normalized()
    P0, P3 = root, tip; P1 = P0 + out0 * L * 0.30; mid = (P0 + P3) / 2; P2 = mid + (mid - C0).normalized() * bulge + (P3 - P1) * 0.12
    pts = geometry.interpolate_bezier(P0, P1, P2, P3, 33)
    def at(s):
        i = min(31, int(s * 32)); f = s * 32 - i; c = pts[i].lerp(pts[i + 1], f); t = (pts[i + 1] - pts[i]).normalized(); return c, t
    S = [0.0, 0.32, 0.62, 0.86] if close else [0.0, 0.5]
    rings = []
    for s in S:
        c, t = at(s); rad = (c - C0).normalized()
        u = {'r': rad + Vector((0, 0, 0.35)), 'f': Vector((1, 0, 0)) + rad * 0.5, 's': Vector((0, math.copysign(1, c.y), 0.6)) + rad * 0.4}[way]
        u = u - t * u.dot(t)
        if u.length < 0.2: u = (c - C0) - t * (c - C0).dot(t)
        u = u.normalized(); side = t.cross(u).normalized(); w, h = w0 * (1 - s) ** 0.7, h0 * (1 - s) ** 0.8
        # the diamond: the two edges, the ridge out and up (a little off the middle, so its two facets differ), the keel under
        rings.append([c - side * w, c + u * h + side * w * 0.12, c + side * w, c - u * h * 0.55])
    apex = pts[-1]
    for r in range(len(rings) - 1):
        A, B = rings[r], rings[r + 1]; cc = (sum(A, Vector()) + sum(B, Vector())) / 8
        for j in range(4):
            j2 = (j + 1) % 4; part.tri(A[j], A[j2], B[j2], cc); part.tri(A[j], B[j2], B[j], cc)
    B = rings[-1]; cB = sum(B, Vector()) / 4
    for j in range(4): part.tri(B[j], B[(j + 1) % 4], apex, cB)
    A = rings[0]; cA = sum(rings[1], Vector()) / 4; part.tri(A[0], A[1], A[2], cA); part.tri(A[0], A[2], A[3], cA)
def hair(close, part):
    for tip, pull, w, h, b, way in CLUMPS:
        if tip[0] is None: tip = (front_at(tip[1], tip[2]) + 0.010, tip[1], tip[2])
        clump(part, Vector(tip), pull, w, h, b, way, close)

def build(close):
    eyes, mouth, hairp = skull(close); ears(close, eyes, mouth); neck(close, mouth); hair(close, hairp)
    return [eyes, mouth, hairp]

# ---------------------------------------------------------------------------------------------------------------------
def to_game(p, x0): return [round(x0 - p.x * 1000, 2), round(-p.y * 1000, 2), round(p.z * 1000 + 45, 2)]   # R is the head's right: y its left; the neck's foot at z 0 (45 mm under the chin)
def export(parts_by_lod, out):
    os.makedirs(out, exist_ok=True); x0 = max(p.x for parts in parts_by_lod.values() for P in parts for t in P.T for p in t[0]) * 1000
    for f in os.listdir(out):
        if f.endswith('.json'): os.remove(os.path.join(out, f))
    doc = {'version': 2, 'char': 'protag', 'units': 'mm', 'axes': "x back from the face, y to the left, z up (the cars' axes)", 'length': 0,
           'texture': 'face.png', 'cells': {'cols': 3, 'rows': 2}, 'expressions': {'neutral': [0, 0], 'smile': [1, 1], 'angry': [2, 2], 'surprised': [3, 3]}, 'blink': 4, 'talk': 4,
           'parts': [], 'close': {'parts': []}, 'budget': {}}
    xmax = max(x0 - p.x * 1000 for parts in parts_by_lod.values() for P in parts for t in P.T for p in t[0]); doc['length'] = round(xmax)
    for lod, parts in parts_by_lod.items():
        rows = doc['parts'] if lod == 'world' else doc['close']['parts']; n = 0
        for P in parts:
            pos, nor, uvs = [], [], []
            for pts, ns, uv in P.T:
                for j in (0, 1, 2):              # (F, R, Z) to (-F, -R, Z) is a turn, not a mirror: the winding stays
                    pos += to_game(pts[j], x0); m = ns[j]; nor += [round(-m.x, 3), round(-m.y, 3), round(m.z, 3)]
                    if P.region: uvs += [round(uv[j][0], 5), round(uv[j][1], 5)]
            fn = '%s_%s.json' % (lod, P.name); f = {'positions': pos, 'normals': nor, 'indices': list(range(len(pos) // 3))}
            if P.region: f['uvs'] = uvs
            json.dump(f, open(os.path.join(out, fn), 'w'), separators=(',', ':'))
            row = {'name': P.name, 'file': fn, 'mat': P.mat, 'tris': len(P.T)}
            if P.region: row['region'] = P.region
            rows.append(row); n += len(P.T)
        doc['budget'][lod] = n
    json.dump(doc, open(os.path.join(out, 'char.json'), 'w'), indent=1); return doc

# ---------------------------------------------------------------------------------------------------------------------
# The expression atlas: 3 x 2 cells of 512 px, each a whole face (skin, brows, eyes, nose shade, mouth), drawn at twice
# the size and reduced. Cells: 0 neutral, 1 smile, 2 angry, 3 surprised, 4 blink eyes + talk mouth, 5 spare (neutral).
# ---------------------------------------------------------------------------------------------------------------------
CPX, SS = 512, 2
SKIN = (246, 180, 122)
def mul(c, k): return tuple(max(0, min(255, int(round(v * k)))) for v in c)
SHADE = mul(SKIN, 0.80)
INK, LASH = (34, 22, 22), (26, 16, 16)
IRIS_DARK, IRIS_MID, IRIS_LIGHT, PUPIL = (34, 18, 12), (72, 38, 22), (132, 80, 46), (18, 9, 7)
BROW, LIP_LINE, MOUTH_IN, TONGUE, TEETH, WHITE = (44, 34, 34), (150, 78, 58), (120, 36, 40), (226, 112, 112), (252, 250, 246), (252, 251, 248)
def atlas(out):
    W, H = 3 * CPX * SS, 2 * CPX * SS; im = Image.new('RGB', (W, H), SKIN); d = ImageDraw.Draw(im)
    looks = ['neutral', 'smile', 'angry', 'surprised', 'shut', 'neutral']; mouths = ['neutral', 'smile', 'angry', 'surprised', 'talk', 'neutral']
    for c in range(6):
        ox, oy = (c % 3) * CPX * SS, (c // 3) * CPX * SS
        def P(R, Z):   # head (R, Z) metres to this cell's pixels
            return (ox + (CELL_R - R) / (2 * CELL_R) * CPX * SS, oy + (CELL_TOP - Z) / CELL_H * CPX * SS)
        s = CPX * SS / CELL_H   # pixels a metre
        sw = int(0.03 * CPX * SS); d.rectangle([ox + CPX * SS - sw, oy + CPX * SS - sw, ox + CPX * SS - 1, oy + CPX * SS - 1], fill=SHADE)
        nose_shade(d, P, s)
        for side in (1, -1):
            eye(d, P, s, side, looks[c]); brow(d, P, s, side, looks[c])
        mouth(d, P, s, mouths[c])
    im = im.resize((3 * CPX, 2 * CPX), Image.LANCZOS); im.save(os.path.join(out, 'face.png'), optimize=True)
def poly(d, pts, col): d.polygon([(round(x, 1), round(y, 1)) for x, y in pts], fill=col)
def band(d, P, pts, w0, w1, col, up=None):
    """a stroke along pts (head metres) whose width runs w0 to w1 (metres), drawn as one polygon"""
    n = len(pts); L, R_ = [], []
    for i, (r, z) in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]; tr, tz = b[0] - a[0], b[1] - a[1]; l = math.hypot(tr, tz) or 1; nr, nz = -tz / l, tr / l
        w = (w0 + (w1 - w0) * i / max(1, n - 1)) / 2
        L.append(P(r + nr * w, z + nz * w)); R_.append(P(r - nr * w, z - nz * w))
    poly(d, L + R_[::-1], col)
def ell(d, P, cr, cz, rr, rz, col): d.ellipse([P(cr + rr, cz + rz), P(cr - rr, cz - rz)], fill=col)
def nose_shade(d, P, s):
    """the anime nose: a soft shade down the bridge's far side (the light from the picture's left) ending in a small
    wedge under the tip, and a touch of light on the tip"""
    poly(d, [P(-0.0010, 0.074), P(-0.0032, 0.062), P(-0.0050, 0.049), P(-0.0040, 0.0445), P(-0.0018, 0.050), P(-0.0012, 0.062)], mul(SKIN, 0.86))
    poly(d, [P(0.0040, 0.0440), P(-0.0005, 0.0410), P(-0.0065, 0.0425), P(-0.0045, 0.0455), P(0.0005, 0.0440)], mul(SKIN, 0.78))
def eye(d, P, s, side, look):
    """an anime eye (side 1: the head's right, on the picture's left), as the picture draws them: a tall, round-cornered
    white under a heavy upper lash that runs past the outer corner into a point, a tall dark iris nearly filling the
    eye's height (dark under the lash, lighter low down), the pupil, a big highlight up to the picture's right and a
    small one low on the other side, a thin lower lash on the outer half"""
    from PIL import ImageChops
    cx, cz, hw = side * 0.0445, 0.0845, 0.0232
    X = lambda t: cx + side * t * hw            # t -1 the inner corner, +1 the outer
    if look == 'shut':
        arc = [(X(t), cz - 0.0030 - 0.0040 * (1 - t * t)) for t in [i / 12 - 1 for i in range(25)]]
        band(d, P, arc, 0.0030, 0.0046, LASH)
        poly(d, [P(X(0.90), cz - 0.0052), P(X(1.32), cz - 0.0006), P(X(1.02), cz - 0.0020)], LASH)
        band(d, P, [(X(t), cz - 0.0105 - 0.0012 * (1 - t * t)) for t in [i / 8 - 0.2 for i in range(10)]], 0.0004, 0.0010, mul(SKIN, 0.80)); return
    top_h = {'surprised': 0.0205, 'smile': 0.0168, 'angry': 0.0125}.get(look, 0.0185)
    bot_h = {'surprised': -0.0195, 'smile': -0.0125, 'angry': -0.0150}.get(look, -0.0165)
    def top(t):     # the upper lid: a broad arch, highest a little outward of the middle, the inner end low
        a = abs((t - 0.12) / 1.12); z = cz + top_h * (1 - a ** 2.4) ** 0.6 - 0.0030 * max(0.0, -t)
        if look == 'angry': z -= 0.0095 * (1 - t) / 2      # the lid drawn down toward the nose
        return z
    def bot(t): return cz + bot_h * max(0.0, 1 - abs(t / 1.0) ** 2.8) ** 0.55 + 0.0016 * (1 + t) / 2
    ts = [i / 50 - 1 for i in range(101)]
    T = [(X(t), top(t)) for t in ts]; B = [(X(t), bot(t)) for t in ts[::-1]]
    poly(d, [P(*q) for q in T + B], WHITE)
    size = d._image.size
    mask = Image.new('L', size, 0); ImageDraw.Draw(mask).polygon([P(*q) for q in T + B], fill=255)
    ir, iz = (0.0118, 0.0168) if look != 'surprised' else (0.0094, 0.0134)
    icr, icz = cx - side * 0.0006, cz - 0.0008 + (0.0012 if look == 'smile' else 0)
    lay = Image.new('RGB', size, IRIS_MID); ld = ImageDraw.Draw(lay)
    for k in range(10):      # the gradient: lighter toward the bottom
        f = (k + 1) / 10; col = tuple(int(IRIS_MID[i] + (IRIS_LIGHT[i] - IRIS_MID[i]) * f) for i in range(3))
        ld.ellipse([P(icr + ir * (0.95 - 0.5 * f), icz - iz * (0.15 + 0.55 * f) + iz * 0.55 * (1 - f) * 0.4), P(icr - ir * (0.95 - 0.5 * f), icz - iz * 0.98)], fill=col)
    ld.ellipse([P(icr + ir * 1.05, icz + iz * 1.05), P(icr - ir * 1.05, icz + iz * 0.05)], fill=IRIS_DARK)     # the lash's shadow over the top
    ld.ellipse([P(icr + ir * 0.50, icz + iz * 0.46), P(icr - ir * 0.50, icz - iz * 0.40)], fill=PUPIL)
    rim = Image.new('L', size, 0); rd = ImageDraw.Draw(rim)
    rd.ellipse([P(icr + ir, icz + iz), P(icr - ir, icz - iz)], fill=255); rd.ellipse([P(icr + ir - 0.0008, icz + iz - 0.0008), P(icr - ir + 0.0008, icz - iz + 0.0008)], fill=0)
    ld.bitmap((0, 0), rim, fill=IRIS_DARK)
    irism = Image.new('L', size, 0); ImageDraw.Draw(irism).ellipse([P(icr + ir, icz + iz), P(icr - ir, icz - iz)], fill=255)
    m = ImageChops.multiply(mask, irism); d._image.paste(lay, (0, 0), m)
    # the white's top in the lash's shade (a soft line under the lid)
    sh = Image.new('L', size, 0); ImageDraw.Draw(sh).polygon([P(*q) for q in T + [(x, z - 0.0022) for x, z in T[::-1]]], fill=110)
    d._image.paste(Image.new('RGB', size, (150, 130, 135)), (0, 0), ImageChops.multiply(ImageChops.subtract(mask, m), sh))
    # the highlights, the same way in both eyes
    hl = Image.new('L', size, 0); hd = ImageDraw.Draw(hl); hr = 0.0050 if look != 'surprised' else 0.0040
    hx, hz = icr - 0.0045, icz + 0.0056; hd.ellipse([P(hx + hr, hz + hr), P(hx - hr, hz - hr)], fill=255)
    hx, hz, hr = icr + 0.0046, icz - 0.0076, 0.0016; hd.ellipse([P(hx + hr, hz + hr), P(hx - hr, hz - hr)], fill=255)
    d._image.paste(Image.new('RGB', size, (255, 255, 255)), (0, 0), ImageChops.multiply(mask, hl))
    # the upper lash: heavy, thickening outward, then past the outer corner into a point; tapering at the inner end
    up = [(X(t), top(t) + 0.0026 + 0.0030 * (1 + t) / 2 - 0.0016 * max(0.0, -t) ** 2) for t in ts[3:]]
    lo = [(X(t), top(t) - 0.0010) for t in ts[3:]]
    poly(d, [P(*q) for q in [(X(-0.97), top(-0.97) - 0.0004)] + up + [(X(1.24), top(1.0) - 0.0010), (X(1.02), top(1.0) - 0.0045)] + lo[::-1]], LASH)
    poly(d, [P(X(0.55), top(0.55) + 0.0038), P(X(1.06), top(1.0) + 0.0068), P(X(0.85), top(0.85) + 0.0030)], LASH)    # a small flick over it
    # the lower lash: a thin line along the outer half, fading inward, and its outer corner closed
    band(d, P, [(X(t), bot(t) - 0.0003) for t in [i / 20 for i in range(0, 21)]], 0.0003, 0.0016, LASH)
    if look == 'angry':     # the lid's heavy line pressed over the iris
        band(d, P, [(X(t), top(t) + 0.0005) for t in ts[::5]], 0.0040, 0.0040, LASH)
def brow(d, P, s, side, look):
    """a short thick brow, thick at the inner end: level (neutral), lifted (smile), drawn down hard at the inner end
    (angry), high and arched (surprised)"""
    cx = side * 0.0450
    X = lambda t: cx + side * t * 0.0265      # t -1 inner end, +1 outer
    base, arch, tilt = {'neutral': (0.1200, 0.0022, 0.0010), 'smile': (0.1220, 0.0028, 0.0), 'angry': (0.1100, -0.0010, 0.0190),
                        'surprised': (0.1290, 0.0045, -0.0015), 'shut': (0.1190, 0.0020, 0.0010)}[look]
    pts = [(X(t), base + arch * (1 - t * t) - tilt * (1 - t) / 2 + tilt * 0.5) for t in [i / 16 * 2 - 1 for i in range(17)]]
    band(d, P, pts, 0.0135 if look == 'angry' else 0.0110, 0.0060 if look == 'angry' else 0.0052, BROW)
    if look == 'angry':     # the frown's creases between the brows
        for o in (0.0, 0.003):
            band(d, P, [(side * (0.0140 + o), 0.1110), (side * (0.0112 + o), 0.1180), (side * (0.0105 + o), 0.1230)], 0.0010, 0.0004, mul(SKIN, 0.80))
def mouth(d, P, s, look):
    mz = 0.0255
    if look == 'neutral':
        band(d, P, [(r, mz + 0.0004 * (1 - (r / 0.016) ** 2)) for r in [i / 10 * 0.032 - 0.016 for i in range(11)]], 0.0014, 0.0014, LIP_LINE)
        band(d, P, [(r, mz - 0.0060) for r in (-0.005, 0.0, 0.005)], 0.0010, 0.0010, mul(SKIN, 0.90))
    elif look == 'angry':
        band(d, P, [(r, mz + 0.0030 * (1 - (r / 0.014) ** 2) - 0.0010) for r in [i / 10 * 0.028 - 0.014 for i in range(11)]], 0.0017, 0.0017, LIP_LINE)
        band(d, P, [(r, mz - 0.0065) for r in (-0.005, 0.0, 0.005)], 0.0010, 0.0010, mul(SKIN, 0.86))
    else:
        if look == 'smile': hw, top, depth, corner = 0.0295, 0.0345, 0.0255, 0.0036
        elif look == 'talk': hw, top, depth, corner = 0.0125, 0.0300, 0.0105, 0.0005
        else: hw, top, depth, corner = 0.0095, 0.0365, 0.0230, 0.0
        if look == 'surprised':
            O = [(hw * math.sin(a), top - depth / 2 + depth / 2 * math.cos(a)) for a in [i / 48 * 2 * math.pi for i in range(48)]]
        else:
            upper = [(r, top + corner * (r / hw) ** 2 - 0.0008 * (1 - (r / hw) ** 2)) for r in [i / 20 * 2 * hw - hw for i in range(21)]]
            lower = [(r, top + corner - depth * max(0.0, 1 - (abs(r) / hw) ** 2.4) ** 0.7) for r in [hw - i / 20 * 2 * hw for i in range(1, 20)]]
            O = upper + lower
        size = d._image.size
        mask = Image.new('L', size, 0); ImageDraw.Draw(mask).polygon([P(*q) for q in O], fill=255)
        lay = Image.new('RGB', size, MOUTH_IN); ld = ImageDraw.Draw(lay)
        ld.rectangle([P(hw * 1.2, top + 0.01), P(-hw * 1.2, top - (0.0045 if look == 'smile' else 0.0035))], fill=TEETH)    # the upper teeth
        ld.ellipse([P(hw * 0.80, top - depth * 0.50), P(-hw * 0.80, top - depth * 1.30)], fill=TONGUE)
        d._image.paste(lay, (0, 0), mask)
        band(d, P, O + O[:2], 0.0010, 0.0010, (92, 36, 30))

def in_blender(parts_by_lod):
    try:
        if not bpy.context.scene: return
        for lod, parts in parts_by_lod.items():
            V, F = [], []
            for P in parts:
                for pts, _, _ in P.T: F.append((len(V), len(V) + 1, len(V) + 2)); V += [tuple(p) for p in pts]
            me = bpy.data.meshes.new('protag_head_' + lod); me.from_pydata([tuple(v) for v in V], [], F); ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob)
    except Exception as e: print('blender scene skipped:', e)

if __name__ == '__main__':
    L = {'world': build(False), 'close': build(True)}; doc = export(L, OUT); atlas(OUT)
    if '--scene' in sys.argv: in_blender(L)
    print('wrote', OUT, 'triangles', doc['budget'], {k: [(p['name'], p['tris']) for p in (doc['parts'] if k == 'world' else doc['close']['parts'])] for k in ('world', 'close')}, 'length', doc['length'], 'mm')
