// The test drive's sounds (review 87, a first pass: synthesised, to be replaced by recordings later). The engine by its
// kind: the firing note (revs x cylinders / 2) as a pulse rich in harmonics, its tone opening with the throttle; a four
// beats unevenly and buzzes, a six is smoother, an eight burbles; overhead valves tick (tappets at the camshaft's
// speed), side valves less, a Knight sleeve-valve engine hardly at all (its famous quiet); a supercharger whines; the
// exhaust crackles on the overrun. Tyres squeal by their slip, the wind rises with speed. Around the track: the crowd by
// the paddock and stands, birds over the grass, now and then a train on the line beside the Railway Straight; knocks,
// gear changes, a blown engine. Opponents' engines by their distance, left and right as they sit on the screen.
// Alpha 0.12 (M2): a designed engine's voice follows its design (designVoice): the cylinders, the banks' firing (an
// in-line engine's even, buzzing note; a cross-plane V8's burble; a flat engine's unequal-header rumble; a V12's smooth
// high wail), the turbos' whoosh and whistle with a blow-off when the throttle shuts, the induction roar of a throttle a
// cylinder; the engine designer revs it on its stand (no tyres, no wind, no surroundings: Sound's `scene` off).
// Each firing a little different from the last (docs/systems/128 §5): the idle's boil and burble, the exhaust's low
// body and puffs, a low gurgle on the lift-off.
import type { Design } from '../core/design';
import { musicDuck } from './kit/music';
export interface EngineVoiceSpec { cylinders: number; kind: 'sv' | 'ohv' | 'sleeve'; supercharged: boolean;
  /** a designed engine's (alpha 0.12; the period cars leave these out and sound as before): how its banks stand and
   *  their angle, its turbos, a throttle a cylinder, its red line */
  banks?: 'I' | 'V' | 'flat'; bankDeg?: number; turbos?: number; itb?: boolean; redline?: number;
  /** the intake's own roar under load, 0..1 (a throttle a cylinder 1; a tuned variable-length intake on a twin-cam four,
   *  the raspy induction note of a small revvy engine, 0.6 (a bigger engine's long runners in a plenum: none); a single
   *  throttle into a plenum or turbos, none) */ induction?: number }
/** a voice's identity: two specs with the same key sound the same (Sound.voice rebuilds a voice whose spec changed) */
export const voiceKey = (s: EngineVoiceSpec): string => [s.cylinders, s.kind, s.supercharged ? 1 : 0, s.banks ?? '', s.bankDeg ?? '', s.turbos ?? '', s.itb ? 1 : 0, s.redline ?? '', s.induction ?? ''].join('|');
/** a designed engine's voice (pure) */
export function designVoice(e: Pick<Design['engine'], 'layout' | 'turbo' | 'intake' | 'redline'>): EngineVoiceSpec {
  const n = +e.layout.replace(/\D/g, '') || 6, banks = e.layout[0] === 'I' ? 'I' : e.layout[0] === 'F' ? 'flat' : 'V';
  return { cylinders: n, kind: 'ohv', supercharged: false, banks, bankDeg: banks === 'I' ? 0 : banks === 'flat' ? 180 : n === 8 || n === 6 ? 90 : n === 10 ? 72 : 60, turbos: e.turbo, itb: e.intake === 'itb', redline: e.redline,
    induction: e.turbo ? 0 : e.intake === 'itb' ? 1 : e.intake === 'variable' && n <= 4 ? 0.6 : 0 }; }
/** what the voice is made of, worked out from its spec (pure: the tests read it): the firing note's harmonics' fall (a
 *  higher exponent, a rounder, smoother note), the even harmonics' weight, the half-order beat's depth (an uneven firing:
 *  the cross-plane V8's burble, a flat engine's rumble), the crank's sub-note, the tone's brightness, and the turbos'
 *  whoosh and whistle and the induction roar (0 when there are none) */
export interface VoiceCharacter { fall: number; even: number; beat: number; sub: number; bright: number; whoosh: number; whistle: number; roar: number }
export function voiceCharacter(s: EngineVoiceSpec): VoiceCharacter {
  const cyl = s.cylinders, old = { fall: cyl >= 8 ? 1.1 : cyl >= 6 ? 0.95 : 0.8, even: cyl === 4 ? 0.8 : 0.6, beat: cyl === 4 ? 0.35 : cyl === 6 ? 0.15 : 0.08, sub: cyl >= 8 ? 0.5 : 0.3, bright: 1 };
  if (!s.banks) return { ...old, whoosh: 0, whistle: 0, roar: 0 };
  const t = Math.max(0, s.turbos ?? 0), boosted = t > 0 ? 1 : 0;
  let c = old;
  if (s.banks === 'I') c = { ...old, fall: cyl >= 6 ? 0.9 : 0.75, even: cyl === 4 ? 0.85 : 0.55, beat: cyl === 4 ? 0.3 : 0.06, bright: 1.15 };              // even firing: a straight six the smoothest, a four buzzes
  else if (s.banks === 'flat') c = { ...old, fall: 0.85, even: 0.75, beat: cyl === 4 ? 0.42 : 0.24, sub: 0.55, bright: 0.8 };                        // unequal headers: the rumble, a duller tone
  else if (cyl === 8) c = { ...old, fall: 1.0, even: 0.7, beat: (s.bankDeg ?? 90) === 90 ? 0.26 : 0.1, sub: 0.55 };                                  // the cross-plane burble
  else if (cyl >= 10) c = { ...old, fall: cyl === 12 ? 1.25 : 1.15, even: 0.5, beat: cyl === 12 ? 0.04 : 0.07, sub: 0.35, bright: 1.25 };          // the V12's wail, the V10's scream
  else c = { ...old, fall: 0.95, beat: (s.bankDeg ?? 90) === 90 ? 0.18 : 0.12 };
  // turbos muffle the exhaust (the turbines in its way): less bright, and their own sounds
  return { ...c, bright: c.bright * (boosted ? 0.8 : 1), whoosh: boosted * Math.min(1, 0.5 + 0.15 * t), whistle: boosted * (t >= 3 ? 0.7 : 1), roar: s.itb ? 1 : boosted ? 0 : s.induction ?? 0 }; }
