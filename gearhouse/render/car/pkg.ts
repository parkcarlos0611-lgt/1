// A whole car made in Blender (docs/systems/139 §2): a package of part files and one index (car.json) built into a
// mesh as it is: its parts by name, its materials mapped onto the renderer's kinds, its own corner normals, its opening
// panels on the hinge system's bones (render/car/hinge.ts), its close-up model as Mesh.close. Nothing generic is added
// (no closure, no found hinges, no panel extras): what the package brings is what is drawn.
//
// car.json: { parts: [{ name, file, mat, hinge?, socket?, wheel?, spin? }], hinges: [{ name, a, b, open }], close?: { parts, hinges }, texture?, sockets?, stylize?, hubs?, suspension? }
// The suspension (docs/systems/139 §2-3b) is the TS cars' own (render/car/suspension): its linkage built from hardpoints
// (the package's `suspension` block, or a stock preset about the package's wheels), its rig on Mesh.susp; the package's
// wheels (named `wheel_<corner>_*`) turn and steer on it, its brakes (`brake_<corner>_*`) ride on the upright.
// each part file: { positions, normals?, uvs?, indices? } (mm, the car's axes: x back from the nose, y left, z up), or
// the triangle format of render/car/external.ts ({ texture, tris }).
import { Build, type CabPaint, type Kind, type Mesh, type V } from './mesh';
import type { PanelHinge, PanelKind } from './hinge';
import type { ExtPart } from './external';
import { SUSPENSION, addSuspension, type AxleSpec, type Hardpoints, type SuspSpec, type SuspType, type SuspWheel, type SuspRig } from './suspension';
import type { SuspLook } from './suspension/hardpoints';
import { rigCorners, strutOf } from './suspension/setup';
import { solve } from './suspension/kinematics';
import { InteriorBuild } from './interior/build';
import { layDials, type BlDial } from './interior/blender';
import { gaugeSet, DASH_GLOW, type DialBone, type GaugeCar } from './interior/gauges';
import { TRIAL_CARS, trialFor } from '../live/carstyle';
import { skinPicture, skinHeld } from '../live/skinpics';

export interface PkgPart { name: string; file: string; mat: string; hinge?: string; /** the socket this part sits in (a tuning kit's part may take its place); none: the base chassis */ socket?: string;
  /** the wheel library's (docs/systems/139 §2-2b): the corner it is at, and whether it turns on the axle (the wheel; a brake does not) */ wheel?: Corner; spin?: boolean;
  /** the interior kit's (docs/systems/139 §2-2c): a cabin part (its steering wheel is never a road wheel) */ interior?: boolean }
export type Corner = 'FL' | 'FR' | 'RL' | 'RR';
/** one corner's hardpoints in the car's frame (mm, the package's numbers: after `stylize`), the +y side's; the -y side is its mirror */
export interface PkgSuspCorner { lower: { f: V; r: V; bj: V }; upper?: { f: V; r: V; bj: V }; steer?: { inner: V; outer: V }; dampers?: { top: V; bot: V }[]; bar?: { pivot: V; end: V; link: V } }
/** the suspension block (docs/systems/139 §2-3b): a stock preset (render/car/suspension/hardpoints.ts SUSPENSION) laid about
 *  the package's wheels, each axle's type, its across-car lengths scaled, its colours; or each axle's own points */
