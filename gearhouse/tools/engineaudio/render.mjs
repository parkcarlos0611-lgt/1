// Listening samples of the engine voices (docs/systems/128 §5): renders ui/sound.ts's Voice (or an older copy of the
// module, --voice <path>) offline in headless Chromium for an in-line four, an in-line six and a cross-plane V8: idle
// 6 s, a 2 s full-throttle sweep 2,000->6,000 rpm, a hold at the red line 2 s, a lift-off from 6,000 rpm 3 s (the
// backfire's pops on their real triggers, race/backfire.ts), with short gaps. Mono 16-bit WAV.
// node tools/engineaudio/render.mjs --tag after [--voice ui/sound.ts] [--out docs/reference/audio] [--rate 16000]
import { createRequire } from 'node:module'; import { writeFileSync, mkdirSync, mkdtempSync } from 'node:fs'; import { resolve, join } from 'node:path'; import { tmpdir } from 'node:os';
const req = createRequire(import.meta.url), { chromium } = req('playwright'), esbuild = req('esbuild');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const root = resolve(import.meta.dirname, '../..'), voice = resolve(arg('voice', join(root, 'ui/sound.ts'))), tag = arg('tag', 'after'), out = resolve(arg('out', join(root, 'docs/reference/audio'))), rate = +arg('rate', '16000');
const dir = mkdtempSync(join(tmpdir(), 'engaudio-')), entry = join(dir, 'entry.ts');
writeFileSync(entry, `import { Voice, designVoice } from ${JSON.stringify(voice)}; import { backfire, backfireState } from ${JSON.stringify(join(root, 'race/backfire.ts'))};
(window as any).renderEngine = async (layout: string, sr: number) => {
  const spec = designVoice({ layout: layout as any, turbo: 0, intake: 'single' as any, redline: 7000 }), FR = 50, segs: Float32Array[] = [];
  const run = async (dur: number, at: (t: number) => { rpm: number; thr: number }) => {
    const c = new OfflineAudioContext(1, Math.round(dur * sr), sr), master = c.createGain(); master.gain.value = 0.7; master.connect(c.destination);
    const nb = c.createBuffer(1, sr * 2, sr), d = nb.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const snd: any = { ctx: c, master, noiseBuffer: nb, band(f: number, q: number, type: BiquadFilterType, o: AudioNode = master) { const s = c.createBufferSource(); s.buffer = nb; s.loop = true; s.playbackRate.value = 0.8 + Math.random() * 0.4;
      const fl = c.createBiquadFilter(); fl.type = type; fl.frequency.value = f; fl.Q.value = q; const g = c.createGain(); g.gain.value = 0; s.connect(fl).connect(g).connect(o); s.start(); return { g, f: fl }; } };
    const v = new Voice(snd, spec), bf = backfireState(), step = (k: number) => { const u = at(k / FR); v.set(u.rpm, u.thr, 1, 0, true);
      const p = backfire(bf, { running: true, rpm: u.rpm, redline: 7000, throttle: u.thr, gear: 3, dt: 1 / FR }); if (p > 0) v.pop(p); };
    step(0); for (let k = 1; k < dur * FR; k++) c.suspend(k / FR).then(() => { step(k); c.resume(); });
    segs.push((await c.startRendering()).getChannelData(0).slice()); };
  await run(6, t => ({ rpm: 850 + 25 * Math.sin(t * 2.1), thr: 0.02 }));
  await run(2, t => ({ rpm: 2000 + 2000 * t, thr: 1 }));
  await run(2, () => ({ rpm: 6800, thr: 1 }));
  await run(3, t => t < 0.25 ? { rpm: 6000, thr: 1 } : { rpm: 1100 + 4900 * Math.exp(-(t - 0.25) / 1.1), thr: 0 });
  const gap = Math.round(0.3 * sr), all = new Float32Array(segs.reduce((a, s) => a + s.length + gap, 0)); let o = 0; for (const s of segs) { all.set(s, o); o += s.length + gap; }
  return Array.from(all); };`);
const js = esbuild.buildSync({ entryPoints: [entry], bundle: true, write: false, format: 'iife', platform: 'browser', target: 'es2022' }).outputFiles[0].text;
const browser = await chromium.launch(), page = await browser.newPage(); await page.setContent('<html></html>'); await page.addScriptTag({ content: js });
mkdirSync(out, { recursive: true });
for (const [name, layout] of [['i4', 'I4'], ['i6', 'I6'], ['v8', 'V8']]) {
  const x = await page.evaluate(([l, sr]) => window.renderEngine(l, sr), [layout, rate]);
  const peak = x.reduce((m, v) => Math.max(m, Math.abs(v)), 1e-9), gain = +arg('gain', String(0.89 / peak)), n = x.length, b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(rate, 24); b.writeUInt32LE(rate * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(x[i] * gain * 32767))), 44 + i * 2);
  const f = join(out, `engine_${name}_${tag}.wav`); writeFileSync(f, b); console.log(f, (b.length / 1024).toFixed(0) + ' KB', 'peak', peak.toFixed(3)); }
await browser.close();
