// The game's background music (docs/systems/154 §3): our own, made on the spot by a small step sequencer and a few
// synth voices (a kick, a snare, hats, a bass, chord stabs and pads, a plucked arpeggio, a lead) — no recordings, no
// borrowed tunes. Two loops and a sting: the menus' (a relaxed half-time groove in D major, 132 BPM), the drive's (a
// driving four-on-the-floor in A minor, 145 BPM, octave bass, pumping stabs, a lead line) and the results' short
// fanfare that falls back into the menus' loop. A context of its own (like the menus' blips, ui/kit/sound.ts), made
// only at a user's touch or key (phones' autoplay rules), suspended while the page is hidden. Off unless switched on
// (the settings' 배경 음악); its level apart from the engine's and the effects'; the race's start lights duck it.
// Cheap: notes are short-lived oscillators scheduled a quarter second ahead from a timer; one delay, one compressor.

export type MusicScene = 'menu' | 'race' | 'results' | 'off';
const mtof = (m: number) => 440 * 2 ** ((m - 69) / 12);

/** the voices on one context, into `out` */
class Kit {
  readonly bus: GainNode; readonly pump: GainNode; readonly send: GainNode; private noise: AudioBuffer;
  constructor(readonly c: BaseAudioContext, out: AudioNode) {
    this.bus = c.createGain(); this.bus.gain.value = 0.7; this.bus.connect(out);
    this.pump = c.createGain(); this.pump.connect(this.bus);   // the chords' bus, ducked by each kick (the pump)
    // the echo: a dotted eighth's delay, darkened as it repeats
    this.send = c.createGain(); const d = c.createDelay(1), fb = c.createGain(), lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 2600; fb.gain.value = 0.32;
    this.send.connect(d).connect(lp).connect(fb).connect(d); lp.connect(this.bus); this.delay = d;
    const n = c.createBuffer(1, c.sampleRate, c.sampleRate), x = n.getChannelData(0); let s = 7; for (let i = 0; i < x.length; i++) { s = (s * 16807) % 2147483647; x[i] = s / 1073741823.5 - 1; } this.noise = n; }
  delay: DelayNode;
  private env(t: number, peak: number, a: number, dur: number, rel: number): GainNode { const g = this.c.createGain(); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.setTargetAtTime(peak * 0.6, t + a, dur * 0.5); g.gain.setTargetAtTime(0, t + dur, rel); return g; }
  private osc(type: OscillatorType, f: number, t: number, end: number, detune = 0): OscillatorNode { const o = this.c.createOscillator(); o.type = type; o.frequency.value = f; o.detune.value = detune; o.start(t); o.stop(end); return o; }
  private hiss(t: number, end: number, rate = 1): AudioBufferSourceNode { const s = this.c.createBufferSource(); s.buffer = this.noise; s.playbackRate.value = rate; s.start(t, Math.random() * 0.5); s.stop(end); return s; }
  kick(t: number, v = 1, pump = 0.45): void { const o = this.osc('sine', 150, t, t + 0.45); o.frequency.setValueAtTime(150, t); o.frequency.exponentialRampToValueAtTime(46, t + 0.11);
    const g = this.c.createGain(); g.gain.setValueAtTime(0.95 * v, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.42); o.connect(g).connect(this.bus);
    const p = this.pump.gain; p.cancelScheduledValues(t); p.setValueAtTime(pump, t); p.linearRampToValueAtTime(1, t + 0.2); }
  snare(t: number, v = 1): void { const s = this.hiss(t, t + 0.25), f = this.c.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 2200; f.Q.value = 0.6; const g = this.c.createGain(); g.gain.setValueAtTime(0.42 * v, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.2); s.connect(f).connect(g).connect(this.bus);
    const o = this.osc('triangle', 210, t, t + 0.12); o.frequency.exponentialRampToValueAtTime(150, t + 0.08); const og = this.c.createGain(); og.gain.setValueAtTime(0.32 * v, t); og.gain.exponentialRampToValueAtTime(0.001, t + 0.1); o.connect(og).connect(this.bus);
    const sg = this.c.createGain(); sg.gain.value = 0.18; g.connect(sg).connect(this.send); }
  hat(t: number, v = 1, open = false): void { const len = open ? 0.22 : 0.045, s = this.hiss(t, t + len + 0.02, 1.3), f = this.c.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 7200;
    const g = this.c.createGain(); g.gain.setValueAtTime(0.16 * v, t); g.gain.exponentialRampToValueAtTime(0.001, t + len); s.connect(f).connect(g).connect(this.bus); }
  bass(t: number, m: number, dur: number, v = 1, bright = 1): void { const end = t + dur + 0.2, f = this.c.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = 5;
    f.frequency.setValueAtTime(300 + 1700 * bright, t); f.frequency.exponentialRampToValueAtTime(220 + 200 * bright, t + Math.min(0.18, dur));
    const g = this.env(t, 0.34 * v, 0.005, dur, 0.03); this.osc('sawtooth', mtof(m), t, end).connect(f); this.osc('square', mtof(m - 12), t, end).connect(g); f.connect(g).connect(this.bus); }
  /** a chord: two detuned saws a note through a lowpass, short (a stab) or held (a pad) */
  chord(t: number, ms: readonly number[], dur: number, v = 1, cut = 2400, pad = false): void { const end = t + dur + (pad ? 1.6 : 0.25), f = this.c.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = 1.2;
    f.frequency.setValueAtTime(cut * (pad ? 0.6 : 1.6), t); f.frequency.setTargetAtTime(cut * (pad ? 1 : 0.55), t, pad ? dur * 0.4 : 0.06);
    const g = this.env(t, (pad ? 0.05 : 0.07) * v, pad ? dur * 0.25 : 0.004, dur, pad ? 0.25 : 0.05);
    for (const m of ms) for (const d of [-9, 9]) this.osc('sawtooth', mtof(m), t, end, d).connect(f);
    f.connect(g).connect(this.pump); if (!pad) { const s = this.c.createGain(); s.gain.value = 0.25; g.connect(s).connect(this.send); } }
  /** a plucked note (the menus' arpeggio, the e-piano): a triangle and a soft sine an octave up, quick decay */
  pluck(t: number, m: number, v = 1, dur = 0.3): void { const g = this.c.createGain(); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.11 * v, t + 0.004); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
    this.osc('triangle', mtof(m), t, t + dur + 0.02).connect(g); const h = this.c.createGain(); h.gain.value = 0.3; this.osc('sine', mtof(m + 12), t, t + dur + 0.02).connect(h).connect(g);
    g.connect(this.pump); const s = this.c.createGain(); s.gain.value = 0.45; g.connect(s).connect(this.send); }
  /** the lead: a square and a saw a little apart, a touch of bend into the note */
  lead(t: number, m: number, dur: number, v = 1, soft = false): void { const end = t + dur + 0.4, f = this.c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = soft ? 1800 : 3600; f.Q.value = 0.8;
    const g = this.env(t, (soft ? 0.07 : 0.075) * v, 0.01, dur * 0.9, 0.06);
    for (const [type, det] of (soft ? [['triangle', 0], ['sine', 6]] : [['square', -6], ['sawtooth', 7]]) as [OscillatorType, number][]) { const o = this.osc(type, mtof(m), t, end, det); o.detune.setValueAtTime(det - 40, t); o.detune.linearRampToValueAtTime(det, t + 0.05); o.connect(f); }
    f.connect(g).connect(this.bus); const s = this.c.createGain(); s.gain.value = 0.35; g.connect(s).connect(this.send); }
}

