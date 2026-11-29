// The large saloon's interior (docs/systems/119 K2), assembled by the cabin's anchors as the other cars' are
// (render/car/interior) and built with the same tools, so the needles, the wheel, the driver and the controls hang on
// the same bones. What the references show (docs/reference/kremlin/interior: the two rear seat photographs and the
// picture of the car with its doors open) is the saloon's own, made here:
//   the front seats   broad and flat, a separate head restraint on two posts
//   the rear bench    one cushion and one back across the car, an outer place each side of the folding armrest's
//                     middle section, three head restraints (the middle one smaller)
//   the centre        a stack standing proud of the dash with the display high in it between two bright uprights,
//                     running down into a wide console between the seats; the console's box and its rear end's panel
//   the doors' trim   an armrest, a strip under the glass (the formal trim's wood, the sporting one's dark metal), the
//                     bright inner handle; laid on the body's own door cards and named as they are, so they swing with the doors
//   the wheel         four spokes round a round boss (the logo's slot is the boss's face)
// and the front cabin's photograph (dash_royal_grey_rhd.jpg: the formal trim, right-hand drive, in grey; here in black):
//   the dash          a flat dark pad to the screen's foot with a low wide brow over the instruments, a finish band under
//                     its lip from the stack to the passenger's door (wood on the formal trim) with the vent at its end,
//                     the driver's vent in its own finish bezel, the lower face with the glove box's lid and the knee
//                     panel's two round switches; the trims on the screen's pillars
// What they do not show is the system's common set: the pedals, the handbrake's lever. Right-hand drive, as the
// photographs show and as the game's other right-hand car is built (docs/systems/118: the rig takes the side from the cabin).
import type { Mesh, V } from '../mesh';
import { InteriorBuild, leaning, at, add, sub, mul, unit, cross, dir, ring, type Frame } from '../interior/build';
import { SEGS, CONTROLS, HAND_HOME, type CabinRig, type Control } from '../interior/rig';
import { TRIMS, type CabinAnchors, type Trim, type TrimName } from '../interior/anchors';
import { gaugeSet, DASH_GLOW, type DialBone, type DialRig, type GaugeCar, type GaugeFace } from '../interior/gauges';
import { handbrake, pedals, driver } from '../interior/parts';

/** the cabin read off the shell (render/car/s180/cage.ts): the screen's foot at x 1285 on the centre line and 1345 at the
 *  glass's corner (z 1010 .. 1030), its top at 2000 .. 2078, 1396; the doors' skin 890 from the middle at the elbow (the
 *  body's own card stands 40 inside it), the belt at 1000; the front door 1355 .. 2490, the rear door to the rear arch;
 *  the back window's foot at 4270, 1105; the sill's foot at 210 */
export const S180_CABIN: CabinAnchors = { side: -1, floorZ: 265, dashX: 1730, dashTopZ: 985, screenFoot: [1345, 1010], screenTop: [2078, 1392], screenHalf: [700, 545], wheel: [1930, -380, 900], rake: 22,
  hip: [2330, -380, 560], recline: 23, half: 838, doorX: [1360, 2490], sillZ: 420, beltZ: 1000, tunnelHalf: 130, tunnelZ: 400, rearX: 3320, shelfZ: 1000, roofZ: 1420, roofHalf: 545,
  doorIn: [[420, 838], [520, 842], [690, 841], [850, 832], [940, 796], [1000, 760]], doorLean: 30, wellX: 3300, rearHalf: 640,
  cowl: [[0, 1292], [340, 1298], [545, 1324], [700, 1352], [760, 1368]],
  rear: { seatX: [2880, 3360], backTop: [3600, 1010], shelf: [4230, 1095, 600] } };

export interface KremlinCabinOpts { cabin?: CabinAnchors; /** the trim's own finish: the formal one's wood strips, the sporting one's dark metal */ trim?: 'tsar' | 'olympic'; /** the leather's colour (black as the user chose) */ colour?: TrimName | Trim; driver?: boolean; gauges?: GaugeCar; length?: number; helmet?: string; suit?: string; gloves?: string }
const WORLD: Frame = { o: [0, 0, 0], x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }, RAD = Math.PI / 180;
const whole = (h: [number, number][]): [number, number][] => [...h, ...h.slice(1, -1).reverse().map(([a, c]) => [-a, c] as [number, number])];


