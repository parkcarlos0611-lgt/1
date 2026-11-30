// A Blender car package (render/car/pkg.ts, docs/systems/139 §2) on a tiny made-up package: two parts, one hinge.
import { describe, it, expect } from 'vitest';
import { pkgMesh, loadPkg, hingeKind, PKG_BASES, type CarPkg, type PkgFile } from '../render/car/pkg';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { KINDS } from '../render/car/mesh';
import { skinCorners } from '../render/live/gpu';
import { panelBones, hingeRig, poseHinges } from '../render/car/hinge';
import { viewerCars, pkgFlag } from '../ui/shell/viewercars';

const quad = (x0: number, x1: number, y: number, z0: number, z1: number): PkgFile => ({ positions: [x0, y, z0, x1, y, z0, x1, y, z1, x0, y, z1], normals: [0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0], uvs: [0, 0, 1, 0, 1, 1, 0, 1], indices: [0, 1, 2, 0, 2, 3] });
const PKG: CarPkg = { parts: [{ name: 'body', file: 'body.json', mat: 'paint' }, { name: 'doorL', file: 'door.json', mat: 'glass', hinge: 'doorL' }],
  hinges: [{ name: 'doorL', a: [1500, 800, 300], b: [1500, 800, 1100], open: 60 }],
  close: { parts: [{ name: 'body', file: 'body.json', mat: 'paint' }, { name: 'doorL', file: 'door.json', mat: 'glass', hinge: 'doorL' }, { name: 'trim', file: 'trim.json', mat: 'chrome' }] } };
const FILES: Record<string, PkgFile> = { 'body.json': quad(0, 4500, 0, 200, 1300), 'door.json': quad(1500, 2500, 800, 300, 1100), 'trim.json': quad(1000, 1200, 810, 400, 420) };

describe('a car package', () => {
  it('cuts its cutout slot by the picture\'s alpha: the corners flagged 2, their u back to 0..1 (docs/systems/139 §2-2a)', () => {
    const P: CarPkg = { texture: 'atlas.png', parts: [{ name: 'body', file: 'body.json', mat: 'paint' }, { name: 'wheelFL', file: 'spokes.json', mat: 'cutout' }] };
    const M = pkgMesh(P, { 'body.json': FILES['body.json']!, 'spokes.json': quad(0, 600, 900, 0, 600) });
    const S = skinCorners(M, [0, 1, 2, 3])!; expect([S[2], S[11], S[20], S[29]]).toEqual([1, 1, 2, 2]);
    expect(Math.max(...[18, 21, 24, 27, 30, 33].map(i => S[i]!))).toBeLessThanOrEqual(1); expect(KINDS[M.kind[2]!]).toBe('plain');
  });
  it('names its parts, maps its materials, keeps its normals', () => {
    const M = pkgMesh(PKG, FILES, { paint: '#c01010' });
    expect(M.n).toBe(4); expect(M.length).toBe(4500); expect([...new Set(M.part)].map(p => M.names![p])).toEqual(['body', 'doorL']);
    expect(KINDS[M.kind[0]!]).toBe('paint'); expect([...M.col.subarray(0, 3)]).toEqual([0xc0, 0x10, 0x10]); expect(KINDS[M.kind[2]!]).toBe('glass');
    expect([...M.shade!.subarray(0, 9)]).toEqual([0, 1, 0, 0, 1, 0, 0, 1, 0]);
    expect(M.skinUV).toBeUndefined();   // no picture in the package
  });
  it('turns its door on its own hinge, nothing else added', () => {
    const M = pkgMesh(PKG, FILES); expect(M.hinges).toHaveLength(1); const h = M.hinges![0]!;
    expect(h).toMatchObject({ id: 'doorL', kind: 'door', parts: ['doorL'], open: 60 }); expect(h.shutParts).toBeUndefined();
    expect([...panelBones(M, M.hinges!)]).toEqual([0, 0, 1, 1]);
    const B = poseHinges(hingeRig(M.hinges!), [1]); expect(B[12 + 0]).toBeCloseTo(Math.cos(Math.PI / 3), 5);   // the door's bone turned 60°
    expect(hingeKind({ name: 'hood', a: [0, 0, 0], b: [0, 1, 0], open: 50 })).toBe('bonnet'); expect(hingeKind({ name: 'trunk', a: [0, 0, 0], b: [0, 1, 0], open: 50 })).toBe('boot');
  });
  it('carries its close-up model, with the same hinges and its chrome', () => {
    const C = pkgMesh(PKG, FILES).close!; expect(C.n).toBe(6); expect(C.hinges?.map(h => h.id)).toEqual(['doorL']); expect(KINDS[C.kind[4]!]).toBe('chrome');
  });
  it('loads from beside the page, and is null when the package is missing', async () => {
    const get = async (u: string) => { const f = u.startsWith('pkg/n33/') ? u.slice(8) : null, v = f === 'car.json' ? PKG : f ? FILES[f] : undefined; return { ok: !!v, json: async () => v }; };
    const M = await loadPkg('n33', { get }); expect(M?.n).toBe(4); expect(M?.close?.n).toBe(6);
    expect(await loadPkg('nothing', { get })).toBeNull();
  });
  it('shows in the viewer only behind its flag', () => {
    expect(viewerCars(null).some(c => c.pkg)).toBe(false);
    const c = viewerCars(null, { pkg: 'n33' }).find(c => c.pkg); expect(c?.name).toContain('(블렌더 시험)'); expect(c?.design().body.base).toBe('bnr33');
  });
  it('lists the N33 and E46 packages by default, ?pkg=off hides them', () => {
    expect(pkgFlag('')).toEqual(['n33', 'e46']); expect(pkgFlag('?pkg=off')).toBeNull(); expect(pkgFlag('?pkg=e46')).toEqual(['e46']);
    const cs = viewerCars(null, { pkg: pkgFlag('') }).filter(c => c.pkg); expect(cs.map(c => c.pkg)).toEqual(['n33', 'e46']);
    expect(cs[1]!.name).toContain('E46'); expect(cs[1]!.name).toContain('(블렌더 시험)'); expect(PKG_BASES.e46).toContain('pkg/e46/');
  });
  it('reads the E46 package from the source tree (its hinges, sockets and stylized proportions)', () => {
    const dir = join(__dirname, '..', 'render', 'car', 'e46', 'pkg2'), pkg = JSON.parse(readFileSync(join(dir, 'car.json'), 'utf8')) as CarPkg & { stylize?: unknown; sockets?: Record<string, unknown> };
    const files: Record<string, PkgFile> = {}; for (const p of [...pkg.parts, ...(pkg.close?.parts ?? [])]) files[p.file] = JSON.parse(readFileSync(join(dir, p.file), 'utf8')) as PkgFile;
    const M = pkgMesh(pkg, files); expect(M.n).toBeGreaterThan(4000); expect(M.hinges?.map(h => h.id).sort()).toEqual(['bonnet', 'boot', 'doorL', 'doorR']);
    expect(pkg.stylize).toBeTruthy(); expect(Object.keys(pkg.sockets ?? {})).toContain('bumperF'); expect(M.close?.n).toBeGreaterThan(M.n);
  });
});
