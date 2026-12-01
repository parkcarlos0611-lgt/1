// The large saloon's interior (docs/systems/119 K2, section 15). Its parts are made in Blender one at a time against the
// cabin's photographs (tools/blender/kremlin_cabin.py -> render/car/s180/blender/cabin.json, cabin_race.json: the dash and
// the brow over the instruments, the centre stack and the console, the wheel, the seats and the rear bench, the doors'
// trims) and laid in here with their own normals (render/car/interior/blender.ts). What the game owns is added on the
// file's anchors and the cabin's: the dials' faces with their pictures, glow and needles on bones, the wheel's, the
// selector's and the pedals' bones, the driver, and the plain surfaces no photograph shows (the floor, the lining).
// Right-hand drive, as the photographs show (docs/systems/118: the rig takes the side from the cabin).
import type { Kind, Mesh, V } from '../mesh';
import { InteriorBuild, leaning, at, add, mul, unit, type Frame } from '../interior/build';
import { SEGS, CONTROLS, HAND_HOME, type CabinRig, type Control } from '../interior/rig';
import { TRIMS, type CabinAnchors, type Trim, type TrimName } from '../interior/anchors';
import { gaugeSet, DASH_GLOW, type DialBone, type DialRig, type GaugeCar } from '../interior/gauges';
import { driver, type PedalRest } from '../interior/parts';
import { layCabin, layDials, wheelFrame, type BlCabin, type BlPart } from '../interior/blender';
import CLOSE from './blender/cabin.json';
import RACE from './blender/cabin_race.json';
import SKIN from './blender/cabin_skin.json';

/** the cabin read off the shell (render/car/s180/cage.ts): the screen's foot at x 1285 on the centre line and 1345 at the
 *  glass's corner (z 1010 .. 1030), its top at 2000 .. 2078, 1396; the doors' skin 890 from the middle at the elbow (the
 *  body's own card stands 40 inside it), the belt at 1000; the front door 1355 .. 2490, the rear door to the rear arch;
 *  the back window's foot at 4270, 1105; the sill's foot at 210 */
export const S180_CABIN: CabinAnchors = { side: -1, floorZ: 265, dashX: 1730, dashTopZ: 985, screenFoot: [1345, 1010], screenTop: [2078, 1392], screenHalf: [700, 545], wheel: [1930, -380, 900], rake: 22,
  hip: [2330, -380, 560], recline: 23, half: 838, doorX: [1360, 2490], sillZ: 420, beltZ: 1000, tunnelHalf: 122, tunnelZ: 400, rearX: 3380, shelfZ: 1000, roofZ: 1420, roofHalf: 545,
  doorIn: [[420, 838], [520, 842], [690, 841], [850, 832], [940, 796], [1000, 760]], doorLean: 30, wellX: 3300, rearHalf: 640,
  cowl: [[0, 1292], [340, 1298], [545, 1324], [700, 1352], [760, 1368]],
  rear: { seatX: [2940, 3420], backTop: [3680, 1040], shelf: [4230, 1095, 600] } };

export interface KremlinCabinOpts { cabin?: CabinAnchors; /** the trim's own finish: the formal one's burr wood, the sporting one's dark metal */ trim?: 'tsar' | 'olympic'; /** the leather's colour (black as the user chose) */ colour?: TrimName | Trim; driver?: boolean; gauges?: GaugeCar; length?: number; helmet?: string; suit?: string; gloves?: string;
  /** which of the two models (docs/systems/132 §3): the close-up one (default) or the race one */ lod?: 'close' | 'race'; /** the file's points on a frame that is not the stock one */ at?: (p: V) => V }
const WORLD: Frame = { o: [0, 0, 0], x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] };
/** the finish of the bright panels by trim: the formal one's dark burr wood (the photographs: a grey-blue burr), the sporting one's dark metal */
const finish = (trim: 'tsar' | 'olympic'): [string, number, Kind] => trim === 'tsar' ? ['#34404a', 0.7, 'wood'] : ['#2c2e33', 0.5, 'metal'];
/** the lining of the roof and the pillars (the photographs' pale cloth, a grey with the black leather) */
const LINING = '#7b7c80';

