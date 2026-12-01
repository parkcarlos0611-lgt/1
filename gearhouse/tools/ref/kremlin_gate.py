# The large saloon's gate pictures (docs/systems/119 K1), from the renders of tools/ref/kremlin_gate.ts:
#   npx tsx tools/ref/kremlin_gate.ts <d> ; npx tsx tools/ref/kremlin_gate.ts <d> form
#   python3 tools/ref/kremlin_gate.py <d> <out prefix> [tag]      (tag: shell, or stock_tsar / stock_olympic)
# For each photograph: the photograph, the model through the same camera, the two laid over each other half and half,
# the model's lines on the photograph. Then the model square on with the line drawing's lines in red over it (side,
# plan, front, rear; the drawing scaled 0.967 across in plan and 0.939 across at the ends, 9.45 mm a pixel up).
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
D, OUT = sys.argv[1], sys.argv[2]; TAG = sys.argv[3] if len(sys.argv) > 3 else 'shell'; BG = (206, 202, 192); REF = 'docs/reference/kremlin/'
F = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 24)
def lab(im, t):
    o = Image.new('RGB', (im.width, im.height + 36), BG); o.paste(im, (0, 36)); ImageDraw.Draw(o).text((8, 4), t, fill=(25, 25, 25), font=F); return o
def fit(im, w): return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
def shot(name, photo, crop, w=760):
    p = Image.open(photo).convert('RGB'); r = Image.open(f'{D}/{TAG}_{name}.png').convert('RGB').resize(p.size, Image.LANCZOS); mix = Image.blend(p, r, 0.5)
    g = np.array(r.convert('L')).astype(float); e = (np.abs(np.diff(g, axis=1, prepend=g[:, :1])) + np.abs(np.diff(g, axis=0, prepend=g[:1]))) > 40; a = np.array(p).astype(float); a[e] = [255, 225, 0]
    row = [lab(fit(p.crop(crop), w), '사진'), lab(fit(r.crop(crop), w), '모델 (같은 카메라)'), lab(fit(mix.crop(crop), w), '겹침 50 %'), lab(fit(Image.fromarray(a.astype('uint8')).crop(crop), w), '모델의 선(노랑)을 사진 위에')]
    fm = f'{D}/{TAG}form_{name}.png' if TAG != 'shell' else f'{D}/form_{name}.png'
    if os.path.exists(fm): row.append(lab(fit(Image.open(fm).convert('RGB').resize(p.size, Image.LANCZOS).crop(crop), w), '모델 (연속 음영: 면 보기)'))
    return row
BP = Image.open(REF + 'bp_line_4view.gif').convert('RGB')
def bp(name, ax, bx, ay, by, title, rot=False):
    """the model's square-on picture with the drawing's dark lines in red over it: picture X = ax * drawing x + bx, Y = ay * drawing y + by"""
    r = Image.open(f'{D}/{TAG}_{name}.png').convert('RGB')
    if rot: r = r.rotate(-90, expand=True)
    w, h = r.size; x0, x1, y0, y1 = -bx / ax, (w - bx) / ax, -by / ay, (h - by) / ay
    big = Image.new('RGB', (BP.width + 400, BP.height + 400), (255, 255, 255)); big.paste(BP, (200, 200))
    c = big.crop((int(round(x0 + 200)), int(round(y0 + 200)), int(round(x1 + 200)), int(round(y1 + 200)))).resize((w, h), Image.LANCZOS)
    dark = np.array(c.convert('L')) < 150; a = np.array(r).astype(float); a[dark] = a[dark] * 0.2 + np.array([210, 0, 30]) * 0.8
    return [lab(r, '모델 ' + title), lab(Image.fromarray(a.astype('uint8')), '도면 선(빨강)을 모델 위에')]
def sheet(rows, title, out):
    W = max(sum(i.width for i in r) + 16 * (len(r) - 1) for r in rows) + 40; H = sum(max(i.height for i in r) for r in rows) + 20 * (len(rows) + 1) + 56
    o = Image.new('RGB', (W, H), BG); ImageDraw.Draw(o).text((20, 12), title, fill=(10, 10, 10), font=ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 32)); y = 76
    for r in rows:
        h = max(i.height for i in r); x = 20
        for i in r: o.paste(i, (x, y)); x += i.width + 16
        y += h + 20
    o.save(out); print(out, o.size)
