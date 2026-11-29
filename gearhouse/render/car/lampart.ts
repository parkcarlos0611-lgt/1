// Lamp pictures (docs/decisions 2026-11-25; since 2026-11-29 painted soft: SOFT below, in the crest's manner: docs/systems/116 option C): a lamp's rim and lens are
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
      // Where each stands and how big it is are read off the museum car's lamp (docs/reference/n33_v4_face_lamp.png), as
      // parts of the lens's length from its inner end: a smoked inner end to 0.13, the main beam's bowl 0.13 .. 0.33, the
      // projector's round chrome bowl about 0.55 in its housing 0.43 .. 0.65, the ribbed corner lamp 0.67 .. 0.88, a dark end
      // (the picture stands upright on the lens: its length is the lamp's foot in plan, docs/systems/117 §23)
      if (flat) return X < -212 ? grey(0.16) : X < -84 ? grey(0.8) : X < -40 ? grey(0.16) : X < 84 ? grey(0.66) : X < 202 ? grey(0.8) : grey(0.16);
      let c = grey(0.13);   // the housing: black round and between the sections
      // the smoked inner end by the grille: dark glass, a paler slanted glint
      { const m = box(-236, 0, 24, 42, 10); if (m > 0) c = over(c, grey(0.3 + 0.14 * sm(-6, 6, X + 236 + Y * 0.5) * (1 - sm(4, 16, X + 236 + Y * 0.5))), m); }
      // the main beam: a square chrome bowl in upright flutes, its facets' edges, a bright block where the bulb's light stands, the bulb
      { const m = box(-143, 0, 60, 44, 12); if (m > 0) { const fl = Math.sign(Math.sin((X + 143) / 15 * Math.PI * 2)); let q = grey(0.82 + 0.05 * fl - 0.14 * sm(22, 44, Math.abs(Y)));
        q = over(q, grey(0.6), ring(Math.max(Math.abs(X + 143) / 1.15, Math.abs(Y - 2)), 27, 29.5)); q = over(q, grey(0.97), box(-150, 4, 20, 17, 5)); q = over(q, [1, 0.98, 0.9, 1], 1 - sm(7 - e, 7, d(-150, 4))); c = over(c, q, m); } }
      // the projector: a round chrome bowl in its dark housing (a square with rounded corners), a dark gap, the chrome ring, the lens (pale blue, a darker ring in it), its glint
      { const m = box(22, 0, 60, 44, 16); if (m > 0) { const r0 = d(24, -1); let q = grey(0.22); q = over(q, grey(0.8 - 0.1 * sm(30, 44, r0)), 1 - sm(44 - e, 44, r0)); q = over(q, grey(0.18), ring(r0, 33, 36.5)); q = over(q, grey(0.93), ring(r0, 27, 33)); q = over(q, [0.66, 0.76, 0.88, 1], 1 - sm(27 - e, 27, r0)); q = over(q, [0.42, 0.52, 0.66, 1], ring(r0, 13, 20)); q = over(q, [1, 1, 1, 1], 1 - sm(4.5 - e, 4.5, d(15, 8))); c = over(c, q, m); } }
      // the corner lamp: clear glass in upright ribs over a bright bowl, the amber bulb behind it
      { const m = box(146, 0, 56, 42, 12); if (m > 0) { let q = grey(0.86 + 0.06 * Math.sign(Math.sin(X / 8 * Math.PI * 2)) - 0.12 * sm(20, 42, Math.abs(Y))); q = over(q, grey(0.68), ring(d(166, -2), 8, 10)); q = over(q, [0.95, 0.6, 0.15, 1], 1 - sm(6.5 - e, 6.5, d(166, -2))); c = over(c, q, m); } }
      return c; }
    case 'tailRings': { if (flat) return r < 0.6 ? [0.8, 0.16, 0.11, 1] : [0.54, 0.09, 0.07, 1];
      // the same manner: red glass in fine upright stripes, the outer ring darker, a dark band, the inner lamp a soft brighter shape with its dot
      const st = 0.035 * Math.sign(Math.sin(x * Math.PI * 21)); let c: RGBA = [0.56 + st, 0.08 + st * 0.3, 0.07 + st * 0.3, 1];
      c = over(c, [0.8 + st, 0.15, 0.11, 1], 1 - sm(0.56, 0.6, r)); c = over(c, [0.2, 0.03, 0.03, 1], sm(0.57, 0.6, r) * (1 - sm(0.64, 0.67, r)));
      c = over(c, [0.95, 0.4, 0.3, 1], (1 - sm(0.1, 0.42, r)) * 0.75); c = over(c, [1, 0.9, 0.86, 1], 1 - sm(0.045, 0.085, r));
      return over(c, [0.2, 0.03, 0.03, 1], sm(0.95, 0.99, r)); }
    case 'fogAmber': { if (flat) return [0.88, 0.58, 0.11, 1]; const st = 0.04 * Math.sign(Math.sin(x * Math.PI * 9)); let c: RGBA = [0.86 + st, 0.55 + st, 0.1, 1];
      c = over(c, [0.97, 0.76, 0.3, 1], (1 - sm(0.1, 0.6, r)) * 0.8); c = over(c, [1, 0.95, 0.8, 1], 1 - sm(0.08, 0.14, r)); return over(c, [0.5, 0.3, 0.04, 1], sm(0.92, 0.99, r)); }
    case 's180Head': { // the real lamp's own layout, drawn in the drift game's manner (docs/decisions 2026-11-29): flat crisp shapes, chrome as pale grey, fine upright
      // stripes over the lens. What is in the lamp is read off the lamp units' photograph (docs/reference/kremlin/lamps); where each thing stands and how large
      // it is are traced on the two cars' front photographs (render/car/s180/parts.ts). From the inner point: the amber bulb's end of the ribbed strip that runs
      // along the foot, the main beam's round many-faceted reflector, the housing's ridge, the projector in its thick chrome ring (the ring's step, the dark
      // lens in its middle), the small reflector under it, the ribbed band along the trailing edge
      const X = x * 262.5, Y = y * 106.5, e = flat ? 0.01 : 1.2, d = (cx: number, cy: number) => Math.hypot(X - cx, Y - cy), st = flat ? 0 : 0.02 * Math.sign(Math.sin(X / 7 * Math.PI * 2)), disc = (q: number, r: number) => 1 - sm(r - e, r, q);
      const blade = X - (-30 + (Y - 46) * 0.164), strip = X - (119 + (Y + 92) * 0.466), amber = -185 - X, foot = Y < -78;
      let c = grey((flat ? 0.6 : 0.5) + st);
      // the main beam's reflector: a pale disc in facets about its bulb
      if (amber < 0 && blade < -6) { const q = d(-97, -32); c = over(c, grey(flat ? 0.8 : 0.74 + 0.1 * Math.sign(Math.sin(Math.atan2(Y + 32, X + 97) * 5)) + st), disc(q, 62)); if (!flat) { c = over(c, grey(0.92), disc(q, 15)); c = over(c, [1, 1, 0.96, 1], disc(q, 7)); } }
      // the projector between the ridge and the trailing band: the thick chrome ring, its step, the dark lens, a glint; the small reflector under it
      if (blade > 6 && strip < 0) { const q = d(80, -6); c = over(c, grey(flat ? 0.8 : 0.88 + st), disc(q, 92));
        if (!flat) { c = over(c, grey(0.68 + st), disc(q, 68)); c = over(c, grey(0.84), disc(q, 52)); c = over(c, [0.17, 0.2, 0.25, 1], disc(q, 44)); c = over(c, [0.4, 0.48, 0.58, 1], disc(d(80, -16), 24)); c = over(c, [1, 1, 1, 1], disc(d(64, 12), 7));
          c = over(c, grey(0.18), disc(d(55, -62), 20)); c = over(c, grey(0.9), disc(d(55, -62), 18)); c = over(c, [1, 1, 1, 1], disc(d(55, -62), 6)); } }
      // the housing's ridge, the band along the trailing edge (ribbed aslant), the strip along the foot (ribbed upright), each edged dark
      if (!flat) c = over(c, grey(0.92), (1 - sm(6 - e, 6, Math.abs(blade))) * sm(-185, -185 + e, X)); if (strip > 0) c = grey(flat ? 0.8 : 0.84 + 0.08 * Math.sign(Math.sin((X - Y * 0.47) / 10 * Math.PI * 2)));
      if (foot && amber < 0 && !flat) c = grey(0.84 + 0.09 * Math.sign(Math.sin(X / 11 * Math.PI * 2)));
      if (!flat) c = over(c, grey(0.18), Math.max((1 - sm(1.5, 1.5 + e, Math.abs(Math.abs(blade) - 7))) * sm(-185, -185 + e, X) * (foot ? 0 : 1), (1 - sm(1.5, 1.5 + e, Math.abs(strip))) * (foot ? 0 : 1), 1 - sm(1.5, 1.5 + e, Math.abs(amber)), (1 - sm(1.5, 1.5 + e, Math.abs(Y + 78))) * (amber < 0 ? 1 : 0)));
      // the amber end in the inner point
      if (amber > 1.5) { c = [0.93, 0.6 + st, 0.16, 1]; if (!flat) c = over(c, [0.99, 0.78, 0.38, 1], disc(d(-212, -82), 13)); }
      return c; }
    case 'fogClear': { if (flat) return [0.86, 0.88, 0.9, 1]; const rib = 0.07 * Math.sign(Math.sin(x * Math.PI * 9)); let c = grey(0.8 + rib);
      c = over(c, [1, 0.98, 0.92, 1], 1 - sm(0.18, 0.3, Math.hypot(x * 2, y))); return over(c, grey(0.3), Math.max(sm(0.9, 0.98, Math.abs(x)), sm(0.82, 0.96, Math.abs(y)))); }
    case 's180Tail': case 's180TailSmoke': { // the real lamps' own layouts (traced on the two rear photographs: render/car/s180/parts.ts), flat and crisp (docs/decisions
      // 2026-11-29). Both: the boot lid's cut a dark band leaning in towards the foot, a pale strip along the foot under a light line. The formal one: red glass
      // with five paler level rows. The sporting one: smoked dark red, the round lamp in the wing's part high by the corner (a paler ring, its bright middle),
      // two small bright lamps down the leading edge, the strip's outer end dark
      const smoke = k === 's180TailSmoke', red: RGBA = smoke ? [0.36, 0.05, 0.06, 1] : [0.8, 0.1, 0.08, 1];
      const X = x * 335, Y = y * 114, cut = X - (-65.5 + Y * 0.272), strip = Y < -66, dark = smoke && X > 82, disc = (cx: number, cy: number, r: number) => 1 - sm(r - 1.2, r, Math.hypot(X - cx, Y - cy));
      if (flat) return strip && !dark ? grey(smoke ? 0.6 : 0.8) : red;   // (the far levels' greys are the head lamp's: few colours on the sheet)
      let c = red;
      if (smoke) { c = over(c, [0.5, 0.09, 0.08, 1], disc(134, 41, 35)); c = over(c, [0.8, 0.56, 0.52, 1], disc(134, 41, 18)); c = over(c, [0.95, 0.26, 0.2, 1], disc(134, 41, 9)); c = over(c, [0.95, 0.26, 0.2, 1], Math.max(disc(197, 8, 7), disc(233, -32, 7))); }
      else { const row = Math.abs(((Y + 44 + 17) % 34 + 34) % 34 - 17); if (Y > -61 && Y < 109) c = over(c, [0.93, 0.24, 0.17, 1], 1 - sm(7 - 1.2, 7, row)); }
      if (strip) { c = dark ? grey(0.2) : grey((smoke ? 0.62 : 0.86) + 0.05 * Math.sign(Math.sin(X / 9 * Math.PI * 2))); }
      c = over(c, grey(smoke ? 0.5 : 0.92), 1 - sm(2.5, 3.7, Math.abs(Y + 64)));
      return over(c, [0.1, 0.02, 0.02, 1], 1 - sm(3.5, 4.7, Math.abs(cut))); }
  } }

