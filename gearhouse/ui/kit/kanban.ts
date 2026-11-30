// The "kanban" design language (docs/systems/145 §4): the shell's tokens, its type and its parts' CSS. Sumi (ink) ground,
// washi (paper) silhouettes, one vermilion (shu) accent for the screen's one main action; no borders, no gradients,
// no stripes, square corners; the one slant is the main action plate's left edge (12 degrees). Kanji are accents only
// (one or two a screen beside the logo); the meaning is carried by the icon (ui/kit/sil.ts) and a one-word name.
// Every class starts kb-. The old cartoon kit (ui/kit/style.ts, gk-) stays on the page only for the screens not moved
// yet (the builder, the engine workshop, the driving HUD).

/** the colours: all of them (docs/systems/145 §4-1) */
export const KB = { sumi: '#121212', sumi2: '#1d1d1b', veil: 'rgba(18,18,18,0.72)', washi: '#f3eee4', hai: '#7d7a73', shu: '#e0401c', kiiro: '#f7b500', midori: '#0a7b53', ai: '#22406a' } as const;

/** the fonts (Google Fonts, all SIL Open Font License 1.1, checked 2026-11-30 against google/fonts ofl/<name>/METADATA.pb):
 *  Dela Gothic One for the kanji, Black Han Sans for the Korean words, Oswald 600 for the figures, Shippori Mincho B1
 *  800 for the stamps. The Japanese faces have no Hangul, so a kanji is always set in a kanji face and a word in a Hangul one */
export const KB_FONT = { kan: `'Dela Gothic One', 'Black Han Sans', sans-serif`, ko: `'Black Han Sans', 'Noto Sans KR', sans-serif`, num: `'Oswald', 'Arial Narrow', sans-serif`,
  stamp: `'Shippori Mincho B1', 'Dela Gothic One', serif`, body: `'Noto Sans KR', system-ui, sans-serif` } as const;
/** every kanji the interface shows: the kanji faces are fetched cut down to these alone (Google Fonts' text=, a few KB).
 *  A kanji used anywhere in the shell must be listed here (tests/kanban.test.ts reads the sources) */
export const KANJI = '歯車屋峠競庫見走設定優勝速確消音操作視点保存開発止再続終';
/** the Google Fonts sheets: the kanji faces cut to KANJI; Black Han Sans and Oswald (Google slices the Hangul by range) */
export const FONT_SHEETS = [
  `https://fonts.googleapis.com/css2?family=Dela+Gothic+One&family=Shippori+Mincho+B1:wght@800&text=${encodeURIComponent(KANJI)}&display=swap`,
  'https://fonts.googleapis.com/css2?family=Black+Han+Sans&family=Oswald:wght@500;600;700&family=Noto+Sans+KR:wght@400;700&display=swap' ];

