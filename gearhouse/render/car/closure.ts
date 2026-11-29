// The cabin's closure (docs/systems/134): the inner trim a body shell needs so that, from the seats, no bare skin, gap
// or exterior part shows. Generic for every model body (any frame stretch, the race and the close-up cabins alike): it
// reads only the shell's mesh and the cabin's anchors, never a car's own numbers.
//   lining    every painted shell face the seats can see (rays from the driver's, the passenger's and, in a car with
//             rear seats, the rear eyes; through glass does not count) copied a little inward toward the eye in the
//             trim's colour: the headliner (faces looking down), the A, B and C pillars' trims, the rear quarters
//   seals     a dark rubber weatherstrip round every pane's inner edge, standing just proud of the lining, so each
//             window opening reads as a trimmed frame
//   belt      the window sill on each door: a cap from the door glass's foot in to the door card's face, the
//             weatherstrip at the glass, its fascia turned down to the card (no void between the card and the skin)
//   bulkhead  where the cabin's rear wall stops short of the rear glass (a mid- or rear-engined car's engine bay behind
//             the seats), the wall carried up to the glass's foot and out to the lining, so the bay never shows
// The parts are named after the shell part they finish (`roofLining`, `doorGlassSeal`, `doorGlassBelt`), so a panel's
// hinge takes its own (render/car/bodies.ts withPanels adds the `Lining`, `Seal`, `Belt` of each hinged part).
import { Build, KINDS, type Mesh, type V } from './mesh';
import type { CabinAnchors } from './interior/anchors';
import { meshBVH, firstHit } from './raycast';

const GLASS = KINDS.indexOf('glass'), PAINT = KINDS.indexOf('paint');
/** the switch (a picture or a number of how the cabin was before: tools/ref/cabinleak.ts `closure=0`, the style page
 *  `?closure=0`): off, no closure, the panels' insides as before and the generic interior without its rear quarters */
export const CABIN_CLOSURE = { on: true };
/** how far the lining stands in from the skin (mm): more than a drawn line's lift toward the eye (4 mm), so the body's
 *  outside lines stay behind it */
export const LINING_DEPTH = 10;
/** the parts the closure adds to a finished panel's own (a door's lining, its glass's seal and sill cap) */
export const CLOSURE_SUFFIXES = ['Lining', 'Seal', 'Belt'] as const;
export interface ClosureTrim { /** the pillars' and quarters' trim */ pillar: string; /** the headliner */ headliner: string; /** the weatherstrip's rubber */ seal?: string }
export interface ClosureOptions { /** shell parts left alone (an opening panel finishes its own inside: render/car/panels.ts) */ skip?: readonly string[];
  /** the interior that goes in (its dash, seats and cards hide some of the shell: no lining behind them) */ occluder?: Mesh;
  /** the door glass parts: their foot gets the window sill cap */ doorGlass?: readonly string[] }

type Eye = V;
const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a: V, b: V): V => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a: V, k: number): V => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a: V): V => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const key = (p: V) => `${Math.round(p[0] * 2)},${Math.round(p[1] * 2)},${Math.round(p[2] * 2)}`;
const pt = (M: Mesh, t: number, i: number): V => [M.pos[t * 9 + i * 3]!, M.pos[t * 9 + i * 3 + 1]!, M.pos[t * 9 + i * 3 + 2]!];

/** two meshes' triangles in one (only the places and kinds: what the rays need); the first's keep their numbers */
function joinTris(a: Mesh, b: Mesh): Mesh { const keep: number[] = []; for (let t = 0; t < b.n; t++) if (!/^driver/.test(b.names?.[b.part[t]!] ?? '')) keep.push(t);   // the driver is not in the way (the eyes are in his helmet)
  const n = a.n + keep.length, pos = new Float32Array(n * 9), kind = new Uint8Array(n), part = new Int16Array(n); pos.set(a.pos); kind.set(a.kind); part.set(a.part);
  keep.forEach((t, i) => { pos.set(b.pos.subarray(t * 9, t * 9 + 9), (a.n + i) * 9); kind[a.n + i] = b.kind[t]!; part[a.n + i] = -1; });
  return { ...a, n, pos, kind, part }; }
/** the eyes the closure looks from: the driver's and the passenger's (the cockpit camera's place, 635 mm over the hip
 *  point), and in a car with rear seats two more over them */
export function cabinEyes(A: CabinAnchors): Eye[] { const [hx, hy, hz] = A.hip, e: Eye[] = [[hx + 25, hy, hz + 635], [hx + 25, -hy, hz + 635]];
  if (A.rear) { const x = A.rear.seatX[1] - 80; e.push([x, Math.abs(hy) * 0.85, hz + 560], [x, -Math.abs(hy) * 0.85, hz + 560]); } return e; }
/** the box of shell faces the closure may line: the screen's foot to well behind the seats, the sill up */
function zone(A: CabinAnchors): (c: V) => boolean { const x0 = Math.min(A.screenFoot[0], A.dashX) - 200, x1 = Math.max(A.rearX, A.rear?.shelf[0] ?? 0) + 700, z0 = A.sillZ - 30;
  return c => c[0] >= x0 && c[0] <= x1 && c[2] >= z0; }