/** How the near pictures are finished (docs/decisions 2026-11-29, "lamp insides as soft blurred paintings", after the drift
 *  game's S13 lamp: docs/reference/frl_style/frl_lamp_s13_front.jpg; the user's second word on it: "only the sections crisp,
 *  keep the head lamp's texture, the inside a little three-dimensional"). Each picture is split into its sections
 *  (lampShape). Within a section the picture is painted at a low resolution and blurred, so only its large masses stay and its
 *  rings, dots and thin lines melt; the blur never crosses a section's edge, so the edges between sections (and the dark
 *  dividers drawn over them at the sheet's own resolution) stay crisp. Then, per section: a shadow along its walls and under
 *  its top (depth), a thin light line just under its top edge (the lens's edge), a soft specular glint, faint reflector
 *  streaks in the bright parts, faint upright lens stripes. Shared by every picture; LAMP_SOFT tunes one. A new car's lamp
 *  gets it all by adding its case to lampPaint and lampShape */
export const SOFT = { blur: 0.07, stripe: 0.09, strength: 0.022, facet: 0, wall: 0.22, wallW: 12, top: 0.14, topW: 22, edge: 0.16, glint: 0.55 };
export const LAMP_SOFT: Partial<Record<LampArt, Partial<typeof SOFT>>> = {
  n33Head: { strength: 0.04, facet: 0.06 }, s180Head: { strength: 0.04, facet: 0.05 },
};
/** a picture's sections at (x, y) (-1..1, y up): `id` its section (0: the dark housing: no depth, no glint), `wall` and `top`
 *  the distances (mm) to the section's nearest edge and to its top, `line` a divider drawn crisp over it, `glint` 0..1 */
