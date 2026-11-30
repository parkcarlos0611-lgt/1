# The E46 block's plate check (docs/reference/e46_block/block_sheet.jpg): the model's feature lines (creases, panel and
# part edges, material edges, its outline as each plate's camera sees it; hidden lines removed by ray casts) drawn over
# the front, rear, side and plan plates at the REAL proportions. The front and rear plates are photographs resampled onto
# one plane through their fitted pinhole cameras (docs/reference/e46/plates/plates.json), so the lines are projected
# through the same camera onto the same plane: exact on that plane only. The side plate's nose and tail ends are
# unreliable (plates.json end_offset). No rendering engine is needed.
#   python tools/blender/cars/e46_block.py --sheet        (E46_VIEW=f34|r34 adds a quick Cycles view for checking)
import bpy, math, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw

SHARP = 38.0
COL = {'paint': (20, 70, 230), 'edge': (225, 30, 30), 'face': (250, 140, 0)}          # creases and panel edges / outline / lamps, grille, glass edges
def car_mesh(objs):
    """every object's triangles and feature edges in the car's numbers (x, y, z)"""
    V = []; T = []; E = []
    for n, ob in objs.items():
        if ob.hide_render: continue
        me = ob.data; M = ob.matrix_world; base = len(V); me.calc_loop_triangles()
        V += [tuple(((M @ v.co).x, -(M @ v.co).y, (M @ v.co).z)) for v in me.vertices]
        T += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
        ef = {}
        for p in me.polygons:
            for k in p.edge_keys: ef.setdefault(k, []).append(p)
        for k, ps in ef.items():
            a, b = base + k[0], base + k[1]; mats = {me.materials[p.material_index].name.split('.')[0] if me.materials else 'paint' for p in ps}
            kind = 'paint' if mats <= {'paint'} else 'face'
            if len(ps) == 1: E.append((a, b, 'edge' if kind == 'paint' else 'face', None)); continue
            na, nb = (M.to_3x3() @ ps[0].normal), (M.to_3x3() @ ps[1].normal); na = Vector((na.x, -na.y, na.z)); nb = Vector((nb.x, -nb.y, nb.z))
            if len(mats) > 1 or ps[0].material_index != ps[1].material_index: E.append((a, b, 'face', None))
            elif math.degrees(na.angle(nb, 0)) > SHARP: E.append((a, b, kind, None))
            else: E.append((a, b, 'contour', (na, nb)))
    return V, T, E

def draw(plate, mm_px, V, T, E, eye_of, proj, scale=2, width=2):
    """the plate (scaled up) with the visible feature lines. eye_of(p) -> the ray's start for point p (the camera, or far
    along the view); proj(p) -> plate px"""
    tree = BVHTree.FromPolygons([Vector(v) for v in V], T, epsilon=0.0)
    im = plate.convert('RGB').resize((plate.width * scale, plate.height * scale), Image.LANCZOS)
    im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), 0.25); d = ImageDraw.Draw(im)
    def seen(p):
        e = Vector(eye_of(p)); q = Vector(p); v = q - e; L = v.length; hit = tree.ray_cast(e, v / L, L)
        return hit[0] is None or hit[3] >= L - 4.0
    for a, b, kind, nn in E:
        pa, pb = V[a], V[b]
        if kind == 'contour':           # an outline edge: one face toward the eye, one away
            m = [(pa[k] + pb[k]) / 2 for k in range(3)]; dv = Vector(m) - Vector(eye_of(m))
            if (nn[0].dot(dv) < 0) == (nn[1].dot(dv) < 0): continue
            kind = 'edge'
        ok = sum(seen([pa[k] + (pb[k] - pa[k]) * t for k in range(3)]) for t in (0.2, 0.5, 0.8))
        if ok < 2: continue
        A, B = proj(pa), proj(pb); d.line([(A[0] * scale, A[1] * scale), (B[0] * scale, B[1] * scale)], fill=COL[kind], width=width)
    return im