export interface PkgSusp { preset?: string; scale?: number; front?: { type?: SuspType }; rear?: { type?: SuspType }; points?: { F?: PkgSuspCorner; R?: PkgSuspCorner }; look?: Partial<SuspLook> }
/** a socket: the Blender object that fills it as built, and that object's parts (one a material) */
export interface PkgSocket { object: string; parts: string[] }
export interface PkgHinge { name: string; a: V; b: V; open: number; kind?: PanelKind; shut?: number }
export interface PkgLod { parts: PkgPart[]; hinges?: PkgHinge[] }
export interface CarPkg extends PkgLod { car?: string; close?: PkgLod; /** each wheel's centre (the export's anchor: docs/systems/139 §2-2b) */ hubs?: Partial<Record<Corner, V>>; suspension?: PkgSusp; /** the car's picture beside car.json (its parts' uvs on it) */ texture?: string; /** the same picture painted for the look trial (render/live/carstyle.ts; same charts, docs/systems/143 §8) */ texture_frl?: string; length?: number; sockets?: Record<string, PkgSocket>;
  /** the interior kit's (docs/systems/139 §2-2c): the stock choice, the anchors in the package's numbers (after stylize), its picture's place */ interior?: { choice?: Record<string, string | null>; anchors?: { eye?: V; wheel?: V; wheel_tilt?: number; /** the live cluster's dial places (carlib/interior.py dial_places) */ dials?: BlDial[]; [k: string]: unknown }; rect?: number[];
    /** whose dials the cluster shows (gauges.ts GaugeCar: the set, the red line, the speedometer's scale) */ gauges?: GaugeCar; /** the steering wheel's stock lock-to-lock range (deg) */ wheel_lock?: number;
    /** the cabin painted on the shell's inner side (docs/systems/147 §5-11): the box and zones, the parts by name */ paint?: PkgCabPaint };
  /** the stylized proportions already put on the package's numbers (factors of the real car; drop: mm lower on its wheels) */ stylize?: { length: number; wheelbase: number; height: number; width: number; drop?: number } | null }
/** car.json interior.paint: render/car/mesh.ts CabPaint with its parts named (colours: defaults when left out) */
export interface PkgCabPaint { x0: number; x1: number; belt: number; rail: number; parts: string[]; liner?: string; pillar?: string; low?: string }
/** the trim colours a car's painted cabin takes unless it names its own (light grey headliner, charcoal pillars, black low) */
export const CAB_PAINT = { liner: '#8e9094', pillar: '#2e2f32', low: '#161618' } as const;
/** a mesh's painted cabin from the package's block: its parts' indices in that mesh's names (none there: no paint) */
export function cabPaintOf(P: PkgCabPaint | undefined, names: readonly string[]): CabPaint | undefined {
  if (!P) return undefined; const parts = P.parts.map(n => names.indexOf(n)).filter(i => i >= 0); if (!parts.length) return undefined;
  return { x0: P.x0, x1: P.x1, belt: P.belt, rail: P.rail, parts, liner: P.liner ?? CAB_PAINT.liner, pillar: P.pillar ?? CAB_PAINT.pillar, low: P.low ?? CAB_PAINT.low }; }
export interface PkgGeom { positions: number[]; normals?: number[]; uvs?: number[]; indices?: number[] }
export type PkgFile = PkgGeom | ExtPart;

/** a package material's look: colour, gloss, the renderer's kind ('paint' takes the car's paint) */
export const PKG_MATS: Record<string, [string, number, Kind]> = {
  paint: ['#b9bdc3', 0.6, 'paint'], glass: ['#3b4650', 0.9, 'glass'], rubber: ['#1b1b1d', 0.08, 'plain'], tyre: ['#1d1d1f', 0.1, 'tyre'],
  chrome: ['#d6d9dd', 0.95, 'chrome'], metal: ['#9da1a6', 0.6, 'metal'], lamp: ['#d9dde1', 0.8, 'lens'], lamp_red: ['#a8221d', 0.7, 'lens'],
  lamp_amber: ['#d8891c', 0.7, 'lens'], dark: ['#26272a', 0.25, 'plain'], trim_black: ['#1e1f21', 0.3, 'plain'], grille: ['#1f2023', 0.3, 'grille'],
  interior: ['#38383b', 0.15, 'plain'], leather: ['#3a3532', 0.2, 'leather'],
  /* white under the car's picture, which gives its colour (lamp interiors, meshes: nothing drawn by rule on them) */ painted: ['#ffffff', 0.45, 'plain'],
  /* a lamp's clear cover over its modelled inside: glass at a gloss under 0.5, which the renderer draws as a clearer pane */ lens: ['#dfe6ea', 0.12, 'glass'],
  /* alpha-tested, both sides drawn (docs/systems/139 §2-2a): white under the car's picture, cut where its alpha is under 0.5 (a wheel's spokes) */ cutout: ['#ffffff', 0.35, 'plain'] };
/** the material slots whose triangles are cut by the picture's alpha */
const CUT_MATS = new Set(['cutout']);