/** a song: its tempo, bars a loop (and the bar it loops back to) and what each sixteenth plays */
interface Song { bpm: number; bars: number; loopTo: number; step(k: Kit, bar: number, s: number, t: number, sd: number): void }
// lead lines as [sixteenth, note, length] over their bars (our own tunes)
type Line = readonly (readonly [number, number, number])[];
const playLine = (line: Line, from: number, s: number, cb: (m: number, len: number) => void) => { for (const [at, m, len] of line) if (at === from + s) cb(m, len); };

// ---- the drive: A minor, 145 BPM ----
const RA = { Am: [57, 60, 64, 69], F: [57, 60, 65, 69], C: [55, 60, 64, 67], G: [55, 59, 62, 67], Em: [55, 59, 64, 67] } as const;
const R_ROOT = { Am: 45, F: 41, C: 48, G: 43, Em: 40 } as const;
type RC = keyof typeof RA;
const R_A: RC[] = ['Am', 'F', 'C', 'G'], R_B: RC[] = ['F', 'G', 'Em', 'Am'];
const LEAD_A: Line = [[0, 69, 2], [2, 72, 2], [4, 76, 3], [7, 74, 1], [8, 72, 2], [10, 74, 2], [12, 76, 4], [16, 77, 3], [19, 76, 1], [20, 72, 2], [22, 69, 2], [24, 72, 4], [28, 74, 2], [30, 72, 2],
  [32, 76, 2], [34, 79, 2], [36, 76, 3], [39, 74, 1], [40, 72, 2], [42, 74, 2], [44, 76, 2], [46, 79, 2], [48, 74, 4], [52, 71, 2], [54, 74, 2], [56, 79, 6]];
