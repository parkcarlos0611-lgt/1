// The inspector (docs/systems/152 §3): a small top view of the player's car in the HUD, its four tyres coloured by
// their temperature (cold blue, the working window green, hot yellow, overheated vermilion) and a bar inside each for
// its brake (dark iron, then dull red, orange, yellow-white as it glows). A tap shows the figures beside it (the tread's
// surface temperature and the brake's, C). Drawn on its own small canvas a few times a second, never every frame; the
// colours come from tables made once, so a redraw makes no strings.
import { KB } from '../kit/kanban';

/** what the inspector reads of a car (race/vehicle.ts: tyreT, brakeT, tyreK) */
export interface InspectSource { tyreT: { surf: ArrayLike<number>; core: ArrayLike<number> }; brakeT: ArrayLike<number>; tyreK: readonly { opt: number }[] }

type RGB = [number, number, number];
const mixC = (a: RGB, b: RGB, k: number): RGB => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
/** a ramp through stops [at, colour], clamped at its ends */
function ramp(stops: readonly [number, RGB][], x: number): RGB { if (x <= stops[0]![0]) return stops[0]![1];
  for (let i = 1; i < stops.length; i++) { const [b, cb] = stops[i]!, [a, ca] = stops[i - 1]!; if (x <= b) return mixC(ca, cb, (x - a) / (b - a)); } return stops[stops.length - 1]![1]; }
const hex = (h: string): RGB => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
/** a tyre's colour by its working temperature against its window's middle (d = T - opt, K) */
const TYRE_STOPS: [number, RGB][] = [[-45, [70, 120, 215]], [-20, [70, 150, 200]], [-8, hex('#2fae6a')], [18, hex('#2fae6a')], [35, hex(KB.kiiro)], [55, hex(KB.shu)]];
export const tyreColour = (T: number, opt: number): RGB => ramp(TYRE_STOPS, T - opt);
/** a brake's colour by its temperature (C): iron, warm, then the glow's own colours (render/live/brakeglow.ts glowAt) */
const BRAKE_STOPS: [number, RGB][] = [[60, [72, 72, 70]], [300, [110, 86, 74]], [480, [140, 20, 8]], [650, [235, 60, 12]], [800, [255, 150, 40]], [950, [255, 235, 180]]];
export const brakeColour = (T: number): RGB => ramp(BRAKE_STOPS, T);

const N = 48, css = (c: RGB) => `rgb(${Math.round(c[0])},${Math.round(c[1])},${Math.round(c[2])})`;
/** the tables: a tyre's 48 steps over its d range (-60..+70 K), a brake's over 0..1000 C */
const TYRE_LUT = Array.from({ length: N }, (_, i) => css(tyreColour(-60 + 130 * i / (N - 1), 0)));
const BRAKE_LUT = Array.from({ length: N }, (_, i) => css(brakeColour(1000 * i / (N - 1))));
const lutI = (x: number) => Math.max(0, Math.min(N - 1, Math.round(x * (N - 1))));
/** the redraws a second at most */
export const INSPECT_HZ = 8;
/** whether a redraw is due at `now` (ms) after one at `last` */
export const inspectDue = (now: number, last: number): boolean => now - last >= 1000 / INSPECT_HZ - 1;

const W0 = 64, W1 = 118, H = 112;   // CSS px: the car alone, and with the figures beside it
export class Inspector {
  private ctx: CanvasRenderingContext2D | null; private last = -1e9; private nums = false; private on = false; private dpr = 1;
  private readonly txt: string[] = Array.from({ length: 1101 }, (_, i) => String(i));   // the figures' strings, made once
  constructor(readonly canvas: HTMLCanvasElement) { this.ctx = canvas.getContext('2d'); this.size();
    canvas.addEventListener('pointerdown', e => { e.stopPropagation(); this.nums = !this.nums; this.size(); this.last = -1e9; }); }
  /** shown or not (the setting) */
  set shown(v: boolean) { this.on = v; this.canvas.hidden = !v; this.last = -1e9; }
  get shown(): boolean { return this.on; }
  private size(): void { const w = this.nums ? W1 : W0; this.dpr = Math.min(2, typeof devicePixelRatio === 'number' ? devicePixelRatio : 1);
    this.canvas.style.width = `${w}px`; this.canvas.style.height = `${H}px`; this.canvas.width = Math.round(w * this.dpr); this.canvas.height = Math.round(H * this.dpr); }
  /** a redraw when due (call every frame; it draws INSPECT_HZ times a second) */
  update(c: InspectSource, now: number): void { if (!this.on || !this.ctx || !inspectDue(now, this.last)) return; this.last = now; this.draw(c); }
  private draw(c: InspectSource): void { const g = this.ctx!, d = this.dpr, w = this.nums ? W1 : W0, ox = this.nums ? (W1 - W0) / 2 : 0;
    g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, H); g.fillStyle = KB.veil; g.fillRect(ox, 0, W0, H);
    // the body from above: the nose up, a little narrower than the track; the glasshouse a darker band
    const cx = ox + W0 / 2, bw = 30, top = 10, bot = H - 10; g.fillStyle = 'rgba(243,238,228,0.22)'; g.beginPath();
    g.moveTo(cx - bw / 2 + 4, top); g.lineTo(cx + bw / 2 - 4, top); g.lineTo(cx + bw / 2, top + 10); g.lineTo(cx + bw / 2, bot - 4); g.lineTo(cx + bw / 2 - 3, bot); g.lineTo(cx - bw / 2 + 3, bot); g.lineTo(cx - bw / 2, bot - 4); g.lineTo(cx - bw / 2, top + 10); g.closePath(); g.fill();
    g.fillStyle = 'rgba(18,18,18,0.45)'; g.fillRect(cx - bw / 2 + 4, top + 34, bw - 8, 34);
    // the four corners: FL FR RL RR (the car's left is the picture's left: seen from above, nose up)
    g.textBaseline = 'middle'; g.font = `600 11px ${"'Oswald', 'Arial Narrow', sans-serif"}`;
    for (let i = 0; i < 4; i++) { const left = i % 2 === 0, front = i < 2, tx = left ? cx - bw / 2 - 6 : cx + bw / 2 - 3, ty = front ? 18 : H - 40, opt = c.tyreK[front ? 0 : 1]?.opt ?? 85;
      const Ts = c.tyreT.surf[i]!, Tw = 0.65 * Ts + 0.35 * c.tyreT.core[i]!, Tb = c.brakeT[i]!;
      g.fillStyle = TYRE_LUT[lutI((Tw - opt + 60) / 130)]!; g.fillRect(tx, ty, 9, 22);
      g.fillStyle = BRAKE_LUT[lutI(Tb / 1000)]!; g.fillRect(left ? tx + 11 : tx - 5, ty + 4, 3, 14);
      if (this.nums) { g.textAlign = left ? 'right' : 'left'; const x = left ? ox - 3 : ox + W0 + 3;
        g.fillStyle = KB.washi; g.fillText(this.txt[Math.max(0, Math.min(1100, Math.round(Ts)))]!, x, ty + 6);
        g.fillStyle = Tb > 450 ? BRAKE_LUT[lutI(Tb / 1000)]! : KB.hai; g.fillText(this.txt[Math.max(0, Math.min(1100, Math.round(Tb)))]!, x, ty + 17); } }
    if (this.nums) { g.fillStyle = 'rgba(18,18,18,0.55)'; g.globalCompositeOperation = 'destination-over'; g.fillRect(0, 0, w, H); g.globalCompositeOperation = 'source-over'; } }
}