const slant = (h: number) => Math.round(h * Math.tan(12 * Math.PI / 180));
export const KANBAN_CSS = `
:root{--kb-sumi:${KB.sumi};--kb-sumi2:${KB.sumi2};--kb-veil:${KB.veil};--kb-washi:${KB.washi};--kb-hai:${KB.hai};--kb-shu:${KB.shu};--kb-kiiro:${KB.kiiro};--kb-midori:${KB.midori};--kb-ai:${KB.ai};
  --kb-kan:${KB_FONT.kan};--kb-ko:${KB_FONT.ko};--kb-num:${KB_FONT.num};--kb-stamp:${KB_FONT.stamp};--kb-body:${KB_FONT.body};--kb-t:160ms}
.kb-ic{width:28px;height:28px;flex:none;display:block}
.kb-kan{font-family:var(--kb-kan);font-weight:400;line-height:1}
.kb-word{font-family:var(--kb-ko);font-weight:400;line-height:1;letter-spacing:.03em}
.kb-num{font-family:var(--kb-num);font-weight:600;font-variant-numeric:tabular-nums;line-height:1}
.kb-tate{font-family:var(--kb-kan);font-size:13px;line-height:1.05;letter-spacing:.08em;opacity:.55;text-align:center}
.kb-hanko{display:inline-grid;place-items:center;width:34px;height:34px;background:var(--kb-shu);color:var(--kb-washi);font:20px/1 var(--kb-stamp);font-weight:800;transform:rotate(-4deg);border-radius:3px;flex:none}
.kb-hanko.kb-big{width:64px;height:64px;font-size:38px}
.kb-press{-webkit-tap-highlight-color:transparent;user-select:none;-webkit-user-select:none;cursor:pointer;border:0;margin:0;font:inherit;color:inherit}
.kb-press:focus-visible{outline:2px solid var(--kb-washi);outline-offset:2px}
.kb-press:disabled{cursor:default;color:var(--kb-hai)}
/* ---- an icon tile: a flat veil square, the icon in washi; pressed or on: washi ground, sumi icon ---- */
.kb-tile{width:52px;height:52px;display:grid;place-items:center;background:var(--kb-veil);color:var(--kb-washi);padding:0;flex:none}
.kb-tile:active:not(:disabled),.kb-tile[aria-pressed="true"]{background:var(--kb-washi);color:var(--kb-sumi)}
.kb-tile.kb-s{width:44px;height:44px}.kb-tile.kb-s .kb-ic{width:24px;height:24px}
.kb-tile.kb-l .kb-ic{width:40px;height:40px}
/* ---- the main action: a vermilion plate, its left edge slanted 12 degrees; an icon and a kanji or one word ---- */
.kb-go{display:inline-flex;align-items:center;gap:12px;height:64px;padding:0 32px 0 ${slant(64) + 14}px;background:var(--kb-shu);color:var(--kb-washi);clip-path:polygon(${slant(64)}px 0,100% 0,100% 100%,0 100%)}
.kb-go .kb-ic{width:30px;height:30px}.kb-go .kb-kan{font-size:40px}.kb-go .kb-word{font-size:26px}
.kb-go:active:not(:disabled){filter:brightness(.88)}.kb-go:disabled{background:var(--kb-hai)}
/* ---- a menu bar: veil, an icon, one word, a small kanji at its end; the main one vermilion and slanted ---- */
.kb-mi{display:grid;grid-template-columns:52px 1fr 34px;align-items:center;width:250px;height:50px;background:var(--kb-veil);color:var(--kb-washi);text-align:left;padding:0}
.kb-mi .kb-ic{justify-self:center;width:26px;height:26px}.kb-mi .kb-word{font-size:22px}.kb-mi .kb-tate{font-size:14px}
.kb-mi.kb-main{background:var(--kb-shu);width:286px;height:58px;clip-path:polygon(${slant(58)}px 0,100% 0,100% 100%,0 100%);grid-template-columns:${52 + slant(58)}px 1fr 38px;opacity:1}
.kb-mi.kb-main .kb-ic{margin-left:${slant(58)}px}.kb-mi.kb-main .kb-word{font-size:26px}.kb-mi.kb-main .kb-tate{font-size:16px;opacity:.75}
.kb-mi:active:not(:disabled){background:var(--kb-washi);color:var(--kb-sumi)}.kb-mi.kb-main:active{background:var(--kb-shu);filter:brightness(.88);color:var(--kb-washi)}
.kb-mi:focus-visible{outline:2px solid var(--kb-washi);outline-offset:2px}
/* ---- a plain button (the compat button): veil, an icon, one word ---- */
.kb-btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:44px;padding:0 14px;background:var(--kb-veil);color:var(--kb-washi);font:17px/1 var(--kb-ko);letter-spacing:.03em;white-space:nowrap}
.kb-btn .kb-ic{width:22px;height:22px}
.kb-btn.kb-main{background:var(--kb-shu)}.kb-btn.kb-solid{background:var(--kb-sumi2)}
.kb-btn:active:not(:disabled),.kb-btn[aria-pressed="true"]{background:var(--kb-washi);color:var(--kb-sumi)}.kb-btn:disabled{color:var(--kb-hai)}
.kb-btn.kb-sq{width:44px;padding:0}
/* ---- the top band (noren): one sumi strip and a vermilion line under it ---- */
.kb-noren{position:relative;display:flex;align-items:center;gap:12px;height:46px;padding-right:14px;background:var(--kb-sumi);color:var(--kb-washi);box-shadow:0 4px 0 var(--kb-shu);flex:none;z-index:2}
.kb-noren>.kb-tile{width:46px;height:46px;background:transparent}.kb-noren>.kb-tile:active{background:var(--kb-washi)}
.kb-noren-t{font:21px/1 var(--kb-ko);letter-spacing:.03em;margin:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.kb-noren .kb-tate{font-size:12px;letter-spacing:.3em;white-space:nowrap}
.kb-grow{flex:1}
.kb-fig{display:inline-flex;align-items:center;gap:6px;font-size:19px}.kb-fig .kb-ic{width:20px;height:20px}.kb-fig.kb-money{color:var(--kb-kiiro)}
/* ---- the tab rail: a sumi column at the left, icons only; the tab on has a vermilion bar at its edge ---- */
.kb-rail{display:flex;flex-direction:column;width:64px;background:var(--kb-sumi);flex:none;overflow-y:auto;scrollbar-width:none}
.kb-rail>button{width:64px;height:56px;display:grid;place-items:center;background:transparent;color:var(--kb-hai);flex:none}
.kb-rail>button[aria-selected="true"]{color:var(--kb-washi);background:var(--kb-sumi2);box-shadow:inset 4px 0 0 var(--kb-shu)}
.kb-rail>button.kb-back{color:var(--kb-washi);border-bottom:2px solid var(--kb-sumi2);margin-bottom:6px}
.kb-rail>button:active{color:var(--kb-washi)}
/* ---- a settings row: an icon, its control; the name only on a long press ---- */
.kb-srow{display:grid;grid-template-columns:40px 1fr;align-items:center;gap:12px;min-height:48px;border-bottom:1px solid rgba(243,238,228,.08)}
.kb-srow>.kb-ic{width:26px;height:26px;justify-self:center}
/* three steps: rising bars, the step chosen and those under it lit */
.kb-steps{display:flex;gap:6px}
.kb-steps>button{width:54px;height:36px;display:flex;align-items:flex-end;justify-content:center;gap:3px;padding:0 0 7px;background:var(--kb-sumi2)}
.kb-steps>button>b{width:6px;background:var(--kb-hai)}.kb-steps>button.kb-lit{background:var(--kb-washi)}.kb-steps>button.kb-lit>b{background:var(--kb-sumi)}
.kb-steps>button[aria-checked="true"]{box-shadow:inset 0 -3px 0 var(--kb-shu)}
/* ten cells: tap or drag across them */
.kb-cells{display:flex;align-items:center;gap:12px;touch-action:none}
.kb-cells>div{display:grid;grid-template-columns:repeat(10,1fr);gap:3px;height:24px;width:230px;cursor:pointer}
.kb-cells>div>i{background:var(--kb-sumi2)}.kb-cells>div>i.kb-f{background:var(--kb-washi)}
.kb-cells>b{font:600 18px/1 var(--kb-num);color:var(--kb-kiiro);min-width:2.2em}
/* the maru and batsu toggle: on a vermilion square with a ring, off a grey frame with a cross */
.kb-maru{width:40px;height:40px;display:grid;place-items:center;padding:0;background:transparent;color:var(--kb-hai);box-shadow:inset 0 0 0 2px var(--kb-hai)}
.kb-maru .kb-ic{width:24px;height:24px}
.kb-maru[aria-checked="true"]{background:var(--kb-shu);color:var(--kb-washi);box-shadow:none}
/* ---- the compat fields (the engine workshop, the pause, the developers' pane): flat, the same colours ---- */
.kb-row{display:grid;gap:6px}
.kb-label{display:flex;justify-content:space-between;gap:8px;font:15px/1.2 var(--kb-ko);color:var(--kb-washi)}
.kb-label b{font:600 15px/1.2 var(--kb-num);color:var(--kb-kiiro)}
.kb-chips{display:flex;flex-wrap:wrap;gap:4px}
.kb-chips>button{min-height:36px;padding:0 12px;background:var(--kb-sumi2);color:var(--kb-washi);font:14px/1 var(--kb-body);font-weight:700;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.kb-chips>button[aria-checked="true"]{background:var(--kb-washi);color:var(--kb-sumi)}.kb-chips>button:disabled{color:var(--kb-hai)}
.kb-toggle{display:inline-flex;align-items:center;gap:10px;cursor:pointer;font:14px/1.3 var(--kb-body);font-weight:700;color:var(--kb-washi);position:relative}
.kb-toggle input{position:absolute;opacity:0;width:1px;height:1px}
.kb-toggle .kb-maru{pointer-events:none;width:32px;height:32px}
.kb-toggle input:checked+.kb-maru{background:var(--kb-shu);color:var(--kb-washi);box-shadow:none}
.kb-toggle input:focus-visible+.kb-maru{outline:2px solid var(--kb-washi);outline-offset:2px}
.kb-range{width:100%;margin:4px 0;-webkit-appearance:none;appearance:none;height:8px;background:var(--kb-sumi2)}
.kb-range::-webkit-slider-thumb{-webkit-appearance:none;width:16px;height:26px;background:var(--kb-washi);cursor:pointer}
.kb-range::-moz-range-thumb{width:16px;height:26px;border:0;border-radius:0;background:var(--kb-washi);cursor:pointer}
.kb-tabs{display:flex;flex-wrap:wrap;gap:2px;margin-bottom:12px}
.kb-tabs>button{min-height:40px;padding:0 14px;display:inline-flex;align-items:center;gap:6px;background:var(--kb-sumi);color:var(--kb-hai);font:16px/1 var(--kb-ko)}
.kb-tabs>button[aria-selected="true"]{color:var(--kb-washi);box-shadow:inset 0 -3px 0 var(--kb-shu)}
.kb-tabs .kb-ic{width:22px;height:22px}
.kb-panel{background:var(--kb-veil);color:var(--kb-washi);padding:12px 14px}
.kb-card{display:flex;flex-direction:column;gap:4px;background:var(--kb-veil);color:var(--kb-washi);padding:12px 14px;min-width:0;text-align:left}
.kb-card.kb-pick{cursor:pointer}.kb-card[aria-pressed="true"]{background:var(--kb-washi);color:var(--kb-sumi)}
.kb-card-t{font:600 20px/1.1 var(--kb-num);letter-spacing:.06em;margin:0;overflow-wrap:anywhere}
.kb-card-l{margin:0;font:13px/1.4 var(--kb-body);opacity:.8}
.kb-group{display:grid;gap:12px;align-content:start}
.kb-group-h{display:flex;align-items:center;gap:8px;margin:0;font:18px/1 var(--kb-ko)}
.kb-group-h .kb-ic{width:22px;height:22px}
.kb-note{margin:0;font:12px/1.5 var(--kb-body);color:var(--kb-hai)}
/* ---- stat cells: an icon and ten cells (washi filled, kiiro the part gained); the figure only on a long press ---- */
.kb-stat{display:grid;grid-template-columns:22px 104px;align-items:center;gap:8px}
.kb-stat .kb-ic{width:20px;height:20px}
.kb-stat>div{display:grid;grid-template-columns:repeat(10,1fr);gap:2px;height:10px}
.kb-stat>div>i{background:rgba(243,238,228,.18)}.kb-stat>div>i.kb-f{background:var(--kb-washi)}.kb-stat>div>i.kb-k{background:var(--kb-kiiro)}
/* ---- page dots: short lines, the one now long and bright ---- */
.kb-dots{display:flex;gap:5px;align-items:center}.kb-dots>i{width:14px;height:4px;background:rgba(243,238,228,.35)}.kb-dots>i.kb-on{width:26px;background:var(--kb-washi)}
/* ---- the toast: a sumi band at the top centre, a stamp and figures, two seconds ---- */
.kb-toast{position:fixed;left:50%;top:12px;transform:translate(-50%,-12px);z-index:60;display:flex;align-items:center;gap:10px;padding:6px 16px 6px 8px;background:var(--kb-sumi);color:var(--kb-washi);font:17px/1.2 var(--kb-ko);
  opacity:0;pointer-events:none;transition:opacity var(--kb-t),transform var(--kb-t);max-width:calc(100% - 32px)}
.kb-toast.kb-show{opacity:1;transform:translate(-50%,0)}.kb-toast .kb-hanko{width:30px;height:30px;font-size:18px}
/* ---- the confirm: one big icon, maru and batsu; hold the maru to stamp what cannot be undone ---- */
.kb-shade{position:fixed;inset:0;z-index:50;background:rgba(18,18,18,.66);display:grid;place-items:center;padding:16px}
.kb-dialog{display:grid;justify-items:center;gap:18px;padding:22px 28px;background:var(--kb-sumi);color:var(--kb-washi);min-width:220px;max-width:min(520px,100%)}
.kb-dialog>.kb-ic{width:56px;height:56px}
.kb-dialog-t{margin:0;font:20px/1.2 var(--kb-ko);text-align:center}
.kb-dialog-p{margin:0;font:14px/1.5 var(--kb-body);color:var(--kb-washi);opacity:.85}
.kb-dialog-a{display:flex;flex-wrap:wrap;gap:10px;justify-content:center}
.kb-dialog-a .kb-tile{width:64px;height:64px}.kb-dialog-a .kb-tile .kb-ic{width:34px;height:34px}
.kb-hold{position:relative;overflow:hidden}.kb-hold>i{position:absolute;left:0;bottom:0;height:4px;width:0;background:var(--kb-shu)}
.kb-hold.kb-holding>i{width:100%;transition:width .6s linear}
@keyframes kb-stamp{from{transform:scale(2.2) rotate(-14deg);opacity:0}70%{transform:scale(.94) rotate(-4deg);opacity:1}to{transform:scale(1) rotate(-4deg)}}
.kb-stamped{animation:kb-stamp .26s cubic-bezier(.3,1.4,.5,1) both}
/* ---- the long press's name tag: a washi tag with one word ---- */
.kb-tag{position:fixed;z-index:90;padding:6px 12px;background:var(--kb-washi);color:var(--kb-sumi);font:15px/1 var(--kb-ko);pointer-events:none;white-space:nowrap;transform:translate(-50%,calc(-100% - 10px))}
.kb-tag::after{content:'';position:absolute;left:50%;top:100%;margin-left:-7px;border:7px solid transparent;border-top-color:var(--kb-washi)}
/* ---- arrows over the scene ---- */
.kb-chev{display:grid;place-items:center;width:52px;height:72px;background:transparent;color:var(--kb-washi);padding:0}
.kb-chev .kb-ic{width:40px;height:40px;filter:drop-shadow(0 2px 2px rgba(0,0,0,.55))}.kb-chev:active .kb-ic{transform:scale(.9)}
/* ---- the slide and the fade ---- */
@keyframes kb-in-u{from{transform:translateY(14px);opacity:0}}@keyframes kb-in-l{from{transform:translateX(-18px);opacity:0}}@keyframes kb-pop{from{transform:scale(.94);opacity:0}}
.kb-in-u{animation:kb-in-u var(--kb-t) ease-out both}.kb-in-l{animation:kb-in-l var(--kb-t) ease-out both}.kb-pop{animation:kb-pop var(--kb-t) ease-out both}
@media (prefers-reduced-motion:reduce){.kb-in-u,.kb-in-l,.kb-pop,.kb-stamped{animation:none}.kb-toast,.kb-hold.kb-holding>i{transition:none}}
:root[data-calm] :is(.kb-in-u,.kb-in-l,.kb-pop,.kb-stamped){animation:none}
@media (max-width:760px),(max-height:430px){.kb-go{height:56px}.kb-go .kb-kan{font-size:34px}.kb-cells>div{width:min(230px,42vw)}}
`;

