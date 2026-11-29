// Rays against a mesh (docs/systems/134): a small bounding-volume tree over chosen triangles and the first triangle a ray
// meets, both faces. Used by the cabin's closure (which shell faces the eye sees from the seats) and the leak check.
import type { Mesh, V } from './mesh';

export interface BVHNode { lo: V; hi: V; l?: BVHNode; r?: BVHNode; tris?: number[] }
function build(M: Mesh, tris: number[], depth = 0): BVHNode {
  const lo: V = [1e9, 1e9, 1e9], hi: V = [-1e9, -1e9, -1e9], P = M.pos;
  for (const t of tris) for (let i = 0; i < 9; i++) { const v = P[t * 9 + i]!, k = i % 3; if (v < lo[k]!) lo[k] = v; if (v > hi[k]!) hi[k] = v; }
  if (tris.length <= 8 || depth > 24) return { lo, hi, tris };
  const ax = [0, 1, 2].reduce((a, k) => hi[k]! - lo[k]! > hi[a]! - lo[a]! ? k : a, 0), c = (t: number) => P[t * 9 + ax]! + P[t * 9 + 3 + ax]! + P[t * 9 + 6 + ax]!;
  const s = tris.slice().sort((a, b) => c(a) - c(b)), h = s.length >> 1;
  return { lo, hi, l: build(M, s.slice(0, h), depth + 1), r: build(M, s.slice(h), depth + 1) }; }
function boxHit(n: BVHNode, o: V, inv: V, tmax: number): boolean { let t0 = 0, t1 = tmax;
  for (let k = 0; k < 3; k++) { let a = (n.lo[k]! - o[k]!) * inv[k]!, b = (n.hi[k]! - o[k]!) * inv[k]!; if (a > b) [a, b] = [b, a]; t0 = Math.max(t0, a); t1 = Math.min(t1, b); if (t0 > t1) return false; } return true; }
/** the first triangle a ray meets (Moller-Trumbore, both faces) and how far */
export function firstHit(M: Mesh, root: BVHNode, o: V, d: V, tmax: number): { t: number; tri: number } | null {
  const inv: V = [1 / d[0], 1 / d[1], 1 / d[2]], P = M.pos; let best = tmax, tri = -1; const st: BVHNode[] = [root];
  while (st.length) { const n = st.pop()!; if (!boxHit(n, o, inv, best)) continue; if (n.l) { st.push(n.l, n.r!); continue; }
    for (const t of n.tris!) { const q = t * 9, ax = P[q]!, ay = P[q + 1]!, az = P[q + 2]!, e1x = P[q + 3]! - ax, e1y = P[q + 4]! - ay, e1z = P[q + 5]! - az, e2x = P[q + 6]! - ax, e2y = P[q + 7]! - ay, e2z = P[q + 8]! - az;
      const px = d[1] * e2z - d[2] * e2y, py = d[2] * e2x - d[0] * e2z, pz = d[0] * e2y - d[1] * e2x, det = e1x * px + e1y * py + e1z * pz; if (Math.abs(det) < 1e-9) continue;
      const f = 1 / det, sx = o[0] - ax, sy = o[1] - ay, sz = o[2] - az, u = f * (sx * px + sy * py + sz * pz); if (u < 0 || u > 1) continue;
      const qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x, v = f * (d[0] * qx + d[1] * qy + d[2] * qz); if (v < 0 || u + v > 1) continue;
      const tt = f * (e2x * qx + e2y * qy + e2z * qz); if (tt > 1 && tt < best) { best = tt; tri = t; } } }
  return tri < 0 ? null : { t: best, tri }; }

/** the tree over a mesh's triangles (all, or the ones listed) */
export const meshBVH = (M: Mesh, tris?: number[]): BVHNode => build(M, tris ?? Array.from({ length: M.n }, (_, t) => t));
