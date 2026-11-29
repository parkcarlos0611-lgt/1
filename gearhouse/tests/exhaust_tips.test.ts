import { describe, it, expect } from 'vitest';
import { exhaustTips } from '../render/live/exhaust';
import type { Mesh } from '../render/car/mesh';
/** a pipe as a ring of quads from a to b (along x or y), radius 35 mm, its part number */
const pipe = (pos: number[], part: number[], k: number, a: number[], b: number[]) => { const ax = a[0] !== b[0] ? 0 : 1, o = ax === 0 ? 1 : 0;
  for (let i = 0; i < 10; i++) { const t0 = i / 10 * 2 * Math.PI, t1 = (i + 1) / 10 * 2 * Math.PI, at = (e: number[], t: number) => { const p = [...e]; p[o]! += 35 * Math.cos(t); p[2]! += 35 * Math.sin(t); return p; };
    pos.push(...at(a, t0), ...at(b, t0), ...at(b, t1), ...at(a, t0), ...at(b, t1), ...at(a, t1)); part.push(k, k); } };
const mesh = (f: (pos: number[], part: number[]) => void): Mesh => { const pos: number[] = [], part: number[] = []; pos.push(0, 0, 0, 100, 0, 0, 0, 100, 0); part.push(0); f(pos, part);
  return { n: part.length, pos: new Float32Array(pos), part: new Int16Array(part), names: ['body', 'exhaust'] } as unknown as Mesh; };
describe('the exhaust tips from the mesh (docs/systems/128)', () => {
  it('finds both tips of a twin rear exit, at the back of each pipe, pointing back', () => {
    const T = exhaustTips(mesh((p, q) => { pipe(p, q, 1, [4100, 500, 270], [4250, 500, 270]); pipe(p, q, 1, [4100, -500, 270], [4250, -500, 270]); }));
    expect(T).toHaveLength(2); for (const t of T) { expect(t.p[0]).toBeCloseTo(4250, 0); expect(Math.abs(t.p[1])).toBeCloseTo(500, 0); expect(t.p[2]).toBeCloseTo(270, 0); expect(t.d).toEqual([1, 0, 0]); } });
  it('a side exit points out of its side; no exhaust part, no tips', () => {
    const T = exhaustTips(mesh((p, q) => pipe(p, q, 1, [2000, -700, 300], [2000, -950, 300])));
    expect(T).toHaveLength(1); expect(T[0]!.p[1]).toBeCloseTo(-950, 0); expect(T[0]!.d).toEqual([0, -1, 0]);
    expect(exhaustTips(mesh(() => {}))).toHaveLength(0); });
});
