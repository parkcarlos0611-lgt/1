// The driving telemetry (docs/systems/131, step 0): a recorder of the player's car at every physics step, a small overlay
// drawn over the drive (each tyre's slip against its own peak, a friction circle for each axle, the steering input
// against the front wheels' angle and the front axle's direction of travel) and a CSV of the last seconds for checks.
// Toggled with F8 (Shift+F8 saves the CSV) or on from the start with ?telemetry in the page's address.
import { tyrePeak, type Vehicle } from '../race/vehicle';

/** the columns of a row, in order (angles rad, rates rad/s, speeds km/h, accelerations m/s², forces N) */
const BASE = ['t', 'kmh', 'input', 'ctl', 'wheel', 'betaF', 'beta', 'yawRate', 'ax', 'ay', 'throttle', 'brake', 'hand'] as const;
export type Col = (typeof BASE)[number] | `${'sa' | 'sx' | 'saN' | 'sxN' | 'fx' | 'fy' | 'fz'}${0 | 1 | 2 | 3}`;
export type Row = Record<Col, number>;
export const COLS: Col[] = [...BASE, ...([0, 1, 2, 3] as const).flatMap(i => (['sa', 'sx', 'saN', 'sxN', 'fx', 'fy', 'fz'] as const).map(k => `${k}${i}` as Col))];
const W = COLS.length;

/** the front axle's direction of travel against the body (rad, left +): atan2(vy + r a, vx) */
export function betaFront(c: Vehicle): number { const a = c.wheelAt(0)[0]; return c.speed > 1 ? Math.atan2(c.vy + c.r * a, Math.abs(c.vx)) : 0; }
/** the body's slip angle at its centre of gravity (rad, left +) */
export function betaBody(c: Vehicle): number { return c.speed > 1 ? Math.atan2(c.vy, Math.abs(c.vx)) : 0; }
/** wheel i's slip against its tyre's own peak (1: at the peak): its angle's and its ratio's share, signed, and their sum */
export function slipN(c: Vehicle, i: number): { a: number; x: number; g: number } { const t = c.tyre, P = tyrePeak(t), a = Math.tan(c.slipA[i]!) / t.peakAngle / P.sg, x = c.slipX[i]! / t.peakSlip / P.sg;
  return { a, x, g: Math.hypot(a, x) }; }
/** wheel i's force against what its grip allows (fx forward, fy left), each a share of mu Fz */
export function useOf(c: Vehicle, i: number): [number, number] { const cap = c.muW[i]! * c.load[i]!; return cap > 1 ? [c.tfx[i]! / cap, c.tfy[i]! / cap] : [0, 0]; }

export class Telemetry {
  private buf: Float32Array; private n = 0; private at = 0;
  constructor(readonly hz = 200, readonly secs = 60) { this.buf = new Float32Array(hz * secs * W); }
  get rows(): number { return this.n; }
  clear(): void { this.n = 0; this.at = 0; }
  /** one physics step: the car after it, the controls it was given, the player's own steering input (-1..1) */
  record(c: Vehicle, t: number, u: { steer: number; throttle: number; brake: number; handbrake?: number }, input: number): void {
    const o = this.at * W, b = this.buf, wheel = (c.steerAt(0) + c.steerAt(1)) / 2;
    b[o] = t; b[o + 1] = c.speed * 3.6; b[o + 2] = input; b[o + 3] = u.steer; b[o + 4] = wheel; b[o + 5] = betaFront(c); b[o + 6] = betaBody(c); b[o + 7] = c.r;
    b[o + 8] = c.ax; b[o + 9] = c.ay; b[o + 10] = u.throttle; b[o + 11] = u.brake; b[o + 12] = u.handbrake ?? 0;
    for (let i = 0; i < 4; i++) { const k = o + 13 + i * 7, s = slipN(c, i); b[k] = c.slipA[i]!; b[k + 1] = c.slipX[i]!; b[k + 2] = s.a; b[k + 3] = s.x; b[k + 4] = c.tfx[i]!; b[k + 5] = c.tfy[i]!; b[k + 6] = c.load[i]!; }
    this.at = (this.at + 1) % (this.buf.length / W); this.n = Math.min(this.n + 1, this.buf.length / W); }
  /** the last `secs` seconds as rows of named values, oldest first */
  last(secs = this.secs): Row[] { const m = Math.min(this.n, Math.round(secs * this.hz)), N = this.buf.length / W, out: Record<string, number>[] = [];
    for (let j = m; j > 0; j--) { const o = ((this.at - j + N) % N) * W, r: Record<string, number> = {}; for (let k = 0; k < W; k++) r[COLS[k]!] = this.buf[o + k]!; out.push(r); }
    return out as Row[]; }
  csv(secs = this.secs): string { return [COLS.join(','), ...this.last(secs).map(r => COLS.map(k => +r[k].toFixed(5)).join(','))].join('\n'); }
}

