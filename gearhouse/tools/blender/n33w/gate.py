# A part's gate picture (docs/systems/139 §3-1): the photograph | the model through the same camera | the model's part
# and material edges laid over the photograph.
#   python tools/blender/n33w/gate.py <picture dir> <stage> <out.jpg> <title>=<camera>:<x0,y0,x1,y1 in the photograph's pixels> ...
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
D, ST, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; REF = 'docs/reference/bnr33/'; BG = (30, 30, 33); F = ImageFont.load_default(size=18)
PHOTO = dict(museum='photo_front34_silver_museum.jpg', rear_blue='photo_rear34_blue.jpg', red='photo_front_straight_red.jpg')
def lab(im, t): o = Image.new('RGB', (im.width, im.height + 26), BG); o.paste(im, (0, 26)); ImageDraw.Draw(o).text((6, 3), t, fill=(235, 235, 235), font=F); return o
def fit(im, w): return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
def edges(idim):
    a = np.array(idim).astype(int); e = np.zeros(a.shape[:2], bool)
    e[:-1] |= np.abs(a[1:] - a[:-1]).sum(2) > 40; e[:, :-1] |= np.abs(a[:, 1:] - a[:, :-1]).sum(2) > 40; return e
rows = []
for a in sys.argv[4:]:
    title, r = a.split('='); cam, box = r.split(':'); box = tuple(int(v) for v in box.split(',')); p = Image.open(REF + PHOTO[cam]).convert('RGB')
    k = max(1, round(1400 / (box[2] - box[0]))); big = (p.width * k, p.height * k); bb = tuple(v * k for v in box)
    m = Image.open(f'{D}/s{ST}_{cam}.png').convert('RGB').resize(big, Image.LANCZOS).crop(bb); idm = Image.open(f'{D}/s{ST}_{cam}_id.png').convert('RGB').resize(big, Image.NEAREST).crop(bb)
    pc = p.resize(big, Image.LANCZOS).crop(bb); e = edges(idm); ov = np.array(pc).astype(float); ee = e.copy()
    for dy, dx in ((0, 1), (1, 0), (1, 1)): ee[dy:, dx:] |= e[:e.shape[0] - dy, :e.shape[1] - dx]
    ov[ee] = (255, 40, 40); w = 620
    rows.append([lab(fit(pc, w), title + ': photo'), lab(fit(m, w), 'model (same camera)'), lab(fit(Image.fromarray(ov.astype('uint8')), w), 'model edges on the photo')])
Wd = max(sum(i.width for i in r) + 8 * (len(r) - 1) for r in rows) + 16; Ht = sum(max(i.height for i in r) for r in rows) + 8 * (len(rows) + 1)
o = Image.new('RGB', (Wd, Ht), BG); y = 8
for r in rows:
    x = 8
    for i in r: o.paste(i, (x, y)); x += i.width + 8
    y += max(i.height for i in r) + 8
o.save(OUT, quality=88); print(OUT, o.size)
