// The large saloon's inner body (docs/systems/119 §5-2, K1): what is seen when a panel is open or a bumper is off, so
// that no opening looks into the void. Each is made from the shell's own faces: the faces of a panel set back from the
// skin (a floor) and a band from the panel's own edge down to it (the walls), so it fits the lump at any dimensions.
//   the engine bay   the bonnet's opening: inner wings down to a dark floor
//   the boot         the boot lid's opening: carpeted walls and floor
//   the doors        a painted shut face round each opening (the body's), a trim card on the door's inner side
//   the cabin        a dark tub under the belt, until an interior set fills it (K2)
//   behind a bumper  the body's inner panel in dark primer, the bumper's beam, the radiator's core (front), the silencer (rear)
import type { Build, V } from '../mesh';
import type { Shell959 } from '../p959/shell';
import type { Tag } from '../p959/cage';
import { ekey, faceNormal } from '../p959/subdiv';
import type { Frame } from '../frame';

const add = (a: V, b: V, k = 1): V => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], unit = (a: V): V => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
interface Set2 { /** set back by this vector, or (a number) this far against the skin's own normal */ back: V | number; floor?: { name: string; colour: string; /** seen from inside (a door's card) */ inside?: boolean }; wall?: { name: string; colour: string; kind?: 'paint' | 'plain' }; /** leave a wall's piece out (its edge's two ends): something else closes the opening there */ skipWall?: (a: V, c: V) => boolean }
/** the faces `pick` takes, set back: the floor and the walls */
export function setBack(b: Build, S: Shell959, pick: (t: Tag) => boolean, o: Set2): number { const fs: number[] = []; S.F.forEach((_, k) => { if (k < S.nSub && pick(S.tag[k]!)) fs.push(k); }); if (!fs.length) return 0;
  const use = new Map<string, number>(), vn = new Map<number, V>();
  for (const k of fs) { const f = S.F[k]!, n = unit(faceNormal(S.P, f)); f.forEach((v, q) => { const key = ekey(v, f[(q + 1) % f.length]!); use.set(key, (use.get(key) ?? 0) + 1); vn.set(v, add(vn.get(v) ?? [0, 0, 0], n)); }); }
  const off = (v: number): V => typeof o.back === 'number' ? add(S.P[v]!, unit(vn.get(v)!), -o.back) : add(S.P[v]!, o.back); let n = 0;
  if (o.floor) { b.name(o.floor.name).mat(o.floor.colour, 0.1, 'plain'); for (const k of fs) { const q = S.F[k]!.map(off); if (o.floor.inside) q.reverse(); if (q.length === 4) { b.quad(q[0]!, q[1]!, q[2]!, q[3]!); n += 2; } else { b.tri(q[0]!, q[1]!, q[2]!); n++; } } }
  if (o.wall) { b.name(o.wall.name).mat(o.wall.colour, o.wall.kind === 'paint' ? 0.6 : 0.1, o.wall.kind ?? 'plain');
    for (const k of fs) { const f = S.F[k]!; f.forEach((v, q) => { const u = f[(q + 1) % f.length]!; if (use.get(ekey(v, u)) !== 1 || o.skipWall?.(S.P[v]!, S.P[u]!)) return; b.quad(S.P[v]!, S.P[u]!, off(u), off(v)); b.quad(S.P[u]!, S.P[v]!, off(v), off(u)); n += 4; }); } }
  return n; }