export class Sound {
  ctx: AudioContext; master: GainNode; private noise: AudioBuffer; private voices = new Map<unknown, Voice>(); private amb: Ambience;
  private squeal: Squeal[]; private wind: { g: GainNode; f: BiquadFilterNode }; private cabinWind: { g: GainNode; f: BiquadFilterNode }; private others: Squeal; private road: Road; private brakes: Brakes;
  /** the drive's effects (the road, the kerbs, the wind, the tyres, the brakes: docs/systems/128) on their own level under the master */
  fx: GainNode;
  /** `scene` false: no surroundings (the engine designer's stand: no breeze under the engine) */
  constructor(o: { scene?: boolean } = {}) { this.ctx = new AudioContext(); this.master = this.ctx.createGain(); this.master.gain.value = 0.7; this.master.connect(this.ctx.destination);
    const n = this.ctx.createBuffer(1, this.ctx.sampleRate * 2, this.ctx.sampleRate), d = n.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; this.noise = n;
    this.fx = this.ctx.createGain(); this.fx.gain.value = 0.8; this.fx.connect(this.master);
    this.squeal = [new Squeal(this, -0.6), new Squeal(this, 0.6), new Squeal(this, -0.4), new Squeal(this, 0.4)]; this.others = new Squeal(this, 0); this.wind = this.band(420, 0.7, 'lowpass', this.fx); this.cabinWind = this.band(1900, 6, 'bandpass', this.fx);
    this.road = new Road(this); this.brakes = new Brakes(this); this.amb = new Ambience(this); if (o.scene === false) this.amb.quiet(); }
  /** a looping noise through a filter, silent until set */
  band(freq: number, q: number, type: BiquadFilterType, out: AudioNode = this.master): { g: GainNode; f: BiquadFilterNode } { const s = this.ctx.createBufferSource(); s.buffer = this.noise; s.loop = true; s.playbackRate.value = 0.8 + Math.random() * 0.4;
    const f = this.ctx.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q; const g = this.ctx.createGain(); g.gain.value = 0; s.connect(f).connect(g).connect(out); s.start(); return { g, f }; }
  get noiseBuffer(): AudioBuffer { return this.noise; }
  /** the squeal's partial: a whine with a little edge (the second and third harmonics low), shared by every tyre */
  get squealWave(): PeriodicWave { return this.sqWave ??= this.ctx.createPeriodicWave(new Float32Array([0, 0, 0, 0, 0]), new Float32Array([0, 1, 0.22, 0.09, 0.03])); }
  private sqWave: PeriodicWave | null = null; private othersSkid: Skid = { amount: 0, kind: 'side', load: 1 };
  /** the voice kept under `key`, made anew when its engine changed (the player's car swapped between drives: the last
   *  car's voice must not carry over to the next) */
  voice(key: unknown, spec: EngineVoiceSpec): Voice { let v = this.voices.get(key);
    if (v && v.key !== voiceKey(spec)) { v.stop(); v = undefined; }
    if (!v) { v = new Voice(this, spec); this.voices.set(key, v); } return v; }
  dropVoices(keep: Set<unknown>): void { for (const [k, v] of this.voices) if (!keep.has(k)) { v.stop(); this.voices.delete(k); } }
  /** the player's car each frame (docs/systems/128): each wheel's tyre (fl, fr, rl, rr) and what it runs on, the wind
   *  (inside the cabin: duller, quieter, a seal's whistle), the brakes; and the surroundings by where on the track */
  update(o: DriveSound): void { const t = this.ctx.currentTime, v = o.speed;
    for (let i = 0; i < 4; i++) { const w = o.wheels[i]; if (w) this.squeal[i]!.set(w.skid, w.surface, v); } this.others.set(this.othersSkid.amount === o.others ? this.othersSkid : (this.othersSkid.amount = o.others, this.othersSkid), 'asphalt', 20);
    this.road.update(o.wheels.map(w => w.surface), v);
    const w = Math.min(0.45, (v / 60) ** 2 * 0.45) * (o.inside ? 0.5 : 1); this.wind.g.gain.setTargetAtTime(w, t, 0.2); this.wind.f.frequency.setTargetAtTime((300 + v * 6) * (o.inside ? 0.55 : 1), t, 0.2);
    this.cabinWind.g.gain.setTargetAtTime(o.inside ? Math.min(0.035, Math.max(0, (v - 20) / 40) ** 2 * 0.035) : 0, t, 0.3); this.cabinWind.f.frequency.setTargetAtTime(1500 + v * 12, t, 0.3);
    this.brakes.update(o.brake, v, o.abs);
    this.amb.update(o.where, v); }
  /** the effects' level (the settings' 효과음), 0..1 */
  set fxVolume(v: number) { this.fx.gain.value = Math.max(0, Math.min(1, v)); }
  /** the train's nearness, 0..1 */
  set train(v: number) { this.amb.trainNear = v; }
  /** one-off: a knock, a gear change, a bang */
  hit(kind: 'knock' | 'shift' | 'bang' | 'thud' | 'joint' | 'catch', strength = 1): void { const c = this.ctx, t = c.currentTime, s = c.createBufferSource(); s.buffer = this.noise; s.playbackRate.value = kind === 'bang' ? 0.5 : 1;
    const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = kind === 'shift' ? 1800 : kind === 'bang' ? 900 : kind === 'joint' ? 260 : kind === 'catch' ? 320 : 400; const g = c.createGain(); const dur = kind === 'bang' ? 0.9 : kind === 'shift' ? 0.06 : kind === 'joint' ? 0.05 : kind === 'catch' ? 0.3 : 0.18;   /* catch: the engine's first firing (docs/systems/110 G1), a soft low cough */
    g.gain.setValueAtTime(Math.min(1, (kind === 'bang' ? 0.9 : kind === 'shift' ? 0.25 : kind === 'joint' ? 0.12 : kind === 'catch' ? 0.45 : 0.6) * strength), t); g.gain.exponentialRampToValueAtTime(0.001, t + dur); s.connect(f).connect(g).connect(kind === 'joint' || kind === 'thud' ? this.fx : this.master); s.start(t); s.stop(t + dur + 0.05); }
  /** the race's cues (docs/systems/142 item 4): a start light's beep, the go's high one, a place won (two rising notes) or
   *  lost (one falling), the last lap's bell, the finish's three-note fanfare. Plain tones, through the master gain */
  cue(kind: 'beep' | 'go' | 'up' | 'down' | 'bell' | 'finish'): void { const c = this.ctx, t = c.currentTime;
    const tone = (at: number, f: number, dur: number, vol: number, type: OscillatorType = 'square', f1 = f) => { const o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f, t + at); if (f1 !== f) o.frequency.exponentialRampToValueAtTime(f1, t + at + dur);
      g.gain.setValueAtTime(0, t + at); g.gain.linearRampToValueAtTime(vol, t + at + 0.008); g.gain.setValueAtTime(vol, t + at + dur * 0.7); g.gain.exponentialRampToValueAtTime(0.001, t + at + dur); o.connect(g).connect(this.master); o.start(t + at); o.stop(t + at + dur + 0.05); };
    if (kind === 'beep' || kind === 'go') musicDuck(kind === 'beep' ? 0.35 : 1);   // the start lights over the music (docs/systems/154 §3)
    if (kind === 'beep') tone(0, 660, 0.22, 0.12);
    else if (kind === 'go') tone(0, 1320, 0.55, 0.14);
    else if (kind === 'up') { tone(0, 880, 0.08, 0.08, 'triangle'); tone(0.08, 1175, 0.12, 0.08, 'triangle'); }
    else if (kind === 'down') tone(0, 520, 0.18, 0.07, 'triangle', 390);
    else if (kind === 'bell') for (const [f, v] of [[1046, 0.12], [2093, 0.05], [3140, 0.03]] as const) { tone(0, f, 1.6, v, 'sine'); tone(0.45, f, 1.4, v * 0.8, 'sine'); }
    else { tone(0, 784, 0.16, 0.1, 'triangle'); tone(0.17, 988, 0.16, 0.1, 'triangle'); tone(0.34, 1175, 0.6, 0.12, 'triangle'); } }
  /** timber breaking: a thump, then a run of cracks and splinters, the bits landing */
  crash(strength = 1): void { const c = this.ctx, t = c.currentTime, burst = (at: number, f: number, q: number, dur: number, vol: number, type: BiquadFilterType = 'bandpass') => { const s = c.createBufferSource(); s.buffer = this.noise; s.playbackRate.value = 0.7 + Math.random() * 0.6;
      const fl = c.createBiquadFilter(); fl.type = type; fl.frequency.value = f; fl.Q.value = q; const g = c.createGain(); g.gain.setValueAtTime(0, t + at); g.gain.linearRampToValueAtTime(vol, t + at + 0.004); g.gain.exponentialRampToValueAtTime(0.001, t + at + dur); s.connect(fl).connect(g).connect(this.master); s.start(t + at); s.stop(t + at + dur + 0.05); };
    const v = Math.min(1.3, strength); burst(0, 180, 0.7, 0.25, 0.9 * v, 'lowpass');                         // the blow
    for (let k = 0; k < 7; k++) burst(0.01 + Math.random() * 0.12, 1800 + Math.random() * 2600, 3, 0.04 + Math.random() * 0.05, 0.5 * v);   // the timber cracking
    for (let k = 0; k < 6; k++) burst(0.35 + Math.random() * 0.9, 900 + Math.random() * 900, 4, 0.03, 0.18 * v); }   // pieces landing
  set volume(v: number) { this.master.gain.value = v; }
  close(): void { void this.ctx.close(); }
}
/** a skid: 0..1 (as the marks), how: sliding sideways (a high squeal), locked under brakes (a low groan), spinning (rough) */
export interface Skid { amount: number; kind: 'side' | 'lock' | 'spin'; load: number; /** the scrub below the squeal, 0..1 (the slip from 0.6 of its tyre's peak up to it, ui/gripcue.ts) */ scrub?: number; /** a front wheel's (docs/systems/131: a lower, duller scrub and squeal than the rear's) */ front?: boolean }
/** what a wheel runs on (docs/systems/128): the track's own surface (concrete with its joints, or asphalt), the kerb, gravel, grass; or nothing (in the air) */
export type RoadKind = 'concrete' | 'asphalt' | 'kerb' | 'gravel' | 'grass' | 'air';
export interface DriveSound { wheels: { skid: Skid; surface: RoadKind }[]; others: number; speed: number; /** heard from the cabin */ inside: boolean;
  /** the brake pedal 0..1, the ABS working now */ brake: number; abs: boolean; where: { piece: string; s: number; startDist: number } }
