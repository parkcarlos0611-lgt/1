// The vehicle viewer's picture of a Blender package car (docs/systems/139 §2-3a): the game page served locally (fetch needs
// http), ?pkg=n33, phone width, 3/4 view, doors open. Build first with buildsite.mjs --copy=render/car/n33/pkg2:pkg/n33.
//   node tools/ref/viewershot.mjs <site dir> <out.png|-> [shots.json]        PKG_ID=e46: another package (default n33); NO_DOOR=1: doors shut in the first picture; WIDE=1: a desktop window; LAND=1: a phone held sideways
//   HIDE=bumperF,bonnet: those parts taken off for the whole run (docs/systems/147 removed-part gate): a part goes when its name or its socket
//   is listed, or its name starts with a listed name and '_' (bumperF takes bumperF_dark ...); the served car.json is filtered, the game is not changed
//   VIEW=front: the first picture's preset (three, front, side, rear, top; default three); ZOOM=3: wheel notches in for it; CLEAN=1: the screen's
//   buttons, title bar, arrows and name tags hidden (the car and the studio only: pictures for the same-angle gate, docs/systems/147 G8)
// shots.json: more pictures after the first, each { out, view, dx?, dy?, wheel?, panel?, pose? } (a preset, then a drag in px and wheel notches in; panel toggles one; bare: the body off (차체 끄기); pose holds the wheels: { travel: [m x4], steerL, steerR, spin })
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
const req = createRequire(process.cwd() + '/package.json'), { chromium } = req('playwright');
const [dir, out, shotsFile] = process.argv.slice(2), ID = process.env.PKG_ID ?? 'n33', T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.css': 'text/css' };
const HIDE = (process.env.HIDE ?? '').split(',').map(x => x.trim()).filter(Boolean), gone = p => HIDE.some(h => p.name === h || p.socket === h || p.name.startsWith(h + '_'));
/** a package's index with the hidden parts left out (both levels of detail; a hinge left without parts is dropped by the loader) */
const strip = buf => { const c = JSON.parse(buf.toString('utf8')), n0 = c.parts.length; c.parts = c.parts.filter(p => !gone(p)); if (c.close?.parts) c.close.parts = c.close.parts.filter(p => !gone(p));
  console.log('hidden', n0 - c.parts.length, 'race parts:', HIDE.join(',')); return JSON.stringify(c); };
const srv = createServer((q, r) => { const p = join(dir, decodeURIComponent(q.url.split('?')[0])); if (!existsSync(p)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[extname(p)] ?? 'application/octet-stream');
  r.end(HIDE.length && p.endsWith('car.json') ? strip(readFileSync(p)) : readFileSync(p)); }).listen(8731);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ ...(process.env.WIDE ? { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 } : process.env.LAND ? { viewport: { width: 844, height: 390 }, deviceScaleFactor: 2 } : { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 }) });
page.on('pageerror', e => console.error('page error', String(e))); page.on('console', m => { if (m.type() !== 'log' && !/GL Driver/.test(m.text())) console.log('console', m.text()); });
await page.goto('http://127.0.0.1:8731/game.html?pkg=' + ID + (process.env.Q ? '&' + process.env.Q : ''), { waitUntil: 'domcontentloaded' });   // Q=style=frl: more of the address (the car look trial)
await page.waitForFunction(() => globalThis.__shell?.router, null, { timeout: 240000 });
await page.waitForTimeout(20000); await page.evaluate(() => { const r = globalThis.__shell.router, f = r.onChange; r.onChange = x => { console.warn('screen ' + x.id); f?.(x); }; r.go('viewer'); });
// the router names the screen before it has entered: wait for the showcase's own controls (ui/shell/viewer.ts) to be built
await page.waitForFunction(() => globalThis.__shell.router.current?.id === 'viewer' && document.querySelector('[data-screen="viewer"] .gh-vleft [data-v="front"]'), null, { timeout: 60000 });
await page.evaluate(id => { const v = globalThis.__shell.viewer; v.select('pkg-' + id); }, ID);
await page.waitForFunction(() => ['ready', 'missing', 'none'].includes(globalThis.__shell.viewer.state), null, { timeout: 400000, polling: 2000 }).catch(async () => console.log('state', await page.evaluate(() => globalThis.__shell.viewer.state)));
await page.evaluate(([shut, view]) => { const v = globalThis.__shell.viewer; v.spin = false; v.view(view); if (!shut) v.panel('door'); }, [!!process.env.NO_DOOR, process.env.VIEW ?? 'three']);
if (process.env.CLEAN) await page.addStyleTag({ content: '.gh-viewer .kb-noren,.gh-vleft,.gh-vright,.gh-vbot,.gh-vprev,.gh-vnext,.gh-vinfo,.kb-tag{visibility:hidden!important}' });
/** the picture's middle (where a drag starts and the wheel turns) */
const mid = () => page.evaluate(() => { const r = document.querySelector('.gh-vpic').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
if (+process.env.ZOOM) { const c = await mid(); await page.mouse.move(c.x, c.y); for (let i = 0; i < +process.env.ZOOM; i++) await page.mouse.wheel(0, -100); }
await page.waitForTimeout(8000); const f0 = await page.evaluate(() => globalThis.__shell.viewer.frames);
console.log(await page.evaluate(() => ({ state: globalThis.__shell.viewer.state, door: document.querySelector('[data-panel="door"]')?.getAttribute('aria-pressed'), spin: globalThis.__shell.viewer.spin })), 'frames', f0);
if (out !== '-') await page.screenshot({ path: out, timeout: 180000 });
if (shotsFile) for (const s of JSON.parse(readFileSync(shotsFile, 'utf8'))) {
  await page.evaluate(([view, panel, pose, bare]) => { const v = globalThis.__shell.viewer; v.view(view); if (panel) v.panel(panel); if (pose) v.pose(pose); if (bare !== null) v.bare = bare; }, [s.view ?? 'three', s.panel ?? null, s.pose ?? null, s.bare ?? null]);
  const c = await mid();
  if (s.dx || s.dy) { await page.mouse.move(c.x, c.y); await page.mouse.down(); await page.mouse.move(c.x + (s.dx ?? 0), c.y + (s.dy ?? 0), { steps: 8 }); await page.mouse.up(); }
  await page.mouse.move(c.x, c.y); for (let i = 0; i < Math.abs(s.wheel ?? 0); i++) await page.mouse.wheel(0, s.wheel > 0 ? -100 : 100);
  await page.waitForTimeout(s.wait ?? 9000); await page.screenshot({ path: s.out, timeout: 180000 }); console.log('shot', s.out); }
await browser.close(); srv.close();
