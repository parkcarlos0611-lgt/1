// The N33's interior (docs/systems/117, 119 section 15). Its parts are made in Blender one at a time against the dash
// photographs (tools/blender/n33_cabin.py -> render/car/n33/blender/cabin.json, cabin_race.json: the dash and the hood
// over the instruments, the centre stack and the console with the lever and the handbrake, the thick four-spoke wheel,
// the sports seats and the rear places, the doors' trims) and laid in here with their own normals
// (render/car/interior/blender.ts). The game's own are added on the file's anchors and the cabin's: the five dials'
// faces with their pictures, glow and needles on bones, the wheel's, the lever's, the handbrake's and the pedals' bones,
// the driver, the floor; and the tuned set's bucket seats and cage from the common parts (render/car/interior/parts.ts).
import type { Kind, Mesh, V } from '../mesh';
import { InteriorBuild, leaning, at, unit, type Frame } from '../interior/build';
import { SEGS, CONTROLS, HAND_HOME, type CabinRig, type Control } from '../interior/rig';
import { TRIMS, type CabinAnchors, type Trim } from '../interior/anchors';
import { gaugeSet, P959_GAUGES, DASH_GLOW, type DialBone, type DialRig } from '../interior/gauges';
import { seat, pedals, floorAndRear, driver, cage, tunnelCover } from '../interior/parts';
import type { InteriorOptions } from '../interior';
import { layCabin, layDials, laySmallDials, wheelFrame, type BlCabin, type BlPart } from '../interior/blender';
import CLOSE from './blender/cabin.json';
import RACE from './blender/cabin_race.json';
import SKIN from './blender/cabin_skin.json';

export interface N33CabinOpts extends InteriorOptions { cabin: CabinAnchors; /** which of the two models (docs/systems/132 §3): the close-up one (default) or the race one */ lod?: 'close' | 'race'; /** the file's points on a frame that is not the stock one */ at?: (p: V) => V }

/** a part's colour in the car's trim: the seats' cloth and the leather take the trim's colours */
function tintOf(T: Trim): (p: BlPart) => [string, number, Kind] | null {
  return p => p.kind !== 'leather' ? null : /^seat/.test(p.name) ? [T.seat, p.gloss, 'leather'] : /^dash(Binnacle)?$/.test(p.name) ? [T.dash, p.gloss, 'leather'] : /^(steerWheel|shifterKnob|shifterBoot|handbrake)/.test(p.name) ? [T.wheel, p.gloss, 'leather'] : null; }

