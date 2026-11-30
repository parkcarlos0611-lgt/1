// The garage's room (docs/systems/145 §4-5 (2)): the 3D set the garage screen stands one car in, full screen. A small
// workshop built for the picture only, in the drift look's flat colours (outlined by the renderer like everything
// else): a concrete floor with a painted bay, a back wall of grey cladding over a dark dado between steel columns, a
// roller shutter in the side wall, a tyre rack high on the wall, a workbench under a pegboard of tools, a shelf of oil
// and paint cans, a crate, a floor jack, jack stands and a stool. The camera looks from the car's front three quarters
// (+x, +y) toward the room's corner (-x, -y), so only those two walls are built; no ceiling (it would shade the
// room from the renderer's one sun, and the camera's low tilt never sees it). World axes
// as the drive's: the car's nose toward +x, z up (m). Light: about 3,400 triangles in one mesh, a floor of 40.
import type { GroundData } from '../../render/live/ground';
import type { LiveProp, LiveRenderer } from '../../render/live/renderer';
import { Build, type Mesh, type V } from '../../render/car/mesh';

const hex = (h: string) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
/** the room's walls (m): the back wall's face at y = BACK, the side wall's at x = SIDE, the ceiling's height */
export const ROOM = { BACK: -4.6, SIDE: -7.2, H: 4.3, X1: 9 };

/** the floor: concrete to the walls and past them, a lighter bay under the car, its painted edge lines, a drain */
export function garageFloor(): GroundData {
  const P: number[] = [], C: number[] = [];
  const rect = (x0: number, x1: number, y0: number, y1: number, z: number, col: number[]) => { P.push(x0, y0, z, x1, y0, z, x1, y1, z, x0, y0, z, x1, y1, z, x0, y1, z); for (let k = 0; k < 6; k++) C.push(...col); };
  rect(-60, 60, -60, 60, -0.03, hex('#6f6c66'));
  rect(-3.4, 3.4, -2.3, 2.3, -0.02, hex('#7b7870'));   // the bay
  for (const y of [-2.3, 2.22]) rect(-3.4, 3.4, y, y + 0.08, -0.015, hex('#d9cfae'));   // its edge lines
  rect(-3.4, -3.32, -2.3, 2.3, -0.015, hex('#d9cfae'));
  rect(4.2, 4.5, -1.6, 1.6, -0.015, hex('#4a4843'));   // the drain across the floor
  // the floor's seams: a grid of slabs, 3 m
  for (let x = -9; x <= 12; x += 3) rect(x - 0.015, x + 0.015, ROOM.BACK, 12, -0.018, hex('#64615b'));
  for (let y = -3; y <= 12; y += 3) rect(ROOM.SIDE, 12, y - 0.015, y + 0.015, -0.018, hex('#64615b'));
  const n = P.length / 3; return { pos: new Float32Array(P), col: new Uint8Array(C), flag: new Float32Array(n), n, trk: new Float32Array(n * 3) }; }

/** the room in one mesh (mm), laid out in world metres: a prop mesh runs from its front at 0 back along x (render/live/gpu.ts
 *  placeMesh: world x = len/2 - X), so each world x is turned into the mesh's */
