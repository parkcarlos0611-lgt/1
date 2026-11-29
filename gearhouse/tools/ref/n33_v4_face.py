# The N33's face close-ups (docs/systems/117 §21, §22): one part of the car through a photograph's own camera, as
# photograph | model | the model's lines on the photograph (| the model in continuous shading, with `form`).
#   npx tsx tools/ref/n33_v4_gate.ts <d> parts=all plates ; (the same with `form`)
#   python3 tools/ref/n33_v4_face.py <d> <out.png> museum|silver_r|rear_blue|red x0,y0,x1,y1 [width] [form] [stack]
# The crop is in the photograph's pixels; `stack` lays the pictures one under another.
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
D, OUT, NAME = sys.argv[1], sys.argv[2], sys.argv[3]; CROP = tuple(int(v) for v in sys.argv[4].split(',')); rest = sys.argv[5:]
W = int(next((a for a in rest if a.isdigit()), 900)); FORM = 'form' in rest; STACK = 'stack' in rest; BG = (206, 202, 192)
PHOTO = { 'museum': 'photo_front34_silver_museum.jpg', 'silver_r': 'photo_front34_silver_r.jpg', 'rear_blue': 'photo_rear34_blue.jpg', 'red': 'photo_front_straight_red.jpg' }[NAME]
F = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 22)
def lab(im, t):
    o = Image.new('RGB', (im.width, im.height + 32), BG); o.paste(im, (0, 32)); ImageDraw.Draw(o).text((8, 3), t, fill=(25, 25, 25), font=F); return o
def part(im): return im.crop(CROP).resize((W, round((CROP[3] - CROP[1]) * W / (CROP[2] - CROP[0]))), Image.LANCZOS)
def big(path, size):
    # the model's picture is drawn larger than the photograph: cut from it at its own size, so its lines stay crisp
    r = Image.open(path).convert('RGB'); k = r.width / size[0]; c = tuple(round(v * k) for v in CROP); return r.crop(c).resize((W, round((CROP[3] - CROP[1]) * W / (CROP[2] - CROP[0]))), Image.LANCZOS)
p = Image.open('docs/reference/bnr33/' + PHOTO).convert('RGB'); pc = part(p); rc = big(f'{D}/v4_{NAME}.png', p.size)
g = np.array(rc.convert('L')).astype(float); e = (np.abs(np.diff(g, axis=1, prepend=g[:, :1])) + np.abs(np.diff(g, axis=0, prepend=g[:1]))) > 40
a = np.array(pc).astype(float); a[e] = [255, 225, 0]
row = [lab(pc, '사진'), lab(rc, '모델 (같은 카메라)'), lab(Image.fromarray(a.astype('uint8')), '모델의 선(노랑)을 사진 위에')]
if FORM and os.path.exists(f'{D}/v4form_{NAME}.png'): row.append(lab(big(f'{D}/v4form_{NAME}.png', p.size), '모델 (연속 음영: 면 보기)'))
if STACK:
    o = Image.new('RGB', (W + 24, sum(i.height for i in row) + 12 * (len(row) + 1)), BG); y = 12
    for i in row: o.paste(i, (12, y)); y += i.height + 12
else:
    o = Image.new('RGB', (sum(i.width for i in row) + 12 * (len(row) + 1), row[0].height + 24), BG); x = 12
    for i in row: o.paste(i, (x, 12)); x += i.width + 12
o.save(OUT); print(OUT, o.size)