def sheet(M, parts):
    ROOT = M.ROOT; PD = os.path.join(ROOT, 'docs', 'reference', 'e46', 'plates'); OUT = os.path.join(ROOT, 'docs', 'reference', 'e46_block'); os.makedirs(OUT, exist_ok=True)
    objs = M.objects(parts); V, T, E = car_mesh(objs); P = lambda n: Image.open(os.path.join(PD, n))
    def persp(C, X):           # through the camera C onto the plane x = X
        def f(p):
            t = (X - C[0]) / (p[0] - C[0]); return (C[1] + (p[1] - C[1]) * t, C[2] + (p[2] - C[2]) * t)
        return f
    fp = persp((-7541, 19, 835), 150.0); rp = persp((15563, 0, 400), 4380.0)
    front = draw(P('front.png'), 2.0, V, T, E, lambda p: (-7541, 19, 835), lambda p: ((fp(p)[0] + 1100) / 2.0, (1500 - fp(p)[1]) / 2.0), 2, 2)
    rear = draw(P('rear.png'), 4.0, V, T, E, lambda p: (15563, 0, 400), lambda p: ((1100 - rp(p)[0]) / 4.0, (1500 - rp(p)[1]) / 4.0), 4, 2)
    side = draw(P('side.png'), 4.0, V, T, E, lambda p: (p[0], 6000, p[2]), lambda p: ((p[0] + 200) / 4.0, (1600 - p[2]) / 4.0), 2, 2)
    plan = draw(P('plan.png'), 5.0, V, T, E, lambda p: (p[0], p[1], 6000), lambda p: ((p[0] + 200) / 5.0, (p[1] + 1100) / 5.0), 2, 2)
    W = 2500; pad = 12; lab = 30
    fit = lambda im, w: im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    r1 = [fit(side, W)]; r2 = [fit(front, 1100), fit(rear, 700), fit(plan, W - 1100 - 700 - 2 * pad)]
    H = lab + r1[0].height + pad + lab + max(i.height for i in r2) + pad
    S = Image.new('RGB', (W, H), (245, 245, 245)); d = ImageDraw.Draw(S)
    d.text((8, 8), 'SIDE  model lines over side.png (real proportions; blue: creases and panel edges, red: outline, orange: lamp / grille / glass / opening edges). Nose and tail ends of this plate are unreliable.', fill=(20, 20, 20))
    S.paste(r1[0], (0, lab)); y = lab + r1[0].height + pad; x = 0
    for im, s in zip(r2, ('FRONT  through the photo camera onto x = 150 (exact on that plane only)', 'REAR  through the photo camera onto x = 4380', 'PLAN  over plan.png')):
        d.text((x + 8, y + 8), s, fill=(20, 20, 20)); S.paste(im, (x, y + lab)); x += im.width + pad
    S.save(os.path.join(OUT, 'block_sheet.jpg'), quality=88)
    TMP = os.environ.get('E46_TMP')
    if TMP:
        for n, im in (('side', side), ('front', front), ('rear', rear), ('plan', plan)): im.save(os.path.join(TMP, 's_%s.png' % n))
    v = os.environ.get('E46_VIEW')
    if v and TMP: M.K.show_swatches(objs, M.CAR); quick(objs, v, os.path.join(TMP, 'v_%s.png' % v))
    return S

def quick(objs, which, out, W=1200, H=760):
    """one quick shaded look in Cycles (for the modeller's own checking, not a gate picture)"""
    sc = bpy.context.scene
    try: sc.render.engine = 'CYCLES'
    except TypeError:
        import addon_utils; addon_utils.enable('cycles'); sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'; sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2; sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.85, 0.86, 0.88, 1); bg.inputs[1].default_value = 0.9
    eyes = {'f34': ((-3300, -3000, 1500), (2000, 0, 600)), 'r34': ((7800, -3000, 1600), (2600, 0, 600)), 'side': ((2235, -9000, 700), (2235, 0, 650)), 'front': ((-7000, 0, 800), (0, 0, 650)), 'rear': ((11000, 0, 800), (4400, 0, 650)),
            'f34h': ((-2200, -2400, 2300), (1000, 0, 500)), 'tail': ((5600, -1500, 1300), (4300, -300, 750)), 'nose': ((-2500, -900, 900), (200, -150, 600)), 'hl': ((-1500, -1500, 800), (250, -560, 630))}
    eye, at = eyes[which]; cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co; cd.lens = 50 if which in ('f34', 'r34', 'f34h') else 90; cd.clip_start = 100; cd.clip_end = 90000
    f = (Vector(at) - Vector(eye)).normalized(); co.matrix_world = f.to_track_quat('-Z', 'Y').to_matrix().to_4x4(); co.location = eye
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = 2.6; ld.angle = math.radians(30); lo = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo); lo.rotation_euler = Vector((-0.4, -0.6, 0.8)).normalized().to_track_quat('Z', 'Y').to_euler()
    only = set(filter(None, os.environ.get('E46_ONLY', '').split(',')))
    for n, ob in objs.items(): ob.hide_render = bool(only) and n not in only
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
