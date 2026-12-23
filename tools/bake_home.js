// Writes the EN/ZH translations into the HTML of docs/index.html, docs/en/index.html and docs/zh/index.html,
// so crawlers that do not run scripts see the page in its own language.
// The translations come from the page's own scripts. Run after every edit of a home page:
//   node tools/bake_home.js
const fs = require('fs'), vm = require('vm'), path = require('path');
const VOID = /^(area|base|br|col|embed|hr|img|input|link|meta|source|track|wbr)$/i;
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const escA = s => esc(s).replace(/"/g, '&quot;');

function bake(file, lang) {
  let html = fs.readFileSync(file, 'utf8');
  const changed = new Set();
  // scripts, styles and comments are blanked (same length) for searching only
  const mask = () => html.replace(/<(script|style)\b[\s\S]*?<\/\1>|<!--[\s\S]*?-->/gi, m => ' '.repeat(m.length));
  let M = mask();
  const put = (a, b, v) => { html = html.slice(0, a) + v + html.slice(b); M = mask(); };
  function rangeAt(i) { // element whose open tag starts at i
    const o = /^<([a-z][\w-]*)\b(?:"[^"]*"|'[^']*'|[^>"'])*>/i.exec(M.slice(i));
    const a = i + o[0].length;
    if (VOID.test(o[1])) return { i, a, b: a, tag: o[0] };
    const re = new RegExp('<(/?)' + o[1] + '\\b(?:"[^"]*"|\'[^\']*\'|[^>"\'])*>', 'gi');
    re.lastIndex = a; let d = 1, m;
    while ((m = re.exec(M))) { d += m[1] ? -1 : 1; if (!d) return { i, a, b: m.index, tag: o[0] }; }
    throw new Error('unclosed ' + o[0]);
  }
  const all = re => { const r = []; let m; re.lastIndex = 0; while ((m = re.exec(M))) r.push(m.index); return r; };
  const T = '<[a-z][\\w-]*\\b(?:"[^"]*"|\'[^\']*\'|[^>"\'])*?\\s';
  function el(find) {
    if (find() === undefined) return null;
    const R = () => rangeAt(find());
    const setIn = v => { const r = R(); if (html.slice(r.a, r.b) !== v) { put(r.a, r.b, v); changed.add(r.tag.slice(0, 60)); } };
    const getA = n => { const m = new RegExp('\\s' + n + '="([^"]*)"').exec(R().tag); return m ? m[1].replace(/&amp;/g, '&') : null; };
    const setA = (n, v) => {
      const r = R(), re = new RegExp('(\\s' + n + '=")[^"]*"');
      const t = re.test(r.tag) ? r.tag.replace(re, (_, p) => p + escA(v) + '"') : r.tag.replace(/\/?>$/, x => ' ' + n + '="' + escA(v) + '"' + x);
      if (t !== r.tag) { put(r.i, r.i + r.tag.length, t); changed.add(n + ' ' + v); }
    };
    let kids = null;
    const o = {
      set textContent(v) { setIn(esc(v)); }, set innerHTML(v) { setIn(v); },
      replaceChildren() { kids = ''; },
      appendChild(n) { kids = (kids || '') + n.html; if (kids !== null) o.pending = kids; },
      flush() { if (kids !== null) { setIn(kids); kids = null; } },
      getAttribute: getA, setAttribute: setA,
      set href(v) { setA('href', v); }, set title(v) { setA('title', v); },
      set lang(v) {}, addEventListener() {}, classList: { toggle() {} }, value: lang
    };
    live.push(o); return o;
  }
  const live = [];
  const byRe = re => el(() => all(new RegExp(T + re, 'gi'))[0]);
  const nth = (re) => all(new RegExp(T + re, 'gi')).map((_, n) => el(() => all(new RegExp(T + re, 'gi'))[n]));
  const document = {
    documentElement: {}, addEventListener() {},
    getElementById: id => id === 'coinRain' ? null : byRe('id="' + id + '"'),
    createTextNode: t => ({ html: esc(t) }),
    createElement: () => ({ set textContent(v) { this.html = '<span class="' + this.className + '">' + esc(v) + '</span>'; } }),
    querySelector: s => {
      let m;
      if ((m = /^#(\w+) (span|iframe)$/.exec(s))) {
        const f = () => { const i = all(new RegExp(T + 'id="' + m[1] + '"', 'gi'))[0]; if (i === undefined) return; const r = rangeAt(i), k = M.slice(r.a, r.b).search(new RegExp('<' + m[2] + '\\b')); return k < 0 ? undefined : r.a + k; };
        return el(f);
      }
      if ((m = /^(\w+)\[([\w:]+)="([^"]+)"\]$/.exec(s))) return byRe(m[2] + '="' + m[3] + '"');
      return null;
    },
    querySelectorAll: s => s === 'a[href]' ? nth('href="/(?:(?:en|zh)/)?(?:ethereum-vault|bitcoin-vault|litecoin-vault|multi-asset-vault|security|recovery|ancr-token|faq)/') : s === '[data-k]' ? nth('data-k="') : s === '[data-b]' ? nth('data-b="') : []
  };
  const window = { location: { pathname: lang === 'ru' ? '/' : '/' + lang + '/', search: '', hash: '', href: '' }, matchMedia: () => ({ matches: true }), addEventListener() {} };
  window.window = window; window.document = document;
  const ctx = vm.createContext(Object.assign(window, { console, navigator: { language: lang }, localStorage: { getItem: () => null, setItem() {} }, URLSearchParams }));
  const src = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
  for (const s of src) if (/window\.applyV2\s*=|function applyLang/.test(s)) vm.runInContext(s, ctx);
  live.forEach(o => o.flush());
  fs.writeFileSync(file, html);
  console.log(file, 'changed:', changed.size);
}
for (const l of ['ru', 'en', 'zh']) bake(path.join(__dirname, '../docs', l === 'ru' ? '' : l, 'index.html'), l);