const LEN = 2 * ROOM.X1 * 1000, OX = LEN / 2;
const mm = (x: number) => x * 1000;
export function garageRoom(): Mesh {
  const b = new Build();
  /** a box by world metres (x0..x1, y0..y1, z0..z1) */
  const box = (x0: number, x1: number, y0: number, y1: number, z0: number, z1: number) => b.box(OX - mm(x1), OX - mm(x0), mm(y0), mm(y1), mm(z0), mm(z1));
  const at = (x: number, y: number, z: number): V => [OX - mm(x), mm(y), mm(z)];
  const bs = ROOM.BACK, sd = ROOM.SIDE;
  // ---- the back wall: the dark dado, the grey cladding with its ribs, the steel columns, a beam on top ----
  b.mat('#4f5356', 0.2, 'paint'); box(sd, ROOM.X1, bs - 0.2, bs, 0, 1.1);
  b.mat('#a3a5a0', 0.25, 'paint'); box(sd, ROOM.X1, bs - 0.2, bs - 0.02, 1.1, ROOM.H);
  b.mat('#8c8e89', 0.25, 'paint'); for (let x = sd + 0.3; x < ROOM.X1; x += 0.42) box(x, x + 0.07, bs - 0.02, bs + 0.03, 1.12, ROOM.H);
  b.mat('#373b3f', 0.35, 'paint'); for (const x of [-2.65, 2.0, 6.8]) box(x - 0.16, x + 0.16, bs, bs + 0.24, 0, ROOM.H);
  box(sd, ROOM.X1, bs, bs + 0.3, ROOM.H - 0.35, ROOM.H - 0.05);
  // ---- the side wall: the same cladding, a roller shutter in it ----
  b.mat('#4f5356', 0.2, 'paint'); box(sd - 0.2, sd, bs, 9, 0, 1.1);
  b.mat('#8b8d88', 0.25, 'paint'); box(sd - 0.2, sd - 0.02, bs, 9, 1.1, ROOM.H);
  const sh0 = -2.2, sh1 = 2.6;   // the shutter's opening (y, m)
  b.mat('#3a3e42', 0.35, 'paint'); box(sd, sd + 0.16, sh0 - 0.18, sh0, 0, 3.2); box(sd, sd + 0.16, sh1, sh1 + 0.18, 0, 3.2); box(sd, sd + 0.3, sh0 - 0.18, sh1 + 0.18, 3.2, 3.6);
  b.mat('#a8a397', 0.3, 'paint'); box(sd - 0.02, sd + 0.05, sh0, sh1, 0, 3.2);
  b.mat('#85817a', 0.3, 'paint'); for (let z = 0.18; z < 3.2; z += 0.2) box(sd + 0.05, sd + 0.075, sh0, sh1, z, z + 0.04);
  b.mat('#373b3f', 0.35, 'paint'); box(sd, sd + 0.24, 6.4, 6.72, 0, ROOM.H);
  b.mat('#767873', 0.25, 'paint'); for (let y = bs + 0.3; y < 9; y += 0.42) if (y < sh0 - 0.25 || y > sh1 + 0.2) box(sd - 0.02, sd + 0.03, y, y + 0.07, 1.12, ROOM.H);
  // ---- the tyre rack, high on the back wall: a steel frame, eight tyres standing in a row ----
  const r0 = -6.6, r1 = -2.9, rz = 1.95;
  b.mat('#2f3236', 0.35, 'paint'); box(r0, r1, bs, bs + 0.55, rz - 0.05, rz); box(r0, r0 + 0.05, bs, bs + 0.55, rz - 0.4, rz + 0.7); box(r1 - 0.05, r1, bs, bs + 0.55, rz - 0.4, rz + 0.7);
  for (let k = 0; k < 8; k++) { const x = r0 + 0.32 + k * 0.5, y = bs + 0.3, z = rz + 0.33, N = 12;
    const ringAt = (r: number, xx: number): V[] => Array.from({ length: N }, (_, i) => at(xx, y + Math.cos(i / N * Math.PI * 2) * r, z + Math.sin(i / N * Math.PI * 2) * r));
    b.mat('#1d1e20', 0.1, 'tyre').loft([ringAt(0.2, x - 0.11), ringAt(0.32, x - 0.11), ringAt(0.32, x + 0.11), ringAt(0.2, x + 0.11)], false);
    b.mat('#141516', 0.05, 'tyre').loft([ringAt(0.2, x + 0.11), ringAt(0.2, x - 0.11)], false); }
  // ---- the workbench under its pegboard ----
  const w0 = -2.4, w1 = 1.4;
  b.mat('#a8743e', 0.2, 'wood'); box(w0, w1, bs, bs + 0.75, 0.86, 0.92);
  b.mat('#8a5a2c', 0.2, 'wood'); box(w0, w1, bs + 0.02, bs + 0.7, 0.22, 0.26);
  b.mat('#2f3236', 0.35, 'paint'); for (const x of [w0 + 0.05, w1 - 0.1]) for (const y of [bs + 0.04, bs + 0.66]) box(x, x + 0.05, y, y + 0.05, 0, 0.86);
  b.mat('#c79a5b', 0.15, 'wood'); box(w0, w1, bs, bs + 0.03, 1.15, 2.25);
  b.mat('#c9cdd1', 0.5, 'paint'); for (let k = 0; k < 7; k++) { const x = w0 + 2.15 + k * 0.17; box(x, x + 0.035, bs + 0.03, bs + 0.05, 1.45 - k * 0.025, 1.95); }   // spanners
  b.mat('#b9342a', 0.3, 'paint'); box(w0 + 0.35, w0 + 0.4, bs + 0.03, bs + 0.06, 1.35, 1.9); box(w0 + 0.22, w0 + 0.55, bs + 0.03, bs + 0.07, 1.86, 1.98);   // a hammer
  box(w0 + 0.8, w0 + 0.83, bs + 0.03, bs + 0.06, 1.5, 1.8); box(w0 + 0.95, w0 + 0.98, bs + 0.03, bs + 0.06, 1.5, 1.8); box(w0 + 1.1, w0 + 1.13, bs + 0.03, bs + 0.06, 1.5, 1.8);   // screwdrivers
  b.mat('#2f3236', 0.4, 'paint'); box(w0 + 1.4, w0 + 1.46, bs + 0.03, bs + 0.06, 1.3, 2.0);   // a long bar
  // the cans on the bench and on a shelf over it
  b.mat('#2f3236', 0.35, 'paint'); box(w0 + 0.2, w0 + 5.5, bs, bs + 0.32, 2.42, 2.46);
  const CANS = ['#d23a30', '#2c64b8', '#f0c23a', '#f3eee4', '#2f8d4e', '#d23a30', '#f3eee4', '#2c64b8', '#f0c23a', '#f3eee4', '#d23a30', '#e98a2a'];
  for (let k = 0; k < 16; k++) { const x = w0 + 0.3 + k * 0.32, c = CANS[k % CANS.length]!, tall = k % 3 === 0 ? 0.34 : 0.24; b.mat(c, 0.35, 'paint'); box(x, x + 0.18, bs + 0.08, bs + 0.24, 2.46, 2.46 + tall); }
  for (let k = 0; k < 3; k++) { b.mat(CANS[k + 1]!, 0.35, 'paint'); box(w0 + 0.2 + k * 0.2, w0 + 0.34 + k * 0.2, bs + 0.3, bs + 0.44, 0.92, 1.14); }
  // ---- a crate, a floor jack, two jack stands, a stool ----
  b.mat('#b8824a', 0.15, 'wood'); box(2.3, 3.8, bs + 0.4, bs + 1.3, 0, 0.72);
  b.mat('#94632f', 0.15, 'wood'); box(2.28, 3.82, bs + 0.38, bs + 1.32, 0.08, 0.16); box(2.28, 3.82, bs + 0.38, bs + 1.32, 0.56, 0.64);
  b.mat('#c3332a', 0.35, 'paint'); box(-5.5, -4.4, bs + 1.0, bs + 1.36, 0.06, 0.22); b.bar(at(-4.45, bs + 1.18, 0.2), at(-3.6, bs + 1.18, 1.05), 40);
  b.mat('#26282b', 0.1, 'tyre'); for (const x of [-5.4, -4.5]) box(x - 0.06, x + 0.06, bs + 0.96, bs + 1.4, 0, 0.1);
  for (const [x, y] of [[-3.3, bs + 1.0], [-2.8, bs + 1.45]] as [number, number][]) { b.mat('#c3332a', 0.35, 'paint');
    b.loft([[at(x - 0.18, y - 0.18, 0), at(x + 0.18, y - 0.18, 0), at(x + 0.18, y + 0.18, 0), at(x - 0.18, y + 0.18, 0)], [at(x - 0.05, y - 0.05, 0.42), at(x + 0.05, y - 0.05, 0.42), at(x + 0.05, y + 0.05, 0.42), at(x - 0.05, y + 0.05, 0.42)]]);
    b.mat('#9a9c98', 0.5, 'paint'); box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.42, 0.62); }
  b.mat('#2f3236', 0.4, 'paint'); b.bar(at(3.9, bs + 1.6, 0), at(3.9, bs + 1.6, 0.62), 40); box(3.7, 4.1, bs + 1.4, bs + 1.8, 0, 0.03);
  b.mat('#1d1e20', 0.2, 'leather'); { const N = 12, ringZ = (z: number): V[] => Array.from({ length: N }, (_, i) => at(3.9 + Math.cos(i / N * Math.PI * 2) * 0.19, bs + 1.6 + Math.sin(i / N * Math.PI * 2) * 0.19, z)); b.loft([ringZ(0.62), ringZ(0.7)]); }
  // a tyre stack in the corner by the shutter
  for (let k = 0; k < 3; k++) { const N = 14, ringZ = (r: number, z: number): V[] => Array.from({ length: N }, (_, i) => at(sd + 0.75 + Math.cos(i / N * Math.PI * 2) * r, bs + 1.0 + Math.sin(i / N * Math.PI * 2) * r, z));
    b.mat('#1d1e20', 0.1, 'tyre').loft([ringZ(0.2, k * 0.22), ringZ(0.33, k * 0.22), ringZ(0.33, k * 0.22 + 0.21), ringZ(0.2, k * 0.22 + 0.21)], false); }
  return b.mesh(LEN); }

/** the room as the renderer's one prop (made once a renderer) */
export function garageProps(L: LiveRenderer): LiveProp[] { return [{ g: L.prop('garage:room', garageRoom), x: 0, y: 0, z: 0, h: 0 }]; }
