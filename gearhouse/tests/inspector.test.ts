import { describe, it, expect } from 'vitest';
import { tyreColour, brakeColour, inspectDue, INSPECT_HZ } from '../ui/hud/inspector';
import { brakeMarks, glowAt, GLOW_MARK } from '../render/live/brakeglow';
import { Build } from '../render/car/mesh';

describe('the inspector (docs/systems/152)', () => {
  it('colours a tyre cold blue, green in its window, vermilion overheated', () => {
    const cold = tyreColour(20, 85), ok = tyreColour(85, 85), hot = tyreColour(150, 85);
    expect(cold[2]).toBeGreaterThan(cold[0]); expect(ok[1]).toBeGreaterThan(ok[0]); expect(ok[1]).toBeGreaterThan(ok[2]); expect(hot[0]).toBeGreaterThan(200); expect(hot[1]).toBeLessThan(100);
  });
  it('colours a brake iron grey cold, red, then yellow-white as it glows', () => {
    const c = brakeColour(40), r = brakeColour(520), w = brakeColour(1000);
    expect(Math.abs(c[0] - c[1])).toBeLessThan(10); expect(r[0]).toBeGreaterThan(r[1] * 3); expect(w[1]).toBeGreaterThan(200);
  });
  it('redraws a few times a second, not every frame', () => {
    expect(INSPECT_HZ).toBeLessThanOrEqual(10); expect(inspectDue(16, 0)).toBe(false); expect(inspectDue(1000 / INSPECT_HZ, 0)).toBe(true);
  });
});
describe('the brakes\' glow (docs/systems/152)', () => {
  it('does not glow cold; dull red, then bright, then near white', () => {
    expect(glowAt(300)[3]).toBe(0); const a = glowAt(560), b = glowAt(950);
    expect(a[3]).toBeGreaterThan(0.3); expect(a[1]).toBeLessThan(0.4); expect(b[1]).toBeGreaterThan(0.85); expect(b[3]).toBeGreaterThan(a[3]);
  });
  it('marks a package brake\'s ring, its hat and its caliper', () => {
    const b = new Build(), hub: [number, number, number] = [700, 800, 330], ring = (r0: number, r1: number, y: number) => { for (let k = 0; k < 16; k++) { const a0 = k / 16 * Math.PI * 2, a1 = (k + 1) / 16 * Math.PI * 2, p = (r: number, a: number): [number, number, number] => [hub[0] + r * Math.cos(a), y, hub[2] + r * Math.sin(a)];
      b.tri(p(r0, a0), p(r1, a0), p(r1, a1)); b.tri(p(r0, a0), p(r1, a1), p(r0, a1)); } };
    b.name('brake_FL_painted').mat('#ffffff', 0.4, 'plain'); ring(110, 160, 790); ring(30, 80, 798);
    b.tri([hub[0] + 120, 812, hub[2] + 30], [hub[0] + 170, 812, hub[2] + 30], [hub[0] + 150, 812, hub[2] + 80]);
    const M = b.mesh(4500), mk = brakeMarks(M, [hub]);
    expect(mk.get(0)).toBe(GLOW_MARK.ring); expect(mk.get(33)).toBe(GLOW_MARK.hat); expect(mk.get(64)).toBe(GLOW_MARK.caliper);
  });
});
