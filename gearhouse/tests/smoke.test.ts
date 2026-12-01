import { describe, it, expect, vi } from 'vitest';
import { asSettings } from '../ui/shell/settings';
import { Smoke, puffRadius, spawnRate, decayOf, riseOf, smokeSetting, smokeCap, PUFF_FLOATS, VEIL_MAX } from '../race/smoke';
const run = (s: Smoke, t: number) => { for (let k = 0; k < Math.round(t * 60); k++) s.step(1 / 60); };
describe('FR Legends smoke puffs (docs/systems/143 §4)', () => {
  it('grows r0 at once, three quarters of the way in a second, to rMax', () => {
    expect(puffRadius(0, 0.25, 1.2)).toBeCloseTo(0.25, 6); const q = (puffRadius(1, 0.25, 1.2) - 0.25) / 0.95; expect(q).toBeGreaterThan(0.72); expect(q).toBeLessThan(0.8);
    expect(puffRadius(30, 0.25, 1.2)).toBeCloseTo(1.2, 5); expect(riseOf(0)).toBeCloseTo(0.3); expect(riseOf(3)).toBeCloseTo(0.05);
  });
  it('puffs a second by the slip: none under 0.12, 14 at full, half far away', () => {
    expect(spawnRate(0.11)).toBe(0); expect(spawnRate(1)).toBeCloseTo(14); expect(spawnRate(0.5)).toBeCloseTo(14 * Math.pow(0.5, 1.5)); expect(spawnRate(1, true)).toBeCloseTo(7);
    const s = new Smoke(); s.eye = [0, 0, 1.5]; expect(s.rate(1, 10, 0)).toBeCloseTo(14); expect(s.rate(1, 80, 0)).toBeCloseTo(7);
  });
  it('hangs 70 % of its life, then shrinks (never fades), sheds 2-3 bits and is gone', () => {
    const s = new Smoke(); s.wind = [0, 0]; s.emit('tyre', 0, 0, 0.1, 0, 0, 0, 1, 0); const p = s.puffs.find(q => q.live)!; const life = p.life;
    expect(life).toBeGreaterThanOrEqual(6); expect(life).toBeLessThanOrEqual(8); expect(decayOf(life * 0.69, life)).toBe(0);
    run(s, 3); expect(p.r).toBeGreaterThan(1.0 * 0.95); expect(p.r).toBeLessThanOrEqual(1.3); expect(p.z).toBeLessThan(1.6);   // full size, low over the road
    const r3 = p.r, seen = new Map<number, (typeof s.puffs)[0]>(); let r95 = 0; while (p.live) { s.step(1 / 60); if (!r95 && p.age > life * 0.95) r95 = p.r; for (const q of s.puffs) if (q.live && q.bit) seen.set(q.seed, { ...q }); }
    expect(r95).toBeLessThan(r3 * 0.8); const bits = [...seen.values()] as typeof s.puffs; expect(bits.length).toBeGreaterThanOrEqual(2); expect(bits.length).toBeLessThanOrEqual(3);
    for (const b of bits) { expect(b.r0).toBeGreaterThanOrEqual(0.06); expect(b.r0).toBeLessThanOrEqual(0.15); } run(s, 0.7); expect(s.count).toBe(0);
  });
  it('keeps a fixed buffer: full, the oldest is recycled', () => {
    const s = new Smoke(180), buf = s.puffs; for (let k = 0; k < 180; k++) { s.emit('tyre', k, 0, 0, 0, 0, 0); s.step(0.01); }
    const first = s.puffs[0]!; s.emit('tyre', 999, 0, 0, 0, 0, 0); expect(s.puffs).toBe(buf); expect(s.puffs).toHaveLength(180); expect(s.count).toBe(180);
    expect(first.x).toBe(999); 
  });
  it('maps the old settings to 보통 and caps by the device', () => {
    for (const v of ['parcels', 'mid', 'high', undefined, 'x']) expect(smokeSetting(v)).toBe('normal'); expect(smokeSetting('off')).toBe('off'); expect(smokeSetting('low')).toBe('low');
    for (const [old, now] of [['parcels', 'normal'], ['mid', 'normal'], ['high', 'normal'], ['off', 'off'], ['low', 'low']]) expect(asSettings({ graphics: { smoke: old } }).graphics.smoke).toBe(now); expect(asSettings(null).graphics.smoke).toBe('normal');   // saved settings read back
    expect(smokeCap('normal', true)).toEqual({ max: 180, sphere: false }); expect(smokeCap('normal', false)).toEqual({ max: 400, sphere: true }); expect(smokeCap('off', false).max).toBe(0); expect(smokeCap('low', true).max).toBeLessThan(180);
  });
  it('cuts puffs back near the camera and veils the screen inside a leader\'s smoke, not its own', () => {
    const s = new Smoke(); s.wind = [0, 0]; s.emit('tyre', 0, 0, 0.6, 0, 0, 0, 1, 0, false); s.emit('tyre', 20, 0, 0.6, 0, 0, 0, 1, 0, true); run(s, 2);
    const q = s.puffs[0]!, d = Math.hypot(q.x - 1.2, q.z - 0.8), near = s.pack([1.2, 0, 0.8], 1 / 60); expect(near.n).toBe(2); expect(near.p[3]).toBeCloseTo(d - 0.6, 5); expect(near.p[3]).toBeLessThan(q.r);   // cut to keep 0.6 m clear
    expect(s.pack([q.x + 0.2, 0, q.z], 0).n).toBe(1);   // the eye at its middle: nothing of it left
    for (let k = 0; k < 60; k++) s.pack([0.5, 0, 0.8], 1 / 60); expect(s.veil).toBeGreaterThan(0.2); expect(s.veil).toBeLessThanOrEqual(VEIL_MAX);
    for (let k = 0; k < 60; k++) s.pack([20.3, 0, 0.8], 1 / 60); expect(s.veil).toBeLessThan(0.02);   // its own: cut but no veil
    expect(s.inst.length).toBe(400 * PUFF_FLOATS);
  });
  it('is bored through by a car: the puffs in its box shoved out sideways or over it, shrunk, a gap left', () => {
    const cloud = () => { const s = new Smoke(); s.wind = [0, 0]; for (let k = 0; k < 40; k++) s.emit('tyre', 10 + (k % 10) * 0.5, -1.5 + Math.floor(k / 10), 0.6, 0, 0, 0); return s; };
    const rnd = vi.spyOn(Math, 'random').mockReturnValue(0.5), s = cloud(), ref = cloud();
    run(s, 1); run(ref, 1); const car = { x: 4, y: 0, z: 0, yaw: 0, vx: 15, vy: 0, len: 4.4, width: 1.8, height: 1.3 };
    for (let t = 0; t < 48; t++) { car.x += car.vx / 60; s.cars = [car]; s.step(1 / 60); ref.step(1 / 60); } rnd.mockRestore();
    const P = s.puffs.filter(p => p.live), R = ref.puffs.filter(p => p.live); expect(P).toHaveLength(40);
    expect(P.filter(p => p.x > 10 && p.x < 14 && Math.abs(p.y) < 0.9 && p.z < 1.3)).toHaveLength(0);   // the car's lane through the cloud empty behind it
    const shoved = P.filter((p, i) => Math.abs(p.y - R[i]!.y) > 0.5 || p.z - R[i]!.z > 0.5); expect(shoved.length).toBeGreaterThan(1); for (const p of shoved) expect(p.r).toBeLessThan(R[P.indexOf(p)]!.r * 0.9);
  });
});
