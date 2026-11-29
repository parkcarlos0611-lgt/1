import { describe, it, expect } from 'vitest';
import { roadCourse } from '../race/roadcourse';
import { raceSpec } from '../race/cars';
import { Vehicle } from '../race/vehicle';
import { act, actColour, needed, guideFor, guideMode, guideVerts, markerS, GuideState, GUIDE, GUIDE_FLOATS } from '../ui/guideline';
import { asSettings, DEFAULTS } from '../ui/shell/settings';

describe('driving guideline (docs/systems/133 §5)', () => {
  it('colours: green at or under the plan, yellow for a lift (under 3 m/s²), red for the brakes, deeper the harder', () => {
    expect(act(needed(20, 25, 100), 9).act).toBe('go');
    expect(act(needed(25, 25, 100), 9).act).toBe('go');
    expect(act(needed(26, 25, 100), 9).act).toBe('lift');   // 0.255 m/s²
    expect(act(GUIDE.lift - 0.01, 9).act).toBe('lift');
    expect(act(GUIDE.lift + 0.01, 9).act).toBe('brake');
    const light = act(4, 9).k, deep = act(8, 9).k; expect(deep).toBeGreaterThan(light); expect(act(20, 9).k).toBe(1);
    const [g] = [actColour(-1, 9)]; expect(g[1]).toBeGreaterThan(g[0]);   // green
    const r1 = actColour(4, 9), r2 = actColour(9, 9); expect(r2[0]).toBeLessThan(r1[0]); expect(r2[1]).toBeLessThan(r1[1]);   // deeper red
    expect(needed(30, 20, 0)).toBe(needed(30, 20, 5));   // never divides by nothing at the car
  });
  it('the setting and the difficulty', () => {
    expect(guideMode('auto', 'easy')).toBe('full'); expect(guideMode('auto', 'normal')).toBe('corners'); expect(guideMode('auto', 'hard')).toBe('markers');
    expect(guideMode('off', 'easy')).toBe('off'); expect(guideMode('full', 'hard')).toBe('full');
    expect(DEFAULTS.controls.guide).toBe('auto'); expect(asSettings({ controls: { guide: 'markers' } }).controls.guide).toBe('markers'); expect(asSettings({ controls: { guide: 'x' } }).controls.guide).toBe('auto');
  });
  it('per-corner fading: three passes to plan fade a corner, a mistake brings it back', () => {
    const S = new GuideState(); for (let k = 0; k < 2; k++) S.judge(0, 1, 0.5); expect(S.alpha(0)).toBe(1);
    S.judge(0, 1.0, 0.5); expect(S.alpha(0)).toBeLessThan(1); S.judge(0, 0.97, 0.5); const a = S.alpha(0); expect(a).toBeLessThan(0.8);
    S.judge(0, 1.3, 0.5); expect(S.alpha(0)).toBe(1); expect(S.alpha(1)).toBe(1);
  });
  it('data for the player\'s own car, cached by track, car and tyres; brake boards move earlier when faster than the plan', () => {
    const T = roadCourse(), car = new Vehicle(raceSpec('fnTT33'), T), G = guideFor(T, car);
    expect(guideFor(T, car)).toBe(G);                                              // the same car again: no new work
    expect(guideFor(T, new Vehicle(raceSpec('fnTT33'), T))).toBe(G);               // the same make and setup: shared
    const grippy = new Vehicle(raceSpec('fnTT33'), T, { ...car.tyre, mu: car.tyre.mu * 1.15 });
    const G2 = guideFor(T, grippy); expect(G2).not.toBe(G); expect(G2.P.lap).toBeLessThan(G.P.lap);   // other tyres: its own plan
    expect(G.zones.length).toBeGreaterThan(2); const len = G.L.n * G.L.ds, z = G.zones[0]!;
    const plan = markerS(G, z, G.P.v[z.i0]!, len), fast = markerS(G, z, G.P.v[z.i0]! + 8, len); expect(fast).toBeLessThan(plan - 5);
    const out: number[] = [], s = z.i0 * G.L.ds - 120, n = guideVerts(G, T, s, 30, 'full', new GuideState(), out); expect(n).toBeGreaterThan(60); expect(out.length).toBe(n * GUIDE_FLOATS);
    const m: number[] = []; expect(guideVerts(G, T, s, 30, 'markers', new GuideState(), m)).toBeLessThan(n); expect(guideVerts(G, T, s, 30, 'off', new GuideState(), [])).toBe(0);
  });
});
