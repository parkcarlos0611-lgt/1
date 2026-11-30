// The far backdrop round a track (docs/systems/142 section 8): as FR Legends rings its courses with flat painted tree
// lines and hills, so the horizon is never bare. Data only (the GPU side is render/live/backdrop.ts):
//  - the rings: the convex hull of the track and its woods, pushed out by a distance and sampled evenly, so a ring never
//    crosses the road or a tree; each carries its length along (u) for a silhouette that closes without a seam;
//  - the fill: clumps of trees laid in the bare fields between the woods along the fence and the near ring;
//  - each track's tints and heights, picked from its key (deterministic).
import type { Track } from './track';
import type { Scenery, Tree } from './scenery';
import { edgeAt, roadGrid } from './trackside';

/** one ring: its points (closed, the last joins the first), the length along at each, the whole length */
export interface Ring { pts: [number, number][]; u: number[]; per: number }

/** the convex hull of points (counter-clockwise, monotone chain) */
export function hull(P: [number, number][]): [number, number][] { const p = P.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); if (p.length < 3) return p;
  const cr = (o: [number, number], a: [number, number], b: [number, number]) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo: [number, number][] = [], hi: [number, number][] = [];
  for (const q of p) { while (lo.length >= 2 && cr(lo[lo.length - 2]!, lo[lo.length - 1]!, q) <= 0) lo.pop(); lo.push(q); }
  for (let i = p.length - 1; i >= 0; i--) { const q = p[i]!; while (hi.length >= 2 && cr(hi[hi.length - 2]!, hi[hi.length - 1]!, q) <= 0) hi.pop(); hi.push(q); }
  lo.pop(); hi.pop(); return lo.concat(hi); }

/** a convex (counter-clockwise) outline pushed out by d (round corners), then sampled every `step` m or so (at least 64, at most `maxN` points) */
export function ringAround(H: [number, number][], d: number, step = 20, maxN = 768): Ring { const out: [number, number][] = [], n = H.length;
  for (let i = 0; i < n; i++) { const a = H[(i + n - 1) % n]!, b = H[i]!, c = H[(i + 1) % n]!;
    const a0 = Math.atan2(-(b[0] - a[0]), b[1] - a[1]); let a1 = Math.atan2(-(c[0] - b[0]), c[1] - b[1]); while (a1 < a0) a1 += Math.PI * 2;   // the outward normals of the edges before and after (right of travel, counter-clockwise)
    const k = Math.max(1, Math.ceil((a1 - a0) / 0.1)); for (let j = 0; j <= k; j++) { const t = a0 + (a1 - a0) * j / k; out.push([b[0] + Math.cos(t) * d, b[1] + Math.sin(t) * d]); } }
  const cum = [0]; for (let i = 1; i <= out.length; i++) { const p = out[i - 1]!, q = out[i % out.length]!; cum.push(cum[i - 1]! + Math.hypot(q[0] - p[0], q[1] - p[1])); }
  const per = cum[out.length]!, N = Math.max(64, Math.min(maxN, Math.round(per / step))), pts: [number, number][] = [], u: number[] = []; let j = 0;
  for (let i = 0; i < N; i++) { const s = per * i / N; while (cum[j + 1]! < s) j++; const p = out[j]!, q = out[(j + 1) % out.length]!, f = (s - cum[j]!) / Math.max(1e-9, cum[j + 1]! - cum[j]!);
    pts.push([p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]); u.push(s); }
  return { pts, u, per }; }

/** a track's backdrop: its look and the rings round it */
export interface BackdropDef { seed: number; /** near tree line, mid hills: distances out from the hull (m) */ ring: [Ring, Ring]; look: BackdropLook }
/** the look: heights (m) and tints (sRGB 0..1) per layer; the far mountains on a circle round the eye */
export interface BackdropLook { treeH: number; hillH: number; mountH: number; snow: boolean;
  tree: [number, number, number][]; hill: [number, number, number][]; mount: [number, number, number][] }
const hx = (h: string): [number, number, number] => [parseInt(h.slice(1, 3), 16) / 255, parseInt(h.slice(3, 5), 16) / 255, parseInt(h.slice(5, 7), 16) / 255];
/** per track (by its key): [light, mid, dark, back row] tones. FR Legends' flat greens, the far layers bluer and paler */
const LOOKS: Record<string, BackdropLook> = {
  // the Surrey woods: broadleaf, the downs behind, a soft blue far range
  millbrook: { treeH: 26, hillH: 150, mountH: 560, snow: false, tree: ['#6f9a4c', '#4c7a3c', '#33573a', '#5f8a5e'].map(hx), hill: ['#6e9a64', '#55805a', '#44694c', '#7fa08a'].map(hx), mount: ['#97aecb', '#7d95b6', '#6a82a3', '#adc0d6'].map(hx) },
  // a park course: warmer, more pines; rolling hills
  road: { treeH: 24, hillH: 130, mountH: 500, snow: false, tree: ['#7a9a48', '#52763a', '#3a5534', '#68875a'].map(hx), hill: ['#7f9c62', '#66845a', '#52704c', '#8ea383'].map(hx), mount: ['#a2b0c4', '#8798b2', '#74869f', '#b6c3d2'].map(hx) },
  // the long test bowl: dark pine forest, a high snowy range far off
  speed: { treeH: 28, hillH: 170, mountH: 760, snow: true, tree: ['#5f8a4a', '#3f6838', '#2b4a31', '#557a5c'].map(hx), hill: ['#5f8a6c', '#4c745c', '#3d604f', '#7b9c8c'].map(hx), mount: ['#9eb2cc', '#7f95b5', '#6b82a3', '#eef3f6'].map(hx) } };

