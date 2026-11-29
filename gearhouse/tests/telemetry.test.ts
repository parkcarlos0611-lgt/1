import { describe, it, expect } from 'vitest';
import { raceSpec } from '../race/cars';
import { Vehicle, TYRES, tyrePeak } from '../race/vehicle';
import { Track } from '../race/track';
import { Telemetry, COLS, slipN } from '../ui/telemetry';

const flat = new Track({ name: 'flat', pieces: [{ kind: 'straight', len: 8000, name: 'a' }, { kind: 'arc', radius: 400, turn: 180, name: 'b' }, { kind: 'straight', len: 8000, name: 'c' }, { kind: 'arc', radius: 400, turn: 180, name: 'd' }], start: { x: 0, y: 0, heading: 0 }, width: 30, easing: 30, banking: [], bumps: [], landmarks: [], joints: 12 });
const dt = 1 / 200;

describe('driving telemetry (docs/systems/131 step 0)', () => {
  it('finds each tyre curve\'s real peak', () => {
    for (const t of Object.values(TYRES)) { const P = tyrePeak(t), f = (sg: number) => { const Bs = t.B * sg; return Math.sin(t.C * Math.atan(Bs - t.E * (Bs - Math.atan(Bs)))); };
      expect(f(P.sg)).toBeGreaterThan(f(P.sg * 0.9)); expect(f(P.sg)).toBeGreaterThan(f(P.sg * 1.1)); expect(f(P.sg)).toBeCloseTo(1, 3); }
    expect(tyrePeak(TYRES.radial).angle).toBeLessThan(tyrePeak(TYRES.crossply).angle);
  });
  it('records a straight and a steady turn, and gives them as CSV', () => {
    const car = new Vehicle(raceSpec('dueSSJ35'), flat).place(100, 0, 0), tm = new Telemetry(200, 10);
    let t = 0; for (; t < 4; t += dt) { const u = { throttle: 1, brake: 0, steer: 0 }; car.step(dt, u); tm.record(car, t, u, 0); }
    const st = tm.last(1); expect(st.length).toBe(200); expect(st.at(-1)!.kmh).toBeGreaterThan(30); expect(Math.abs(st.at(-1)!.betaF)).toBeLessThan(0.01);
    expect(st.at(-1)!.sxN2).toBeGreaterThan(0);   // the driven rear pulling
    for (; t < 12; t += dt) { const u = { throttle: 0.3, brake: 0, steer: 0.6 }; car.step(dt, u); tm.record(car, t, u, 0.6); }
    const tr = tm.last(1).at(-1)!; expect(tr.yawRate).toBeGreaterThan(0.05); expect(tr.wheel).toBeGreaterThan(0); expect(-tr.saN0).toBeGreaterThan(0.1);   /* a left turn: the slip angle negative */ expect(Math.abs(slipN(car, 0).a)).toBeLessThan(3);
    expect(tm.rows).toBe(2000);   // the ring keeps the last 10 s
    const csv = tm.csv(2).split('\n'); expect(csv[0]).toBe(COLS.join(',')); expect(csv.length).toBe(401); expect(csv[1]!.split(',').length).toBe(COLS.length);
  });
});