/** the language put on the page once: its CSS, its font sheets (later calls do nothing) */
export function installKanban(doc: Document = document): void { if (doc.getElementById('kb-style')) return;
  for (const href of FONT_SHEETS) { const l = doc.createElement('link'); l.rel = 'stylesheet'; l.href = href; doc.head.append(l); }
  const s = doc.createElement('style'); s.id = 'kb-style'; s.textContent = KANBAN_CSS; doc.head.append(s); installNameTags(doc); }

// ---- the long press's name tag (docs/systems/145 §4-4): any element with data-name shows its one-word name when held
// half a second (a mouse: when it rests on it); the press that showed it does not also click ----
let tag: HTMLElement | null = null, tagT = 0, swallow = false;
const hideTag = () => { clearTimeout(tagT); tag?.remove(); tag = null; };
/** the name tag taken away (a screen changed under it) */
export const hideNameTag = hideTag;
function showTag(doc: Document, t: HTMLElement) { hideTag(); const name = t.dataset.name; if (!name) return; const r = t.getBoundingClientRect();
  tag = doc.createElement('div'); tag.className = 'kb-tag'; tag.textContent = name; tag.setAttribute('role', 'tooltip');
  const x = Math.max(60, Math.min((doc.defaultView?.innerWidth ?? 800) - 60, r.left + r.width / 2)); tag.style.left = `${x}px`;
  if (r.top < 56) { tag.style.top = `${r.bottom + 46}px`; } else tag.style.top = `${r.top}px`; doc.body.append(tag); }
