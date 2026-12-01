# The N33 (v2) block's plate check (docs/reference/n33v2/block_sheet.jpg): the model's feature lines (creases, panel and
# part edges, material edges, its outline as each plate's camera sees it; hidden lines removed by ray casts) drawn over the
# side, plan, front and rear plates (docs/reference/bnr33/plates) at the REAL proportions. The front and rear plates are
# photographs fitted on one plane each (the bumper's face, the tail panel), so the lines are projected through a camera
# placed as the photographs' perspective reads (the roof reads small) onto that plane: exact on that plane only. The front
# plate's heights are the side plate's - 48 (n33v2_block.FZ). No rendering engine is needed for the sheet.
#   python tools/blender/cars/n33v2_block.py --sheet        (N33_VIEW=f34,r34,... adds quick flat-band looks in Cycles, N33_TMP the folder)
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

def draw(plate, V, T, E, eye_of, proj, scale=2, width=2):
    """the plate (scaled up) with the visible feature lines. eye_of(p) -> the ray's start for point p; proj(p) -> plate px"""
    tree = BVHTree.FromPolygons([Vector(v) for v in V], T, epsilon=0.0)
    im = plate.convert('RGB').resize((plate.width * scale, plate.height * scale), Image.LANCZOS)
    im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), 0.25); d = ImageDraw.Draw(im)
    def seen(p):
        e = Vector(eye_of(p)); q = Vector(p); v = q - e; L = v.length; hit = tree.ray_cast(e, v / L, L)
        return hit[0] is None or hit[3] >= L - 4.0
    for a, b, kind, nn in E:
        pa, pb = V[a], V[b]
        if kind == 'contour':
            m = [(pa[k] + pb[k]) / 2 for k in range(3)]; dv = Vector(m) - Vector(eye_of(m))
            if (nn[0].dot(dv) < 0) == (nn[1].dot(dv) < 0): continue
            kind = 'edge'
        ok = sum(seen([pa[k] + (pb[k] - pa[k]) * t for k in range(3)]) for t in (0.2, 0.5, 0.8))
        if ok < 2: continue
        A, B = proj(pa), proj(pb); d.line([(A[0] * scale, A[1] * scale), (B[0] * scale, B[1] * scale)], fill=COL[kind], width=width)
    return im

FRONT_CAM = (-8000.0, 0.0, 750.0); FRONT_X = 150.0          # the front photograph's camera (its roof reads 11% small) and the plate's plane
REAR_CAM = (9400.0, 0.0, 800.0); REAR_X = 4500.0
def persp(C, X):
    def f(p):
        t = (X - C[0]) / (p[0] - C[0]); return (C[1] + (p[1] - C[1]) * t, C[2] + (p[2] - C[2]) * t)
    return f

def sheet(M, parts):
    ROOT = M.ROOT; PD = os.path.join(ROOT, 'docs', 'reference', 'bnr33', 'plates'); OUT = os.path.join(ROOT, 'docs', 'reference', 'n33v2'); os.makedirs(OUT, exist_ok=True)
    objs = M.objects(parts); V, T, E = car_mesh(objs); P = lambda n: Image.open(os.path.join(PD, n)); FZ = M.FZ
    fp = persp(FRONT_CAM, FRONT_X); rp = persp(REAR_CAM, REAR_X)
    front = draw(P('front.png'), V, T, E, lambda p: FRONT_CAM, lambda p: ((fp(p)[0] + 1000) / 1.5, (1450 - (fp(p)[1] - FZ)) / 1.5), 1, 2)
    rear = draw(P('rear.png'), V, T, E, lambda p: REAR_CAM, lambda p: ((1000 - rp(p)[0]) / 3.5, (1450 - rp(p)[1]) / 3.5), 3, 2)
    side = draw(P('side.png'), V, T, E, lambda p: (p[0], 6000, p[2]), lambda p: ((p[0] + 150) / 3.5, (1600 - p[2]) / 3.5), 2, 2)
    plan = draw(P('plan.png'), V, T, E, lambda p: (p[0], p[1], 6000), lambda p: ((p[0] + 150) / 5.0, (p[1] + 1000) / 5.0), 2, 2)
    W = 2500; pad = 12; lab = 30
    fit = lambda im, w: im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    r1 = [fit(side, W)]; r2 = [fit(front, 1000), fit(rear, 760), fit(plan, W - 1000 - 760 - 2 * pad)]
    H = lab + r1[0].height + pad + lab + max(i.height for i in r2) + pad
    S = Image.new('RGB', (W, H), (245, 245, 245)); d = ImageDraw.Draw(S)
    d.text((8, 8), 'SIDE  model lines over side.png (real proportions; blue: creases and panel edges, red: outline, orange: lamp / grille / glass / opening edges). Nose and tail tips of this plate read short (centre line farther).', fill=(20, 20, 20))
    S.paste(r1[0], (0, lab)); y = lab + r1[0].height + pad; x = 0
    for im, s in zip(r2, ('FRONT  through the photo camera onto x = 150; plate heights + 48 (side plate)', 'REAR  through the photo camera onto x = 4500', 'PLAN  over plan.png (top = car\'s right)')):
        d.text((x + 8, y + 8), s, fill=(20, 20, 20)); S.paste(im, (x, y + lab)); x += im.width + pad
    S.save(os.path.join(OUT, 'block_sheet.jpg'), quality=88)
    TMP = os.environ.get('N33_TMP')
    if TMP:
        for n, im in (('side', side), ('front', front), ('rear', rear), ('plan', plan)): im.save(os.path.join(TMP, 's_%s.png' % n))
    for v in filter(None, os.environ.get('N33_VIEW', '').split(',')):
        if TMP: look(M, parts, v, os.path.join(TMP, 'v_%s.png' % v))
    return S

