import { describe, it, expect } from 'vitest';
import { roadCourse } from '../race/roadcourse';
import { millbrook } from '../race/millbrook';
import { raceSpec } from '../race/cars';
import { Vehicle } from '../race/vehicle';
import { racingLine, lineOff } from '../race/ai/line';
import { carLimits, speedProfile, optimiseLine } from '../race/ai/profile';
import { Pilot } from '../race/ai/pilot';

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
});
