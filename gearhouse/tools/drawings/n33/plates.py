"""Orthographic reference plates: scale, level and place four reference pictures in the car frame.

Car frame (mm): x from the nose back (front wheel centre 950, rear 3670), y from the centre line
(+y = the car's LEFT), z up from the ground. Landmark pixels were read by hand off zoomed crops.
Run: python3 tools/drawings/n33/plates.py  (writes docs/reference/bnr33/plates/)
"""
import json, math, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
REF = os.path.join(ROOT, 'docs/reference/bnr33')
OUT = os.path.join(REF, 'plates')
BG = (128, 128, 128)

WB, XF, XR, HUB = 2720, 950, 3670, 326


def plate(src, out_size, mm_per_px, a0, b0, da, db, fn):
    """Build a plate. Plate pixel (c, r) -> plate mm (a, b) = (a0 + c*da*s, b0 + r*db*s); fn(a, b) -> source px."""
    im = Image.open(os.path.join(REF, src)).convert('RGB')
    W, H = out_size
    # Affine fit: fn is affine in (a, b), so sample three points.
    def p(c, r):
        return fn(a0 + c * da * mm_per_px, b0 + r * db * mm_per_px)
    o = p(0, 0); cx = p(1, 0); ry = p(0, 1)
    coeffs = (cx[0] - o[0], ry[0] - o[0], o[0], cx[1] - o[1], ry[1] - o[1], o[1])
    return im.transform((W, H), Image.AFFINE, coeffs, resample=Image.BICUBIC, fillcolor=BG)


plates = {}

# ---- side: photo_side_straight_silver.webp, the car's LEFT side, nose to the left
wf, wr = (332.0, 667.0), (1105.5, 668.0)            # wheel centres (rim circles), px
k_side = WB / math.hypot(wr[0] - wf[0], wr[1] - wf[1])   # mm per source px, at the wheel plane
ang = math.atan2(wr[1] - wf[1], wr[0] - wf[0])       # camera roll
def side_src(x, z):
    # mm -> source px: rotate by the roll, about the front wheel centre
    dx, dz = (x - XF) / k_side, -(z - HUB) / k_side
    return (wf[0] + dx * math.cos(ang) - dz * math.sin(ang), wf[1] + dx * math.sin(ang) + dz * math.cos(ang))
S = 3.5
side = dict(x0=-150.0, z0=1600.0, w=int(5000 / S), h=int(1700 / S))
img = plate('photo_side_straight_silver.webp', (side['w'], side['h']), S, side['x0'], side['z0'], 1, -1, side_src)
img.save(os.path.join(OUT, 'side.png'))
u_axis = 720  # image centre column = camera axis
x_axis = XF + (u_axis - wf[0]) * k_side
nose_ph = XF + (85 - wf[0]) * k_side; tail_ph = XF + (1359 - wf[0]) * k_side
roof_ph = HUB + (wf[1] - 373) * k_side
cl = ((10 - x_axis) / (nose_ph - x_axis) + (4648 - x_axis) / (tail_ph - x_axis)) / 2
plates['side'] = dict(
    file='side.png', source='photo_side_straight_silver.webp', size_px=[side['w'], side['h']], mm_per_px=S,
    view='from the car\'s left (+y), nose to the left',
    px_to_mm='x = %.1f + col*%.1f ; z = %.1f - row*%.1f' % (side['x0'], S, side['z0'], S),
    source_scale_mm_per_px=round(k_side, 4), source_roll_deg=round(math.degrees(ang), 3),
    fit='scale: wheelbase 2720 between the two rim-circle centres; z: hub z 326; roll levelled on the wheel centres',
    checks=dict(roof_z=round(roof_ph), roof_spec=1360, nose_x=round(nose_ph), nose_bp=10, tail_x=round(tail_ph), tail_bp=4648),
    centreline_correction=dict(
        why='true at the wheel/side-surface plane; the nose and tail tips sit near the centre line, farther from the camera, and read short toward the camera axis',
        formula='x_true = %.0f + (x_plate - %.0f) * %.4f  (for silhouette points on the centre line only)' % (x_axis, x_axis, cl)),
    residual='side surface (wheels, arches, door, sill, glass): +-10 mm. Nose/tail silhouette: -70/-87 mm before the centre-line correction, +-15 mm after. Roof check 1360 vs spec 1360.',
    blender_plane_corners_mm=dict(tl=[side['x0'], -1300, side['z0']], tr=[side['x0'] + 5000, -1300, side['z0']],
                                  br=[side['x0'] + 5000, -1300, side['z0'] - 1700], bl=[side['x0'], -1300, side['z0'] - 1700]),
)

