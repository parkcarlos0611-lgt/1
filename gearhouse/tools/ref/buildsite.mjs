// Build a page as several files (review 124): the page, its script, and its pictures beside it, so no one file nears the
// artifact host's limit (16 MB a page or text file, 15 MB a binary; up to 256 MB a version) and big textures load as
// they are needed. node tools/ref/buildsite.mjs <entry ts> <page template html> <out dir> [page name=index.html] [extra dir to copy as 'tex']
//   --copy=<dir>:<to>  (repeatable) copy a folder beside the page, e.g. a Blender car package for the viewer's ?pkg flag:
//   --copy=render/car/n33/pkg2:pkg/n33 (render/car/pkg.ts PKG_BASES; fetched when asked, so the script does not grow)
// Prints the files written (paths relative to the out dir), one per line after the summary.
import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync, rmSync, readdirSync, copyFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
const args = process.argv.slice(2), opt = (k) => args.find(a => a.startsWith(`--${k}`)), [entry, tpl, out, page = 'index.html', extra] = args.filter(a => !a.startsWith('--'));
const script = opt('script=')?.slice(9) || 'app';
if (!opt('keep')) rmSync(out, { recursive: true, force: true }); mkdirSync(out, { recursive: true });
await build({ entryPoints: { [script]: entry }, bundle: true, minify: true, charset: 'utf8', format: 'iife', target: 'es2020', outdir: out, assetNames: 'assets/[name]-[hash]', publicPath: '', loader: { '.json': 'json', '.png': 'file', '.jpg': 'file', '.gltf': 'json', '.bin': 'dataurl', '.html': 'text' }   /* the host serves no .bin files: the models' buffers go inside the script */ });
const html = readFileSync(tpl, 'utf8'), tag = /<script>\s*\/\*BUNDLE\*\/\s*<\/script>/;
if (!tag.test(html)) throw new Error('the template has no <script>/*BUNDLE*/</script>');
writeFileSync(join(out, page), '<meta charset="utf-8">\n' + html.replace(tag, `<script src="${script}.js" charset="utf-8"></script>`));
const walk = (d, to) => { mkdirSync(to, { recursive: true }); for (const f of readdirSync(d)) { const p = join(d, f); if (statSync(p).isDirectory()) walk(p, join(to, f)); else copyFileSync(p, join(to, f)); } };
if (extra) walk(extra, join(out, 'tex'));
for (const a of args.filter(a => a.startsWith('--copy='))) { const [from, to] = a.slice(7).split(':'); try { if (statSync(from).isDirectory()) walk(from, join(out, to)); } catch { console.warn(`--copy: no ${from} (skipped)`); } }
const files = []; const list = (d) => { for (const f of readdirSync(d)) { const p = join(d, f); if (statSync(p).isDirectory()) list(p); else files.push(relative(out, p)); } }; list(out);
let total = 0; for (const f of files) total += statSync(join(out, f)).size;
console.log(`${out}: ${files.length} files, ${(total / 1048576).toFixed(1)} MB, largest ${(Math.max(...files.map(f => statSync(join(out, f)).size)) / 1048576).toFixed(1)} MB`); for (const f of files) console.log(f);
