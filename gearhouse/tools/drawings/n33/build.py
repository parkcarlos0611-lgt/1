# Builds the N33 drawing set (docs/systems/140): docs/drawings/n33/refs.json, the sheets, dims.json, sections.json and
# the contact sheet.   python3 tools/drawings/n33/build.py [sheet numbers ...]
# Drawings only: nothing here makes or touches a model.
import sys, json, math, numpy as np
from PIL import Image
sys.path.insert(0, 'tools/drawings/n33')
import bp, cam, tr, data
from data import M
from draft import Sheet, View, INK, GREY, LIGHT, SRC_COL
OUT = 'docs/drawings/n33/'; REF = 'docs/reference/bnr33/'
BLUE, RED = (20, 80, 190), (215, 0, 30)

def write_refs():
    m, V = bp.calibration(); kx = V['side']['ka']
    r = dict(
        frame='x from the nose back with the front wheel centre at 950 (the blueprint\'s nose tip reads x 10, its tail 4648), y from the centre line with +y = the car\'s LEFT, z up from the ground',
        blueprint=dict(file=REF + 'bp_line_4view_hires.png', size=[882, 1008], views=V, measured_px=m,
            scale=dict(side=dict(x_mm_per_px=kx, z_mm_per_px=-V['side']['kb'], basis='x: wheelbase 2720 over the two fitted tyre circles; z: height 1360 over ground-roof', aspect_error_pct=round((-V['side']['kb'] / kx - 1) * 100, 2)),
                       front=dict(y_mm_per_px=V['front']['ka'], z_mm_per_px=-V['front']['kb'], basis='y: width 1780 over the widest body row (below the mirrors); z: height 1360', drawn_wide_pct=round((kx / V['front']['ka'] - 1) * 100, 1), drawn_low_pct=round((-V['front']['kb'] / kx - 1) * 100, 1)),
                       rear=dict(y_mm_per_px=V['rear']['ka'], z_mm_per_px=-V['rear']['kb'], basis='as the front view', drawn_wide_pct=round((kx / V['rear']['ka'] - 1) * 100, 1), drawn_low_pct=round((-V['rear']['kb'] / kx - 1) * 100, 1)),
                       plan=dict(x_mm_per_px=kx, y_mm_per_px=-V['plan']['kb'], basis='x: the side view\'s (the same nose and tail columns); y: width 1780 over the widest of the two arches', drawn_wide_pct=round((kx / -V['plan']['kb'] - 1) * 100, 1))),
            checks=dict(length_mm_at_side_scale=round((m['side']['tail'] - m['side']['nose']) * kx), tyre_radius_mm=[round(m['side']['wheelF'][2] * kx), round(m['side']['wheelR'][2] * kx)],
                        hub_z_mm=[round((m['side']['ground'] - m['side']['wheelF'][1]) * -V['side']['kb']), round((m['side']['ground'] - m['side']['wheelR'][1]) * -V['side']['kb'])],
                        track_front_from_front_view='tyre edges 620 / 862 mm out: 1482 (spec 1480)', track_rear_from_rear_view='624 / 862: 1486 (spec 1490)',
                        front_view_heights='the lamp band reads 566-690 against the side view\'s 580-707 and the museum photograph\'s 590-700: front and rear view heights are reference only'),
            handedness=dict(side='the car\'s LEFT side, nose to page-left', front='page-left = the car\'s RIGHT (a = +y to page-right)', rear='page-left = the car\'s LEFT (exhaust tips there; a = -y to page-right)',
                            plan='page-up = the car\'s RIGHT (steering wheel and fuel lid there): b = -y', evidence='right-hand drive wheel in the plan\'s upper half; fuel lid on the upper flank at x 3913-4086; exhaust tips at the rear view\'s page-left; the blue car shows tips left, lid right'),
            variant='front bumper: the early type (no ducts in the bar, fog pocket with a round clear lamp, intake top at 432); rear: stock. Head lamp inner layout: two stadium bezels and a corner piece'),
        cameras=dict(note='fitted in tools/ref/n33_v4_gate.ts in a frame whose +y is the car\'s RIGHT; tools/drawings/n33/cam.py negates y in and out. eye in the drawing frame (mm), focal length in the photograph\'s pixels',
                     shots={k: dict(file=REF + s['file'], size=[s['w'], s['h']], eye_mm=[round(v, 1) for v in cam.eye(k)], yaw_pitch_roll_gate_frame=s['p'][3:6], focal_px=round(math.exp(s['p'][6]), 1), fixed_by_hand=bool(s.get('fixed')),
                                    marks=len(s['marks']), rms_px=(round(float(np.sqrt(np.mean(np.square(cam.residuals(k))))), 1) if s['marks'] else None), camera_side='left' if cam.eye(k)[1] > 100 else ('right' if cam.eye(k)[1] < -100 else 'centre')) for k, s in cam.SHOTS.items()}),
        photos=data.PHOTOS, conflicts={k: dict(what=a, values=b, rule=c) for k, (a, b, c) in data.C.items()})
    json.dump(r, open(OUT + 'refs.json', 'w'), ensure_ascii=False, indent=1, default=float); bp._V = V

SHEETS = []
def sheet(no, name, title, sub=''):
    S = Sheet(no, name, title, sub); S.file = '%02d_%s.png' % (no, name); return S
def done(S):
    S.save(OUT + S.file); SHEETS.append(dict(no=S.no, name=S.name, file=S.file, title=S.title, dims=sorted(set(S.dims)))); print(S.file, len(set(S.dims)), 'dimensions')
def table(S, x, y, prefix, w=760, sz=12.5, extra=(), keys=None):
    """the part's whole dimension table: label, value, source, note"""
    rows = []
    for k in (keys if keys is not None else [k for k in M if k.startswith(prefix)] + list(extra)):
        e = M[k]; S.dims.append(k); col = SRC_COL.get(e['src'].split('+')[0], INK); note = e['note'] + ((' · 확인: ' + e['chk']) if e['chk'] else '')
        while S.tw(note, sz - 1.5) > w - 420: note = note[:-2]
        rows.append((e['label'][:26], ('?' if e['v'] is None else str(e['v']), INK if e['v'] is not None else RED), (e['src'] + (' ' + e['c'] if e['c'] else '') + (' ' + e['via'] if e['via'] else ''), col), (note, GREY)))
    return S.table(x, y, [('치수', 215), ('값', 82), ('출처', 118), ('비고', w - 415)], rows, sz)
def photo(S, file, box, x, y, w=None, h=None, cap=None):
    return S.paste(Image.open(REF + file).convert('RGB').crop(box), x, y, w, h, cap)
def poly(v, view, name, col=INK, w=1.6, closed=False): v.line(tr.trace(view, name), col, w, closed)