/** the mix of each surface's noise for the wheels on it at a speed (pure: the tests read it): 0..1 each */
export function roadMix(wheels: readonly RoadKind[], speed: number): Record<Exclude<RoadKind, 'air'>, number> & { kerbL: number; kerbR: number } {
  const n = (k: RoadKind) => wheels.filter(w => w === k).length / 4, v = Math.min(1, speed / 40), lo = Math.min(1, speed / 3);
  const side = (a: number, b: number) => ((wheels[a] === 'kerb' ? 1 : 0) + (wheels[b] === 'kerb' ? 1 : 0)) / 2;
  return { concrete: n('concrete') * v * lo, asphalt: n('asphalt') * v * lo, gravel: n('gravel') * Math.min(1, speed / 15), grass: n('grass') * Math.min(1, speed / 25), kerb: n('kerb') * lo, kerbL: side(0, 2) * lo, kerbR: side(1, 3) * lo }; }
/** the road under the car (docs/systems/128): a looped noise a surface, each as loud as its wheels' share and the speed;
 *  the kerbs a rumble each side, beating at the speed over the kerb's stripes (a metre a stripe) */
class Road { private b: Record<'concrete' | 'concreteLo' | 'asphalt' | 'gravel' | 'grass', { g: GainNode; f: BiquadFilterNode }>; private kerb: { g: GainNode; lfo: OscillatorNode; d: GainNode }[]; private grainAt = 0;
  constructor(readonly snd: Sound) { const B = (f: number, q: number, t: BiquadFilterType) => snd.band(f, q, t, snd.fx);
    this.b = { concrete: B(650, 0.7, 'lowpass'), concreteLo: B(140, 0.9, 'lowpass'), asphalt: B(380, 0.6, 'lowpass'), gravel: B(2400, 0.9, 'bandpass'), grass: B(110, 0.8, 'lowpass') };
    this.kerb = [-0.5, 0.5].map(pan => { const c = snd.ctx, p = c.createStereoPanner(); p.pan.value = pan; p.connect(snd.fx); const n = snd.band(260, 1, 'lowpass', p), lfo = c.createOscillator(), d = c.createGain(); lfo.type = 'square'; d.gain.value = 0; lfo.connect(d).connect(n.g.gain); lfo.start(); return { g: n.g, lfo, d }; }); }
  update(w: readonly RoadKind[], speed: number): void { const t = this.snd.ctx.currentTime, m = roadMix(w, speed), set = (k: keyof Road['b'], v: number) => this.b[k].g.gain.setTargetAtTime(v, t, 0.08);
    set('concrete', m.concrete * 0.12); set('concreteLo', m.concrete * 0.1); set('asphalt', m.asphalt * 0.08); set('gravel', m.gravel * 0.16); set('grass', Math.min(0.4, m.grass * 0.4));
    this.b.concrete.f.frequency.setTargetAtTime(400 + speed * 8, t, 0.2); this.b.gravel.f.frequency.setTargetAtTime(1600 + speed * 40, t, 0.2);
    // gravel's stones: grains flicked against the floor, as many as the speed
    if (m.gravel > 0.05 && t > this.grainAt) { this.grainAt = t + 0.02 + Math.random() * 0.12 / (0.2 + m.gravel); this.snd.hit('joint', 0.3 + 0.5 * m.gravel); }
    // the kerbs: each side's rumble half on, half off, at the stripes' rate
    [m.kerbL, m.kerbR].forEach((k, i) => { const K = this.kerb[i]!, a = k * 0.22; K.lfo.frequency.setTargetAtTime(Math.max(2, speed / 1.0), t, 0.05); K.g.gain.setTargetAtTime(a / 2, t, 0.03); K.d.gain.setTargetAtTime(a / 2, t, 0.03); }); } }
/** the brakes (docs/systems/128): a pad's thin squeal braking gently to a stop at walking speed; the ABS's pump chattering
 *  while it works (the locked wheel itself is the tyre's groan, Squeal's 'lock') */
class Brakes { private o: OscillatorNode; private g: GainNode; private wob: OscillatorNode; private wobD: GainNode; private abs: { g: GainNode; lfo: OscillatorNode; d: GainNode };
  constructor(readonly snd: Sound) { const c = snd.ctx; this.g = c.createGain(); this.g.gain.value = 0; this.g.connect(snd.fx); this.o = c.createOscillator(); this.o.type = 'sine'; this.o.frequency.value = 3300; this.o.connect(this.g);
    this.wob = c.createOscillator(); this.wob.frequency.value = 6; this.wobD = c.createGain(); this.wobD.gain.value = 40; this.wob.connect(this.wobD).connect(this.o.frequency); this.o.start(); this.wob.start();
    const n = snd.band(170, 1.5, 'bandpass', snd.fx), lfo = c.createOscillator(), d = c.createGain(); lfo.type = 'square'; lfo.frequency.value = 14; d.gain.value = 0; lfo.connect(d).connect(n.g.gain); lfo.start(); this.abs = { g: n.g, lfo, d }; }
  update(brake: number, speed: number, abs: boolean): void { const t = this.snd.ctx.currentTime, sq = brake > 0.12 && speed > 0.3 && speed < 5 ? 0.025 * Math.min(1, brake * 2) * (1 - speed / 5) : 0;
    this.g.gain.setTargetAtTime(sq, t, 0.08); this.o.frequency.setTargetAtTime(3100 + speed * 120, t, 0.1);
    const a = abs && speed > 2 ? 0.07 : 0; this.abs.g.gain.setTargetAtTime(a / 2, t, 0.02); this.abs.d.gain.setTargetAtTime(a / 2, t, 0.02); } }
/** the tyre's voice for a wheel (docs/systems/154 §4, pure: the tests read it; `out` reused so a frame makes nothing):
 *  a squeal's pitch (Hz), its loudness, its second partial's share, the narrow noise round it (roughness), its warble
 *  (cents) and flutter (0..1), the broadband scrub under it and that scrub's centre, the onset's and the release's time
 *  constants (s). Light cornering: a soft whine coming in slowly with the slip; a drift (a rear sliding sideways for a
 *  while): lower, rougher, more scrub (the smoke's hiss), less of the clean tone; a locked wheel: a sharp, steady, high
 *  screech falling with the speed; a spinning one: rough and low. A kerb chops it rougher and quieter; gravel, grass and
 *  the air: none (the road's own rumble, Road). Crawling wheels hardly squeal */