# ---- front: photo_front_straight_white_stock.jpg, image right = the car's LEFT (+y)
fogL, fogR = (185.0, 650.0), (1091.0, 648.0)        # round fog lamp centres (image left = car's right)
FOGY, FOGZ = 667, 359
k_f = 2 * FOGY / math.hypot(fogR[0] - fogL[0], fogR[1] - fogL[1])
ang_f = math.atan2(fogR[1] - fogL[1], fogR[0] - fogL[0])
fc = ((fogL[0] + fogR[0]) / 2, (fogL[1] + fogR[1]) / 2)
def front_src(y, z):
    dy, dz = y / k_f, -(z - FOGZ) / k_f
    return (fc[0] + dy * math.cos(ang_f) - dz * math.sin(ang_f), fc[1] + dy * math.sin(ang_f) + dz * math.cos(ang_f))
SF = 1.5
front = dict(y0=-1000.0, z0=1450.0, w=int(2000 / SF), h=int(1500 / SF))
front_src_z = lambda v: FOGZ + (fc[1] - v) * k_f
img = plate('photo_front_straight_white_stock.jpg', (front['w'], front['h']), SF, front['y0'], front['z0'], 1, -1, front_src)
img.save(os.path.join(OUT, 'front.png'))
plates['front'] = dict(
    file='front.png', source='photo_front_straight_white_stock.jpg', size_px=[front['w'], front['h']], mm_per_px=SF,
    view='from in front; image right = the car\'s left (+y); not mirrored',
    px_to_mm='y = %.1f + col*%.1f ; z = %.1f - row*%.1f' % (front['y0'], SF, front['z0'], SF),
    source_scale_mm_per_px=round(k_f, 4), source_roll_deg=round(math.degrees(ang_f), 3),
    fit='bumper-face plane (x ~ 10-450): fog lamp centres y +-667, z 359',
    checks=dict(plate_w=round((750 - 528) * k_f), plate_w_spec=330, plate_z=round(front_src_z(611.5)), plate_z_spec=417,
                lamp_band_z=[round(front_src_z(492)), round(front_src_z(415))], lamp_band_spec=[590, 700],
                roof_z=round(front_src_z(72)), roof_spec=1360),
    residual='bumper, grille and lamp face: +-5 mm. Strong perspective (close camera): the bonnet rear, screen and roof read small and low (roof 1209 vs 1360, ~11% small at the roof). Use this plate for the face only; take heights behind x ~ 500 from the side plate. Ground row is below the photograph (z < ~20 blank).',
    blender_plane_corners_mm=dict(tl=[5000, front['y0'], front['z0']], tr=[5000, front['y0'] + 2000, front['z0']],
                                  br=[5000, front['y0'] + 2000, front['z0'] - 1500], bl=[5000, front['y0'], front['z0'] - 1500]),
)

# ---- rear: photo_rear_straight_white.jpg, image left = the car's LEFT (+y) (exhaust tips there)
lamps = [(113.5, 159.0, 600), (157.5, 159.0, 432), (391.0, 159.0, -432), (435.0, 159.0, -600)]  # (u, v, y)
uc = sum(l[0] for l in lamps) / 4
k_r = (2 * 600 + 2 * 432) / ((lamps[3][0] - lamps[0][0]) + (lamps[2][0] - lamps[1][0]))
TPZ = 817; vc = 159.0
def rear_src(y, z):
    return (uc - y / k_r, vc - (z - TPZ) / k_r)
