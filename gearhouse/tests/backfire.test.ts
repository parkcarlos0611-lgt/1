import { describe, it, expect } from 'vitest';
import { backfire, backfireState } from '../race/backfire';
const run = (thrs: number[], o: { running?: boolean; rpm?: number; gears?: number[] } = {}) => { const s = backfireState(); let n = 0;
  thrs.forEach((thr, k) => { if (backfire(s, { running: o.running ?? true, rpm: o.rpm ?? 7000, redline: 8000, throttle: thr, gear: o.gears?.[k] ?? 3, dt: 1 / 60 }, () => 0) > 0) n++; }); return n; };
describe('the exhaust backfire (docs/systems/128)', () => {
  it('never fires with the engine off, whatever the pedal does', () => {
    expect(run([1, 1, 0, 0, 0, 1, 0], { running: false })).toBe(0);
    expect(run([0, 0, 1, 1, 0], { running: false, gears: [1, 1, 1, 2, 3] })).toBe(0); });
  it('fires on a lift-off at high revs, not on opening the throttle or at low revs', () => {
    expect(run([0, 0.5, 1, 1, 1])).toBe(0);
    expect(run([1, 1, 0])).toBe(1);
    expect(run([1, 1, 0], { rpm: 2500 })).toBe(0); });
  it('fires on an upshift with the throttle open, and crackles a little on the overrun after a lift-off', () => {
    expect(run([1, 1, 1], { gears: [2, 2, 3] })).toBe(1);
    expect(run([1, 1, 0, 0, 0, 0, 0])).toBeGreaterThan(1); });
});