# ------------------------------------------------------------------------------------------------ quick looks (the modeller's own checking, not gate pictures)
EYES = {'f34': ((-3300, 3000, 1500), (2000, 0, 600)), 'r34': ((7900, 3000, 1600), (2700, 0, 600)), 'side': ((2300, 9000, 700), (2300, 0, 650)), 'front': ((-7000, 0, 800), (0, 0, 650)),
        'rear': ((11500, 0, 900), (4400, 0, 700)), 'nose': ((-2300, 1100, 900), (250, 250, 600)), 'tail': ((6200, 1600, 1300), (4300, 300, 800)), 'top': ((2300, 0, 9000), (2300, 0, 0)),
        'r34l': ((7000, 2500, 900), (3000, 0, 600)), 'f34l': ((-2400, 2600, 700), (1500, 0, 550))}
def look(M, parts, which, out, W=1100, H=700, lod='race'):
    """one flat look in Cycles imitating the game's band shading: each face's colour (its slot, or its swatch's) times one of
    three tones picked by max(up share, sun share x 0.4), no light falloff, so the shading normals' field shows as it will"""
    objs = M.objects(parts, lod); M.K.show_swatches(objs, M.CAR); sc = bpy.context.scene
    try: sc.render.engine = 'CYCLES'
    except TypeError:
        import addon_utils; addon_utils.enable('cycles'); sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 8; sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.76, 0.78, 1)
    sun = Vector((-0.35, 0.5, 0.8)).normalized(); paint = (0.62, 0.64, 0.68)
    for m in list(bpy.data.materials):
        if not m.use_nodes: continue
        nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        if b is None: continue
        col = tuple(b.inputs['Base Color'].default_value)[:3]
        if m.name == 'paint': col = paint
        for nd in list(nt.nodes):
            if nd.type != 'OUTPUT_MATERIAL': nt.nodes.remove(nd)
        o = [nd for nd in nt.nodes if nd.type == 'OUTPUT_MATERIAL'][0]; g = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Normal'], sep.inputs[0])
        dp = nt.nodes.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; dp.inputs[1].default_value = (sun.x, sun.y, sun.z); nt.links.new(g.outputs['Normal'], dp.inputs[0])
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 0.4; nt.links.new(dp.outputs['Value'], k.inputs[0])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; nt.links.new(sep.outputs['Z'], mx.inputs[0]); nt.links.new(k.outputs[0], mx.inputs[1])
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'; el = ramp.color_ramp.elements
        el[0].position = 0.0; el[0].color = (0.78, 0.78, 0.78, 1); el[1].position = 0.3; el[1].color = (0.86, 0.86, 0.86, 1); e2 = el.new(0.62); e2.color = (1, 1, 1, 1)
        nt.links.new(mx.outputs[0], ramp.inputs[0]); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        mul.inputs[6].default_value = col + (1,); nt.links.new(ramp.outputs['Color'], mul.inputs[7]); em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(mul.outputs[2], em.inputs['Color'])
        if m.name in ('lens', 'glass'):          # clear: the painted insides show through
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx2 = nt.nodes.new('ShaderNodeMixShader'); mx2.inputs[0].default_value = 0.8 if m.name == 'lens' else 0.35
            nt.links.new(em.outputs[0], mx2.inputs[1]); nt.links.new(tr.outputs[0], mx2.inputs[2]); nt.links.new(mx2.outputs[0], o.inputs['Surface'])
        else: nt.links.new(em.outputs[0], o.inputs['Surface'])
    eye, at = EYES[which]; cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co; cd.lens = 50 if which in ('f34', 'r34', 'r34l', 'f34l') else 85 if which not in ('nose', 'tail') else 60
    cd.clip_start = 100; cd.clip_end = 90000
    if which == 'top': cd.type = 'ORTHO'; cd.ortho_scale = 5200
    if which in ('side', 'front', 'rear'): cd.type = 'ORTHO'; cd.ortho_scale = 5000 if which == 'side' else 2200
    f = (Vector(at) - Vector(eye)).normalized(); up = 'Y'
    co.matrix_world = K_track(f); co.location = Vector((eye[0], -eye[1], eye[2])); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
def K_track(f):
    """a camera's turn looking along f (the car's numbers): Blender's Y is the car's -y"""
    v = Vector((f.x, -f.y, f.z)); up = Vector((0, 0, 1)) if abs(v.z) < 0.99 else Vector((0, 1, 0)); return v.to_track_quat('-Z', 'Y' if abs(v.z) < 0.99 else 'Z').to_matrix().to_4x4() if abs(v.z) < 0.99 else v.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