/** the darker shade of the paint the inner panels wear */
export const innerPaint = (hex: string): string => '#' + [1, 3, 5].map(i => Math.round(parseInt(hex.slice(i, i + 2), 16) * 0.72).toString(16).padStart(2, '0')).join('');
export interface InnerOpts { paint: string; /** the bumpers that are off */ noBumperF?: boolean; noBumperR?: boolean; /** an interior set fills the cabin: no tub */ interior?: boolean; /** the grille's opening is sunk into the nose: the bay's front wall stands behind it */ grille?: boolean }
export function innerBody(b: Build, S: Shell959, f: Frame, o: InnerOpts): number { const ip = innerPaint(o.paint), at = f.at; let n = 0;
  const gx = f.x(250), gy = 446 * f.kY, front = (a: V, c: V) => !!o.grille && a[0] < gx && c[0] < gx && Math.abs(a[1]) < gy + 1 && Math.abs(c[1]) < gy + 1;
  n += setBack(b, S, t => t.panel === 'bonnet', { back: [0, 0, -240], floor: { name: 'engineBay', colour: '#232528' }, wall: { name: 'engineBayWall', colour: ip, kind: 'paint' }, skipWall: front });
  // behind a sunk grille the bay's front wall stands back of the grille's floor (the slam panel's ledge from the bonnet's edge to it)
  if (o.grille) { const P = (x: number, y: number, z: number): V => { const q = at([x, 0, z]); return [q[0], y * f.kY, q[2]]; }, two = (a: V, c: V, d: V, e: V) => { b.quad(a, c, d, e); b.quad(e, d, c, a); n += 4; };
    b.name('engineBayWall').mat(ip, 0.6, 'paint'); two(P(228, -446, 550), P(228, 446, 550), P(228, 446, 792), P(228, -446, 792));
    for (const s of [1, -1]) { two(P(150, 0, 794), P(172, s * 446, 791), P(228, s * 446, 792), P(228, 0, 792)); two(P(172, s * 446, 791), P(228, s * 446, 792), P(228, s * 446, 550), P(172, s * 446, 550)); } }
  n += setBack(b, S, t => t.panel === 'bootLid', { back: [-190, 0, -330], floor: { name: 'bootFloor', colour: '#2b2c2e' }, wall: { name: 'bootWall', colour: '#333437' } });
  for (const d of ['doorF', 'doorR']) for (const right of [false, true]) { const pick = (t: Tag) => !!t.right === right && (t.panel === d || t.panel === d + 'Glass');
    n += setBack(b, S, pick, { back: 42, wall: { name: 'doorShut', colour: ip, kind: 'paint' } }); n += setBack(b, S, t => !!t.right === right && t.panel === d, { back: 40, floor: { name: d + 'Card', colour: '#3a3b3e', inside: true } }); }
  if (!o.interior) { const x0 = 1330, x1 = 3620, y = 792 * f.kY, z0 = 262, z1 = 992, P = (x: number, s: number, z: number): V => { const q = at([x, 0, z]); return [q[0], s * y, q[2]]; };
    b.name('cabinTub').mat('#1f2022', 0.05, 'plain'); b.quad(P(x0, -1, z0), P(x0, 1, z0), P(x1, 1, z0), P(x1, -1, z0)); n += 2;
    for (const s of [1, -1]) { const q = [P(x0, s, z0), P(x1, s, z0), P(x1, s, z1), P(x0, s, z1)]; if (s > 0) q.reverse(); b.quad(q[0]!, q[1]!, q[2]!, q[3]!); n += 2; }
    b.quad(P(x0, 1, z0), P(x0, -1, z0), P(x0, -1, z1), P(x0, 1, z1)); b.quad(P(x1, -1, z0), P(x1, 1, z0), P(x1, 1, z1), P(x1, -1, z1)); b.quad(P(x1, -1, z1), P(x1, 1, z1), P(4240, 1, z1 + 90), P(4240, -1, z1 + 90)); n += 6; }
  if (o.noBumperF) { n += setBack(b, S, t => t.region === 'bumperF', { back: 70, floor: { name: 'bumperFInner', colour: '#202225' }, wall: { name: 'bumperFInner', colour: '#202225' } });
    const p = (x: number, y: number, z: number) => at([x, y, z]); b.name('bumperBeam').mat('#55595f', 0.4, 'metal'); { const a = p(92, -610, 430), c = p(140, 610, 520); b.box(a[0], c[0], a[1], c[1], a[2], c[2]); for (const s of [1, -1]) { const u = p(140, s * 420 - 30, 440), v = p(330, s * 420 + 30, 510); b.box(u[0], v[0], u[1], v[1], u[2], v[2]); } }
    b.name('radiatorCore').mat('#17181a', 0.1, 'grille'); { const a = p(168, -340, 255), c = p(190, 340, 575); b.box(a[0], c[0], a[1], c[1], a[2], c[2]); }
    b.name('towHook').mat('#b3261e', 0.3, 'plain'); b.bar(p(60, -300, 300), p(150, -300, 300), 22); n += 12 * 5; }
  if (o.noBumperR) { n += setBack(b, S, t => t.region === 'bumperR', { back: 70, floor: { name: 'bumperRInner', colour: '#202225' }, wall: { name: 'bumperRInner', colour: '#202225' } });
    const p = (x: number, y: number, z: number) => at([x, y, z]); b.name('bumperBeam').mat('#55595f', 0.4, 'metal'); { const a = p(4690, -560, 470), c = p(4738, 560, 560); b.box(a[0], c[0], a[1], c[1], a[2], c[2]); }
    b.name('silencer').mat('#7c8087', 0.5, 'metal'); for (const s of [1, -1]) b.lathe('x', p(4330, s * 470, 340), [[0, 0.5], [0, 95], [330, 95], [330, 0.5]], 10, false); n += 12 + 60; }
  return n; }
