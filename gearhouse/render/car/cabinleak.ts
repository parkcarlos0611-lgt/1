// The cockpit's leak check (docs/systems/134): from the driver's eye, rays over a ring of looks (ahead, ahead-left, left,
// behind, right ...), each ray's first hit sorted into what the cockpit should show and what it should not:
//   cabin    the interior and its trim (fine)
//   window   a pane of glass (fine: the world beyond it is the view)
//   bare     the body's own painted skin seen from inside the cabin (an untrimmed pillar, roof edge or sill: not
//            see-through, but no trim)
//   outside  a thing outside the cabin's box (a wheel, a lamp, the engine, the wing) or a tyre or lamp lens anywhere:
//            the exterior showing through a gap
//   hole     nothing at all within reach: the sky through a gap
// "See-through" is outside + hole. A small bounding-volume tree keeps the rays cheap (a car is 20,000 to 40,000 triangles).
import { KINDS, type Mesh, type V } from './mesh';
import type { CabinAnchors } from './interior/anchors';
import { restPose, solveDriver } from './interior/rig';
import { meshBVH, firstHit } from './raycast';

export type LeakClass = 'cabin' | 'window' | 'bare' | 'outside' | 'hole';
export const LEAK_CLASSES: readonly LeakClass[] = ['cabin', 'window', 'bare', 'outside', 'hole'];
/** a look from the eye: the head turned (degrees, to the car's left +) and tilted (degrees down) */
export interface Look { name: string; yaw: number; pitch: number }
/** the ring of looks the check takes: the cockpit's rest tilt (4 degrees down) all round, and two lower ones at the doors */
export const LOOK_RING: readonly Look[] = [
  { name: 'front', yaw: 0, pitch: 4 }, { name: 'front-left', yaw: 45, pitch: 4 }, { name: 'left', yaw: 90, pitch: 4 }, { name: 'rear-left', yaw: 135, pitch: 4 },
  { name: 'rear', yaw: 180, pitch: 4 }, { name: 'rear-right', yaw: -135, pitch: 4 }, { name: 'right', yaw: -90, pitch: 4 }, { name: 'front-right', yaw: -45, pitch: 4 },
  { name: 'left-low', yaw: 80, pitch: 28 }, { name: 'right-low', yaw: -80, pitch: 28 }];

const GLASS = KINDS.indexOf('glass'), PAINT = KINDS.indexOf('paint'), TYRE = KINDS.indexOf('tyre'), LENS = KINDS.indexOf('lens');
/** the cabin's own trim wherever it stands (the closure's lining, seals, sill caps and bulkhead, a door's inside, the
 *  interior's floor, rear and cards): seen, it is the cabin, not the outside */
const TRIM = /(Lining|Seal|Belt|Bulkhead|Card|Inner)|^(cabin|seat)/;
/** parts a cockpit never shows: the driver's head and helmet are folded away in the driver's own view */
const HIDDEN = /^driver(Helmet|Neck|Head|Visor)/;

/** the driver's eye in the mesh's axes (mm) at rest, as the cockpit camera takes it (none: a cabin without a driver) */
export function cockpitEye(M: Mesh): V | null { const C = M.dials?.cabin; return C ? solveDriver(C, restPose(C)).eye : null; }

/** the cabin's box from its anchors (mm): what lies outside it is the exterior. A little slack round the trim, the doors'
 *  skins and the roof */
export function cabinBox(A: CabinAnchors): (p: V) => boolean {
  const x0 = Math.min(A.screenFoot[0], A.dashX) - 120, x1 = Math.max(A.rearX, A.rear?.shelf[0] ?? 0) + 60, z0 = A.floorZ - 160, z1 = Math.max(A.roofZ, A.screenTop[1]) + 140;
  return p => { if (p[0] < x0 || p[0] > x1 || p[2] < z0 || p[2] > z1) return false; const w = (A.wellX !== undefined && p[0] > A.wellX ? A.rearHalf ?? A.half : A.half) + 140; return Math.abs(p[1]) <= w; }; }

