// The drawn panel lines as shallow grooves (docs/systems/132 §2): which lines are grooves, the surface's normal under
// each of their points (so the shader knows the line's two sides on the surface), and the opening panel a line rides
// with (a door's, bonnet's or boot's own outline turns with it). Pure: no GPU here.
import { KINDS, type Mesh, type MeshLine, type V } from '../car/mesh';

/** the kinds of line drawn as a groove (a gap between two panels, or a panel's own pressed line); character creases,
 *  glass, lamps and trim stay plain ink lines */
export const GROOVE_KINDS: readonly MeshLine['kind'][] = ['door', 'bonnet', 'boot', 'bumper', 'panel'];
/** the kinds of line that may ride an opening panel's hinge */
const PANEL_KINDS: readonly MeshLine['kind'][] = ['door', 'bonnet', 'boot'];
const PAINT = KINDS.indexOf('paint');

/** the closest point of triangle abc to p (Ericson, Real-Time Collision Detection 5.1.5), as its squared distance */
export function triDist2(p: V, a: V, b: V, c: V): number {
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a), d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) return d2v(p, a);
  const bp = sub(p, b), d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) return d2v(p, b);
  const vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) { const v = d1 / (d1 - d3); return d2v(p, add(a, ab, v)); }
  const cp = sub(p, c), d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) return d2v(p, c);
  const vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) { const w = d2 / (d2 - d6); return d2v(p, add(a, ac, w)); }
  const va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { const w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return d2v(p, add(b, sub(c, b), w)); }
  const den = 1 / (va + vb + vc), v = vb * den, w = vc * den; return d2v(p, [a[0] + ab[0] * v + ac[0] * w, a[1] + ab[1] * v + ac[1] * w, a[2] + ab[2] * v + ac[2] * w]); }
const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const add = (a: V, d: V, k: number): V => [a[0] + d[0] * k, a[1] + d[1] * k, a[2] + d[2] * k], d2v = (a: V, b: V) => { const d = sub(a, b); return dot(d, d); };

/** what a line needs to be drawn as a groove: a normal at each point (unit, outward), the groove flag, the hinge bone it rides (0 none) */
export interface LineFrame { nrm: V[]; groove: boolean; bone: number }

/** each line's frame. `tris`: the triangles to look in (default all); `panelBone`: each triangle's opening panel's bone
 *  (render/car/hinge.ts panelBones; 0 fixed). Looks within `reach` mm of each point; a line kind that may ride a panel
 *  goes with the panel whose skin lies nearest its middle (within `reach`) */
export function lineFrames(M: Mesh, lines: readonly MeshLine[], o: { tris?: readonly number[]; panelBone?: Uint8Array; reach?: number } = {}): LineFrame[] {
  const R = o.reach ?? 14, C = 60, cells = new Map<string, number[]>(), P = M.pos, T = o.tris ?? Array.from({ length: M.n }, (_, t) => t);
  const key = (i: number, j: number, k: number) => i + ',' + j + ',' + k;
  for (const t of T) { const i = t * 9; let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
    for (let k = 0; k < 9; k += 3) { x0 = Math.min(x0, P[i + k]!); x1 = Math.max(x1, P[i + k]!); y0 = Math.min(y0, P[i + k + 1]!); y1 = Math.max(y1, P[i + k + 1]!); z0 = Math.min(z0, P[i + k + 2]!); z1 = Math.max(z1, P[i + k + 2]!); }
    if ((x1 - x0) / C * (y1 - y0) / C * (z1 - z0) / C > 4000) continue;   /* a huge sheet (a ground plane): no seam lies on it */
    for (let a = Math.floor((x0 - R) / C); a <= Math.floor((x1 + R) / C); a++) for (let b = Math.floor((y0 - R) / C); b <= Math.floor((y1 + R) / C); b++) for (let c = Math.floor((z0 - R) / C); c <= Math.floor((z1 + R) / C); c++) { const k = key(a, b, c); (cells.get(k) ?? cells.set(k, []).get(k)!).push(t); } }
  const tv = (t: number, k: number): V => [P[t * 9 + k * 3]!, P[t * 9 + k * 3 + 1]!, P[t * 9 + k * 3 + 2]!];
  let zMax = 0; for (let i = 2; i < P.length; i += 3) zMax = Math.max(zMax, P[i]!); const mid: V = [M.length / 2, 0, zMax * 0.45];
  const near = (p: V) => (cells.get(key(Math.floor(p[0] / C), Math.floor(p[1] / C), Math.floor(p[2] / C))) ?? []).map(t => ({ t, d: triDist2(p, tv(t, 0), tv(t, 1), tv(t, 2)) })).filter(x => x.d <= R * R);
  const hidden = (t: number) => /Shut|Inner|Wall/.test(M.names?.[M.part[t]!] ?? '');   /* a panel's shut face, inner skin or wall (render/car/panels.ts, the models' own): the gap's wall, not the surface */
  const normalAt = (p: V): V => { const hits = near(p).filter(h => !hidden(h.t)), paint = hits.filter(h => M.kind[h.t] === PAINT), use = paint.length ? paint : hits; let n: V = [0, 0, 0];
    for (const { t } of use) { const a = tv(t, 0), u = sub(tv(t, 1), a), v = sub(tv(t, 2), a); let f: V = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];   /* area-weighted */
      if (dot(f, sub(a, mid)) < 0) f = [-f[0], -f[1], -f[2]]; n = add(n, f, 1); }   /* outward from the car's middle */
    const L = Math.hypot(n[0], n[1], n[2]); if (L < 1e-9) { const d = sub(p, mid), l = Math.hypot(d[0], d[1], d[2]) || 1; return [d[0] / l, d[1] / l, d[2] / l]; } return [n[0] / L, n[1] / L, n[2] / L]; };
  return lines.map(l => { const groove = GROOVE_KINDS.includes(l.kind); let bone = 0;
    if (o.panelBone && PANEL_KINDS.includes(l.kind)) { const m = l.pts[Math.floor(l.pts.length / 2)]!; let best = R * R * 1.0001;
      for (const h of near(m)) if (o.panelBone[h.t]! > 0 && h.d < best) { best = h.d; bone = o.panelBone[h.t]!; } }
    return { nrm: groove ? l.pts.map(normalAt) : l.pts.map(() => [0, 0, 1] as V), groove, bone }; }); }