/** the finish of the bright panels by trim: the formal one's dark burr wood, the sporting one's dark metal */
const finish = (trim: 'tsar' | 'olympic'): [string, number, 'wood' | 'metal'] => trim === 'tsar' ? ['#4a3526', 0.7, 'wood'] : ['#2c2e33', 0.5, 'metal'];
/** the lining of the roof and the pillars (the photographs' pale cloth, a grey with the black leather) */
const LINING = '#7b7c80', DARK = '#141416';
/** the screen's foot at a half width (the cowl's bow), the car's x */
const cowlX = (A: CabinAnchors, y: number): number => { const C = A.cowl; if (!C) return A.screenFoot[0]; const q = Math.abs(y); for (let i = 1; i < C.length; i++) if (q <= C[i]![0]) { const [y0, x0] = C[i - 1]!, [y1, x1] = C[i]!; return x0 + (x1 - x0) * (q - y0) / (y1 - y0); } return C[C.length - 1]![1]; };
/** the instruments' place in the dash (the dash's frame: x back from its face, z up from its top): the pocket's two
 *  sides, its floor and the brow's reach over it */
const POCKET = { half: 214, foot: -132, back: -60, brow: 250, rise: 62, reach: 84 } as const;
/** the brow's height over the dash's top and its rear edge's reach at `t` (-1 .. 1 across it): its ends come down past
 *  the lip to the band, so the instruments' opening is a lens with a pointed corner each side (the photograph) */
const brow = (t: number): [number, number] => [POCKET.rise * (1 - t * t) - 30 * t ** 6, 8 + POCKET.reach * (1 - t * t)];

/** the dash (the front cabin's photograph): the pad from the screen's foot back to a rolled lip, flat; under the lip a
 *  band set back (its finish laid on it from the stack to the passenger's door), the lower face, the knee's edge. Before
 *  the driver the band gives way to the instruments' pocket under a low brow as wide as the wheel. The instruments' dark
 *  panel stands in the pocket tipped to the eyes; `dials` puts the dials on it */
