// Lamp pictures (docs/decisions 2026-11-25, in the crest's manner: docs/systems/116 option C): a lamp's rim and lens are
// geometry, so its outline is crisp; what is seen through the lens (the housing, reflectors, projector rings, a tail
// lamp's rings) is a picture on the style's atlas, laid on the lens's face. Each picture is drawn by rule in its region
// of the atlas's 'lamps' cell (render/live/style.ts), twice: in detail for the near levels, and in a few flat colours
// for the far mip levels (a lamp a dozen pixels wide reads as plain shapes, not as grey noise). Any lamp can use it: a
// part's lens faces carry atlas coordinates from `lampUV` (Build.art), nothing else is needed.
import { ATLAS_CELLS } from '../live/style';

/** the sheet's own units (the cell is two atlas cells wide and one high) and each picture's region in it (x, y, w, h) */
export const LAMP_SHEET = [512, 256] as const;
export const LAMP_ART = {
  /** the N33's slanted head lamp (530 x 104 mm; x: its inner end by the grille .. the corner's point), as the real lamp is laid out: the main beam's square reflector, the dipped beam's projector in its square frame, the clear corner lamp */
  n33Head: [0, 0, 512, 96],
  /** a round tail lamp: a dark red outer ring of fine grooves, a groove, the brighter lens in its middle */
  tailRings: [0, 96, 128, 128],
  /** a round amber lamp (a bumper's): fluted amber glass over a bulb */
  fogAmber: [128, 96, 64, 64],
  /** the large saloon's head lamp (docs/reference/kremlin; x: its inner point by the grille .. its tip on the wing): the amber
   *  turn lamp in the inner point, the projector, the big reflector, the clear ribbed end round the corner */
  s180Head: [192, 96, 192, 96],
  /** a clear rectangular fog lamp (a bumper's): ribbed glass over a reflector */
  fogClear: [384, 96, 64, 32],
  /** the large saloon's tail lamp (x: its inner end on the boot lid .. its end on the wing): red with fine ribs, the lid's cut,
   *  a clear strip along its foot; and the smoked one (dark red, the same strip) */
  s180Tail: [192, 192, 160, 64], s180TailSmoke: [352, 192, 160, 64],
} as const satisfies Record<string, readonly [number, number, number, number]>;
export type LampArt = keyof typeof LAMP_ART;
type RGBA = [number, number, number, number];
const sm = (a: number, b: number, x: number) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const grey = (k: number, a = 1): RGBA => [k * 0.97, k, k * 1.04, a], over = (c: RGBA, d: RGBA, t: number): RGBA => [c[0] + (d[0] - c[0]) * t, c[1] + (d[1] - c[1]) * t, c[2] + (d[2] - c[2]) * t, 1];

