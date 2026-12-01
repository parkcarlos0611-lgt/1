// A Blender car package (render/car/pkg.ts, docs/systems/139 §2) on a tiny made-up package: two parts, one hinge.
import { describe, it, expect } from 'vitest';
import { pkgMesh, loadPkg, hingeKind, pkgSuspension, wheelRole, PKG_BASES, type CarPkg, type PkgFile } from '../render/car/pkg';
import { wheelsOf as wheelsOfMesh } from '../render/car/mesh';
import { boneAt, poseRig, poseMesh, solve, NB } from '../render/car/suspension';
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
  it('shows in the viewer only behind its flag; without the old cars the package cars alone', () => {
    expect(viewerCars(null).some(c => c.pkg)).toBe(false);
    expect(viewerCars(null, { pkg: pkgFlag(''), legacy: false }).map(c => c.pkg)).toEqual(['n33', 'e46', 'ae86']);
    const c = viewerCars(null, { pkg: 'n33' }).find(c => c.pkg); expect(c?.name).toBe('BCNR33'); expect(c?.design().body.base).toBe('bnr33');
  });
  it('lists the N33, E46 and AE86 packages by default, ?pkg=off hides them', () => {
    expect(pkgFlag('')).toEqual(['n33', 'e46', 'ae86']); expect(pkgFlag('?pkg=off')).toBeNull(); expect(pkgFlag('?pkg=e46')).toEqual(['e46']);
    const cs = viewerCars(null, { pkg: pkgFlag('') }).filter(c => c.pkg); expect(cs.map(c => c.pkg)).toEqual(['n33', 'e46', 'ae86']);
    expect(cs[2]!.name).toBe('AE86'); expect(PKG_BASES.ae86).toContain('pkg/ae86/');
    expect(cs[1]!.name).toBe('E46'); expect(cs[1]!.name).not.toContain('블렌더'); expect(PKG_BASES.e46).toContain('pkg/e46/');
  });
  it('reads the E46 package from the source tree (its hinges, sockets and stylized proportions)', () => {
    const dir = join(__dirname, '..', 'render', 'car', 'e46', 'pkg2'), pkg = JSON.parse(readFileSync(join(dir, 'car.json'), 'utf8')) as CarPkg & { stylize?: unknown; sockets?: Record<string, unknown> };
    const files: Record<string, PkgFile> = {}; for (const p of [...pkg.parts, ...(pkg.close?.parts ?? [])]) files[p.file] = JSON.parse(readFileSync(join(dir, p.file), 'utf8')) as PkgFile;
    const M = pkgMesh(pkg, files); expect(M.n).toBeGreaterThan(4000); expect(M.hinges?.map(h => h.id).sort()).toEqual(['bonnet', 'boot', 'doorL', 'doorR']);
    expect(pkg.stylize).toBeTruthy(); expect(Object.keys(pkg.sockets ?? {})).toContain('bumperF'); expect(M.close?.n).toBeGreaterThan(M.n);
  });
  it('carries the E46\'s stock cabin from the interior kit: door trims on the doors, its steering wheel not a road wheel, the eye for the 운전석 view', () => {
    const dir = join(__dirname, '..', 'render', 'car', 'e46', 'pkg2'), pkg = JSON.parse(readFileSync(join(dir, 'car.json'), 'utf8')) as CarPkg & { budget: Record<string, Record<string, number>> };
    const files: Record<string, PkgFile> = {}; for (const p of [...pkg.parts, ...(pkg.close?.parts ?? [])]) files[p.file] = JSON.parse(readFileSync(join(dir, p.file), 'utf8')) as PkgFile;
    const rows = pkg.parts.filter(p => p.interior); expect(new Set(rows.map(p => p.socket))).toEqual(new Set(['dash', 'doorTrimL', 'doorTrimR', 'floor', 'console', 'rear', 'seatL', 'seatR', 'wheel', 'shifter', 'handbrake']));
    // no trim layer over the body's inside (docs/systems/147 §5-11): the shell's and the doors' own inner side painted, by part index
    expect(rows.some(p => /^trim/.test(p.name))).toBe(false); expect(pkg.interior?.paint?.parts).toEqual(['body', 'door_L', 'door_R']);
    expect(rows.filter(p => p.socket === 'doorTrimR').every(p => p.hinge === 'doorR')).toBe(true); expect(pkg.budget.race!.interior).toBeLessThanOrEqual(4000);
    const M = pkgMesh(pkg, files); expect(wheelsOfMesh(M)).toHaveLength(4);
    for (const X of [M, M.close!]) { const C = X.cabPaint!; expect(C.parts.map(i => X.names![i])).toEqual(['body', 'door_L', 'door_R']); expect(C.rail).toBeGreaterThan(C.belt); expect(C.x1).toBeGreaterThan(C.x0); } expect(M.eye).toEqual(pkg.interior?.anchors?.eye); expect(M.names).toContain('wheel_rubber');
    // the live cluster (the old TS cabins' instruments): the two faces' needles and the steering wheel on bones, the wheel's triangles on its bone
    for (const X of [M, M.close!]) { const R = X.dials!; expect(R.dials.map(d => d.id)).toEqual(['speedo', 'fuel', 'tach', 'oilTemp', 'steer']);
      const steer = R.dials.find(d => d.id === 'steer')!; expect(R.bones).toBe(steer.bone + 1);
      const onSteer = Array.from({ length: X.n }, (_, t) => t).filter(t => X.dial![t] === steer.bone); expect(onSteer.length).toBeGreaterThan(100); expect(onSteer.every(t => /^wheel(_|$)/.test(X.names![X.part[t]!]!) && !/^wheel_[FR][LR]/.test(X.names![X.part[t]!]!))).toBe(true);
      expect(X.uv?.length).toBe(X.n * 9); expect(X.skinUV?.length).toBe(X.n * 6); }
    const D = pkgMesh(pkg, files, { gauges: null }); expect(D.dials).toBeUndefined();
  });
  // docs/systems/139 §2-3c: the TS cars' solved suspension under a package's own wheels
  const readPkg = (id: string) => { const dir = join(__dirname, '..', 'render', 'car', id, 'pkg2'), pkg = JSON.parse(readFileSync(join(dir, 'car.json'), 'utf8')) as CarPkg;
    const files: Record<string, PkgFile> = {}; for (const p of [...pkg.parts, ...(pkg.close?.parts ?? [])]) files[p.file] = JSON.parse(readFileSync(join(dir, p.file), 'utf8')) as PkgFile; return { pkg, files }; };
  it('builds the linkage under the N33 package: four wheels on the rig, its brakes on the uprights, the wheels steer and travel', () => {
    const { pkg, files } = readPkg('n33'), M = pkgMesh(pkg, files);
    for (const X of [M, M.close!]) { const C = X.cabPaint!; expect(C.parts.map(i => X.names![i])).toEqual(['body', 'door_L', 'door_R']); expect(C.rail).toBeGreaterThan(C.belt); }   /* the cabin painted, not lined (docs/systems/147 §5-11) */
    for (const X of [M, M.close!]) { const rig = X.susp!; expect(rig.corners).toHaveLength(4); const W = wheelsOfMesh(X); expect(W).toHaveLength(4);
      // each wheel's hub is where the rig holds it at the static ride, within a millimetre
      const P = poseRig(rig); for (const w of W) { const k = (w.front ? 0 : 2) + (w.hy > 0 ? 0 : 1), f = P.wheels[k]!.from; expect(Math.hypot(f[0] - w.hx, f[1] - w.hy, f[2] - w.hz)).toBeLessThan(2); }
      const N = X.names!; expect(N).toContain('wishboneLower'); expect(N).toContain('spring'); expect(N).not.toContain('caliper');   // the library's brake in place of the rig's
      const t = Array.from({ length: X.n }, (_, i) => i).find(i => N[X.part[i]!] === 'brake_FL_painted')!, q = t * 9;
      expect(boneAt(rig, 'brake_FL_painted', X.pos[q]!, X.pos[q + 1]!)).toBe(1 + 0 * NB + 2);   // the front left upright
      expect(W.every(w => w.tris.every(i => !/^brake/.test(N[X.part[i]!]!)))).toBe(true);
      const S = poseRig(rig, [50, 0, 0, 0], 0.3, 0.3); expect(S.wheels[0]!.wc[2] - S.wheels[0]!.from[2]).toBeGreaterThan(40);
      const moved = poseMesh(X, S); expect(moved.pos.some((v, i) => Math.abs(v - X.pos[i]!) > 20)).toBe(true); }
  });
  it('lays the E46\'s struts and multilinks about its wheels, and takes a car.json suspension block\'s points', () => {
    const { pkg, files } = readPkg('e46'), S = pkgSuspension(pkg, files)!; expect(S.corners.map(H => H.type)).toEqual(['macpherson', 'macpherson', 'multilink', 'multilink']); expect(S.ownBrakes).toBe(true);
    expect(S.wheels.f.x).toBeCloseTo(pkg.hubs!.FL![0], 0);
    const H = S.corners[0]!, own = { preset: 'f355', points: { F: { lower: { f: H.lower.f.map((v, i) => v + (i === 2 ? 10 : 0)) as [number, number, number], r: H.lower.r, bj: H.lower.bj } } } };
    const T = pkgSuspension({ ...pkg, suspension: own }, files)!; expect(T.corners[0]!.lower.f[2]).toBeCloseTo(H.lower.f[2] + 10, 5); expect(T.corners[1]!.lower.f[1]).toBeCloseTo(-H.lower.f[1], 5);
    expect(T.corners[0]!.type).toBe('doubleWishbone'); expect(solve(T.corners[0]!, 0).ok).toBe(true);
    expect(wheelRole({ name: 'wheels_rubber', file: '', mat: 'rubber', socket: 'wheels' })).toBe('wheel'); expect(wheelRole({ name: 'brake_FL_painted', file: '', mat: 'painted', wheel: 'FL' })).toBe('brake'); expect(wheelRole({ name: 'body', file: '', mat: 'paint' })).toBeNull();
  });
  it('names a placeholder that holds all four wheels by corner', () => {
    const ring = (x: number, y: number): PkgFile => { const P: number[] = [], I: number[] = []; for (let k = 0; k < 12; k++) { const a = k / 12 * Math.PI * 2; P.push(x + Math.cos(a) * 320, y, 320 + Math.sin(a) * 320); } for (let k = 1; k < 11; k++) I.push(0, k, k + 1); return { positions: P, indices: I }; };
    const four: PkgFile = (() => { const fs = [ring(800, 760), ring(800, -760), ring(3400, 760), ring(3400, -760)] as { positions: number[]; indices: number[] }[], P: number[] = [], I: number[] = [];
      for (const f of fs) { const o = P.length / 3; P.push(...f.positions); I.push(...f.indices.map(i => i + o)); } return { positions: P, indices: I }; })();
    const M = pkgMesh({ length: 4200, hubs: { FL: [800, 760, 320], RL: [3400, 760, 320] }, parts: [{ name: 'body', file: 'body.json', mat: 'paint' }, { name: 'wheels_rubber', file: 'w.json', mat: 'rubber', socket: 'wheels' }] }, { 'body.json': FILES['body.json']!, 'w.json': four });
    expect([...new Set(M.names)].filter(n => n?.startsWith('wheel_')).sort()).toEqual(['wheel_FL_rubber', 'wheel_FR_rubber', 'wheel_RL_rubber', 'wheel_RR_rubber']);
    expect(wheelsOfMesh(M)).toHaveLength(4); expect(M.susp?.corners).toHaveLength(4); expect(M.names).toContain('caliper');   // no brake of its own: the rig's
  });
});
