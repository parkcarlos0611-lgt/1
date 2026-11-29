# The photographs' cameras, in the drawing set's frame (x from the nose back, +y = the car's LEFT, z up).
#   python3 tools/drawings/n33/cam.py check                       the marks' residuals, each photograph
#   python3 tools/drawings/n33/cam.py ray <shot> x|y|z <at> px,py [px,py ...]   a pixel's point on a plane of the car
#   python3 tools/drawings/n33/cam.py grid <shot> x0,y0,x1,y1 out.png [scale]   a crop of the photograph with a pixel grid
# The cameras were fitted in tools/ref/n33_v4_gate.ts in a frame whose +y is the car's RIGHT (it draws the mesh
# mirrored); here a point's y is negated on the way in and on the way out, nothing else. Parameters: eye (x, y, z),
# yaw, pitch, roll, log focal length in the photograph's pixels.
import sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
REF = 'docs/reference/bnr33/'
HUBZ = 326.0
def _wm(x, y, r, top=None, bottom=None, front=None, rear=None):
    return [(p, m) for p, m in (((x, y, HUBZ + r), top), ((x, y, HUBZ - r), bottom), ((x - r, y, HUBZ), front), ((x + r, y, HUBZ), rear)) if m]
BADGE, STN, STF = (95, 0, 641), (2100, 500, 1298), (2100, -500, 1298)
# marks: (the car's point in the GATE frame, the photograph's pixel)
SHOTS = {
    'museum': dict(file='photo_front34_silver_museum.jpg', w=1280, h=715, p=[-2501.3, -3095.2, 1265.8, 0.6519, 0.1388, 0.0372, 7.3506],
                   marks=_wm(950, -857, 232, (757, 413), (742, 588), (710, 505), (799, 490)) + _wm(950, -862, 326, None, (736, 613), (687, 512)) + _wm(3670, -862, 232, (1127, 330), (1118, 444), (1103, 395), (1146, 387))
                   + [(BADGE, (292, 372)), ((2100, -500, 1298), (873, 141)), ((2100, 500, 1298), (627, 137))]),
    'silver_r': dict(file='photo_front34_silver_r.jpg', w=2080, h=1386, p=[-5076.0, 5723.0, 701.5, -0.6806, 0.0084, -0.0053, 8.3878],
                     marks=_wm(950, 862, 326, (1040, 692), (1035, 1048), (1150, 850), (920, 870)) + _wm(3670, 867, 326, (270, 690), (275, 960), (322, 840), (215, 830)) + [(BADGE, (1731, 709)), (STN, (801, 356)), (STF, (1189, 368))]),
    'rear_blue': dict(file='photo_rear34_blue.jpg', w=900, h=600, p=[7169.6, 1722.1, 1165.0, -2.7038, 0.1357, 0.0043, 7.1870],
                      marks=_wm(3670, 862, 232, (703, 343), (700, 518), (728, 425), (685, 440)) + _wm(950, 857, 232, (857, 252), (853, 350))
                      + [((4583, 430, 815), (423, 275)), ((4565, 595, 815), (500, 280)), ((4583, -430, 815), (107, 253)), ((4565, -595, 815), (62, 248)), ((3262, 0, 1317), (495, 80)), ((4472, 558, 984), (481, 206)), ((4472, -558, 984), (75, 206))]),
    # set by hand on the centre line (docs/systems/117 §23): shapes and relative sizes only, no heights off the ground
    'red': dict(file='photo_front_straight_red.jpg', w=588, h=393, p=[-13600, 2, 450, 0, -0.0227, 0, 8.158], marks=[], fixed=True),
}
def basis(q):
    ex, ey, ez, yaw, pitch, roll, lf = q; f = math.exp(lf)
    fwd = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch)])
    r0 = np.cross(fwd, [0, 0, 1]); r0 /= np.linalg.norm(r0); u0 = np.cross(r0, fwd); cr, sr = math.cos(roll), math.sin(roll)
    return np.array([ex, ey, ez]), fwd, r0 * cr + u0 * sr, u0 * cr - r0 * sr, f
def project_gate(shot, p):
    s = SHOTS[shot]; e, fwd, right, up, f = basis(s['p']); d = np.array(p, float) - e; z = d @ fwd
    return (s['w'] / 2 + f * (d @ right) / z, s['h'] / 2 - f * (d @ up) / z)
def project(shot, p):
    """the car's point (drawing frame, +y left) -> the photograph's pixel"""
    return project_gate(shot, (p[0], -p[1], p[2]))
def ray(shot, px, py, axis, at):
    """the point of the plane axis = at (drawing frame) that the pixel shows"""
    s = SHOTS[shot]; e, fwd, right, up, f = basis(s['p']); d = fwd * f + right * (px - s['w'] / 2) - up * (py - s['h'] / 2)
    k = 'xyz'.index(axis); a = -at if k == 1 else at; t = (a - e[k]) / d[k]; h = e + d * t; return (float(h[0]), float(-h[1]), float(h[2]))
def eye(shot):
    e = SHOTS[shot]['p']; return (e[0], -e[1], e[2])
def residuals(shot):
    return [math.hypot(*(np.array(project_gate(shot, p)) - np.array(m))) for p, m in SHOTS[shot]['marks']]
def grid(shot, box, out, scale=2.0, step=None):
    s = SHOTS[shot] if shot in SHOTS else dict(file=shot); im = Image.open(REF + s['file']).convert('RGB'); x0, y0, x1, y1 = box
    c = im.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * scale), int((y1 - y0) * scale)), Image.LANCZOS); d = ImageDraw.Draw(c)
    step = step or max(10, int(round((x1 - x0) / 14 / 10)) * 10); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
    for x in range(int(math.ceil(x0 / step) * step), int(x1) + 1, step):
        d.line([((x - x0) * scale, 0), ((x - x0) * scale, c.size[1])], fill=(0, 255, 255), width=1); d.text(((x - x0) * scale + 2, 2), str(x), fill=(255, 255, 0), font=f)
    for y in range(int(math.ceil(y0 / step) * step), int(y1) + 1, step):
        d.line([(0, (y - y0) * scale), (c.size[0], (y - y0) * scale)], fill=(0, 255, 255), width=1); d.text((2, (y - y0) * scale + 1), str(y), fill=(255, 255, 0), font=f)
    c.save(out); print(out, c.size)
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'check':
        for k in SHOTS:
            r = residuals(k); print(k, 'eye (drawing frame)', eye(k), 'f px', round(math.exp(SHOTS[k]['p'][6])), 'marks', len(r), 'rms px', round(float(np.sqrt(np.mean(np.square(r)))), 1) if r else '-', 'max', round(max(r), 1) if r else '-')
    elif a[1] == 'ray':
        for q in a[5:]: px, py = [float(v) for v in q.split(',')]; print(q, [round(v) for v in ray(a[2], px, py, a[3], float(a[4]))])
    elif a[1] == 'grid': grid(a[2], [float(v) for v in a[3].split(',')], a[4], float(a[5]) if len(a) > 5 else 2.0, int(a[6]) if len(a) > 6 else None)