function dashboard(b: InteriorBuild, A: CabinAnchors, T: Trim, trim: 'tsar' | 'olympic'): { f: Frame; panel: (y: number, z: number, lift?: number) => V; N: V; U: V } { const f: Frame = { o: [A.dashX, 0, A.dashTopZ], x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }, hw = (A.doorIn ? A.doorIn[A.doorIn.length - 1]![1] : A.half) - 18, s = A.side, wy = A.wheel[1], K = POCKET;
  const cz = A.screenFoot[1] - A.dashTopZ, ys = [-hw, wy - K.half - 10, wy - K.half, wy, wy + K.half, wy + K.half + 10, 0, 160, 420, hw].map(y => s < 0 ? y : -y).sort((a, c) => a - c);
  const prof = (y: number): V[] => { const cx = cowlX(A, y) - A.dashX, pk = Math.abs(y - wy) <= K.half + 1, top = cz + 7 * (1 - (y / hw) ** 2);
    const P: [number, number][] = pk ? [[cx, top], [-60, 10], [K.back, 6], [K.back, -14], [K.back, -44], [K.back, -50], [K.back, K.foot], [10, K.foot - 6], [20, -225], [-4, -310], [-130, -340], [cx, -340]]
      : [[cx, top], [-60, 10], [-6, 4], [8, -12], [6, -32], [-6, -38], [-6, -100], [10, -108], [20, -225], [-4, -310], [-130, -340], [cx, -340]];
    return P.map(([x, z]) => [x, y, z] as V); };
  b.frame(f).onBone(0).part('dash', T.dash, 0.18, 'leather').loft(ys.map(prof));
  // the seam of the pad's lip, and the screen's foot: the demister's slot a line along the glass, a slatted grille in each corner
  b.line('trim', [[7, -hw, -33], [7, wy - K.half - 10, -33]], { w: 0.7 }).line('trim', [[7, wy + K.half + 10, -33], [7, hw, -33]], { w: 0.7 });
  b.line('trim', [-hw + 70, -420, 0, 420, hw - 70].map(y => [cowlX(A, y) - A.dashX + 46, y, cz + 2 + 6 * (1 - (y / hw) ** 2)] as V), { w: 0.8 });
  b.part('dashVent', DARK, 0.2); for (const sg of [-1, 1]) { const y = sg * (hw - 96), x = cowlX(A, y) - A.dashX + 96; b.plate([x, y, cz * 0.6 + 6], [0, -1, 0], [-1, 0, 0], [0.08, 0, 1], 120, 44, 3, 'vent'); }
  // the brow over the instruments: a low arch as wide as the wheel, its rear edge bowed toward the driver
  b.part('dashBinnacle', T.dash, 0.18, 'leather').loft([-1, -0.8, -0.45, 0, 0.45, 0.8, 1].map(t => { const [h, xr] = brow(t), y = wy + t * K.brow; return ([[-250, 20], [xr - 56, Math.max(12, 12 + h)], [xr, 5 + h], [xr - 5, h - 9], [K.back - 1, h - 12], [K.back - 1, Math.min(4, h - 14)]] as const).map(([x, z]) => [x, y, z] as V); }));
  // the instruments' panel: dark, tipped to the eyes, its top under the brow
  const U = unit([-36, 0, 150] as V), N = unit([150, 0, 36] as V), panel = (y: number, z: number, lift = 0): V => add([-20 + (z - K.foot) * (-36 / 150), y, z], mul(N, lift));
  b.part('gaugePanel', '#0b0b0d', 0.25).fan(panel(wy, -60), [panel(wy + K.half - 1, K.foot), panel(wy - K.half + 1, K.foot), ...[-0.86, -0.45, 0, 0.45, 0.86].map(t => panel(wy + t * K.brow, brow(t)[0] - 12))], N);
  // the finish band under the lip (the passenger's side, from the stack to the door) with the vent at its end; the driver's vent in its own bezel
  const F = finish(trim), R: V = [0, -1, 0], Uz: V = [0, 0, 1], Nx: V = [1, 0, 0], py = (y: number) => -s * y;
  b.part('dashBand', ...F).box(-6, -1, Math.min(py(152), py(hw - 4)), Math.max(py(152), py(hw - 4)), -98, -40);
  b.part('dashVent', DARK, 0.2).plate([2, py(hw - 86), -69], R, Uz, Nx, 118, 44, 3, 'vent');
  const dv = s * (hw - 84); b.part('dashBand', ...F).box(-6, 9, dv - 84, dv + 84, -126, -40); b.part('dashVent', DARK, 0.2).plate([12, dv + s * 8, -83], R, Uz, Nx, 128, 58, 3, 'vent');
  // the lower face: the glove box's lid before the passenger; on the knee panel beside the column the two round switches (the starter's button, the mirrors' knob)
  b.line('trim', [[19, py(250), -136], [19, py(hw - 60), -136], [21, py(hw - 60), -252], [21, py(250), -252]], { closed: true, w: 0.7 });
  b.part('dashStart', '#b9bcc1', 0.6, 'metal').turn([14, wy + s * 205, -240], [1, 0, 0], [[0, 24], [8, 24], [10, 17], [10, 0]], 8); b.part('dashSwitches', DARK, 0.3).turn([12, wy + s * 290, -196], [1, 0, 0], [[0, 22], [9, 20], [9, 0]], 8);
  // the trims on the screen's pillars, from the dash's corner to the roof
  b.frame(WORLD).part('cabinPillarA', LINING, 0.1); for (const sg of [-1, 1]) b.slab([A.screenFoot[0] + 40, sg * (A.screenHalf[0] + 34), A.screenFoot[1] + 6], [A.screenTop[0] + 30, sg * (A.screenHalf[1] + 28), A.screenTop[1] - 4], [1, 0, 0.3], 96, 44, 80);
  return { f, panel, N, U }; }

/** the dials on the instruments' panel (the photograph: three round dials, the large speedometer in the middle before
 *  the wheel's centre, the rev counter at its left and the fuel and the water's dial at its right, each overlapped a
 *  little by the middle one): a flat face carrying its picture (it glows at night: docs/systems/127 §5), no bezel but
 *  the picture's own bright ring, a thin red needle on its bone */
function dialFaces(b: InteriorBuild, A: CabinAnchors, D: { f: Frame; panel: (y: number, z: number, lift?: number) => V; N: V; U: V }, faces: GaugeFace[]): DialBone[] { const wy = A.wheel[1], R: V = [0, -1, 0], out: DialBone[] = [], ys = [wy + 108, wy, wy - 102], zs = [-64, -52, -66]; let bone = 0;
  b.frame(D.f).onBone(0);
  faces.forEach((F, i) => { const y = ys[i]!, z = zs[i]!, c = D.panel(y, z, i === 1 ? 4 : 2), seg = 14;
    b.onBone(0).part(`gaugeFace${i}`, '#0c0c0e', 0.3).fan(c, ring(c, [0, 1, 0], D.U, F.R, seg), D.N).paint(F.region, c, R, D.U, F.R * 2 / 0.985, F.R * 2 / 0.985);
    for (const sc of F.scales) { bone++; const pv = add(add(c, mul(R, sc.c[0] * F.R)), add(mul(D.U, sc.c[1] * F.R), mul(D.N, 3))), a = sc.a0 * RAD, d = add(mul(R, Math.sin(a)), mul(D.U, Math.cos(a))), q = add(mul(R, Math.cos(a)), mul(D.U, -Math.sin(a))), L = sc.r * F.R * 0.97, w = 3.6;
      b.onBone(bone).part(`gaugeNeedle_${sc.id}`, '#ff3a1c', 0.3).panel([[add(pv, add(mul(d, -L * 0.12), mul(q, w / 2))), add(pv, add(mul(d, L), mul(q, 0.8)))], [add(pv, add(mul(d, -L * 0.12), mul(q, -w / 2))), add(pv, add(mul(d, L), mul(q, -0.8)))]], D.N);
      b.part(`gaugeHub_${sc.id}`, '#0a0a0b', 0.5).fan(add(pv, mul(D.N, 1.5)), ring(add(pv, mul(D.N, 1.5)), [0, 1, 0], D.U, F.R * 0.1, 6), D.N);
      out.push({ id: sc.id, bone, pivot: at(D.f, pv), right: unit(dir(D.f, R)), up: unit(dir(D.f, D.U)), min: sc.min, max: sc.max, a0: sc.a0, a1: sc.a1, rest: sc.rest, tau: sc.tau }); } });
  b.onBone(0); return out; }

