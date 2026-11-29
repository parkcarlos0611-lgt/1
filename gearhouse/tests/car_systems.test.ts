// The car-wide systems of docs/systems/127: a part taken off leaves no mark (the empty socket shades as the panel round
// it), and the systems added after it (chrome, wheel size, lamps, dash glow, hinges, mirrors and logo slots).
import { describe, expect, it } from 'vitest';
import { p959Model, buildShell, shellSkin } from '../render/car/p959';
import { KINDS, CHROME } from '../render/car/mesh';
import { stockParts } from '../render/car/attach/stock';
import { readFileSync } from 'node:fs';
import { wheelDims, sidewall } from '../render/car/wheelsize';
import { MODEL_BODIES } from '../render/car/bodies';
import { DESIGN_P959, DESIGN_BNR33 } from '../core/design';
import { tyreR } from '../race/designparts';
import { interiorMesh, INTERIORS } from '../render/car/interior';
import { asSettings } from '../ui/shell/settings';
import { hingeRig, panelState, poseHinges, stepPanels, togglePanel, panelBones } from '../render/car/hinge';
import { autoHinges } from '../render/car/panels';
import { fitLogos } from '../core/logos';
import { normalise } from '../core/design';
import { logoSlots } from '../render/car/bodies';
import { stockAims } from '../render/car/attach/stock';
import { FREE_IDS } from '../core/placed';
import { lampState, lampSwitch, stepLamps, lampsLit, lampSlotsOf, BLINK_HZ } from '../render/car/lamps';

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

describe('127 §3: the wheel size builds the wheel', () => {
  // the front left tyre's outer radius and inner (bead) radius about its hub, from the drawn mesh
  const radii = (M: { n: number; pos: Float32Array; part: Int16Array; names?: string[] }, hub: number[]) => { let R = 0, r = 1e9;
    for (let t = 0; t < M.n; t++) { if (M.names![M.part[t]!] !== 'tyreF') continue; for (let k = 0; k < 3; k++) { const q = t * 9 + k * 3; if (M.pos[q + 1]! < 0) continue; const d = Math.hypot(M.pos[q]! - hub[0]!, M.pos[q + 2]! - hub[2]!); R = Math.max(R, d); r = Math.min(r, d); } } return { R, r }; };
  it('the stock size draws as before; a bigger rim a bigger wheel with a lower sidewall, and the physics take the same radius', () => {
    const st = { tyreR: 330, rimR: 222, width: 235, rim: 17 as const };
    expect(wheelDims(st, 235, 17)).toEqual({ tyreR: 330, rimR: 222, width: 235 });
    const a = wheelDims(st, 235, 16), b = wheelDims(st, 235, 18);
    expect(b.tyreR - a.tyreR).toBeCloseTo((tyreR(235, 18) - tyreR(235, 16)) * 1000, 1); expect(sidewall(b).h).toBeLessThan(sidewall(a).h);
    for (const D of [DESIGN_P959, DESIGN_BNR33]) { const body = MODEL_BODIES[D.body.base as 'p959' | 'bnr33'], w0 = body.wheels(D).f, hub = [w0.x, 0, 0];
      const zOf = (M: { n: number; pos: Float32Array; part: Int16Array; names?: string[] }) => { let lo = 1e9, hi = -1e9; for (let t = 0; t < M.n; t++) if (M.names![M.part[t]!] === 'tyreF') for (let k = 0; k < 3; k++) { const z = M.pos[t * 9 + k * 3 + 2]!; lo = Math.min(lo, z); hi = Math.max(hi, z); } return (lo + hi) / 2; };
      const d18 = { ...D, kit: { ...D.kit, rim: 18 as const } }, M17 = body.mesh(D, { bare: true }), M18 = body.mesh(d18, { bare: true }); hub[2] = zOf(M17);
      const r17 = radii(M17, hub), r18 = radii(M18, hub), w18 = body.wheels(d18).f;
      expect(r18.r - r17.r).toBeCloseTo(12.7, 0); expect(r18.R - r17.R).toBeCloseTo(w18.r - w0.r, 0); expect(w18.r).toBeGreaterThan(w0.r); expect(w18.rim).toBeGreaterThan(w0.rim!); } });
});

describe('127 §4: lamps', () => {
  it('the high beam needs the dipped; the signal blinks 85 a minute and cancels when the wheel comes back; the hazard blinks both', () => {
    const st = lampState(); lampSwitch(st, 'high'); expect(st.high).toBe(false);
    lampSwitch(st, 'lamps'); lampSwitch(st, 'high'); expect(lampsLit(st)).toMatchObject({ low: 1, high: 1 }); lampSwitch(st, 'lamps'); expect(st.high).toBe(false);
    lampSwitch(st, 'left'); const seen: boolean[] = []; for (let i = 0; i < 120; i++) { stepLamps(st, 1 / 60, 0); seen.push(lampsLit(st).left); expect(lampsLit(st).right).toBe(false); }
    const flips = seen.filter((v, i) => i && v !== seen[i - 1]).length; expect(flips).toBeGreaterThanOrEqual(Math.floor(2 * BLINK_HZ * 2) - 1);
    stepLamps(st, 0.1, 2.0); expect(st.turn).toBe(1); stepLamps(st, 0.1, 0.1); expect(st.turn).toBe(0);   // into the turn and back: cancelled
    lampSwitch(st, 'right'); stepLamps(st, 0.1, 2.0); stepLamps(st, 0.1, 0); expect(st.turn).toBe(-1);   // turned the other way: kept
    lampSwitch(st, 'hazard'); st.t = 0; expect(lampsLit(st)).toMatchObject({ left: true, right: true }); });
  it("the 599's lamp slots are found from its lenses: the head lamps, the amber front and rear signals, the tail lamps", () => {
    const roles = new Set(lampSlotsOf(p959Model({}).mesh).map(s => `${s.role}${s.side}`));
    for (const r of ['low1', 'low-1', 'turnF1', 'turnF-1', 'turnR1', 'turnR-1', 'tail1']) expect(roles).toContain(r); });
});

