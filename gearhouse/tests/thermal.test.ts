import { describe, it, expect } from 'vitest';
import { AMBIENT, brakeHeatOf, brakeStep, brakeFade, tyreHeatOf, tyreStep, tyreTemps, tyreWork, tyreGrip, tyreBand } from '../race/thermal';

const car = { mass: 1400, brakes: 'disc' as const, tyreR: 0.31, tyreKind: 'radial' as const, tyreW: 0.225 };
describe('brake heat (docs/systems/152)', () => {
  it('one stop from 200 km/h warms a front disc by a couple of hundred degrees', () => {
    const [F] = brakeHeatOf(car), E = 0.5 * 1400 * (200 / 3.6) ** 2 * 0.58 / 2, dt = 0.01, secs = 5; let T = AMBIENT;
    for (let t = 0; t < secs; t += dt) { const v = 200 / 3.6 * (1 - t / secs); T = brakeStep(T, E / secs, v, F, dt); }
    expect(T - AMBIENT).toBeGreaterThan(150); expect(T - AMBIENT).toBeLessThan(320);
  });
  it('cools faster at speed than standing, and faster still when glowing (radiation)', () => {
    const [F] = brakeHeatOf(car), cool = (T0: number, v: number) => { let T = T0; for (let k = 0; k < 500; k++) T = brakeStep(T, 0, v, F, 0.01); return T0 - T; };
    expect(cool(400, 50)).toBeGreaterThan(cool(400, 0) * 3);
    expect(cool(700, 0) / 680).toBeGreaterThan(cool(300, 0) / 280);
    let T = 40; for (let k = 0; k < 1e5; k++) T = brakeStep(T, 0, 30, F, 0.01); expect(T).toBeCloseTo(AMBIENT, 0);
  });
  it('fades past its start; a drum sooner than a disc', () => {
    const [D] = brakeHeatOf(car), [R] = brakeHeatOf({ ...car, brakes: 'four' as never });
    expect(brakeFade(400, D)).toBe(1); expect(brakeFade(750, D)).toBeLessThan(0.75); expect(brakeFade(400, R)).toBeLessThan(0.6);
    expect(R.a1).toBeLessThan(D.a1);
  });
});
describe('tyre heat (docs/systems/152)', () => {
  it('a slide heats the surface first, the core follows; cruising stays near the road', () => {
    const [K] = tyreHeatOf(car), s = tyreTemps(AMBIENT);
    for (let t = 0; t < 3; t += 0.005) tyreStep(s, 0, 25000, 4000, 15, K, 0.005);
    expect(s.surf[0]!).toBeGreaterThan(70); expect(s.core[0]!).toBeLessThan(s.surf[0]! - 20);
    const c = tyreTemps(AMBIENT); for (let t = 0; t < 600; t += 0.01) tyreStep(c, 1, 0, 3500, 30, K, 0.01);
    expect(c.core[1]!).toBeGreaterThan(30); expect(c.core[1]!).toBeLessThan(75); expect(c.surf[2]).toBe(AMBIENT);
  });
  it('grip: full in the window, a little less cold, more lost overheated', () => {
    const [K] = tyreHeatOf(car);
    expect(tyreGrip(K.opt, K)).toBe(1); expect(tyreGrip(20, K)).toBeGreaterThan(0.93); expect(tyreGrip(20, K)).toBeLessThan(0.99);
    expect(tyreGrip(K.opt + 90, K)).toBeCloseTo(0.88, 2); expect(tyreBand(20, K)).toBe(-1); expect(tyreBand(K.opt, K)).toBe(0); expect(tyreBand(K.opt + 60, K)).toBe(2);
    const s = tyreTemps(50); expect(tyreWork(s, 0)).toBe(50);
  });
});