/** a front seat (the frame's origin the hip point; x back, y left, z up): a broad cushion and back with low sides, the
 *  head restraint apart on its posts (both rear seat photographs show the front seats' backs so) */
function seat(b: InteriorBuild, f: Frame, name: string, T: Trim, recline: number, floorDz: number): void { const th = recline * RAD;
  const cushion = [[-470, -92, -178, 6, 258, 176], [-420, -70, -205, 18, 266, 180], [-60, -92, -210, 28, 266, 180], [110, -108, -205, 18, 256, 176]];
  b.frame(f).part(name, T.seat, 0.22, 'leather').loft(cushion.map(([x, zc, zb, bol, hw, pw]) => whole([[0, zc!], [pw!, zc!], [hw! - 50, zc! + bol! * 0.5], [hw! - 22, zc! + bol!], [hw!, zc! + bol! * 0.5], [hw! + 4, Math.max(zb! + 20, zc! - 45)], [hw! - 12, zb!], [0, zb!]]).map(([y, z]) => [x!, y, z] as V)));
  const U: V = [Math.sin(th), 0, Math.cos(th)], Bk: V = [Math.cos(th), 0, -Math.sin(th)], pv: V = [70, 0, -125], P = (s: number, y: number, d: number): V => add(add(pv, mul(U, s)), add([0, y, 0], mul(Bk, d)));
  const back = [[0, 256, 20, 124, 176], [140, 264, 40, 126, 176], [420, 262, 34, 112, 172], [600, 246, 18, 94, 150], [668, 214, 4, 78, 110]];
  b.loft(back.map(([s, hw, bol, t, pw]) => whole([[0, 0], [pw!, 0], [hw! - 50, -bol! * 0.5], [hw! - 22, -bol!], [hw!, -bol! * 0.4], [hw!, t! * 0.55], [hw! - 45, t!], [0, t!]]).map(([y, d]) => P(s!, y, d))));
  // the seams of the middle panels (the cushion's and the back's), the map pocket's edge on the back's rear
  b.line('trim', [P(150, 176, -2), P(590, 150, -2), P(590, -150, -2), P(150, -176, -2)], { w: 0.7 }).line('trim', [[-420, 180, -68], [80, 176, -100]], { w: 0.7 }).line('trim', [[-420, -180, -68], [80, -176, -100]], { w: 0.7 }).line('trim', [P(330, 190, 114), P(330, -190, 114)], { w: 0.7 });
  const hr = (s: number, k: number): V[] => ([[128, 14], [128, 84], [96, 104], [-96, 104], [-128, 84], [-128, 14], [-96, -2], [96, -2]] as const).map(([y, d]) => P(s, y * k, 8 + d * k));
  b.part(`${name}Head`, T.seat, 0.22, 'leather').loft([hr(716, 0.86), hr(756, 1), hr(860, 1), hr(896, 0.8)]);
  b.part(`${name}Rail`, T.metal, 0.5); for (const y of [-70, 70]) b.slab(P(650, y, 50), P(722, y, 56), [0, 1, 0], 12, 12);
  for (const y of [-190, 190]) b.box(-400, 70, y - 16, y + 16, floorDz, -203); }

/** the rear bench (car mm; the two rear seat photographs): the cushion across the car with a dished place each side and
 *  the middle a little proud, the back leaning to its top under the back window with the folding armrest's section in its
 *  middle (its seams drawn), three head restraints, the shelf behind to the window's foot */
