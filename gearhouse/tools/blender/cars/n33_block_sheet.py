# The N33 block's check sheet (docs/reference/n33_block/block_sheet.jpg): the model laid half-and-half over each
# orthographic plate, two shaded three-quarter views and one with every panel open.
import bpy, math, os, json
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFilter, ImageChops

def setup(W, H, transparent, samples=24):
    sc = bpy.context.scene
    try: sc.render.engine = 'CYCLES'
    except TypeError:
        import addon_utils; addon_utils.enable('cycles'); sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 3; sc.render.threads_mode = 'AUTO'
    sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = transparent; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.86, 0.86, 0.86, 1); bg.inputs[1].default_value = 0.9
    for o in [o for o in bpy.data.objects if o.type in ('CAMERA', 'LIGHT')]: bpy.data.objects.remove(o)
    cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); sc.collection.objects.link(co); sc.camera = co; cd.clip_start = 100; cd.clip_end = 80000
    return sc, cd, co
def aim(co, eye, fwd, up=(0, 0, 1)):
    fwd = Vector(fwd).normalized(); right = fwd.cross(Vector(up)).normalized(); u = right.cross(fwd); M = Matrix((right, u, -fwd)).transposed().to_4x4(); M.translation = Vector(eye); co.matrix_world = M
def sun(direction, energy=2.2, angle=25):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = energy; ld.angle = math.radians(angle); lo = bpy.data.objects.new('sun', ld); bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = Vector(direction).normalized().to_track_quat('Z', 'Y').to_euler()
def shot(path):
    sc = bpy.context.scene; sc.render.filepath = path; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; bpy.ops.render.render(write_still=True); return Image.open(path).convert('RGBA')

def ortho(path, W, H, centre, fwd, span, up=(0, 0, 1)):
    sc, cd, co = setup(W, H, True, 24); cd.type = 'ORTHO'; cd.ortho_scale = span; aim(co, Vector(centre) - Vector(fwd).normalized() * 30000, fwd, up); sun(-Vector(fwd) + Vector((0.2, 0.1, 0.6))); return shot(path)
def persp(path, W, H, eye, fwd, width_at, dist, look_z, transparent=True, samples=24):
    sc, cd, co = setup(W, H, transparent, samples); cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = 36 * dist / width_at; cd.shift_y = (look_z - eye[2]) / width_at
    aim(co, eye, fwd); sun(-Vector(fwd) + Vector((0.3, 0.2, 0.7))); return shot(path)
def over(plate, model, dz_px=0):
    """the plate with the model at half strength over it, the model's outline in red"""
    pl = plate.convert('RGBA').resize(model.size, Image.LANCZOS)
    if dz_px: pl = ImageChops.offset(pl, 0, dz_px)
    a = model.split()[3]; half = a.point(lambda v: v // 2); tint = Image.blend(model.convert('RGB'), Image.new('RGB', model.size, (40, 110, 235)), 0.3).convert('RGBA'); out = Image.composite(tint, pl, half)
    inner = model.convert('L').filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 22 else 0); inner = ImageChops.multiply(inner, a.point(lambda v: 255 if v > 250 else 0)); out.paste((20, 60, 200, 255), mask=inner)
    edge = a.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0); out.paste((230, 30, 30, 255), mask=edge); return out.convert('RGB')