/** a picture at (x, y), each -1..1 across its region (y up): in detail, or `flat` in a few plain colours */
export function lampPaint(k: LampArt, x: number, y: number, flat: boolean): RGBA { const r = Math.hypot(x, y);
  switch (k) {
    case 'n33Head': { const X = x * 265, Y = y * 52, e = flat ? 0.01 : 1.2, d = (cx: number, cy: number) => Math.hypot(X - cx, Y - cy), ring = (q: number, r0: number, r1: number) => sm(r0 - e, r0, q) * (1 - sm(r1, r1 + e, q));
      /** a rounded rectangle's inside (1) round (cx, cy), half sizes (a, h), corner radius r */
      const box = (cx: number, cy: number, a: number, h: number, r: number) => { const qx = Math.max(0, Math.abs(X - cx) - (a - r)), qy = Math.max(0, Math.abs(Y - cy) - (h - r)); return 1 - sm(r - e, r, Math.hypot(qx, qy)); };
      // the housing: black, a hair lighter along its foot
      let c = grey(flat ? 0.13 : 0.11 + 0.05 * sm(-30, -50, Y));
      // the inner unit (by the grille): the main beam's square reflector, bright, in upright flutes, its bulb
      { const m = box(-150, 0, 78, 42, 16); if (m > 0) { c = over(c, grey(flat ? 0.8 : 0.9), m); c = over(c, grey(flat ? 0.8 : 0.74 + 0.1 * Math.sign(Math.sin(X / 13 * Math.PI * 2)) - 0.12 * sm(10, 40, Math.abs(Y))), box(-150, 0, 72, 36, 12));
        if (!flat) { c = over(c, grey(0.55), ring(d(-150, 0), 13, 16)); c = over(c, [1, 0.98, 0.9, 1], 1 - sm(10, 12, d(-150, 0))); } } }
      // the dipped beam's projector: a chrome bezel in a square frame, a dark shroud, the clear lens with a glint
      { const m = box(38, 0, 76, 42, 16); if (m > 0) { c = over(c, grey(flat ? 0.8 : 0.62), m); c = over(c, grey(flat ? 0.13 : 0.2), box(38, 0, 70, 36, 12)); const q = d(38, -1);
        c = over(c, grey(flat ? 0.8 : 0.88), ring(q, 30, 35)); c = over(c, [0.72, 0.84, 0.95, 1], 1 - sm(30, 30 + e, q)); if (!flat) { c = over(c, [0.5, 0.64, 0.8, 1], sm(8, 30, q) * (1 - sm(30, 30 + e, q)) * 0.6); c = over(c, [1, 1, 1, 1], 1 - sm(5, 7, d(28, 10))); } } }
      // the corner lamp to the tip: clear glass in slanted ribs over a bright bowl, the amber bulb
      { const m = sm(128, 128 + e * 2, X) * (1 - sm(42 - e * 2, 42, Math.abs(Y))); if (m > 0) { c = over(c, grey(flat ? 0.8 : 0.78 + 0.08 * Math.sign(Math.sin((X + Y * 0.5) / 12 * Math.PI * 2))), m); if (!flat) c = over(c, [0.93, 0.6, 0.16, 1], 1 - sm(11, 14, d(168, -2))); } }
      return c; }
    case 'tailRings': { if (flat) return r < 0.6 ? [0.8, 0.16, 0.11, 1] : [0.54, 0.09, 0.07, 1];
      const groove = 0.05 * Math.sign(Math.sin(r * Math.PI * 26)); let c: RGBA = r > 0.64 ? [0.55 + groove, 0.09 + groove * 0.3, 0.07 + groove * 0.3, 1] : [0.79 + groove * 0.6, 0.15, 0.11, 1];
      c = over(c, [0.22, 0.03, 0.03, 1], sm(0.585, 0.6, r) * (1 - sm(0.635, 0.65, r))); c = over(c, [0.93, 0.33, 0.24, 1], 1 - sm(0.16, 0.24, r)); c = over(c, [0.3, 0.04, 0.04, 1], sm(0.95, 0.985, r));
      return over(c, [1, 0.85, 0.8, 1], (1 - sm(0.05, 0.085, Math.hypot(x + 0.3, y - 0.36))) * 0.85); }
    case 'fogAmber': { if (flat) return [0.88, 0.58, 0.11, 1]; const fl = 0.05 * Math.sign(Math.sin(y * Math.PI * 7)); let c: RGBA = [0.86 + fl, 0.56 + fl, 0.1, 1];
      c = over(c, [0.97, 0.78, 0.32, 1], 1 - sm(0.2, 0.36, r)); return over(c, [0.5, 0.3, 0.04, 1], sm(0.9, 0.98, r)); }
    case 's180Head': { const X = x * 190, Y = y * 95, e = flat ? 0.01 : 1.5, d = (cx: number, cy: number) => Math.hypot(X - cx, Y - cy), ring = (q: number, r0: number, r1: number) => sm(r0 - e, r0, q) * (1 - sm(r1, r1 + e, q));
      // the chrome housing, darker under the bonnet's edge; the clear ribbed end beyond the reflector
      let c = grey(flat ? 0.62 : 0.62 + 0.1 * y - 0.2 * sm(60, 92, Y));
      if (X > 118) c = over(c, grey(flat ? 0.8 : 0.8 + 0.07 * Math.sign(Math.sin(X / 11 * Math.PI * 2))), sm(118, 118 + e * 2, X));
      // the amber turn lamp in the inner point (low, by the grille)
      c = over(c, flat ? [0.9, 0.62, 0.2, 1] : [0.93, 0.6 + 0.06 * Math.sign(Math.sin(Y / 8 * Math.PI * 2)), 0.16, 1], (1 - sm(-150 - e, -150, X)) * (1 - sm(-34, -30, Y)));
      // the projector (inner) and the big reflector (outer): a dark shroud, a chrome ring, the lens or the fluted bowl
      { const q = d(-52, -4); if (q < 60 + e) { c = over(c, grey(0.16), ring(q, flat ? 40 : 46, 58)); c = over(c, grey(0.88), ring(q, 40, 46)); c = over(c, [0.74, 0.85, 0.96, 1], 1 - sm(40, 40 + e, q)); if (!flat) { c = over(c, [0.5, 0.64, 0.8, 1], sm(10, 40, q) * (1 - sm(40, 40 + e, q)) * 0.6); c = over(c, [1, 1, 1, 1], 1 - sm(7, 10, d(-66, 12))); } } }
      { const q = d(62, 0), a = Math.atan2(Y, X - 62); if (q < 58 + e) { c = over(c, grey(flat ? 0.86 : 0.72 + 0.2 * (1 - (q / 52) ** 2) + 0.06 * Math.sign(Math.sin(a * 10)) * sm(12, 20, q)), 1 - sm(52, 52 + e, q)); c = over(c, grey(flat ? 0.86 : 0.95), ring(q, 52, 57)); c = over(c, [0.99, 0.97, 0.9, 1], 1 - sm(10, 10 + e, q)); } }
      return c; }
    case 'fogClear': { if (flat) return [0.86, 0.88, 0.9, 1]; const rib = 0.07 * Math.sign(Math.sin(x * Math.PI * 9)); let c = grey(0.8 + rib);
      c = over(c, [1, 0.98, 0.92, 1], 1 - sm(0.18, 0.3, Math.hypot(x * 2, y))); return over(c, grey(0.3), Math.max(sm(0.9, 0.98, Math.abs(x)), sm(0.82, 0.96, Math.abs(y)))); }
    case 's180Tail': case 's180TailSmoke': { const smoke = k === 's180TailSmoke', red: RGBA = smoke ? [0.36, 0.05, 0.06, 1] : [0.78, 0.1, 0.08, 1], deep: RGBA = smoke ? [0.24, 0.03, 0.04, 1] : [0.56, 0.06, 0.05, 1];
      if (flat) return y < -0.76 ? (smoke ? [0.6, 0.6, 0.62, 1] : [0.84, 0.84, 0.86, 1]) : red;
      // the red glass in fine upright ribs, a brighter block (the stop lamp) on each side of the lid's cut, the clear strip along the foot
      let c = over(red, deep, 0.5 + 0.5 * Math.sign(Math.sin(x * Math.PI * 34)));
      for (const cx of [-0.42, 0.34]) c = over(c, smoke ? [0.5, 0.08, 0.08, 1] : [0.95, 0.24, 0.16, 1], (1 - sm(0.2, 0.24, Math.abs(x - cx))) * (1 - sm(0.42, 0.5, Math.abs(y - 0.18))) * 0.8);
      c = over(c, [0.1, 0.02, 0.02, 1], 1 - sm(0.012, 0.022, Math.abs(x + 0.03)));
      if (y < -0.74) c = grey(smoke ? 0.62 : 0.88);
      return over(c, [0.16, 0.02, 0.02, 1], Math.max(sm(0.95, 0.99, Math.abs(x)), sm(0.9, 0.98, Math.abs(y)))); }
  } }