interface Shape { id: number; wall: number; top: number; line?: RGBA; glint: number }
const MM: Record<LampArt, [number, number]> = { n33Head: [265, 52], tailRings: [60, 60], fogAmber: [30, 30], s180Head: [262.5, 106.5], fogClear: [40, 20], s180Tail: [335, 114], s180TailSmoke: [335, 114] };
const blob = (X: number, Y: number, cx: number, cy: number, r: number) => Math.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (r * r));
export function lampShape(k: LampArt, x: number, y: number): Shape { const X = x * MM[k][0], Y = y * MM[k][1];
  switch (k) {
    case 'n33Head': { // the sections are the boxes lampPaint paints: the smoked inner end, the main beam, the projector, the corner lamp
      const B: [number, number, number, number, number][] = [[-236, 0, 24, 42, 10], [-143, 0, 60, 44, 12], [22, 0, 60, 44, 16], [146, 0, 56, 42, 12]];
      for (let i = 0; i < 4; i++) { const [cx, cy, a, h, r] = B[i]!, qx = Math.abs(X - cx) - (a - r), qy = Math.abs(Y - cy) - (h - r), sd = Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0) - r;
        if (sd < 0) return { id: i + 1, wall: -sd, top: cy + h - Y, glint: i === 1 ? blob(X, Y, -152, 18, 11) : i === 2 ? blob(X, Y, 8, 16, 9) : i === 3 ? blob(X, Y, 128, 20, 9) : blob(X, Y, -240, 24, 7) * 0.5 }; }
      return { id: 0, wall: 0, top: 0, glint: 0 }; }
    case 's180Head': { // the dividers lampPaint draws: the amber end's edge, the foot strip's top, the trailing band's edge, the ridge's two edges
      const blade = X - (-30 + (Y - 46) * 0.164), strip = X - (119 + (Y + 92) * 0.466), amber = -185 - X, foot = Y < -78;
      const lines = [Math.abs(amber), amber < 0 ? Math.abs(Y + 78) : 1e9, foot ? 1e9 : Math.abs(strip), foot || amber > 0 ? 1e9 : Math.abs(Math.abs(blade) - 7)], wall = Math.min(...lines);
      const id = amber > 0 ? 1 : foot ? 2 : strip > 0 ? 3 : Math.abs(blade) < 7 ? 4 : blade < 0 ? 5 : 6;
      return { id, wall, top: id >= 4 ? 106.5 - Y : wall, line: wall < 1.6 ? [0.15, 0.15, 0.16, 1] : undefined, glint: id === 5 ? blob(X, Y, -112, -8, 13) : id === 6 ? blob(X, Y, 62, 14, 10) : id === 1 ? blob(X, Y, -214, -78, 8) * 0.6 : 0 }; }
    case 's180Tail': case 's180TailSmoke': { // the boot lid's cut, the pale strip along the foot, the five rows' separators (the formal one)
      const smoke = k === 's180TailSmoke', cut = X - (-65.5 + Y * 0.272), strip = Y < -66, dark = smoke && X > 82;
      const id = strip ? (dark ? 2 : 1) : cut < 0 ? 3 : 4, wall = strip ? Math.min(-66 - Y, Math.abs(cut)) : Math.min(Math.abs(cut), Y + 66, 114 - Y);
      const sep = Math.abs(((Y + 27) % 34 + 51) % 34 - 17) > 15.6 && !strip && !smoke && Y > -61;
      const line: RGBA | undefined = Math.abs(cut) < 4.2 ? [0.1, 0.02, 0.02, 1] : Math.abs(Y + 64.5) < 2 ? (dark ? [0.3, 0.3, 0.3, 1] : grey(smoke ? 0.55 : 0.95)) : sep ? [0.5, 0.05, 0.05, 0.9] : undefined;
      return { id, wall, top: strip ? wall : 114 - Y, line, glint: smoke && !strip ? blob(X, Y, 128, 48, 9) * 0.6 : 0 }; }
    case 'tailRings': { const r = Math.hypot(X, Y);   // the outer ring and the inner lamp, the dark band between them crisp
      return r < 0.57 * 60 ? { id: 2, wall: 0.57 * 60 - r, top: 0.57 * 60 - Y, glint: blob(X, Y, -9, 12, 6) } : { id: 1, wall: Math.min(r - 0.64 * 60, 0.95 * 60 - r), top: 0.95 * 60 - r, line: r < 0.64 * 60 ? [0.2, 0.03, 0.03, 1] : undefined, glint: blob(X, Y, -30, 36, 6) * 0.5 }; }
    case 'fogAmber': { const r = Math.hypot(X, Y); return { id: 1, wall: 0.95 * 30 - r, top: 30 - Y, glint: blob(X, Y, -8, 10, 5) }; }
    case 'fogClear': return { id: 1, wall: Math.min(40 - Math.abs(X), 20 - Math.abs(Y)), top: 20 - Y, glint: blob(X, Y, -14, 8, 5) };
  } }

