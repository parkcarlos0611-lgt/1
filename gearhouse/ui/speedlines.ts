// The screen-edge speed lines (docs/systems/142 item 3): thin white strokes from the picture's edge toward its vanishing
// point, the manga way of drawing speed, from about 140 km/h, more, longer and stronger with the speed. Never in the
// middle of the picture (an ellipse 60 % across is kept clear: the car and the road ahead). Pure: a list of strokes; the
// drive draws them on its 2D layer over the picture. A new set each twentieth of a second, so they flicker as drawn ones do.

/** one stroke: from (x0, y0) inward end to (x1, y1) at the edge, its opacity and its width (px) */
export interface SpeedLine { x0: number; y0: number; x1: number; y1: number; a: number; w: number }
/** where the lines start (km/h) and where they are at their fullest */
export const SPEED_LINES = { from: 140, full: 250, most: 40 } as const;
const hash = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/** the strokes for a picture W×H whose vanishing point is (cx, cy), at kmh, the time t (s), the setting's strength k
 *  (0 none .. 1); an extra push (a slipstream, a boost: 0..1) thickens them a little */
export function speedLines(kmh: number, W: number, H: number, cx: number, cy: number, t: number, k = 1, push = 0): SpeedLine[] {
  const f = Math.max(0, Math.min(1, (kmh - SPEED_LINES.from) / (SPEED_LINES.full - SPEED_LINES.from))) * Math.max(0, Math.min(1, k)); if (!(f > 0) || !(W > 0 && H > 0)) return [];
  const n = Math.round(6 + (SPEED_LINES.most - 6) * f), seed = Math.floor(t * 20) * 97, out: SpeedLine[] = [];
  const ax = W / 2, ay = H / 2;   // the clear ellipse's half-axes are 0.6 of these
  for (let i = 0; i < n; i++) { const h1 = hash(seed + i * 3.1), h2 = hash(seed + i * 7.7 + 1), h3 = hash(seed + i * 5.3 + 2), ang = (i + h1) / n * Math.PI * 2;
    const dx = Math.cos(ang), dy = Math.sin(ang);
    // the edge along this direction from the vanishing point, and the clear ellipse's rim
    const tx = dx > 0 ? (W - cx) / dx : dx < 0 ? -cx / dx : Infinity, ty = dy > 0 ? (H - cy) / dy : dy < 0 ? -cy / dy : Infinity, edge = Math.min(tx, ty);
    const rim = 0.6 / Math.hypot(dx / ax, dy / ay); if (!(edge > rim * 1.05)) continue;
    const r0 = rim + (edge - rim) * (0.25 + 0.6 * h2 * (1 - 0.5 * f)), r1 = edge + 4;
    out.push({ x0: cx + dx * r0, y0: cy + dy * r0, x1: cx + dx * r1, y1: cy + dy * r1, a: (0.4 + 0.5 * f * (0.5 + 0.5 * h3)) * (1 + 0.4 * push), w: (1.2 + 2.4 * h3 * (0.4 + 0.6 * f)) * (1 + 0.5 * push) * Math.max(1, H / 480) }); }
  return out; }