const LEAD_B: Line = [[0, 81, 3], [3, 79, 1], [4, 77, 2], [6, 76, 2], [8, 77, 4], [12, 72, 2], [14, 77, 2], [16, 79, 3], [19, 77, 1], [20, 76, 2], [22, 74, 2], [24, 71, 4], [28, 74, 2], [30, 79, 2],
  [32, 79, 2], [34, 76, 2], [36, 71, 2], [38, 76, 2], [40, 79, 3], [43, 81, 1], [44, 83, 4], [48, 84, 3], [51, 83, 1], [52, 81, 4], [56, 76, 2], [58, 81, 6]];
const RACE: Song = { bpm: 145, bars: 32, loopTo: 4, step(k, bar, s, t, sd) {
  // 0-3 the intro (drums and bass, the bass opening), 4-11 the stabs, 12-19 the lead, 20-27 the second part, 28-31 the break
  const part = bar < 4 ? 'intro' : bar < 12 ? 'a' : bar < 20 ? 'lead' : bar < 28 ? 'b' : 'break', chord: RC = part === 'b' ? R_B[bar % 4]! : part === 'break' ? (['F', 'G', 'F', 'G'] as RC[])[bar % 4]! : R_A[bar % 4]!;
  const fill = bar % 8 === 7 && s >= 12, last = bar === 31;
  if (part !== 'break') { if (s % 4 === 0) k.kick(t); if ((s === 4 || s === 12) && !fill) k.snare(t); if (fill) k.snare(t, 0.5 + 0.15 * (s - 12));
    if (part !== 'intro' || bar >= 2) k.hat(t, s % 4 === 2 ? 1 : s % 2 ? 0.35 : 0.55, s % 4 === 2); }
  else { if (bar >= 30 && s % 4 === 0) k.kick(t, 0.7); if (last) { if (s % 2 === 0 || s >= 8) k.snare(t, 0.3 + 0.045 * s); } else if (s % 2 === 0) k.hat(t, 0.4); }
  const root = R_ROOT[chord];
  if (part !== 'break' && s % 2 === 0) k.bass(t, root + (s % 4 === 2 ? 12 : 0), sd * 1.6, s % 4 === 2 ? 0.85 : 1, part === 'intro' ? (bar * 16 + s) / 64 : 1);
  if (part === 'break' && s === 0) k.chord(t, RA[chord], sd * 15, 0.9, 1800, true);
  if (part === 'break' && bar < 31) k.pluck(t, RA[chord][[0, 1, 2, 3, 2, 1, 3, 2][s % 8]!]! + 12, 0.5);
  if ((part === 'a' || part === 'lead' || part === 'b') && [0, 3, 6, 10, 12].includes(s)) k.chord(t, RA[chord], sd * 1.5, part === 'a' ? 1 : 0.7);
  if (part === 'lead') playLine(LEAD_A, (bar - 12) % 4 * 16, s, (m, len) => k.lead(t, m, len * sd));
  if (part === 'b') playLine(LEAD_B, (bar - 20) % 4 * 16, s, (m, len) => k.lead(t, m, len * sd, bar >= 24 ? 1.1 : 1));
} };

// ---- the menus: D major, 132 BPM, half time ----
const MC = [[62, 66, 69, 73], [59, 62, 66, 69], [55, 59, 62, 66], [57, 61, 64, 69], [62, 66, 69, 73], [54, 57, 61, 64], [55, 59, 62, 66], [57, 62, 64, 67]] as const;
const M_ROOT = [38, 35, 43, 45, 38, 42, 43, 45] as const;
const MENU_LINE: Line = [[0, 78, 4], [4, 81, 2], [6, 76, 6], [12, 74, 2], [14, 76, 2], [16, 78, 6], [22, 74, 2], [24, 71, 8],
  [32, 74, 2], [34, 76, 2], [36, 78, 4], [40, 79, 2], [42, 78, 2], [44, 76, 4], [48, 73, 4], [52, 76, 4], [56, 81, 8]];