export interface LeakView { look: Look; w: number; h: number; /** each ray's class (LEAK_CLASSES' index), rows from the top */ cls: Uint8Array; /** each ray's hit part name ('' for none) */ part: string[];
  /** the share of rays in each class */ share: Record<LeakClass, number>; /** outside + hole */ seeThrough: number; /** the parts the see-through rays met, by count */ leakParts: Record<string, number> }
/** the check: each look a w x h grid of rays over the cockpit's field of view (vertical fov degrees; the width by the aspect) */
export function leakCheck(M: Mesh, A: CabinAnchors, o: { eye?: V; looks?: readonly Look[]; w?: number; h?: number; fov?: number; aspect?: number; reach?: number } = {}): LeakView[] {
  const eye = o.eye ?? cockpitEye(M); if (!eye) throw new Error('cabinleak: the mesh has no driver to look from');
  const names = M.names ?? [], keep: number[] = []; for (let t = 0; t < M.n; t++) if (!HIDDEN.test(names[M.part[t]!] ?? '')) keep.push(t);
  const root = meshBVH(M, keep), inBox = cabinBox(A), W = o.w ?? 96, H = o.h ?? 60, ty = Math.tan((o.fov ?? 60) * Math.PI / 360), tx = ty * (o.aspect ?? 16 / 10), reach = o.reach ?? 20000;
  return (o.looks ?? LOOK_RING).map(L => {
    const y = L.yaw * Math.PI / 180, p = L.pitch * Math.PI / 180, f0: V = [-Math.cos(y), Math.sin(y), 0], left: V = [Math.sin(y), Math.cos(y), 0];
    const f: V = [f0[0] * Math.cos(p), f0[1] * Math.cos(p), -Math.sin(p)], up: V = [f0[0] * Math.sin(p), f0[1] * Math.sin(p), Math.cos(p)];
    const cls = new Uint8Array(W * H), part: string[] = [], count = [0, 0, 0, 0, 0], leakParts: Record<string, number> = {};
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const u = ((i + 0.5) / W * 2 - 1) * tx, v = (1 - (j + 0.5) / H * 2) * ty;
      const d0: V = [f[0] - left[0] * u + up[0] * v, f[1] - left[1] * u + up[1] * v, f[2] - left[2] * u + up[2] * v], l = Math.hypot(...d0), d: V = [d0[0] / l, d0[1] / l, d0[2] / l];
      const hit = firstHit(M, root, eye, d, reach); let c = 4, nm = '';
      if (hit) { const t = hit.tri, k = M.kind[t]!, at: V = [eye[0] + d[0] * hit.t, eye[1] + d[1] * hit.t, eye[2] + d[2] * hit.t]; nm = names[M.part[t]!] ?? '';
        c = k === GLASS ? 1 : k === TYRE || k === LENS ? 3 : TRIM.test(nm) ? 0 : !inBox(at) ? 3 : k === PAINT ? 2 : 0; }
      cls[j * W + i] = c; part.push(nm); count[c]!++; if (c >= 3) leakParts[nm || '(sky)'] = (leakParts[nm || '(sky)'] ?? 0) + 1; }
    const share = Object.fromEntries(LEAK_CLASSES.map((k, i) => [k, count[i]! / (W * H)])) as Record<LeakClass, number>;
    return { look: L, w: W, h: H, cls, part, share, seeThrough: share.outside + share.hole, leakParts }; }); }

/** the colours a leak map is drawn in: cabin dark grey, window pale blue, bare skin amber, outside red, hole magenta */
export const LEAK_RGB: Record<LeakClass, [number, number, number]> = { cabin: [70, 72, 78], window: [190, 215, 235], bare: [235, 170, 40], outside: [220, 40, 40], hole: [230, 40, 220] };