export interface SquealVoice { f: number; tone: number; part2: number; rough: number; warble: number; flutter: number; scrub: number; scrubF: number; attack: number; release: number }
const c01 = (x: number) => x < 0 ? 0 : x > 1 ? 1 : x;
export function squealVoice(k: Skid, surface: RoadKind, speed: number, held: number, out: SquealVoice = { f: 0, tone: 0, part2: 0, rough: 0, warble: 0, flutter: 0, scrub: 0, scrubF: 0, attack: 0, release: 0 }): SquealVoice {
  const a = c01(k.amount), load = Math.min(1.5, Math.max(0, k.load)), front = !!k.front, kerb = surface === 'kerb', loose = surface === 'gravel' || surface === 'grass' || surface === 'air';
  const crawl = k.kind === 'spin' ? 1 : c01((speed - 1) / 6), pre = (k.scrub ?? 0) * (loose ? 0 : 1);
  const drift = k.kind === 'side' && !front ? c01((a - 0.25) / 0.45) * c01(held / 0.7) : 0;
  let f: number, tone: number, part2: number, rough: number, warble: number, scrub: number, scrubF: number;
  if (k.kind === 'lock') { f = Math.min(1500, 820 + 20 * speed) + 110 * load; tone = 0.11; part2 = 0.18; rough = 0.12; warble = 12; scrub = 0.05; scrubF = 1900; }
  else if (k.kind === 'spin') { f = 560 + 220 * a + 60 * load; tone = 0.09; part2 = 0.35; rough = 0.85; warble = 55; scrub = 0.16; scrubF = 1100; }
  else { f = (720 + 420 * a + 130 * load + 2.5 * speed) * (front ? 0.86 : 1) * (1 - 0.3 * drift); tone = (front ? 0.15 : 0.18) * (1 - 0.45 * drift); part2 = 0.25 + 0.25 * drift; rough = 0.22 + 0.5 * drift; warble = 18 + 30 * a + 25 * drift; scrub = 0.025 + 0.13 * drift; scrubF = front ? 750 : 1500 - 400 * drift; }
  if (kerb) { f *= 0.9; tone *= 0.55; rough = Math.min(1, rough + 0.4); scrub *= 1.5; }
  const amt = loose ? 0 : a ** 1.4 * crawl;   // a soft onset: the first of the slip is a whisper
  out.f = Math.max(380, Math.min(1700, f)); out.tone = amt * tone; out.part2 = part2; out.rough = rough; out.warble = warble; out.flutter = 0.18 + 0.3 * rough;
  out.scrub = Math.min(0.1, amt * scrub + pre * (front ? 0.075 : 0.06) * (1 - a)); out.scrubF = a > 0.02 ? scrubF : (front ? 520 + 220 * load : (700 + 300 * load) * 1.1);
  out.attack = k.kind === 'lock' ? 0.015 : 0.05 + 0.07 * (1 - a); out.release = 0.08 + 0.1 * drift; return out; }
/** one wheel's tyre noise, panned to its corner: two detuned partials of a whine (sharing one random warble on their
 *  pitch and a flutter on their loudness), a narrow noise band round them for the roughness, and a broadband scrub. One
 *  slow noise drives the warble (no fixed-rate vibrato); a locked wheel's onset starts the pitch a little high, the chirp */
class Squeal { private o1: OscillatorNode; private o2: OscillatorNode; private p2: GainNode; private am: GainNode; private g: GainNode; private rough: { g: GainNode; f: BiquadFilterNode }; private scrub: { g: GainNode; f: BiquadFilterNode };
  private det: GainNode; private flut: GainNode; private v: SquealVoice = squealVoice({ amount: 0, kind: 'side', load: 0 }, 'asphalt', 0, 0); private held = 0; private last = 0; private kind: Skid['kind'] = 'side'; private on = false;
  constructor(readonly snd: Sound, pan: number) { const c = snd.ctx, p = c.createStereoPanner(); p.pan.value = pan; p.connect(snd.fx);
    this.g = c.createGain(); this.g.gain.value = 0; this.g.connect(p); this.am = c.createGain(); this.am.connect(this.g);
    this.o1 = c.createOscillator(); this.o1.setPeriodicWave(snd.squealWave); this.o1.connect(this.am);
    this.o2 = c.createOscillator(); this.o2.setPeriodicWave(snd.squealWave); this.p2 = c.createGain(); this.p2.gain.value = 0.25; this.o2.connect(this.p2).connect(this.am);
    this.rough = snd.band(900, 9, 'bandpass', this.am); this.rough.g.gain.value = 0;
    // the warble: the noise played very slowly and smoothed, a random wander of a few hertz
    const w = c.createBufferSource(); w.buffer = snd.noiseBuffer; w.loop = true; w.playbackRate.value = 0.025 + Math.random() * 0.01; w.loopStart = Math.random();
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 11; lp.Q.value = 0.6; w.connect(lp);
    this.det = c.createGain(); this.det.gain.value = 0; lp.connect(this.det); this.det.connect(this.o1.detune); this.det.connect(this.o2.detune);
    this.flut = c.createGain(); this.flut.gain.value = 0; lp.connect(this.flut).connect(this.am.gain);
    this.scrub = snd.band(900, 0.9, 'bandpass', p); this.o1.start(); this.o2.start(); w.start(); }
  set(k: Skid, surface: RoadKind = 'asphalt', speed = 20): void { const t = this.snd.ctx.currentTime, dt = Math.min(0.1, Math.max(0, t - this.last)); this.last = t;
    this.held = k.amount > 0.2 && k.kind === 'side' ? this.held + dt : Math.max(0, this.held - 2 * dt);
    const v = squealVoice(k, surface, speed, this.held, this.v), on = v.tone > 0.002, T = on ? v.attack : v.release;
    if (on && k.kind === 'lock' && (!this.on || this.kind !== 'lock')) { this.o1.frequency.setValueAtTime(v.f * 1.3, t); this.o2.frequency.setValueAtTime(v.f * 1.3 * 1.47, t); }   // the lock's chirp: in high, settling
    this.on = on; this.kind = k.kind;
    this.o1.frequency.setTargetAtTime(v.f, t, 0.05); this.o2.frequency.setTargetAtTime(v.f * 1.47, t, 0.05); this.p2.gain.setTargetAtTime(v.part2, t, 0.1);
    this.rough.f.frequency.setTargetAtTime(v.f * 1.05, t, 0.05); this.rough.g.gain.setTargetAtTime(v.rough * 10, t, 0.08);
    // the warble's noise is about 0.1 rms: its depth in cents, the flutter in the loudness's share
    this.det.gain.setTargetAtTime(v.warble * 9, t, 0.1); this.flut.gain.setTargetAtTime(v.flutter * 3, t, 0.1);
    this.g.gain.setTargetAtTime(v.tone, t, T); this.scrub.g.gain.setTargetAtTime(v.scrub, t, on ? 0.05 : 0.08); this.scrub.f.frequency.setTargetAtTime(v.scrubF, t, 0.1); } }
/** the engine's burble (docs/systems/128 §5, pure: the tests read it): how much each firing differs from the last (a
 *  random share, strongest at idle), the firings' own fixed unevenness over a cycle (a cross-plane V8's bank-to-bank
 *  lope, a flat engine's unequal headers; all 1 = even), their timing's wander (cents), the exhaust's puffs of noise
 *  under the note, the exhaust's body resonance (Hz, dB), the crank's half-order weight added at low load, the slow
 *  2-8 Hz wobble's depth */