function rearBench(b: InteriorBuild, A: CabinAnchors, T: Trim): void { const R = A.rear!, [x0, x1] = R.seatX, [bx, bz] = R.backTop, [sx, sz, sh] = R.shelf, hr = A.rearHalf ?? A.half, fz = A.floorZ, zc = A.floorZ + 250, am = 118;
  b.frame(WORLD);
  // across the car: the outer edge, the outer place's side roll, its dished middle, the middle section's edge and top
  const across = (z: number, roll: number, mid: number): [number, number][] => whole([[0, z + mid], [am - 14, z + mid], [am + 14, z], [hr - 110, z], [hr - 46, z + roll], [hr - 8, z + roll * 0.6]]);
  const cush: [number, number, number, number][] = [[x0, zc - 62, 0, 0], [x0 + 34, zc + 6, 12, 8], [x0 + 250, zc, 22, 14], [x1 + 40, zc - 34, 10, 6]];
  b.part('seatRear', T.seat, 0.22, 'leather').loft(cush.map(([x, z, roll, mid]) => [...across(z, roll, mid).map(([y, zz]) => [x, y, zz] as V), [x, -hr + 8, fz + 60] as V, [x, hr - 8, fz + 60] as V]));
  const foot: V = [x1 - 10, 0, zc - 20], top: V = [bx, 0, bz], L = Math.hypot(top[0] - foot[0], top[2] - foot[2]), U = unit(sub(top, foot)), Bk: V = [U[2], 0, -U[0]], P = (t: number, y: number, d: number): V => add(add(foot, mul(U, t * L)), add([0, y, 0], mul(Bk, d)));
  const backS: [number, number, number, number][] = [[0, 8, 4, 100], [0.14, 24, 10, 104], [0.6, 26, 12, 92], [0.92, 14, 8, 70], [1, 0, 0, 44]];
  b.loft(backS.map(([t, roll, mid, th]) => [...across(0, roll, mid).map(([y, d]) => P(t, y, -d)), P(t, -hr + 8, th), P(t, hr - 8, th)]));
  b.line('trim', [P(0.1, am, -12), P(0.9, am, -12)], { w: 0.8 }).line('trim', [P(0.1, -am, -12), P(0.9, -am, -12)], { w: 0.8 }).line('trim', [P(0.46, am, -12), P(0.46, -am, -12)], { w: 0.8 });
  for (const sg of [-1, 1]) b.line('trim', [[x0 + 40, sg * am, zc + 16], [x1, sg * am, zc + 2]], { w: 0.8 });
  // the head restraints: the outer ones over the places, the middle one smaller
  for (const [y, k] of [[-(hr + am) / 2 + 20, 1], [0, 0.8], [(hr + am) / 2 - 20, 1]] as const) b.part('seatRearHead', T.seat, 0.22, 'leather').loft([[1.03, 0.9], [1.1, 1], [1.26, 1], [1.31, 0.8]].map(([t, w]) => ([[120, 4], [120, 70], [-120, 70], [-120, 4]] as const).map(([dy, d]) => P(t! * (k < 1 ? 0.97 : 1), y + dy * k * w!, d * w! + 14))));
  // the shelf to the window's foot, and the wall under the cushion's front
  b.part('cabinShelf', T.tunnel, 0.1).loft([[bx + 30, hr, bz - 4], [(bx + sx) / 2, (hr + sh) / 2 + 8, (bz + sz) / 2], [sx, sh, sz]].map(([x, h, z]) => [[x!, -h!, z!], [x!, h!, z!], [x!, h!, z! - 24], [x!, -h!, z! - 24]] as V[]));
  b.part('cabinRear', T.carpet, 0.05).box(x1 + 40, bx + 40, -hr, hr, fz, zc - 60); }