if TAG == 'close':
    # one part's same-angle picture: python3 tools/ref/kremlin_gate.py <d> <out.png> close head|tail|face|rear  (from kremlin_gate.ts ... stock [trim=tsar] close)
    part = sys.argv[4]; S = ('stock_olympic', 'front_silver', 'photo_front34_athlete_silver.webp', '올림픽'); P = ('stock_tsar', 'front_pearl', 'photo_front34_royal_pearl.webp', '차르'); RW = 'photo_rear34_athlete.webp'; RD = 'photo_rear34_royal_dark.webp'
    W = {'head': [S + ((450, 440, 700, 580),), P + ((250, 280, 500, 420),)], 'face': [S + ((430, 400, 1010, 740),), P + ((0, 240, 520, 640),)], 'grille': [S + ((640, 460, 900, 590),), P + ((80, 280, 340, 440),)], 'bumper': [S + ((530, 570, 830, 670),), P + ((180, 430, 480, 560),)],
        'tail': [('stock_olympic', 'rear_white', RW, '올림픽', (200, 310, 380, 410)), ('stock_tsar', 'rear_dark', RD, '차르', (410, 310, 640, 430))],
        'rear': [('stock_olympic', 'rear_white', RW, '올림픽', (20, 240, 560, 600)), ('stock_tsar', 'rear_dark', RD, '차르', (280, 190, 960, 640))]}[part]; rows = []
    for tag, sh, ph, nm, win in W:
        r = Image.open(f'{D}/{tag}_{sh}_{part}.png').convert('RGB'); q = Image.open(REF + ph).convert('RGB').crop(win).resize(r.size, Image.LANCZOS)
        g = np.array(r.convert('L')).astype(float); e = (np.abs(np.diff(g, axis=1, prepend=g[:, :1])) + np.abs(np.diff(g, axis=0, prepend=g[:1]))) > 60; a = np.array(q).astype(float); a[e] = [255, 225, 0]
        rows.append([lab(q, nm + ': 사진'), lab(r, '모델 (같은 카메라)'), lab(Image.fromarray(a.astype('uint8')), '모델의 선(노랑)을 사진 위에')])
    sheet(rows, '크렘린 — ' + {'head': '헤드램프', 'tail': '테일램프', 'face': '얼굴 (앞 3/4)', 'grille': '그릴', 'bumper': '앞 범퍼 (흡기구·안개등)', 'rear': '뒤 (뒤 3/4)'}[part] + ': 같은 각도 대조', OUT); sys.exit(0)
name = {'shell': '차체 껍질', 'stock_tsar': '순정 차르', 'stock_olympic': '순정 올림픽'}.get(TAG, TAG)
# the formal trim is laid over its own photograph (the pearl car, close and wide); the others over the sporting trim's two
rows = [shot('front_pearl', REF + 'photo_front34_royal_pearl.webp', (20, 120, 1010, 640))] if TAG == 'stock_tsar' else []
rows += [shot('front_silver', REF + 'photo_front34_athlete_silver.webp', (30, 250, 1000, 720)), shot('rear_white', REF + 'photo_rear34_athlete.webp', (30, 170, 990, 600))]
sheet(rows, f'크렘린 K1 — {name}: 앞 3/4·뒤 3/4 사진 대조', f'{OUT}_{TAG}_photo.png')
side = bp('side', 4, 15.6, 4.047, -920.6, '(측면 직각 투영)'); plan = bp('plan', 4, 7.6, 3.867, 450 - 113 * 3.867, '(평면)', True)
front = bp('front', 3.889, 450 - 665 * 3.889, 4.141, -953.2, '(정면)'); rear = bp('rear', 3.889, 450 - 664 * 3.889, 4.141, -170.5, '(후면)')
sheet([side, plan, front + rear], f'크렘린 K1 — {name}: 선 도면 대조 (측면·평면·정면·후면)', f'{OUT}_{TAG}_bp.png')
