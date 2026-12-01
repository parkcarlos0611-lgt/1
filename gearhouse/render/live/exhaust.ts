// The exhaust's tips found on a car's mesh (docs/systems/128): the triangles of the parts named exhaust or tailpipe,
// gathered into pipes (triangles touching or near one another), each pipe's mouth where it ends: at the back for a pipe
// running along the car, at the side for one running across it, underneath for one pointing down. Twin, quad and side
// exits each give their own tips. Pure; the mesh's own frame (mm: x back from the nose, y left, z up).
import type { Mesh } from '../car/mesh';
export interface ExhaustTip { /** the mouth's centre, mm */ p: [number, number, number]; /** the way it points (unit) */ d: [number, number, number] }
const TIP_PART = /^(exhaust|tailpipe)/i;
export function exhaustTips(M: Mesh, max = 4): ExhaustTip[] {
  const names = M.names ?? [], tris: number[] = []; for (let t = 0; t < M.n; t++) if (TIP_PART.test(names[M.part[t]!] ?? '')) tris.push(t);
  if (!tris.length) return [];
  const c = tris.map(t => [0, 1, 2].map(a => (M.pos[t * 9 + a]! + M.pos[t * 9 + 3 + a]! + M.pos[t * 9 + 6 + a]!) / 3));
  // single linkage: a triangle 90 mm or nearer another is the same pipe
  const id = tris.map((_, i) => i), root = (i: number): number => (id[i] === i ? i : (id[i] = root(id[i]!)));
  for (let i = 0; i < c.length; i++) for (let j = i + 1; j < c.length; j++) { const a = c[i]!, b = c[j]!; if ((a[0]! - b[0]!) ** 2 + (a[1]! - b[1]!) ** 2 + (a[2]! - b[2]!) ** 2 < 90 * 90) id[root(i)] = root(j); }
  const groups = new Map<number, number[]>(); tris.forEach((t, i) => { const r = root(i); (groups.get(r) ?? groups.set(r, []).get(r)!).push(t); });
  const out: ExhaustTip[] = [];
  for (const g of groups.values()) { const v: number[][] = []; for (const t of g) for (let k = 0; k < 3; k++) v.push([M.pos[t * 9 + k * 3]!, M.pos[t * 9 + k * 3 + 1]!, M.pos[t * 9 + k * 3 + 2]!]);
    const lo = [0, 1, 2].map(a => Math.min(...v.map(p => p[a]!))), hi = [0, 1, 2].map(a => Math.max(...v.map(p => p[a]!))), ext = [0, 1, 2].map(a => hi[a]! - lo[a]!);
    if (Math.max(...ext) < 20) continue;   // a speck, not a pipe
    const ax = ext[0]! >= ext[1]! && ext[0]! >= ext[2]! ? 0 : ext[1]! >= ext[2]! ? 1 : 2, mid = (lo[1]! + hi[1]!) / 2;
    // its mouth's end: the back (x the most), the outside (|y| the most), or the bottom
    const sgn = ax === 0 ? 1 : ax === 1 ? (mid >= 0 ? 1 : -1) : -1, end = sgn > 0 ? hi[ax]! : lo[ax]!, rim = v.filter(p => Math.abs(p[ax]! - end) < 15);
    const p = [0, 1, 2].map(a => rim.reduce((s, q) => s + q[a]!, 0) / rim.length) as [number, number, number], d: [number, number, number] = [0, 0, 0]; d[ax] = sgn;
    out.push({ p, d }); }
  // the rearmost first (a quad's outer pair last cut when there are more than max)
  return out.sort((a, b) => b.p[0] - a.p[0]).slice(0, max); }
