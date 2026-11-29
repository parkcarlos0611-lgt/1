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
  /** the N33's slanted head lamp (530 x 104 mm; x: its inner end by the grille .. the corner's point), as the real lamp is laid out: the main beam's reflector, the dipped beam's projector, the clear corner lamp; painted flat, dark bands between */
  n33Head: [0, 0, 512, 96],
  /** a round tail lamp: a dark red outer ring, a dark band, the brighter lamp in its middle; fine upright stripes */
  tailRings: [0, 96, 128, 128],
  /** a round amber lamp (a bumper's): striped amber glass over a bulb */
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
    case 'n33Head': { const X = x * 265, Y = y * 52, e = flat ? 0.01 : 0.9, d = (cx: number, cy: number, ky = 1) => Math.hypot(X - cx, (Y - cy) * ky);
      // In the drift game's manner (docs/decisions 2026-11-29, docs/reference/frl_style): a flat lens, what is behind the
      // glass painted on it in crisp shapes (rings, frames, a bright dot), dark bands between its sections. The sections
      // are the real lamp's, inner end to tip (docs/reference/bnr33, the museum car): the main beam's large chrome
      // reflector, the dipped beam's projector in its square chrome frame, the clear ribbed corner lamp with its amber bulb.
      /** a rounded rectangle's inside (1) round (cx, cy), half sizes (a, h), corner radius r */
      const box = (cx: number, cy: number, a: number, h: number, r: number) => { const qx = Math.max(0, Math.abs(X - cx) - (a - r)), qy = Math.max(0, Math.abs(Y - cy) - (h - r)); return 1 - sm(r - e, r, Math.hypot(qx, qy)); };
      const ring = (q: number, r0: number, r1: number) => sm(r0 - e, r0, q) * (1 - sm(r1, r1 + e, q));
      if (flat) return X < -66 ? grey(0.82) : X < -56 ? grey(0.14) : X < 112 ? grey(0.62) : X < 122 ? grey(0.14) : grey(0.82);
      const stripe = 0.02 * Math.sign(Math.sin(X / 5 * Math.PI * 2));
      let c = grey(0.13);   // the housing: the bands round and between the sections
      // the main beam: a chrome bowl filling its section (bright, in upright flutes, darker to its edge), a ring round the bulb, the bulb
      { const m = box(-160, 0, 94, 46, 14); if (m > 0) { let q = grey(0.86 + stripe * 2 - 0.16 * sm(20, 46, Math.abs(Y)) - 0.1 * sm(60, 94, Math.abs(X + 160))); q = over(q, grey(0.62), ring(d(-160, -2), 24, 28)); q = over(q, grey(0.95), 1 - sm(24 - e, 24, d(-160, -2))); q = over(q, grey(0.7), ring(d(-160, -2), 10, 12.5)); q = over(q, [1, 1, 0.95, 1], 1 - sm(6 - e, 6, d(-160, -2))); c = over(c, q, m); } }
      // the projector: a chrome frame, the dark shroud in it, a chrome ring, the lens (pale blue, a darker ring in it), its glint
      { const m = box(28, 0, 84, 46, 14); if (m > 0) { const r0 = d(28, -1); let q = grey(0.74 + stripe); q = over(q, grey(0.2), box(28, 0, 72, 37, 10)); q = over(q, grey(0.9), ring(r0, 31, 36)); q = over(q, [0.66, 0.76, 0.88, 1], 1 - sm(31 - e, 31, r0)); q = over(q, [0.42, 0.52, 0.66, 1], ring(r0, 15, 23)); q = over(q, [1, 1, 1, 1], 1 - sm(5 - e, 5, d(18, 9))); c = over(c, q, m); } }
      // the corner lamp: clear ribbed glass over a bright bowl, the amber bulb a crisp disc in a ring
      { const m = box(180, 0, 58, 46, 14); if (m > 0) { let q = grey(0.86 + 0.05 * Math.sign(Math.sin(X / 9 * Math.PI * 2)) - 0.12 * sm(20, 46, Math.abs(Y))); q = over(q, grey(0.66), ring(d(176, -2), 15, 18)); q = over(q, [0.95, 0.6, 0.15, 1], 1 - sm(12 - e, 12, d(176, -2))); c = over(c, q, m); } }
      return c; }
    case 'tailRings': { if (flat) return r < 0.6 ? [0.8, 0.16, 0.11, 1] : [0.54, 0.09, 0.07, 1];
      // the same manner: red glass in fine upright stripes, the outer ring darker, a dark band, the inner lamp a soft brighter shape with its dot
      const st = 0.035 * Math.sign(Math.sin(x * Math.PI * 21)); let c: RGBA = [0.56 + st, 0.08 + st * 0.3, 0.07 + st * 0.3, 1];
      c = over(c, [0.8 + st, 0.15, 0.11, 1], 1 - sm(0.56, 0.6, r)); c = over(c, [0.2, 0.03, 0.03, 1], sm(0.57, 0.6, r) * (1 - sm(0.64, 0.67, r)));
      c = over(c, [0.95, 0.4, 0.3, 1], (1 - sm(0.1, 0.42, r)) * 0.75); c = over(c, [1, 0.9, 0.86, 1], 1 - sm(0.045, 0.085, r));
      return over(c, [0.2, 0.03, 0.03, 1], sm(0.95, 0.99, r)); }
    case 'fogAmber': { if (flat) return [0.88, 0.58, 0.11, 1]; const st = 0.04 * Math.sign(Math.sin(x * Math.PI * 9)); let c: RGBA = [0.86 + st, 0.55 + st, 0.1, 1];
      c = over(c, [0.97, 0.76, 0.3, 1], (1 - sm(0.1, 0.6, r)) * 0.8); c = over(c, [1, 0.95, 0.8, 1], 1 - sm(0.08, 0.14, r)); return over(c, [0.5, 0.3, 0.04, 1], sm(0.92, 0.99, r)); }
    case 's180Head': { // in the drift game's manner (docs/decisions 2026-11-29): a grey lens in fine upright stripes, the two round bowls of the
      // real lamp as soft blurred shapes with one bright dot each, dark bands between the sections, the amber point, the pale corner
      const X = x * 262.5, Y = y * 106.5, e = flat ? 0.01 : 1.5, d = (cx: number, cy: number) => Math.hypot(X - cx, Y - cy), st = flat ? 0 : 0.025 * Math.sign(Math.sin(X / 7 * Math.PI * 2));
      let c = grey(0.6 + st - (flat ? 0 : 0.1 * sm(40, 100, Y)));
      // the main beam's reflector (towards the grille; 66 mm, standing on the foot): a pale bowl, a darker soft shade low in it, its bulb's dot
      { const q = d(-97, -31); c = over(c, grey(flat ? 0.8 : 0.82 + st), 1 - sm(flat ? 65.99 : 52, 66, q)); if (!flat) { c = over(c, grey(0.56 + st), (1 - sm(42, 66, q)) * sm(-8, -40, Y + 31 - Math.abs(X + 97) * 0.25) * 0.75); c = over(c, [1, 1, 0.97, 1], 1 - sm(6, 10, d(-97, -24))); } }
      // the dipped beam's (towards the wing), the larger (92 mm: the lamp's whole height): a pale bowl, the projector's dark soft disc in its middle, a bright dot
      { const q = d(80, -6); c = over(c, grey(flat ? 0.8 : 0.8 + st), 1 - sm(flat ? 91.99 : 74, 92, q)); if (!flat) { c = over(c, grey(0.4 + st), (1 - sm(20, 38, q)) * 0.8); c = over(c, [1, 1, 1, 1], 1 - sm(5, 9, d(70, 4))); } }
      // the bands: between the bowls (leaning as the real lamp's blade), along the corner lamp (a strip inside the trailing edge, pale)
      const lean = X + 14 - Y * 0.22, cx = X - (169 + (Y + 27) * (Y > -27 ? 0.49 : 0.985)); if (cx > 0) c = grey(flat ? 0.8 : 0.86 + st * 1.6);
      if (!flat) c = over(c, grey(0.2), Math.max(1 - sm(4, 4 + e, Math.abs(lean)), 1 - sm(4, 4 + e, Math.abs(cx))));
      // the amber turn lamp in the inner point (low, by the grille)
      const al = X + 0.913 * (Y + 106) + 180, am = 1 - sm(-e, 0, al); if (am > 0) { c = over(c, [0.93, 0.6 + st, 0.16, 1], am); if (!flat) c = over(c, [0.98, 0.76, 0.36, 1], am * (1 - sm(8, 26, d(-218, -92)))); } if (!flat) c = over(c, grey(0.2), 1 - sm(4, 4 + e, Math.abs(al - 4) * 0.74));
      return c; }
    case 'fogClear': { if (flat) return [0.86, 0.88, 0.9, 1]; const rib = 0.07 * Math.sign(Math.sin(x * Math.PI * 9)); let c = grey(0.8 + rib);
      c = over(c, [1, 0.98, 0.92, 1], 1 - sm(0.18, 0.3, Math.hypot(x * 2, y))); return over(c, grey(0.3), Math.max(sm(0.9, 0.98, Math.abs(x)), sm(0.82, 0.96, Math.abs(y)))); }
    case 's180Tail': case 's180TailSmoke': { // in the drift game's manner (docs/decisions 2026-11-29), laid out as the two rear photographs show the real lamps:
      // red glass in fine level ribs, a dark band where the boot lid cuts it, a pale strip along the foot under a light line; the smoked
      // one dark, its round lamps soft shapes behind the glass (one each side of the cut, the wing's the plainer), the strip's outer end dark
      const smoke = k === 's180TailSmoke', red: RGBA = smoke ? [0.36, 0.05, 0.06, 1] : [0.8, 0.1, 0.08, 1], deep: RGBA = smoke ? [0.28, 0.035, 0.045, 1] : [0.66, 0.07, 0.06, 1];
      const X = x * 339.5, Y = y * 108, cut = X + 10.5 - Y * 0.05, strip = Y < -66;
      if (flat) return strip && !(smoke && X > 120) ? grey(smoke ? 0.6 : 0.8) : red;   // (the far levels' greys are the head lamp's: few colours on the sheet)
      const rib = 0.5 + 0.5 * Math.sign(Math.sin(Y / 11 * Math.PI * 2)); let c = over(red, deep, rib);
      if (smoke) { const q = Math.hypot(X - 84, Y - 30), q2 = Math.hypot(X + 80, Y - 30); c = over(c, [0.62, 0.13, 0.11, 1], (1 - sm(20, 34, q)) * 0.9); c = over(c, [0.95, 0.72, 0.66, 1], 1 - sm(4, 8, Math.hypot(X - 78, Y - 36))); c = over(c, [0.52, 0.09, 0.08, 1], (1 - sm(18, 38, q2)) * 0.7); }
      else c = over(c, [0.95, 0.24, 0.16, 1], (1 - sm(30, 70, Math.abs(X - 70))) * (1 - sm(40, 70, Math.abs(Y - 20))) * 0.55);   // (the formal one: a brighter soft zone in the wing's part, as its photograph)
      if (strip) { c = grey((smoke ? 0.6 : 0.86) + 0.05 * Math.sign(Math.sin(Y / 7 * Math.PI * 2))); if (smoke && X > 120) c = grey(0.2); }
      c = over(c, grey(smoke ? 0.5 : 0.9), 1 - sm(2.5, 4, Math.abs(Y + 64)));
      return over(c, [0.1, 0.02, 0.02, 1], 1 - sm(3.5, 5, Math.abs(cut))); }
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
