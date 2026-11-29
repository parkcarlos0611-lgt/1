import { it } from 'vitest';
import { designMesh } from '../render/car/design';
import { modelCabin } from '../render/car/bodies';
import { DESIGN_P959, normalise } from '../core/design';
import { stockN33 } from '../core/bodies';
import { inCabin } from './powertrain_cabin.test';
it('probe', () => {
  for (const [id, d] of [['n33', normalise(stockN33())], ['p959', DESIGN_P959]] as const) {
    const M = designMesh(d as any, 0, 0, 0, 2), A = modelCabin(d as any)!; const hit = inCabin(M, A);
    console.log(id, JSON.stringify({ dashX: A.dashX, rearX: A.rearX, wellX: A.wellX, half: A.half, rearHalf: A.rearHalf, floorZ: A.floorZ, tH: A.tunnelHalf, tZ: A.tunnelZ }));
    const names = M.names ?? []; const bb: Record<string, number[]> = {};
    for (let t = 0; t < M.n; t++) { const nm = names[M.part[t]!] ?? ''; if (!hit[nm]) continue; const b = bb[nm] ??= [1e9, -1e9, 0, 1e9, -1e9];
      for (let k = 0; k < 3; k++) { const x = M.pos[t*9+k*3]!, y = M.pos[t*9+k*3+1]!, z = M.pos[t*9+k*3+2]!; b[0] = Math.min(b[0]!, x); b[1] = Math.max(b[1]!, x); b[2] = Math.max(b[2]!, Math.abs(y)); b[3] = Math.min(b[3]!, z); b[4] = Math.max(b[4]!, z); } }
    for (const [n, b] of Object.entries(bb)) console.log(' ', n, hit[n], 'x', b[0]!.toFixed(0), b[1]!.toFixed(0), '|y|', b[2]!.toFixed(0), 'z', b[3]!.toFixed(0), b[4]!.toFixed(0));
  } });
