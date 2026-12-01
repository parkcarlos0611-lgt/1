// The interior kit's packages (tools/blender/carlib/interior.py --export -> render/car/interior/pkg2/, docs/systems/139 §2-2c):
// every shared item and the assembled demo cabin read as pkg2 packages, the interior parts flagged and in their sockets.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { pkgMesh, PKG_MATS, type CarPkg, type PkgFile, type PkgGeom } from '../render/car/pkg';

const DIR = join(__dirname, '..', 'render', 'car', 'interior', 'pkg2');
const read = <T>(...p: string[]) => JSON.parse(readFileSync(join(DIR, ...p), 'utf8')) as T;
type Row = CarPkg['parts'][number] & { tris: number; interior?: boolean };
interface IPkg extends CarPkg { parts: Row[]; close: { parts: Row[] }; budget: Record<string, Record<string, number>> }
const index = read<{ materials: string[]; items: { id: string; dir: string; kind: string; budget: { race: number; close: number } }[]; demo: { dir: string } }>('interior.json');

function check(dir: string): IPkg {
  const pkg = read<IPkg>(dir, 'car.json'), files: Record<string, PkgFile> = {};
  for (const p of [...pkg.parts, ...pkg.close.parts]) {
    files[p.file] = read<PkgFile>(dir, p.file); expect(p.interior).toBe(true); expect(p.socket).toBeTruthy(); expect(PKG_MATS[p.mat]).toBeTruthy();
    const g = files[p.file] as PkgGeom, P = g.positions, N = g.normals!, U = g.uvs!, I = g.indices!; expect(I.length / 3).toBe(p.tris);
    expect(N.length).toBe(P.length); expect(U.length * 3).toBe(P.length * 2); expect(Math.min(...U)).toBeGreaterThanOrEqual(0); expect(Math.max(...U)).toBeLessThanOrEqual(1);
    for (let t = 0; t < I.length; t += 3) { const [a, b, c] = [I[t]! * 3, I[t + 1]! * 3, I[t + 2]! * 3], u = [0, 1, 2].map(k => P[b + k]! - P[a + k]!), v = [0, 1, 2].map(k => P[c + k]! - P[a + k]!);
      const x = [u[1]! * v[2]! - u[2]! * v[1]!, u[2]! * v[0]! - u[0]! * v[2]!, u[0]! * v[1]! - u[1]! * v[0]!], n = [0, 1, 2].map(k => N[a + k]! + N[b + k]! + N[c + k]!);
      expect(x[0]! * n[0]! + x[1]! * n[1]! + x[2]! * n[2]!).toBeGreaterThan(0); } }
  const M = pkgMesh(pkg, files, { base: dir }); expect(M.close).toBeTruthy(); return pkg;
}

describe('interior kit packages', () => {
  it('has every shared kind in two or more variants, each a pkg2 package', () => {
    for (const k of ['seat', 'wheel', 'shifter', 'handbrake', 'gauges', 'cage']) expect(index.items.filter(i => i.kind === k).length).toBeGreaterThanOrEqual(2);
    for (const i of index.items) { check(i.dir); expect(i.budget.close).toBeGreaterThanOrEqual(i.budget.race); }
  });
  it('the demo cabin: own parts + kit, door trims on the doors, under the interior warning line', () => {
    const pkg = check(index.demo.dir);
    for (const s of ['dash', 'floor', 'rear', 'doorTrimL', 'doorTrimR', 'seatL', 'seatR', 'wheel', 'shifter', 'handbrake', 'gauges', 'cage']) expect(pkg.sockets?.[s]?.parts.length).toBeGreaterThan(0);
    expect(pkg.parts.filter(p => p.socket === 'doorTrimL').every(p => p.hinge === 'doorL')).toBe(true);
    expect(pkg.parts.some(p => p.mat === 'cutout')).toBe(true);
    expect(pkg.budget.race!.total).toBeLessThanOrEqual(4000); expect(pkg.budget.close!.total).toBeLessThanOrEqual(8000);
  });
});