export interface VoiceBurble { burble: number; pattern: number[]; jitter: number; puff: number; body: number; bodyDb: number; crank: number; wobble: number }
export function voiceBurble(s: EngineVoiceSpec): VoiceBurble {
  const cyl = Math.max(1, s.cylinders), even = Array.from({ length: cyl }, () => 1);
  const b = (o: Partial<VoiceBurble>): VoiceBurble => ({ burble: 0.3, pattern: even, jitter: 10, puff: 0.5, body: 120, bodyDb: 5, crank: 0.5, wobble: 0.5, ...o });
  if (!s.banks) return cyl >= 8 ? b({ burble: 0.4, body: 95, bodyDb: 7, crank: 0.7, puff: 0.6 }) : cyl >= 6 ? b({ burble: 0.22, body: 110, crank: 0.4 }) : b({ burble: 0.35, body: 135, crank: 0.45 });
  if (s.banks === 'I') return cyl >= 6 ? b({ burble: 0.14, jitter: 5, puff: 0.32, body: 115, bodyDb: 4.5, crank: 0.3, wobble: 0.35 })   // the straight six: smooth
    : b({ burble: 0.36, jitter: 11, puff: 0.5, body: 140, bodyDb: 4, crank: 0.4, wobble: 0.5 });                                         // the four: buzzy, a little ragged at idle
  if (s.banks === 'flat') return b({ burble: 0.42, jitter: 14, puff: 0.75, body: 100, bodyDb: 7, crank: 0.85, wobble: 0.7,             // unequal headers: the lumpy rumble
    pattern: cyl === 4 ? [1, 0.72, 0.92, 0.66] : Array.from({ length: cyl }, (_, i) => [1, 0.84, 0.95, 0.8][i % 4]!) });
  if (cyl === 8) return (s.bankDeg ?? 90) === 90
    // the cross-plane: firing order 1-8-4-3-6-5-7-2, each bank's pulses unevenly spaced (L R R L R L L R)
    ? b({ burble: 0.55, jitter: 18, puff: 0.85, body: 88, bodyDb: 8, crank: 0.95, wobble: 0.8, pattern: [1, 0.68, 0.74, 1, 0.7, 0.96, 1, 0.66] })
    : b({ burble: 0.22, jitter: 8, puff: 0.5, body: 110, bodyDb: 5, crank: 0.4 });                                                     // a flat-plane eight: even, harder
  if (cyl >= 10) return b({ burble: cyl === 12 ? 0.07 : 0.12, jitter: 4, puff: 0.25, body: 130, bodyDb: 3, crank: 0.2, wobble: 0.25 });
  return b({ burble: 0.3, jitter: 10, puff: 0.55, body: 112, bodyDb: 5.5, crank: 0.55, pattern: Array.from({ length: cyl }, (_, i) => i % 2 ? 0.86 : 1) });   // a V6: a mild lope
}
/** the engine's note as orders of the crank (docs/systems/154, pure: the tests read it). One oscillator runs at the
 *  cycle's rate (half the crank's, order 0.5), so harmonic h is engine order h/2 and every order an engine makes can be
 *  set: the firing order (cylinders/2: a straight six's 3rd) and its multiples, the half orders between them (each
 *  cylinder a little different: the rasp and the thickness), the crank's own low orders (the rumble). Two spectra, the
 *  light (idle, cruise, overrun: firing order dominant, its harmonics falling fast, the rest low) and the load (full
 *  throttle: the harmonics and the half orders up near the firing order's own, as a recording under load shows); the
 *  voice crossfades them by the load. `firing` the firing order's harmonic index */
export interface VoiceOrders { light: Float32Array; load: Float32Array; phase: Float32Array; firing: number }
export function voiceOrders(s: EngineVoiceSpec): VoiceOrders {
  const ch = voiceCharacter(s), F = Math.max(1, Math.round(s.cylinders)), H = Math.max(64, F * 8), light = new Float32Array(H), load = new Float32Array(H), phase = new Float32Array(H);
  const turbo = (s.turbos ?? 0) > 0, itb = !!s.itb;
  // the firing harmonics' fall: fast when light (a round, heavy note, no buzz), slow under load (the rasp); an engine
  // breathing through a throttle a cylinder keeps them highest, turbines in the exhaust take the top off
  const fL = ch.fall * 1.75, fH = ch.fall * (itb ? 0.45 : turbo ? 0.8 : 0.6);
  // the orders between: the cylinders' unevenness (the half-order beat: a V8's lope far stronger than a six's) and the
  // crank's rumble low down
  const bL = 0.05 + 0.7 * ch.beat, bH = (itb ? 0.5 : turbo ? 0.25 : 0.35) + 0.7 * ch.beat;
  let seed = F * 7919 + (itb ? 13 : 0) + (turbo ? 29 : 0); const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let h = 1; h < H; h++) { const o = h / 2, k = h / F, wob = 10 ** ((rnd() - 0.5) * 6 / 20);   // +-3 dB, the same each time for an engine
    if (h % F === 0) { const e = k % 2 ? 1 : Math.sqrt(ch.even) * 1.15; light[h] = e * k ** -fL; load[h] = e * k ** -fH; phase[h] = 0; continue; }
    // between: falling away above the firing order; the half-firing order (a six's 1.5th) and the crank's 0.5 and 1st
    // stronger by the sub-note's weight (a four's half-firing order is its 1st, the crank's own: not doubled, so its
    // 2nd order leads at idle as an even-firing 1-3-4-2 four's does)
    const above = Math.max(1, k) ** -1.1, half = h * 2 === F && h > 2 ? 1.8 : 1, crank = h <= 2 ? 1 + ch.sub * 1.6 : 1;
    // under load the orders above the firing order come up (the rasp), those below stay where they were
    light[h] = bL * above * half * crank * wob; load[h] = (k < 1 ? bH * 0.55 * (h <= 2 ? 1 + 0.5 * ch.sub : 1) : bH * k ** -(itb ? 0.35 : turbo ? 0.8 : 0.6)) * wob; phase[h] = rnd() * Math.PI * 2; }
  return { light, load, phase, firing: F }; }
/** how much the burble shows now (pure): `calm` 1 at idle and light load, falling towards full throttle and the red line
 *  (the firings even out); `overrun` 0..1 with the throttle shut at speed (the lift-off's low burble) */
export function burbleAt(rpm: number, throttle: number, redline = 7500): { calm: number; overrun: number } {
  const r = Math.min(1, Math.max(0, rpm / redline)), th = Math.min(1, Math.max(0, throttle));
  return { calm: Math.max(0.06, Math.min(1, (1 - 0.78 * th) * (1 - 0.8 * Math.min(1, r / 0.85)))), overrun: th < 0.12 && r > 0.22 ? Math.min(1, (r - 0.22) / 0.35) * (1 - th / 0.12) : 0 };
}
/** the slow wobble's buffer (one a context, shared by its voices): 4 s of smooth random swings, 2-8 a second, +-1 */
const wobbles = new WeakMap<BaseAudioContext, AudioBuffer>();
function wobbleBuffer(c: BaseAudioContext): AudioBuffer { let b = wobbles.get(c); if (b) return b;
  const sr = c.sampleRate, n = Math.round(sr * 4); b = c.createBuffer(1, n, sr); const d = b.getChannelData(0); let i = 0, a = 0;
  while (i < n) { const len = Math.round(sr * (0.125 + Math.random() * 0.375)), z = i + len >= n ? 0 : Math.random() * 2 - 1;
    for (let k = 0; k < len && i < n; k++, i++) d[i] = a + (z - a) * (1 - Math.cos(Math.PI * k / len)) / 2; a = z; }
  wobbles.set(c, b); return b; }
/** a voice's firing buffer: firing cycles, samples a firing */
const EV_CYCLES = 24, EV_S = 64;
/** one engine: the note as the engine's orders (voiceOrders: a light and a load spectrum crossfaded by the load, through a
 *  soft clip driven by the load, a lowpass, a low shelf, the exhaust's body resonance and a downward tilt); one looped 3-channel buffer played at the firing rate drives the
 *  cycle's fixed unevenness, each firing's own random size (also wandering its timing) and the exhaust's puffs (a pulsed
 *  noise band under the note); a slow random wobble on the loudness and the tone */
