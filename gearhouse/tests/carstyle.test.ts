import { describe, it, expect, afterEach } from 'vitest';
import { carStyle, resolveCarStyle, setCarStyle, trialFor, msaaSamples, dynResMin, FRL } from '../render/live/carstyle';

describe('car look trial (render/live/carstyle.ts)', () => {
  afterEach(() => { setCarStyle('base', ''); });
  it('defaults to the look as it is; the address wins over the setting', () => {
    expect(resolveCarStyle(undefined, '')).toBe('base');
    expect(resolveCarStyle('frl', '')).toBe('frl');
    expect(resolveCarStyle('frl', '?style=base')).toBe('base');
    expect(resolveCarStyle('base', '?style=frl')).toBe('frl');
    expect(resolveCarStyle('nonsense', '?style=x')).toBe('base');
  });
  it('applies to the E46 alone, and only while the trial is on', () => {
    setCarStyle('base', ''); expect(trialFor('e46')).toBe(false);
    setCarStyle('frl', ''); expect(carStyle.mode).toBe('frl');
    expect(trialFor('e46')).toBe(true); expect(trialFor('n33')).toBe(false); expect(trialFor(undefined)).toBe(false);
  });
  it('multisamples only in the trial, capped by the GPU', () => {
    setCarStyle('base', ''); expect(msaaSamples(8)).toBe(0);
    setCarStyle('frl', ''); expect(msaaSamples(8)).toBe(FRL.msaa); expect(msaaSamples(2)).toBe(2); expect(msaaSamples(0)).toBe(0);
  });
  it('raises the dynamic resolution floor in the trial', () => {
    setCarStyle('base', ''); expect(dynResMin(0.6)).toBe(0.6);
    setCarStyle('frl', ''); expect(dynResMin(0.6)).toBe(0.8); expect(dynResMin(0.9)).toBe(0.9);
  });
});
