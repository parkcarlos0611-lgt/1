import { describe, it, expect } from 'vitest';
import { roadMix } from '../ui/sound';
describe('the road under the car, for its sound (docs/systems/128)', () => {
  it('each surface as loud as its wheels share and the speed; nothing standing still', () => {
    const c = roadMix(['concrete', 'concrete', 'concrete', 'concrete'], 40); expect(c.concrete).toBeCloseTo(1); expect(c.gravel + c.grass + c.kerb).toBe(0);
    expect(roadMix(['concrete', 'concrete', 'concrete', 'concrete'], 20).concrete).toBeLessThan(c.concrete);
    expect(roadMix(['gravel', 'gravel', 'grass', 'grass'], 0).gravel).toBe(0);
    const m = roadMix(['concrete', 'gravel', 'concrete', 'gravel'], 30); expect(m.gravel).toBeCloseTo(0.5); expect(m.concrete).toBeGreaterThan(0); });
  it('the kerbs by side: the left wheels on it rumble the left', () => {
    const m = roadMix(['kerb', 'asphalt', 'kerb', 'asphalt'], 20); expect(m.kerbL).toBeCloseTo(1); expect(m.kerbR).toBe(0); expect(m.asphalt).toBeGreaterThan(0); });
});
