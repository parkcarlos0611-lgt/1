// The car-wide systems of docs/systems/127: a part taken off leaves no mark (the empty socket shades as the panel round
// it), and the systems added after it (chrome, wheel size, lamps, dash glow, hinges, mirrors and logo slots).
import { describe, expect, it } from 'vitest';
import { p959Model, buildShell, shellSkin } from '../render/car/p959';
import { KINDS, CHROME } from '../render/car/mesh';
import { stockParts } from '../render/car/attach/stock';
import { readFileSync } from 'node:fs';

const LUMP = { bumperF: 'std', bumperR: 'std', lamp: 'none', smalls: false, openings: false, glass: 'stock' } as const;
const near = (M: { pos: Float32Array }, t: number, c: number[], r: number) => { const q = t * 9; return Math.hypot((M.pos[q]! + M.pos[q + 3]! + M.pos[q + 6]!) / 3 - c[0]!, (M.pos[q + 1]! + M.pos[q + 4]! + M.pos[q + 7]!) / 3 - c[1]!, (M.pos[q + 2]! + M.pos[q + 5]! + M.pos[q + 8]!) / 3 - c[2]!) < r; };

describe('127 §1: a part taken off leaves no mark', () => {
  it('the 599 lump without its head lamps: the socket shades as the pod, not as its own tilted flat', () => {
    const R = p959Model({ ...LUMP }), M = R.mesh; expect(M.shade?.length).toBe(M.n * 9);
    let fixed = 0, worst = 1; for (let t = 0; t < R.shellTris; t++) { if (!near(M, t, [270, 615, 640], 110)) continue; const q = t * 9, s = M.shade!;
      if (!(s[q] || s[q + 1] || s[q + 2])) continue; fixed++;
      // the socket's flat faces forward by 38.7 degrees; the shade the pod's, more upward on average
      worst = Math.min(worst, s[q + 2]!); }
    expect(fixed).toBeGreaterThan(20); expect(worst).toBeGreaterThan(0.2);
    // the stock car's lamp in its socket: nothing fixed there (the lens is the lamp's)
    const S = p959Model({}).mesh; let any = 0; for (let t = 0; t < S.n; t++) if (S.shade && near(S, t, [270, 615, 640], 110) && (S.shade[t * 9] || S.shade[t * 9 + 2])) any++;
    expect(any).toBe(0); });
});

describe('127 §2: real chrome', () => {
  it('the chrome kind is the one the shaders draw as a chrome ball, and the stock trim takes it', () => {
    expect(KINDS.indexOf('chrome')).toBe(20); expect(CHROME[2]).toBe('chrome');
    const fs = readFileSync(new URL('../render/live/renderer.ts', import.meta.url), 'utf8'); expect(fs).toContain('kind == 20'); expect(fs).toContain('kind >= 11 && kind <= 19');
    const S = buildShell({ ...LUMP, lamps: false }), M = p959Model({ ...LUMP, placed: stockParts('p959', shellSkin(S)) }).mesh, C = KINDS.indexOf('chrome');
    const names = new Set<string>(); for (let t = 0; t < M.n; t++) if (M.kind[t] === C) names.add(M.names![M.part[t]!]!);
    expect([...names]).toContain('exhaustTip'); });
});
