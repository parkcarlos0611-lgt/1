# The E46 v3 block's gate sheets (docs/systems/147 §10 G6, G8): the in-game viewer pictures (tools/ref/viewershot.mjs,
# CLEAN=1 LAND=1 NO_DOOR=1, the package's car in the game's own renderer) beside the reference photographs at about the same
# angle, before and after a change, and the part-removal pictures. Plain PIL; no rendering here.
#   python tools/blender/cars/e46v3_sheet.py <after shots> [<before shots>] [<removal shots>]
#       -> docs/reference/e46v3/block_sheet.jpg (photo | before | after), removal_sheet.jpg
# shots: f34_z (3/4 front, 3 notches in), front_z (front, 4 notches in: its lamp band cropped), front, r34 (rear, dragged
# 70 px), rear_z, side; removal: hf_f34, hf_front (bumperF + bonnet off), hr_r34, hr_rear (bumperR + boot off), ha_f34,
# ha_r34 (every socket off: the base chassis alone)
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REF = os.path.join(ROOT, 'docs', 'reference', 'e46'); OUT = os.path.join(ROOT, 'docs', 'reference', 'e46v3'); os.makedirs(OUT, exist_ok=True)
A = sys.argv[1]; B = sys.argv[2] if len(sys.argv) > 2 else None; RM = sys.argv[3] if len(sys.argv) > 3 else A
def cell(path, crop=None, CW=620, CH=330):
    c = Image.new('RGB', (CW, CH), (238, 238, 238))
    if not path or not os.path.exists(path): ImageDraw.Draw(c).text((10, 10), 'missing', fill=(120, 0, 0)); return c
    im = Image.open(path).convert('RGB')
    if crop: w, h = im.size; im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    im.thumbnail((CW, CH), Image.LANCZOS); c.paste(im, ((CW - im.width) // 2, (CH - im.height) // 2)); return c
def sheet(rows, title, out):
    lab = 24; n = len(rows[0]); CW, CH = rows[0][0][1].size; W = n * CW + (n + 1) * 10; H = 40 + len(rows) * (CH + lab + 10)
    S = Image.new('RGB', (W, H), (250, 250, 250)); d = ImageDraw.Draw(S); d.text((10, 10), title, fill=(10, 10, 10)); y = 40
    for row in rows:
        for k, (la, im) in enumerate(row): d.text((10 + k * (CW + 10), y), la, fill=(30, 30, 30)); S.paste(im, (10 + k * (CW + 10), y + lab))
        y += CH + lab + 10
    S.save(out, quality=86); print(out)
G = lambda d, n: os.path.join(d, n + '.png') if d else None; P = lambda n: os.path.join(REF, n)
ROWS = [('3/4 front', P('photo_front34_base_darkblue.jpg'), None, 'f34_z', (0.0, 0.0, 1.0, 1.0)),
        ('lamps and kidneys, front', P('photo_front_m3_straight.webp'), (0.2, 0.42, 0.8, 0.62), 'front_z', (0.15, 0.52, 0.85, 0.82)),
        ('front straight (photo: stock M3 bumper)', P('photo_front_base_yellow.webp'), (0.2, 0.3, 1.0, 0.9), 'front', (0.22, 0.1, 0.78, 0.95)),
        ('3/4 rear', P('photo_rear34_base_yellow.webp'), None, 'r34', (0.1, 0.1, 0.9, 0.95)),
        ('rear', P('photo_rear_m3_straight.jpg'), (0.0, 0.25, 1.0, 0.9), 'rear_z', (0.0, 0.0, 1.0, 1.0)),
        ('side (game: FR Legends proportions)', P('photo_side_base_yellow.jpg'), (0.05, 0.25, 0.95, 0.8), 'side', (0.12, 0.22, 0.88, 0.85))]
rows = []
for la, ph, pc, sh, gc in ROWS:
    r = [('photo: ' + la, cell(ph, pc))]
    if B: r.append(('GAME before', cell(G(B, sh), gc)))
    r.append(('GAME (painted, stage 4)' if not B else 'GAME after', cell(G(A, sh), gc))); rows.append(r)
if not B and os.path.exists(G(A, 'door_open')):          # the interior check (doors open) and the side's painted details close
    rows.append([('GAME: doors open, the cabin kit (interior check)', cell(G(A, 'door_open'), (0.1, 0.05, 0.9, 0.95))), ('GAME: side close: handle and lock, M gill, strip, belt seal', cell(G(A, 'side_z'), (0.05, 0.15, 0.95, 0.85)))])
sheet(rows, 'E46 v3: in-game viewer pictures (CLEAN, phone landscape) beside the photographs' + (', before and after' if B else ', painted (doc 147 stage 4); the game\'s E46 (render/car/e46/pkg2)'), os.path.join(OUT, 'block_sheet.jpg'))
C = lambda n, c=(0.1, 0.05, 0.9, 0.95): cell(G(RM, n), c, 760, 352)
sheet([[('GAME: bumperF + bonnet + kidneys (grille) off, 3/4', C('hf_f34')), ('GAME: bumperF + bonnet off, front', C('hf_front', (0.22, 0.05, 0.78, 0.95)))],
       [('GAME: bumperR + boot + its lid lamps and lip off, 3/4 rear', C('hr_r34')), ('GAME: bumperR + boot off, rear', C('hr_rear', (0.22, 0.05, 0.78, 0.95)))],
       [('GAME: every socket off: the base chassis alone, 3/4 front', C('ha_f34')), ('GAME: the base chassis alone, 3/4 rear', C('ha_r34'))]],
      'E46 v3 block: part-removal gate (147 G6), viewershot HIDE=... in the game\'s own renderer (after the finish pass)', os.path.join(OUT, 'removal_sheet.jpg'))