/** the floor, the wall under the dash, the sills' carpet, and the trim on the body's sides behind the rear doors */
function floor(b: InteriorBuild, A: CabinAnchors, T: Trim): void { const x0 = A.screenFoot[0], h = A.half, xr = A.rear!.seatX[0];
  b.frame(WORLD).part('cabinFloor', T.carpet, 0.05).box(x0, xr + 40, -h, h, A.floorZ - 14, A.floorZ);
  b.part('cabinFirewall', T.carpet, 0.05).loft([[[x0 - 12, -h, A.floorZ], [x0 - 12, h, A.floorZ], [x0 - 12, h, A.dashTopZ - 200], [x0 - 12, -h, A.dashTopZ - 200]], [[x0 + 90, -h, A.floorZ], [x0 + 90, h, A.floorZ], [x0 + 8, h, A.dashTopZ - 200], [x0 + 8, -h, A.dashTopZ - 200]]]);
  for (const sg of [-1, 1]) { b.part(sg > 0 ? 'cabinSillL' : 'cabinSillR', T.carpet, 0.05).box(x0, A.wellX ?? xr, sg * (h - 34), sg * h, A.floorZ, A.sillZ);
    const hr = A.rearHalf ?? h, [bx] = A.rear!.backTop; b.part(sg > 0 ? 'cabinQuarterL' : 'cabinQuarterR', T.door, 0.15, 'leather').panel([[[A.wellX ?? xr, sg * h, A.sillZ], [A.wellX ?? xr, sg * (h - 8), A.beltZ - 40]], [[bx + 60, sg * hr, A.sillZ], [bx + 60, sg * (hr - 40), A.beltZ]]], [0, -sg, 0]); } }

/** the shelf behind the bench to the back window's foot, and the wall under the bench */
function shelf(b: InteriorBuild, A: CabinAnchors, T: Trim): void { const R = A.rear!, [, x1] = R.seatX, [bx, bz] = R.backTop, [sx, sz, sh] = R.shelf, hr = A.rearHalf ?? A.half, zc = A.floorZ + 250;
  b.frame(WORLD).part('cabinShelf', T.tunnel, 0.1).loft([[bx + 30, hr, bz - 4], [(bx + sx) / 2, (hr + sh) / 2 + 8, (bz + sz) / 2], [sx, sh, sz]].map(([x, h, z]) => [[x!, -h!, z!], [x!, h!, z!], [x!, h!, z! - 24], [x!, -h!, z! - 24]] as V[]));
  b.part('cabinRear', T.carpet, 0.05).box(x1 + 40, bx + 40, -hr, hr, A.floorZ, zc - 60); }

/** the roof's lining and the pillars' trims (the body's own roof read 30 mm under its skin: 1368 over the screen's
 *  header, 1432 at its crown over the front seats' backs, 1378 at the back window's header; the rear seat photographs
 *  show the pale lining, the trim of the pillar between the doors and the broad one beside the bench), and the mats on
 *  the floor before the front seats (the front cabin's photograph) */
function lining(b: InteriorBuild, A: CabinAnchors): void { const rh = A.roofHalf, st = A.screenTop[0], roof: [number, number][] = [[st - 30, A.roofZ - 52], [st + 230, A.roofZ - 20], [st + 630, A.roofZ + 12], [st + 1030, A.roofZ - 6], [st + 1470, A.roofZ - 42]];
  b.frame(WORLD).onBone(0).part('cabinRoof', LINING, 0.08).panel(roof.map(([x, z]) => [[x, -rh - 105, z - 74], [x, -rh, z - 8], [x, 0, z], [x, rh, z - 8], [x, rh + 105, z - 74]] as V[]), [0, 0, -1]);
  const [, rz] = roof[2]!, [cx, cz2] = roof[4]!, [bx, bz] = A.rear!.backTop;
  for (const sg of [-1, 1]) { b.part('cabinPillarB', LINING, 0.1).slab([A.doorX[1] + 6, sg * (A.half - 44), A.beltZ - 20], [A.doorX[1] + 16, sg * (rh + 100), rz - 96], [1, 0, 0], 120, 34, 104);
    b.part('cabinPillarC', LINING, 0.1).slab([bx + 110, sg * (A.rearHalf ?? A.half) + sg * 30, bz + 10], [cx - 20, sg * (rh + 70), cz2 - 60], [1, 0, 0], 330, 34, 190); }
  for (const y of [A.wheel[1], -A.wheel[1]]) b.line('trim', [[A.dashX - 150, y - 200, A.floorZ + 1], [A.dashX - 150, y + 200, A.floorZ + 1], [A.hip[0] - 330, y + 200, A.floorZ + 1], [A.hip[0] - 330, y - 200, A.floorZ + 1]], { closed: true, w: 0.8 }); }