const MENU: Song = { bpm: 132, bars: 16, loopTo: 0, step(k, bar, s, t, sd) {
  const c = MC[bar % 8]!, root = M_ROOT[bar % 8]!;
  if (s === 0 || s === 10) k.kick(t, 0.75, 0.8); if (s === 8) k.snare(t, 0.55); if (s % 2 === 0) k.hat(t, s % 4 === 2 ? 0.5 : 0.28, s === 14 && bar % 2 === 1); else k.hat(t, 0.12);
  if (s === 0) k.bass(t, root, sd * 5, 0.9, 0.35); if (s === 6) k.bass(t, root, sd * 2, 0.7, 0.3); if (s === 10) k.bass(t, root + 7, sd * 2, 0.7, 0.3); if (s === 13) k.bass(t, root + 12, sd * 2, 0.6, 0.3);
  if (s === 0 || s === 6) k.chord(t, c, sd * (s ? 9 : 6), 0.8, 1300, true);
  if (s % 2 === 0 || s === 15) k.pluck(t + (s % 4 === 2 ? sd * 0.12 : 0), c[[0, 2, 1, 3, 2, 0, 3, 1][(s >> 1) % 8]!]! + 12, s % 4 === 0 ? 0.7 : 0.45);
  if (bar >= 8) playLine(MENU_LINE, (bar - 8) % 4 * 16, s, (m, len) => k.lead(t, m, len * sd, 0.9, true));
} };

// ---- the results' sting: a rising run into a held major chord ----
const STING: Song = { bpm: 140, bars: 2, loopTo: -1, step(k, bar, s, t, sd) {
  if (bar === 0 && s < 8 && s % 2 === 0) k.lead(t, [69, 73, 76, 81][s / 2]!, sd * 2);
  if (bar === 0 && s === 8) { k.kick(t); k.chord(t, [69, 73, 76, 81], sd * 20, 1.2, 3000, true); k.lead(t, 85, sd * 12); k.bass(t, 45, sd * 12, 1, 0.6); k.hat(t, 1, true); }
  if (bar === 0 && s === 12) k.snare(t, 0.5);
} };

const SONGS: Record<Exclude<MusicScene, 'off'>, Song> = { menu: MENU, race: RACE, results: STING };

/** one song playing on a context: steps scheduled ahead of the clock */
class Player {
  readonly out: GainNode; readonly kit: Kit; private bar = 0; private s = 0; next: number; done = false;
  constructor(readonly c: BaseAudioContext, dest: AudioNode, readonly song: Song, at: number, fade = 0.4) {
    this.out = c.createGain(); this.out.gain.setValueAtTime(0, at); this.out.gain.linearRampToValueAtTime(1, at + fade); this.out.connect(dest);
    this.kit = new Kit(c, this.out); this.kit.delay.delayTime.value = 60 / song.bpm * 0.75; this.next = at + 0.02; }
  seek(bar: number): void { this.bar = bar; }
  /** schedule every step starting before `until` */
  run(until: number): void { const sd = 60 / this.song.bpm / 4;
    while (!this.done && this.next < until) { this.song.step(this.kit, this.bar, this.s, this.next, sd); this.next += sd;
      if (++this.s === 16) { this.s = 0; if (++this.bar >= this.song.bars) { if (this.song.loopTo < 0) this.done = true; else this.bar = this.song.loopTo; } } } }
  fadeOut(at: number, len = 0.6): void { this.out.gain.cancelScheduledValues(at); this.out.gain.setValueAtTime(this.out.gain.value, at); this.out.gain.linearRampToValueAtTime(0, at + len); this.done = true; setTimeout(() => this.out.disconnect(), (len + 1) * 1000); }
}

