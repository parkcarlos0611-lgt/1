// The wheel library's packages (tools/blender/carlib/wheels.py --export -> render/car/wheels/pkg2/, docs/systems/139 §2-2b):
// each wheel reads as a pkg2 package about its hub, with the numbers its index promises.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { pkgMesh, type CarPkg, type PkgFile, type PkgGeom } from '../render/car/pkg';

const DIR = join(__dirname, '..', 'render', 'car', 'wheels', 'pkg2');
const read = <T>(...p: string[]) => JSON.parse(readFileSync(join(DIR, ...p), 'utf8')) as T;
interface WheelRow { id: string; dir: string; design: string; rim: number; tyreR: number; outerY: number; innerY: number; budget: { race: number; close: number } }
interface WheelPkg extends CarPkg { parts: (CarPkg['parts'][number] & { tris: number; spin?: boolean })[]; budget: Record<string, { total: number }> }
const index = read<{ texture: string; materials: string[]; designs: { id: string }[]; wheels: WheelRow[] }>('wheels.json');

describe('wheel library packages', () => {
  it('lists at least three designs at 16, 17 and 18 inches, within the triangle lines', () => {
    expect(index.designs.length).toBeGreaterThanOrEqual(3); expect(index.materials).toContain('cutout');
    for (const d of index.designs) expect(index.wheels.filter(w => w.design === d.id).map(w => w.rim).sort()).toEqual([16, 17, 18]);
    for (const w of index.wheels) { expect(w.budget.race).toBeLessThanOrEqual(560); expect(w.budget.close / w.budget.race).toBeGreaterThanOrEqual(1.3); expect(w.budget.close / w.budget.race).toBeLessThanOrEqual(2.05); }
  });
  it('every wheel is a pkg2 package about its hub: sizes, uvs, winding, the cut-out face', () => {
    for (const w of index.wheels) {
      const pkg = read<WheelPkg>(w.dir, 'car.json'), files: Record<string, PkgFile> = {};
      for (const p of [...pkg.parts, ...(pkg.close?.parts ?? [])]) files[p.file] = read<PkgFile>(w.dir, p.file);
      expect(pkg.parts.some(p => p.mat === 'cutout' && p.spin)).toBe(true); expect(pkg.parts.some(p => /^brake/.test(p.name) && !p.spin)).toBe(true);
      for (const lod of [pkg.parts, pkg.close!.parts] as WheelPkg['parts'][]) {
        let R = 0, y0 = Infinity, y1 = -Infinity, tris = 0;
        for (const p of lod) { const g = files[p.file] as PkgGeom, P = g.positions, N = g.normals!, U = g.uvs!, I = g.indices!; tris += I.length / 3; expect(I.length / 3).toBe(p.tris);
          expect(N.length).toBe(P.length); expect(U.length * 3).toBe(P.length * 2); expect(Math.min(...U)).toBeGreaterThanOrEqual(0); expect(Math.max(...U)).toBeLessThanOrEqual(1);
          for (let i = 0; i < P.length; i += 3) { R = Math.max(R, Math.hypot(P[i]!, P[i + 2]!)); y0 = Math.min(y0, P[i + 1]!); y1 = Math.max(y1, P[i + 1]!); }
          for (let t = 0; t < I.length; t += 3) { const [a, b, c] = [I[t]! * 3, I[t + 1]! * 3, I[t + 2]! * 3], u = [0, 1, 2].map(k => P[b + k]! - P[a + k]!), v = [0, 1, 2].map(k => P[c + k]! - P[a + k]!);
            const x = [u[1]! * v[2]! - u[2]! * v[1]!, u[2]! * v[0]! - u[0]! * v[2]!, u[0]! * v[1]! - u[1]! * v[0]!], n = [0, 1, 2].map(k => N[a + k]! + N[b + k]! + N[c + k]!);
            expect(x[0]! * n[0]! + x[1]! * n[1]! + x[2]! * n[2]!).toBeGreaterThan(0); } }
        expect(R).toBeCloseTo(w.tyreR, 0); expect(y1).toBeCloseTo(w.outerY, 0); expect(y0).toBeCloseTo(w.innerY, 0); expect(tris).toBe(lod === pkg.parts ? w.budget.race : w.budget.close);
      }
      const M = pkgMesh(pkg, files, { base: w.dir }); expect(M.close).toBeTruthy(); expect(M.skin && 'url' in M.skin ? M.skin.url : '').toBe(w.dir + '../atlas.png');
    }
  });
});
