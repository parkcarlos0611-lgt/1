import { describe, it, expect, afterEach } from 'vitest';
import { carStyle, resolveCarStyle, setCarStyle, trialFor, msaaSamples, dynResMin, FRL } from '../render/live/carstyle';
import { hullSetBack } from '../render/live/style';
import { seamLines, cutAt } from '../render/car/edges';
import { pkgMesh, type CarPkg, type PkgFile } from '../render/car/pkg';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

describe('car look trial (render/live/carstyle.ts)', () => {
  afterEach(() => { setCarStyle('base', ''); });
  it('defaults to the FRL look; the address wins over the setting', () => {
    expect(resolveCarStyle(undefined, '')).toBe('frl');
    expect(resolveCarStyle('frl', '')).toBe('frl');
    expect(resolveCarStyle('frl', '?style=base')).toBe('base');
    expect(resolveCarStyle('base', '?style=frl')).toBe('frl');
    expect(resolveCarStyle('nonsense', '?style=x')).toBe('frl');
  });
  it('applies to the E46 alone, and only while the trial is on', () => {
    setCarStyle('base', ''); expect(trialFor('e46')).toBe(false);
    setCarStyle('frl', ''); expect(carStyle.mode).toBe('frl');
    expect(trialFor('e46')).toBe(true); expect(trialFor('n33')).toBe(true); expect(trialFor('s180')).toBe(false); expect(trialFor(undefined)).toBe(false);
  });
  it('multisamples only in the trial, capped by the GPU', () => {
    setCarStyle('base', ''); expect(msaaSamples(8)).toBe(0);
    setCarStyle('frl', ''); expect(msaaSamples(8)).toBe(FRL.msaa); expect(msaaSamples(2)).toBe(2); expect(msaaSamples(0)).toBe(0);
  });
  it('raises the dynamic resolution floor in the trial', () => {
    setCarStyle('base', ''); expect(dynResMin(0.6)).toBe(0.6);
    setCarStyle('frl', ''); expect(dynResMin(0.6)).toBe(0.8); expect(dynResMin(0.9)).toBe(0.9);
  });
  it('line rules (docs/systems/147): the trial hull sets back past a 2 cm step; each lid, door and bumper owns one seam line', () => {
    expect(hullSetBack(1, 0.01)).toBeCloseTo(0.033); expect(hullSetBack(1, 0.01, true)).toBeCloseTo(0.09);
    const dir = join(__dirname, '..', 'render', 'car', 'e46', 'pkg2'), pkg = JSON.parse(readFileSync(join(dir, 'car.json'), 'utf8')) as CarPkg;
    const files: Record<string, PkgFile> = {}; for (const p of [...pkg.parts, ...(pkg.close?.parts ?? [])]) files[p.file] = JSON.parse(readFileSync(join(dir, p.file), 'utf8')) as PkgFile;
    const M = pkgMesh(pkg, files); expect(M.trial).toBe(true); expect(M.cabinNames).toContain('dash'); expect(M.cabinNames).not.toContain('door_L');
    const L = seamLines(M, ['bonnet', 'boot', 'door_L', 'door_R', 'bumperF', 'bumperR']);
    expect(L.map(l => l.part)).toEqual(['bonnet', 'boot', 'door_L', 'door_R', 'bumperF', 'bumperR']); expect(L.every(l => l.closed && l.pts.length > 20)).toBe(true);
    expect(pkg.parts.some(p => /rubber/.test(p.name) && p.name.startsWith('trimDoor'))).toBe(false);   /* the sub-pixel belt lip is gone */
    /* the bonnet's seam stops at the windscreen's frame band (FRL: no line under the windscreen): open, its ends off the
       cowl, the rest of its outline kept; the other lids untouched */
    const F = seamLines(M, ['bonnet', 'door_L'], 60, { atFrame: ['bonnet'] }), bon = F.filter(l => l.part === 'bonnet');
    expect(bon.length).toBe(1); expect(bon[0]!.closed).toBeFalsy(); expect(bon[0]!.pts.length).toBeGreaterThan(L[0]!.pts.length * 0.6);
    const rearX = Math.max(...L[0]!.pts.map(p => p[0])); expect(Math.max(...bon[0]!.pts.map(p => p[0]))).toBeLessThan(rearX - 5);
    expect(F.find(l => l.part === 'door_L')!.closed).toBe(true);
    expect(cutAt({ kind: 'panel', closed: true, pts: [[0, 0, 0], [1, 0, 0], [2, 0, 0], [3, 0, 0]] }, p => p[0] === 2).map(l => l.pts.map(p => p[0]))).toEqual([[3, 0, 1]]);
  });
});