export function n33Cabin(o: N33CabinOpts): Mesh { const A = o.cabin, T: Trim = typeof o.trim === 'string' ? TRIMS[o.trim] : o.trim ?? TRIMS.black, b = new InteriorBuild(), J = (o.lod === 'race' ? RACE : CLOSE) as unknown as BlCabin;
  const faces = gaugeSet({ ...(o.gauges ?? P959_GAUGES), set: 'coupe' }), hipF = (side: number): Frame => leaning([A.hip[0], side * Math.abs(A.hip[1]), A.hip[2]], 0), floorDz = A.floorZ - A.hip[2], P = (p: number[]): V => o.at ? o.at(p as V) : p as V, bucket = o.seats === 'bucket';
  if (o.shellTrim !== false) { floorAndRear(b, { ...A, rear: undefined }, T);                    // the floor, the sills, the step under the rear places (the places themselves are the file's)
    // the tunnel's tall front over the clutch's bell and the transfer case, from under the centre stack to where it meets the file's own tunnel ahead of the lever (docs/systems/117 §26)
    if (A.tunnelAt && A.tunnelAt.length > 2) tunnelCover(b, A, T, A.dashX - 40, A.tunnelAt[2]![0]);
    // the shelf from the rear backs' top to the rear screen's foot, the trim on the body's sides behind the doors
    if (A.rear) { const [bx, bz] = A.rear.backTop, [sx, sz, sh] = A.rear.shelf, hr = A.rearHalf ?? A.half, xw = A.wellX ?? A.rearX;
      b.part('cabinShelf', T.tunnel, 0.1).loft([[bx + 30, hr, bz - 4], [(bx + sx) / 2, (hr + sh) / 2 + 8, (bz + sz) / 2], [sx, sh, sz]].map(([x, h, z]) => [[x!, -h!, z!], [x!, h!, z!], [x!, h!, z! - 24], [x!, -h!, z! - 24]] as V[]));
      for (const sg of [-1, 1]) b.part(sg > 0 ? 'cabinQuarterL' : 'cabinQuarterR', T.door, 0.15).panel([[[A.doorX[1], sg * (A.half + 20), A.sillZ], [A.doorX[1], sg * (A.half - 30), A.beltZ - 20]], [[xw + 40, sg * hr, A.sillZ + 120], [bx + 60, sg * (hr - 30), A.beltZ - 10]]], [0, -sg, 0]); } }
  const dl = layDials(b, J.anchors.dials, faces, o.at), wb = dl.length + 1, first = dl.length + 2, ctl = first + SEGS.length, cb = (c: Control) => ctl + CONTROLS.indexOf(c);
  if (J.anchors.stackDials) laySmallDials(b, J.anchors.stackDials, o.at);
  const noPass = o.passengerSeat === false, pass = A.side > 0 ? 'seatR' : 'seatL';
  layCabin(b, J, { bone: l => l === 'wheel' ? wb : l === 'lever' ? cb('lever') : l === 'handbrake' ? cb('handbrake') : 0, tint: tintOf(T), ...(o.at ? { at: o.at } : {}),
    skip: n => (bucket && /^seat[LR]/.test(n)) || (noPass && n.startsWith(pass)) || (o.shellTrim === false && /^doorCard/.test(n)) });
  // the tuned set's bucket seats in the stock ones' place (the common parts')
  if (bucket) { const col = o.bucketColour ?? '#274a9a'; seat(b, hipF(A.side), 'bucket', A.side > 0 ? 'seatL' : 'seatR', col, A.recline, floorDz, T.metal); if (!noPass) seat(b, hipF(-A.side), 'bucket', pass, col, A.recline, floorDz, T.metal); }
  const Wf = wheelFrame(J.anchors.wheel, o.at), rimR = J.anchors.wheel.rimR, wheelDial: DialBone = { id: 'steer', bone: wb, pivot: Wf.o, right: [0, -1, 0] as V, up: unit(Wf.z), min: -8, max: 8, a0: 0, a1: 0, rest: 0, tau: 0 };
  const lever = { pivot: P(J.anchors.lever.pivot), knob: P(J.anchors.lever.knob) }, H = J.anchors.handbrake!, hb = { pivot: P(H.pivot), axis: [0, 1, 0] as V, max: H.max, grip: P(H.grip) };
  const feet = pedals(b, [A.dashX - 200, A.wheel[1], A.floorZ], T, [cb('clutch'), cb('brake'), cb('throttle')]);
  const drv = o.driver !== false ? driver(b, hipF(A.side), { recline: A.recline, wheel: Wf, rimR, feet, suit: o.suit ?? '#c9302c', helmet: o.helmet ?? '#ece9e2', gloves: o.gloves ?? '#1b1b1d', bone: s => first + SEGS.indexOf(s) }) : null;
  if (o.cage) cage(b, A, o.cageColour ?? '#c4c8cd');
  const cabin: CabinRig | undefined = drv ? { first, ctl, side: A.side, driver: drv, controls: { lever, handbrake: hb, pedals: feet.rest, key: at(Wf, [-140, -70, -20]) },
    wheel: { centre: Wf.o, axis: Wf.x, y: Wf.y, z: Wf.z, rimR, grip: J.anchors.wheel.grip * 0.62, home: { L: HAND_HOME, R: Math.PI - HAND_HOME } } } : undefined;
  const dials: DialRig = { dials: [...dl, wheelDial], bones: ctl + CONTROLS.length, ...(cabin ? { cabin } : {}), glow: o.gauges?.glow ?? DASH_GLOW };
  return { ...b.mesh(o.length ?? 4675), dials, skin: { url: (SKIN as { url: string }).url } }; }   // the cabin's own picture (tools/blender/cabin_paint.py; docs/systems/132 §3)

/** triangles by the interior's groups (the driver apart) */
export function n33CabinBudget(M: Mesh): Record<string, number> { const G: [string, RegExp][] = [['driver', /^driver/], ['dash', /^(dash|gauge)/], ['wheel', /^steerWheel/], ['seats', /^seat/], ['doors', /^doorCard/], ['console', /^(tunnel|console|shifter|handbrake|pedal)/], ['floor', /^cabin/]], out: Record<string, number> = { total: 0, cabin: 0 };
  for (let t = 0; t < M.n; t++) { const g = G.find(([, re]) => re.test(M.names?.[M.part[t]!] ?? ''))?.[0] ?? 'other'; out[g] = (out[g] ?? 0) + 1; out.total!++; if (g !== 'driver') out.cabin!++; } return out; }
