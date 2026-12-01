# The stage pictures (docs/systems/117 §27): photo | model | 50 % overlay through the museum and blue-rear cameras,
# the doors-bonnet-boot-open pictures, and the roof and pillar silhouette against the blueprint (its lines in red on
# the model's square-on pictures).   python tools/blender/n33w/sheet.py <picture dir> <stage> <out.png>
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import bp
D, ST, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; REF = 'docs/reference/bnr33/'; BG = (30, 30, 33); F = ImageFont.load_default(size=18)
def lab(im, t): o = Image.new('RGB', (im.width, im.height + 26), BG); o.paste(im, (0, 26)); ImageDraw.Draw(o).text((6, 3), t, fill=(235, 235, 235), font=F); return o
def fit(im, w): return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
def photo_row(name, photo, crop, w=620):
    p = Image.open(REF + photo).convert('RGB'); m = Image.open(f'{D}/s{ST}_{name}.png').convert('RGB').resize(p.size, Image.LANCZOS)
    return [lab(fit(p.crop(crop), w), 'photo'), lab(fit(m.crop(crop), w), 'model (same camera)'), lab(fit(Image.blend(p, m, 0.5).crop(crop), w), 'overlay 50 %')]
def bp_row(view, centre, span_w, span_h, w=930, K=0.5):
    """the model's square-on picture with the blueprint's ink in red"""
    m = Image.open(f'{D}/s{ST}_{view}.png').convert('RGB'); W, H = m.size; b = bp.image(); v = bp.VIEWS[view if view != 'plan' else 'plan']
    # model pixel (u, v) -> view mm (a, b) -> blueprint pixel
    a0 = centre[0] - W / 2 / K; b0 = centre[1] + H / 2 / K; sgn = -1 if view == 'front' else 1          # the front picture shows +y on the left
    coef = (sgn / K / v['ka'], 0, v['o'][0] + sgn * a0 / v['ka'], 0, -1 / K / v['kb'], v['o'][1] + b0 / v['kb'])
    c = b.transform((W, H), Image.AFFINE, coef, Image.BICUBIC); dark = np.array(c) < 140; a = np.array(m).astype(float); a[dark] = a[dark] * 0.2 + np.array([215, 0, 30]) * 0.8
    return lab(fit(Image.fromarray(a.astype('uint8')), w), f'{view}: blueprint lines (red) on the model')
rows = [photo_row('museum', 'photo_front34_silver_museum.jpg', (60, 90, 1240, 680)), photo_row('rear_blue', 'photo_rear34_blue.jpg', (0, 20, 900, 580))]
if os.path.exists(f'{D}/s{ST}_open.png'): rows.append([lab(fit(Image.open(f'{D}/s{ST}_open_rear.png').convert('RGB'), 934), 'doors, bonnet, boot open (from behind)'), lab(fit(Image.open(f'{D}/s{ST}_open.png').convert('RGB'), 934), 'the same from the front')])
cu = [(n, t) for n, t in (('rsh', 'rear quarter and shoulder (continuous shading, close model)'), ('fsh', 'front wing and door shoulder'), ('face', 'face'), ('tailc', 'tail')) if os.path.exists(f'{D}/s{ST}_{n}.png')]
for k in range(0, len(cu), 2): rows.append([lab(fit(Image.open(f'{D}/s{ST}_{n}.png').convert('RGB'), 934), t) for n, t in cu[k:k + 2]])
def lines_row(w=1876):
    """the exported drawn lines (render/car/n33/pkg/lines_close.json), side and plan, as they will be drawn: polylines read off the finished mesh's edge loops"""
    import json
    L = json.load(open('render/car/n33/pkg/lines_close.json'))['lines']; im = Image.new('RGB', (2500, 1700), (246, 246, 244)); d = ImageDraw.Draw(im); col = dict(door=(20, 20, 20), bonnet=(20, 20, 20), boot=(20, 20, 20), bumper=(20, 20, 20), panel=(20, 20, 20), crease=(200, 60, 30), glass=(40, 90, 170), lamp=(170, 110, 0), trim=(110, 110, 110))
    for l in L:
        q = l['pts'] + ([l['pts'][0]] if l['closed'] else [])
        d.line([((p[0] + 160) * 0.5, (1500 - p[2]) * 0.5) for p in q], fill=col.get(l['kind'], (0, 0, 0)), width=2)
        for sg in ((1, -1) if l.get('mirror') != 'none' else (1,)): d.line([((p[0] + 160) * 0.5, 1250 - sg * p[1] * 0.5) for p in q], fill=col.get(l['kind'], (0, 0, 0)), width=2)
    return lab(fit(im, w), 'the drawn lines as exported (panel outlines black, character lines red, lamp and opening outlines amber): polylines off the mesh\'s own edge loops')
if os.path.exists('render/car/n33/pkg/lines_close.json'): rows.append([lines_row()])
rows.append([bp_row('side', (2340, 700), 0, 0, 1876)]); rows.append([bp_row('front', (0, 700), 0, 0, 700), bp_row('rear', (0, 700), 0, 0, 700)]); rows.append([bp_row('plan', (2340, 0), 0, 0, 1876)])
Wd = max(sum(i.width for i in r) + 8 * (len(r) - 1) for r in rows) + 16; Ht = sum(max(i.height for i in r) for r in rows) + 8 * (len(rows) + 1)
o = Image.new('RGB', (Wd, Ht), BG); y = 8
for r in rows:
    x = 8
    for i in r: o.paste(i, (x, y)); x += i.width + 8
    y += max(i.height for i in r) + 8
o.save(OUT); print(OUT, o.size)
