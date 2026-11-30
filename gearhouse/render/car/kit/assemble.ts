// The assembler: an assembly spec (data, render/car/cars/<id>.kit.ts) in, a Mesh out. It makes the line system from
// the sheet (with any tweak), lays the standard section along it (skin.ts), then calls each panel and part function
// the spec names, in order, telling the emitter what each triangle is for (so the seam check can find the shell).
// Last, the tweak's warp (lines.ts makeWarp: the roof, the overhangs, the ride, the cabin, the rake) moves the body's
// points, the wheels, the engine and the cabin's inside whole.
import type { Mesh } from '../mesh';
import { Emit, ROLES, type Role } from './emit';
import { makeLines, makeWarp, type BodyWarp, type Lines, type Tweak } from './lines';
import { makeSkin, type Skin } from './skin';
import type { Ctx } from './ctx';
import type { CarKit } from './spec';
import type { V } from './geom';
import { bonnet, bonnetTrim } from './panels/bonnet';
import { archVent, frontWing, flankPatch } from './panels/frontWing';
import { noseBumper, noseFittings, noseTrim } from './panels/noseBumper';
import { shelf } from './panels/shelf';
import { wing } from './parts/wing';
import { door, doorTrim } from './panels/door';
import { sill } from './panels/sill';
import { quarter, quarterTrim } from './panels/quarter';
import { deck, deckTrim } from './panels/deck';
import { tail } from './panels/tail';
import { canopy } from './panels/canopy';
import { underbody } from './panels/underbody';
import { sideIntake } from './panels/sideIntake';
import { popupLamp, popupTrim } from './panels/popupLamp';
import { cabin, engineBay } from './panels/cabin';
import { lampCluster } from './parts/lampCluster';
import { wheel } from './parts/wheel';
import { mirror } from './parts/mirror';
import { wiper } from './parts/wiper';
import { exhaust } from './parts/exhaust';
import { plate } from './parts/small';
import { FEATURES } from '../../../ui/features';
import { engine } from './parts/engine';
import { diffuser } from './parts/diffuser';
import { suspension } from './parts/suspension';
import { moveRig, type SuspRig } from '../suspension';

export interface AssembleOpts { /** the wheels turned (radians) */ spin?: number; /** the pop-up lamps raised 0..1 */ lamps?: number; /** an active rear wing raised 0..1 */ wing?: number; /** a change to the sheet's lines */ tweak?: Tweak }
export interface Assembled { mesh: Mesh; lines: Lines; skin: Skin;
  /** each triangle's role (an index into ROLES) and the panel or part function that made it */
  role: Uint8Array; panelOf: Int16Array; panels: string[] }