/** the pedals (the photograph: no clutch): the wide brake, the long throttle hinged at the floor, and at the left of the
 *  foot well the parking brake's pedal (the car has no hand lever; it takes the clutch's bone and rest, where the left
 *  foot waits). Each one's hinge and the foot's place, as the system's own (render/car/interior/parts.ts pedals) */
function saloonPedals(b: InteriorBuild, o: V, T: Trim, bones: [number, number, number]): { clutch: V; throttle: V; rest: Record<'clutch' | 'brake' | 'throttle', PedalRest> } { const f: Frame = { o, x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }, n = unit([0.85, 0, 0.52]), up = unit([-0.52, 0, 0.85]), Rt: V = [0, -1, 0], rest = {} as Record<'clutch' | 'brake' | 'throttle', PedalRest>;
  b.frame(f); ([['Park', 'clutch', 150, 170, 62, 70, 0], ['Brake', 'brake', 18, 150, 104, 62, 0.3], ['Throttle', 'throttle', -98, 100, 50, 190, 0.26]] as const).forEach(([nm, id, y, z, w, h, max], i) => { const c: V = [0, y, z];
    b.onBone(bones[i]!).part(`pedal${nm}`, '#18181a', 0.2).plate(c, Rt, up, n, w, h, 10, 'pedal'); if (nm !== 'Throttle') b.part(`pedalArm${nm}`, T.metal, 0.5).slab(add(c, mul(n, -10)), [-60, y, z + 150], [0, 1, 0], 16, 9);
    rest[id] = { pivot: at(f, nm === 'Throttle' ? [28, y, 0] : [-60, y, z + 150]), axis: nm === 'Throttle' ? [0, -1, 0] : [0, 1, 0], max, foot: at(f, [30, y, nm === 'Throttle' ? 120 : z]) }; });
  b.onBone(0); return { clutch: at(f, [30, 150, 170]), throttle: at(f, [30, -98, 120]), rest }; }

/** triangles by the interior's groups (the driver apart: the budget is the cabin's, docs/systems/108 §4.11) */
/** whose dials (the red line, the top speed) when the car gives none: the smaller engine's */
export const kremlinGauges = (_trim: 'tsar' | 'olympic' = 'tsar'): GaugeCar => ({ set: 'saloon', redline: 6600, topKmh: 180, odoKm: 1800, tripKm: 18, glow: '#f2f5ff' });

export function kremlinCabinBudget(M: Mesh): Record<string, number> { const G: [string, RegExp][] = [['driver', /^driver/], ['dash', /^(dash|gauge)/], ['wheel', /^steerWheel/], ['seats', /^seat/], ['doors', /^door[FR]Card/], ['console', /^(tunnel|console|shifter|handbrake|pedal)/], ['lining', /^cabin(Roof|Pillar)/], ['floor', /^cabin/]], out: Record<string, number> = { total: 0, cabin: 0 };
  for (let t = 0; t < M.n; t++) { const g = G.find(([, re]) => re.test(M.names?.[M.part[t]!] ?? ''))?.[0] ?? 'other'; out[g] = (out[g] ?? 0) + 1; out.total!++; if (g !== 'driver') out.cabin!++; } return out; }