# ============================================================================================ 01 general arrangement: side + plan
def s01():
    S = sheet(1, 'general_side_plan', '전체 배치도 — 측면 · 평면', '회색 선 = 도면(bp_line_4view_hires) 잉크를 그림별 축척으로 편 것(점묘 제거). 검정·파랑 = 읽은 선과 맞춘 원. 치수는 mm.')
    k = 0.385; v = View(S, M, (250, 140, 0, 0), (-150, 4800, -260, 1400), '측면 (차의 왼쪽)', 'side', grid=100, under=95, scale=k)
    v.line([(-150, 0), (4800, 0)], INK, 2.2); v.note(4690, -6, '지면 z 0', 11)
    for x in (950, 3670): v.centre((x, -40), (x, 720)); v.centre((x - 380, 326), (x + 380, 326)); v.circle(x, 326, 326, BLUE, 1.0)
    v.circle(952, 290, 398, BLUE, 1.2, a0=8, a1=172); v.circle(3678, 322, 368, BLUE, 1.2, a0=2, a1=178)
    for n in ('door_front', 'door_rear', 'door_bottom', 'belt', 'waist_door', 'waist_rear', 'lower_door', 'skirt_bottom'): poly(v, 'side', n, INK, 1.2)
    for n in ('dlo_door', 'dlo_quarter', 'lampF'): poly(v, 'side', n, INK, 1.2, True)
    v.dimh(10, 950, 0, 'ga.ohF', off=-34); v.dimh(950, 3670, 0, 'ga.wheelbase', off=-34); v.dimh(3670, 4648, 0, 'ga.ohR', off=-34); v.dimh(10, 4648, 0, 'ga.length', off=-78)
    v.dimv(0, 1360, 4648, 'ga.height', off=70, frm=(2600, 4648)); v.dimv(0, 326, 3670, 'ga.hubZ', off=-380)
    v.radius(952, 290, 398, 125, 'ga.archF.r', -70, -70); v.radius(3678, 322, 368, 60, 'ga.archR.r', 60, -85)
    v.dimv(652, 690, 950, 'ga.arch.gap', off=-150); v.leader(1290, 520, 46, 52, 'ga.flare', prefix='플레어 띠 ')
    v.dimv(0, 916, 2600, 'ga.belt', off=-150); v.dimv(0, 756, 2600, 'ga.waist', off=-240); v.dimv(0, 394, 2300, 'ga.lower', off=-60); v.dimv(0, 270, 2050, 'ga.sill', off=-40); v.dimv(0, 204, 1800, 'ga.skirtZ', off=-30)
    v.dimv(0, 970, 1398, 'ga.screenFoot.z', off=-60); v.dimv(0, 1003, 4300, 'ga.deck.z', off=-50); v.dimv(0, 1190, 4520, 'ga.wing.top', off=30)
    v.leader(1398, 970, -60, -70, 'ga.screenFoot.x', prefix='앞 유리 발 x '); v.leader(2060, 1305, -110, -40, 'ga.screenTop.x', prefix='유리 윗변 x '); v.leader(3203, 1325, 60, -42, 'ga.backTop.x', prefix='뒤 유리 윗변 x ')
    v.leader(4050, 1024, -40, -95, 'ga.backFoot.x', prefix='뒤 유리 발 x '); v.leader(4472, 994, 70, -150, 'ga.deckEnd.x', prefix='데크 뒤끝 x '); v.leader(123, 700, -40, -80, 'ga.bonnetLead.x', prefix='보닛 앞끝 x ')
    v.leader(1517, 600, -90, 30, 'ga.doorF.x', prefix='문 앞선 x '); v.leader(2861, 600, 60, 40, 'ga.doorR.x', prefix='문 뒷선 x '); v.dimh(1517, 2861, 480, 'ga.door.len', off=0)
    v.leader(2240, 1100, 30, -20, 'ga.dlo.door', prefix='문 유리 x '); v.leader(3090, 1120, 40, 60, 'ga.dlo.q', prefix='쿼터 유리 x '); v.dimv(916, 1288, 2400, 'ga.glass.top', off=40, text='1288')
    v.leader(2619, 815, -150, -40, 'ga.handle.x', prefix='손잡이 x '); v.leader(2760, 815, 80, -30, 'ga.handle.z', prefix='z '); v.leader(1868, 1043, 40, -50, 'ga.mirror.x', prefix='미러 x '); v.leader(1932, 980, 90, 6, 'ga.mirror.z', prefix='z ')
    v.leader(1452, 619, -100, -40, 'ga.rep.x', prefix='리피터 x '); v.leader(1487, 619, 40, 30, 'ga.rep.z', prefix='z ')
    v.leader(300, 577, -120, -30, 'ga.seamF.z', prefix='범퍼 이음 z '); v.leader(4500, 687, 60, 200, 'ga.seamR.z', prefix='범퍼 이음 z '); v.leader(4200, 500, -70, 60, 'ga.seamRs.z', prefix='옆 이음 z '); v.leader(4405, 400, 60, 80, 'ga.seamR.x', prefix='세로 이음 x ')
    v.leader(60, 162, -60, 40, 'ga.lipZ', prefix='립 z '); v.dimv(0, 688, 950, 'ga.archF.top', off=110); v.dimv(0, 694, 3678, 'ga.archR.top', off=-90)
    y2 = v.y + v.h + 42
    p = View(S, M, (250, y2, 0, 0), (-150, 4800, -1000, 1000), '평면 (위쪽 = 차의 오른쪽 = -y: 핸들·주유구가 위쪽)', 'plan', grid=100, under=95, scale=k)
    p.centre((-150, 0), (4800, 0)); [p.centre((x, -940), (x, 940)) for x in (950, 3670)]
    p.dimv(-890, 890, 3678, 'ga.width', off=40, frm=(3678, 3678)); p.dimv(-845, 845, 2300, 'ga.widthDoor', off=-40); p.dimv(-507, 507, 2500, 'ga.roof.w', off=40)
    p.dimv(-740, 740, 950, 'ga.trackF', off=-60); p.dimv(-745, 745, 3670, 'ga.trackR', off=-70)
    p.leader(1306, 0, -90, 40, 'ga.bonnetRear.x', prefix='보닛 뒤끝 x '); p.leader(4000, 800, -50, -52, 'ga.fuel.x', prefix='주유구 x '); p.leader(4086, 800, 80, -34, 'ga.fuel.z', prefix='z ')
    p.leader(4250, 606, -160, 120, 'ga.bootSide.y', prefix='트렁크 옆 닫힘선 |y| ')
    p.note(-140, 960, '오른쪽(R, -y)', 12, RED); p.note(-140, -990, '왼쪽(L, +y)', 12, RED)
    done(S)

# ============================================================================================ 02 general arrangement: front + rear
def s02():
    S = sheet(2, 'general_front_rear', '전체 배치도 — 정면 · 후면', '정면·후면도는 가로 3.8~4.6 % 넓게, 세로 1.2~1.4 % 낮게 그려져 있어 그림별 축척으로 폈다. 이 두 그림의 높이는 참고용이다(C2): 높이 치수는 측면도·사진에서 온다.')
    k = 0.53; f = View(S, M, (110, 170, 0, 0), (-1020, 1020, -160, 1420), '정면 (그림 왼쪽 = 차의 오른쪽)', 'front', grid=100, under=95, scale=k)
    r = View(S, M, (1260, 170, 0, 0), (-1020, 1020, -160, 1420), '후면 (그림 왼쪽 = 차의 왼쪽)', 'rear', grid=100, under=95, scale=k)
    for v in (f, r): v.line([(-1020, 0), (1020, 0)], INK, 2.2); v.centre((0, -60), (0, 1400))
    f.note(-1010, 1390, 'R', 16, RED); f.note(960, 1390, 'L', 16, RED); r.note(-1010, 1390, 'L', 16, RED); r.note(960, 1390, 'R', 16, RED)
    f.dimh(-890, 890, 0, 'ga.width', off=-70); f.dimh(-740, 740, 0, 'ga.trackF', off=-30); f.dimh(-961, 961, 1040, 'ga.mirror.span', off=200); f.dimv(0, 1360, 961, 'ga.height', off=40, frm=(0, 961))
    f.dimh(862, 890, 60, 'ga.tyreOut.F', off=-22); f.leader(560, 645, 170, 60, 'hl.z1', prefix='램프 띠 z 590 ~ '); f.dimv(0, 577, -890, 'ga.seamF.z', off=-40)
    f.dimh(-298, 298, 692, 'gr.wTop', off=120); f.leader(835, 600, 40, 110, 'hl.ytip', prefix='펜더 끝점 |y| '); f.leader(780, 640, -30, -190, 'hl.yout', prefix='렌즈 끝 |y| ')
    r.dimh(-890, 890, 0, 'ga.width', off=-70); r.dimh(-745, 745, 0, 'ga.trackR', off=-30); r.dimv(0, 1360, 961, 'ga.height', off=40, frm=(0, 961)); r.dimh(-890, -867, 60, 'ga.tyreOut.R', off=-22)
    for y in (-600, -432, 432, 600): r.circle(y, 817, 70, BLUE, 1.0)
    r.dimh(-600, -432, 817, 'tp.pitch', off=150); r.dimv(0, 817, -600, 'tp.z', off=-190); r.leader(-333, 305, -40, 130, 'rb.t1', prefix='팁 |y| '); r.leader(-449, 305, -150, 60, 'rb.t2', prefix='팁 |y| ')
    r.dimv(0, 665, 300, 'ga.bootRear.z', off=60); r.dimv(1107, 1154, 586, 'rw.t', off=120); r.dimh(-586, 586, 1154, 'rw.span', off=70)
    r.dimh(-186, 187, 540, 'rb.plW', off=-190, frm=(540, 540))
    ks = [k for k in M if k.startswith('ga.')]; h = (len(ks) + 1) // 2; table(S, 60, 930, '', 1130, 12, keys=ks[:h]); table(S, 1220, 930, '', 1130, 12, keys=ks[h:])
    done(S)

# ============================================================================================ 03 body sections
STATIONS = [(250, '램프'), (600, '코~앞 축'), (950, '앞 축'), (1250, '앞 축 뒤'), (1560, 'A필러 발·문 앞'), (1900, ''), (2200, ''), (2500, ''), (2790, 'B필러'), (3100, ''), (3400, ''), (3670, '뒤 축'), (3950, ''), (4250, '데크'), (4470, '꼬리')]
PAIRS = [('bonnet_crease', None, '보닛 선'), ('bonnet_shut', None, '보닛 닫힘선'), ('fender_crest', 'fender_crest', '펜더 능선'), ('screen_side', None, '앞 유리 옆'), ('rail', 'rail', '지붕 레일'), ('dlo_top', None, '유리 윗변'),
         ('backlight', None, '뒤 유리 옆'), ('belt', 'belt', '벨트'), ('rear_shoulder', 'rear_shoulder', '뒤 어깨'), ('waist_rear', 'waist_rear', '허리 크리스')]
CENTRE = ['bonnet_top', 'screen', 'roof', 'backlight', 'deck']; ZONLY = [('waist_door', '허리 크리스'), ('waist_front', '허리 크리스'), ('waist_nose', '허리 크리스'), ('lower_door', '아래 선'), ('door_bottom', '문 아랫변'), ('skirt_bottom', '스커트 아랫변'), ('bumperF_top', '범퍼 이음'), ('lip_top', '립 윗선'), ('lip_bottom', '립 아래'), ('bumperR_top', '범퍼 옆 이음'), ('bumperR_bottom', '범퍼 아래')]
def station(x):
    """what the drawing gives at a station: points with y (plan) and z (side), lines with only z, the outline's y"""
    zc = next((z for n in CENTRE if (z := tr.at('side', n, x)) is not None), None); pts = []
    if zc is not None: pts.append(dict(name='중심선 윗면', y=0, z=round(zc), src='BP-S'))
    for pn, sn, lab in PAIRS:
        y = tr.at('plan', pn, x); z = tr.at('side', sn, x) if sn else None
        if y is not None: pts.append(dict(name=lab, y=round(abs(y)), z=None if z is None else round(z), src='BP-P' + ('+BP-S' if z is not None else '')))
    zl = [dict(name=lab, z=round(z), src='BP-S') for n, lab in ZONLY if (z := tr.at('side', n, x)) is not None]
    yo = next((abs(y) for n in ('outline_f', 'outline_r') if (y := tr.at('plan', n, x)) is not None), None)
    return dict(x=x, points=pts, z_only=zl, outline_y=None if yo is None else round(yo))