rear_src_z = lambda v: TPZ + (vc - v) * k_r
SR = 3.5
rear = dict(y0=1000.0, z0=1450.0, w=int(2000 / SR), h=int(1500 / SR))
img = plate('photo_rear_straight_white.jpg', (rear['w'], rear['h']), SR, rear['y0'], rear['z0'], -1, -1, rear_src)
img.save(os.path.join(OUT, 'rear.png'))
plates['rear'] = dict(
    file='rear.png', source='photo_rear_straight_white.jpg', size_px=[rear['w'], rear['h']], mm_per_px=SR,
    view='from behind; image left = the car\'s left (+y); not mirrored',
    px_to_mm='y = %.1f - col*%.1f ; z = %.1f - row*%.1f' % (rear['y0'], SR, rear['z0'], SR),
    source_scale_mm_per_px=round(k_r, 4), source_roll_deg=0.0,
    fit='tail-panel plane: four tail lamp centres y +-432 / +-600, z 817 (tilt under 1 px, not corrected)',
    checks=dict(lamp_pitch=round((lamps[1][0] - lamps[0][0] + lamps[3][0] - lamps[2][0]) / 2 * k_r), lamp_pitch_spec=168,
                plate_z=[round(rear_src_z(281)), round(rear_src_z(236))], plate_z_spec=[355, 540],
                wing_top_z=round(rear_src_z(73)), wing_top_spec=1154, roof_z=round(rear_src_z(55)), roof_spec=1360),
    residual='tail panel and bumper: +-15 mm (low-resolution source, 3.7 mm per source px). Perspective: the wing reads ~20 mm low, the roof ~160 mm low (far plane). Ground row is below the photograph.',
    blender_plane_corners_mm=dict(tl=[-300, rear['y0'], rear['z0']], tr=[-300, rear['y0'] - 2000, rear['z0']],
                                  br=[-300, rear['y0'] - 2000, rear['z0'] - 1500], bl=[-300, rear['y0'], rear['z0'] - 1500]),
)

# ---- plan: bp_line_4view_hires.png plan view; top of the drawing = the car's RIGHT (fuel lid side)
refs = json.load(open(os.path.join(ROOT, 'docs/drawings/n33/refs.json')))
pv = refs['blueprint']['views']['plan']
ka, kb = pv['ka'], abs(pv['kb'])
def plan_src(x, y):
    return (pv['o'][0] + x / ka, pv['o'][1] + y / kb)
SP = 5.0
plan = dict(x0=-150.0, y0=-1000.0, w=int(5000 / SP), h=int(2000 / SP))
img = plate('bp_line_4view_hires.png', (plan['w'], plan['h']), SP, plan['x0'], plan['y0'], 1, 1, plan_src)
img.save(os.path.join(OUT, 'plan.png'))
plates['plan'] = dict(
    file='plan.png', source='bp_line_4view_hires.png (plan view)', size_px=[plan['w'], plan['h']], mm_per_px=SP,
    view='from above, nose to the left; top = the car\'s right (-y), bottom = the car\'s left (+y)',
    px_to_mm='x = %.1f + col*%.1f ; y = %.1f + row*%.1f' % (plan['x0'], SP, plan['y0'], SP),
    source_scale_mm_per_px=[round(ka, 4), round(kb, 4)],
    fit='refs.json blueprint plan: x on the side view scale (nose 10, tail 4644); y on width 1780 over the widest arch (the drawing is 4.7% wide, corrected here)',
    residual='+-6 mm (one drawing px); line drawing, symmetric except the fuel lid (top = right). Length 4638 vs spec 4675 (C1, not distributed).',
    blender_plane_corners_mm=dict(tl=[plan['x0'], plan['y0'], -50], tr=[plan['x0'] + 5000, plan['y0'], -50],
                                  br=[plan['x0'] + 5000, plan['y0'] + 2000, -50], bl=[plan['x0'], plan['y0'] + 2000, -50]),
)