/** a picture's soft painting: a grid of points over its region, each the mean of the picture over its grid cell (its own
 *  section's samples), blurred by a separable gaussian that only gathers from the same section (renormalised), so no
 *  section's colour runs into its neighbour */
function softGrid(k: LampArt, rw: number, rh: number) { const o = { ...SOFT, ...LAMP_SOFT[k] }, sig = o.blur * Math.min(rw, rh), step = Math.max(1, sig / 2), sg = sig / step;
  const nx = Math.max(2, Math.ceil(rw / step) + 1), ny = Math.max(2, Math.ceil(rh / step) + 1), g = new Float32Array(nx * ny * 4), id = new Int16Array(nx * ny), n = 3;
  const xy = (fi: number, fj: number) => [Math.max(-1, Math.min(1, fi / (nx - 1) * 2 - 1)), Math.max(-1, Math.min(1, 1 - fj / (ny - 1) * 2))] as const;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const [x0, y0] = xy(i, j), me = lampShape(k, x0, y0).id, acc = [0, 0, 0, 0]; let cnt = 0; id[j * nx + i] = me;
    for (let b = 0; b < n; b++) for (let a = 0; a < n; a++) { const [x, y] = xy(i + (a + 0.5) / n - 0.5, j + (b + 0.5) / n - 0.5); if (lampShape(k, x, y).id !== me) continue; const c = lampPaint(k, x, y, false); for (let q = 0; q < 4; q++) acc[q]! += c[q]!; cnt++; }
    if (!cnt) { const c = lampPaint(k, x0, y0, false); for (let q = 0; q < 4; q++) acc[q] = c[q]!; cnt = 1; }
    for (let q = 0; q < 4; q++) g[(j * nx + i) * 4 + q] = acc[q]! / cnt; }
  const R = Math.ceil(sg * 3), w = Array.from({ length: 2 * R + 1 }, (_, t) => Math.exp(-((t - R) ** 2) / (2 * sg * sg)));
  const pass = (src: Float32Array, dx: number, dy: number) => { const dst = new Float32Array(src.length);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const me = id[j * nx + i]!; let ws = 0;
      for (let t = -R; t <= R; t++) { const ii = Math.max(0, Math.min(nx - 1, i + t * dx)), jj = Math.max(0, Math.min(ny - 1, j + t * dy)); if (id[jj * nx + ii] !== me) continue; const wt = w[t + R]!; ws += wt;
        for (let q = 0; q < 4; q++) dst[(j * nx + i) * 4 + q]! += src[(jj * nx + ii) * 4 + q]! * wt; }
      for (let q = 0; q < 4; q++) dst[(j * nx + i) * 4 + q]! /= ws; }
    return dst; };
  const G = pass(pass(g, 1, 0), 0, 1);
  /** the finished picture at (u, v), each 0..1 across the region (v down) */
  return (u: number, v: number): RGBA => { const x = Math.max(-1, Math.min(1, u * 2 - 1)), y = Math.max(-1, Math.min(1, 1 - v * 2)), S = lampShape(k, x, y);
    const fx = Math.max(0, Math.min(1, u)) * (nx - 1), fy = Math.max(0, Math.min(1, v)) * (ny - 1), i0 = Math.min(nx - 2, Math.floor(fx)), j0 = Math.min(ny - 2, Math.floor(fy)), tx = fx - i0, ty = fy - j0;
    let c: RGBA = [0, 0, 0, 0], ws = 0;
    for (const [i, j, wt] of [[i0, j0, (1 - tx) * (1 - ty)], [i0 + 1, j0, tx * (1 - ty)], [i0, j0 + 1, (1 - tx) * ty], [i0 + 1, j0 + 1, tx * ty]] as const) { if (id[j * nx + i] !== S.id || wt <= 0) continue; ws += wt; for (let q = 0; q < 4; q++) c[q]! += G[(j * nx + i) * 4 + q]! * wt; }
    if (ws > 0) c = c.map(t => t / ws) as RGBA; else { // a corner of a section narrower than the grid: its nearest own point, else the picture itself
      let best = -1, bd = 1e9; for (let j = Math.max(0, j0 - 2); j <= Math.min(ny - 1, j0 + 3); j++) for (let i = Math.max(0, i0 - 2); i <= Math.min(nx - 1, i0 + 3); i++) if (id[j * nx + i] === S.id) { const d = (i - fx) ** 2 + (j - fy) ** 2; if (d < bd) { bd = d; best = j * nx + i; } }
      c = best >= 0 ? [G[best * 4]!, G[best * 4 + 1]!, G[best * 4 + 2]!, G[best * 4 + 3]!] : lampPaint(k, x, y, false); }
    let f = 1 + o.strength * Math.sin(u * rw / (o.stripe * Math.min(rw, rh)) * Math.PI * 2), add = 0;
    if (S.id !== 0) { const X = x * MM[k][0], Y = y * MM[k][1], lum = (c[0] + c[1] + c[2]) / 3;
      f *= (1 - o.wall * (1 - sm(0, o.wallW, S.wall))) * (1 - o.top * (1 - sm(0, o.topW, S.top)));                                     // depth: walls and the top in shadow
      if (o.facet) f *= 1 + o.facet * sm(0.5, 0.75, lum) * Math.sin((X / 13 + 0.35 * Math.sin(Y / 17)) * Math.PI * 2);                    // reflector streaks
      add = o.edge * sm(1, 2, S.top) * (1 - sm(3, 4.5, S.top)) * sm(2, 4, S.wall) + o.glint * S.glint; }                                // the lens's edge, the glint
    c = [c[0] * f + add, c[1] * f + add, c[2] * f + add, c[3]];
    return S.line ? over(c, S.line, S.line[3]) : c; }; }

