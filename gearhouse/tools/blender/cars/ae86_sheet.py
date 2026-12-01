# The AE86 gate sheets (docs/systems/147 §10 G6, G8, §0-2 #10): the in-game viewer pictures (tools/ref/viewershot.mjs,
# CLEAN=1 LAND=1: the package's car in the game's own renderer, FRL look) beside the user's reference pictures at about the
# same angle, and the part-removal pictures. Plain PIL; no rendering here.
# v2: three columns, the photo | v1 in the game | v2 in the game (v1's pictures: its own sheet's cells,
# docs/reference/ae86v1/final_sheet.jpg, and the user's v1 screenshots docs/reference/ae86/user/game_v1_*.jpg)
#   python3 tools/blender/cars/ae86_sheet.py <shots dir> [<removal shots dir>]
#       -> docs/reference/ae86v2/final_sheet.jpg, removal_sheet.jpg
# shots: front, f34, r34, r34b, rear, side, front_z (the lamp band, close), cabin (the driver's seat), look (looking back);
# removal: hf_f34, hf_front (bumperF + bonnet + grille + head lamps off), hr_r34, hr_rear (bumperR + boot + tail lamps off),
# ha_f34, ha_r34 (every socket off: the base chassis alone)
import os, sys
from PIL import Image, ImageDraw, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REF = os.path.join(ROOT, 'docs', 'reference', 'ae86', 'user'); OUT = os.path.join(ROOT, 'docs', 'reference', 'ae86v2'); os.makedirs(OUT, exist_ok=True)
V1 = os.path.join(ROOT, 'docs', 'reference', 'ae86v1', 'final_sheet.jpg')
A = sys.argv[1]; RM = sys.argv[2] if len(sys.argv) > 2 else A
CW, CH = 520, 300
def fit(im, crop=None, cw=CW, ch=CH, flip=False):
    c = Image.new('RGB', (cw, ch), (238, 238, 238))
    if im is None: ImageDraw.Draw(c).text((10, 10), 'missing', fill=(120, 0, 0)); return c
    if im.mode in ('RGBA', 'LA', 'P'): im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg
    im = im.convert('RGB')
    if flip: im = ImageOps.mirror(im)
    if crop: w, h = im.size; im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    im.thumbnail((cw, ch), Image.LANCZOS); c.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2)); return c
def load(p): return Image.open(p) if p and os.path.exists(p) else None
def v1cell(row):
    """the v1 sheet's game cell of a row (its layout: 2 columns of 620 x 330 under a 24 px label, rows 364 apart from y 40)"""
    if not os.path.exists(V1): return None
    s = Image.open(V1); y = 40 + row * 364 + 24; return s.crop((640, y, 640 + 620, y + 330))
def sheet(rows, title, out, cw=CW, ch=CH):
    lab = 22; n = max(len(r) for r in rows); W = n * cw + (n + 1) * 10; H = 40 + len(rows) * (ch + lab + 10)
    S = Image.new('RGB', (W, H), (250, 250, 250)); d = ImageDraw.Draw(S); d.text((10, 12), title, fill=(10, 10, 10)); y = 40
    for row in rows:
        for k, (la, im) in enumerate(row): d.text((10 + k * (cw + 10), y + 4), la, fill=(30, 30, 30)); S.paste(im, (10 + k * (cw + 10), y + lab))
        y += ch + lab + 10
    S.save(out, quality=86); print(out)
G = lambda n: load(os.path.join(A, n + '.png')); P = lambda n: load(os.path.join(REF, n)); U = lambda n: load(os.path.join(REF, n))
GC = (0.12, 0.08, 0.88, 0.95)          # the game pictures' crop (phone landscape: the car in the middle)
ROWS = [  # label, photo, its crop, v1 picture, its crop, v2 shot, its crop
    ('front, straight (front_straight_white)', P('front_straight_white.jpg'), (0.18, 0.15, 0.82, 0.9), v1cell(2), (0.0, 0.0, 1.0, 1.0), 'front', (0.22, 0.12, 0.78, 0.95)),
    ('lamp band, straight (front_straight_white, close)', P('front_straight_white.jpg'), (0.2, 0.48, 0.8, 0.82), v1cell(1), None, 'front_z', (0.1, 0.25, 0.9, 0.85)),
    ('3/4 front (front34_white2)', P('front34_white2.jpg'), None, v1cell(0), None, 'f34', GC),
    ('3/4 rear (rear34_silver)', P('rear34_silver.jpg'), None, v1cell(3), None, 'r34', GC),
    ('3/4 rear, low side (rear34_red2)', P('rear34_red2.jpg'), None, U('game_v1_rear_side.jpg'), None, 'r34b', GC),
    ('rear (blueprint)', P('blueprint_levin_gtapex.jpg'), (0.69, 0.56, 0.99, 0.84), v1cell(4), None, 'rear', (0.22, 0.1, 0.78, 0.95)),
    ('side (blueprint; game: FR Legends proportions)', P('blueprint_levin_gtapex.jpg'), (0.05, 0.1, 0.66, 0.4), v1cell(5), None, 'side', (0.08, 0.2, 0.92, 0.85)),
    ('cockpit (dash.jpg, right-hand drive)', P('dash.jpg'), None, U('game_v1_dash.jpg'), None, 'cabin', (0.0, 0.0, 1.0, 1.0)),
    ('looking back from the seat (v1: the user\'s screenshot)', None, None, U('game_v1_cpillar.jpg'), None, 'look', (0.0, 0.0, 1.0, 1.0))]
rows = []
for la, ph, pc, v1, vc, sh, gc in ROWS:
    rows.append([('ref: ' + la, fit(ph, pc)), ('v1 in the game', fit(v1, vc)), ('v2 in the game (FRL look)', fit(G(sh), gc))])
sheet(rows, 'AE86 v2 (Levin GT-Apex, 3-door): the user photo | v1 | v2, in-game viewer pictures (CLEAN, phone landscape, FRL look), doc 147 G8; render/car/ae86/pkg2',
      os.path.join(OUT, 'final_sheet.jpg'))
if os.path.exists(os.path.join(RM, 'hf_f34.png')):
    C = lambda n, c=(0.1, 0.05, 0.9, 0.95): fit(load(os.path.join(RM, n + '.png')), c, 700, 330)
    sheet([[('GAME: bumperF + bonnet + grille + head lamps off, 3/4', C('hf_f34')), ('GAME: the same, front', C('hf_front', (0.22, 0.05, 0.78, 0.95)))],
           [('GAME: bumperR + hatch + tail lamps off, 3/4 rear', C('hr_r34')), ('GAME: the same, rear', C('hr_rear', (0.22, 0.05, 0.78, 0.95)))]],
          'AE86 v2: part-removal gate (doc 147 G6), viewershot HIDE=... in the game\'s own renderer', os.path.join(OUT, 'removal_sheet.jpg'), 700, 330)