/** a part's colour in the car's trim: the leather and the plastics take the trim's colours, the finish panels the trim's own finish */
function tintOf(T: Trim, trim: 'tsar' | 'olympic'): (p: BlPart) => [string, number, Kind] | null { const F = finish(trim);
  return p => p.kind === 'finish' ? F : p.kind !== 'leather' ? null : /^seat/.test(p.name) ? [T.seat, p.gloss, 'leather'] : /^dash(Binnacle)?$/.test(p.name) ? [T.dash, p.gloss, 'leather'] : /^door/.test(p.name) ? [T.door, p.gloss, 'leather']
    : /^(steerWheel|shifterKnob)/.test(p.name) ? [T.wheel, p.gloss, 'leather'] : p.name === 'consoleBox' ? [T.seat2, p.gloss, 'leather'] : null; }

export function kremlinCabin(o: KremlinCabinOpts = {}): Mesh { const A = o.cabin ?? S180_CABIN, T: Trim = typeof o.colour === 'string' ? TRIMS[o.colour] : o.colour ?? TRIMS.black, trim = o.trim ?? 'tsar', b = new InteriorBuild();
  const J = (o.lod === 'race' ? RACE : CLOSE) as unknown as BlCabin, faces = gaugeSet({ ...(o.gauges ?? kremlinGauges(trim)), set: 'saloon' }), hipF = (side: number): Frame => leaning([A.hip[0], side * Math.abs(A.hip[1]), A.hip[2]], 0), P = (p: number[]): V => o.at ? o.at(p as V) : p as V;
  floor(b, A, T); lining(b, A); shelf(b, A, T);
  // the bones as the other cabins' (render/car/interior/index.ts): the needles, the wheel, the driver's pieces, the lever, the handbrake, the pedals
  const dl = layDials(b, J.anchors.dials, faces, o.at), wb = dl.length + 1, first = dl.length + 2, ctl = first + SEGS.length, cb = (c: Control) => ctl + CONTROLS.indexOf(c);
  layCabin(b, J, { bone: l => l === 'wheel' ? wb : l === 'lever' ? cb('lever') : l === 'handbrake' ? cb('handbrake') : 0, tint: tintOf(T, trim), ...(o.at ? { at: o.at } : {}) });
  const Wf = wheelFrame(J.anchors.wheel, o.at), rimR = J.anchors.wheel.rimR, wheelDial: DialBone = { id: 'steer', bone: wb, pivot: Wf.o, right: [0, -1, 0] as V, up: unit(Wf.z), min: -8, max: 8, a0: 0, a1: 0, rest: 0, tau: 0 };
  // no hand lever in this car (the parking brake is a pedal): the handbrake's bone carries nothing and the hand that pulls it goes to the selector
  const lever = { pivot: P(J.anchors.lever.pivot), knob: P(J.anchors.lever.knob) }, hb = { pivot: lever.pivot, axis: [0, 1, 0] as V, max: 0, grip: lever.knob };
  const feet = saloonPedals(b, [A.dashX - 250, A.wheel[1], A.floorZ], T, [cb('clutch'), cb('brake'), cb('throttle')]);
  const drv = o.driver !== false ? driver(b, hipF(A.side), { recline: A.recline, wheel: Wf, rimR, feet, suit: o.suit ?? '#c9302c', helmet: o.helmet ?? '#ece9e2', gloves: o.gloves ?? '#1b1b1d', bone: s => first + SEGS.indexOf(s) }) : null;
  const cabin: CabinRig | undefined = drv ? { first, ctl, side: A.side, driver: drv, controls: { lever, handbrake: hb, pedals: feet.rest, key: at(Wf, [-140, -70, -20]) },
    wheel: { centre: Wf.o, axis: Wf.x, y: Wf.y, z: Wf.z, rimR, grip: J.anchors.wheel.grip * 0.62, home: { L: HAND_HOME, R: Math.PI - HAND_HOME } } } : undefined;
  const dials: DialRig = { dials: [...dl, wheelDial], bones: ctl + CONTROLS.length, ...(cabin ? { cabin } : {}), glow: o.gauges?.glow ?? DASH_GLOW };
  return { ...b.mesh(o.length ?? 4840), dials, skin: { url: (SKIN as { url: string }).url } }; }   // the cabin's own picture (tools/blender/cabin_paint.py; docs/systems/132 §3)