/** the music's chain on a context: the players into a compressor, the duck and the level */
function chain(c: BaseAudioContext): { duck: GainNode; level: GainNode; input: AudioNode } {
  const comp = c.createDynamicsCompressor(); comp.threshold.value = -16; comp.ratio.value = 4; comp.attack.value = 0.005; comp.release.value = 0.2;
  const duck = c.createGain(), level = c.createGain(); comp.connect(duck).connect(level).connect(c.destination); return { duck, level, input: comp }; }

/** a scene's music rendered into a (offline) context from its start for `dur` seconds (tools/tests: the pictures' and the clips' renders) */
export function renderMusic(c: BaseAudioContext, scene: Exclude<MusicScene, 'off'>, dur: number, fromBar = 0): void {
  const ch = chain(c); ch.level.gain.value = 0.8; let p = new Player(c, ch.input, SONGS[scene], 0, 0.05); p.seek(fromBar); p.run(dur);
  if (scene === 'results') { p = new Player(c, ch.input, MENU, p.next + 0.3, 1.5); p.run(dur); } }

// ---- the game's music (one at a time) ----
let ac: AudioContext | null = null, nodes: ReturnType<typeof chain> | null = null, player: Player | null = null, timer = 0, listening = false;
let want = { on: false, volume: 0.5 }, scene: MusicScene = 'off', duckK = 1, after: ReturnType<typeof setTimeout> | null = null;
const LEVEL = 0.55;   // the music's top level under the engine's master (0.7)
function tick(): void { if (!ac || !player) return; const until = ac.currentTime + 0.3; player.run(until);
  if (player.done && scene === 'results' && !after) { const at = player.next + 0.3; after = setTimeout(() => { after = null; if (scene === 'results' && ac && nodes) { player = new Player(ac, nodes.input, MENU, Math.max(ac.currentTime + 0.05, at), 1.5); } }, Math.max(0, (at - ac.currentTime - 0.3) * 1000)); } }
function start(): void { if (!ac || !nodes) return; if (player) player.fadeOut(ac.currentTime); player = null; if (after) { clearTimeout(after); after = null; }
  if (scene !== 'off' && want.on) player = new Player(ac, nodes.input, SONGS[scene], ac.currentTime + 0.08, scene === 'results' ? 0.02 : 0.8);
  if (!timer && player) timer = setInterval(tick, 60) as unknown as number; if (!player && timer) { clearInterval(timer); timer = 0; } tick(); }
/** made at the first touch or key after the music is wanted (autoplay rules) */
function wake(): void { if (!want.on || scene === 'off') return;
  if (!ac) { try { ac = new AudioContext(); nodes = chain(ac); nodes.level.gain.value = want.volume * LEVEL; nodes.duck.gain.value = duckK; start(); } catch { ac = null; return; } }
  if (ac.state !== 'running') void ac.resume().catch(() => {}); }
function listen(): void { if (listening || typeof window === 'undefined') return; listening = true;
  for (const ev of ['pointerdown', 'touchend', 'keydown'] as const) addEventListener(ev, wake, { capture: true, passive: true });
  document.addEventListener('visibilitychange', () => { if (!ac) return; if (document.hidden) void ac.suspend().catch(() => {}); else if (want.on) void ac.resume().catch(() => {}); }); }
/** the settings' 배경 음악: on or off, its level 0..1 */
export function setMusic(on: boolean, volume: number): void { const was = want.on; want = { on, volume: Math.max(0, Math.min(1, volume)) }; listen();
  if (nodes && ac) nodes.level.gain.setTargetAtTime(on ? want.volume * LEVEL : 0, ac.currentTime, 0.1);
  if (on !== was && ac) start(); if (on && (navigator as Navigator & { userActivation?: { isActive: boolean } }).userActivation?.isActive) wake(); }
/** what plays for the screen now: the menus' loop, the drive's, the results' sting (then the menus'), or nothing */
export function musicScene(s: MusicScene): void { if (s === scene) return; scene = s; listen(); if (duckK < 1) musicDuck(1);
  if (ac) start(); else if ((navigator as Navigator & { userActivation?: { hasBeenActive: boolean } }).userActivation?.hasBeenActive) wake(); }
/** the duck (1 = none): the race's start lights take the music down to hear the beeps, the go brings it back */
export function musicDuck(k: number): void { duckK = Math.max(0, Math.min(1, k)); if (ac && nodes) nodes.duck.gain.setTargetAtTime(duckK, ac.currentTime, duckK < 1 ? 0.08 : 0.6); }
