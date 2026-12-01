// The picture's resolution following the frame time (docs/systems/151): the low quality tier's drive draws its picture
// at a scale of the window's pixels (1 down to `min`), lowered a step when the frames run long for a while and raised a
// step when they run short for longer. A drop that did not shorten the frames (a phone held to 30 frames a second by
// its battery saver, a slow CPU) is taken back and the scale held there, so the picture does not soften for nothing.
export interface DynResOpts { /** the lowest scale */ min: number; /** a step */ step: number; /** too slow above this frame time (ms) */ slowMs: number; /** fast enough below this (ms) */ fastMs: number;
  /** how long (s) the frames must stay slow before a drop, fast before a rise */ slowFor: number; fastFor: number }
export const DYNRES_DEFAULT: DynResOpts = { min: 0.6, step: 0.1, slowMs: 24, fastMs: 15, slowFor: 1.5, fastFor: 4 };

export class DynRes {
  /** the scale now (1: the window's pixels) */ scale = 1;
  /** the frame time smoothed (ms) */ ms = 16.7;
  private slow = 0; private fast = 0; private probe: { from: number; ms: number; t: number } | null = null; private ceil = 1;
  constructor(private o: DynResOpts = DYNRES_DEFAULT) {}
  /** one frame's interval (ms); true when the scale changed */
  step(dtMs: number): boolean { if (!(dtMs > 0) || dtMs > 250) return false;   // a stall (a tab away, a load): not the GPU's pace
    this.ms += (dtMs - this.ms) * 0.08; const dt = dtMs / 1000, o = this.o;
    // a drop being judged: after a second at the new scale, kept only if the frames got shorter by a tenth
    if (this.probe) { this.probe.t += dt; if (this.probe.t < 1) return false; const p = this.probe; this.probe = null;
      if (this.ms > p.ms * 0.9) { this.scale = p.from; this.ceil = p.from; this.slow = 0; this.fast = 0; this.held = true; return true; } }
    this.slow = this.ms > o.slowMs ? this.slow + dt : 0; this.fast = this.ms < o.fastMs ? this.fast + dt : 0;
    if (!this.held && this.slow > o.slowFor && this.scale > o.min + 1e-6) { this.probe = { from: this.scale, ms: this.ms, t: 0 }; this.scale = Math.max(o.min, +(this.scale - o.step).toFixed(2)); this.slow = 0; return true; }
    if (this.fast > o.fastFor && this.scale < this.ceil - 1e-6) { this.scale = Math.min(this.ceil, +(this.scale + o.step).toFixed(2)); this.fast = 0; return true; }
    return false; }
  /** a drop was taken back: the scale is held (until reset) */ held = false;
  /** start again at full scale (a new screen, a new tier) */
  reset(): void { this.scale = 1; this.ceil = 1; this.slow = 0; this.fast = 0; this.probe = null; this.held = false; this.ms = 16.7; }
}