/** the floor, the wall under the dash, the sills' carpet, and the trim on the body's sides behind the rear doors */
function floor(b: InteriorBuild, A: CabinAnchors, T: Trim): void { const x0 = A.screenFoot[0], h = A.half, xr = A.rear!.seatX[0];
  b.frame(WORLD).part('cabinFloor', T.carpet, 0.05).box(x0, xr + 40, -h, h, A.floorZ - 14, A.floorZ);
  b.part('cabinFirewall', T.carpet, 0.05).loft([[[x0 - 12, -h, A.floorZ], [x0 - 12, h, A.floorZ], [x0 - 12, h, A.dashTopZ - 200], [x0 - 12, -h, A.dashTopZ - 200]], [[x0 + 90, -h, A.floorZ], [x0 + 90, h, A.floorZ], [x0 + 8, h, A.dashTopZ - 200], [x0 + 8, -h, A.dashTopZ - 200]]]);
  for (const sg of [-1, 1]) { b.part(sg > 0 ? 'cabinSillL' : 'cabinSillR', T.carpet, 0.05).box(x0, A.wellX ?? xr, sg * (h - 34), sg * h, A.floorZ, A.sillZ);
    const hr = A.rearHalf ?? h, [bx] = A.rear!.backTop; b.part(sg > 0 ? 'cabinQuarterL' : 'cabinQuarterR', T.door, 0.15, 'leather').panel([[[A.wellX ?? xr, sg * h, A.sillZ], [A.wellX ?? xr, sg * (h - 8), A.beltZ - 40]], [[bx + 60, sg * hr, A.sillZ], [bx + 60, sg * (hr - 40), A.beltZ]]], [0, -sg, 0]); } }

/** the centre (the doors-open picture): the stack standing proud of the dash's face, the display high in it between two
 *  bright uprights, the heater's and the radio's panels under it; the wide console from its foot back between the
 *  seats, the selector's plate, the box with its lid at the elbow's height, the panel on its rear end */
function centre(b: InteriorBuild, A: CabinAnchors, T: Trim, bone: number): { pivot: V; knob: V } { const f: Frame = { o: [A.dashX, 0, A.dashTopZ], x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }, sw = 150, sx = 60, R: V = [0, -1, 0], Uz: V = [0, 0, 1], N: V = [1, 0, 0];
  const th = A.tunnelHalf, cz = A.tunnelZ + 70, kx = A.hip[0] - 360, bx0 = A.hip[0] - 150, bx1 = A.rear!.seatX[0] - 150, lid = A.hip[2] + 150, foot = A.dashTopZ - 318;
  b.frame(f).onBone(0).part('dashStack', '#1c1c1f', 0.15).loft([-sw, sw].map(y => ([[12, -26], [sx - 6, -30], [sx, -42], [sx + 26, -318], [12, -330]] as const).map(([x, z]) => [x, y, z] as V)));
  b.part('dashStackTrim', '#b9bcc1', 0.6, 'metal'); for (const sg of [-1, 1]) b.box(sx - 1, sx + 5, sg * 96 - 14, sg * 96 + 14, -140, -50);
  b.part('dashRadio', '#1d5c48', 0.5).box(sx - 1, sx + 4, -78, 78, -138, -52);                       // the display (it glows at night in its own green)
  b.part('dashClimate', '#141416', 0.2).plate([sx + 12, 0, -186], R, Uz, unit([1, 0, 0.09]), 232, 62, 4, 'climate');
  b.part('dashRadio', '#141416', 0.2).plate([sx + 19, 0, -258], R, Uz, unit([1, 0, 0.09]), 232, 60, 4, 'radio');
  // the tunnel under it all, then the console: wide, level, its top the finish panel
  const sec = (x: number, top: number, hw: number): V[] => [[x, -hw, A.floorZ], [x, -hw + 14, top], [x, hw - 14, top], [x, hw, A.floorZ]];
  b.frame(WORLD).part('tunnel', T.tunnel, 0.12).loft([sec(A.screenFoot[0] + 30, foot + 30, th), sec(A.dashX + sx + 20, foot + 14, th), sec(kx - 110, cz, th), sec(bx0, cz, th), sec(bx1 + 60, A.tunnelZ, th - 20), sec(A.rear!.seatX[0] + 30, A.tunnelZ - 60, th - 30)]);
  b.part('consoleBox', T.seat2, 0.2, 'leather').loft([[bx0, cz, th - 6], [bx0 + 30, lid, th - 10], [bx1 - 20, lid, th - 10], [bx1, cz - 40, th - 6]].map(([x, z, hw]) => [[x!, -hw!, cz - 60], [x!, -hw!, z!], [x!, hw!, z!], [x!, hw!, cz - 60]] as V[]));
  b.line('trim', [[bx0 + 34, -th + 12, lid + 1], [bx1 - 24, -th + 12, lid + 1], [bx1 - 24, th - 12, lid + 1], [bx0 + 34, th - 12, lid + 1]], { closed: true, w: 0.7 });
  b.part('dashVent', '#141416', 0.2).plate([bx1 + 2, 0, cz + 30], [0, 1, 0], Uz, unit([1, 0, 0.3]), 150, 60, 4, 'vent');   // the rear passengers' vents on the box's end
  // the selector: a dark plate on the console, a short lever with a grip (on its bone)
  b.frame({ ...WORLD, o: [kx, 0, cz] }).part('shifterBase', '#141416', 0.3).box(-70, 70, -52, 52, 0, 5);
  const top: V = [16, 0, 96], ax = unit(sub(top, [0, 0, 6])); b.onBone(bone).part('shifterLever', T.metal, 0.6).tube([[2, 0, 6], top], 7, 6); b.part('shifterKnob', '#1b1b1d', 0.35).turn(top, ax, [[-12, 10], [0, 18], [20, 22], [36, 17], [42, 0]], 8); b.onBone(0);
  return { pivot: [kx + 2, 0, cz + 6], knob: add([kx, 0, cz], add(top, mul(ax, 20))) }; }

