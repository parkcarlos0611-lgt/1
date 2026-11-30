# The E46 v3 lamps against the straight photographs (docs/systems/147 §10 G2): each lamp's outline read off the photo
# plates by colour (docs/reference/e46/plates: front.png = photo_front_m3_straight on x 150, rear.png =
# photo_rear_m3_straight on x 4380, both through the photographs' fitted cameras, measured.json photo_crosscheck), and
# the model's lamp outlines projected through the same cameras onto the same plates. 147 R5: where the photo and the
# measured numbers differ, the photo wins.
#  - head lamp: the plate's pixels that are not blue paint, the component under the lamp, thin lines (shut lines, the
#    wing's edge) opened away, clipped at z 707 (above it the bonnet/wing corner's dark wedge joins in); main and corner
#    lamp together, the dark bezel included (the model's outline is the bezel's outer edge too)
#  - tail lamps: the red pixels, and above the red on the quarter's lamp its clear top up to the dark rim, then the rim
#    itself (one pixel); the quarter's and the lid's lamps together (the boot's shut line between them is not measured:
#    the model's two outlines are closed over the gap first)
# The outlines are compared both ways on a 0.5 mm raster of the plate: every photo boundary point to the model's
# outline and every model outline point to the photo's (mean, p95, mm on the plate).
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PD = os.path.join(ROOT, 'docs', 'reference', 'e46', 'plates')
CAM = {'hl': ((-7541.0, 19.0, 835.0), 150.0), 'tl': ((15563.0, 0.0, 400.0), 4380.0)}
def onplate(kind, p):
    C, X = CAM[kind]; t = (X - C[0]) / (p[0] - C[0]); return (C[1] + (p[1] - C[1]) * t, C[2] + (p[2] - C[2]) * t)
def offplate(kind, y, z, x):
    """the 3D point at depth x that shows at (y, z) on the plate"""
    C, X = CAM[kind]; t = (x - C[0]) / (X - C[0]); return (x, C[1] + (y - C[1]) * t, C[2] + (z - C[2]) * t)
ST = ndimage.generate_binary_structure(2, 1)
def _px_front(r, c): return (-1100.0 + c * 2.0, 1500.0 - r * 2.0)
def rear_dz():
    """the rear plate's height offset at the tail: its camera's height is weakly determined (plates.json: it trades against
    the pitch), and the plate reads the whole tail ~10 mm low against the measured body. Read from a BODY line, not a lamp:
    the boot lid's lower shut gap (lid edge z 659, the gap's middle ~657) is the dark row near plate z 650 across the
    centre (y -100..+200, under the plate frame); its darkness-weighted row against 657"""
    im = np.asarray(Image.open(os.path.join(PD, 'rear.png')).convert('L')).astype(float); w = 0.0; s_ = 0.0
    for c in range(250, 326):
        for r in range(206, 218):
            v = im[r, c]
            if v < 120: k = (120 - v) ** 2; w += k; s_ += k * r
    return 657.0 - (1500.0 - 4.0 * s_ / w)
DZ_REAR = rear_dz()
def _px_rear(r, c): return (1100.0 - c * 4.0, 1500.0 - r * 4.0 + DZ_REAR)
def photo_mask(kind):
    """-> (boolean mask over a box of the plate, box (r0, r1, c0, c1), mm per px, px -> (y, z))"""
    if kind == 'hl':
        im = np.asarray(Image.open(os.path.join(PD, 'front.png')).convert('RGB')).astype(int); r, g, b = im[..., 0], im[..., 1], im[..., 2]; box = (370, 490, 680, 960)
        def part(t, k):
            sub = ~((b - r > t) & (b > 40))[box[0]:box[1], box[2]:box[3]]; o = ndimage.binary_opening(sub, ST, iterations=k); lab, _ = ndimage.label(o)
            m = ndimage.binary_dilation(lab == lab[440 - box[0], 780 - box[2]], ST, iterations=k) & sub
            for rr in range(m.shape[0]):
                if _px_front(rr + box[0], 0)[1] > 707: m[rr] = False
            return ndimage.binary_fill_holes(m)
        # a loose paint test (pale highlights on the wing and the dark wedge over the corner lamp count as paint), and in the
        # lamp's lower half, inboard of the corner lamp, a strict one (the smoked case there mirrors the navy paint)
        L = part(18, 3); Sx = part(35, 3); low = np.zeros_like(L)
        for rr in range(L.shape[0]):
            for cc in range(L.shape[1]):
                y, z = _px_front(rr + box[0], cc + box[2]); low[rr, cc] = z < 640 and y < 690
        m = L | (Sx & low & ndimage.binary_dilation(L, ST, iterations=6))
        return ndimage.binary_fill_holes(ndimage.binary_closing(m, ST, 1)), box, 2.0, _px_front
    im = np.asarray(Image.open(os.path.join(PD, 'rear.png')).convert('RGB')).astype(int); r, g = im[..., 0], im[..., 1]
    box = (140, 215, 75, 200); red = (r - g > 50)[box[0]:box[1], box[2]:box[3]]; br = im.sum(2)[box[0]:box[1], box[2]:box[3]] / 3.0
    red = ndimage.binary_opening(red, ST, 1); lab, n = ndimage.label(red); sz = ndimage.sum(red, lab, range(1, n + 1)); red = lab == (1 + int(np.argmax(sz))); m = red.copy()
    for c in range(m.shape[1]):
        rows = np.nonzero(red[:, c])[0]
        if not len(rows): continue
        k = rows[0] - 1
        while k > 0 and br[k, c] >= 95 and rows[0] - k < 22: m[k, c] = True; k -= 1
    m = ndimage.binary_fill_holes(ndimage.binary_closing(m, ST, 1)); m = ndimage.binary_opening(m, np.ones((3, 3), bool), 1)
    m = ndimage.binary_dilation(m, ST, 1)          # the dark rim round the lamp (one pixel, 4 mm) is the lamp's bezel: the model's outline is its outer edge
    return m, box, 4.0, _px_rear
