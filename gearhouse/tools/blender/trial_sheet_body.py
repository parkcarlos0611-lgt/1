# Trial sheet (docs/systems/129 §7): the bonnet + front wing + bumper corner, typed shell against the Blender subdivision zone.
#   python3 tools/blender/trial_sheet_body.py <dir> <out.png>
# <dir>/{a,b,c,d,f,g}/v4_museum.png: typed toon, typed soft, zone toon, zone soft, zone at two levels toon, soft (tools/ref/n33_v4_gate.ts)
import sys
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; OUT = sys.argv[2]; BG = (206, 202, 192); W = 760
F = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 22)
def lab(im, t):
    o = Image.new('RGB', (im.width, im.height + 32), BG); o.paste(im, (0, 32)); ImageDraw.Draw(o).text((8, 3), t, fill=(25, 25, 25), font=F); return o
CROP = (150, 290, 860, 620)
def cut(path):
    r = Image.open(path).convert('RGB'); k = r.width / 1280; return r.crop(tuple(round(v * k) for v in CROP)).resize((W, round((CROP[3] - CROP[1]) * W / (CROP[2] - CROP[0]))), Image.LANCZOS)
def ref(f, box=None):
    i = Image.open('docs/reference/frl_style/' + f).convert('RGB'); i = i.crop(tuple(round(v * s) for v, s in zip(box, (i.width, i.height) * 2))) if box else i; h = round(330 * W / 710); o = i.resize((round(i.width * h / i.height), h), Image.LANCZOS); return o.crop(((o.width - W) // 2, 0, (o.width + W) // 2, h)) if o.width > W else o
g = lambda d: cut(f'{D}/{d}/v4_museum.png')
rows = [[lab(cut('docs/reference/bnr33/photo_front34_silver_museum.jpg'), '박물관 사진'), lab(ref('frl_e36_front34.webp'), 'FR Legends 기준 (E36)'), lab(ref('frl_180sx_front34.webp'), 'FR Legends 기준 (180SX)')],
        [lab(g('a'), '툰: 지금의 v4 (보닛+펜더+범퍼 구석 808 삼각형)'), lab(g('c'), '툰: Blender 세분 구역 (860 삼각형)'), lab(g('f'), '툰: Blender 세분 2단 (삼각형 4배, 참고)')],
        [lab(g('b'), 'soft: 지금의 v4'), lab(g('d'), 'soft: Blender 세분 구역'), lab(g('g'), 'soft: Blender 세분 2단 (참고)')]]
Wd = max(sum(i.width for i in r) + 12 * (len(r) + 1) for r in rows); H = sum(max(i.height for i in r) for r in rows) + 12 * (len(rows) + 1); o = Image.new('RGB', (Wd, H), BG); y = 12
for r in rows:
    x = 12
    for i in r: o.paste(i, (x, y)); x += i.width + 12
    y += max(i.height for i in r) + 12
o.save(OUT); print(OUT, o.size)