export function assemble(k: CarKit, o: AssembleOpts = {}): Assembled {
  const L = makeLines(k.lines, o.tweak), s = makeSkin(L, k), e = new Emit(), c = k.colours;
  const SN = k.top.rows.map(L.X), topRow = (a: number | string) => { if (a === '@front') return 0; const xv = L.X(a), q = SN.findIndex(v => Math.abs(v - xv) < 0.5); return q >= 0 ? k.top.capRows.length + q : s.iXJ + L.at(a); };
  const x: Ctx = { e, s, L, k, c, lamps: Math.max(0, Math.min(1, o.lamps ?? 0)), spin: o.spin ?? 0, wing: Math.max(0, Math.min(1, o.wing ?? 0)), topRow, P: (p: V): V => [L.mx(p[0]), L.my(p[1]), p[2]] };
  const run = (role: Role, name: string, f: () => void) => { e.role(role, name); f(); };
  // the body's shell, panel by panel
  run('shell', 'bonnet', () => bonnet(x)); run('shell', 'frontWing', () => frontWing(x)); run('shell', 'shelf', () => shelf(x));
  run('shell', 'door', () => door(x)); run('shell', 'sill', () => sill(x)); run('shell', 'quarter', () => quarter(x));
  run('shell', 'deck', () => deck(x)); run('shell', 'tail', () => tail(x)); run('shell', 'canopy', () => canopy(x));
  run('shell', 'noseBumper', () => noseBumper(x)); run('shell', 'underbody', () => underbody(x));
  run('shell', 'sideIntake', () => sideIntake(x)); run('shell', 'popupLamp', () => popupLamp(x));
  // what is laid on it: shut lines, lamps, small fittings
  run('part', 'trim', () => { bonnetTrim(x); noseTrim(x); noseFittings(x); popupTrim(x); doorTrim(x); deckTrim(x); quarterTrim(x); archVent(x); flankPatch(x, 'repeater', c.amber, 0.7, k.repeater); });
  run('part', 'lampCluster', () => lampCluster(x, k.tail.kind === 'roundLamps' ? 'round' : k.tail.kind === 'ducktail' ? 'sunk' : k.tail.kind === 'capsule' ? 'capsule' : 'band'));
  if (FEATURES.plates) run('part', 'plate', () => plate(x, k.plate));   // the plates' switch (ui/features.ts)
  run('part', 'exhaust', () => exhaust(x, k.exhaust));
  // inside
  run('inside', 'cabin', () => cabin(x)); run('inside', 'engineBay', () => engineBay(x)); run('inside', 'engine', () => engine(x, k.engine.spec, k.engine.at, k.engine.opts));
  // the fittings and the wheels
  run('part', 'mirror', () => mirror(x, k.mirror)); run('part', 'wiper', () => wiper(x, k.wiper)); run('part', 'wing', () => wing(x)); run('part', 'diffuser', () => diffuser(x));
  // the suspension (render/car/suspension): the chassis' part, moved with the engine by the warp; its rig goes with the mesh
  let rig: SuspRig | undefined; run('part', 'suspension', () => { rig = suspension(x, k.engine.opts.detail ?? 2)?.rig; });
  for (const sg of [1, -1] as const) { run('part', 'wheel', () => { wheel(x, L.wheels.f, sg, true, k.wheel); wheel(x, L.wheels.r, sg, false, k.wheel); }); }
  const mesh = e.b.mesh(L.length), r = e.roles(mesh.n), W = makeWarp(L, [k.canopy.roof.from, k.canopy.roof.to], o.tweak ?? {});
  if (!W.none) warp(mesh, r.role, r.panelOf, r.panel, W);
  // the lines drawn on the machinery's parts (the drift look's) go with the engine and the suspension
  if (!W.none && mesh.partLines) mesh.partLines = mesh.partLines.map(l => ({ ...l, pts: l.pts.map(p => [p[0] + W.engine[0], p[1] + W.engine[1], p[2] + W.engine[2]] as V) }));
  if (rig) { const N = mesh.names ?? [], eng = r.panel.indexOf('engine'), own = new Set<string>(), other = new Set<string>();   // the powertrain's own part names
    for (let t = 0; t < mesh.n; t++) (r.panelOf[t] === eng ? own : other).add(N[mesh.part[t]!] ?? ''); mesh.susp = { ...moveRig(rig, W.engine), chassis: [...own].filter(n => !other.has(n)) }; }
  return { mesh, lines: L, skin: s, role: r.role, panelOf: r.panelOf, panels: r.panel };
}

/** the warp laid on a built mesh: the wheels (and the axles' bars between them) and the engine moved whole, the cabin's
 *  inside with the cabin (then as the body), every other point through the body's warp */
function warp(M: Mesh, role: Uint8Array, panelOf: Int16Array, panels: string[], W: BodyWarp): void {
  const P = M.pos, part = ROLES.indexOf('part'), inside = ROLES.indexOf('inside');
  for (let t = 0; t < M.n; t++) { const pn = panels[panelOf[t]!], rl = role[t]!;
    const d = rl === part && (pn === 'wheel' || pn === 'underbody') ? W.wheel : (rl === inside && pn === 'engine') || pn === 'suspension' ? W.engine : null, f = rl === inside && pn === 'cabin' ? W.inside : W.body;
    for (let i = t * 9; i < t * 9 + 9; i += 3) { if (d) { P[i] = P[i]! + d[0]; P[i + 1] = P[i + 1]! + d[1]; P[i + 2] = P[i + 2]! + d[2]; continue; }
      const q = f([P[i]!, P[i + 1]!, P[i + 2]!]); P[i] = q[0]; P[i + 1] = q[1]; P[i + 2] = q[2]; } }
  M.length = W.length;
}