function installNameTags(doc: Document) { let start: [number, number] | null = null;
  doc.addEventListener('pointerdown', e => { const t = (e.target as HTMLElement | null)?.closest?.<HTMLElement>('[data-name]'); hideTag(); if (!t) return; start = [e.clientX, e.clientY];
    if (e.pointerType !== 'mouse') tagT = setTimeout(() => { showTag(doc, t); swallow = true; }, 500) as unknown as number; }, true);
  doc.addEventListener('pointermove', e => { if (start && Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 10) { clearTimeout(tagT); start = null; } }, true);
  const up = () => { clearTimeout(tagT); start = null; if (tag && !swallow) hideTag(); else if (tag) setTimeout(hideTag, 900); };
  doc.addEventListener('pointerup', up, true); doc.addEventListener('pointercancel', up, true);
  doc.addEventListener('click', e => { if (swallow) { swallow = false; e.stopPropagation(); e.preventDefault(); } }, true);
  doc.addEventListener('contextmenu', e => { if ((e.target as HTMLElement | null)?.closest?.('[data-name]')) e.preventDefault(); }, true);
  doc.addEventListener('pointerover', e => { if (e.pointerType !== 'mouse') return; const t = (e.target as HTMLElement | null)?.closest?.<HTMLElement>('[data-name]');
    clearTimeout(tagT); if (!t) { hideTag(); return; } if (tag?.textContent === t.dataset.name) return; tagT = setTimeout(() => showTag(doc, t), 380) as unknown as number; }, true);
  doc.addEventListener('pointerout', e => { if (e.pointerType === 'mouse' && !(e.relatedTarget as HTMLElement | null)?.closest?.('[data-name]')) hideTag(); }, true); }

/** the cells lit for a share 0..1 of ten (a share above nothing shows at least one) */
export const cellsLit = (k: number): number => !(k > 0) ? 0 : Math.max(1, Math.min(10, Math.round(k * 10)));