meta = dict(
    frame='mm; x from the nose back (front wheel centre 950, rear 3670), y from the centre line (+y = the car\'s LEFT), z up from the ground',
    blender='the car frame is left-handed; in Blender use X = x, Y = -y, Z = z (metres = mm/1000). Corners are image top-left/top-right/bottom-right/bottom-left in the car frame; each plane sits behind the car as seen from its view.',
    handedness='side photo shows the car\'s left; front photo image right = car\'s left; rear photo image left = car\'s left (exhaust tips); plan top = car\'s right (fuel lid). No plate is mirrored.',
    plates=plates,
)
json.dump(meta, open(os.path.join(OUT, 'plates.json'), 'w'), indent=1, ensure_ascii=False)

# ---- check picture
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
except OSError:
    font = ImageFont.load_default()
RED, CYAN, YEL, GRN = (230, 30, 30), (0, 190, 255), (255, 220, 0), (40, 220, 80)

def grid(im, a0, b0, s, da, db, ticks=True):
    d = ImageDraw.Draw(im, 'RGBA'); W, H = im.size
    to_c = lambda a: (a - a0) / (da * s); to_r = lambda b: (b - b0) / (db * s)
    for v in range(-3000, 6001, 100):
        c = to_c(v); col = (255, 255, 255, 110) if v % 500 else (255, 255, 255, 200)
        if 0 <= c < W: d.line([(c, 0), (c, H)], fill=col)
        r = to_r(v)
        if 0 <= r < H: d.line([(0, r), (W, r)], fill=col)
        if ticks and v % 500 == 0:
            if 0 <= c < W: d.text((c + 2, 2), str(v), fill=(255, 255, 255), font=font)
            if 0 <= r < H: d.text((2, r + 2), str(v), fill=(255, 255, 255), font=font)
    return d, to_c, to_r

def side_check():
    im = Image.open(os.path.join(OUT, 'side.png')).convert('RGB')
    d, C, R = grid(im, side['x0'], side['z0'], S, 1, -1)
    for xw in (XF, XR):
        r = HUB / S; d.ellipse([C(xw) - r, R(HUB) - r, C(xw) + r, R(HUB) + r], outline=RED, width=2)
        d.line([(C(xw) - 8, R(HUB)), (C(xw) + 8, R(HUB))], fill=RED, width=2); d.line([(C(xw), R(HUB) - 8), (C(xw), R(HUB) + 8)], fill=RED, width=2)
    d.rectangle([C(10), R(1360), C(4648), R(0)], outline=YEL, width=2)
    d.line([(C(4685), R(1360)), (C(4685), R(0))], fill=GRN, width=1)
    d.text((C(10) + 4, R(1360) - 18), 'box x 10..4648 (BP) z 0..1360 | green: spec end 4685', fill=YEL, font=font)
    for xa, za, ra in ((952, 290, 398), (3678, 322, 368)):
        d.arc([C(xa) - ra / S, R(za) - ra / S, C(xa) + ra / S, R(za) + ra / S], 180, 360, fill=CYAN, width=2)
    return im

def gridfix(im, meta_, s, sign):
    # redraw the grid with the right direction for front (sign +1) and rear (sign -1)
    d = ImageDraw.Draw(im, 'RGBA'); W, H = im.size
    for v in range(-1000, 1501, 100):
        c = (v - meta_['y0']) / (sign * s); r = (meta_['z0'] - v) / s
        col = (255, 255, 255, 110) if v % 500 else (255, 255, 255, 200)
        if 0 <= c < W: d.line([(c, 0), (c, H)], fill=col)
        if 0 <= r < H and v >= 0: d.line([(0, r), (W, r)], fill=col)
        if v % 500 == 0:
            if 0 <= c < W: d.text((c + 2, 2), str(v), fill=(255, 255, 255), font=font)
            if 0 <= r < H and v >= 0: d.text((2, r + 2), str(v), fill=(255, 255, 255), font=font)

