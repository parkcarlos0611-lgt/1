# The AE86 gate sheets (docs/systems/147 §10 G6, G8, §0-2 #10): the in-game viewer pictures (tools/ref/viewershot.mjs,
# CLEAN=1 LAND=1: the package's car in the game's own renderer, FRL look) beside the user's reference pictures at about the
# same angle, and the part-removal pictures. Plain PIL; no rendering here.
#   python3 tools/blender/cars/ae86_sheet.py <shots dir> [<removal shots dir>] [<E46 shots dir>]
#       -> docs/reference/ae86v1/final_sheet.jpg (reference | game), removal_sheet.jpg
# shots: f34, r34, side, front, rear, front_z (the lamp band, close), cabin (the driver's seat), wheel_z;
# removal: hf_f34, hf_front (bumperF + bonnet + grille + head lamps off), hr_r34, hr_rear (bumperR + boot + tail lamps off),
# ha_f34, ha_r34 (every socket off: the base chassis alone); E46 (optional): its f34 for the look's comparison
import os, sys
from PIL import Image, ImageDraw, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REF = os.path.join(ROOT, 'docs', 'reference', 'ae86', 'user'); OUT = os.path.join(ROOT, 'docs', 'reference', 'ae86v1'); os.makedirs(OUT, exist_ok=True)
A = sys.argv[1]; RM = sys.argv[2] if len(sys.argv) > 2 else A; E46 = sys.argv[3] if len(sys.argv) > 3 else None
def cell(path, crop=None, CW=620, CH=330, flip=False):
    c = Image.new('RGB', (CW, CH), (238, 238, 238))
    if not path or not os.path.exists(path): ImageDraw.Draw(c).text((10, 10), 'missing', fill=(120, 0, 0)); return c
    im = Image.open(path)
    if im.mode in ('RGBA', 'LA', 'P'): im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg
    im = im.convert('RGB')
    if flip: im = ImageOps.mirror(im)
    if crop: w, h = im.size; im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    im.thumbnail((CW, CH), Image.LANCZOS); c.paste(im, ((CW - im.width) // 2, (CH - im.height) // 2)); return c
def sheet(rows, title, out):
    lab = 24; n = max(len(r) for r in rows); CW, CH = rows[0][0][1].size; W = n * CW + (n + 1) * 10; H = 40 + len(rows) * (CH + lab + 10)
    S = Image.new('RGB', (W, H), (250, 250, 250)); d = ImageDraw.Draw(S); d.text((10, 10), title, fill=(10, 10, 10)); y = 40
    for row in rows:
        for k, (la, im) in enumerate(row): d.text((10 + k * (CW + 10), y), la, fill=(30, 30, 30)); S.paste(im, (10 + k * (CW + 10), y + lab))
        y += CH + lab + 10
    S.save(out, quality=86); print(out)
G = lambda d, n: os.path.join(d, n + '.png'); P = lambda n: os.path.join(REF, n)
BP = P('blueprint_levin_gtapex.jpg')
ROWS = [('3/4 front (front34_red)', P('front34_red.jpg'), (0.0, 0.33, 1.0, 0.95), False, 'f34', (0.12, 0.12, 0.88, 0.92)),
        ('lamp band, front (front34_red, close)', P('front34_red.jpg'), (0.02, 0.6, 0.38, 0.86), False, 'front_z', (0.0, 0.25, 1.0, 0.8)),
        ('front (blueprint, numbers only)', BP, (0.69, 0.1, 0.99, 0.38), False, 'front', (0.22, 0.1, 0.78, 0.95)),
        ('3/4 rear (rear34_red)', P('rear34_red.png'), None, False, 'r34', (0.12, 0.12, 0.88, 0.92)),
        ('rear (blueprint)', BP, (0.69, 0.56, 0.99, 0.84), False, 'rear', (0.22, 0.1, 0.78, 0.95)),
        ('side (blueprint; game: FR Legends proportions)', BP, (0.05, 0.1, 0.66, 0.4), False, 'side', (0.1, 0.22, 0.9, 0.85)),
        ('cockpit (dash.jpg, right-hand drive)', P('dash.jpg'), None, False, 'cabin', (0.0, 0.0, 1.0, 1.0)),
        ('wheel (wheel_stock_4hole.jpg; game: the front wheel in the 3/4 picture)', P('wheel_stock_4hole.jpg'), None, False, 'f34', (0.33, 0.55, 0.58, 0.98))]
rows = [[('ref: ' + la, cell(ph, pc, flip=fl)), ('GAME (FRL look)', cell(G(A, sh), gc))] for la, ph, pc, fl, sh, gc in ROWS]
if E46 and os.path.exists(G(E46, 'f34')): rows.append([('GAME: E46 (the same look, for comparison)', cell(G(E46, 'f34'), (0.12, 0.12, 0.88, 0.92))), ('GAME: AE86', cell(G(A, 'f34'), (0.12, 0.12, 0.88, 0.92)))])
sheet(rows, 'AE86 (Levin GT-Apex, 3-door): in-game viewer pictures (CLEAN, phone landscape, FRL look) beside the user references (doc 147 G8); render/car/ae86/pkg2', os.path.join(OUT, 'final_sheet.jpg'))
if os.path.exists(G(RM, 'hf_f34')):
    C = lambda n, c=(0.1, 0.05, 0.9, 0.95): cell(G(RM, n), c, 760, 352)
    sheet([[('GAME: bumperF + bonnet + grille + head lamps off, 3/4', C('hf_f34')), ('GAME: the same, front', C('hf_front', (0.22, 0.05, 0.78, 0.95)))],
           [('GAME: bumperR + hatch + tail lamps off, 3/4 rear', C('hr_r34')), ('GAME: the same, rear', C('hr_rear', (0.22, 0.05, 0.78, 0.95)))],
           [('GAME: every socket off: the base chassis alone, 3/4 front', C('ha_f34')), ('GAME: the base chassis alone, 3/4 rear', C('ha_r34'))]],
          'AE86: part-removal gate (doc 147 G6), viewershot HIDE=... in the game\'s own renderer', os.path.join(OUT, 'removal_sheet.jpg'))
