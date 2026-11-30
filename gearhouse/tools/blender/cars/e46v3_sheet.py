# The E46 v3 block's gate sheets (docs/systems/147 §10 G6, G8): the in-game viewer pictures (tools/ref/viewershot.mjs,
# CLEAN=1 LAND=1, the package's car in the game's own renderer) beside the reference photographs at about the same angle,
# and the part-removal pictures. Plain PIL; no rendering here.
#   python tools/blender/cars/e46v3_sheet.py <shots dir>      -> docs/reference/e46v3/block_sheet.jpg, removal_sheet.jpg
# shots dir: f34, r34, side, front, rear (all parts on); hf_f34, hf_front (bumperF, bonnet off); hr_r34, hr_rear
# (bumperR, boot off); ha_f34, ha_r34 (every socket off: the base chassis alone)
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
REF = os.path.join(ROOT, 'docs', 'reference', 'e46'); OUT = os.path.join(ROOT, 'docs', 'reference', 'e46v3'); os.makedirs(OUT, exist_ok=True)
SH = sys.argv[1]
CW, CH = 760, 352          # one cell
def cell(path, crop=None):
    im = Image.open(path).convert('RGB')
    if crop: w, h = im.size; im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    im.thumbnail((CW, CH), Image.LANCZOS); c = Image.new('RGB', (CW, CH), (238, 238, 238)); c.paste(im, ((CW - im.width) // 2, (CH - im.height) // 2)); return c
def sheet(rows, title, out):
    lab = 26; W = 2 * CW + 30; H = 40 + len(rows) * (CH + lab + 10)
    S = Image.new('RGB', (W, H), (250, 250, 250)); d = ImageDraw.Draw(S); d.text((10, 10), title, fill=(10, 10, 10)); y = 40
    for (la, a), (lb, b) in rows:
        d.text((10, y), la, fill=(30, 30, 30)); d.text((CW + 20, y), lb, fill=(30, 30, 30)); y += lab
        S.paste(a, (10, y)); S.paste(b, (CW + 20, y)); y += CH + 10
    S.save(out, quality=86); print(out)
G = lambda n: os.path.join(SH, n + '.png'); P = lambda n: os.path.join(REF, n)
sheet([(('photo: 3/4 front (stock M3, dark blue)', cell(P('photo_front34_base_darkblue.jpg'))), ('GAME: 3/4 front (viewer, block, flat colours)', cell(G('f34'), (0.12, 0.1, 0.88, 0.95)))),
       (('photo: 3/4 rear (stock M3, yellow)', cell(P('photo_rear34_base_yellow.webp'))), ('GAME: 3/4 rear', cell(G('r34'), (0.12, 0.1, 0.88, 0.95)))),
       (('photo: side (stock M3, yellow)', cell(P('photo_side_base_yellow.jpg'))), ('GAME: side (FR Legends proportions: length 0.93, wheelbase 0.96)', cell(G('side'), (0.12, 0.2, 0.88, 0.8)))),
       (('photo: front straight (user; CSL-style aftermarket bumper)', cell(P('photo_front_m3_straight.webp'))), ('GAME: front straight (stock M3 bumper)', cell(G('front'), (0.25, 0.1, 0.75, 0.95)))),
       (('photo: rear straight (user; stock M3 rear)', cell(P('photo_rear_m3_straight.jpg'))), ('GAME: rear straight', cell(G('rear'), (0.25, 0.1, 0.75, 0.95))))],
      'E46 v3 block (docs/systems/147 stage 3): in-game viewer pictures beside the reference photographs. Flat colours only: detail painting waits for the user check.', os.path.join(OUT, 'block_sheet.jpg'))
sheet([(('GAME: bumperF + bonnet (with its kidneys) off, 3/4', cell(G('hf_f34'), (0.12, 0.1, 0.88, 0.95))), ('GAME: bumperF + bonnet off, front', cell(G('hf_front'), (0.25, 0.1, 0.75, 0.95)))),
       (('GAME: bumperR + boot (with its lamps and lip) off, 3/4 rear', cell(G('hr_r34'), (0.12, 0.1, 0.88, 0.95))), ('GAME: bumperR + boot off, rear', cell(G('hr_rear'), (0.25, 0.1, 0.75, 0.95)))),
       (('GAME: every socket off: the base chassis alone, 3/4 front', cell(G('ha_f34'), (0.12, 0.1, 0.88, 0.95))), ('GAME: the base chassis alone, 3/4 rear', cell(G('ha_r34'), (0.12, 0.1, 0.88, 0.95))))],
      'E46 v3 block: part-removal gate (147 G6), viewershot HIDE=... in the game\'s own renderer', os.path.join(OUT, 'removal_sheet.jpg'))
