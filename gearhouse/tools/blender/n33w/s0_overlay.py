# S0's checking picture: every traced line (render/car/n33/blender5/traces.json) drawn on the blueprint, with the
# 100 mm grid of each view.   python tools/blender/n33w/s0_overlay.py <out.png> [scale] [view a0 a1 b0 b1]
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import bp
out = sys.argv[1]; K = float(sys.argv[2]) if len(sys.argv) > 2 else 3
T = json.load(open('render/car/n33/blender5/traces.json')); im = Image.open(bp.BP).convert('RGB')
box = (0, 0, im.width, im.height)
if len(sys.argv) > 4:
    v = sys.argv[3]; a0, a1, b0, b1 = [float(q) for q in sys.argv[4:8]]; (x0, y0), (x1, y1) = bp.to_px(v, a0, b1), bp.to_px(v, a1, b0); box = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
W, H = int((box[2] - box[0]) * K), int((box[3] - box[1]) * K)
c = im.transform((W, H), Image.AFFINE, (1 / K, 0, box[0], 0, 1 / K, box[1]), Image.BICUBIC); a = np.array(c).astype(float) * 0.6 + 100; c = Image.fromarray(a.astype('uint8')); d = ImageDraw.Draw(c); f = ImageFont.load_default(size=max(10, int(4 * K)))
P = lambda v, p: ((bp.to_px(v, *p)[0] - box[0]) * K, (bp.to_px(v, *p)[1] - box[1]) * K)
rng = {'side': (-100, 4800, 0, 1400), 'plan': (-100, 4800, -900, 900), 'front': (-900, 900, 0, 1400), 'rear': (-900, 900, 0, 1400)}
for v, (a0, a1, b0, b1) in rng.items():
    for q in range(a0, a1 + 1, 100): d.line([P(v, (q, b0)), P(v, (q, b1))], fill=(150, 205, 240) if q % 500 else (240, 170, 110))
    for q in range(b0, b1 + 1, 100): d.line([P(v, (a0, q)), P(v, (a1, q))], fill=(150, 205, 240) if q % 500 else (240, 170, 110))
cols = [(230, 0, 40), (0, 140, 50), (190, 0, 200), (230, 110, 0), (0, 90, 230)]
for v in ('side', 'plan', 'front', 'rear'):
    for k, (name, t) in enumerate(sorted(T[v].items())):
        pts = [P(v, p) for p in t['pts']]; col = cols[k % 5]; d.line(pts + ([pts[0]] if t.get('closed') else []), fill=col, width=max(1, int(K / 2)))
        for p in pts: d.ellipse([p[0] - K / 2, p[1] - K / 2, p[0] + K / 2, p[1] + K / 2], outline=col)
        m = pts[len(pts) // 2]; d.text((m[0] + 3, m[1] + 2), name, fill=col, font=f)
for name, A in T['arch'].items():
    for ring, col in (('lip', (230, 0, 40)), ('flare', (0, 90, 230))):
        (cx, cz), r = A[ring]['centre'], A[ring]['r']; pts = [P('side', (cx + r * np.cos(t), cz + r * np.sin(t))) for t in np.linspace(-0.3, np.pi + 0.3, 80)]; d.line(pts, fill=col, width=max(1, int(K / 2)))
        d.text(P('side', (cx - 150, cz + (40 if ring == 'lip' else -20))), f'{ring} r{r:.0f} @{cx:.0f},{cz:.0f}', fill=col, font=f)
c.save(out); print(out, c.size)
