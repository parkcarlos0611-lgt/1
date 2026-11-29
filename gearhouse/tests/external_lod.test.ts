import { describe, it, expect } from 'vitest';
import { Build, type V } from '../render/car/mesh';
import { extPartMesh, dropParts, withExtPart, type ExtPart } from '../render/car/external';
import { joinMeshes } from '../render/car/bodies';
import { skinCorners } from '../render/live/gpu';
import { pickLod, viewDist, LOD_NEAR_M } from '../render/live/lod';

const PART: ExtPart = { texture: 'x.png', tris: [
  { m: 'paint', p: [0, 0, 0, 100, 0, 0, 0, 100, 0], n: [0, 0, 1, 0, 0.6, 0.8, 0.6, 0, 0.8], uv: [0, 0, 1, 0, 0, 1] },
  { m: 'dark', p: [0, 0, 10, 100, 0, 10, 0, 100, 10], n: [0, 0, 1, 0, 0, 1, 0, 0, 1], uv: [0.5, 0.5, 1, 0.5, 0.5, 1] }] };
function body() { const b = new Build(); b.name('bumperF').mat('#204060', 0.5, 'paint'); b.tri([0, 0, 0], [1, 0, 0], [0, 1, 0]).tri([0, 0, 1], [1, 0, 1], [0, 1, 1]); b.name('door').mat('#204060', 0.5, 'paint'); b.tri([5, 0, 0], [6, 0, 0], [5, 1, 0]); return b.mesh(1000); }

describe('parts made elsewhere (docs/systems/132 §3)', () => {
  it('builds a part file with its own normals and picture coordinates', () => {
    const M = extPartMesh(PART, { length: 1000, name: 'bumperF', paint: '#ff0000' });
    expect(M.n).toBe(2); expect(M.names![M.part[1]!]).toBe('bumperF'); expect(M.names![M.part[0]!]).toBe('bumperF_dark');   /* sorted by material */
    Array.from(M.shade!.slice(9, 18)).forEach((v, i) => expect(v).toBeCloseTo(PART.tris[0]!.n[i]!, 6)); expect(M.skinUV!.length).toBe(12); expect(Array.from(M.col.slice(3, 6))).toEqual([255, 0, 0]); });
  it('drops parts and lays the new one in, the picture kept', () => {
    const B = body(), kept = dropParts(B, n => n === 'bumperF'); expect(kept.n).toBe(1); expect(kept.names![kept.part[0]!]).toBe('door');
    const add = extPartMesh(PART, { length: 1000, name: 'bumperF', paint: '#204060' }), W = withExtPart(B, add, { url: 'x.png' }, { hide: n => n === 'bumperF' });
    expect(W.n).toBe(3); expect(W.skin).toEqual({ url: 'x.png' }); expect(Number.isNaN(W.skinUV![0])).toBe(true); expect(W.skinUV![6]).toBe(0.5);
    expect(W.names![W.part[2]!]).toBe('bumperF'); Array.from(W.shade!.slice(18, 27)).forEach((v, i) => expect(v).toBeCloseTo(PART.tris[0]!.n[i]!, 6));
    const J = joinMeshes(1000, W, body()); expect(J.skinUV!.length).toBe(J.n * 6); expect(J.skin).toEqual({ url: 'x.png' }); });
  it('turns the coordinates into the GPU corners (rows from the top), zero where none', () => {
    const W = withExtPart(body(), extPartMesh(PART, { length: 1000, name: 'b', paint: '#000000' }), { url: 'x' }, { hide: n => n === 'bumperF' }), C = skinCorners(W, [0, 1, 2])!;
    expect(Array.from(C.slice(0, 3))).toEqual([0, 0, 0]); expect(Array.from(C.slice(9, 12))).toEqual([0.5, 0.5, 1]); expect(Array.from(C.slice(18, 21))).toEqual([0, 1, 1]); expect(Array.from(C.slice(24, 27))).toEqual([0, 0, 1]);
    expect(skinCorners(body(), [0, 1])).toBeNull(); });
});

describe('the close-up and race models (decision 2026-11-29)', () => {
  it('draws the close-up model in a close-up context or near the camera, else the race one', () => {
    const close = { id: 'close' }, race = { id: 'race', close } as { id: string; close?: { id: string } };
    expect(pickLod(race, { closeUp: true, dist: 100 })).toBe(close); expect(pickLod(race, { dist: LOD_NEAR_M - 1 })).toBe(close); expect(pickLod(race, { dist: 40 })).toBe(race);
    const plain = { id: 'p' } as { id: string; close?: { id: string } }; expect(pickLod(plain, { closeUp: true })).toBe(plain); });
  it('measures the camera distance in both views', () => {
    expect(viewDist({ eye: [3, 4, 0], mm: 10, H: 600 }, [0, 0, 0])).toBe(5); expect(viewDist({ mm: 10, H: 500 }, [0, 0, 0])).toBe(10); });
});
void (0 as unknown as V);
