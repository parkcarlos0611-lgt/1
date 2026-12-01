import { describe, it, expect } from 'vitest';
import { roadCourse } from '../race/roadcourse';
import { millbrook } from '../race/millbrook';
import { raceSpec } from '../race/cars';
import { Vehicle } from '../race/vehicle';
import { racingLine, lineOff } from '../race/ai/line';
import { carLimits, speedProfile, optimiseLine } from '../race/ai/profile';
import { Pilot } from '../race/ai/pilot';
import { DIFFICULTY, RUBBER_BAND, gripOf, lapVariation, skillOf } from '../race/ai/skill';
import { Race, SKILL } from '../race/race';
import { racecraft } from '../race/ai/craft';

describe('the race AI (docs/systems/133)', () => {
  const T = roadCourse(), spec = raceSpec('nsx'), car = new Vehicle(spec, T), C = carLimits(spec, car.tyre), L = racingLine(T, car.box.hw, C.mu, C.vTop), P = speedProfile(L, C);
  it('step 1: a racing line that uses the width (outside, apex inside, outside) and stays within the edges', () => {
    const lim = T.spec.width / 2 - car.box.hw; for (let i = 0; i < L.n; i++) expect(Math.abs(L.off[i]!)).toBeLessThanOrEqual(lim);
    // the hairpin turns left: its apex on the left (inside), its entry on the right (outside)
    let s0 = 0, s1 = 0; for (let s = 0; s < T.length; s++) if (T.pieceAt(s) === 'Hairpin') { if (!s0) s0 = s; s1 = s; }
    expect(lineOff(L, (s0 + s1) / 2)).toBeGreaterThan(3); expect(lineOff(L, s0 - 40)).toBeLessThan(-2);
    // worked on by trial against the profile: never slower than the minimum-curvature line it starts from
    const L2 = racingLine(T, car.box.hw, C.mu, C.vTop), P2 = optimiseLine(T, L2, C, 300); expect(P2.lap).toBeLessThanOrEqual(P.lap); for (let i = 0; i < L2.n; i++) expect(Math.abs(L2.off[i]!)).toBeLessThanOrEqual(lim);
  });
  it('step 1: a speed profile from the car\'s own limits: faster on the line than down the middle, braking that runs into the bend (trail braking)', () => {
    const mid = speedProfile(racingLine(T, car.box.hw, C.mu, C.vTop, 99), C); expect(P.lap).toBeLessThan(mid.lap - 3);
    for (let i = 0; i < L.n; i++) expect(P.v[i]!).toBeLessThanOrEqual(P.vc[i]! + 1e-3);
    let trail = 0; for (let i = 0; i < L.n; i++) if (P.ax[i]! < -2 && Math.abs(L.k[i]!) > 0.01) trail++; expect(trail).toBeGreaterThan(5);
    const old = carLimits(raceSpec('fnTT33'), new Vehicle(raceSpec('fnTT33'), T).tyre), Po = speedProfile(racingLine(T, 0.8, old.mu, old.vTop), old); expect(Po.lap).toBeGreaterThan(P.lap + 15);
    // a car with less grip is slower on the same line
    expect(speedProfile(L, C, 0.85).lap).toBeGreaterThan(P.lap);
  });
  it('step 1: on a banking the line rides up the bank', () => {
    const M = millbrook(), Lm = racingLine(M, car.box.hw, C.mu, C.vTop); let best = -Infinity; for (let i = 0; i < Lm.n; i++) if (M.bankAt(i * 2).f > 0.99) best = Math.max(best, M.bank(i * 2, Lm.off[i]!)); expect(best).toBeGreaterThan(0.3);
  });
  it('step 2: the driver model laps on the same physics through the controls: on the track, gears by hand, braking into the bends, quicker than the old driver', () => {
    const car = new Vehicle(spec, T).place(16, 0, 0), d = new Pilot(T, { pace: 0.88 }); let t = 0, dist = 0, prev = car.s, worst = 0, trail = 0, gears = new Set<number>(), lap1 = 0;
    while (dist < T.length * 2 && t < 260) { const u = d.drive(car); car.step(1 / 200, u); t += 1 / 200; dist += T.gap(prev, car.s); prev = car.s; if (!lap1 && dist >= T.length) lap1 = t;
      worst = Math.max(worst, Math.abs(car.off)); if (u.brake > 0.05 && Math.abs(u.steer) > 0.15) trail++; if (u.gear) gears.add(u.gear); }
    expect(dist).toBeGreaterThan(T.length * 2); expect(worst).toBeLessThan(T.spec.width / 2 + 1.5); expect(car.auto).toBe(false); expect(gears.size).toBeGreaterThan(3);
    expect(trail).toBeGreaterThan(50);
    const flying = t - lap1; expect(flying).toBeLessThan(100); expect(flying).toBeGreaterThan(d.P!.lap);   // the old driver: about 120 s; the profile's ideal is the floor
  });
  it('step 3: skill and difficulty: lap-to-lap variation within the consistency, a mistake in a braking zone, harder drivers plan more grip, no rubber-banding', () => {
    let r = 5; const rnd = () => { r = (r * 16807) % 2147483647; return r / 2147483647; };
    const v = new Float32Array(L.n), steady = { pace: 0.85, brake: 0.9, consistency: 0.8, mistakes: 0, aggression: 0.5, defence: 0.5 };
    expect(lapVariation(v, P.ax, steady, rnd)).toBe(-1); for (const x of v) expect(Math.abs(x - 1)).toBeLessThanOrEqual(0.2 * 0.03 + 1e-6);
    const z = lapVariation(v, P.ax, { ...steady, mistakes: 1 }, rnd); expect(z).toBeGreaterThanOrEqual(0); expect(P.ax[z]!).toBeLessThan(-3); expect(Math.max(...v)).toBeGreaterThan(1.05);
    expect(gripOf(SKILL.easy.dare[0], SKILL.easy.pace[0])).toBeLessThan(gripOf(SKILL.hard.dare[1], SKILL.hard.pace[1]) - 0.08); expect(gripOf(0.75, 1)).toBeLessThanOrEqual(0.9);
    for (const k of ['easy', 'normal', 'hard'] as const) { const s = skillOf(0.7, 1, k, rnd); expect(s.consistency).toBeGreaterThanOrEqual(DIFFICULTY[k].consistency[0]); expect(s.mistakes).toBeLessThanOrEqual(DIFFICULTY[k].mistakes[1]); }
    expect(RUBBER_BAND).toBe(0);
    const R = new Race(T, ['nsx', 'f355', 'eb110'], 2, null, 3, 'scratch', 'hard'); for (const e of R.cars) { expect(e.driver).toBeInstanceOf(Pilot); expect((e.driver as Pilot).skill.consistency).toBeGreaterThanOrEqual(DIFFICULTY.hard.consistency[0]); }
    expect(new Race(T, ['nsx', 'f355'], 1, null, 3, 'scratch', 'normal', {}, 'classic').cars[0]!.driver).not.toBeInstanceOf(Pilot);
  });
  it('step 4: racecraft: pulls out to pass a slower car, keeps a car\'s width alongside, follows when boxed in, yields to a car lapping it', () => {
    // a slower car on the main straight on the racing line, at a third of the throttle; the AI starts 40 m behind it on the same line
    const R = new Race(T, ['nsx', 'f355'], 3, 'nsx', 1, 'scratch'); R.clock = 0; const [slow, ai] = R.cars as [typeof R.cars[0], typeof R.cars[0]];
    const pd = new Pilot(T); pd.drive(slow.car); slow.car.place(140, lineOff(pd.L!, 140), 100 / 3.6); ai.car.place(100, lineOff(pd.L!, 100), 160 / 3.6); slow.prevS = slow.car.s; ai.prevS = ai.car.s;
    let passed = false, minGap = Infinity, wide = 0;
    for (let t = 0; t < 8 && !passed; t += 1 / 200) { const u = pd.drive(slow.car); R.step(1 / 200, { ...u, throttle: Math.min(u.throttle, 0.35) });
      const ds = T.gap(ai.car.s, slow.car.s); if (Math.abs(ds) < 5) minGap = Math.min(minGap, Math.abs(ai.car.off - slow.car.off) - ai.car.box.hw - slow.car.box.hw); wide = Math.max(wide, Math.abs((ai.driver as Pilot).dev)); if (ds < -8) passed = true; }
    expect(passed).toBe(true); expect(wide).toBeGreaterThan(1.5); expect(minGap).toBeGreaterThan(0.2);
    // synthetic fields: the wishes the racecraft sets
    const p = new Pilot(T); p.drive(new Vehicle(spec, T).place(100, 0, 40)); const me = { s: 100, off: 0, v: 40, hl: 2.2, hw: 0.9, dist: 100 };
    racecraft(T, p, me, [{ s: 101, off: 2.4, v: 40, hl: 2.2, hw: 0.9, dist: 101 }]); expect(0 + p.devWant + lineOff(p.L!, 100)).toBeLessThanOrEqual(2.4 - 1.8 - 0.6 + 1e-6);   // alongside on the left: a car's width and a gap
    racecraft(T, p, me, [{ s: 120, off: 0, v: 30, hl: 2.2, hw: 0.9, dist: 120 }, { s: 120.5, off: 4.2, v: 30, hl: 2.2, hw: 0.9, dist: 120.5 }, { s: 120.2, off: -4.2, v: 30, hl: 2.2, hw: 0.9, dist: 120.2 }]);
    expect(p.cap).toBeLessThan(40);   // three abreast ahead, no room: it follows
    racecraft(T, p, me, [{ s: 85, off: 0.5, v: 50, hl: 2.2, hw: 0.9, dist: 85 + T.length }]); expect(p.devWant + lineOff(p.L!, 100)).toBeLessThan(0.5 - 1.8);   // a car lapping it, a little to its left: it moves right
  });
});