/** the overlay: a canvas over the corner of the page, drawn each frame while on */
export class TeleOverlay {
  readonly tele = new Telemetry(); on = false; private cv: HTMLCanvasElement | null = null;
  constructor(private host: HTMLElement) {
    let flag = false; try { flag = new URLSearchParams(location.search).has('telemetry'); } catch { /* no address */ } if (flag) this.toggle(true);
    addEventListener('keydown', e => { if (e.key !== 'F8') return; e.preventDefault(); if (e.shiftKey) this.save(); else this.toggle(); }); }
  toggle(v = !this.on): void { this.on = v; if (v && !this.cv) { const c = document.createElement('canvas'); c.style.cssText = 'position:fixed;left:8px;top:8px;width:300px;height:262px;z-index:60;pointer-events:none;border-radius:6px'; this.host.append(c); this.cv = c; }
    if (this.cv) this.cv.hidden = !v; }
  /** the CSV of the last `secs` seconds, handed to the browser as a file */
  save(secs = 20): void { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([this.tele.csv(secs)], { type: 'text/csv' })); a.download = `telemetry-${Date.now()}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }
  draw(c: Vehicle, input: number): void { if (!this.on || !this.cv) return; const cv = this.cv, d = Math.min(2, devicePixelRatio || 1), Wc = 300, Hc = 262;
    if (cv.width !== Wc * d) { cv.width = Wc * d; cv.height = Hc * d; } const g = cv.getContext('2d')!; g.setTransform(d, 0, 0, d, 0, 0);
    g.fillStyle = 'rgba(12,14,18,0.78)'; g.fillRect(0, 0, Wc, Hc); g.font = '11px ui-monospace,monospace'; g.fillStyle = '#e8e8e8';
    const deg = (r: number) => (r * 180 / Math.PI).toFixed(1).padStart(6), bf = betaFront(c), wh = (c.steerAt(0) + c.steerAt(1)) / 2;
    g.fillText(`${(c.speed * 3.6).toFixed(0).padStart(4)} km/h  yaw${deg(c.r)}°/s  β${deg(betaBody(c))}°`, 8, 15);
    g.fillText(`in ${input.toFixed(2).padStart(5)}  wheel${deg(wh)}°  βf${deg(bf)}°`, 8, 30);
    // the steering: ±35° across; the wheel (orange), the front axle's travel (blue), the input (white tick, as a share of the bar)
    { const x0 = 150, k = 130 / (35 * Math.PI / 180), y = 42; g.strokeStyle = '#666'; g.beginPath(); g.moveTo(x0 - 130, y); g.lineTo(x0 + 130, y); g.moveTo(x0, y - 6); g.lineTo(x0, y + 6); g.stroke();
      const mark = (v: number, col: string, h: number) => { g.fillStyle = col; g.fillRect(x0 - Math.max(-130, Math.min(130, v * k)) - 2, y - h, 4, 2 * h); };
      mark(bf, '#4aa3ff', 7); mark(wh, '#ff9a3c', 5); g.fillStyle = '#fff'; g.fillRect(x0 - input * 130 - 1, y + 7, 2, 5); }
    // each tyre's slip against its peak: angle (upper) and ratio (lower), 0..2 with the peak marked
    const names = ['FL', 'FR', 'RL', 'RR']; for (let i = 0; i < 4; i++) { const s = slipN(c, i), x = 8 + (i % 2) * 146, y = 62 + (i >> 1) * 34;
      g.fillStyle = '#bbb'; g.fillText(names[i]!, x, y + 10);
      const bar = (v: number, yy: number) => { const w = 110, a = Math.min(2, Math.abs(v)) / 2; g.fillStyle = '#333'; g.fillRect(x + 24, yy, w, 9); g.fillStyle = a < 0.3 ? '#5c5' : a < 0.5 ? '#ec4' : a < 0.8 ? '#f80' : '#f44'; g.fillRect(x + 24, yy, w * a, 9); g.fillStyle = '#fff'; g.fillRect(x + 24 + w / 2, yy - 1, 1, 11); };
      bar(s.a, y); bar(s.x, y + 12); }
    // the friction circles, front and rear: each wheel's force as a share of its grip (forward up, left to the left)
    for (let ax = 0; ax < 2; ax++) { const cx = 75 + ax * 150, cy = 188, R = 54; g.strokeStyle = '#777'; g.beginPath(); g.arc(cx, cy, R, 0, Math.PI * 2); g.moveTo(cx - R, cy); g.lineTo(cx + R, cy); g.moveTo(cx, cy - R); g.lineTo(cx, cy + R); g.stroke();
      g.fillStyle = '#bbb'; g.fillText(ax ? 'rear' : 'front', cx - R, cy - R + 4);
      for (let side = 0; side < 2; side++) { const i = ax * 2 + side, [fx, fy] = useOf(c, i); g.fillStyle = side ? '#ff6b6b' : '#6bd0ff'; g.beginPath(); g.arc(cx - fy * R, cy - fx * R, 4, 0, Math.PI * 2); g.fill(); } }
    g.fillStyle = '#888'; g.fillText('F8 끄기 · Shift+F8 CSV', 8, Hc - 6); }
}