/** a small seeded random (the same stream every time) */
const rand = (seed: number) => { let r = seed % 2147483646 + 1; return () => { r = (r * 16807) % 2147483647; return r / 2147483647; }; };

/** the backdrop for a track (`key`: its id in race/tracks.ts, for its look) and its (filled) scenery */
export function backdropOf(T: Track, S: Scenery, key: string): BackdropDef { const P: [number, number][] = [];
  for (let i = 0; i < T.nodes.length; i += 5) { const n = T.nodes[i]!; P.push([n.x, n.y]); }
  for (const t of S.trees ?? []) P.push([t.x, t.y]);
  const H = hull(P), seed = Math.round(T.length * 7) % 100000 + 11;
  return { seed, ring: [ringAround(H, 90, 18), ringAround(H, 420, 30)], look: LOOKS[key] ?? LOOKS.millbrook! }; }

/** the bare fields filled: clumps of 4 to 10 trees laid on a 45 m grid between `dMin` (at least 8 m behind the edge's
 *  fence) and `dMax` m from the road, fewer further out, none where a tree of the woods already stands within 18 m.
 *  `share`: how many of the grid's cells get a clump (0..1). Ranks are random, so the density setting thins them */
export function fillWoods(T: Track, S: Scenery, share = 0.5, dMin = 40, dMax = 320, seed = 4242): Scenery { const W2 = T.spec.width / 2, near = roadGrid(T, Math.ceil(dMax / 1.4)), rnd = rand(seed + Math.round(T.length));
  const old = S.trees ?? [], grid = new Map<string, Tree[]>(), C = 20, key = (x: number, y: number) => `${Math.floor(x / C)},${Math.floor(y / C)}`;
  for (const t of old) (grid.get(key(t.x, t.y)) ?? grid.set(key(t.x, t.y), []).get(key(t.x, t.y))!).push(t);
  const crowded = (x: number, y: number, r: number) => { const i = Math.floor(x / C), j = Math.floor(y / C); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const t of grid.get(`${i + a},${j + b}`) ?? []) if ((t.x - x) ** 2 + (t.y - y) ** 2 < r * r) return true; return false; };
  /** how far a point is from the road, and whether that is far enough (behind the fence) */
  const clear = (x: number, y: number): number | null => { const q = near(x, y); if (!isFinite(q.d)) return q.d; const n = T.nodes[q.s]!, side = Math.sign(-(x - n.x) * Math.sin(n.h) + (y - n.y) * Math.cos(n.h)) || 1;
    const fence = S.edge ? edgeAt(S.edge, q.s, side).fenceOff : W2 + 6; return q.d >= Math.max(W2 + dMin, fence + 8) ? q.d : null; };
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity; for (const n of T.nodes) { x0 = Math.min(x0, n.x); x1 = Math.max(x1, n.x); y0 = Math.min(y0, n.y); y1 = Math.max(y1, n.y); }
  const add: Tree[] = [], G = 45;
  for (let x = x0 - dMax; x <= x1 + dMax; x += G) for (let y = y0 - dMax; y <= y1 + dMax; y += G) { const a = rnd(), cx = x + rnd() * G, cy = y + rnd() * G;
    const d = clear(cx, cy); if (d === null || d > dMax || !isFinite(d)) continue;
    if (a > share * (1 - 0.55 * Math.max(0, (d - 120) / (dMax - 120)))) continue; if (crowded(cx, cy, 18)) continue;
    const n = 4 + Math.floor(rnd() * 7), R = 8 + rnd() * 12, pine = rnd() < 0.35;
    for (let k = 0; k < n; k++) { const ang = rnd() * Math.PI * 2, r = R * Math.sqrt(rnd()), tx = cx + Math.cos(ang) * r, ty = cy + Math.sin(ang) * r; if (clear(tx, ty) === null) continue;
      const b = rnd(), kind = pine ? (b < 0.75 ? 1 : 0) : b < 0.62 ? 0 : b < 0.78 ? 2 : b < 0.9 ? 1 : 3;
      add.push({ x: tx, y: ty, z: -0.03, kind, size: 0.8 + rnd() * 0.45, heading: rnd() * Math.PI * 2, rank: rnd() }); } }
  return { ...S, trees: old.concat(add) }; }

/** a cleared track's surroundings dressed for the horizon: the fields filled, the backdrop worked out */
export function dressScenery(T: Track, S: Scenery, key: string, share = 0.5): Scenery { const F = fillWoods(T, S, share); return { ...F, backdrop: backdropOf(T, F, key) }; }
