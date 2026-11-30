// The brakes' glow (docs/systems/152 §2): which triangles of a car's brakes glow, and how much. A disc's friction ring
// glows fully, its hat a little, the caliper only faintly (it sits outboard of the ring, in front of it). The mark rides
// in the fraction of the triangle's bone index (render/live/gpu.ts upload: the shader rounds the bone, so a fraction
// under a half is free): 0.3 the ring, 0.2 the hat, 0.1 the caliper. The shader takes each corner's temperature as a
// uniform (render/live/renderer.ts uHeat) and lights the marked triangles from it.
import type { Mesh } from '../car/mesh';

/** a triangle's glow share by its mark */
export const GLOW_MARK = { ring: 0.3, hat: 0.2, caliper: 0.1 } as const;
const PKG_BRAKE = /^brake_[FR][LR](_|$)/;

/** each brake triangle's mark (0: not a brake's); `hubs`: the wheels' centres (mm, the car's frame), one nearest each brake */
export function brakeMarks(M: Mesh, hubs: readonly [number, number, number][]): Map<number, number> {
  const out = new Map<number, number>(), names = M.names ?? [], P = M.pos, byPart = new Map<number, number[]>();
  for (let t = 0; t < M.n; t++) { const nm = names[M.part[t]!] ?? ''; if (nm === 'brakeDisc') out.set(t, GLOW_MARK.ring); else if (nm === 'caliper') out.set(t, GLOW_MARK.caliper);
    else if (PKG_BRAKE.test(nm)) { let L = byPart.get(M.part[t]!); if (!L) byPart.set(M.part[t]!, L = []); L.push(t); } }
  // a package's brake (the disc and the caliper as one part, docs/systems/139 §2-2b): the ring is the largest flat face
  // across the axle; the hat inside it on its plane; the rest (the caliper, the ring's edge) by how far out it lies
  for (const tris of byPart.values()) {
    let cx = 0, cy = 0, cz = 0; for (const t of tris) for (let k = 0; k < 9; k += 3) { cx += P[t * 9 + k]!; cy += P[t * 9 + k + 1]!; cz += P[t * 9 + k + 2]!; } const nv = tris.length * 3; cx /= nv; cy /= nv; cz /= nv;
    let hub = hubs[0] ?? [cx, cy, cz], best = Infinity; for (const h of hubs) { const d = Math.hypot(h[0] - cx, h[1] - cy, h[2] - cz); if (d < best) { best = d; hub = h; } }
    const info = tris.map(t => { const i = t * 9, ux = P[i + 3]! - P[i]!, uy = P[i + 4]! - P[i + 1]!, uz = P[i + 5]! - P[i + 2]!, vx = P[i + 6]! - P[i]!, vy = P[i + 7]! - P[i + 1]!, vz = P[i + 8]! - P[i + 2]!;
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, a = Math.hypot(nx, ny, nz) || 1, x = (P[i]! + P[i + 3]! + P[i + 6]!) / 3, y = (P[i + 1]! + P[i + 4]! + P[i + 7]!) / 3, z = (P[i + 2]! + P[i + 5]! + P[i + 8]!) / 3;
      return { t, across: Math.abs(ny) / a, area: a / 2, y, r: Math.hypot(x - hub[0], z - hub[2]) }; });
    // the ring's plane: the across-facing area binned by its station along the axle (2 mm)
    const bins = new Map<number, number>(); for (const f of info) if (f.across > 0.85) { const k = Math.round(f.y / 2); bins.set(k, (bins.get(k) ?? 0) + f.area); }
    let plane = NaN, most = 0; for (const [k, a] of bins) if (a > most) { most = a; plane = k * 2; }
    const onPlane = info.filter(f => f.across > 0.85 && Math.abs(f.y - plane) <= 3), R = onPlane.reduce((m, f) => Math.max(m, f.r), 0);
    for (const f of info) { const on = f.across > 0.85 && Math.abs(f.y - plane) <= 3;
      out.set(f.t, on && f.r >= 0.55 * R ? GLOW_MARK.ring : on || f.r < 0.55 * R ? GLOW_MARK.hat : f.across < 0.3 && f.r >= 0.85 * R && f.r <= 1.08 * R ? GLOW_MARK.ring : GLOW_MARK.caliper); } }
  return out; }

/** a brake's glow at T (C), as the shader draws it: 0 under 450 C, dull red to orange to yellow-white by 950 C (rgb 0..1, and its strength) */
export function glowAt(T: number): [number, number, number, number] {
  const x = Math.max(0, Math.min(1, (T - 450) / 500)), s = (a: number, b: number, v: number) => { const k = Math.max(0, Math.min(1, (v - a) / (b - a))); return k * k * (3 - 2 * k); };
  let c: [number, number, number] = [0.45, 0.03, 0];
  const mix = (d: [number, number, number], k: number) => { c = [c[0] + (d[0] - c[0]) * k, c[1] + (d[1] - c[1]) * k, c[2] + (d[2] - c[2]) * k]; };
  mix([1, 0.22, 0.03], s(0, 0.45, x)); mix([1, 0.6, 0.16], s(0.4, 0.75, x)); mix([1, 0.93, 0.7], s(0.75, 1, x));
  return [c[0], c[1], c[2], s(0, 0.2, x) * (0.75 + 0.25 * x)]; }