export class Voice {
  /** osc the light spectrum, sub the load's (both at the cycle's rate), their crossfade, the soft clip's drive */
  private osc: OscillatorNode; private sub: OscillatorNode; private oscG: GainNode; private subG: GainNode; private drive: GainNode; private cyl: number;
  private lp: BiquadFilterNode; private low: BiquadFilterNode; private body: BiquadFilterNode; private tilt: BiquadFilterNode; private g: GainNode; private pan: StereoPannerNode;
  private tick: { g: GainNode; f: BiquadFilterNode }; private tickLfo: OscillatorNode; private tickDepth: GainNode;
  private rasp: { g: GainNode; f: BiquadFilterNode }; private whine: OscillatorNode | null = null; private whineG: GainNode | null = null; private crackle: { g: GainNode; f: BiquadFilterNode };
  private ev: AudioBufferSourceNode; private evRate: number; private patD: GainNode; private rndD: GainNode; private jitD: GainNode; private puff: { g: GainNode; f: BiquadFilterNode }; private puffD: GainNode;
  private wob: AudioBufferSourceNode; private wobG: GainNode; private wobF: GainNode;
  private whoosh: { g: GainNode; f: BiquadFilterNode } | null = null; private whistle: OscillatorNode | null = null; private whistleG: GainNode | null = null; private roar: { g: GainNode; f: BiquadFilterNode } | null = null;
  private ch: VoiceCharacter; private bu: VoiceBurble; private lastThr = 0; private spool = 0; private lastT = 0;
  /** the engine this voice was made for (voiceKey) */ readonly key: string;
  constructor(readonly snd: Sound, readonly spec: EngineVoiceSpec) { this.key = voiceKey(spec); const c = snd.ctx, ch = this.ch = voiceCharacter(spec), bu = this.bu = voiceBurble(spec);
    this.pan = c.createStereoPanner(); this.pan.connect(snd.master); this.g = c.createGain(); this.g.gain.value = 0; this.g.connect(this.pan);
    // the note (docs/systems/154): two oscillators at the cycle's rate, the light and the load spectra of the engine's
    // orders (voiceOrders), crossfaded by the load into a soft clip (driven harder under load: the growl)
    const ord = voiceOrders(spec), wave = (a: Float32Array) => { const re = new Float32Array(a.length), im = new Float32Array(a.length);
      for (let h = 1; h < a.length; h++) { re[h] = a[h]! * Math.sin(ord.phase[h]!); im[h] = a[h]! * Math.cos(ord.phase[h]!); } return c.createPeriodicWave(re, im); };
    this.cyl = ord.firing; this.osc = c.createOscillator(); this.osc.setPeriodicWave(wave(ord.light)); this.sub = c.createOscillator(); this.sub.setPeriodicWave(wave(ord.load));
    this.oscG = c.createGain(); this.subG = c.createGain(); this.drive = c.createGain(); this.oscG.gain.value = 1; this.subG.gain.value = 0;
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.Q.value = 0.7;
    const shaper = c.createWaveShaper(), curve = new Float32Array(256); for (let i = 0; i < 256; i++) { const x = i / 128 - 1; curve[i] = Math.tanh(x * 1.6); } shaper.curve = curve;
    // the weight: a low shelf (the crank's rumble, the body's thump), the exhaust's body resonance low in the pipes
    // (lower for a bigger, lumpier engine), and the top tilted well down (no fizz)
    this.low = c.createBiquadFilter(); this.low.type = 'lowshelf'; this.low.frequency.value = 170; this.low.gain.value = 5;
    this.body = c.createBiquadFilter(); this.body.type = 'peaking'; this.body.frequency.value = bu.body; this.body.Q.value = 1.1; this.body.gain.value = bu.bodyDb;
    this.tilt = c.createBiquadFilter(); this.tilt.type = 'highshelf'; this.tilt.frequency.value = 1200; this.tilt.gain.value = -5;
    this.osc.connect(this.oscG).connect(this.drive); this.sub.connect(this.subG).connect(this.drive);
    this.drive.connect(shaper).connect(this.lp).connect(this.low).connect(this.body).connect(this.tilt).connect(this.g);
    // the firings: channel 0 the cycle's fixed unevenness (its pattern and the half-order beat, mean 0), 1 a random size a
    // firing (mean 0, now and then a weak one), 2 each firing's puff (a short envelope, its own random size)
    const cyl = Math.max(1, spec.cylinders), E = cyl * EV_CYCLES, buf = c.createBuffer(3, E * EV_S, c.sampleRate), D = buf.getChannelData(0), R = buf.getChannelData(1), P = buf.getChannelData(2);
    const pv = Array.from({ length: cyl }, (_, i) => bu.pattern[i % bu.pattern.length]! * (1 + ch.beat * 0.6 * Math.cos(2 * Math.PI * i / cyl))), pm = pv.reduce((a, b) => a + b, 0) / cyl;
    const rv = Array.from({ length: E }, () => Math.random() < 0.05 ? -1 : Math.max(-1, Math.min(1, (Math.random() + Math.random() + Math.random() - 1.5) * 1.15)));
    const ease = (a: number, b: number, x: number) => a + (b - a) * (1 - Math.cos(Math.PI * x)) / 2;
    for (let j = 0; j < E; j++) { const d0 = pv[j % cyl]! / pm - 1, d1 = pv[(j + 1) % cyl]! / pm - 1, r0 = rv[j]!, r1 = rv[(j + 1) % E]!, pa = Math.max(0.15, pv[j % cyl]! / pm * (1 + 0.55 * r0));
      for (let s = 0; s < EV_S; s++) { const x = s / EV_S, i = j * EV_S + s; D[i] = ease(d0, d1, x); R[i] = ease(r0, r1, x); P[i] = pa * Math.min(1, s / 3) * Math.exp(-x / 0.22); } }
    this.ev = c.createBufferSource(); this.ev.buffer = buf; this.ev.loop = true; this.evRate = c.sampleRate / EV_S; const split = c.createChannelSplitter(3); this.ev.connect(split);
    this.patD = c.createGain(); this.patD.gain.value = 0; split.connect(this.patD, 0); this.patD.connect(this.g.gain);
    this.rndD = c.createGain(); this.rndD.gain.value = 0; split.connect(this.rndD, 1); this.rndD.connect(this.g.gain);
    this.jitD = c.createGain(); this.jitD.gain.value = 0; split.connect(this.jitD, 1); this.jitD.connect(this.osc.detune); this.jitD.connect(this.sub.detune);   // the timing's wander
    // the exhaust's puffs: a low noise band pulsed at each firing, under the note
    this.puff = snd.band(260, 1.1, 'bandpass', this.tilt); this.puffD = c.createGain(); this.puffD.gain.value = 0; split.connect(this.puffD, 2); this.puffD.connect(this.puff.g.gain);
    // the slow wobble (2-8 Hz) on the loudness and the tone
    this.wob = c.createBufferSource(); this.wob.buffer = wobbleBuffer(c); this.wob.loop = true; this.wobG = c.createGain(); this.wobG.gain.value = 0; this.wobF = c.createGain(); this.wobF.gain.value = 0;
    this.wob.connect(this.wobG).connect(this.g.gain); this.wob.connect(this.wobF).connect(this.lp.frequency);
    // the valve gear's tick at the camshaft's speed
    this.tick = snd.band(3200, 2.5, 'bandpass', this.g); this.tickLfo = c.createOscillator(); this.tickLfo.type = 'square'; this.tickDepth = c.createGain(); this.tickLfo.connect(this.tickDepth).connect(this.tick.g.gain);
    this.tick.g.gain.value = spec.kind === 'ohv' ? 0.05 : spec.kind === 'sv' ? 0.025 : 0.006; this.tickDepth.gain.value = this.tick.g.gain.value;
    this.crackle = snd.band(700, 1.5, 'bandpass', this.pan);
    // the rasp: the intake's and the valve gear's broadband noise over the note, pulsed by the firings through the voice's
    // gain (a recording's top is mostly this, not the note's harmonics)
    this.rasp = snd.band(1800, 0.6, 'bandpass', this.g);
    if (spec.supercharged) { this.whine = c.createOscillator(); this.whine.type = 'sine'; this.whineG = c.createGain(); this.whineG.gain.value = 0; this.whine.connect(this.whineG).connect(this.pan); this.whine.start(); }
    // the turbos: the air rushing through the compressors, the shafts' whistle; a throttle a cylinder's roar at the trumpets
    if (ch.whoosh) { this.whoosh = snd.band(2400, 1.2, 'bandpass', this.pan); this.whistle = c.createOscillator(); this.whistle.type = 'sine'; this.whistleG = c.createGain(); this.whistleG.gain.value = 0; this.whistle.connect(this.whistleG).connect(this.pan); this.whistle.start(); }
    if (ch.roar) this.roar = snd.band(600, 1.4, 'bandpass', this.pan);
    this.osc.start(); this.sub.start(); this.ev.start(0, Math.random() * buf.duration); this.wob.start(0, Math.random() * 3); this.tickLfo.start(); }
  /** revs, throttle 0..1, loudness 0..1 (distance), pan -1..1, running */
  set(rpm: number, throttle: number, loud: number, pan: number, running: boolean): void { const c = this.snd.ctx, t = c.currentTime, cyl = this.spec.cylinders, fire = Math.max(4, rpm / 60 * cyl / 2), ch = this.ch, bu = this.bu;
    const dt = Math.min(0.1, Math.max(0, t - this.lastT)); this.lastT = t;
    const red = this.spec.redline ?? 7500, r = Math.min(1, rpm / red), { calm, overrun } = burbleAt(rpm, throttle, red), load = Math.min(1, 0.65 * throttle + 0.35 * r);
    const cycle = fire / this.cyl; this.osc.frequency.setTargetAtTime(cycle, t, 0.03); this.sub.frequency.setTargetAtTime(cycle, t, 0.03); this.ev.playbackRate.setTargetAtTime(fire / this.evRate, t, 0.03); this.tickLfo.frequency.setTargetAtTime(rpm / 120 * 2, t, 0.05);
    // the tone: darker at low revs and load, opening with the throttle; duller still on the overrun
    const cut = Math.min(4500, (160 + fire * (1.4 + throttle * 5)) * (this.spec.kind === 'sleeve' ? 0.6 : 1) * ch.bright * (1 - 0.3 * overrun));
    this.lp.frequency.setTargetAtTime(cut, t, 0.05); this.wobF.gain.setTargetAtTime(cut * 0.12 * bu.wobble * calm, t, 0.1);
    // the load: the throttle's spectrum in with the throttle (and a little with the revs), the clip driven harder (the
    // growl); shut, the light spectrum alone, softer (a smooth overrun)
    const ld = Math.min(1, throttle * (0.75 + 0.35 * r)), x = ld * ld * (3 - 2 * ld);
    this.oscG.gain.setTargetAtTime(Math.cos(x * Math.PI / 2), t, 0.06); this.subG.gain.setTargetAtTime(Math.sin(x * Math.PI / 2), t, 0.06);
    this.drive.gain.setTargetAtTime((0.75 + 0.9 * ld) * (1 - 0.2 * overrun), t, 0.06);
    this.rasp.f.frequency.setTargetAtTime(Math.min(4500, 1100 + fire * 5) * ch.bright, t, 0.05); this.rasp.g.gain.setTargetAtTime((0.05 + 0.22 * ld * (1 + 0.3 * ch.roar)) * (0.35 + 0.65 * r) * (1 - 0.5 * overrun), t, 0.06);   /* an intake's roar roughens the top too */
    this.low.gain.setTargetAtTime((2 + 4 * ch.sub + 3 * bu.crank) * (1 - 0.5 * ld), t, 0.1);
    this.body.gain.setTargetAtTime(bu.bodyDb * (0.7 + 0.5 * (1 - load)), t, 0.1); this.tilt.gain.setTargetAtTime(-3 - 4 * (1 - load), t, 0.1);
    const base = running ? (0.12 + throttle * 0.22 + Math.min(0.15, rpm / 6000 * 0.15)) * loud : 0; this.g.gain.setTargetAtTime(base, t, 0.04);
    // the firings' unevenness, each one's own size and timing, the puffs, the wobble: all by the base (a quiet or
    // stopped engine's are too)
    this.patD.gain.setTargetAtTime(base * (0.45 + 0.55 * calm), t, 0.05); this.rndD.gain.setTargetAtTime(base * bu.burble * (0.15 + 0.85 * Math.max(calm, overrun)), t, 0.05);
    this.jitD.gain.setTargetAtTime(running ? bu.jitter * Math.max(calm, 0.6 * overrun) : 0, t, 0.1); this.wobG.gain.setTargetAtTime(base * 0.12 * bu.wobble * calm, t, 0.1);
    this.puff.f.frequency.setTargetAtTime(Math.min(1400, 120 + fire * 1.4) * (1 - 0.3 * overrun), t, 0.05);
    this.puffD.gain.setTargetAtTime(base * bu.puff * (0.35 + 0.4 * calm + 1.1 * overrun), t, 0.05);
    if (!this.popped) this.crackle.g.gain.setTargetAtTime(running && throttle < 0.1 && rpm > 1800 ? 0.08 * loud * Math.random() : 0, t, 0.02);   // popping on the overrun (a voice the page pops itself: only then, below)
    if (this.whine && this.whineG) { this.whine.frequency.setTargetAtTime(rpm / 60 * 5, t, 0.05); this.whineG.gain.setTargetAtTime(running ? Math.min(0.12, (rpm / 4500) ** 2 * 0.1 * (0.4 + throttle)) * loud : 0, t, 0.05); }
    // the turbos spool up with the revs under throttle (about half a second), down when it shuts; shut at speed, the
    // blow-off valve dumps the charge (a hiss)
    if (this.whoosh && this.whistle && this.whistleG) { const want = running ? Math.min(1, throttle * Math.max(0, (r - 0.25) / 0.45)) : 0; this.spool += (want - this.spool) * Math.min(1, dt / (want > this.spool ? 0.5 : 0.2));
      this.whoosh.f.frequency.setTargetAtTime(1500 + 3500 * this.spool, t, 0.08); this.whoosh.g.gain.setTargetAtTime(0.09 * ch.whoosh * this.spool * loud, t, 0.06);
      this.whistle.frequency.setTargetAtTime(2200 + 5200 * this.spool * (0.6 + 0.4 * r), t, 0.08); this.whistleG.gain.setTargetAtTime(0.026 * ch.whistle * this.spool * loud, t, 0.06);
      if (this.lastThr > 0.5 && throttle < 0.15 && this.spool > 0.35) this.blowOff(this.spool * loud); }
    if (this.roar) { this.roar.f.frequency.setTargetAtTime(Math.min(3500, 300 + fire * 2.2), t, 0.05); this.roar.g.gain.setTargetAtTime(running ? 0.14 * ch.roar * throttle * (0.3 + 0.7 * r) * loud : 0, t, 0.04); }
    this.lastThr = throttle;
    this.pan.pan.setTargetAtTime(Math.max(-1, Math.min(1, pan)), t, 0.05); }
  /** the starter (docs/systems/110 G1): its motor's whirr through its gears, rising with the revs it turns the engine at,
   *  beating with each cylinder's compression (the engine's own note stays silent until it catches); off, silent */
  starter(on: boolean, rpm: number, loud = 1): void { const c = this.snd.ctx, t = c.currentTime;
    if (!this.st) { if (!on) return; const o = c.createOscillator(), g = c.createGain(), f = c.createBiquadFilter(), lfo = c.createOscillator(), d = c.createGain();
      o.type = 'sawtooth'; f.type = 'bandpass'; f.Q.value = 2.5; f.frequency.value = 900; g.gain.value = 0; lfo.type = 'sine'; d.gain.value = 0; lfo.connect(d).connect(g.gain); o.connect(f).connect(g).connect(this.pan); o.start(); lfo.start(); this.st = { o, g, lfo, d }; }
    const S = this.st, pulse = Math.max(1, rpm / 60 * this.spec.cylinders / 2), a = on ? 0.09 * loud : 0;
    S.o.frequency.setTargetAtTime(160 + rpm * 0.9, t, 0.06); S.lfo.frequency.setTargetAtTime(pulse, t, 0.05); S.g.gain.setTargetAtTime(a, t, on ? 0.03 : 0.06); S.d.gain.setTargetAtTime(a * 0.8, t, 0.05); }
  private st: { o: OscillatorNode; g: GainNode; lfo: OscillatorNode; d: GainNode } | null = null;
  /** a backfire's bang (docs/systems/128, race/backfire.ts: the page calls it on the same frame as the flame): a sharp
   *  low crack through the exhaust's band, strength 0..1, with a deep thump under it and one to three soft burbles after
   *  (the lift-off's gurgle, §5); once called, the voice's own random overrun crackle is off */
  pop(k: number): void { this.popped = true; const c = this.snd.ctx, t = c.currentTime;
    const burst = (at: number, f: number, vol: number, dur: number, rate: number) => { const s = c.createBufferSource(); s.buffer = this.snd.noiseBuffer; s.playbackRate.value = rate;
      const fl = c.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = f; const g = c.createGain(); g.gain.setValueAtTime(0, t + at); g.gain.linearRampToValueAtTime(vol, t + at + 0.003); g.gain.exponentialRampToValueAtTime(0.001, t + at + dur);
      s.connect(fl).connect(g).connect(this.pan); s.start(t + at); s.stop(t + at + dur + 0.05); };
    burst(0, 900 + 700 * k, 0.5 * k, 0.07 + 0.06 * k, 0.6 + Math.random() * 0.3);   // the crack
    burst(0, 180, 0.45 * k, 0.14, 0.4);                                              // the thump
    for (let i = 0, m = 1 + Math.floor(Math.random() * 3); i < m; i++) burst(0.04 + Math.random() * 0.16, 260 + Math.random() * 220, (0.12 + Math.random() * 0.14) * k, 0.06 + Math.random() * 0.05, 0.35 + Math.random() * 0.2); }
  private popped = false;
  /** the blow-off valve (docs/systems/154): the charge dumped in a hiss through a band falling as the pressure goes, and
   *  the compressor's flutter behind it (the throttle shut on a spinning turbine: a fast stutter slowing as it dies) */
  private blowOff(k: number): void { const c = this.snd.ctx, t = c.currentTime, s = c.createBufferSource(); s.buffer = this.snd.noiseBuffer; s.playbackRate.value = 0.9 + Math.random() * 0.2;
    const f = c.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = 0.8; f.frequency.setValueAtTime(3200, t); f.frequency.exponentialRampToValueAtTime(1400, t + 0.45);
    const g = c.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.26 * k, t + 0.015); g.gain.exponentialRampToValueAtTime(0.001, t + 0.5); s.connect(f).connect(g).connect(this.pan);
    const fl = c.createBiquadFilter(); fl.type = 'bandpass'; fl.frequency.value = 650; fl.Q.value = 1.2; const fg = c.createGain(); fg.gain.value = 0; const env = c.createGain();
    env.gain.setValueAtTime(0.0001, t + 0.03); env.gain.exponentialRampToValueAtTime(0.3 * k, t + 0.06); env.gain.exponentialRampToValueAtTime(0.001, t + 0.42);
    const lfo = c.createOscillator(); lfo.type = 'square'; lfo.frequency.setValueAtTime(24, t); lfo.frequency.linearRampToValueAtTime(13, t + 0.4); lfo.connect(env).connect(fg.gain);
    s.connect(fl).connect(fg).connect(this.pan); s.start(t); s.stop(t + 0.55); lfo.start(t); lfo.stop(t + 0.5); }
  stop(): void { for (const o of [this.osc, this.sub, this.ev, this.wob, this.tickLfo, this.whine, this.whistle, this.st?.o, this.st?.lfo]) try { o?.stop(); } catch { /* stopped */ } this.pan.disconnect(); }
}
/** around the track (temporary: synthesised) */
class Ambience {
  private crowd: { g: GainNode; f: BiquadFilterNode }[]; private breeze: { g: GainNode; f: BiquadFilterNode }; private nextBird = 0; private train = -1; private trainBus: GainNode;
  constructor(readonly snd: Sound) { this.crowd = [500, 900, 1500].map(f => snd.band(f, 1.2, 'bandpass')); this.breeze = snd.band(250, 0.5, 'lowpass'); this.breeze.g.gain.value = 0.05; this.trainBus = snd.ctx.createGain(); this.trainBus.gain.value = 0; this.trainBus.connect(snd.master); }
  /** silent (until update() is called) */
  quiet(): void { this.breeze.g.gain.value = 0; }
  update(where: { piece: string; s: number; startDist: number }, speed: number): void { const c = this.snd.ctx, t = c.currentTime;
    // the crowd: loudest by the stands at the start, a murmur that swells and falls
    const near = Math.max(0, 1 - where.startDist / 500), swell = 0.6 + 0.4 * Math.sin(t * 0.37) * Math.sin(t * 0.11);
    this.crowd.forEach((b, k) => b.g.gain.setTargetAtTime((0.02 + near * 0.12) * swell * (k === 1 ? 1 : 0.6), t, 0.4));
    this.breeze.g.gain.setTargetAtTime(0.04 + 0.03 * Math.sin(t * 0.21), t, 1);
    // birds over the grass when it is quiet
    if (t > this.nextBird) { this.nextBird = t + 2 + Math.random() * 6; if (speed < 35) this.bird(); }
    // the train on the line, as near as it is (set by the page from the train it draws)
    this.trainBus.gain.setTargetAtTime(this.trainNear * 0.3, t, 0.3); if (this.trainNear > 0.02 && Math.random() < 0.1) this.chuff(); void this.train; }
  trainNear = 0;
  private bird(): void { const c = this.snd.ctx, t = c.currentTime, o = c.createOscillator(), g = c.createGain(); o.type = 'sine'; const f0 = 2800 + Math.random() * 1800; g.gain.value = 0; o.connect(g).connect(this.snd.master);
    for (let k = 0; k < 2 + Math.floor(Math.random() * 4); k++) { const a = t + k * 0.14; o.frequency.setValueAtTime(f0, a); o.frequency.exponentialRampToValueAtTime(f0 * 1.4, a + 0.08); g.gain.setValueAtTime(0, a); g.gain.linearRampToValueAtTime(0.05, a + 0.02); g.gain.linearRampToValueAtTime(0, a + 0.1); }
    o.start(t); o.stop(t + 1.2); }
  private chuff(): void { const c = this.snd.ctx, t = c.currentTime, s = c.createBufferSource(); s.buffer = this.snd.noiseBuffer; const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 600; const g = c.createGain();
    g.gain.setValueAtTime(0.5, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.25); s.connect(f).connect(g).connect(this.trainBus); s.start(t); s.stop(t + 0.3); }
}