def s03():
    S = sheet(3, 'body_sections', '차체 단면 — 스테이션 15개와 평면 곡률', '점 = 평면도의 y와 측면도의 z를 같은 x에서 읽은 것. 굵은 파선 = 점 사이를 곧게 이은 것(도면에 단면이 없어 사이 곡률은 MISSING). 가로 눈금선 = 높이만 아는 선(가로 위치 MISSING). 세로 점선 = 평면 최대 폭. 회색 = 정면·후면도 실루엣(전 구간의 최대).')
    fo = tr.trace('front', 'side_out'); ro = [(-a, b) for a, b in tr.trace('rear', 'side_out')]; SEC = []; k = 0.262
    for i, (x, nm) in enumerate(STATIONS):
        st = station(x); SEC.append(dict(st, name=nm)); cx, cy = 60 + (i % 5) * 330, 150 + (i // 5) * 400
        v = View(S, M, (cx, cy, 0, 0), (-40, 1000, 80, 1420), 'x %d %s' % (x, nm), grid=100, ticks=(i % 5 == 0), scale=k)
        v.line(fo if x < 2800 else ro, LIGHT, 2.0); v.centre((0, 80), (0, 1420))
        full = sorted([q for q in st['points'] if q['z'] is not None], key=lambda q: (-q['z'], q['y']))
        for a, b in zip(full, full[1:]): v.dash((a['y'], a['z']), (b['y'], b['z']), INK, 1.6, (7, 4))
        for q in full:
            v.circle(q['y'], q['z'], 7, BLUE, 1.6, 10); id = 'sec.%d.%s' % (x, q['name']); M[id] = dict(v='y %d, z %d' % (q['y'], q['z']), src=q['src'] if q['y'] else 'BP-S', label='x %d %s' % (x, q['name']), note='', c=None, via='', chk=''); S.dims.append(id)
            v.note(q['y'] + 14, q['z'] + 22, '%s %d, %d' % (q['name'], q['y'], q['z']), 10.5, BLUE)
        for q in st['points']:
            if q['z'] is None:
                p = v.to(q['y'], 1400); S.dash(p, v.to(q['y'], 1330), SRC_COL['BP-P'], 1.0, (3, 3)); id = 'sec.%d.%s.y' % (x, q['name']); M[id] = dict(v=q['y'], src='BP-P', label='x %d %s 반폭 (높이 MISSING)' % (x, q['name']), note='', c=None, via='', chk=''); S.dims.append(id)
        yo = st['outline_y']
        if yo:
            v.dash((yo, 150), (yo, 1000), SRC_COL['BP-P'], 1.0, (3, 4)); v.note(yo - 4, 128, '최대 %d' % yo, 10.5, SRC_COL['BP-P'], 'ra'); M['sec.%d.out' % x] = dict(v=yo, src='BP-P', label='x %d 평면 최대 반폭 (높이 MISSING)' % x, note='', c=None, via='', chk=''); S.dims.append('sec.%d.out' % x)
        for q in st['z_only']:
            a0 = (yo or 880) - 260; v.line([(a0, q['z']), ((yo or 880), q['z'])], SRC_COL['BP-S'], 1.0); v.note(a0 - 6, q['z'] + 2, '%s z %d' % (q['name'], q['z']), 10, SRC_COL['BP-S'], 'rm')
            id = 'sec.%d.%s.z' % (x, q['name']); M[id] = dict(v=q['z'], src='BP-S', label='x %d %s 높이 (가로 위치 MISSING)' % (x, q['name']), note='', c=None, via='', chk=''); S.dims.append(id)
    json.dump(dict(note='stations of the body: points with y from the plan view and z from the side view at the same x; z_only lines have no y on any reference; outline_y is the plan\'s widest half-width (its height is on no reference). Curvature between points is MISSING.',
                   front_silhouette=[[round(a), round(b)] for a, b in fo], rear_silhouette=[[round(a), round(b)] for a, b in ro], stations=SEC), open(OUT + 'sections.json', 'w'), ensure_ascii=False, indent=1)
    p = View(S, M, (60, 1370, 0, 0), (-100, 4750, 0, 950), '평면 곡률 (반쪽, 차의 오른쪽): 스테이션 선과 읽은 선', 'plan', grid=100, under=150, scale=0.292)
    for n, c in (('outline_f', INK), ('outline_r', INK), ('nose', INK), ('tail', INK), ('belt', BLUE), ('rail', BLUE), ('fender_crest', BLUE), ('rear_shoulder', BLUE), ('waist_rear', BLUE), ('bonnet_shut', BLUE), ('bonnet_crease', BLUE)): poly(p, 'plan', n, c, 1.3)
    for x, nm in STATIONS: p.dash((x, 0), (x, 940), RED, 0.8, (5, 4)); p.note(x + 3, 944, str(x), 10, RED)
    x0 = 1520; S.text(x0, 1375, '읽을 것', 14)
    for i, t in enumerate(['텀블홈(벨트 → 레일의 가로 차): x 2200에서 222, x 2790에서 231 (BP-P)', '어깨(펜더 능선 → 최대 폭): 앞 축에서 135, 뒤 축 어깨 → 최대 155', '지붕 크라운: 중심선 - 레일 = x 2500에서 2 mm(측면도에서 겹쳐 읽힘) → MISSING', '문턱·스커트의 가로 위치: 어느 그림에도 없음 → MISSING',
                           '최대 폭의 높이: 정면도 z 510 부근, 후면도 z 667 부근(실루엣)', '숫자 전체: docs/drawings/n33/sections.json']): S.text(x0, 1402 + i * 22, '· ' + t, 13, GREY)
    done(S)

# ============================================================================================ 04 head lamp
def s04():
    S = sheet(4, 'head_lamp', '헤드램프 (왼쪽, 정면 · 측면 · 평면)', '윤곽·구획은 박물관 차(§21·§23). FR Legends식 평평한 렌즈 + 어두운 테 + 속 그림. 정면 밑그림(도면)은 약 25 mm 낮게 그려져 있다(C2).')
    v = View(S, M, (90, 170, 0, 0), (230, 900, 520, 780), '정면 (그림 오른쪽 = 차의 왼쪽 바깥)', 'front', grid=50, under=205, scale=1.5)
    o = [(297, 590), (340, 700), (700, 700), (745, 694), (772, 672), (780, 645), (770, 590)]; v.line(o, INK, 2.2, True)
    v.dashline([(780, 645), (835, 610), (770, 590)], GREY, 1.2); v.note(800, 640, '펜더 끝점(차체색)', 11)
    f = [0, .13, .33, .40, .63, .67, .88, 1]; X = [340 + 440 * t for t in f]; nm = ['그을린 끝', '상향등 네모 그릇', '', '프로젝터', '', '코너등(주황 전구)', '어두운 끝']
    for x in X[1:-1]: v.line([(x, 590), (x, 700)], INK, 1.0)
    for a, b, n in zip(X, X[1:], nm): v.note((a + b) / 2, 648, n, 10.5, GREY, 'mm')
    v.circle(340 + 440 * .55, 645, 38, GREY, 1.0, dash=True)
    for a, b, id in zip(X, X[1:], ['hl.s1', 'hl.s2', 'hl.div', 'hl.s3', None, 'hl.s4', 'hl.s5']):
        if id: v.dimh(a, b, 700, id, off=26)
    v.dimh(340, 780, 700, 'hl.len', off=62); v.dimv(590, 700, 297, 'hl.h', off=-40); v.dimv(520, 590, 250, 'hl.z0', off=20, frm=(250, 297), text='z 590'); v.dimv(520, 700, 900, 'hl.z1', off=-60, frm=(780, 900), text='z 700')
    v.dimh(230, 297, 590, 'hl.yin0', off=-30, text='|y| 297'); v.dimh(230, 340, 700, 'hl.yin1', off=95, text='|y| 340'); v.dimh(230, 780, 590, 'hl.yout', off=-62, text='|y| 780'); v.dimh(230, 835, 590, 'hl.ytip', off=-92, text='|y| 835')
    v.leader(500, 700, -40, -128, 'hl.rise', prefix='보닛 앞면으로 올라섬 ')
    s = View(S, M, (90, 720, 0, 0), (40, 540, 520, 780), '측면', 'side', grid=50, under=150, scale=1.5); poly(s, 'side', 'lampF', INK, 2.0, True)
    s.dimh(124, 451, 640, 'hl.x1', off=-150, text='x 124 → 451'); s.leader(124, 640, -50, 60, 'hl.x0', prefix='x '); s.leader(125, 650, -30, -110, 'hl.rake', prefix='앞면 기울기 ', text=None); s.dimv(590, 700, 500, 'hl.h', off=20)
    t = View(S, M, (900, 720, 0, 0), (0, 540, 230, 900), '평면 (위 = 바깥)', 'plan', grid=50, under=150, scale=1.0)
    t.leader(105, 305, -40, 60, 'hl.xin', prefix='안쪽 끝 x '); t.leader(300, 600, 70, 30, 'hl.crown', prefix='렌즈 볼록 ')
    photo(S, 'photo_front34_silver_museum.jpg', (350, 335, 650, 440), 900, 1420, w=540, cap='박물관 차(기준). 구획: 그을린 끝 → 상향등 → 프로젝터 → 코너등')
    photo(S, 'photo_front_straight_red.jpg', (370, 195, 505, 255), 90, 1420, w=440, cap='빨간 차 정면(모양·상대 크기만. 속 구성은 다른 변형)')
    table(S, 1560, 110, 'hl.', 800); done(S)

# ============================================================================================ 05 grille
def s05():
    S = sheet(5, 'grille', '그릴 (정면 · 측면 · 평면)', '사다리꼴 구멍 + 기운 기둥 + 뒤로 물린 그물 + 가운데 엠블럼 자리(빈 판: 실제 표장 금지).')
    v = View(S, M, (110, 170, 0, 0), (-400, 400, 560, 760), '정면', 'front', grid=50, under=205, scale=1.7)
    v.centre((0, 560), (0, 760)); v.line([(-298, 692), (298, 692), (255, 607), (-255, 607)], INK, 2.2, True); v.line([(298, 692), (340, 700), (297, 590), (255, 607)], INK, 1.4); v.line([(-298, 692), (-340, 700), (-297, 590), (-255, 607)], INK, 1.4)
    v.line([(-340, 700), (340, 700)], INK, 1.4); v.rrect(-50, 612, 50, 670, 4, RED, 1.2, dash=True); v.note(0, 641, '엠블럼 자리', 11, GREY, 'mm')
    v.dimh(-298, 298, 692, 'gr.wTop', off=46); v.dimh(-255, 255, 607, 'gr.wBot', off=-34); v.dimv(607, 692, -298, 'gr.h', off=-90); v.dimh(298, 340, 700, 'gr.pillar', off=20); v.dimh(-50, 50, 612, 'gr.emW', off=-16)
    v.leader(200, 692, 60, -70, 'gr.zTop', prefix='윗변 z '); v.leader(200, 607, 90, 80, 'gr.zBot', prefix='아랫변 z '); v.leader(0, 641, 150, 20, 'gr.emZ', prefix='중심 z '); v.leader(50, 665, 120, -30, 'gr.emH', prefix='높이 ')
    v.leader(276, 650, 120, 70, 'gr.rake', prefix='기둥 기울기 '); v.leader(-150, 650, -40, 90, 'gr.pitch', prefix='그물 간격 '); v.leader(-200, 696, -60, -40, 'gr.bar', prefix='윗막대 ')
    s = View(S, M, (110, 640, 0, 0), (0, 400, 520, 780), '측면(중심선 부근)', 'side', grid=50, under=140, scale=1.7); s.leader(130, 650, 90, -40, 'gr.depth', prefix='그물이 물러난 깊이 '); s.dimv(607, 692, 120, 'gr.h', off=-50)
    t = View(S, M, (860, 640, 0, 0), (0, 400, -400, 400), '평면', 'plan', grid=50, under=140, scale=0.6); t.centre((0, 0), (400, 0))
    photo(S, 'photo_front34_silver_museum.jpg', (190, 325, 420, 420), 110, 1180, w=640, cap='박물관 차: 마름모 그물, 낮고 깊은 아래 턱, 기운 기둥')
    photo(S, 'photo_front_straight_red.jpg', (205, 205, 385, 245), 800, 1180, w=640, cap='빨간 차 정면: 사다리꼴의 폭 비율')
    table(S, 1560, 110, 'gr.', 800); done(S)

# ============================================================================================ 06 front bumper
def s06():
    S = sheet(6, 'front_bumper', '앞 범퍼 (박물관 차의 후기형: 정면 · 측면 · 평면)', '개구부 치수는 박물관 사진의 카메라 판독(§21·§23, 6곳 재판독). 도면의 범퍼는 초기형이라(C3) 겉 윤곽·옆 단면·평면 곡률에만 썼다. 구멍은 모두 둥근 모서리.')
    g = lambda id: M[id]['v']
    v = View(S, M, (90, 190, 0, 0), (-930, 930, 120, 640), '정면 (그림 오른쪽 = 차의 왼쪽)', None, grid=50, scale=0.76)
    v.centre((0, 120), (0, 640)); v.line([(-890, 577), (890, 577)], GREY, 1.2); v.note(520, 600, '윗 이음선 z 577 (측면도)', 11)
    I = [(-381, 262), (381, 262), (346 + 6, 432), (346, 448), (330, 458), (-330, 458), (-346, 448), (-352, 432)]; v.line(I, INK, 2.2, True)
    v.rrect(-165, 334, 165, 499, 4, GREY, 1.2); v.note(0, 417, '번호판 330 × 165', 11, GREY, 'mm')
    for sg in (-1, 1):
        R = lambda a0, b0, a1, b1, r, **k: v.rrect(min(sg * a0, sg * a1), b0, max(sg * a0, sg * a1), b1, r, **k)
        R(176, 478, 364, 518, 10, w=2.0); R(161, 463, 379, 533, 14, col=GREY, w=1.0)
        R(410, 276, 750, 438, 24, w=2.0); R(438, 298, 572, 420, 12, w=1.6); R(602, 298, 732, 420, 12, w=1.6); v.circle(sg * 667, 359, 40, INK, 1.8); v.circle(sg * 667, 359, 32, (220, 120, 0), 1.2)
        R(598, 198, 716, 232, 9, w=1.6)
    v.line([(-890, 262), (890, 262)], INK, 1.2); v.line([(-870, 185), (-372, 172), (372, 172), (870, 185)], INK, 1.4); v.rrect(-372, 186, 372, 250, 10, GREY, 1.2); v.note(0, 218, '립 가운데 받침', 11, GREY, 'mm')
    v.note(505, 359, '그물', 11, GREY, 'mm'); v.note(667, 305, '주황 등', 10, GREY, 'mm')
    v.dimh(-381, 381, 262, 'fb.inW0', off=-150); v.dimh(-346, 346, 458, 'fb.inW1', off=128); v.dimv(262, 458, -300, 'fb.inZ1', off=0, text='z 262 → 458'); v.leader(338, 452, 60, -100, 'fb.inR'); v.leader(0, 458, -80, -70, 'fb.inStep', prefix='번호판 밑 단 ')
    v.dimh(176, 364, 518, 'fb.dY1', off=22, text='|y| 176 → 364'); v.dimv(478, 518, 364, 'fb.dZ1', off=40, text='z 478 → 518'); v.leader(170, 470, -30, 70, 'fb.dRim', prefix='테 ')
    v.dimh(410, 750, 438, 'fb.pY1', off=22, text='|y| 410 → 750'); v.dimv(276, 438, 750, 'fb.pZ1', off=42, text='z 276 → 438'); v.dimh(438, 572, 298, 'fb.mY1', off=-24, text='438 → 572'); v.dimh(602, 732, 298, 'fb.lY1', off=-46, text='602 → 732')
    v.dimv(298, 420, 438, 'fb.hZ1', off=-26, text='298→420'); v.leader(667 + 28, 359 + 28, 140, -60, 'fb.fogD', prefix='Ø'); v.leader(-667, 359, -60, -200, 'fb.fogY', prefix='등 중심 |y| '); v.leader(-667, 359, -60, -175, 'fb.fogZ', prefix='z ')
    v.dimh(-716, -598, 198, 'fb.sY1', off=-60, text='|y| 598 → 716'); v.dimv(198, 232, -716, 'fb.sZ1', off=-30, text='z 198→232'); v.leader(-650, 215, -60, 100, 'fb.sDiv', prefix='칸막이 '); v.dimh(-372, 372, 186, 'fb.trW', off=-40)
    v.dimv(172, 262, 840, 'fb.lipZ1', off=0, text='z 172 → 262'); v.leader(0, 334, -230, -10, 'fb.plZ', prefix='번호판 중심 z '); v.leader(-420, 290, -200, -150, 'fb.pR', prefix='모서리 R'); v.leader(-750, 400, -40, 150, 'fb.pRim', prefix='솟은 테 ')
    s = View(S, M, (60, 800, 0, 0), (-40, 660, 120, 640), '측면 (도면 측면 밑그림 + 박물관 차의 구석 덕트)', 'side', grid=50, under=140, scale=0.92)
    s.rrect(436, 290, 538, 446, 14, INK, 2.0); s.dimh(436, 538, 446, 'fb.cX1', off=22, text='x 436 → 538'); s.dimv(290, 446, 538, 'fb.cZ1', off=30, text='z 290→446')
    s.leader(12, 500, 70, 60, 'fb.faceX', prefix='얼굴 x '); s.leader(40, 545, 80, -80, 'fb.shelfZ', prefix='선반 z '); s.leader(300, 420, 60, -60, 'fb.midZ', prefix='꺾임선 z '); s.leader(40, 162, 60, 40, 'fb.lipX', prefix='립 앞끝 x '); s.leader(200, 250, 110, 70, 'fb.lipZ1', prefix='립 윗선 z(사진) ')
    s.note(150, 300, '도면(초기형)의 빗금 구멍 x 185~265', 10.5, GREY)
    t = View(S, M, (760, 800, 0, 0), (-40, 660, 0, 930), '평면 (반쪽)', 'plan', grid=50, under=140, scale=0.62)
    pts = [(12, 0), (18, 202), (45, 375), (70, 459), (100, 540), (260, 770)]; [t.circle(a, b, 6, BLUE, 1.5, 8) for a, b in pts]; t.leader(260, 770, 80, 40, 'fb.cornerX', prefix='구석 → 옆면 x ')
    for a, b in pts[1:]: t.note(a + 12, b, '(%d, %d)' % (a, b), 10.5, BLUE, 'lm')
    photo(S, 'photo_front34_silver_museum.jpg', (150, 400, 700, 615), 60, 1330, w=640, cap='박물관 차(기준, 차의 왼쪽이 그림 오른쪽)')
    photo(S, 'photo_front_straight_red.jpg', (70, 235, 515, 370), 1200, 1330, w=330, cap='빨간 차: 다른 변형(쓰지 않음)')
    b = Image.open(REF + 'bp_line_4view_hires.png').convert('RGB').crop((15, 475, 375, 580)); S.paste(b, 740, 1385, w=440, cap='도면 정면: 초기형(쓰지 않음, C3)')
    table(S, 1570, 100, 'fb.', 800, 12); done(S)

# ============================================================================================ 07 bonnet
def s07():
    S = sheet(7, 'bonnet', '보닛 (평면 · 측면 · 정면)', '통풍구 없음. 가운데 솟은 면의 두 선, 워셔 노즐 둘. 가로 볼록은 어느 자료에도 단면이 없다(MISSING).')
    t = View(S, M, (110, 170, 0, 0), (0, 1650, -800, 800), '평면 (위 = 차의 오른쪽)', 'plan', grid=100, under=120, scale=0.6); t.centre((0, 0), (1650, 0))
    for n in ('bonnet_shut', 'bonnet_crease', 'bonnet_rear', 'bonnet_front'): poly(t, 'plan', n, INK, 1.8); t.line([(a, -b) for a, b in tr.trace('plan', n)], INK, 1.8)
    t.dimh(123, 1306, 0, 'bn.len', off=-20); t.dimv(-693, 693, 1500, 'bn.wRear', off=40, frm=(1480, 1500)); t.dimv(-714, 714, 950, 'bn.wAxle', off=30); t.dimv(-658, 658, 302, 'bn.wFront', off=-40)
    t.dimv(-342, 342, 250, 'bn.crF', off=40); t.dimv(-434, 434, 1250, 'bn.crR', off=-50); t.dimv(-295, 295, 1195, 'bn.wash.y', off=-130); t.leader(1195, 295, -120, -60, 'bn.wash.x', prefix='워셔 노즐 x '); t.leader(1542, 690, -60, -70, 'bn.sideBack', prefix='뒤 구석 x ')
    t.leader(700, 100, 60, 60, 'bn.vents', prefix='통풍구: '); t.leader(700, 714, 80, -50, 'bn.gap', prefix='틈·안쪽 판 ')
    s = View(S, M, (110, 1190, 0, 0), (0, 1650, 600, 1100), '측면', 'side', grid=100, under=120, scale=0.6); poly(s, 'side', 'bonnet_top', INK, 1.8)
    s.leader(123, 700, 50, -70, 'bn.zLead', prefix='z '); s.leader(950, 925, 40, -60, 'bn.zAxle', prefix='z '); s.leader(1398, 970, -60, -60, 'bn.zRear', prefix='z ')
    f = View(S, M, (1150, 170, 0, 0), (0, 800, 620, 1020), '정면 (반쪽, 높이는 참고)', 'front', grid=100, under=120, scale=0.48); f.leader(200, 940, 60, -50, 'bn.crown', prefix='가로 볼록 ')
    photo(S, 'photo_front34_silver_museum.jpg', (180, 220, 880, 420), 1150, 440, w=390, cap='박물관 차: 민 보닛')
    table(S, 1570, 700, 'bn.', 800); done(S)

# ============================================================================================ 08 front wing
def s08():
    S = sheet(8, 'front_wing', '앞 펜더(윙)와 옆 리피터 (측면 · 평면 · 정면)', '아치 개구부는 원(R 398, 중심이 허브보다 36 낮음). 리피터는 아치 뒤 윙 위.')
    v = View(S, M, (110, 170, 0, 0), (300, 1750, 120, 1020), '측면', 'side', grid=100, under=120, scale=0.78)
    v.circle(952, 290, 398, BLUE, 1.6, a0=8, a1=172); v.centre((952, 250), (952, 720)); v.centre((560, 326), (1350, 326)); v.mark(952, 290, RED, 6)
    for n in ('fender_crest', 'waist_front', 'waist_nose', 'door_front'): poly(v, 'side', n, INK, 1.8)
    v.rrect(1416, 600, 1487, 638, 10, INK, 2.0); v.dimh(1416, 1487, 638, 'fw.repW', off=24); v.dimv(600, 638, 1487, 'fw.repH', off=30); v.leader(1452, 619, -40, 110, 'ga.rep.x', prefix='중심 x '); v.leader(1420, 604, -150, 40, 'fw.repR', prefix='모서리 R·돌출 ')
    v.radius(952, 290, 398, 60, 'ga.archF.r', 80, -100); v.dimh(590, 1517, 600, 'fw.len', off=-330); v.leader(600, 796, -60, -50, 'fw.crestZ0', prefix='능선 z '); v.leader(1250, 890, -30, -70, 'fw.crestZ1', prefix='능선 z ')
    v.leader(1250, 720, 50, -50, 'fw.waistZ', prefix='허리 z '); v.leader(1583, 900, 60, 30, 'fw.rearTop', prefix='뒤 변 x '); v.leader(590, 577, -80, 60, 'fw.seamX', prefix='범퍼 이음 끝 x '); v.dimv(290, 326, 952, 'ga.arch.gap', off=-420, text='중심 z 290 (허브 326)')
    t = View(S, M, (110, 950, 0, 0), (300, 1750, 550, 960), '평면 (차의 오른쪽 반)', 'plan', grid=100, under=120, scale=0.78)
    for n in ('fender_crest', 'bonnet_shut', 'outline_f'): poly(t, 'plan', n, INK, 1.8)
    t.leader(950, 752, -60, 60, 'fw.crestY', prefix='능선 |y| '); t.leader(950, 714, 80, 70, 'fw.shutY', prefix='닫힘선 |y| '); t.leader(950, 887, 100, -20, 'fw.outY', prefix='최대 |y| '); t.dimv(752, 887, 1150, 'fw.tumble', off=30)
    f = View(S, M, (1290, 170, 0, 0), (550, 960, 120, 1020), '정면 (높이는 참고)', 'front', grid=100, under=120, scale=0.6)
    photo(S, 'photo_front34_silver_museum.jpg', (600, 300, 900, 520), 110, 1310, w=420, cap='박물관 차: 주황 리피터, 아치 플레어')
    table(S, 1570, 760, 'fw.', 800, extra=('ga.archF.r', 'ga.archF.top', 'ga.flare', 'ga.rep.x', 'ga.rep.z')); done(S)

# ============================================================================================ 09 door
def s09():
    S = sheet(9, 'door', '문 (측면 · 평면 · 단면 x 2200)', '절단선·유리·손잡이는 도면 측면. 문 두께·창틀 단면·잼은 자료가 없다(MISSING).')
    v = View(S, M, (110, 170, 0, 0), (1430, 2980, 180, 1360), '측면', 'side', grid=100, under=140, scale=0.74)
    for n in ('door_front', 'door_rear', 'door_bottom', 'belt', 'waist_door', 'lower_door'): poly(v, 'side', n, INK, 1.9)
    poly(v, 'side', 'dlo_door', INK, 1.9, True); v.rrect(2619, 779, 2806, 850, 26, INK, 1.9); v.rrect(2640, 790, 2790, 840, 8, GREY, 1.2)
    v.dimh(1517, 2861, 600, 'ga.door.len', off=20); v.dimv(270, 916, 2500, 'dr.h', off=40); v.dimv(916, 1288, 2300, 'dr.glassH', off=30); v.dimh(1714, 2771, 1100, 'dr.glassL', off=20); v.dimh(1583, 1714, 916, 'dr.sail', off=24)
    v.dimh(2619, 2806, 850, 'dr.hW', off=24); v.dimv(779, 850, 2806, 'dr.hH', off=22); v.leader(2619, 815, -150, 20, 'ga.handle.x', prefix='x '); v.leader(2700, 800, -60, 90, 'dr.hFlapZ', prefix='플랩 z '); v.leader(2790, 805, 30, 110, 'dr.key', prefix='열쇠 자리 ')
    v.leader(2000, 906, -90, 60, 'dr.zTop', prefix='윗변 z(x 2600) '); v.leader(2100, 270, 40, 50, 'dr.zBot', prefix='아랫변 z '); v.leader(2400, 1290, 60, -34, 'dr.frame', prefix='이중선 간격 ')
    v.leader(2872, 900, 40, -60, 'dr.rearTop', prefix='x '); v.leader(2740, 300, 60, 40, 'dr.rearBot', prefix='x '); v.leader(1556, 300, -70, 40, 'dr.frontBot', prefix='x '); v.leader(1583, 900, -90, -60, 'fw.rearTop', prefix='x ')
    v.leader(2200, 750, 40, -40, 'ga.waist', prefix='허리 z(x 2600) '); v.leader(2200, 392, 40, -40, 'ga.lower', prefix='아래 선 z ')
    t = View(S, M, (110, 1130, 0, 0), (1430, 2980, 430, 930), '평면 (차의 오른쪽 반)', 'plan', grid=100, under=140, scale=0.74)
    for n in ('belt', 'rail', 'dlo_top', 'outline_r', 'outline_f', 'door_front'): poly(t, 'plan', n, INK, 1.7)
    t.leader(2300, 845, 60, -30, 'dr.y', prefix='최대 |y| '); t.leader(2300, 737, -80, 40, 'dr.beltY', prefix='벨트 |y| '); t.dimv(510, 737, 2790, 'dr.tumble', off=30)
    c = View(S, M, (1300, 170, 0, 0), (380, 960, 180, 1400), '단면 x 2200 (반쪽)', None, grid=100, scale=0.42); st = station(2200); full = sorted([q for q in st['points'] if q['z']], key=lambda q: -q['z'])
    for a, b in zip(full, full[1:]): c.dash((a['y'], a['z']), (b['y'], b['z']), INK, 1.6, (7, 4))
    for q in full: c.circle(q['y'], q['z'], 9, BLUE, 1.6, 10); c.note(q['y'] + 16, q['z'] + 10, '%s %d, %d' % (q['name'], q['y'], q['z']), 11, BLUE)
    c.dash((845, 250), (845, 900), SRC_COL['BP-P'], 1, (3, 4)); c.rrect(730, 270, 845, 916, 0, RED, 1.2, dash=True); c.leader(790, 600, -120, 40, 'dr.frameSec', prefix='문 두께·창틀·잼 ')
    photo(S, 'photo_front34_silver_museum.jpg', (840, 150, 1100, 480), 1300, 740, h=330, cap='박물관 차: 손잡이 위에 열쇠 자리')
    table(S, 1570, 1130, 'dr.', 800, extra=('ga.doorF.x', 'ga.doorR.x', 'ga.door.len')); done(S)

# ============================================================================================ 10 mirror
def s10():
    S = sheet(10, 'mirror', '도어 미러 (정면 · 측면 · 평면)', '파일럿 미러는 작고 각지고 낮았다: 하우징 200 × 128, 아랫변이 벨트 높이(916), 둥근 달걀꼴(파일럿은 높이 90, 반폭 842~1030). 리피터 슬롯은 어느 자료에도 없다.')
    f = View(S, M, (110, 180, 0, 0), (640, 1020, 870, 1090), '정면 (왼쪽 미러, 그림 오른쪽이 바깥)', 'front', grid=50, under=170, scale=2.0)
    f.rrect(764, 916, 964, 1044, 40, INK, 2.4); f.line([(700, 945), (764, 950)], INK, 1.6); f.line([(700, 965), (764, 962)], INK, 1.6)
    f.dimh(764, 964, 1044, 'mr.w', off=50); f.dimv(916, 1044, 964, 'mr.h', off=40); f.dimh(700, 764, 916, 'mr.stalk', off=-40); f.dimh(640, 764, 916, 'mr.y0', off=-74, text='|y| 764'); f.dimh(640, 964, 916, 'mr.y1', off=-104, text='|y| 964')
    f.leader(948, 1036, 60, -50, 'mr.r'); f.dimv(870, 916, 640, 'mr.z0', off=30, frm=(640, 764), text='z 916'); f.leader(730, 955, -40, 90, 'mr.stalkZ', prefix='목 z '); f.note(770, 890, '박물관 사진 판독 108은 버림(C6)', 11, GREY)
    s = View(S, M, (110, 720, 0, 0), (1730, 2010, 870, 1090), '측면', 'side', grid=50, under=150, scale=2.0)
    s.rrect(1804, 916, 1932, 1044, 30, INK, 2.0, dash=True); s.dimh(1804, 1932, 1044, 'mr.d', off=30); s.dimv(916, 1044, 1804, 'mr.h', off=-40); s.leader(1916, 1000, 70, -30, 'mr.faceRake', prefix='거울면 기울기 '); s.leader(1868, 916, 60, 60, 'ga.mirror.x', prefix='중심 x ')
    t = View(S, M, (760, 720, 0, 0), (1700, 1980, 690, 1010), '평면 (위 = 바깥)', 'plan', grid=50, under=150, scale=2.0); t.leader(1830, 870, 70, 60, 'mr.sweep', prefix='평면 모양·젖힘 '); t.note(1705, 700, '평면도의 미러는 측면도보다 약 45 mm 앞(C6)', 11, GREY)
    photo(S, 'photo_front34_silver_museum.jpg', (860, 190, 1060, 300), 110, 1250, w=600, cap='박물관 차(왼쪽 미러, 앞에서 봄): 둥근 하우징, 슬롯 없음')
    b = Image.open(REF + 'bp_line_4view_hires.png').convert('RGB').crop((500, 380, 560, 430)); S.paste(b, 760, 1410, w=260, cap='도면 후면: 거울면 쪽')
    y = table(S, 1570, 110, 'mr.', 800, extra=('ga.mirror.x', 'ga.mirror.z', 'ga.mirror.span')); done(S)

# ============================================================================================ 11 rear wing
def s11():
    S = sheet(11, 'rear_wing', '리어 윙 (측면 · 후면 · 평면)', '지주의 옆 윤곽은 측면도, 날개 높이·길이는 후면도·평면도. 날개 단면과 지주의 부푼 단면은 자료가 없다(MISSING, C7).')
    v = View(S, M, (110, 180, 0, 0), (3960, 4640, 950, 1240), '측면', 'side', grid=50, under=120, scale=1.3)
    for z, a, b in ((1030, 4084, 4512), (1100, 4198, 4529), (1170, 4361, 4542)): v.line([(a, z), (b, z)], BLUE, 1.6); v.note(a - 6, z, 'z %d: x %d → %d' % (z, a, b), 11, BLUE, 'rm')
    for id in ('rw.s1', 'rw.s2', 'rw.s3'): S.dims.append(id)
    v.dimv(950, 1190, 4540, 'rw.headZ', off=60, frm=(4540, 4540), text='z 1190'); v.leader(4084, 1030, -30, 70, 'rw.footX0', prefix='발 앞끝 x '); v.leader(4495, 1003, 40, 60, 'rw.footX1', prefix='발 뒤끝 x '); v.leader(4540, 1185, 40, -30, 'rw.headX', prefix='머리 뒤끝 x ')
    v.leader(4400, 1125, -150, -90, 'rw.recess', prefix='오목 '); v.rrect(4312, 1107, 4545, 1154, 0, RED, 1.2, dash=True); v.leader(4430, 1130, 60, -100, 'rw.sec', prefix='날개 단면 ')
    r = View(S, M, (110, 640, 0, 0), (-760, 30, 950, 1240), '후면 (차의 왼쪽 반)', 'rear', grid=50, under=120, scale=1.3)
    r.dimv(1107, 1154, -300, 'rw.t', off=-40); r.dimv(950, 1107, -200, 'rw.z0', off=30, text='z 1107'); r.dimv(950, 1154, -100, 'rw.z1', off=30, text='z 1154'); r.dimh(-586, 0, 1154, 'rw.span', off=40, text='반 586 (전체 1172)')
    r.dimh(-608, -585, 1165, 'rw.tTop', off=36); r.dimh(-655, -560, 1005, 'rw.tFoot', off=-26); r.dimv(1154, 1190, -640, 'rw.lip', off=-40); r.leader(-610, 1080, -70, 40, 'rw.bulge', prefix='부푼 단면 ')
    t = View(S, M, (110, 1100, 0, 0), (3960, 4640, 0, 720), '평면 (차의 오른쪽 반)', 'plan', grid=50, under=120, scale=0.72); t.dimh(4312, 4545, 300, 'rw.chord', off=20); t.dimv(0, 586, 4420, 'rw.span', off=60, text='586')
    photo(S, 'photo_rear34_blue.jpg', (40, 90, 620, 240), 640, 1120, w=840, cap='파란 차: 검은 날개판(변형), 통통한 지주, 트렁크 뒤끝의 보조 제동등. 이 사진의 윙 높이는 카메라 오차(±70)로 쓰지 않는다')
    S.dims.append('rw.stop'); table(S, 1570, 110, 'rw.', 800); done(S)

# ============================================================================================ 12 tail panel
def s12():
    S = sheet(12, 'tail_panel', '테일 패널과 테일램프 (후면 · 측면 · 평면)', '둥근 등 2 + 2가 차체색 하우징 판 위에 얕게 앉는다. 하우징의 뾰족한 구석은 안쪽 위, 바깥 위는 크게 둥글다(C14). 아래 맑은 띠(바깥쪽 주황), 띠 사이 가니시.')
    v = View(S, M, (110, 180, 0, 0), (-820, 40, 620, 980), '후면 (차의 왼쪽 반: 그림 왼쪽이 바깥)', 'rear', grid=50, under=195, scale=1.66); v.centre((0, 620), (0, 980))
    v.line([(-300, 735), (-390, 892), (-400, 902), (-415, 904), (-560, 905), (-620, 898), (-670, 872), (-710, 830), (-735, 785), (-745, 735)], INK, 2.2)
    for y in (-600, -432): v.circle(y, 817, 70, INK, 2.2); v.circle(y, 817, 64, GREY, 1.0, dash=True); v.mark(y, 817, RED, 6)
    v.rrect(-745, 690, -300, 735, 4, INK, 1.8); v.rrect(-300, 690, 0, 735, 0, GREY, 1.2); v.note(-150, 712, '가니시(글자 없음)', 11, GREY, 'mm'); v.line([(-545, 690), (-545, 735)], (220, 120, 0), 1.2); v.note(-640, 712, '주황', 11, (220, 120, 0), 'mm'); v.note(-420, 712, '맑음(후진등)', 11, GREY, 'mm')
    v.dimh(-600, -432, 817, 'tp.pitch', off=-100); v.dimh(-670, -530, 817, 'tp.d', off=-70, frm=(817, 817)); v.dimh(-530, -502, 817, 'tp.gap', off=30); v.dimh(-432, 0, 817, 'tp.yIn', off=120, frm=(817, 620)); v.dimh(-600, 0, 817, 'tp.yOut', off=150, frm=(817, 620))
    v.dimv(620, 817, -800, 'tp.z', off=0, frm=(-600, -800), text='z 817'); v.dimv(735, 904, -300, 'tp.hH', off=90); v.dimv(690, 735, -745, 'tp.sH', off=-30); v.leader(-395, 900, 70, -34, 'tp.rIn', prefix='안쪽 위 R'); v.leader(-715, 850, -40, -70, 'tp.rOut', prefix='바깥 위 R')
    v.leader(-300, 690, 60, 50, 'tp.yInBot', prefix='|y| '); v.leader(-395, 904, -20, -64, 'tp.yInTop', prefix='|y| '); v.leader(-745, 720, -30, 80, 'tp.yOutEnd', prefix='|y| '); v.leader(-560, 700, -40, 100, 'tp.amber', prefix='주황 % '); v.dimh(-300, 0, 690, 'tp.garW', off=-30, text='반 300 (전체 600)')
    v.leader(0, 812, -90, -50, 'tp.emZ', prefix='엠블럼 자리 z '); v.leader(-480, 880, 40, -80, 'tp.depth', prefix='하우징 단 깊이 '); v.leader(-500, 904, -200, -40, 'tp.hTop', prefix='윗변 z ')
    s = View(S, M, (110, 870, 0, 0), (4360, 4700, 620, 1040), '측면', 'side', grid=50, under=140, scale=1.3); s.line([(4472, 994), (4585, 700)], BLUE, 1.4); s.leader(4530, 850, 60, -40, 'tp.rake', prefix='판 기울기 '); s.leader(4500, 838, -80, 40, 'tp.z', prefix='후면도 z ')
    t = View(S, M, (640, 870, 0, 0), (4360, 4700, 0, 800), '평면 (반쪽)', 'plan', grid=50, under=140, scale=0.66)
    photo(S, 'photo_tail_lamp_closeup_silver.jpg', (60, 40, 500, 290), 940, 870, w=560, cap='확대 사진(오른쪽 뒤): 지름 112.5 px, 중심 간격 135 px(기울기 보정) → 간격/지름 1.20')
    photo(S, 'photo_rear34_blue.jpg', (330, 190, 600, 330), 940, 1240, w=560, cap='파란 차(오른쪽): 띠의 바깥쪽이 주황')
    table(S, 1570, 110, 'tp.', 800); done(S)

# ============================================================================================ 13 rear bumper
def s13():
    S = sheet(13, 'rear_bumper', '뒤 범퍼 (후면 · 측면 · 평면)', '단면: 수직 얼굴 → z 505의 가장 나온 선 → 아래가 안으로 말려 든다. 번호판 홈, 왼쪽 아래 배기 주머니와 둥근 팁 둘(차의 왼쪽).')
    v = View(S, M, (60, 190, 0, 0), (-930, 930, 220, 740), '후면 (그림 왼쪽 = 차의 왼쪽)', 'rear', grid=50, under=150, scale=0.79); v.centre((0, 220), (0, 740)); v.note(-925, 725, 'L', 15, RED); v.note(900, 725, 'R', 15, RED)
    v.rrect(-186, 355, 187, 540, 10, INK, 2.0); v.rrect(-165, 362, 165, 528, 4, GREY, 1.2)
    for y in (-449, -333): v.circle(y, 305, 38, INK, 2.0); v.mark(y, 305, RED, 5)
    v.line([(-554, 300), (-540, 350), (-500, 372), (-290, 375), (-250, 350), (-234, 300)], INK, 1.8)
    v.dimh(-186, 187, 540, 'rb.plW', off=30); v.dimv(355, 540, 187, 'rb.plZ1', off=40, text='z 355 → 540'); v.leader(100, 450, 200, -20, 'rb.plStep', prefix='단 깊이 ')
    v.dimh(-554, -234, 375, 'rb.exY1', off=36, text='|y| 234 → 554'); v.leader(-400, 375, 40, -90, 'rb.exZ', prefix='꼭대기 z '); v.dimh(-449, -333, 305, 'rb.t2', off=-70, text='|y| 333 · 449'); S.dims.append('rb.t1'); v.leader(-476, 332, -80, -70, 'rb.tD', prefix='Ø'); v.dimv(220, 305, -449, 'rb.tZ', off=-140, text='z 305')
    v.leader(-700, 505, -40, -60, 'rb.maxZ', prefix='가장 나온 선 z '); v.leader(-650, 475, -60, 80, 'rb.creaseZ2', prefix='둘째 선 z '); v.leader(-760, 600, -30, -70, 'rb.cornerR', prefix='구석 반지름 ')
    s = View(S, M, (60, 790, 0, 0), (3960, 4720, 220, 740), '측면 (단면 윤곽)', 'side', grid=50, under=120, scale=0.9)
    for n in ('tail', 'bumperR_top', 'bumperR_bottom', 'bumperR_up'): poly(s, 'side', n, INK, 1.8)
    s.leader(4648, 560, 30, -90, 'rb.rearX', prefix='x '); s.leader(4590, 440, 50, 30, 'rb.tuckX', prefix='x '); s.dimh(4590, 4648, 440, 'rb.tuck', off=-120); s.leader(4500, 687, -80, -34, 'rb.topZ', prefix='윗 이음 z '); s.leader(4585, 345, 40, 60, 'rb.botZ', prefix='아랫변 z ')
    s.leader(4200, 290, -40, 50, 'rb.sideBot', prefix='옆 아랫변 z '); s.leader(4405, 600, -80, -30, 'rb.seamX', prefix='세로 이음 x '); s.leader(4592, 315, -120, 70, 'rb.tX', prefix='팁 끝 x '); s.leader(4200, 500, -60, -50, 'ga.seamRs.z', prefix='옆 이음 z ')
    t = View(S, M, (800, 790, 0, 0), (3960, 4720, 0, 930), '평면 (반쪽)', 'plan', grid=50, under=120, scale=0.62); poly(t, 'plan', 'tail', INK, 1.8)
    photo(S, 'photo_rear34_blue.jpg', (20, 300, 620, 520), 60, 1300, w=700, cap='파란 차: 팁 둘이 그림 왼쪽 = 차의 왼쪽. 번호판 자리는 광고판')
    table(S, 1570, 110, 'rb.', 800); done(S)

# ============================================================================================ 14 wheels
def s14():
    S = sheet(14, 'wheels', '휠과 타이어 (측면 · 정면 · 뒤 아치)', '타이어 245/45 R17. 순정 17인치 5쌍살. 림 폭·오프셋·피치원은 저장소 밖 공표값이라 확인이 필요하다(SPEC~). 살의 폭과 디시 깊이는 자료 없음.')
    v = View(S, M, (110, 180, 0, 0), (560, 1340, -40, 740), '측면 (앞 왼쪽)', 'side', grid=50, under=175, scale=1.05)
    v.line([(560, 0), (1340, 0)], INK, 2.2); v.centre((951, -30), (951, 730)); v.centre((580, 326), (1320, 326))
    for d, col, dash in ((652, INK, False), (480, INK, False), (432, GREY, True), (418, INK, False), (114.3, BLUE, True), (60, INK, False)): v.circle(951, 326, d / 2, col, 1.8, dash=dash)
    for k in range(5): a = math.radians(90 + 72 * k); v.circle(951 + 57.15 * math.cos(a), 326 + 57.15 * math.sin(a), 11, BLUE, 1.2)
    v.circle(952, 290, 398, BLUE, 1.3, a0=8, a1=172)
    v.dimh(625, 1277, 326, 'wh.tyreD', off=-360, text='Ø652'); v.dimh(711, 1191, 326, 'wh.rimEdge', off=-330, text='Ø480'); v.leader(951 + 216 * .7, 326 + 216 * .7, 150, -120, 'wh.rimD', prefix='림(17인치) Ø'); v.leader(951 - 209 * .7, 326 + 209 * .7, -150, -150, 'wh.rimIn', prefix='안쪽 턱 Ø')
    v.leader(951 + 57, 326, 190, 60, 'wh.pcd', prefix='너트 5구 피치원 Ø'); v.leader(951 - 30, 326, -200, 80, 'wh.cap', prefix='캡 Ø'); v.dimv(0, 326, 600, 'wh.hubZ', off=-20); v.leader(1000, 480, 160, -60, 'wh.spokes', prefix='살: '); v.leader(900, 470, -190, -40, 'wh.spokeW', prefix='살 폭·슬롯·디시 ')
    v.radius(952, 290, 398, 40, 'ga.archF.r', 30, -60); v.leader(780, 330, -150, 150, 'wh.disc', prefix='디스크·캘리퍼 ')
    f = View(S, M, (1010, 180, 0, 0), (540, 960, -40, 740), '정면 (왼쪽 앞바퀴)', 'front', grid=50, under=175, scale=1.05); f.line([(540, 0), (960, 0)], INK, 2.2)
    f.rrect(617.5, 0, 862.5, 652, 40, INK, 1.8); f.centre((740, -30), (740, 730)); f.dimh(617.5, 862.5, 0, 'wh.tyreW', off=-30); f.dimh(540, 740, 652, 'ga.trackF', off=40, text='반 윤거 740'); f.dimh(862.5, 890, 400, 'ga.tyreOut.F', off=60)
    f.leader(740, 326, -120, -200, 'wh.rimW', prefix='림 폭 '); f.leader(770, 326, 60, -230, 'wh.offset', prefix='오프셋 +')
    r = View(S, M, (110, 1080, 0, 0), (3250, 4110, -40, 740), '측면 (뒤 왼쪽)', 'side', grid=50, under=175, scale=0.66); r.line([(3250, 0), (4110, 0)], INK, 2.2); r.circle(3670, 326, 326, INK, 1.4); r.circle(3678, 322, 368, BLUE, 1.3, a0=2, a1=178)
    r.radius(3678, 322, 368, 70, 'ga.archR.r', 40, -50); r.mark(3678, 322, RED, 6); r.dimv(652, 694, 3678, 'ga.arch.gap', off=-120, text='틈 42')
    photo(S, 'photo_front34_silver_museum.jpg', (640, 380, 830, 620), 760, 1080, h=500, cap='박물관 차: 순정 휠(쌍살 5)')
    table(S, 1570, 110, 'wh.', 800, extra=('ga.archF.r', 'ga.archR.r', 'ga.arch.gap', 'ga.flare', 'ga.trackF', 'ga.trackR', 'ga.tyreOut.F', 'ga.tyreOut.R')); done(S)

# ============================================================================================ 15 side skirts
def s15():
    S = sheet(15, 'side_skirts', '사이드 스커트 (측면 · 정면 실루엣 · 단면)', '도면 측면에서 길이와 높이만 읽힌다. 단면(가로 위치, 단 깊이)은 어느 그림에도 없다(MISSING).')
    v = View(S, M, (110, 180, 0, 0), (1200, 3500, 80, 480), '측면', 'side', grid=50, under=120, scale=0.62)
    for n in ('skirt_bottom', 'door_bottom', 'lower_door'): poly(v, 'side', n, INK, 1.8)
    v.dimh(1342, 3306, 330, 'sk.len', off=-170); v.dimv(204, 270, 2200, 'sk.h', off=30); v.leader(1900, 270, -60, -60, 'sk.zTop', prefix='윗선 z '); v.leader(2500, 204, 40, 60, 'sk.zBot', prefix='아랫변 z '); v.leader(2700, 160, 80, 40, 'sk.under', prefix='밑판 선 z ')
    v.leader(2300, 394, 40, -40, 'sk.crease', prefix='캐릭터 라인 z '); v.leader(3220, 230, 40, -70, 'sk.kick', prefix='올라가는 구간 x ')
    f = View(S, M, (110, 560, 0, 0), (680, 960, 80, 480), '정면 실루엣 (왼쪽, 높이는 참고)', 'front', grid=50, under=120, scale=1.5); f.leader(864, 205, -90, -60, 'sk.env', prefix='실루엣 |y| ')
    c = View(S, M, (640, 560, 0, 0), (680, 960, 80, 480), '단면 x 2200: 아는 것은 높이뿐', None, grid=50, scale=1.5)
    for z, n in ((394, '캐릭터 라인'), (270, '문 아랫변'), (204, '스커트 아랫변')): c.line([(700, z), (845, z)], SRC_COL['BP-S'], 1.4); c.note(705, z + 16, '%s z %d' % (n, z), 11, SRC_COL['BP-S'])
    c.dash((845, 100), (845, 470), SRC_COL['BP-P'], 1, (3, 4)); c.note(850, 460, '평면 최대 845', 11, SRC_COL['BP-P']); c.leader(800, 235, -40, 150, 'sk.y', prefix='가로 위치·단 ')
    photo(S, 'photo_front34_silver_museum.jpg', (820, 380, 1180, 520), 110, 1250, w=760, cap='박물관 차: 스커트는 문 아래의 한 단(치수는 못 읽음)')
    table(S, 1570, 110, 'sk.', 800, extra=('ga.sill', 'ga.skirtZ', 'ga.lower')); done(S)

# ============================================================================================ 16 missing + conflicts
def s16():
    S = sheet(16, 'missing_and_conflicts', '없는 자료(요청)와 자료끼리의 충돌', '빨강 = 잴 수 없어 비워 둔 치수. 아래 사진이 오면 채운다. 충돌은 적힌 규칙으로 정했고, 규칙으로도 못 정한 것은 요청 목록에 있다.')
    rows = [(str(i + 1), (a, RED), b, (c, GREY)) for i, (a, b, c) in enumerate(data.MISSING)]
    y = S.table(40, 110, [('#', 34), ('필요한 사진·각도', 520), ('그것으로 채울 치수', 700), ('치수 id', 300)], rows, 13.5, 26)
    S.text(40, y + 16, '충돌과 결정 규칙', 18); rows = [(k, a, (b, BLUE), (c, GREY)) for k, (a, b, c) in data.C.items()]
    def clip(s, w, sz=12):
        while S.tw(s, sz) > w: s = s[:-2]
        return s
    rows = [(k, clip(a, 170), (clip(b[0], 880), BLUE), (clip(c[0], 1160), GREY)) for k, a, b, c in rows]
    S.table(40, y + 46, [('#', 46), ('무엇', 180), ('값', 890), ('결정 규칙', 1180)], rows, 12, 24)
    ks = [k for k, e in M.items() if e['v'] is None]; S.text(40, 1090, 'MISSING으로 둔 치수 %d개' % len(ks), 18); h = (len(ks) + 1) // 2
    for j, part in enumerate((ks[:h], ks[h:])): S.table(40 + j * 1170, 1120, [('id', 120), ('치수', 300), ('메모', 730)], [((k, RED), M[k]['label'], (clip(M[k]['note'], 720), GREY)) for k in part], 12, 22)
    for k in ks: S.dims.append(k)
    done(S)

ALL = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16]
if __name__ == '__main__':
    write_refs(); pick = [int(a) for a in sys.argv[1:]]
    for i, f in enumerate(ALL, 1):
        if not pick or i in pick: f()
    if not pick:
        # the numbers, and the contact sheet
        def kind(s):
            t = s.split('+')
            if s in ('MISSING', 'SPEC', 'SPEC~'): return s
            if all(x.startswith('PH') for x in t): return 'photo'
            if all(x.startswith('BP') for x in t): return t[0] if len(t) == 1 else 'BP (two views)'
            return 'BP + photo'
        cnt = {}; det = {}
        for e in M.values(): cnt[kind(e['src'])] = cnt.get(kind(e['src']), 0) + 1; det[e['src']] = det.get(e['src'], 0) + 1
        # MISSING rows keep their tag; a generic fallback measured on a reference coupe (docs/drawings/generic_coupe.json) is attached
        try: GEN = json.load(open('docs/drawings/generic_coupe.json'))
        except OSError: GEN = dict(values={}, n33_fallback={})
        def gen(k): return {g: GEN['values'][g] for g in GEN['n33_fallback'].get(k, []) if g in GEN['values']}
        json.dump(dict(frame='mm; x from the nose back (front wheel centre 950), y from the centre line (+y = the car\'s left), z up', sources='see tools/drawings/n33/data.py', counts=cnt, counts_by_tag=det,
                       sheets=SHEETS, measures={k: dict({a: b for a, b in e.items() if b not in ('', None) or a == 'v'}, **({'generic': gen(k)} if gen(k) else {})) for k, e in M.items()},
                       conflicts={k: dict(what=a, values=b, rule=c) for k, (a, b, c) in data.C.items()}, missing=[dict(photo=a, fills=b, ids=c) for a, b, c in data.MISSING]), open(OUT + 'dims.json', 'w'), ensure_ascii=False, indent=1)
        th = [Image.open(OUT + s['file']).resize((600, 425), Image.LANCZOS) for s in SHEETS]; c = Image.new('RGB', (4 * 610 + 10, 4 * 435 + 10), (120, 124, 130))
        for i, t in enumerate(th): c.paste(t, (10 + (i % 4) * 610, 10 + (i // 4) * 435))
        c.save(OUT + 'sheets_overview.png', optimize=True); print('counts', cnt, 'total', len(M)); print(det)
