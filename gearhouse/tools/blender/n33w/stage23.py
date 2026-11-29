# Stages 2 and 3 (run inside build.py): door assemblies, the body's jambs, closed pillars and roof; then glass with
# seals and the lamp and grille recesses.
DOOR_T, JAMB_LIP, HEAD_T, FRAME_W, FRAME_T = 115.0, 18.0, 28.0, 24.0, 32.0
INB = lambda v: Vector((0, -1, 0))
# ---- the door: outer skin (with its rear frame leg), shut faces all round, inner skin as the door card's shell
door = take(G.faces('door', 'doorFrame'), 'paint', G.bm); L = mat_layer(door)
shrink(door, list(door.faces), GAP)
car.lines += [dict(kind='door', part='door', mirror='pair', pts=q, closed=c) for q, c in CL.outline(door)]
solid(door, DOOR_T, 'interior_door', 'paint', direction=INB)
# its window frame: the band round the glass opening, a real section (FRAME_W wide, FRAME_T deep); glass in it with a weatherstrip
g1, frame = glass_and_seal(G.faces('doorGlass'), seal=FRAME_W, recess=0.0, thick=0.0, seal_mat='trim_black', src=G.bm); shrink(frame, list(frame.faces), 0.0)
fr_outer = {v: v.co.copy() for v in frame.verts}
solid(frame, FRAME_T, 'trim_black', 'trim_black'); join(door, frame)
dglass, dseal = glass_and_seal(list(g1.faces), seal=7.0, recess=7.0, thick=4.0, src=g1)
car.add('door', door, 'door', 'pair'); dg = dglass; join(dg, dseal); car.add('doorGlass', dg, 'door', 'pair')
# the door's opening is the frame's outer edge less the gap: pull the frame in by the gap at the body side
# ---- the body: jambs round the door opening (pillar faces, sill step, rail), with the seal's seat
body = car.parts['body']['bm']; body.normal_update()
def in_door(e):
    m = (e.verts[0].co + e.verts[1].co) / 2; return 1480 < m.x < 2920 and m.y > 500 and 250 < m.z < 1310 and not centre(e)
flange(body, DOOR_T, 'paint', in_door, direction=INB, lip=JAMB_LIP, lip_mat='rubber')
# the hinge pillar's face behind the wing's rear edge (the wing is its own panel, so the body needs its own face there)
iSB = I('screenFoot'); Lb = mat_layer(body); col = [P[iSB][j] for j in range(6, 12)]
for a, b in zip(col, col[1:]):
    q = [body.verts.new((a[0] + GAP, a[1] - 2, a[2])), body.verts.new((b[0] + GAP, b[1] - 2, b[2])), body.verts.new((b[0] + GAP, b[1] - DOOR_T, b[2])), body.verts.new((a[0] + GAP, a[1] - DOOR_T, a[2]))]
    f = body.faces.new(q); f.normal_update()
    if f.normal.x < 0: f.normal_flip()
    f[Lb] = b'paint'; f.smooth = True
    q2 = [body.verts.new((a[0] + GAP, a[1] - DOOR_T, a[2])), body.verts.new((b[0] + GAP, b[1] - DOOR_T, b[2])), body.verts.new((b[0] + GAP + JAMB_LIP, b[1] - DOOR_T, b[2])), body.verts.new((a[0] + GAP + JAMB_LIP, a[1] - DOOR_T, a[2]))]
    f = body.faces.new(q2); f.normal_update()
    if f.normal.y < 0: f.normal_flip()
    f[Lb] = b'rubber'; f.smooth = True
# ---- pillars and roof as closed volumes: an inner trim skin HEAD_T under the outer one; the returns at each glass
#      opening (stage 3) and the door's jamb close the sections between them
_gp = np.array([v.co[:] for f in G.faces('windscreen', 'backlight', 'quarterGlass') for v in f.verts])
def in_glass(e):          # the body's edges round a fixed pane (the pane's own edge is the panel gap away)
    return not centre(e) and all(np.min(((_gp - np.array(v.co[:])) ** 2).sum(1)) < 30.0 for v in e.verts)
flange(body, HEAD_T, 'paint', in_glass)
green = take(G.faces('roof', 'pillarA', 'pillarB', 'pillarC', 'rail'), 'interior_head'); green.normal_update()
for v in green.verts: v.co -= v.normal * HEAD_T
for f in green.faces: f.normal_flip()
join(body, green)
# ---- the opening panels' inner skins (a closed lid: outer skin, edge, inner skin)
for nm in ('bonnet', 'boot'):
    b = take(G.faces(*(['bonnet'] if nm == 'bonnet' else ['boot', 'bootRear'])), 'paint', G.bm); shrink(b, list(b.faces), GAP, not_centre); solid(b, 16.0, 'paint', 'paint', rim_pred=not_centre); car.add(nm, b, nm, 'weld')
if STAGE == 2:
    for nm, tg, mr in (('windscreen', 'windscreen', 'weld'), ('backlight', 'backlight', 'weld'), ('quarterGlass', 'quarterGlass', 'pair')): car.add(nm, take(G.faces(tg), 'glass', G.bm), '', mr)
    car.add('nose', take(G.faces('grille', 'lampF'), 'lamp_house'))
else:
    # ---- stage 3: fixed glass in its openings (seal band down to a sunk pane), the lamp and grille recesses
    for nm, tg, mr, sw in (('windscreen', 'windscreen', 'weld', 16.0), ('backlight', 'backlight', 'weld', 16.0), ('quarterGlass', 'quarterGlass', 'pair', 12.0)):
        g, s = glass_and_seal(G.faces(tg), seal=sw, recess=5.0, thick=4.0, e_pred=not_centre, src=G.bm); join(g, s); car.add(nm, g, '', mr)
    if STAGE < 5:
        lamp, rimL = glass_and_seal(G.faces('lampF'), seal=9.0, recess=16.0, thick=0.0, glass='lamp_lens', seal_mat='lamp_house'); join(lamp, rimL); car.add('lampF', lamp, '', 'pair')
        gr, rimG = glass_and_seal(G.faces('grille'), seal=9.0, recess=30.0, thick=0.0, glass='mesh', seal_mat='trim_black', e_pred=not_centre); join(gr, rimG); car.add('grille', gr, '', 'weld')
        # the tail lamps' recess: the lamp panel's faces sunk in a dark surround (the lamps themselves are a later stage)
        tl, rimT = glass_and_seal([f for f in G.faces('tail') if f.calc_center_median().z > 700 and f.calc_center_median().z < 925], seal=10.0, recess=10.0, thick=0.0, glass='lamp_house', seal_mat='trim_black'); join(tl, rimT); car.add('tailLampRecess', tl, '', 'pair')
        car.meta['openings'] = dict(lampF='recess 16 mm, lens placeholder', grille='recess 30 mm, mesh placeholder', tailLamp='recess 10 mm', bumper='shape only')
car.meta['door'] = dict(thickness=DOOR_T, frame=dict(width=FRAME_W, depth=FRAME_T), jamb_lip=JAMB_LIP, headliner_gap=HEAD_T)
