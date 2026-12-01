# The N33's fourth shell: the gate pictures (docs/systems/117 §18), from the renders of tools/ref/n33_v4_gate.ts:
#   npx tsx tools/ref/n33_v4_gate.ts <d> [parts=all] [tag=x] ; the same with `form` (continuous shading)
#   python3 tools/ref/n33_v4_gate.py <d> <out.png> <view> [tag]
# view: front34 | front34b | rear34 (a photograph, the model through its camera, the two half and half, the model's
# lines on the photograph, the surfaces) or side | front | rear | plan (the blueprint's view, the model, the model with
# the drawing's lines in red), or quick (small: every view in one picture, to work by)
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
D, OUT, VIEW = sys.argv[1], sys.argv[2], sys.argv[3]; TAG = sys.argv[4] if len(sys.argv) > 4 else 'v4'; BG = (206, 202, 192)
F = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 24); REF = 'docs/reference/bnr33/'
def lab(im, t):
    o = Image.new('RGB', (im.width, im.height + 36), BG); o.paste(im, (0, 36)); ImageDraw.Draw(o).text((8, 4), t, fill=(25, 25, 25), font=F); return o
def fit(im, w): return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
def edges(p, r):
    g = np.array(r.convert('L')).astype(float); e = (np.abs(np.diff(g, axis=1, prepend=g[:, :1])) + np.abs(np.diff(g, axis=0, prepend=g[:1]))) > 40
    a = np.array(p).astype(float); a[e] = [255, 225, 0]; return Image.fromarray(a.astype('uint8'))
def shot(name, photo, crop, w=860):
    p = Image.open(photo).convert('RGB'); r = Image.open(f'{D}/{TAG}_{name}.png').convert('RGB').resize(p.size, Image.LANCZOS); mix = Image.blend(p, r, 0.5)
    pc, rc = fit(p.crop(crop), w), fit(r.crop(crop), w); row = [lab(pc, '사진'), lab(rc, '모델 (같은 카메라)'), lab(fit(mix.crop(crop), w), '겹침 50 %'), lab(edges(pc, rc), '모델의 선(노랑)을 사진 위에')]
    f = f'{D}/{TAG}form_{name}.png'
    if os.path.exists(f): row.append(lab(fit(Image.open(f).convert('RGB').resize(p.size, Image.LANCZOS).crop(crop), w), '모델 (연속 음영: 면 보기)'))
    return row
def bp(name, at, origin, kx=1.0):
    """the model's square-on picture (twice the blueprint's size) and the blueprint's lines on it in red"""
    b0 = Image.open(REF + 'bp_line_4view_hires.png').convert('RGB'); b = Image.new('RGB', (b0.width + 400, b0.height + 400), (255, 255, 255)); b.paste(b0, (200, 200)); at = (at[0] + 200, at[1] + 200); r = Image.open(f'{D}/{TAG}_{name}.png').convert('RGB'); w, h = r.size
    x0, y0 = at[0] - origin[0] / 2 / kx, at[1] - origin[1] / 2; c = b.crop((int(round(x0)), int(round(y0)), int(round(x0 + w / 2 / kx)), int(round(y0 + h / 2)))).resize((w, h), Image.LANCZOS)
    dark = np.array(c.convert('L')) < 140; a = np.array(r).astype(float); a[dark] = a[dark] * 0.25 + np.array([200, 0, 30]) * 0.75
    row = [lab(c, '도면'), lab(r, '모델 (직각 투영)'), lab(Image.blend(c, r, 0.5), '겹침 50 %'), lab(Image.fromarray(a.astype('uint8')), '도면 선(빨강)을 모델 위에')]
    f = f'{D}/{TAG}form_{name}.png'
    if os.path.exists(f): row.append(lab(Image.open(f).convert('RGB'), '모델 (연속 음영)'))
    return row
VIEWS = { 'front34': lambda: shot('museum', REF + 'photo_front34_silver_museum.jpg', (60, 90, 1240, 680)), 'front34b': lambda: shot('silver_r', REF + 'photo_front34_silver_r.jpg', (40, 280, 2060, 1130)),
  'rear34': lambda: shot('rear_blue', REF + 'photo_rear34_blue.jpg', (0, 20, 900, 580)),
  'side': lambda: bp('side', (183.5 - 950 / 5.5, 269), (40, 500)), 'front': lambda: bp('front', (191, 582), (380, 500), 0.957), 'rear': lambda: bp('rear', (684, 582), (380, 500), 0.957) }
def sheet(rows, cols=None):
    rows = [r if cols is None else r[:cols] for r in rows]; W = max(sum(i.width for i in r) + 12 * (len(r) - 1) for r in rows) + 24; H = sum(max(i.height for i in r) for r in rows) + 12 * (len(rows) + 1)
    o = Image.new('RGB', (W, H), BG); y = 12
    for r in rows:
        x = 12
        for i in r: o.paste(i, (x, y)); x += i.width + 12
        y += max(i.height for i in r) + 12
    return o
if VIEW == 'quick':
    which = sys.argv[5].split(',') if len(sys.argv) > 5 else ['front34', 'rear34', 'side']; rows = []
    for v in which:
        r = VIEWS[v](); rows.append([fit(i, 620) for i in (r[1:4] if v in ('front34', 'front34b', 'rear34') else [r[1], r[3]] if v != 'side' else [r[3]])] if v != 'side' else [fit(r[3], 1500)])
    sheet(rows).save(OUT)
else:
    r = VIEWS[VIEW](); n = 3 if len(r) > 4 else 2; rows = [r[:n], r[n:]] if VIEW in ('front34', 'front34b', 'rear34') else ([[r[0]], [r[1]], [r[3]]] + ([[r[4]]] if len(r) > 4 else []) if VIEW == 'side' else [r[:2], r[2:4]] + ([[r[4]]] if len(r) > 4 else []))
    sheet(rows).save(OUT)
print(OUT)
