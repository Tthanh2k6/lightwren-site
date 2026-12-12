// The owner's book: draws today's page, shows the code, and writes in whatever the server says was booked.
import { SETS, SLOTS, dayOf, startMs, gio, lau } from './sets.js?v=1';
import { customer, device, el, load, rnd, store } from './form.js?v=1';

const $ = (id) => document.getElementById(id);
const root = document.documentElement, touch = root.classList.contains('touch');
let skew = 0, who = '', kind = 'nail', known = new Set(), first = true;
const st = { s: rnd(8), dev: device(), code: '', day: dayOf(Date.now()), rows: [], pass: '', now: () => Date.now() + skew, mine: (k) => st.rows.find(r => r.who === who && r.k === k) };
const tag = (r) => `${r.who}${r.k}${r.c}:${r.t}:${r.ts}`;

// ---- the day page ----
function head() {
  const d = new Date(st.day + 'T12:00:00+07:00'), f = (o) => d.toLocaleDateString('vi-VN', { timeZone: 'Asia/Ho_Chi_Minh', ...o });
  const vnToday = new Date(st.now() + 7 * 3600e3).toISOString().slice(0, 10);
  $('so-d').textContent = +st.day.slice(8);
  $('so-w').textContent = `${st.day === vnToday ? 'Hôm nay' : 'Ngày mai'}, ${f({ weekday: 'long' })}`;
  $('so-m').textContent = `Tháng ${+st.day.slice(5, 7)} năm ${st.day.slice(0, 4)}`;
}
function line(c, t, n, name, svc, cls) {
  const li = el('li', `l n${n}${cls ? ' ' + cls : ''}`);
  li.style.setProperty('--t0', t); li.style.setProperty('--n', n);
  li.append(el('span', 'sr', `${gio(kind, t)} đến ${gio(kind, t + n)}: `), el('b', '', name), ' ', el('span', 's', svc));
  return li;
}
function draw() {
  const set = SETS[kind], rows = st.rows.filter(r => r.k === kind);
  head();
  $('so-ten').textContent = set.so;
  $('so-dem').textContent = `${set.seed.length + rows.length} lịch hẹn`;
  const gone = Array.from({ length: SLOTS }, (_, t) => t).filter(t => startMs(kind, st.day, t) <= st.now()).length;
  const hours = el('ol', 'hrs'); hours.setAttribute('aria-hidden', 'true');
  for (let t = 0; t < SLOTS; t++) { const h = el('li', '', gio(kind, t)); if (t % 2) h.className = 'nua'; hours.append(h); }
  const cols = set.cols.map((name, c) => {
    const col = el('section', 'col'), ol = el('ol');
    const h = el('h3', '', name); h.id = 'cot' + c; col.setAttribute('aria-labelledby', h.id);
    const items = [
      ...set.seed.filter(x => x[0] === c).map(([, t, n, ten, svc]) => [t, line(c, t, n, ten, svc)]),
      ...rows.filter(r => r.c === c).map(r => [r.t, line(c, r.t, r.n, r.name || (r.who === who ? 'Anh/chị' : `${r.may} vừa đặt`), set.svcs[r.v][0], 'moi' + (known.has(tag(r)) ? '' : ' vao') + (r.who === who ? ' minh' : ''))]),
    ].sort((a, b) => a[0] - b[0]);
    ol.append(...items.map(i => i[1])); col.append(h, ol); return col;
  });
  $('gio').style.setProperty('--gone', gone);
  $('gio').replaceChildren(hours, ...cols);
  st.rows.forEach(r => known.add(tag(r)));
}

// ---- customer form on this device ----
const say = (text) => { $('say').textContent = text; };
const cust = customer($('khach'), st, {
  look: 'Dòng tô đậm trong sổ là lịch này.',
  expired: 'Bản thử vừa được làm mới, bấm đặt lại lần nữa giúp em.',
  stale: () => next(0),
  rows: (rows) => { st.rows = rows; draw(); },
  named: () => next(0),
  after: () => { const a = el('a', 'zbtn', 'Nhắn Zalo để làm trang này'); a.href = 'https://zalo.me/0372131320'; a.dataset.track = 'dl zalo sau khi dat'; return a; },
  booked: (j) => {
    who = j.who; st.pass = j.pass;
    st.rows = [...st.rows.filter(r => r.who !== who), { ...j.booking, who }];
    started = Date.now(); draw(); cust.done(); show();
  },
});
// bring the new line into view when the book is below the form
function show() {
  const li = document.querySelector('.l.minh'); if (!li) return;
  const r = li.getBoundingClientRect();
  if (r.top < 8 || r.bottom > innerHeight - 8) li.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
}

const tabs = document.querySelectorAll('.tab');
function pick(k) {
  kind = k; document.body.dataset.k = k;
  tabs.forEach(o => o.setAttribute('aria-pressed', String(o.dataset.k === k)));
  cust.kind(k); draw(); if (st.code) drawQr();
}
tabs.forEach(b => b.addEventListener('click', () => pick(b.dataset.k)));

