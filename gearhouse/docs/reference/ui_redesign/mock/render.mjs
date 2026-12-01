// Renders the mock-ups (docs/systems/145): node render.mjs <this dir> <out dir> title garage hud settings icons. Needs ./fonts (see the plan).
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const { chromium } = createRequire('/home/user/1/gearhouse/package.json')('playwright');
const [dir, outDir, ...names] = process.argv.slice(2);
const b = await chromium.launch({ args: ['--allow-file-access-from-files'] }), p = await b.newPage({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2 });
p.on('pageerror', e => console.error('err', String(e))); p.on('console', m => console.log('console', m.text()));
for (const n of names) { await p.goto('file://' + resolve(dir, n + '.html')); await p.waitForTimeout(800); await p.evaluate(() => document.fonts.ready);
  console.log(n, await p.evaluate(() => [...document.fonts].map(f => f.family + ':' + f.status).join(' ')));
  await p.screenshot({ path: `${outDir}/145_mock_${n}.png` }); }
await b.close();