/** the sheet at `W` pixels wide and half as high (straight RGBA, clear outside the regions), each pixel the mean of `ss` x `ss` samples */
export function lampSheet(W: number, flat = false, ss = 2): Uint8Array { const H = W / 2, out = new Uint8Array(W * H * 4), k = LAMP_SHEET[0] / W;
  for (const [name, [rx, ry, rw, rh]] of Object.entries(LAMP_ART) as [LampArt, readonly [number, number, number, number]][]) {
    for (let py = Math.floor(ry / k); py < Math.ceil((ry + rh) / k); py++) for (let px = Math.floor(rx / k); px < Math.ceil((rx + rw) / k); px++) { if (px >= W || py >= H) continue; const acc = [0, 0, 0, 0];
      for (let j = 0; j < ss; j++) for (let i = 0; i < ss; i++) { const u = ((px + (i + 0.5) / ss) * k - rx) / rw, v = ((py + (j + 0.5) / ss) * k - ry) / rh, c = lampPaint(name, Math.max(-1, Math.min(1, u * 2 - 1)), Math.max(-1, Math.min(1, 1 - v * 2)), flat); for (let q = 0; q < 4; q++) acc[q]! += c[q]!; }
      const o = (py * W + px) * 4; for (let q = 0; q < 4; q++) out[o + q] = Math.round(Math.max(0, Math.min(1, acc[q]! / (ss * ss))) * 255); } }
  return out; }

/** a lens corner's atlas coordinates (u, v, the cell + 1: Mesh.uv) at (x, y), each 0..1 across the picture (y down from
 *  its top); a unit and a half inside the region's edge so a neighbour never bleeds in. The shader reads a cell at
 *  0.004 + 0.992 u of its width (render/live/renderer.ts atlasAt): undone here */
export function lampUV(k: LampArt, x: number, y: number): [number, number, number] { const [rx, ry, rw, rh] = LAMP_ART[k], c = (t: number) => Math.max(0, Math.min(1, t)), toCell = (t: number) => (t - 0.004) / 0.992;
  return [toCell((rx + 1.5 + (rw - 3) * c(x)) / LAMP_SHEET[0]), toCell((ry + 1.5 + (rh - 3) * c(y)) / LAMP_SHEET[1]), ATLAS_CELLS.indexOf('lamps') + 1]; }
