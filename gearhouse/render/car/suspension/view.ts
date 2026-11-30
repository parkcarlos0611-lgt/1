// The builder's suspension view (docs/systems/101, M3): the car with its body taken off and its wheels' faces too, so the
// arms, the coil-overs, the brakes and the powertrain show; and a slow bounce that takes each wheel through its travel
// and the front wheels from lock to lock, so the linkage is seen working.
import type { Mesh } from '../mesh';
import { isSuspPart } from './names';

const bares = new WeakMap<Mesh, Mesh>();
/** the mesh with only its chassis: the suspension, the powertrain (the rig's `chassis` names), the tyres and the rims;
 *  a Blender package's wheels (`wheel_<corner>_*`) and brakes stay whole. Its close-up model bared too */
export function bareMesh(M: Mesh): Mesh { const have = bares.get(M); if (have) return have; const rig = M.susp; if (!rig) return M;
  const N = M.names ?? [], own = new Set(rig.chassis ?? []), keep: number[] = [], kept = (n: string) => isSuspPart(n) || own.has(n) || /^(tyre|rim|wheel_[FR][LR](_|$))/.test(n);
  for (let t = 0; t < M.n; t++) if (kept(N[M.part[t]!] ?? '')) keep.push(t);
  const pick = <A extends Float32Array | Uint8Array | Int16Array>(a: A, w: number, make: (n: number) => A): A => { const o = make(keep.length * w); keep.forEach((t, i) => o.set(a.subarray(t * w, t * w + w), i * w)); return o; };
  const f32 = (n: number) => new Float32Array(n), u8 = (n: number) => new Uint8Array(n);
  const B: Mesh = { ...M, decals: [], n: keep.length, pos: pick(M.pos, 9, f32), col: pick(M.col, 3, u8), gloss: pick(M.gloss, 1, f32),
    part: pick(M.part, 1, n => new Int16Array(n)), kind: pick(M.kind, 1, u8), tex: pick(M.tex, 1, u8),
    // the per-triangle extras ride along (a package's own normals and picture coordinates)
    ...(M.shade ? { shade: pick(M.shade, 9, f32) } : {}), ...(M.skinUV ? { skinUV: pick(M.skinUV, 6, f32) } : {}), ...(M.uv ? { uv: pick(M.uv, 9, f32) } : {}),
    ...(M.bone ? { bone: pick(M.bone, 1, u8) } : {}), ...(M.dial ? { dial: pick(M.dial, 1, u8) } : {}),
    // the body's drawn lines and lamps go with it; the machinery's lines stay
    ...(M.lines ? { lines: M.lines.filter(l => l.part !== undefined && kept(l.part)) } : {}), hinges: [] };
  delete B.lampSlots; delete B.close; if (M.close) { const C = bareMesh(M.close); if (C !== M.close) B.close = C; }
  bares.set(M, B); return B; }

/** the demo's pose at time t (s): each wheel's travel (m: the two axles a quarter turn apart, a little roll between the
 *  sides), the front wheels' steer swinging slowly, the wheels turning */
export function bounce(t: number): { travel: number[]; steerL: number; steerR: number; spin: number } {
  const a = t * 1.5, up = (ph: number) => -0.012 + 0.062 * Math.sin(a + ph), st = 0.3 * Math.sin(t * 0.55);
  return { travel: [up(0), up(0.9), up(1.6), up(2.5)], steerL: st * (st > 0 ? 1.08 : 0.93), steerR: st * (st > 0 ? 0.93 : 1.08), spin: t * 1.2 }; }
