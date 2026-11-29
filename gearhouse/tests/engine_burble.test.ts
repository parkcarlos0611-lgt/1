// The engine's burble (docs/systems/128 §5): each engine kind's cycle-to-cycle variation and exhaust body, and how much
// of it shows by the revs and the throttle.
import { describe, it, expect } from 'vitest';
import { designVoice, voiceBurble, burbleAt } from '../ui/sound';
const v = (layout: string) => voiceBurble(designVoice({ layout: layout as never, turbo: 0, intake: 'single' as never, redline: 7000 }));
const spread = (p: number[]) => Math.max(...p) - Math.min(...p);
describe('engine burble', () => {
  it('a cross-plane V8 burbles most, a flat engine is lumpy, a four buzzes, a straight six and a V12 are smooth', () => {
    const V8 = v('V8'), F4 = v('F4'), I4 = v('I4'), I6 = v('I6'), V12 = v('V12');
    expect(V8.burble).toBeGreaterThan(F4.burble); expect(F4.burble).toBeGreaterThan(I4.burble); expect(I4.burble).toBeGreaterThan(I6.burble); expect(I6.burble).toBeGreaterThan(V12.burble);
    expect(V8.pattern).toHaveLength(8); expect(spread(V8.pattern)).toBeGreaterThan(0.25); expect(spread(F4.pattern)).toBeGreaterThan(0.2); expect(spread(I6.pattern)).toBe(0); expect(spread(I4.pattern)).toBe(0);
    expect(V8.body).toBeLessThan(I6.body); expect(I6.body).toBeLessThan(I4.body); expect(V8.crank).toBeGreaterThan(I4.crank);
    for (const b of [V8, F4, I4, I6, V12]) { expect(b.body).toBeGreaterThanOrEqual(80); expect(b.body).toBeLessThanOrEqual(150); } });
  it('a flat-plane V8 is even; a period car (no banks) still gets a burble', () => {
    const flat8 = voiceBurble({ ...designVoice({ layout: 'V8' as never, turbo: 0, intake: 'single' as never, redline: 8500 }), bankDeg: 180 });
    expect(spread(flat8.pattern)).toBe(0); expect(flat8.burble).toBeLessThan(v('V8').burble);
    expect(voiceBurble({ cylinders: 4, kind: 'ohv', supercharged: false }).burble).toBeGreaterThan(0); });
  it('shows most at idle and light load, least at full throttle near the red line; the overrun only with the throttle shut at speed', () => {
    const idle = burbleAt(850, 0, 7000), cruise = burbleAt(3000, 0.3, 7000), wot = burbleAt(6800, 1, 7000);
    expect(idle.calm).toBeGreaterThan(0.85); expect(cruise.calm).toBeLessThan(idle.calm); expect(wot.calm).toBeLessThan(0.1); expect(wot.calm).toBeGreaterThan(0);
    expect(idle.overrun).toBe(0); expect(wot.overrun).toBe(0); expect(burbleAt(6000, 0, 7000).overrun).toBeGreaterThan(0.9); expect(burbleAt(1500, 0, 7000).overrun).toBe(0); });
});