def sheet(M, parts):
    ONLY = set(filter(None, os.environ.get('N33_ONLY', '').split(',')))
    blank = Image.new('RGB', (64, 64), (200, 200, 200)); want = lambda n: not ONLY or n in ONLY
    ROOT = M.ROOT; PD = os.path.join(ROOT, 'docs', 'reference', 'bnr33', 'plates'); OUT = os.path.join(ROOT, 'docs', 'reference', 'n33_block'); os.makedirs(OUT, exist_ok=True)
    TMP = os.environ.get('N33_TMP', '/tmp'); t = lambda n: os.path.join(TMP, n)
    PIC = os.path.join(ROOT, 'render', 'car', 'n33', 'pkg2', 'atlas.png'); SK = os.path.exists(PIC) and not os.environ.get('N33_FLAT')
    OB = lambda lod='race', pose=None: M.skinned(M.objects(parts, lod, pose), PIC) if SK else M.objects(parts, lod, pose)
    OB()          # the library wheels live only in the package (car.json), not in the sheet
    side = blank if not want('side') else over(Image.open(os.path.join(PD, 'side.png')), ortho(t('o_side.png'), 2856, 970, (2350, 0, 751.25), (0, 1, 0), 5000))
    plan = blank if not want('plan') else over(Image.open(os.path.join(PD, 'plan.png')), ortho(t('o_plan.png'), 2000, 800, (2350, 0, 0), (0, 0, -1), 5000, up=(0, 1, 0)))
    # the photographed plates: the same camera (far, at lamp height), so the parts behind the face plane shrink as in the photograph
    fz = 48; front = blank if not want('front') else over(Image.open(os.path.join(PD, 'front.png')), persp(t('o_front.png'), 1333, 1000, (-9950, 0, 650), (1, 0, 0), 2000, 10000, 700 + fz))
    rz = 15; rear = blank if not want('rear') else over(Image.open(os.path.join(PD, 'rear.png')), persp(t('o_rear.png'), 1142, 856, (4480 + 6500, 0, 715), (-1, 0, 0), 2000 * 571 / 571.4, 6500, 700 + rz))
    def view(name, eye, at, pose=None, W=1400, H=860, f=52, lod='race'):
        if not want(name[2:-4]) and name != 'v_x.png': return blank
        OB(lod, pose); sc, cd, co = setup(W, H, False, 48); cd.lens = f; aim(co, eye, Vector(at) - Vector(eye))
        sun((-0.35, -0.5, 0.8), 2.6, 30)
        pm = bpy.data.meshes.new('floor'); pm.from_pydata([(-20000, -20000, 0), (20000, -20000, 0), (20000, 20000, 0), (-20000, 20000, 0)], [], [(0, 1, 2, 3)]); po = bpy.data.objects.new('floor', pm); bpy.context.scene.collection.objects.link(po)
        fm = bpy.data.materials.new('floor'); fm.use_nodes = True; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.55, 0.56, 0.57, 1); fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9; pm.materials.append(fm)
        im = shot(t(name)).convert('RGB'); bpy.data.objects.remove(po); return im
    f34 = view('v_f34.png', (-3300, 3000, 1700), (2000, 0, 560)); r34 = view('v_r34.png', (7900, 3000, 1750), (2700, 0, 560))
    op = view('v_open.png', (-2600, 4200, 2600), (2300, 0, 600), {'doorL': 1, 'doorR': 1, 'bonnet': 1, 'boot': 1})
    W = 2856; pad = 10; lab = 34
    def fit(im, w): return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    r2 = [fit(plan, 1100), fit(front, 880), fit(rear, 856)]; h2 = max(i.height for i in r2); r3 = [fit(i, (W - 2 * pad) // 3) for i in (f34, r34, op)]; h3 = r3[0].height
    S = Image.new('RGB', (W, side.height + h2 + h3 + 3 * lab + 4 * pad), (245, 245, 245)); d = ImageDraw.Draw(S); y = 0
    def label(x, y, s): d.text((x + 6, y + 10), s, fill=(20, 20, 20))
    label(0, y, 'SIDE  model 50% (blue tint) over side.png (3.5 mm/px). Red: model outline, blue: its edges. Heights are taken from this plate.'); y += lab; S.paste(side, (0, y)); y += side.height + pad
    x = 0
    for im, s in zip(r2, ('PLAN  over plan.png (line drawing, 5 mm/px)', 'FRONT  over front.png, plate raised %d mm to the side-plate heights; face plane only (camera 10 m)' % fz, 'REAR  over rear.png, plate raised %d mm; tail plane (camera 6.5 m)' % rz)):
        label(x, y, s); S.paste(im, (x, y + lab)); x += im.width + pad
    y += lab + h2 + pad; x = 0
    for im, s in zip(r3, ('3/4 front, flat grey', '3/4 rear, flat grey', 'doors, bonnet, boot lid open (hinge axes of car.json)')):
        label(x, y, s); S.paste(im, (x, y + lab)); x += im.width + pad
    if not ONLY: S.save(os.path.join(OUT, 'block_sheet.jpg'), quality=88)
    extra = os.environ.get('N33_VIEW')
    if extra: e = json.loads(extra); view('v_x.png', e[0], e[1], None, lod=e[2] if len(e) > 2 else 'race').save(t('s_x.jpg'))
    for n, im in (('side', side), ('front', front), ('rear', rear), ('plan', plan), ('f34', f34), ('r34', r34), ('open', op)): im.save(t('s_%s.jpg' % n), quality=90)