/** the wheel (the frame's origin its centre; x up the column toward the driver): a leather rim, a round boss (the logo's
 *  slot is its face), two spokes across and two down (the doors-open picture), the column and its stalks */
function steeringWheel(b: InteriorBuild, A: CabinAnchors, T: Trim, bone: number): { dial: DialBone; rimR: number; f: Frame } { const f = leaning(A.wheel, -A.rake), Yv: V = [0, 1, 0], Zv: V = [0, 0, 1], Rt: V = [0, -1, 0], rimR = 188;
  b.frame(f).onBone(bone).part('steerWheelRim', T.wheel, 0.25, 'leather').tube(ring([0, 0, 0], Yv, Zv, rimR, 20), 15, 5, { loop: true });
  b.part('steerWheelPad', T.wheel, 0.2, 'leather').turn([0, 0, -6], [1, 0, 0], [[-46, 62], [-10, 78], [2, 70], [5, 0]], 12);
  b.part('steerWheelSpokes', T.wheel, 0.2, 'leather'); for (const sg of [-1, 1]) { b.slab([-14, sg * 70, -2], [-2, sg * 180, 4], Zv, 34, 12, 28); b.slab([-14, sg * 44, -62], [-2, sg * 96, -160], [1, 0, 0], 12, 30, 12); }
  b.onBone(0).part('steerWheelColumn', T.plastic, 0.15).turn([0, 0, 0], [-1, 0, 0], [[46, 32], [98, 34], [104, 56], [350, 60]], 8);
  b.part('steerWheelStalks', T.plastic, 0.15); for (const sg of [-1, 1]) b.slab([-230, sg * 50, 6], [-205, sg * 168, 14], [1, 0, 0], 16, 11, 12);
  return { dial: { id: 'steer', bone, pivot: A.wheel, right: unit(dir(f, Rt)), up: unit(dir(f, Zv)), min: -8, max: 8, a0: 0, a1: 0, rest: 0, tau: 0 }, rimR, f }; }

/** the doors' trim on the body's own cards (the two rear seat photographs: the rear doors'; the front doors' the same): an
 *  armrest, the strip under the glass (wood on the formal trim, dark metal on the sporting one), the bright inner
 *  handle in its recess, the switches' panel on the armrest's front. Each is named as the body's card, so it swings with it */
function doorTrim(b: InteriorBuild, A: CabinAnchors, T: Trim, trim: 'tsar' | 'olympic'): void { const D = A.doorIn!, face = (z: number) => { for (let i = 1; i < D.length; i++) if (z <= D[i]![0]) { const [z0, w0] = D[i - 1]!, [z1, w1] = D[i]!; return w0 + (w1 - w0) * (z - z0) / (z1 - z0); } return D[D.length - 1]![1]; };
  const strip: [string, number, 'wood' | 'metal'] = trim === 'tsar' ? ['#6a3a1f', 0.7, 'wood'] : ['#2c2e33', 0.5, 'metal'], az = A.hip[2] + 200, sz = A.beltZ - 66;
  b.frame(WORLD);
  for (const [nm, d0, d1] of [['doorFCard', A.doorX[0], A.doorX[1]], ['doorRCard', A.doorX[1], A.rearX + 10]] as const) for (const sg of [-1, 1]) { const y = (z: number, d: number) => sg * (face(z) + 14 - d), xa = d0 + (nm === 'doorFCard' ? 330 : 110), xb = d1 - (nm === 'doorFCard' ? 90 : 130);
    b.part(nm, T.door, 0.15, 'leather').loft([xa, xa + 70, xb - 60, xb].map((x, i) => { const k = i === 0 || i === 3 ? 0.4 : 1; return ([[0, 0], [78 * k, -4], [86 * k, -30], [50 * k, -64], [0, -76]] as const).map(([dy, dz]) => [x, y(az, dy), az + dz] as V); }));
    b.part(nm, strip[0], strip[1], strip[2]).box(d0 + (nm === 'doorFCard' ? 150 : 50), d1 - 60, y(sz, 0), y(sz, 22), sz - 19, sz + 19);
    b.part(nm, '#d4d8dc', 0.95, 'chrome').slab([xa - 40, y(sz - 80, 22), sz - 80], [xa + 70, y(sz - 80, 22), sz - 80], [0, 0, 1], 18, 10);
    b.part(nm, '#141416', 0.2).plate([xa + 150, y(az, 44), az + 2], [sg, 0, 0], [0, -sg, 0], [0, 0, 1], 150, 56, 4, 'switches'); } }

