// The far backdrop's data (docs/systems/142 section 8): rings round the hull, the fill clear of the road.
import { describe, expect, it } from 'vitest';
import { hull, ringAround } from '../race/backdrop';
import { trackDef } from '../race/tracks';
import { roadGrid } from '../race/trackside';

describe('backdrop', () => {
  it('a ring stands d out from every hull point, evenly sampled, its length the whole loop', () => {
    const H = hull([[0, 0], [100, 0], [100, 50], [0, 50], [50, 20], [30, 40]]); expect(H.length).toBe(4);
    const R = ringAround(H, 200, 20); expect(R.per).toBeCloseTo(2 * 150 + 2 * Math.PI * 200, -1);
    for (const p of R.pts) { const d = Math.min(...H.map(h => Math.hypot(p[0] - h[0], p[1] - h[1]))); expect(d).toBeGreaterThan(199); }
    expect(R.u[1]! - R.u[0]!).toBeCloseTo(R.per / R.pts.length, 6); });
  it('Ashcombe: the fill stands off the road, the rings clear of every tree', () => {
    const D = trackDef('road'), T = D.make(), S = D.scenery(T), near = roadGrid(T, 60), B = S.backdrop!;
    expect(S.trees!.length).toBeGreaterThan(1500);
    for (const t of S.trees!) expect(near(t.x, t.y).d).toBeGreaterThan(T.spec.width / 2 + 2);
    const H = hull(S.trees!.map(t => [t.x, t.y] as [number, number]));
    for (const p of B.ring[0].pts) { let inside = true; for (let i = 0; i < H.length; i++) { const a = H[i]!, b = H[(i + 1) % H.length]!; if ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) < 0) inside = false; } expect(inside).toBe(false); } });
});