sc = side_check()
fr = Image.open(os.path.join(OUT, 'front.png')).convert('RGB'); gridfix(fr, front, SF, 1)
re_ = Image.open(os.path.join(OUT, 'rear.png')).convert('RGB'); gridfix(re_, rear, SR, -1)
def marks(im, meta_, s, sign, track, extra):
    d = ImageDraw.Draw(im); C = lambda y: (y - meta_['y0']) / (sign * s); R = lambda z: (meta_['z0'] - z) / s
    d.rectangle([min(C(-890), C(890)), R(1360), max(C(-890), C(890)), R(0)], outline=YEL, width=2)
    for yw in (-track / 2, track / 2):
        d.line([(C(yw), R(0)), (C(yw), R(2 * HUB))], fill=RED, width=2); d.line([(C(yw) - 10, R(HUB)), (C(yw) + 10, R(HUB))], fill=RED, width=2)
    d.line([(C(0), R(0)), (C(0), R(1400))], fill=GRN)
    for (y, z, rr) in extra:
        d.ellipse([C(y) - rr / s, R(z) - rr / s, C(y) + rr / s, R(z) + rr / s], outline=CYAN, width=2)
    d.text((C(sign * 300) - 40, R(1420)), '+y LEFT ' + ('->' if sign > 0 else '<-'), fill=YEL, font=font)
    return im
marks(fr, front, SF, 1, 1480, [(667, 359, 40), (-667, 359, 40)])
marks(re_, rear, SR, -1, 1490, [(y, 817, 70) for y in (432, 600, -432, -600)])
pl = Image.open(os.path.join(OUT, 'plan.png')).convert('RGB')
d, C, R = grid(pl, plan['x0'], plan['y0'], SP, 1, 1)
d.rectangle([C(10), R(-890), C(4648), R(890)], outline=YEL, width=2)
for xw, tr in ((XF, 1480), (XR, 1490)):
    for yw in (-tr / 2, tr / 2):
        d.line([(C(xw) - 8, R(yw)), (C(xw) + 8, R(yw))], fill=RED, width=2); d.line([(C(xw), R(yw) - 8), (C(xw), R(yw) + 8)], fill=RED, width=2)
d.text((C(10) + 4, R(-890) + 4), 'top = car RIGHT (-y)', fill=YEL, font=font)
d.text((C(10) + 4, R(890) - 18), 'bottom = car LEFT (+y)', fill=YEL, font=font)

# front plate is large (1.5 mm/px): show it at the rear plate's scale
fr_s = fr.resize((int(fr.width * SF / SR), int(fr.height * SF / SR)), Image.LANCZOS)
pad = 10
Wt = max(sc.width, pl.width) + pad * 2
row2 = fr_s.width + re_.width + pad
Wt = max(Wt, row2 + 2 * pad)
Ht = sc.height + pl.height * 1 + max(fr_s.height, re_.height) + pad * 4 + 60
sheet = Image.new('RGB', (Wt, Ht), (30, 30, 30)); dd = ImageDraw.Draw(sheet)
dd.text((pad, 5), 'reference plates in the car frame (mm). grid 100 / 500 mm. red: wheel centres & tyres, yellow: overall box (z 0..1360, y +-890), cyan: arches / fog / tail lamps', fill=(255, 255, 255), font=font)
y = 25
sheet.paste(sc, (pad, y)); y += sc.height + pad
sheet.paste(pl, (pad, y)); y += pl.height + pad
sheet.paste(fr_s, (pad, y)); sheet.paste(re_, (pad + fr_s.width + pad, y))
dd.text((pad, y + fr_s.height + 4), 'front (shown at 3.5 mm/px; plate is 1.5)', fill=(255, 255, 255), font=font)
dd.text((pad * 2 + fr_s.width, y + re_.height + 4), 'rear 3.5 mm/px', fill=(255, 255, 255), font=font)
sheet.save(os.path.join(OUT, 'check.png'))
print(json.dumps({k: (v.get('checks'), v['source_scale_mm_per_px']) for k, v in plates.items()}, indent=0))
print('centreline factor', cl, 'axis x', x_axis)
