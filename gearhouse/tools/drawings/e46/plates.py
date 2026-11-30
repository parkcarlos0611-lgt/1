"""Orthographic reference plates for the DTM S3 car (base coupe): scale, level and place four pictures in the car frame.

Car frame (mm): x from the nose back (front wheel centre 754, rear 3485), y from the centre line
(+y = the car's LEFT), z up from the ground. Landmark pixels were read by hand off zoomed crops,
blueprint extents by a dark-pixel scan. Same approach and schema as tools/drawings/n33/plates.py.
Run: python3 tools/drawings/e46/plates.py  (writes docs/reference/e46/plates/)
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
REF = os.path.join(ROOT, 'docs/reference/e46')
OUT = os.path.join(REF, 'plates')
BG = (128, 128, 128)

# Published / dimension-sheet values (bp_dims_4view.jpg): length 4492, wheelbase 2731, width 1780, tracks
# 1508 / 1525. Corrected from docs/reference/e46/measured.json (numbers measured on a 1:1 reference model):
# height 1379 (published 1372; the line blueprint alone gives 1378 on its width scale), front wheel centre
# 754 from the nose (line blueprint 776, dimension sheet 750 +-17), width over the mirrors 1888 (sheet 1924).
L, WB, WID, HGT, TRF, TRR = 4492, 2731, 1780, 1379, 1508, 1525
XF_MEAS, WID_MIRRORS = 754, 1888
BP = 'bp_line_4view_coupe.gif'
bp = np.array(Image.open(os.path.join(REF, BP)).convert('L')) < 128

# blueprint side view: wheel badge centres (177, 244) and (798, 244); extents by scan
bp_side_x = (0, 1024); bp_wf, bp_wr = 177.0, 798.0
k_bps = WB / (bp_wr - bp_wf)
XF_BP = round((bp_wf - bp_side_x[0]) / (bp_side_x[1] - bp_side_x[0]) * L)   # 776 on the line blueprint
XF = XF_MEAS
XR = XF + WB


def plate(src, out_size, mm_per_px, a0, b0, da, db, fn):
    """Plate pixel (c, r) -> plate mm (a, b) = (a0 + c*da*s, b0 + r*db*s); fn(a, b) -> source px (affine)."""
    im = Image.open(os.path.join(REF, src)).convert('RGB')
    W, H = out_size
    def p(c, r):
        return fn(a0 + c * da * mm_per_px, b0 + r * db * mm_per_px)
    o = p(0, 0); cx = p(1, 0); ry = p(0, 1)
    coeffs = (cx[0] - o[0], ry[0] - o[0], o[0], cx[1] - o[1], ry[1] - o[1], o[1])
    return im.transform((W, H), Image.AFFINE, coeffs, resample=Image.BICUBIC, fillcolor=BG)


plates = {}

# ---- side: photo_side_base_yellow.jpg, the car's LEFT side, nose to the left (19" cross-spoke wheels)
wf, wr = (392.0, 478.0), (1018.0, 473.0)          # wheel badge = rim-circle centres, px
GROUND = 548.0                                      # tyre contact row, both wheels
k_side = WB / (wr[0] - wf[0])                      # mm per source px at the wheel plane
def side_src(x, z):
    return (wf[0] + (x - XF) / k_side, GROUND - z / k_side)
S = 4.0
side = dict(x0=-200.0, z0=1600.0, w=int(5000 / S), h=int(1700 / S))
plate('photo_side_base_yellow.jpg', (side['w'], side['h']), S, side['x0'], side['z0'], 1, -1, side_src).save(os.path.join(OUT, 'side.png'))
X = lambda u: XF + (u - wf[0]) * k_side; Z = lambda v: (GROUND - v) * k_side
u_axis = 750
x_axis = X(u_axis); nose_ph, tail_ph = X(277), X(1271)
cl = ((0 - x_axis) / (nose_ph - x_axis) + (L - x_axis) / (tail_ph - x_axis)) / 2
plates['side'] = dict(
    file='side.png', source='photo_side_base_yellow.jpg', size_px=[side['w'], side['h']], mm_per_px=S,
    view='from the car\'s left (+y), nose to the left',
    px_to_mm='x = %.1f + col*%.1f ; z = %.1f - row*%.1f' % (side['x0'], S, side['z0'], S),
    source_scale_mm_per_px=round(k_side, 4), source_roll_deg=0.0,
    fit='scale: wheelbase 2731 between the two wheel-badge centres; z: ground = tyre contact row 548 (both tyres); no roll correction (contacts level; hub centres differ 5 px = 22 mm, rear higher: rake or reading error)',
    checks=dict(roof_z=round(Z(240)), roof_spec=HGT, hub_z=[round(Z(wf[1])), round(Z(wr[1]))], hub_spec='~330 (225/40R19, 255/35R19 unloaded)',
                rim_dia=round((448.75 - 333.75) * k_side), rim_dia_spec='19 in = 483 + lip',
                nose_x=round(nose_ph), nose_spec=0, tail_x=round(tail_ph), tail_spec=L),
    end_offset=dict(
        why='the nose and tail tips are on the centre line, ~0.9 m behind the wheel plane. The camera sits a little behind the car\'s middle (the tail lamp\'s rear face and the exhaust tip show; the front rim reads 4%% narrow), so both tips shift rearward on the plate, on top of the usual perspective pull toward the camera axis (x %d, centre-line factor %.3f).' % (x_axis, cl),
        observed=dict(front_overhang=round(XF - nose_ph), rear_overhang=round(tail_ph - XR)),
        drawings=dict(front_overhang_blueprint=XF_BP, front_overhang_measured=XF, front_overhang_dim_sheet='750 +-17', rear_overhang_blueprint=L - XF_BP - WB, rear_overhang_measured=986, rear_overhang_dim_sheet='1000 +-17'),
        use='do NOT take the overhangs or the nose/tail profile x from this plate; take them from measured.json (front wheel centre 754 from the nose) and the plan plate. The side surface between the arches is good.'),
    blender_plane_corners_mm=dict(tl=[side['x0'], -1300, side['z0']], tr=[side['x0'] + 5000, -1300, side['z0']],
                                  br=[side['x0'] + 5000, -1300, side['z0'] - 1700], bl=[side['x0'], -1300, side['z0'] - 1700]),
)

# ---- front: photo_front_base_yellow.webp (press photo), image right = the car's LEFT (+y). NOT straight-on.
plate_l, plate_r, plate_t, plate_b = 422.0, 610.0, 325.0, 365.0    # EU number plate 520 x 110
k_f = 520 / (plate_r - plate_l)
uc, vg = (plate_l + plate_r) / 2, 495.0                            # plate centre column = centre line; ground = mean front tyre contact
def front_src(y, z):
    return (uc + y / k_f, vg - z / k_f)
SF = 2.5
front = dict(y0=-1100.0, z0=1500.0, w=int(2200 / SF), h=int(1600 / SF))
plate('photo_front_base_yellow.webp', (front['w'], front['h']), SF, front['y0'], front['z0'], 1, -1, front_src).save(os.path.join(OUT, 'front.png'))
fy = lambda u: (u - uc) * k_f; fz = lambda v: (vg - v) * k_f
plates['front'] = dict(
    file='front.png', source='photo_front_base_yellow.webp', size_px=[front['w'], front['h']], mm_per_px=SF,
    view='from in front, camera ~10-15 deg toward the car\'s right and slightly low; image right = the car\'s left (+y); not mirrored',
    px_to_mm='y = %.1f + col*%.1f ; z = %.1f - row*%.1f' % (front['y0'], SF, front['z0'], SF),
    source_scale_mm_per_px=round(k_f, 4), source_roll_deg=0.0,
    fit='bumper-face plane: EU number plate width 520 (plate centre = centre line); z: ground = mean front tyre contact row 495',
    checks=dict(plate_h=round((plate_b - plate_t) * k_f), plate_h_spec=110, plate_centre_z=round(fz((plate_t + plate_b) / 2)),
                fog_y=[round(fy(271)), round(fy(727))], fog_y_note='should be symmetric; -678/+584 shows the yaw',
                roof_z=round(fz(55)), roof_spec=HGT),
    residual='NOT an orthographic view: the camera sits ~10-15 deg to the car\'s right, so the car\'s right half reads ~8% wide and the left half ~8% narrow (fog lamps -678/+584 for a symmetric pair), and the right flank shows. Ground is taken at the tyres, ~0.8 m behind the bumper, so bumper heights read ~3% low. Use only for the face (grille, lamp, intake shapes, centre-line heights) at +-25 mm; widths from the plan and rear plates.',
    blender_plane_corners_mm=dict(tl=[5000, front['y0'], front['z0']], tr=[5000, front['y0'] + 2200, front['z0']],
                                  br=[5000, front['y0'] + 2200, front['z0'] - 1600], bl=[5000, front['y0'], front['z0'] - 1600]),
)

# ---- rear: line blueprint rear view (no straight rear photo exists). Image left = the car's LEFT (+y).
def ext(rows, x0, x1):
    xs = np.nonzero(bp[rows[0]:rows[1], x0:x1].any(axis=0))[0]; return xs.min() + x0, xs.max() + x0
rl, rr = ext((550, 691), 1040, 1495)                 # body width below the mirrors: 1066..1470
r_top, r_gnd = 394, 709                              # roof line, tyre bottoms
k_ry = WID / (rr - rl); k_rz = HGT / (r_gnd - r_top); ruc = (rl + rr) / 2
def rear_src(y, z):
    return (ruc - y / k_ry, r_gnd - z / k_rz)
row = bp[700, 1040:1495]; xs = np.nonzero(row)[0] + 1040
# tyre centres at row 700: outer edges of the two dark runs
tl_, tr_ = [xs[xs < ruc].min(), xs[xs < ruc].max()], [xs[xs > ruc].min(), xs[xs > ruc].max()]
track_r = ((tr_[0] + tr_[1]) / 2 - (tl_[0] + tl_[1]) / 2) * k_ry
SR = 4.0
rear = dict(y0=1100.0, z0=1500.0, w=int(2200 / SR), h=int(1600 / SR))
plate(BP, (rear['w'], rear['h']), SR, rear['y0'], rear['z0'], -1, -1, rear_src).save(os.path.join(OUT, 'rear.png'))
plates['rear'] = dict(
    file='rear.png', source=BP + ' (rear view; no straight-on rear photo exists)', size_px=[rear['w'], rear['h']], mm_per_px=SR,
    view='from behind; image left = the car\'s left (+y); not mirrored (the drawing is symmetric)',
    px_to_mm='y = %.1f - col*%.1f ; z = %.1f - row*%.1f' % (rear['y0'], SR, rear['z0'], SR),
    source_scale_mm_per_px=[round(k_ry, 4), round(k_rz, 4)], source_roll_deg=0.0,
    fit='y: body width 1780 below the mirrors (cols %d..%d); z: tyre bottoms row 709 = 0, roof row 394 = %d (measured; per-axis: the drawing is %.1f%% taller than wide vs the specs)' % (rl, rr, HGT, (k_ry / k_rz - 1) * 100),
    checks=dict(track=round(track_r), track_spec=TRR, track_note='tyre centres from the edges of the tyre runs at row 700: drawn track reads 2% narrow (tyres drawn 260 wide, inner edge partly behind the bumper line)', height_on_width_scale=round((r_gnd - r_top) * k_ry), height_spec=HGT),
    residual='+-9 mm (one drawing px = 4.4 mm, line width ~2 px). Line drawing: shapes are artist-traced, lamp and diffuser details +-20 mm; confirm against the rear 3/4 photos. Height scale set to the measured roof %d (the drawing alone gives %d on the width scale).' % (HGT, round((r_gnd - r_top) * k_ry)),
    blender_plane_corners_mm=dict(tl=[-300, rear['y0'], rear['z0']], tr=[-300, rear['y0'] - 2200, rear['z0']],
                                  br=[-300, rear['y0'] - 2200, rear['z0'] - 1600], bl=[-300, rear['y0'], rear['z0'] - 1600]),
)

# ---- plan: line blueprint plan view, nose to the left; top = the car's RIGHT (-y)
pl_rows = (330, 762)
px0, px1 = 3, 1025                                   # nose and tail (dark-pixel scan)
cols_w = []
for c in list(range(px0 + 5, 355)) + list(range(430, px1 - 5)):    # skip the mirror columns
    ys = np.nonzero(bp[pl_rows[0]:pl_rows[1], c])[0]
    cols_w.append((ys.max() - ys.min(), c, ys.min() + pl_rows[0], ys.max() + pl_rows[0]))
wmax = max(cols_w)
k_px = L / (px1 - px0); k_py = WID / wmax[0]; pyc = (wmax[2] + wmax[3]) / 2
def plan_src(x, y):
    return (px0 + x / k_px, pyc + y / k_py)
SP = 5.0
plan = dict(x0=-200.0, y0=-1100.0, w=int(5000 / SP), h=int(2200 / SP))
plate(BP, (plan['w'], plan['h']), SP, plan['x0'], plan['y0'], 1, 1, plan_src).save(os.path.join(OUT, 'plan.png'))
plates['plan'] = dict(
    file='plan.png', source=BP + ' (plan view)', size_px=[plan['w'], plan['h']], mm_per_px=SP,
    view='from above, nose to the left; top = the car\'s right (-y), bottom = the car\'s left (+y)',
    px_to_mm='x = %.1f + col*%.1f ; y = %.1f + row*%.1f' % (plan['x0'], SP, plan['y0'], SP),
    source_scale_mm_per_px=[round(k_px, 4), round(k_py, 4)],
    fit='x: length 4492 over the scanned nose/tail cols %d..%d; y: width 1780 over the widest body column (col %d, %d px, mirrors excluded)' % (px0, px1, wmax[1], wmax[0]),
    checks=dict(x_scale_vs_side_view=[round(k_px, 3), round(k_bps, 3)], xy_aspect_pct=round((k_px / k_py - 1) * 100, 2)),
    residual='+-9 mm (one drawing px ~4.4 mm). Symmetric line drawing; fuel lid not drawn, so handedness follows from the view geometry only. Wheel positions are not drawn in plan: take x from the side plate.',
    blender_plane_corners_mm=dict(tl=[plan['x0'], plan['y0'], -50], tr=[plan['x0'] + 5000, plan['y0'], -50],
                                  br=[plan['x0'] + 5000, plan['y0'] + 2200, -50], bl=[plan['x0'], plan['y0'] + 2200, -50]),
)

bp_side_h = round((329 - 4) * k_bps)
meta = dict(
    frame='mm; x from the nose back (front wheel centre %d, rear %d), y from the centre line (+y = the car\'s LEFT), z up from the ground' % (XF, XR),
    blender='the car frame is left-handed; in Blender use X = x, Y = -y, Z = z (metres = mm/1000). Corners are image top-left/top-right/bottom-right/bottom-left in the car frame; each plane sits behind the car as seen from its view.',
    handedness='side photo shows the car\'s left; front photo image right = car\'s left; rear (blueprint) image left = car\'s left; plan top = car\'s right. No plate is mirrored. The blueprint views are symmetric, so their handedness comes from the view geometry, not a feature.',
    dims=dict(length=L, wheelbase=WB, width=WID, width_mirrors=WID_MIRRORS, height=HGT, track_front=TRF, track_rear=TRR,
              front_overhang=XF, rear_overhang=L - XR,
              uncertain='length: published 4492 kept (the blueprint agrees); the 1:1 reference model measures 4470 bumper to bumper, the 22 mm all at the rear (its rear overhang 986 vs 1007 here; dimension sheet 1000 +-17). Height 1379 and front wheel centre 754 are measured (measured.json); published height 1372 is likely a loaded figure. Blueprint side view is %d tall on its wheelbase scale (+%d mm vs %d) -> side shape comes from the photo, not the blueprint' % (bp_side_h, bp_side_h - HGT, HGT)),
    plates=plates,
)
json.dump(meta, open(os.path.join(OUT, 'plates.json'), 'w'), indent=1, ensure_ascii=False)

# ---- check picture
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
except OSError:
    font = ImageFont.load_default()
RED, CYAN, YEL, GRN = (230, 30, 30), (0, 190, 255), (255, 220, 0), (40, 220, 80)

def grid(im, a0, b0, s, da, db):
    d = ImageDraw.Draw(im, 'RGBA'); W, H = im.size
    to_c = lambda a: (a - a0) / (da * s); to_r = lambda b: (b - b0) / (db * s)
    for v in range(-3000, 6001, 100):
        c = to_c(v); col = (255, 255, 255, 110) if v % 500 else (255, 255, 255, 200)
        if 0 <= c < W: d.line([(c, 0), (c, H)], fill=col)
        r = to_r(v)
        if 0 <= r < H: d.line([(0, r), (W, r)], fill=col)
        if v % 500 == 0:
            if 0 <= c < W: d.text((c + 2, 2), str(v), fill=(255, 255, 255), font=font)
            if 0 <= r < H: d.text((2, r + 2), str(v), fill=(255, 255, 255), font=font)
    return d, to_c, to_r

sc = Image.open(os.path.join(OUT, 'side.png')).convert('RGB')
d, C, R = grid(sc, side['x0'], side['z0'], S, 1, -1)
for xw in (XF, XR):
    r = 330 / S; d.ellipse([C(xw) - r, R(330) - r, C(xw) + r, R(330) + r], outline=RED, width=2)
    d.line([(C(xw) - 8, R(330)), (C(xw) + 8, R(330))], fill=RED, width=2); d.line([(C(xw), R(330) - 8), (C(xw), R(330) + 8)], fill=RED, width=2)
d.rectangle([C(0), R(HGT), C(L), R(0)], outline=YEL, width=2)
d.text((C(0) + 4, R(HGT) - 18), 'box x 0..%d z 0..%d | red: tyre r 330 at the wheel centres x %d / %d' % (L, HGT, XF, XR), fill=YEL, font=font)

def yz(im, meta_, s, sign, track):
    d, _, _ = grid(im, 0, meta_['z0'], s, 1, -1)   # rows only are right here; columns redrawn below
    W = im.size[0]
    C = lambda y: (y - meta_['y0']) / (sign * s); R = lambda z: (meta_['z0'] - z) / s
    d.rectangle([min(C(-890), C(890)), R(HGT), max(C(-890), C(890)), R(0)], outline=YEL, width=2)
    for yw in (-track / 2, track / 2):
        d.line([(C(yw), R(0)), (C(yw), R(660))], fill=RED, width=2)
    d.line([(C(0), R(0)), (C(0), R(1450))], fill=GRN)
    d.text((C(sign * 300) - 40, R(1440)), '+y LEFT ' + ('->' if sign > 0 else '<-'), fill=YEL, font=font)
    return im
def clean_cols(im):
    return im
fr = Image.open(os.path.join(OUT, 'front.png')).convert('RGB')
re_ = Image.open(os.path.join(OUT, 'rear.png')).convert('RGB')
for im_, m_, s_, sg, tr in ((fr, front, SF, 1, TRF), (re_, rear, SR, -1, TRR)):
    dd = ImageDraw.Draw(im_, 'RGBA'); W, H = im_.size
    for v in range(-1100, 1501, 100):
        c = (v - m_['y0']) / (sg * s_); r = (m_['z0'] - v) / s_
        col = (255, 255, 255, 110) if v % 500 else (255, 255, 255, 200)
        if 0 <= c < W: dd.line([(c, 0), (c, H)], fill=col)
        if 0 <= r < H and v >= 0: dd.line([(0, r), (W, r)], fill=col)
    C = lambda y, m_=m_, s_=s_, sg=sg: (y - m_['y0']) / (sg * s_); R = lambda z, m_=m_, s_=s_: (m_['z0'] - z) / s_
    dd.rectangle([min(C(-890), C(890)), R(HGT), max(C(-890), C(890)), R(0)], outline=YEL, width=2)
    for yw in (-tr / 2, tr / 2):
        dd.line([(C(yw), R(0)), (C(yw), R(660))], fill=RED, width=2)
    dd.line([(C(0), R(0)), (C(0), R(1450))], fill=GRN)
    dd.text((C(sg * 300) - 40, R(1440)), '+y LEFT ' + ('->' if sg > 0 else '<-'), fill=YEL, font=font)
pl = Image.open(os.path.join(OUT, 'plan.png')).convert('RGB')
d, C, R = grid(pl, plan['x0'], plan['y0'], SP, 1, 1)
d.rectangle([C(0), R(-890), C(L), R(890)], outline=YEL, width=2)
for xw, tr in ((XF, TRF), (XR, TRR)):
    for yw in (-tr / 2, tr / 2):
        d.line([(C(xw) - 8, R(yw)), (C(xw) + 8, R(yw))], fill=RED, width=2); d.line([(C(xw), R(yw) - 8), (C(xw), R(yw) + 8)], fill=RED, width=2)
d.text((C(0) + 4, R(-890) + 4), 'top = car RIGHT (-y)', fill=YEL, font=font)
d.text((C(0) + 4, R(890) - 18), 'bottom = car LEFT (+y)', fill=YEL, font=font)

fr_s = fr.resize((int(fr.width * SF / SR), int(fr.height * SF / SR)), Image.LANCZOS)
pad = 10
Wt = max(sc.width, pl.width, fr_s.width + re_.width + pad) + 2 * pad
Ht = sc.height + pl.height + max(fr_s.height, re_.height) + pad * 4 + 60
sheet = Image.new('RGB', (Wt, Ht), (30, 30, 30)); dd = ImageDraw.Draw(sheet)
dd.text((pad, 5), 'reference plates in the car frame (mm). grid 100 / 500. red: wheel centres / tracks 1508-1525, yellow: spec box (L 4492, z 0..%d, y +-890)' % HGT, fill=(255, 255, 255), font=font)
y = 25
sheet.paste(sc, (pad, y)); y += sc.height + pad
sheet.paste(pl, (pad, y)); y += pl.height + pad
sheet.paste(fr_s, (pad, y)); sheet.paste(re_, (pad + fr_s.width + pad, y))
dd.text((pad, y + fr_s.height + 4), 'front photo (NOT straight-on, ~10-15 deg yaw) shown at 4 mm/px', fill=(255, 255, 255), font=font)
dd.text((pad * 2 + fr_s.width, y + re_.height + 4), 'rear = blueprint, 4 mm/px', fill=(255, 255, 255), font=font)
sheet.save(os.path.join(OUT, 'check.png'))
print(json.dumps({k: (v.get('checks'), v['source_scale_mm_per_px']) for k, v in plates.items()}, indent=0))
print('XF', XF, 'XR', XR, 'centreline factor', round(cl, 4), 'axis x', round(x_axis), 'bp side h', bp_side_h, 'rear cols', rl, rr, 'tyres', tl_, tr_, 'plan', wmax)