/** a panel's kind from its hinge's name (doorL, bonnet, boot, hatch; hood and trunk read as bonnet and boot) */
export function hingeKind(h: PkgHinge): PanelKind {
  if (h.kind) return h.kind; const n = h.name.toLowerCase();
  return /door/.test(n) ? 'door' : /bonnet|hood/.test(n) ? 'bonnet' : /hatch|tailgate/.test(n) ? 'hatch' : 'boot'; }

const look = (mat: string, paint?: string): [string, number, Kind] => { const m = PKG_MATS[mat] ?? (/^#[0-9a-f]{6}$/i.test(mat) ? [mat, 0.3, 'plain'] : ['#808080', 0.2, 'plain']);
  return m[2] === 'paint' && paint ? [paint, m[1], 'paint'] : m; };

// ---- the wheels and the suspension (docs/systems/139 §2-3b) ----
/** what a part is of a wheel: the wheel itself (it turns on the axle), its brake (it steers and travels, does not turn), or neither */
export function wheelRole(p: PkgPart): 'wheel' | 'brake' | null {
  if (p.interior) return null;          // the cabin's steering wheel (`wheel`, `wheel_rubber`...) is not a road wheel
  if (/^brake/i.test(p.name)) return p.wheel || p.socket === 'wheels' || /^brake_[FR][LR](_|$)/.test(p.name) ? 'brake' : null;
  return p.spin || p.wheel || /^wheels?(_|$)/.test(p.name) ? 'wheel' : null; }
/** the corner a point is at (the axles' middle station between the front and the rear) */
const cornerAt = (x: number, y: number, midX: number): Corner => `${x < midX ? 'F' : 'R'}${y > 0 ? 'L' : 'R'}` as Corner;
/** the name a wheel part's triangles take at a corner: its own when it already names its corner, else `<role>_<corner>_<mat>` (the placeholder `wheels_rubber` that holds all four) */
const wheelName = (p: PkgPart, role: 'wheel' | 'brake', c: Corner): string => /^(wheel|brake)_[FR][LR](_|$)/.test(p.name) ? p.name : `${role}_${c}_${p.mat}`;
/** the axles' middle station: between the hubs', else the car's middle */
const midOf = (pkg: CarPkg, len: number): number => { const h = pkg.hubs; return h?.FL && h.RL ? (h.FL[0] + h.RL[0]) / 2 : len / 2; };
/** a part file's triangles, three corners each */
function trisOf(f: PkgFile, each: (a: V, b: V, c: V) => void): void {
  if ('tris' in f) { for (const t of f.tris) { const q = t.p; each([q[0]!, q[1]!, q[2]!], [q[3]!, q[4]!, q[5]!], [q[6]!, q[7]!, q[8]!]); } return; }
  const P = f.positions, I = f.indices ?? Array.from({ length: P.length / 3 }, (_, i) => i), v = (i: number): V => [P[i * 3]!, P[i * 3 + 1]!, P[i * 3 + 2]!];
  for (let t = 0; t + 2 < I.length; t += 3) each(v(I[t]!), v(I[t + 1]!), v(I[t + 2]!)); }

/** the stock preset a package's car takes when its car.json has no `suspension` block (its own kind of axle, a preset's points) */
export const PKG_SUSP: Record<string, PkgSusp> = { n33: { preset: 'bnr33' }, e46: { preset: 'f355', front: { type: 'macpherson' }, rear: { type: 'multilink' }, look: SUSPENSION.bnr33!.look },
  ae86: { preset: 'f355', front: { type: 'macpherson' }, rear: { type: 'multilink' }, look: SUSPENSION.bnr33!.look } };
const DEFAULT_PRESET = 'f355';
/** an axle's spec as another type (a strut from a wishbone's lower arm, a multilink's longer upper link: setup.ts axleFor's rule) */
function retype(A: AxleSpec, t: SuspType | undefined): AxleSpec {
  if (!t || A.type !== 'doubleWishbone') return A;
  if (t === 'macpherson') return strutOf(A, A.caster ?? 4);
  if (t === 'multilink') return A.kind === 'multilink' ? A : { ...A, kind: 'multilink', upper: { ...A.upper, len: Math.round(A.upper.len * 1.18), span: [A.upper.span[0] - 30, A.upper.span[1]] } };
  if (t === 'doubleWishbone') return { ...A, kind: 'doubleWishbone' };
  return A; }
/** an axle's across-car lengths (the arms, their spans, the strut's top) scaled by k */
function scaleAxle(A: AxleSpec, k: number): AxleSpec {
  if (k === 1 || A.type === 'beamLeaf') return A; const arm = <T extends { len: number; span: [number, number] }>(a: T): T => ({ ...a, len: Math.round(a.len * k), span: [a.span[0] * k, a.span[1] * k] });
  return A.type === 'macpherson' ? { ...A, lower: arm(A.lower), top: [A.top[0] * k, A.top[1]] } : { ...A, lower: arm(A.lower), upper: arm(A.upper) }; }
/** a corner's points from the package (the +y side's, mirrored to -y) over the ones made about the wheel */
function withPoints(H: Hardpoints, P: PkgSuspCorner): Hardpoints {
  const m = (v: V): V => [v[0], H.side * v[1], v[2]], arm = (a: { f: V; r: V; bj: V }) => ({ f: m(a.f), r: m(a.r), bj: m(a.bj) });
  const d0 = H.dampers[0]!, dampers = P.dampers?.map((d, i) => { const top = m(d.top), bot = m(d.bot), L = Math.hypot(top[0] - bot[0], top[1] - bot[1], top[2] - bot[2]), o = H.dampers[i] ?? d0;
    return { ...o, top, bot, seat: [L * 0.5, 30] as [number, number] }; });
  return { ...H, lower: arm(P.lower), ...(P.upper ? { upper: arm(P.upper) } : {}), ...(P.steer ? { steer: { ...H.steer, inner: m(P.steer.inner), outer: m(P.steer.outer) } } : {}), ...(dampers ? { dampers } : {}),
    ...(P.bar && H.bar ? { bar: { ...H.bar, pivot: m(P.bar.pivot), end: m(P.bar.end), link: m(P.bar.link) } } : {}) }; }

/** what a package's suspension is made of: the spec (its preset with the block's types, scale and look), the wheels it
 *  holds (each axle's: its station, half its track, the hub's height, the tyre's width, read off the wheel parts), its
 *  four corners' hardpoints (+y front, -y front, +y rear, -y rear), whether the wheels bring their own brakes. The physics
 *  of a package car takes its corners from here, as the picture does */
export interface PkgSuspBuilt { spec: SuspSpec; wheels: { f: SuspWheel; r: SuspWheel }; corners: Hardpoints[]; ownBrakes: boolean }
export function pkgSuspension(pkg: CarPkg, files: Record<string, PkgFile>, length = pkg.length ?? 4500): PkgSuspBuilt | null {
  const mid = midOf(pkg, length), box = new Map<Corner, number[]>(); let ownBrakes = false;
  // the wheels' bounds, corner by corner (the race model's; the close one's when the race model has no wheels)
  for (const L of [pkg as PkgLod, pkg.close]) { if (!L || box.size) continue;
    for (const p of L.parts) { const role = wheelRole(p), f = files[p.file]; if (!role || !f) continue; if (role === 'brake') { ownBrakes = true; continue; }
      trisOf(f, (a, b, c) => { const k = p.wheel ?? cornerAt((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3, mid); let B = box.get(k); if (!B) box.set(k, B = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]);
        for (const v of [a, b, c]) for (let i = 0; i < 3; i++) { B[i] = Math.min(B[i]!, v[i]!); B[i + 3] = Math.max(B[i + 3]!, v[i]!); } }); } }
  // each axle's wheel: the two sides' middles averaged (the rig mirrors one side), the hub's height its z (the ground at 0)
  const axle = (front: boolean): SuspWheel | null => { const ks: Corner[] = front ? ['FL', 'FR'] : ['RL', 'RR'], bs = ks.map(k => box.get(k)).filter((b): b is number[] => !!b);
    if (bs.length) { const av = (f: (b: number[]) => number) => bs.reduce((s, b) => s + f(b), 0) / bs.length, w = av(b => b[4]! - b[1]!), r = av(b => (b[2]! + b[5]!) / 2);
      return { x: av(b => (b[0]! + b[3]!) / 2), y: av(b => Math.abs((b[1]! + b[4]!) / 2)), r, w, rim: Math.round(r * 0.66), back: 0.6 * w / 2 }; }
    const h = pkg.hubs?.[ks[0]!] ?? pkg.hubs?.[ks[1]!]; return h ? { x: h[0], y: Math.abs(h[1]) - 112, r: h[2], w: 225, rim: Math.round(h[2] * 0.66), back: 0.6 * 225 / 2 } : null; };
  const f = axle(true), r = axle(false); if (!f || !r) return null;
  const B: PkgSusp = pkg.suspension ?? PKG_SUSP[pkg.car ?? ''] ?? {}, S = SUSPENSION[B.preset ?? DEFAULT_PRESET] ?? SUSPENSION[DEFAULT_PRESET]!, k = B.scale ?? 1;
  const spec: SuspSpec = { front: scaleAxle(retype(S.front, B.front?.type), k), rear: scaleAxle(retype(S.rear, B.rear?.type), k), look: { ...S.look, ...(B.look ?? {}) } };
  let corners: Hardpoints[]; try { corners = rigCorners(spec, { f, r }); } catch (e) { console.warn('car package suspension', e); return null; }
  // the package's own points where it gives them (and they solve; else the preset's, with a warning)
  corners = corners.map(H => { const P = B.points?.[H.front ? 'F' : 'R']; if (!P) return H; const G = withPoints(H, P);
    try { if (solve(G, 0).ok) return G; } catch { /* the preset's */ } console.warn('car package suspension: its points do not solve, the preset is used', H.front ? 'F' : 'R'); return H; });
  return { spec, wheels: { f, r }, corners, ownBrakes }; }

/** one level of detail of a package as a mesh (`files`: each part file by its name in car.json); its wheel parts named by
 *  their corners, the suspension built into it when `susp` is given (its detail: 1 the race model's, 2 the close one's) */
function lodMesh(L: PkgLod, files: Record<string, PkgFile>, o: { paint?: string; skin?: boolean; length?: number; mid?: number; susp?: PkgSuspBuilt | null; detail?: 1 | 2 }): Mesh {
  const b = new Build(); let x0 = Infinity, x1 = -Infinity; const mid = o.mid ?? (o.length ?? 4500) / 2;
  for (const p of L.parts) { const f = files[p.file]; if (!f) continue; const role = wheelRole(p);
    /* a wheel's part named by its corner: the whole part's when it says (`wheel`), else each triangle's by where it is */
    const nameAt = (cx: number, cy: number) => role ? wheelName(p, role, p.wheel ?? cornerAt(cx, cy, mid)) : p.name;
    if ('tris' in f) { for (const t of f.tris) { const [c, g, k] = look(t.m === 'paint' ? 'paint' : PKG_MATS[t.m] ? t.m : p.mat, o.paint); b.name(nameAt((t.p[0]! + t.p[3]! + t.p[6]!) / 3, (t.p[1]! + t.p[4]! + t.p[7]!) / 3)).mat(c, g, k);
        const q = t.p, v = (i: number): V => [q[i * 3]!, q[i * 3 + 1]!, q[i * 3 + 2]!]; b.tri(v(0), v(1), v(2)).normals(t.n); if (o.skin) b.skinUV(t.uv, CUT_MATS.has(t.m)); for (let i = 0; i < 9; i += 3) { x0 = Math.min(x0, q[i]!); x1 = Math.max(x1, q[i]!); } }
      continue; }
    const P = f.positions, N = f.normals, U = f.uvs, I = f.indices ?? Array.from({ length: P.length / 3 }, (_, i) => i), [c, g, k] = look(p.mat, o.paint), cut = CUT_MATS.has(p.mat); let nm = p.name; b.name(nm).mat(c, g, k);
    const v = (i: number): V => [P[i * 3]!, P[i * 3 + 1]!, P[i * 3 + 2]!];
    for (let t = 0; t + 2 < I.length; t += 3) { const [i, j, l] = [I[t]!, I[t + 1]!, I[t + 2]!];
      if (role) { const n = nameAt((P[i * 3]! + P[j * 3]! + P[l * 3]!) / 3, (P[i * 3 + 1]! + P[j * 3 + 1]! + P[l * 3 + 1]!) / 3); if (n !== nm) b.name(nm = n).mat(c, g, k); }
      b.tri(v(i), v(j), v(l));
      if (N && N.length === P.length) b.normals([i, j, l].flatMap(q => [N[q * 3]!, N[q * 3 + 1]!, N[q * 3 + 2]!]));
      if (o.skin && U && U.length * 3 === P.length * 2) b.skinUV([i, j, l].flatMap(q => [U[q * 2]!, U[q * 2 + 1]!]), cut); }
    for (let i = 0; i < P.length; i += 3) { x0 = Math.min(x0, P[i]!); x1 = Math.max(x1, P[i]!); } }
  // the suspension's linkage from its hardpoints (the TS cars' parts), the rig the renderer poses it and the wheels by
  let rig: SuspRig | undefined;
  if (o.susp) { try { rig = addSuspension(b, o.susp.spec, o.susp.wheels, { detail: o.detail ?? 2, corners: o.susp.corners, brakes: !o.susp.ownBrakes }).rig; } catch (e) { console.warn('car package suspension', e); } }
  const M = b.mesh(o.length ?? (x1 > x0 ? x1 - x0 : 4500)); if (rig) M.susp = rig;
  const hinges: PanelHinge[] = (L.hinges ?? []).map(h => ({ id: h.name, kind: hingeKind(h), parts: L.parts.filter(p => p.hinge === h.name).map(p => p.name), axis: [h.a, h.b] as const, open: h.open, ...(h.shut !== undefined ? { shut: h.shut } : {}) }))
    .filter(h => h.parts.length);
  if (hinges.length) M.hinges = hinges;
  return M; }

// ---- the live cluster (docs/systems/147 §5-11): the old TS cabins' instruments on a Blender package's dash ----
/** the dials a package's cluster shows: its own data (car.json interior.gauges), the red line the car's when given */
export function pkgGauges(pkg: CarPkg, o: { redline?: number } = {}): GaugeCar | null { const g = pkg.interior?.gauges; return g ? { ...g, ...(o.redline ? { redline: o.redline } : {}) } : null; }
/** the steering wheel's parts in a package (the interior kit's `wheel`, `wheel_<mat>`; never a road wheel's `wheel_FL_...`) */
const STEER_PART = /^wheel(_(painted|dark|rubber|cutout))?$/;
/** a package's mesh with the cluster laid on its dial places (faces drawn from data into the style atlas's interior cell,
 *  needles on bones: render/car/interior/blender.ts layDials) and its steering wheel on a bone of its own, posed from the
 *  drive's state as the TS cabins' are (gauges.ts stepDials, poseDials); the mesh's other parts and rigs kept */
function withCluster(M: Mesh, pkg: CarPkg, g: GaugeCar): Mesh {
  const A = pkg.interior?.anchors, places = A?.dials; if (!places?.length) return M;
  const b = new InteriorBuild(), dl: DialBone[] = layDials(b, places, gaugeSet(g)), D = b.mesh(M.length), dials: DialBone[] = [...dl];
  const n = M.n + D.n, off = (M.names ?? []).length, pos = new Float32Array(n * 9), col = new Uint8Array(n * 3), gloss = new Float32Array(n), part = new Int16Array(n), kind = new Uint8Array(n), tex = new Uint8Array(n), uv = new Float32Array(n * 9), dial = new Uint8Array(n);
  pos.set(M.pos); pos.set(D.pos, M.n * 9); col.set(M.col); col.set(D.col, M.n * 3); gloss.set(M.gloss); gloss.set(D.gloss, M.n); kind.set(M.kind); kind.set(D.kind, M.n); tex.set(M.tex); tex.set(D.tex, M.n);
  part.set(M.part); for (let t = 0; t < D.n; t++) part[M.n + t] = D.part[t]! + off; if (M.uv?.length === M.n * 9) uv.set(M.uv); if (D.uv) uv.set(D.uv, M.n * 9); if (D.dial) dial.set(D.dial, M.n);
  const skinUV = M.skinUV?.length === M.n * 6 ? new Float32Array(n * 6).fill(NaN) : undefined; if (skinUV) skinUV.set(M.skinUV!);
  const shade = M.shade?.length === M.n * 9 ? new Float32Array(n * 9) : undefined; if (shade) shade.set(M.shade!);
  // the steering wheel turns about its column (as interior/build.ts leaning: right across the car, up the rim's plane)
  const wc = A?.wheel, names = [...(M.names ?? []), ...(D.names ?? [])];
  if (wc) { const bone = dl.reduce((m, d) => Math.max(m, d.bone), 0) + 1, a = (A?.wheel_tilt ?? 0) * Math.PI / 180; let any = false;
    for (let t = 0; t < M.n; t++) if (STEER_PART.test(names[M.part[t]!] ?? '')) { dial[t] = bone; any = true; }
    if (any) dials.push({ id: 'steer', bone, pivot: wc, right: [0, -1, 0], up: [-Math.sin(a), 0, Math.cos(a)], min: -8, max: 8, a0: 0, a1: 0, rest: 0, tau: 0 }); }
  const bones = dials.reduce((m, d) => Math.max(m, d.bone), 0) + 1;
  return { ...M, n, pos, col, gloss, part, kind, tex, names, uv, dial, ...(skinUV ? { skinUV } : {}), ...(shade ? { shade } : {}), lines: [...(M.lines ?? []), ...(D.lines ?? [])], dials: { dials, bones, glow: g.glow ?? DASH_GLOW } }; }

/** the address of the package's own picture as pkgMesh lays it (the look trial's when it is on), or null */
const skinUrl = (pkg: CarPkg, base = ''): string | null => pkg.texture ? base + (trialFor(pkg.car) && pkg.texture_frl ? pkg.texture_frl : pkg.texture) : null;
/** a package as the car's mesh: its race model, its close-up one on it (Mesh.close) when it has one */
export function pkgMesh(pkg: CarPkg, files: Record<string, PkgFile>, o: { paint?: string; base?: string; /** false: no suspension (the body and wheels alone) */ suspension?: boolean; /** the cluster's dials (none: the package's own, pkgGauges) */ gauges?: GaugeCar | null } = {}): Mesh {
  const skin = !!pkg.texture, len = pkg.length ?? 4500, mid = midOf(pkg, len), susp = o.suspension === false ? null : pkgSuspension(pkg, files, len);
  const g = o.gauges === undefined ? pkgGauges(pkg) : o.gauges, clus = (X: Mesh) => g ? withCluster(X, pkg, g) : X;
  const M = clus(lodMesh(pkg, files, { ...o, skin, mid, susp, detail: 1, ...(pkg.length ? { length: pkg.length } : {}) }));
  if (pkg.close?.parts.length) { const C = clus(lodMesh({ ...pkg.close, hinges: pkg.close.hinges ?? pkg.hinges ?? [] }, files, { ...o, skin, mid, susp, detail: 2, length: M.length }));
    // the panels open by one state (the viewer's, in the race model's hinge order): the close model's hinges in that order
    const order = (M.hinges ?? C.hinges ?? []).map(h => h.id);
    if (C.hinges) C.hinges.sort((a, b) => (order.indexOf(a.id) + 1 || 99) - (order.indexOf(b.id) + 1 || 99)); if (!M.hinges && C.hinges) M.hinges = C.hinges.map(h => ({ ...h, parts: [] }));
    M.close = C; }
  const sk = skinUrl(pkg, o.base); if (sk) { const s = { url: sk }; M.skin = s; if (M.close) M.close.skin = s; }   /* the look trial's picture when it is on (read at load) */
  if (pkg.car && TRIAL_CARS.has(pkg.car)) { const cab = [...new Set([...pkg.parts, ...(pkg.close?.parts ?? [])].filter(p => p.interior).map(p => p.name))];
    M.trial = true; M.cabinNames = cab; if (M.close) { M.close.trial = true; M.close.cabinNames = cab; } }
  { const cp = cabPaintOf(pkg.interior?.paint, M.names ?? []); if (cp) M.cabPaint = cp; if (M.close) { const cc = cabPaintOf(pkg.interior?.paint, M.close.names ?? []); if (cc) M.close.cabPaint = cc; } }   /* the cabin painted, not lined (docs/systems/147 §5-11) */
  const eye = pkg.interior?.anchors?.eye; if (eye) { M.eye = eye; if (M.close) M.close.eye = eye; }   /* the viewer's 운전석 view */
  M.flushHull = true; if (M.close) M.close.flushHull = true;   /* its bolt-on panels' edges are seams, not silhouettes (docs/systems/139 §2-3a) */
  return M; }

/** where a package may be beside the page: the published preview's copy first, then the source tree (dev server) */
const bases = (id: string) => [`pkg/${id}/`, `render/car/${id}/pkg2/`, `../render/car/${id}/pkg2/`, `/render/car/${id}/pkg2/`];
export const PKG_BASES: Record<string, string[]> = { n33: bases('n33'), e46: bases('e46'), ae86: bases('ae86') };

type Fetch = (url: string) => Promise<{ ok: boolean; json(): Promise<unknown> }>;
const found = new Map<string, Promise<{ base: string; pkg: CarPkg } | null>>();
/** the package's index and where it was found (null: not there); asked once a page */
export function pkgIndex(id: string, get: Fetch = u => fetch(u)): Promise<{ base: string; pkg: CarPkg } | null> {
  let p = found.get(id); if (p) return p;
  p = (async () => { for (const base of PKG_BASES[id] ?? []) { try { const r = await get(base + 'car.json'); if (!r.ok) continue; const pkg = await r.json() as CarPkg; if (Array.isArray(pkg?.parts)) return { base, pkg }; } catch { /* try the next place */ } } return null; })();
  found.set(id, p); return p; }

/** a package as fetched: where it was found, its index and every part file it names (each kept once a page: the drive
 *  builds its mesh synchronously from here, and the physics reads its wheels and hardpoints, docs/systems/139 §2-3e) */
export interface PkgData { id: string; base: string; pkg: CarPkg; files: Record<string, PkgFile> }
const fetched = new Map<string, Promise<PkgData | null>>(), held = new Map<string, PkgData>();
/** the package and its part files, fetched once (null: the package is not there or a file is missing; asked again next time) */
export function pkgData(id: string, get: Fetch = u => fetch(u)): Promise<PkgData | null> {
  let p = fetched.get(id); if (p) return p;
  p = (async () => { const at = await pkgIndex(id, get); if (!at) return null;
    const names = [...new Set([...at.pkg.parts, ...(at.pkg.close?.parts ?? [])].map(p => p.file))], files: Record<string, PkgFile> = {};
    /* a published preview may carry every part file in one bundle (parts.json: file name -> part), one request instead of hundreds */
    try { const r = await get(at.base + 'parts.json'); if (r.ok) { const B = await r.json() as Record<string, PkgFile>; if (B && names.every(f => B[f])) { for (const f of names) files[f] = B[f]!; const D: PkgData = { id, base: at.base, pkg: at.pkg, files }; held.set(id, D); return D; } } } catch { /* no bundle: the files one by one */ }
    try { await Promise.all(names.map(async f => { const r = await get(at.base + f); if (!r.ok) throw new Error(f); files[f] = await r.json() as PkgFile; })); }
    catch (e) { console.warn('car package', id, e); return null; }
    const D: PkgData = { id, base: at.base, pkg: at.pkg, files }; held.set(id, D); return D; })();
  fetched.set(id, p); void p.then(D => { if (!D) fetched.delete(id); }); return p; }
/** the package if it is fetched already (the drive's synchronous build), else null */
export const pkgReady = (id: string): PkgData | null => held.get(id) ?? null;

/** the package fetched and its picture decoded (render/live/skinpics.ts): a car built from here is drawn with its
 *  picture from its first frame, never white while the file loads. The loading cover waits on this for the roster */
export async function preloadPkg(id: string, get?: Fetch): Promise<PkgData | null> {
  const D = await pkgData(id, get); if (!D) return null; const u = skinUrl(D.pkg, D.base); if (u) await skinPicture(u); return D; }
/** the package fetched and its picture decoded already (else preloadPkg first) */
export function pkgShown(id: string): boolean { const D = pkgReady(id); if (!D) return false; const u = skinUrl(D.pkg, D.base); return !u || typeof Image === 'undefined' || !!skinHeld(u); }

/** the package's mesh, its part files fetched (null: the package is not there or a file is missing) */
export async function loadPkg(id: string, o: { paint?: string; get?: Fetch } = {}): Promise<Mesh | null> {
  const D = await preloadPkg(id, o.get); if (!D) return null;
  return pkgMesh(D.pkg, D.files, { ...(o.paint ? { paint: o.paint } : {}), base: D.base }); }