RES = 0.5
def _grid(kind):
    m, box, mm, px = photo_mask(kind); y0, z0 = px(box[0], box[2]); y1, z1 = px(box[1], box[3])
    ylo, yhi, zlo, zhi = min(y0, y1) - 20, max(y0, y1) + 20, min(z0, z1) - 20, max(z0, z1) + 20; W = int((yhi - ylo) / RES); H = int((zhi - zlo) / RES)
    to = lambda y, z: ((y - ylo) / RES, (zhi - z) / RES)
    # the photo mask resampled onto the fine raster (each plate pixel a square mm x mm)
    big = Image.new('L', (W, H), 0); d = ImageDraw.Draw(big)
    for rr, cc in zip(*np.nonzero(m)):
        ya, za = px(rr + box[0] - 0.5, cc + box[2] - 0.5); yb, zb = px(rr + box[0] + 0.5, cc + box[2] + 0.5); a, b_ = to(ya, za), to(yb, zb)
        d.rectangle([min(a[0], b_[0]), min(a[1], b_[1]), max(a[0], b_[0]), max(a[1], b_[1])], fill=255)
    return np.asarray(big) > 0, to, (W, H)
def _edge(m): return m & ~ndimage.binary_erosion(m, ST)
def compare(kind, loops):
    """loops: the model's lamp outlines (3D, car mm). -> dict(photo_to_model mean/p95, model_to_photo mean/p95, both)"""
    P, to, (W, H) = _grid(kind); im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for L in loops: d.polygon([to(*onplate(kind, q)) for q in L], fill=255)
    Mm = ndimage.binary_closing(np.asarray(im) > 0, ST, iterations=int(8 / RES)); eP, eM = _edge(P), _edge(Mm)
    dM = ndimage.distance_transform_edt(~eM) * RES; dP = ndimage.distance_transform_edt(~eP) * RES
    a = dM[eP]; b = dP[eM]; s = lambda v: {'mean': round(float(v.mean()), 1), 'p95': round(float(np.percentile(v, 95)), 1)}
    return {'photo_to_model': s(a), 'model_to_photo': s(b), 'both': s(np.concatenate([a, b]))}
def boundary_points(kind):
    """the photo outline's points on the plate (y, z), for fitting"""
    P, to, (W, H) = _grid(kind); e = _edge(P); rr, cc = np.nonzero(e); ys = rr * 0 + 0.0
    m, box, mm, px = photo_mask(kind); y0, z0 = px(box[0], box[2]); y1, z1 = px(box[1], box[3]); ylo, zhi = min(y0, y1) - 20, max(z0, z1) + 20
    return np.stack([ylo + cc * RES, zhi - rr * RES], 1)
def sheet(kind, loops, out, extra=()):
    """the plate's lamp with the photo outline (green) and the model's (red) at 6x"""
    m, box, mm, px = photo_mask(kind); im = Image.open(os.path.join(PD, 'front.png' if kind == 'hl' else 'rear.png')).convert('RGB')
    S = 6 if kind == 'hl' else 10; cr = im.crop((box[2], box[0], box[3], box[1])).resize(((box[3] - box[2]) * S, (box[1] - box[0]) * S), Image.BICUBIC); d = ImageDraw.Draw(cr)
    inv = (lambda y, z: (((y + 1100) / 2.0 - box[2]) * S, ((1500 - z) / 2.0 - box[0]) * S)) if kind == 'hl' else (lambda y, z: (((1100 - y) / 4.0 - box[2]) * S, ((1500 - z + DZ_REAR) / 4.0 - box[0]) * S))
    for y, z in boundary_points(kind)[::2]: q = inv(y, z); d.rectangle([q[0] - 1, q[1] - 1, q[0] + 1, q[1] + 1], fill=(0, 255, 0))
    for L, col in [(L, (255, 0, 0)) for L in loops] + list(extra):
        Q = [inv(*onplate(kind, q)) for q in L]; d.line(Q + [Q[0]], fill=col, width=2)
    cr.save(out); return out
