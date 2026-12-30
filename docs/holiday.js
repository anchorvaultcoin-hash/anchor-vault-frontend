// Новогодняя сцена: снег, снеговики и Санта на санях, за которым сыплются монеты.
// Сама появляется 20 декабря и сама исчезает после 10 января, каждый год. Просмотр в другое время: ?ny=1
(function () {
  'use strict';
  const now = new Date(), m = now.getMonth(), d = now.getDate(), ask = new URLSearchParams(location.search).get('ny');
  const season = (m === 11 && d >= 20) || (m === 0 && d <= 10);
  if (ask === '0' || (!season && ask !== '1')) return;
  const YEAR = now.getFullYear() + (m === 0 ? 0 : 1), KEY = 'av_ny_off';
  const TX = {
    ru: { ribbon: `С Новым ${YEAR} годом!`, news: `🎄 С Новым ${YEAR} годом! Пусть ваши монеты всегда лежат в сейфе`, off: 'Выключить снег', on: 'Включить снег' },
    en: { ribbon: `Happy New Year ${YEAR}!`, news: `🎄 Happy New Year ${YEAR}! May your coins always rest in a vault`, off: 'Turn the snow off', on: 'Turn the snow on' },
    zh: { ribbon: `${YEAR} 新年快乐！`, news: `🎄 ${YEAR} 新年快乐！愿您的币始终安放在保险库中`, off: '关闭雪花', on: '开启雪花' },
  };
  // Язык — по адресу страницы. Атрибут lang не годится: переводчик браузера ставит в него свой язык.
  const lang = () => { const m = location.pathname.match(/^\/(en|zh)\//); return m ? m[1] : 'ru'; };
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ── рисунки ───────────────────────────────────────────────────────────────────────────────────────────────────────
  const spin = (vals, dur, begin = 0) => `<animateTransform attributeName="transform" type="rotate" values="${vals}" dur="${dur}s" begin="${begin}s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1" keyTimes="0;.5;1"/>`;
  // Галоп: t — доля шага. Толчок назад → нога сложилась → вынос вперёд → касание → снова толчок.
  const GAIT = 0.56, KT = '0;.22;.46;.6;1';
  const turn = (v, x, y, t0) => `<animateTransform attributeName="transform" type="rotate" values="${v.map((q) => `${q} ${x} ${y}`).join(';')}" keyTimes="${KT}" dur="${GAIT}s" begin="${(-GAIT * t0).toFixed(3)}s" repeatCount="indefinite"/>`;
  function leg(x, y, t0, dark) {                      // x,y — верх ноги; плюс — назад, минус — вперёд
    const c = dark ? '#6b4123' : '#a06b3f';
    return `<g>${turn([52, 22, -56, -44, 52], x, y, t0)}<path d="M${x} ${y}v13" stroke="${c}" stroke-width="5.6" stroke-linecap="round"/>` +
      `<g>${turn([14, 104, 34, 0, 14], x, y + 13, t0)}<path d="M${x} ${y + 13}v12" stroke="${c}" stroke-width="3.6" stroke-linecap="round"/>` +
      `<g>${turn([30, 40, 10, -20, 30], x, y + 25, t0)}<path d="M${x - 1.6} ${y + 25}h4.2l1.6 4h-6.6z" fill="#1c100a" stroke="#1c100a" stroke-width="1.4" stroke-linejoin="round"/></g></g></g>`;
  }
  function deer(x, lead, i) {
    const t = 0.31 * i, sec = (-GAIT * t).toFixed(3);          // олени бегут не в ногу
    return `<g transform="translate(${x} 34)"><g><animateTransform attributeName="transform" type="translate" values="0 2;0 -6;0 2" dur="${GAIT}s" begin="${sec}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"/>` +
      `<g><animateTransform attributeName="transform" type="rotate" values="5 32 40;-7 32 40;5 32 40" dur="${GAIT}s" begin="${sec}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"/>` +
      leg(19, 45, t + 0.12, 1) + leg(49, 44, t + 0.62, 1) +
      `<path d="M10 33q-6-3-5-8 6 1 9 6z" fill="#f4e6d2"/>` +
      `<path d="M9 38c0-9 8-12 19-11 11 1 19 0 26 3 6 3 6 14-1 18-9 4-27 5-36 1-6-2-8-6-8-11z" fill="url(#nyDeer)"/><path d="M17 47c9 4 25 3 33-1-2 4-9 6-17 6s-14-2-16-5z" fill="#e8cda6"/>` +
      `<path d="M44 32c7-5 10-12 12-20l11 4c-1 11-6 22-14 29z" fill="url(#nyDeer)"/>` +
      `<path d="M58 7C55 1 50 0 47-6M54 0l-8 1M63 6c1-6-2-9 0-15M63-1l6-5" stroke="#e3bd85" stroke-width="2.3" fill="none" stroke-linecap="round"/>` +
      `<path d="M57 9l-8-3 5 8z" fill="#8a5a33"/><path d="M55 14c0-7 6-9 11-7 6 2 13 6 13 10 0 4-6 5-10 4-7 0-14-1-14-7z" fill="url(#nyDeer)"/><path d="M71 20c4 1 8-1 8-3 0 4-4 6-8 5z" fill="#e8cda6"/>` +
      `<circle cx="66" cy="12.5" r="1.7" fill="#1b0f08"/><circle cx="66.6" cy="12" r=".6" fill="#fff"/>` +
      (lead ? `<circle cx="79" cy="15.5" r="7" fill="#ff3b30" opacity=".28"/><circle cx="79" cy="15.5" r="3.6" fill="#ff3b30"/><circle cx="78" cy="14.4" r="1.1" fill="#ffc9c4"/>` : `<circle cx="78.6" cy="15.6" r="2.4" fill="#2b1a10"/>`) +
      `<path d="M45 29c5 6 6 13 3 19M55 22l10 4" stroke="#c4202b" stroke-width="3.2" fill="none" stroke-linecap="round"/><circle cx="49.5" cy="40" r="2.5" fill="#ffd25e" stroke="#b07a13" stroke-width=".6"/>` +
      leg(16, 46, t, 0) + leg(46, 45, t + 0.5, 0) + `</g></g></g>`;
  }
  const coinDot = (x, y, r, c) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" stroke="#fff3c9" stroke-width=".9"/>`;
  function santa(text) {
    return `<svg viewBox="0 0 640 128" width="640" height="128" fill="none" aria-hidden="true"><defs>` +
      `<linearGradient id="nyDeer" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#b9824f"/><stop offset="1" stop-color="#8a5a33"/></linearGradient>` +
      `<linearGradient id="nyRed" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ef3e42"/><stop offset="1" stop-color="#a5121d"/></linearGradient>` +
      `<linearGradient id="nyGold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffe9a3"/><stop offset="1" stop-color="#d29a26"/></linearGradient>` +
      `<linearGradient id="nySack" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#a8743d"/><stop offset="1" stop-color="#6b431d"/></linearGradient></defs>` +
      // лента с поздравлением
      `<g>${spin('-1.6 262 70;1.6 262 70;-1.6 262 70', 2.6)}<path d="M230 70q18 6 34 8" stroke="url(#nyGold)" stroke-width="1.8"/>` +
      `<path d="M4 50q56-9 114 0t112 0v38q-56 9-112 0T4 88l13-19z" fill="url(#nyRed)" stroke="url(#nyGold)" stroke-width="2.2" stroke-linejoin="round"/>` +
      `<path id="nyTx" d="M20 75q50-8 98 0t104 0"/><text font-family="Georgia,'Times New Roman',serif" font-weight="700" font-size="20" fill="#fff6d8" text-anchor="middle"><textPath href="#nyTx" startOffset="50%">${text}</textPath></text></g>` +
      `<g><animateTransform attributeName="transform" type="translate" values="0 0;0 3;0 0" dur="1.5s" repeatCount="indefinite"/>` +
      // мешок с монетами
      coinDot(274, 42, 6, '#f7931a') + coinDot(285, 38, 6, '#345d9d') + coinDot(295, 43, 6, '#26a17b') +
      `<path d="M264 84c-9-20-6-36 8-39 8 5 17 5 25 0 12 5 13 23 6 39z" fill="url(#nySack)"/><path d="M270 47c9 5 20 5 28 0" stroke="#ffd25e" stroke-width="2.6" stroke-linecap="round"/>` +
      // Санта
      `<path d="M304 86c-4-20 3-34 15-34s18 14 16 34z" fill="url(#nyRed)"/><path d="M304 78h31" stroke="#1d1d22" stroke-width="4.4"/><rect x="317" y="75.4" width="6.4" height="5.4" rx="1" fill="none" stroke="#ffd25e" stroke-width="1.6"/>` +
      `<g>${spin('-14 312 58;22 312 58;-14 312 58', 1.1)}<path d="M312 58l-9-17" stroke="#d62a33" stroke-width="7.6" stroke-linecap="round"/><circle cx="302" cy="38" r="4.6" fill="#fff"/><circle cx="301" cy="34.5" r="4" fill="#1f7a3a"/></g>` +
      `<circle cx="321" cy="41" r="9.4" fill="#f6cda8"/><path d="M311 41c0 13 6 20 13 19 6 0 9-8 7-17-3 3-6 3-8 2-4 1-8-1-12-4z" fill="#fff"/><path d="M322 46c3-2 6-2 9 0" stroke="#e9e9ee" stroke-width="2.4" stroke-linecap="round"/>` +
      `<circle cx="325.6" cy="39" r="1.3" fill="#23140b"/><circle cx="330.6" cy="42" r="2" fill="#f29c8e"/>` +
      `<path d="M311 34c1-11 9-17 17-14 3 2 4 7 4 13z" fill="url(#nyRed)"/><path d="M322 20c-9-6-19-3-22 7" stroke="#c4202b" stroke-width="6" stroke-linecap="round"/><circle cx="299" cy="29" r="4.2" fill="#fff"/><path d="M311 34.5q11-3 21.6 0" stroke="#fff" stroke-width="5.4" stroke-linecap="round"/>` +
      `<path d="M325 60l19 5" stroke="#d62a33" stroke-width="7.6" stroke-linecap="round"/><path d="M341 64.5l3 .8" stroke="#fff" stroke-width="8"/><circle cx="349" cy="66.5" r="4" fill="#1f7a3a"/>` +
      // сани
      `<path d="M254 72c-4 18 2 34 16 36h72c15 0 22-13 21-33-11 1-15 8-27 8h-48c-15 0-21-3-34-11z" fill="url(#nyRed)" stroke="url(#nyGold)" stroke-width="2.4" stroke-linejoin="round"/>` +
      `<g stroke="#ffd98a" stroke-width="1.8" stroke-linecap="round"><circle cx="306" cy="95" r="5.6"/><path d="M306 87.5v14.5M300 98c1 5 11 5 12 0M302.6 92h6.8"/><path d="M276 97q8-7 16 0M320 97q8-7 16 0" stroke-width="1.3"/></g>` +
      `<path d="M276 108v8M334 108v8" stroke="#d29a26" stroke-width="3"/><path d="M252 117h104c14 0 19-12 9-17" stroke="url(#nyGold)" stroke-width="4" stroke-linecap="round"/></g>` +
      `<path d="M350 66q28 14 68 8M350 67q70 24 144 7M350 68q110 32 220 6" stroke="#ffd98a" stroke-width="1.3" opacity=".9"/>` +
      deer(372, 0, 0) + deer(448, 0, 1) + deer(524, 1, 2) + `</svg>`;
  }
  function snowman(right) {
    const scarf = right ? '#1f8f62' : '#d0252f';
    const hat = right
      ? `<path d="M31 26c2-13 14-19 23-13 4 3 5 8 5 13z" fill="#d0252f"/><path d="M52 12c7-3 13 1 14 8" stroke="#d0252f" stroke-width="6" stroke-linecap="round"/><circle cx="67" cy="23" r="4.4" fill="#fff"/><path d="M29 27h32" stroke="#fff" stroke-width="6.6" stroke-linecap="round"/>`
      : `<path d="M33 24V8q12-4 24 0v16z" fill="#1c2434"/><path d="M33 20h24" stroke="#ffd25e" stroke-width="4"/><path d="M27 25h36" stroke="#1c2434" stroke-width="5" stroke-linecap="round"/>`;
    const coin = right ? `<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -17;0 0" dur="1.3s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".2 .8 .5 1;.5 0 .8 .2"/><circle cx="8" cy="40" r="7.4" fill="#f7931a" stroke="#ffe0a8" stroke-width="1.4"/><path d="M6 36v8M6 36h3.2a2 2 0 010 4H6h3.8a2 2 0 010 4H6M7.4 34.6V36M7.4 44v1.4" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/></g>` : '';
    return `<svg viewBox="-4 -2 98 118" fill="none" aria-hidden="true"><ellipse cx="45" cy="110" rx="46" ry="8" fill="#eaf4ff"/>` +
      `<g>${spin('-2.4 45 108;2.4 45 108;-2.4 45 108', 2.8, right ? -1 : 0)}` +
      `<g>${right ? '' : spin('12 66 62;-26 66 62;12 66 62', 1)}<path d="M66 62l19-13M79 53l1-8M79 53l8 0" stroke="#7a4d28" stroke-width="3" stroke-linecap="round"/></g>` +
      `<path d="M24 62L9 50M13 53l-6 1M13 53l1-7" stroke="#7a4d28" stroke-width="3" stroke-linecap="round"/>${coin}` +
      `<circle cx="45" cy="88" r="23" fill="#fff"/><path d="M24 97a23 23 0 0042 0 30 30 0 01-42 0z" fill="#cfe2f6"/><circle cx="45" cy="60" r="17.5" fill="#fff"/><path d="M29 67a17.5 17.5 0 0032 0 24 24 0 01-32 0z" fill="#d8e8f8"/><circle cx="45" cy="35" r="14" fill="#fff"/>` +
      `<g fill="#243044"><circle cx="45" cy="57" r="1.9"/><circle cx="45" cy="65" r="1.9"/><circle cx="45" cy="82" r="2.1"/><circle cx="45" cy="92" r="2.1"/><circle cx="40" cy="33" r="1.9"/><circle cx="50" cy="33" r="1.9"/></g>` +
      `<path d="${right ? 'M45 36l-14 3.4 14 1.6z' : 'M45 36l14 3.4-14 1.6z'}" fill="#ff8a24"/><path d="M39 42q6 4.6 12 0" stroke="#243044" stroke-width="1.5" stroke-linecap="round"/><g fill="#ffb7ae"><circle cx="36" cy="38.5" r="2"/><circle cx="54" cy="38.5" r="2"/></g>` +
      `<path d="M31 47q14 8 28 0" stroke="${scarf}" stroke-width="6.6" stroke-linecap="round"/><path d="M${right ? 36 : 54} 50l${right ? -3 : 3} 15" stroke="${scarf}" stroke-width="6" stroke-linecap="round"/>${hat}</g></svg>`;
  }

  // ── страница ──────────────────────────────────────────────────────────────────────────────────────────────────────
  const css = document.createElement('style');
  css.textContent = `#nyCv,.ny-s,.ny-m{position:fixed;pointer-events:none}#nyCv{inset:0;width:100%;height:100%;z-index:45}.ny-s{left:0;top:0;z-index:46;will-change:transform;filter:drop-shadow(0 3px 5px rgba(0,0,0,.45))}.ny-s svg{display:block}` +
    `.ny-m{bottom:-5px;z-index:44;width:88px;filter:drop-shadow(0 2px 6px rgba(0,0,0,.4))}.ny-m svg{display:block;width:100%;height:auto}.ny-m.l{left:8px}.ny-m.r{right:8px}` +
    `.ny-b{position:fixed;right:10px;bottom:112px;z-index:47;width:30px;height:30px;border-radius:50%;border:1px solid rgba(255,255,255,.35);background:rgba(8,18,36,.8);color:#e8f3ff;font:600 15px/1 system-ui;cursor:pointer;padding:0}.ny-b:hover{border-color:#ffd25e}` +
    `.ny-off #nyCv,.ny-off .ny-s,.ny-off .ny-m{display:none}.ny-off .ny-b{bottom:10px;opacity:.75}@media(max-width:700px){.ny-s{filter:none}.ny-m{width:54px}.ny-m.l{left:2px}.ny-m.r{right:2px}.ny-b{bottom:70px;right:6px}}@media print{#nyCv,.ny-s,.ny-m,.ny-b{display:none}}`;
  document.head.appendChild(css);
  const add = (tag, cls, html, to = document.body) => { const e = document.createElement(tag); e.className = cls; e.translate = false; if (html) e.innerHTML = html; to.appendChild(e); return e; };

  // поздравление — первой строкой новостей
  const box = document.querySelector('#v2news .v2news-w');
  const hello = box && document.createElement('span');
  if (hello) { hello.className = 'v2news-i'; hello.translate = false; box.insertBefore(hello, box.firstChild); }
  if (still) { const put = () => { if (hello) hello.textContent = TX[lang()].news; }; put(); new MutationObserver(put).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] }); return; }

  const cv = document.createElement('canvas'); cv.id = 'nyCv'; cv.setAttribute('aria-hidden', 'true'); document.body.appendChild(cv);
  const g = cv.getContext('2d'), fly = add('div', 'ny-s', santa(TX[lang()].ribbon)), btn = add('button', 'ny-b', '❄');
  add('div', 'ny-m l', snowman(false)); add('div', 'ny-m r', snowman(true)); btn.type = 'button';
  const root = document.documentElement, off = () => root.classList.contains('ny-off');
  function words() {
    const t = TX[lang()], tp = fly.querySelector('textPath');
    if (hello) hello.textContent = t.news; if (tp) tp.textContent = t.ribbon;
    btn.title = off() ? t.on : t.off; btn.setAttribute('aria-label', btn.title);
  }
  try { if (localStorage.getItem(KEY) === String(YEAR)) root.classList.add('ny-off'); } catch (_) { /* хранилище закрыто */ }
  btn.addEventListener('click', () => { root.classList.toggle('ny-off'); try { if (off()) localStorage.setItem(KEY, String(YEAR)); else localStorage.removeItem(KEY); } catch (_) { /* то же */ } words(); if (!off()) start(); });
  new MutationObserver(words).observe(root, { attributes: true, attributeFilter: ['lang'] }); words();

  // ── монеты: нарисованы заранее, в полёте крутятся ─────────────────────────────────────────────────────────────────
  const COIN = 40;
  function mint(fill, rim, draw) {
    const c = document.createElement('canvas'); c.width = c.height = COIN * 2; const x = c.getContext('2d'); x.scale(2, 2); x.translate(COIN / 2, COIN / 2);
    x.beginPath(); x.arc(0, 0, 18, 0, 7); x.fillStyle = rim; x.fill(); x.beginPath(); x.arc(0, 0, 15.4, 0, 7); x.fillStyle = fill; x.fill();
    x.strokeStyle = x.fillStyle = '#fff'; x.lineWidth = 3; x.lineCap = x.lineJoin = 'round'; draw(x); return c;
  }
  const line = (x, ...p) => { x.beginPath(); x.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) x.lineTo(p[i], p[i + 1]); x.stroke(); };
  const anchor = (x) => { x.strokeStyle = '#6a4300'; x.lineWidth = 2.4; x.beginPath(); x.arc(0, -8, 2.6, 0, 7); x.stroke(); line(x, 0, -5, 0, 10); line(x, -5, -2, 5, -2); x.beginPath(); x.arc(0, 1, 9, 0.25, Math.PI - 0.25); x.stroke(); };
  const COINS = [
    mint('#f7931a', '#ffd9a0', (x) => { x.lineWidth = 2.8; line(x, -4, -8, -4, 8); x.beginPath(); x.moveTo(-4, -8); x.lineTo(1, -8); x.arc(1, -4, 4, -1.57, 1.57); x.lineTo(-4, 0); x.moveTo(1, 0); x.arc(2, 4, 4, -1.57, 1.57); x.lineTo(-4, 8); x.stroke(); line(x, -1.5, -11, -1.5, -8); line(x, -1.5, 8, -1.5, 11); }),
    mint('#5a6ee0', '#cfd7ff', (x) => { x.beginPath(); x.moveTo(0, -11); x.lineTo(6.6, 0.4); x.lineTo(0, 4.2); x.lineTo(-6.6, 0.4); x.closePath(); x.fill(); x.globalAlpha = 0.75; x.beginPath(); x.moveTo(-6.6, 2.6); x.lineTo(0, 6.4); x.lineTo(6.6, 2.6); x.lineTo(0, 11.4); x.closePath(); x.fill(); }),
    mint('#345d9d', '#cfe0f7', (x) => { line(x, 0, -9, -3.4, 8, 6, 8); line(x, -6, 2.4, 4, -1.8); }),
    mint('#26a17b', '#c4f0df', (x) => { line(x, -7, -7, 7, -7); line(x, 0, -7, 0, 10); x.lineWidth = 2; x.beginPath(); x.ellipse(0, -1, 9, 2.7, 0, 0, 7); x.stroke(); }),
    mint('#ffcf4d', '#fff0bd', anchor),
  ];

  // ── движение ──────────────────────────────────────────────────────────────────────────────────────────────────────
  let W = 0, H = 0, S = 1, small = false, snow = [], coins = [], raf = 0, last = 0, x = 0, base = 0, wait = 0, trail = 0, hoof = 0;
  const rnd = (a, b) => a + Math.random() * (b - a);
  function flake(any) { const r = Math.random() < 0.14 ? rnd(4, 6.4) : rnd(0.9, 2.7); return { x: rnd(0, W), y: any ? rnd(0, H) : -8, r, v: 16 + r * 13, a: rnd(0, 7), w: rnd(0.4, 1.3), o: rnd(0.45, 0.95) }; }
  function size() {
    const k = Math.min(devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; small = W < 700; S = small ? 0.5 : W < 1100 ? 0.62 : 0.72;
    cv.width = W * k; cv.height = H * k; g.setTransform(k, 0, 0, k, 0, 0);
    snow = Array.from({ length: small ? 34 : 85 }, () => flake(true));
  }
  function again() { x = -640 * S - 30; const h = document.querySelector('header'), top = Math.max(0, h ? h.getBoundingClientRect().bottom : 0) + 22; base = rnd(top, Math.max(top + 30, Math.min(top + 170, H - 240))); }
  function star(f) { g.lineWidth = 0.9; g.beginPath(); for (let i = 0; i < 6; i++) { const q = f.a * 0.4 + i * Math.PI / 3, c = Math.cos(q), s = Math.sin(q); g.moveTo(f.x, f.y); g.lineTo(f.x + c * f.r, f.y + s * f.r); const mx = f.x + c * f.r * 0.6, my = f.y + s * f.r * 0.6; for (const z of [-0.6, 0.6]) { g.moveTo(mx, my); g.lineTo(mx + Math.cos(q + z) * f.r * 0.36, my + Math.sin(q + z) * f.r * 0.36); } } g.stroke(); }
  function drop(px, py, vx, k) { if (coins.length < (small ? 45 : 110)) coins.push({ x: px, y: py, vx: vx + rnd(-30, 30), vy: rnd(-70, 25), r: rnd(6.5, 10.5) * k * (small ? 0.8 : 1), a: rnd(0, 7), w: rnd(4, 9), t: 0, life: rnd(2.2, 3.6), c: COINS[Math.random() * COINS.length | 0] }); }
  function tick(ts) {
    raf = 0; if (off()) { g.clearRect(0, 0, W, H); return; }
    const dt = Math.min(0.05, last ? (ts - last) / 1000 : 0.016), T = ts / 1000; last = ts;
    g.clearRect(0, 0, W, H);
    g.fillStyle = g.strokeStyle = '#fff';
    for (const f of snow) {
      f.a += dt * f.w; f.y += f.v * dt; f.x += Math.sin(f.a) * 14 * dt; if (f.y > H + 8) Object.assign(f, flake(false));
      g.globalAlpha = f.o; if (f.r > 3.5) star(f); else { g.beginPath(); g.arc(f.x, f.y, f.r, 0, 7); g.fill(); }
    }
    if (wait > 0) { wait -= dt; if (wait <= 0) again(); } else {
      const v = small ? 95 : 150; x += v * dt; const y = base + Math.sin(T * 1.25) * 13, tilt = Math.cos(T * 1.25) * -2.2;
      fly.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) rotate(${tilt.toFixed(2)}deg) scale(${S})`; fly.style.transformOrigin = '0 0';
      const q = tilt * Math.PI / 180, at = (px, py) => [x + (px * Math.cos(q) - py * Math.sin(q)) * S, y + (px * Math.sin(q) + py * Math.cos(q)) * S];
      const seen = x + 640 * S > 0 && x < W;
      trail += dt * (small ? 7 : 15); while (trail > 1) { trail--; if (seen) { const [a, b] = at(rnd(256, 292), rnd(48, 74)); drop(a, b, v * 0.25, 1); } }
      hoof += dt * (small ? 5 : 11); while (hoof > 1) { hoof--; if (seen) { const n = Math.random() * 3 | 0, [a, b] = at(372 + n * 76 + (Math.random() < 0.5 ? 14 : 50), 104); drop(a, b, v * 0.1, 0.72); } }
      if (x > W + 30) wait = rnd(3, 6);
    }
    coins = coins.filter((c) => c.t < c.life && c.y < H + 20);
    for (const c of coins) {
      c.t += dt; c.vy += 150 * dt; c.x += c.vx * dt; c.y += c.vy * dt; c.a += c.w * dt; c.vx *= 1 - 0.5 * dt;
      g.globalAlpha = Math.min(1, (c.life - c.t) * 1.6); const s = Math.cos(c.a), w = Math.max(0.12, Math.abs(s)) * c.r * 2;
      g.drawImage(c.c, c.x - w / 2, c.y - c.r, w, c.r * 2);
    }
    g.globalAlpha = 1; raf = requestAnimationFrame(tick);
  }
  function start() { if (!raf) { last = 0; raf = requestAnimationFrame(tick); } }
  addEventListener('resize', size, { passive: true });
  size(); again(); if (ask === '1') x = -200; start();
})();