/** the sheet at `W` pixels wide and half as high (straight RGBA, clear outside the regions), each pixel the mean of `ss` x `ss`
 *  samples. Near (`flat` false): each picture finished as softGrid says; `flat`: the few plain colours */
export function lampSheet(W: number, flat = false, ss = 2): Uint8Array { const H = W / 2, out = new Uint8Array(W * H * 4), k = LAMP_SHEET[0] / W;
  for (const [name, [rx, ry, rw, rh]] of Object.entries(LAMP_ART) as [LampArt, readonly [number, number, number, number]][]) { const soft = flat ? null : softGrid(name, rw, rh);
    for (let py = Math.floor(ry / k); py < Math.ceil((ry + rh) / k); py++) for (let px = Math.floor(rx / k); px < Math.ceil((rx + rw) / k); px++) { if (px >= W || py >= H) continue; const acc = [0, 0, 0, 0], o = (py * W + px) * 4;
      for (let j = 0; j < ss; j++) for (let i = 0; i < ss; i++) { const u = ((px + (i + 0.5) / ss) * k - rx) / rw, v = ((py + (j + 0.5) / ss) * k - ry) / rh, c = soft ? soft(u, v) : lampPaint(name, Math.max(-1, Math.min(1, u * 2 - 1)), Math.max(-1, Math.min(1, 1 - v * 2)), flat); for (let q = 0; q < 4; q++) acc[q]! += Math.max(0, Math.min(1, c[q]!)); }
      for (let q = 0; q < 4; q++) out[o + q] = Math.round(acc[q]! / (ss * ss) * 255); } }
  return out; }

/** a lens corner's atlas coordinates (u, v, the cell + 1: Mesh.uv) at (x, y), each 0..1 across the picture (y down from
 *  its top); a unit and a half inside the region's edge so a neighbour never bleeds in. The shader reads a cell at
 *  0.004 + 0.992 u of its width (render/live/renderer.ts atlasAt): undone here */
export function lampUV(k: LampArt, x: number, y: number): [number, number, number] { const [rx, ry, rw, rh] = LAMP_ART[k], c = (t: number) => Math.max(0, Math.min(1, t)), toCell = (t: number) => (t - 0.004) / 0.992;
  return [toCell((rx + 1.5 + (rw - 3) * c(x)) / LAMP_SHEET[0]), toCell((ry + 1.5 + (rh - 3) * c(y)) / LAMP_SHEET[1]), ATLAS_CELLS.indexOf('lamps') + 1]; }
