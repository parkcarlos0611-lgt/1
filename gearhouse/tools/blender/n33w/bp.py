# The blueprint's four views as millimetre frames (docs/systems/117 §27 S0), and gridded crops of them to read by.
#   python tools/blender/n33w/bp.py crop <view> <a0> <a1> <b0> <b1> <out.png> [scale] [traces.json]
# view: side (a = x, b = z) | plan (a = x, b = y) | front, rear (a = y, b = z). Units mm; x from the nose back, z up.
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
BP = 'docs/reference/bnr33/bp_line_4view_hires.png'
MM = 5.5            # millimetres a pixel: the wheelbase's 494.5 px are the car's 2,720
# each view: pixel of its origin, the pixel axes of a and b (sign), and the scale across (the drawing's plan is drawn
# and its end views 4.9 % wide (340 px for the car's 1,780 mm: 5.24 mm a pixel across), the same in all three)
VIEWS = {
    'side':  dict(o=(183.5 - 950 / MM, 269.0), ka=MM, kb=-MM),
    'plan':  dict(o=(183.5 - 950 / MM, 806.5), ka=MM, kb=-MM * 0.953),   # b = y (the car's left, +y, is up the page)
    'front': dict(o=(190.5, 582.0), ka=MM * 0.953, kb=-MM),
    'rear':  dict(o=(683.8, 582.0), ka=MM * 0.953, kb=-MM),
}
def to_mm(view, px, py): v = VIEWS[view]; return ((px - v['o'][0]) * v['ka'], (py - v['o'][1]) * v['kb'])
def to_px(view, a, b): v = VIEWS[view]; return (v['o'][0] + a / v['ka'], v['o'][1] + b / v['kb'])
def image(): return Image.open(BP).convert('L')
def crop(view, a0, a1, b0, b1, out, scale=4, traces=None, step=100):
    im = image(); (x0, y0), (x1, y1) = to_px(view, a0, b1), to_px(view, a1, b0); x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
    W, H = int((x1 - x0) * scale), int((y1 - y0) * scale)
    c = im.transform((W, H), Image.AFFINE, (1 / scale, 0, x0, 0, 1 / scale, y0), Image.BICUBIC).convert('RGB'); d = ImageDraw.Draw(c)
    P = lambda a, b: ((to_px(view, a, b)[0] - x0) * scale, (to_px(view, a, b)[1] - y0) * scale)
    f = ImageFont.load_default(size=13)
    for a in range(int(np.ceil(min(a0, a1) / step) * step), int(max(a0, a1)) + 1, step):
        d.line([P(a, b0), P(a, b1)], fill=(120, 200, 255) if a % 500 else (255, 140, 60), width=1); d.text((P(a, b1)[0] + 2, 2), str(a), fill=(0, 90, 200), font=f)
    for b in range(int(np.ceil(min(b0, b1) / step) * step), int(max(b0, b1)) + 1, step):
        d.line([P(a0, b), P(a1, b)], fill=(120, 200, 255) if b % 500 else (255, 140, 60), width=1); d.text((2, P(a0, b)[1] + 1), str(b), fill=(0, 90, 200), font=f)
    if traces:
        T = json.load(open(traces)); cols = [(230, 0, 40), (0, 160, 60), (200, 0, 200), (240, 130, 0), (0, 120, 220)]
        for k, (name, t) in enumerate(sorted(T.get(view, {}).items())):
            pts = [P(*p) for p in t['pts']]; col = cols[k % len(cols)]
            if len(pts) > 1: d.line(pts + ([pts[0]] if t.get('closed') else []), fill=col, width=1)
            for p in pts: d.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], outline=col)
            if pts: d.text((pts[0][0] + 4, pts[0][1] - 14), name, fill=col, font=f)
    c.save(out); print(out, c.size)
if __name__ == '__main__' and sys.argv[1] == 'crop':
    a = sys.argv; crop(a[2], *[float(v) for v in a[3:7]], a[7], float(a[8]) if len(a) > 8 else 4, a[9] if len(a) > 9 else None)