/** triangles by the interior's groups (the driver apart: the budget is the cabin's, docs/systems/108 §4.11) */
/** whose dials (the red line, the top speed) when the car gives none: the smaller engine's */
export const kremlinGauges = (_trim: 'tsar' | 'olympic' = 'tsar'): GaugeCar => ({ set: 'saloon', redline: 6600, topKmh: 180, odoKm: 1800, tripKm: 18, glow: '#f2f5ff' });

export function kremlinCabinBudget(M: Mesh): Record<string, number> { const G: [string, RegExp][] = [['driver', /^driver/], ['dash', /^(dash|gauge)/], ['wheel', /^steerWheel/], ['seats', /^seat/], ['doors', /^door[FR]Card/], ['console', /^(tunnel|console|shifter|handbrake|pedal)/], ['floor', /^cabin/]], out: Record<string, number> = { total: 0, cabin: 0 };
  for (let t = 0; t < M.n; t++) { const g = G.find(([, re]) => re.test(M.names?.[M.part[t]!] ?? ''))?.[0] ?? 'other'; out[g] = (out[g] ?? 0) + 1; out.total!++; if (g !== 'driver') out.cabin!++; } return out; }

export function kremlinCabin(o: KremlinCabinOpts = {}): Mesh { const A = o.cabin ?? S180_CABIN, T: Trim = typeof o.colour === 'string' ? TRIMS[o.colour] : o.colour ?? TRIMS.black, trim = o.trim ?? 'tsar', b = new InteriorBuild();
  const faces = gaugeSet({ ...(o.gauges ?? kremlinGauges(trim)), set: 'saloon' }), hipF = (side: number): Frame => leaning([A.hip[0], side * Math.abs(A.hip[1]), A.hip[2]], 0), floorDz = A.floorZ - A.hip[2];
  floor(b, A, T); rearBench(b, A, T); doorTrim(b, A, T, trim);
  const DB = dashboard(b, A, T, trim), D = { dials: dialFaces(b, A, DB, faces) }, W = steeringWheel(b, A, T, D.dials.length + 1);
  seat(b, hipF(A.side), A.side > 0 ? 'seatL' : 'seatR', T, A.recline, floorDz); seat(b, hipF(-A.side), A.side > 0 ? 'seatR' : 'seatL', T, A.recline, floorDz);
  // the bones as the other cabins' (render/car/interior/index.ts): the needles, the wheel, the driver's pieces, the lever, the handbrake, the pedals
  const first = D.dials.length + 2, ctl = first + SEGS.length, cb = (c: Control) => ctl + CONTROLS.indexOf(c);
  const lever = centre(b, A, T, cb('lever')), hb = handbrake(b, [A.hip[0] - 190, A.side * (A.tunnelHalf - 34), A.tunnelZ + 70], T, 'lever', cb('handbrake'));
  const feet = pedals(b, [A.dashX - 200, A.wheel[1], A.floorZ], T, [cb('clutch'), cb('brake'), cb('throttle')]);
  const drv = o.driver !== false ? driver(b, hipF(A.side), { recline: A.recline, wheel: W.f, rimR: W.rimR, feet, suit: o.suit ?? '#c9302c', helmet: o.helmet ?? '#ece9e2', gloves: o.gloves ?? '#1b1b1d', bone: s => first + SEGS.indexOf(s) }) : null;
  const cabin: CabinRig | undefined = drv ? { first, ctl, side: A.side, driver: drv, controls: { lever, handbrake: hb, pedals: feet.rest, key: at(W.f, [-140, -70, -20]) },
    wheel: { centre: W.f.o, axis: W.f.x, y: W.f.y, z: W.f.z, rimR: W.rimR, grip: 10, home: { L: HAND_HOME, R: Math.PI - HAND_HOME } } } : undefined;
  const dials: DialRig = { dials: [...D.dials, W.dial], bones: ctl + CONTROLS.length, ...(cabin ? { cabin } : {}), glow: o.gauges?.glow ?? DASH_GLOW };
  void cross; return { ...b.mesh(o.length ?? 4840), dials }; }