// ---- QR ----
const link = () => `${location.origin}/hen/?c=${st.s}-${st.code}&n=${kind}`;
function drawQr() {
  const q = window.qrcode(0, 'M'); q.addData(link()); q.make();
  const n = q.getModuleCount(), m = 2; let d = '';
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (q.isDark(y, x)) d += `M${x + m} ${y + m}h1v1h-1z`;
  const svg = $('qr'); svg.setAttribute('viewBox', `0 0 ${n + 2 * m} ${n + 2 * m}`);
  svg.innerHTML = `<rect width="100%" height="100%" fill="#fff"/><path d="${d}" fill="#141b18" shape-rendering="crispEdges"/>`;
}
function side(form) { root.classList.toggle('tu-dat', form); $('doi').textContent = form ? 'Hiện mã QR để quét' : 'Đặt thử ngay trên máy này'; }
side(touch);
$('doi').addEventListener('click', () => { const f = !root.classList.contains('tu-dat'); side(f); if (f) document.querySelector('#khach input:checked')?.focus(); });

// ---- polling: quick while someone is trying it, slower later, then stops ----
const LIMIT = 8 * 60e3;
let timer, flying = false, started = Date.now(), seen = true, failed = 0, paused = false;
const wait = () => failed ? Math.min(15000, 2000 * 2 ** failed) : Date.now() - started < 2 * 60e3 ? 1500 : 4000;
function next(ms) { clearTimeout(timer); if (seen && !document.hidden && !paused) timer = setTimeout(poll, ms ?? wait()); }
async function poll() {
  if (flying) return;
  if (Date.now() - started > LIMIT) { paused = true; $('tiep').hidden = false; return; }
  flying = true;
  const asked = Date.now();
  try {
    const j = await load(st.s);
    if (failed > 1) say('Đã nối lại. Quét mã để đặt thử.');
    failed = 0; skew = j.now - Date.now();
    const turned = j.day !== st.day; st.day = j.day;
    if (j.code !== st.code) { st.code = j.code; drawQr(); }
    apply(j.rows, turned, asked);
  } catch { if (++failed > 1) say('Chưa nối được máy chủ, đang thử lại.'); }
  flying = false; next();
}
function apply(rows, turned, asked) {
  // an answer that left the server before our own booking must not wipe it
  const own = st.rows.find(r => r.who === who); if (own && own.ts > asked + skew && !rows.some(r => r.who === who)) return;
  if (!turned && !first && JSON.stringify(rows.map(r => tag(r) + r.name)) === JSON.stringify(st.rows.map(r => tag(r) + r.name))) return cust.refresh();
  first = false;
  const fresh = rows.filter(r => !known.has(tag(r)) && r.who !== who);
  st.rows = rows;
  const last = fresh.at(-1);
  if (last) {
    started = Date.now();
    if (last.k !== kind) pick(last.k);
    const set = SETS[last.k];
    say(`${last.may} vừa đặt ${gio(last.k, last.t)}${set.voi}${set.cols[last.c]}, ${set.svcs[last.v][0].toLowerCase()} ${lau(last.n)}.`);
  }
  draw(); cust.refresh();
}
document.addEventListener('visibilitychange', () => next(0));
const so = $('demo');
new IntersectionObserver(([e]) => { const was = seen; seen = e.isIntersecting; if (seen !== was) next(0); }).observe(so);
const zf = document.querySelector('.zfloat'); zf.classList.add('nghi');
new IntersectionObserver(([e]) => zf.classList.toggle('nghi', e.isIntersecting)).observe(so);
$('tiep').addEventListener('click', () => { paused = false; started = Date.now(); $('tiep').hidden = true; next(0); });

// ---- send the link to someone ----
$('moi').addEventListener('click', async () => {
  started = Date.now();
  try {
    if (!st.code) throw 0;
    if (navigator.share) await navigator.share({ text: 'Đặt thử một giờ, lịch hiện ngay trên máy mình:', url: link() });
    else { await navigator.clipboard.writeText(link()); $('moi').textContent = 'Đã chép link, giữ trang này mở'; }
  } catch (e) { if (e?.name !== 'AbortError') $('moi').textContent = 'Máy không cho gửi link từ đây'; }
});

// ---- price buttons copy a ready message, then open Zalo ----
document.querySelectorAll('[data-goi]').forEach(a => a.addEventListener('click', () => {
  navigator.clipboard?.writeText(`Chào em, mình muốn làm trang đặt lịch gói ${a.dataset.goi}. Tiệm mình làm ..., có ... thợ, hiện đang nhận lịch bằng ...`).catch(() => {});
}));
// ?tu=tiktok in the link: count the source, because the TikTok app sends no referrer
const tu = new URLSearchParams(location.search).get('tu');
if (/^[a-z0-9-]{1,20}$/.test(tu || '') && !navigator.webdriver && !store.get('lwNoTrack')) navigator.sendBeacon?.('/t', JSON.stringify({ p: '/dat-lich/', e: 'nguon: ' + tu, r: '' }));

pick('nail'); poll();
