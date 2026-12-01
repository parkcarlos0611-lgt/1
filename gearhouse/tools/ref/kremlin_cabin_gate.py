# The large saloon's cabin gate sheet (docs/systems/119 K2): a photograph, the model through the same camera
# (tools/ref/kremlin_cabin_gate.ts) and the two laid over each other half and half, side by side.
#   python3 tools/ref/kremlin_cabin_gate.py <photo> <model.png> <out.png> [crop=x0,y0,x1,y1] [rows: more photo,model pairs]
import sys
from PIL import Image, ImageDraw
args = [a for a in sys.argv[1:] if '=' not in a]; opt = dict(a.split('=') for a in sys.argv[1:] if '=' in a)
out = args[2]; pairs = [(args[0], args[1])] + [(args[i], args[i + 1]) for i in range(3, len(args) - 1, 2)]
rows = []
for ph, md in pairs:
    p = Image.open(ph).convert('RGB'); m = Image.open(md).convert('RGB').resize(p.size, Image.LANCZOS)
    if 'crop' in opt and len(pairs) == 1: box = tuple(int(v) for v in opt['crop'].split(',')); p, m = p.crop(box), m.crop(box)
    k = 640 / p.width; size = (640, round(p.height * k)); p, m = p.resize(size, Image.LANCZOS), m.resize(size, Image.LANCZOS)
    row = Image.new('RGB', (size[0] * 3 + 16, size[1] + 22), (24, 24, 26)); d = ImageDraw.Draw(row)
    for i, (im, t) in enumerate([(p, 'photo'), (m, 'model'), (Image.blend(p, m, 0.5), 'overlay 50%')]): row.paste(im, (i * (size[0] + 8), 22)); d.text((i * (size[0] + 8) + 4, 5), t, fill=(230, 230, 230))
    rows.append(row)
sheet = Image.new('RGB', (max(r.width for r in rows), sum(r.height for r in rows) + 8 * (len(rows) - 1)), (24, 24, 26)); y = 0
for r in rows: sheet.paste(r, (0, y)); y += r.height + 8
sheet.save(out); print(out, sheet.size)