describe("127 §5: the instruments' night glow", () => {
  it("the dials, needles and tell-tales are glow parts; the rig carries the car's colour (warm white unless the car says); the setting is on by default", () => {
    const M = interiorMesh(INTERIORS.stock), G = KINDS.indexOf('glow'), lit = new Set<string>();
    for (let t = 0; t < M.n; t++) if (M.kind[t] === G) lit.add(M.names![M.part[t]!]!.replace(/\d+$|_.*$/, ''));
    for (const n of ['gaugeFace', 'gaugeNeedle', 'gaugeLamps']) expect(lit).toContain(n);
    expect(M.dials?.glow).toBe('#ffe2b0');
    expect(interiorMesh({ ...INTERIORS.stock, gauges: { redline: 6000, topKmh: 200, glow: '#5dff8a' } }).dials?.glow).toBe('#5dff8a');
    expect(asSettings({}).graphics.dashGlow).toBe(true); expect(asSettings({ graphics: { dashGlow: false } }).graphics.dashGlow).toBe(false);
    const fs = readFileSync(new URL('../render/live/renderer.ts', import.meta.url), 'utf8'); expect(KINDS.indexOf('glow')).toBe(21); expect(fs).toContain('if (kind == 21) col = dashGlow('); });
});

describe('127 §6: doors, bonnet and boot on hinges', () => {
  it("the 599's doors and front lid on hinges with shut faces and brackets; a door swings out about its front edge; a body without the parts has none", () => {
    const M = MODEL_BODIES.p959.mesh(DESIGN_P959), H = M.hinges!; expect(H.map(h => h.id)).toEqual(['doorL', 'doorR', 'bonnet']);
    const names = new Set(M.names); for (const n of ['doorLShut', 'doorLInner', 'bonnetShut', 'bonnetBay', 'hingeBracket']) expect(names).toContain(n);
    const bone = panelBones(M, H); let doorL = 0, cards = 0; for (let t = 0; t < M.n; t++) { if (bone[t] === 1) { doorL++; if (/^doorCardL/.test(M.names![M.part[t]!]!)) cards++; } } expect(doorL).toBeGreaterThan(300); expect(cards).toBeGreaterThan(0);
    const rig = hingeRig(H), st = panelState(rig); togglePanel(st, rig, 'door'); for (let i = 0; i < 200; i++) stepPanels(st, rig, 1 / 60); expect([...st.v]).toEqual([1, 1, 0]);
    const B = poseHinges(rig, st.v), a = H[0]!.axis[0], p = [a[0] + 900, a[1], 600];   // a point on the left door's rear edge
    const q = [0, 1, 2].map(i => B[12 + i * 4]! * p[0]! + B[12 + i * 4 + 1]! * p[1]! + B[12 + i * 4 + 2]! * p[2]! + B[12 + i * 4 + 3]!);
    expect(q[1]! - a[1]).toBeCloseTo(900 * Math.sin(65 * Math.PI / 180), 0); expect(q[2]).toBeCloseTo(600, 3);
    // the bonnet rises at its front (bone 3: its rear-edge hinge)
    togglePanel(st, rig, 'bonnet', 1); for (let i = 0; i < 200; i++) stepPanels(st, rig, 1 / 60); const C = poseHinges(rig, st.v), b0 = H[2]!.axis[0], f = [b0[0] - 600, 0, b0[2]];
    expect(C[36 + 8]! * f[0]! + C[36 + 9]! * f[1]! + C[36 + 10]! * f[2]! + C[36 + 11]!).toBeGreaterThan(b0[2] + 400);
    expect(autoHinges(p959Model({}).mesh, { door: ['noSuchPart'] })).toEqual([]); });
});

describe('127 §7: mirrors and logo slots', () => {
  it('the mirror is a standard part with a stock place on each lump; every car has its logo slots, empty until art is given', () => {
    expect(FREE_IDS).toContain('mirror'); for (const b of ['p959', 'bnr33'] as const) expect(stockAims(b).some(a => a.id === 'mirror' && (a.depth ?? 0) > 0)).toBe(true);
    for (const D of [DESIGN_P959, DESIGN_BNR33]) { const L = logoSlots(D); expect(L.map(s => s.id).sort()).toEqual(['front', 'rear', 'steering', 'wheel', 'wheel', 'wheel', 'wheel']);
      expect(L.find(s => s.id === 'front')!.at[0]).toBeLessThan(400); expect(L.find(s => s.id === 'rear')!.at[0]).toBeGreaterThan(3800); expect(D.body.logos).toBeUndefined(); }
    expect(fitLogos({ front: 'user/crest-1.png', rear: 'bad id with spaces', nose: 'x' })).toEqual({ front: 'user/crest-1.png' });
    expect(normalise({ ...DESIGN_P959, body: { ...DESIGN_P959.body, logos: { wheel: 'cap.png', foo: 1 } as never } }).body.logos).toEqual({ wheel: 'cap.png' }); });
});
