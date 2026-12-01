# The BCNR33 v4 gate sheets (docs/systems/147 §10 G6, G8): the in-game viewer pictures (tools/ref/viewershot.mjs, CLEAN=1
# LAND=1 NO_DOOR=1: the package's car in the game's own renderer, FRL look) beside the reference photographs at about the
# same angle, and the part-removal pictures. Plain PIL; no rendering here.
#   python tools/blender/cars/n33v4_sheet.py <shots dir> [<removal shots dir>]
#       -> docs/reference/bnr33v4/final_sheet.jpg (photo | game), removal_sheet.jpg
# shots: f34 (3/4 front), front_z (the lamps and grille, close), front, r34 (3/4 rear), rear, side, wheel_z, door_open;
# removal: hf_f34, hf_front (bumperF + bonnet + grille + head lamps off), hr_r34, hr_rear (bumperR + boot + wing + tail
# lamps off), ha_f34, ha_r34 (every socket off: the base chassis alone)
import os, sys
from PIL import Image, ImageDraw, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REF = os.path.join(ROOT, 'docs', 'reference', 'bnr33'); OUT = os.path.join(ROOT, 'docs', 'reference', 'bnr33v4'); os.makedirs(OUT, exist_ok=True)
A = sys.argv[1]; RM = sys.argv[2] if len(sys.argv) > 2 else A
def cell(path, crop=None, CW=620, CH=330, flip=False):
    c = Image.new('RGB', (CW, CH), (238, 238, 238))
    if not path or not os.path.exists(path): ImageDraw.Draw(c).text((10, 10), 'missing', fill=(120, 0, 0)); return c
    im = Image.open(path).convert('RGB')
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
ROWS = [('3/4 front', P('photo_front34_silver_studio.jpg'), None, False, 'f34', (0.12, 0.08, 0.88, 0.95)),
        ('lamps and grille, front', P('photo_front_straight_white_stock.jpg'), (0.08, 0.40, 0.92, 0.62), False, 'front_z', (0.0, 0.25, 1.0, 0.75)),
        ('front straight (stock bumper)', P('photo_front_straight_white_stock.jpg'), (0.05, 0.12, 0.95, 0.95), False, 'front', (0.22, 0.1, 0.78, 0.95)),
        ('3/4 rear', P('photo_rear34_blue.jpg'), None, False, 'r34', (0.12, 0.1, 0.88, 0.95)),
        ('rear straight', P('photo_rear_straight_white.jpg'), (0.0, 0.1, 1.0, 0.95), False, 'rear', (0.2, 0.1, 0.8, 0.95)),
        ('side (game: FR Legends proportions)', P('photo_side_straight_silver.webp'), (0.03, 0.08, 0.97, 0.95), False, 'side', (0.12, 0.22, 0.88, 0.85))]
rows = [[('photo: ' + la, cell(ph, pc, flip=fl)), ('GAME (FRL look)', cell(G(A, sh), gc))] for la, ph, pc, fl, sh, gc in ROWS]
if os.path.exists(G(A, 'door_open')): rows.append([('GAME: doors open, the cabin (kit; no trim layer: shell painted by the renderer later)', cell(G(A, 'door_open'), (0.1, 0.05, 0.9, 0.95))), ('GAME: front wheel, close', cell(G(A, 'wheel_z'), (0.1, 0.05, 0.9, 0.95)))])
sheet(rows, 'BCNR33 v4: in-game viewer pictures (CLEAN, phone landscape, FRL look) beside the photographs (doc 147 G8); render/car/n33/pkg2', os.path.join(OUT, 'final_sheet.jpg'))
C = lambda n, c=(0.1, 0.05, 0.9, 0.95): cell(G(RM, n), c, 760, 352)
sheet([[('GAME: bumperF + bonnet + grille + head lamps off, 3/4', C('hf_f34')), ('GAME: the same, front', C('hf_front', (0.22, 0.05, 0.78, 0.95)))],
       [('GAME: bumperR + boot + wing + tail lamps off, 3/4 rear', C('hr_r34')), ('GAME: the same, rear', C('hr_rear', (0.22, 0.05, 0.78, 0.95)))],
       [('GAME: every socket off: the base chassis alone, 3/4 front', C('ha_f34')), ('GAME: the base chassis alone, 3/4 rear', C('ha_r34'))]],
      'BCNR33 v4: part-removal gate (doc 147 G6), viewershot HIDE=... in the game\'s own renderer', os.path.join(OUT, 'removal_sheet.jpg'))
