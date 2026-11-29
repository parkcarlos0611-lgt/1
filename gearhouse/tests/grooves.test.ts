import { describe, it, expect } from 'vitest';
import { Build, type V } from '../render/car/mesh';
import { lineFrames, triDist2 } from '../render/live/grooves';
import { lineQuads } from '../render/live/gpu';
import { innerLines, setInnerLines } from '../render/live/style';
import { asSettings, DEFAULTS } from '../ui/shell/settings';

/** a 1 m cube, paint, wound outward */
function cube() { const b = new Build().name('body').mat('#cc2222', 0.5, 'paint'); const p = (x: number, y: number, z: number): V => [x * 1000, y * 1000, z * 1000];
  b.quad(p(0, 0, 0), p(0, 1, 0), p(1, 1, 0), p(1, 0, 0)).quad(p(0, 0, 1), p(1, 0, 1), p(1, 1, 1), p(0, 1, 1)).quad(p(0, 0, 0), p(1, 0, 0), p(1, 0, 1), p(0, 0, 1))
    .quad(p(0, 1, 0), p(0, 1, 1), p(1, 1, 1), p(1, 1, 0)).quad(p(0, 0, 0), p(0, 0, 1), p(0, 1, 1), p(0, 1, 0)).quad(p(1, 0, 0), p(1, 1, 0), p(1, 1, 1), p(1, 0, 1)); return b.mesh(1000); }

describe('panel-line grooves (docs/systems/132 §2)', () => {
  it('measures a point against a triangle', () => {
    expect(triDist2([0.2, 0.2, 5], [0, 0, 0], [1, 0, 0], [0, 1, 0])).toBeCloseTo(25);
    expect(triDist2([2, 0, 0], [0, 0, 0], [1, 0, 0], [0, 1, 0])).toBeCloseTo(1); });
  it('finds the surface normal under a line and marks the panel kinds as grooves', () => {
    const M = cube(), [top, side, glass] = lineFrames(M, [{ kind: 'door', pts: [[300, 500, 1000], [700, 500, 1000]] }, { kind: 'bonnet', pts: [[500, 0, 300], [500, 0, 700]] }, { kind: 'glass', pts: [[300, 500, 1000], [700, 500, 1000]] }]);
    expect(top!.groove).toBe(true); expect(top!.nrm[0]![2]).toBeCloseTo(1); expect(side!.nrm[1]![1]).toBeCloseTo(-1); expect(glass!.groove).toBe(false); });
  it('puts a door line on the bone of the panel it lies on', () => {
    const M = cube(), PB = new Uint8Array(M.n); for (let t = 0; t < M.n; t++) if (M.pos[t * 9 + 2]! > 999 && M.pos[t * 9 + 5]! > 999 && M.pos[t * 9 + 8]! > 999) PB[t] = 2;   /* the top is a lid */
    const [a, b] = lineFrames(M, [{ kind: 'boot', pts: [[300, 500, 1000], [700, 500, 1000]] }, { kind: 'door', pts: [[500, 0, 300], [500, 0, 700]] }], { panelBone: PB });
    expect(a!.bone).toBe(2); expect(b!.bone).toBe(0); });
  it('carries the normal and the groove flag on every ribbon corner', () => {
    const q = lineQuads([{ pts: [[0, 0, 0], [100, 0, 0]], nrm: [[0, 1, 0], [0, 1, 0]], groove: true }]); expect(q.N.length).toBe(24); expect(Array.from(q.N.slice(0, 4))).toEqual([0, 1, 0, 1]); });
  it('draws the panel lines as tone only by default; ink on request (안쪽선 스타일)', () => {
    expect(innerLines.mode).toBe('tone'); expect(DEFAULTS.graphics.innerLines).toBe('tone');
    expect(asSettings({ graphics: { innerLines: 'ink' } }).graphics.innerLines).toBe('ink'); expect(asSettings({ graphics: { innerLines: 'x' } }).graphics.innerLines).toBe('tone');
    expect(setInnerLines('ink')).toBe('ink'); expect(setInnerLines('junk')).toBe('tone'); });
});