/** the closure's faces for a body shell (a mesh to join after the car's), and what it found (for the tests and the doc) */
export function cabinClosure(M: Mesh, A: CabinAnchors, T: ClosureTrim, o: ClosureOptions = {}): { mesh: Mesh; lined: number; seals: number; belts: number; bulkhead: boolean } {
  if (!CABIN_CLOSURE.on) return { mesh: new Build().mesh(M.length), lined: 0, seals: 0, belts: 0, bulkhead: false };
  const names = M.names ?? [], skip = new Set(o.skip ?? []), inZone = zone(A), eyes = cabinEyes(A), R = o.occluder ? joinTris(M, o.occluder) : M, root = meshBVH(R), b = new Build();
  const cen = (t: number): V => { const a = pt(M, t, 0), c = pt(M, t, 1), d = pt(M, t, 2); return [(a[0] + c[0] + d[0]) / 3, (a[1] + c[1] + d[1]) / 3, (a[2] + c[2] + d[2]) / 3]; };
  const nrm = (t: number): V => { const a = pt(M, t, 0); return cross(sub(pt(M, t, 1), a), sub(pt(M, t, 2), a)); };
  const nearEye = (p: V): Eye => eyes.reduce((best, e) => Math.hypot(...sub(e, p)) < Math.hypot(...sub(best, p)) ? e : best, eyes[0]!);
  const cand = new Uint8Array(M.n); for (let t = 0; t < M.n; t++) if (M.kind[t] === PAINT && !skip.has(names[M.part[t]!] ?? '') && inZone(cen(t))) cand[t] = 1;
  // ---- which painted faces the seats see: aim at each candidate's middle and its corners drawn in a little; the first
  //      face met counts (through glass: the outside, not lined) ----
  const seen = new Uint8Array(M.n);
  const look = (e: Eye, p: V) => { const d = sub(p, e), L = Math.hypot(...d); if (L < 1) return; const h = firstHit(R, root, e, mul(d, 1 / L), L + 4); if (h && h.tri < M.n && cand[h.tri]) seen[h.tri] = 1; };
  for (let t = 0; t < M.n; t++) { if (!cand[t]) continue; const c = cen(t); for (const e of eyes) { look(e, c); for (let i = 0; i < 3; i++) look(e, add(c, mul(sub(pt(M, t, i), c), 0.8))); } }
  // one ring more round what is seen (a face seen in part), and the welded points' normals turned toward the eye
  const vt = new Map<string, number[]>(); for (let t = 0; t < M.n; t++) if (cand[t]) for (let i = 0; i < 3; i++) { const k = key(pt(M, t, i)); let l = vt.get(k); if (!l) vt.set(k, l = []); l.push(t); }
  const lined = new Uint8Array(M.n); for (let t = 0; t < M.n; t++) if (seen[t]) { lined[t] = 1; for (let i = 0; i < 3; i++) for (const u of vt.get(key(pt(M, t, i)))!) lined[u] = 1; }
  const inward = (t: number): V => { const n = unit(nrm(t)), c = cen(t); return dot(n, sub(nearEye(c), c)) >= 0 ? n : mul(n, -1); };
  const vn = new Map<string, V>(); for (let t = 0; t < M.n; t++) if (lined[t]) { const n = inward(t), w = Math.hypot(...nrm(t)); for (let i = 0; i < 3; i++) { const k = key(pt(M, t, i)), s = vn.get(k) ?? [0, 0, 0]; vn.set(k, add(s, mul(n, w))); } }
  const off = (p: V, d: number): V => add(p, mul(unit(vn.get(key(p)) ?? [0, 0, 0]), d));
  // ---- the lining: by its shell part, the headliner where it looks down ----
  const groups = new Map<string, number[]>(); let nLined = 0;
  for (let t = 0; t < M.n; t++) { if (!lined[t]) continue; const head = inward(t)[2] < -0.55, g = `${names[M.part[t]!] ?? 'shell'}|${head ? 1 : 0}`; let l = groups.get(g); if (!l) groups.set(g, l = []); l.push(t); nLined++; }
  for (const [g, ts] of groups) { const [nm, head] = g.split('|'); b.name(`${nm}Lining`).mat(head === '1' ? T.headliner : T.pillar, 0.08, 'plain');
    for (const t of ts) { const n = inward(t), P = [0, 1, 2].map(i => off(pt(M, t, i), LINING_DEPTH)), f = dot(cross(sub(P[1]!, P[0]!), sub(P[2]!, P[0]!)), n) >= 0; f ? b.tri(P[0]!, P[1]!, P[2]!) : b.tri(P[0]!, P[2]!, P[1]!); } }
  // ---- the weatherstrips: each pane's outline (edges one of its faces uses), a strip laid from the glass's edge out
  //      over the opening's rim, just proud of the lining ----
  const panes = new Map<number, number[]>(); for (let t = 0; t < M.n; t++) if (M.kind[t] === GLASS && inZone(cen(t))) { const p = M.part[t]!; let l = panes.get(p); if (!l) panes.set(p, l = []); l.push(t); }
  let nSeal = 0, nBelt = 0; const SEAL = T.seal ?? '#141416', W = 14, doorGlass = new Set(o.doorGlass ?? []);
  for (const [p, ts] of panes) { const use = new Map<string, [V, V, number, number]>();
    for (const t of ts) for (let i = 0; i < 3; i++) { const a = pt(M, t, i), c = pt(M, t, (i + 1) % 3), ka = key(a), kc = key(c), ek = ka < kc ? `${ka}|${kc}` : `${kc}|${ka}`, u = use.get(ek); use.set(ek, u ? [u[0], u[1], u[2], u[3] + 1] : [a, c, t, 1]); }
    const edges = [...use.values()].filter(e => e[3] === 1); if (!edges.length) continue;
    const nm = names[p] ?? 'glass'; b.name(`${nm}Seal`).mat(SEAL, 0.25, 'plain');
    const bottom: [V, V, V, V][] = [];   // a door glass's foot: its edges, the face's inward normal and the outward way in its plane
    for (const [a, c, t] of edges) { const mid = mul(add(a, c), 0.5), e = nearEye(mid); let n = unit(nrm(t)); if (dot(n, sub(e, mid)) < 0) n = mul(n, -1);
      const along = unit(sub(c, a)), third = [0, 1, 2].map(i => pt(M, t, i)).find(q => key(q) !== key(a) && key(q) !== key(c))!; let out = unit(cross(along, n)); if (dot(out, sub(mid, third)) < 0) out = mul(out, -1);
      const lift = LINING_DEPTH + 3, A1 = add(add(a, mul(n, lift)), mul(out, W)), C1 = add(add(c, mul(n, lift)), mul(out, W)), A2 = add(a, mul(out, -3)), C2 = add(c, mul(out, -3));
      b.quad(A2, C2, C1, A1); nSeal++;   // one bevelled strip: from the glass's edge out over the rim to just proud of the lining
      if (doorGlass.has(nm) && out[2] < -0.6) bottom.push([a, c, n, out]); }
    // the window sill on the door: from the glass's foot in to the card's face (the door skin's inside at the belt, less the card), a fascia down to the card
    if (bottom.length) { b.name(`${nm}Belt`).mat(T.pillar, 0.12, 'plain'); const cardY = (A.doorIn?.[A.doorIn.length - 1]?.[1] ?? A.half) - 16;
      for (const [a, c] of bottom) { const s = Math.sign(a[1]) || 1, ya = s * Math.min(Math.abs(a[1]) - 4, cardY), yc = s * Math.min(Math.abs(c[1]) - 4, cardY), za = a[2] - 6, zc = c[2] - 6;
        const a1: V = [a[0], a[1] - s * 4, za], c1: V = [c[0], c[1] - s * 4, zc], a2: V = [a[0], ya - s * 8, za], c2: V = [c[0], yc - s * 8, zc], a3: V = [a[0], ya - s * 8, Math.min(za - 60, A.beltZ - 20)], c3: V = [c[0], yc - s * 8, Math.min(zc - 60, A.beltZ - 20)];
        b.quad(a1, c1, c2, a2).quad(a2, c2, c3, a3); nBelt++; } } }
  // ---- the bulkhead behind the seats: the rear wall carried up to the rear glass's foot where it stops short ----
  let bulk = false; const rear = [...panes.entries()].filter(([, ts]) => ts.some(t => cen(t)[0] > A.hip[0] + 250 && Math.abs(unit(nrm(t))[0]) > 0.35));
  if (!A.rear && rear.length) { let xf = -1e9, zf = 1e9; for (const [, ts] of rear) for (const t of ts) for (let i = 0; i < 3; i++) { const q = pt(M, t, i); if (q[2] < zf - 1) { zf = q[2]; xf = q[0]; } else if (Math.abs(q[2] - zf) < 1 && q[0] < xf) xf = q[0]; }
    if (zf > A.shelfZ + 40) { const x0 = A.rearX + 70, hr = (A.rearHalf ?? A.half) + 40, x1 = Math.max(x0, xf - 20), z0 = A.shelfZ - 10, z1 = zf + 10;
      b.name('cabinBulkhead').mat(T.pillar, 0.08, 'plain'); b.quad([x0, -hr, z0], [x0, hr, z0], [x1, hr, z1], [x1, -hr, z1]); bulk = true; } }
  return { mesh: b.mesh(M.length), lined: nLined, seals: nSeal, belts: nBelt, bulkhead: bulk }; }

/** the trim's colours for the closure from the interior's own: the pillars in the door cards' colour, the headliner a
 *  step lighter (a cloth lining) */
export function closureTrim(door: string): ClosureTrim { const v = parseInt(door.slice(1), 16), c = [(v >> 16) & 255, (v >> 8) & 255, v & 255], h = c.map(x => Math.round(x + (196 - x) * 0.38));
  return { pillar: door, headliner: '#' + h.map(x => x.toString(16).padStart(2, '0')).join('') }; }
