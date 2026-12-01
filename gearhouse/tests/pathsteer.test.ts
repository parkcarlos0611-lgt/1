import { describe, it, expect } from 'vitest';
import { raceSpec } from '../race/cars';
import { Vehicle, usefulLock, pathSteer, tyrePeak } from '../race/vehicle';
import { Track } from '../race/track';
import { Telemetry } from '../ui/telemetry';

const flat = new Track({ name: 'flat', pieces: [{ kind: 'straight', len: 8000, name: 'a' }, { kind: 'arc', radius: 400, turn: 180, name: 'b' }, { kind: 'straight', len: 8000, name: 'c' }, { kind: 'arc', radius: 400, turn: 180, name: 'd' }], start: { x: 0, y: 0, heading: 0 }, width: 30, easing: 30, banking: [], bumps: [], landmarks: [], joints: 12 });
const dt = 1 / 200;

/** a 100 km/h slide (docs/systems/131 item 1): a flick left with the handbrake, then a player catching it with a
 *  keyboard (the input slewed at 2.6/s as ui/drive.ts does) countersteering in proportion to the body's slip */
function slide(id: string, mode: 'path' | 'body' | 'hands-off') {
  const car = new Vehicle(raceSpec(id), flat).place(300, 0, 100 / 3.6), tm = new Telemetry(200, 12); let input = 0, t = 0, maxB = 0;
  const go = (want: number, hand: number, thr: number) => { const k = (want - input) * input < 0 ? 8 : 2.6;   /* ui/drive.ts: back toward the middle quickly, out slowly */ input += Math.max(-dt * k, Math.min(dt * k, want - input));
    const U = usefulLock(car.spec, car.speed, car.tyre.mu), most = car.spec.steerLock * Math.PI / 180 / U, steer = mode === 'body' ? input : pathSteer(car, input);
    const u = { throttle: thr, brake: 0, steer: Math.max(-most, Math.min(most, steer)), handbrake: hand }; car.step(dt, u); tm.record(car, t, u, input); t += dt; };
  for (; t < 1; ) go(0, 0, 0.3);
  for (; t < 1.5; ) go(1, t > 1.3 ? 1 : 0, 0);   // flick left, then the handbrake for 0.2 s
  // the driver's intent, the same on both steerings: the front wheels along the front axle's travel, less a catch in
  // proportion to the yaw rate (a full catch, the tyre's peak, at 1 rad/s); the keys then pressed to get it
  const aS = tyrePeak(car.tyre).angle * 1.1;
  for (; t < 9; ) { const b = Math.atan2(car.vy, Math.max(1, Math.abs(car.vx))); maxB = Math.max(maxB, Math.abs(b));
    const bF = Math.atan2(car.vy + car.r * car.wheelAt(0)[0], Math.max(1, car.vx)), aim = bF - Math.max(-1, Math.min(1, car.r)) * aS;
    const U = usefulLock(car.spec, car.speed, car.tyre.mu), p0 = pathSteer(car, 0) * U, p1 = pathSteer(car, 1) * U - p0;
    const want = mode === 'hands-off' ? 0 : mode === 'body' ? aim / U : (aim - p0) / p1; go(Math.max(-1, Math.min(1, want)), 0, 0.25); }
  const end = tm.last(1.5), settled = end.every(r => Math.abs(r.beta) < 0.06 && Math.abs(r.yawRate) < 0.12);
  return { maxB: +(maxB * 180 / Math.PI).toFixed(1), caught: maxB < 50 * Math.PI / 180 && settled && car.speed * 3.6 > 60, kmh: +(car.speed * 3.6).toFixed(0),
    /** the front tyres' slip against their peak at its most, through the catch */ frontPeak: +Math.max(...tm.last(7.5).map(r => Math.abs(r.saN0))).toFixed(2) };
}

describe('steering against the front axle\'s travel (docs/systems/131 item 1)', () => {
  it('leaves the low-speed and straight-line steering as it was', () => {
    const car = new Vehicle(raceSpec('f355'), flat).place(300, 0, 10 / 3.6); expect(pathSteer(car, 0.7)).toBe(0.7);
    car.place(300, 0, 120 / 3.6); expect(Math.abs(pathSteer(car, 0))).toBeLessThan(1e-6);
  });
  it('lets a keyboard catch a 100 km/h slide that spins the car on the old steering', () => {
    for (const id of ['f355', 'mb540k']) { const nw = slide(id, 'path'), old = slide(id, 'body'), off = slide(id, 'hands-off');
      console.log(id, JSON.stringify({ path: nw, body: old, handsOff: off }));
      expect(nw.maxB).toBeGreaterThan(18);   // a real slide, past what the old steering's lock could follow (about 8° at 100 km/h)
      expect(nw.caught).toBe(true); expect(old.caught).toBe(false); }
  });
});
