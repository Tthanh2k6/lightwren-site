// Live demo: shows a QR that changes every 30 s and ticks the register when a phone scans it.
(() => {
  const $ = (id) => document.getElementById(id);
  const API = '/diem-danh/api';
  const touch = document.documentElement.classList.contains('touch');
  const rnd = (n) => [...crypto.getRandomValues(new Uint8Array(n))].map(x => 'abcdefghijklmnopqrstuvwxyz234567'[x & 31]).join('');
  const store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };
  const s = rnd(8);
  let dev = store.get('ddDev');
  if (!/^[a-z0-9]{16}$/.test(dev || '')) { dev = rnd(16); store.set('ddDev', dev); }

  // ---- register ----
  const SETS = {
    lop: { ten: 'Học sinh', cot: 'Giờ vào', rows: [['Nguyễn Minh Anh', '07:24'], ['Trần Gia Bảo', '07:29'], ['Lê Khánh Linh'], ['Phạm Đức Huy']] },
    clb: { ten: 'Hội viên', cot: 'Giờ vào', rows: [['Đỗ Thu Trang', '17:52', 'còn 7 buổi'], ['Vũ Hoàng Nam', '17:58', 'còn 3 buổi'], ['Bùi Ngọc Mai'], ['Hồ Quốc Việt']], you: 'còn 11 buổi' },
    nv: { ten: 'Nhân viên', cot: 'Giờ vào', rows: [['Ngô Thanh Tùng', '07:55'], ['Đặng Mỹ Duyên', '08:06', 'trễ 6 phút'], ['Lý Anh Khoa'], ['Phan Bảo Châu']] },
  };
  let kind = 'lop', scans = [], known = 0;
  const TICK = '<svg class="tick" viewBox="0 0 32 32" role="img" aria-label="Có mặt"><path d="M6 17.5 13 25 27 6"/></svg>';
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const gio = (ts) => new Date(ts).toLocaleTimeString('vi-VN', { hour12: false });

  function row(n, name, col, note, ok, cls) {
    const tr = el('tr', cls);
    const x = el('td', 'c-x', col || '');
    if (note) x.append(el('small', '', note));
    const v = el('td', 'c-v');
    if (ok) v.innerHTML = TICK;
    tr.append(el('td', 'c-n', n), el('td', 'nm', name), x, v);
    return tr;
  }
  function draw() {
    const set = SETS[kind];
    $('h-ten').textContent = set.ten; $('h-cot').textContent = set.cot;
    const list = scans.length
      ? scans.map((r, i) => row(i + 1, r.name || `Máy vừa quét (${r.kind})`, gio(r.ts), set.you, true, 'you ok' + (i < known ? ' old' : '')))
      : [row(1, touch ? 'Bạn, chưa bấm mã' : 'Bạn, chưa quét', '', '', false, 'you')];
    set.rows.forEach((r) => list.push(row(list.length + 1, r[0], r[1], r[2], !!r[1], '')));
    $('rows').replaceChildren(...list);
    $('dem').textContent = `${scans.length + set.rows.filter(r => r[1]).length}/${list.length}`;
    known = scans.length;
  }
  const tabs = document.querySelectorAll('.so-tabs button');
  tabs.forEach(b => b.addEventListener('click', () => {
    kind = b.dataset.k;
    tabs.forEach(o => o.setAttribute('aria-pressed', String(o === b)));
    draw();
  }));

  // ---- QR ----
  let code = '', until = 0;
  const link = (k) => `${location.origin}/q/?c=${s}-${k}`;
  function drawQr() {
    const q = qrcode(0, 'M'); q.addData(link(code)); q.make();
    const n = q.getModuleCount(), m = 2;
    let d = '';
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (q.isDark(y, x)) d += `M${x + m} ${y + m}h1v1h-1z`;
    const svg = $('qr').firstElementChild;
    svg.setAttribute('viewBox', `0 0 ${n + 2 * m} ${n + 2 * m}`);
    svg.innerHTML = `<rect width="100%" height="100%" fill="#fff"/><path d="${d}" fill="#141b18" shape-rendering="crispEdges"/>`;
  }
  const say = (t) => { $('say').textContent = t; };

  // ---- polling: quick while someone is trying it, slower later, then stops ----
  const LIMIT = 8 * 60e3;
  let timer, flying = false, started = Date.now(), seen = true, failed = 0, paused = false;
  const wait = () => failed ? Math.min(15000, 2000 * 2 ** failed) : Date.now() - started < 2 * 60e3 ? 1500 : 4000;
  function next(ms) {
    clearTimeout(timer);
    if (seen && !document.hidden && !paused) timer = setTimeout(poll, ms ?? wait());
  }
  async function poll() {
    if (flying) return;
    if (Date.now() - started > LIMIT) { paused = true; $('tiep').hidden = false; $('left').textContent = 'Bản thử đang tạm dừng'; return; }
    flying = true;
    try {
      const r = await fetch(`${API}?s=${s}`, { cache: 'no-store' });
      if (!r.ok) throw 0;
      const j = await r.json();
      failed = 0;
      until = Date.now() + j.left;
      if (j.code !== code) { code = j.code; drawQr(); }
      apply(j.rows);
    } catch {
      if (++failed > 1) $('left').textContent = 'Chưa nối được máy chủ, đang thử lại';
    }
    flying = false;
    next();
  }
  function apply(rows) {
    if (JSON.stringify(rows) === JSON.stringify(scans)) return;
    const more = rows.length > scans.length;
    scans = rows; draw();
    if (!more) return;
    started = Date.now();
    say(scans.length === 1 ? 'Đã đánh dấu có mặt. Thử quét lại lần nữa xem.' : `Đã có ${scans.length} máy điểm danh.`);
  }
  setInterval(() => {
    if (until && !paused && failed < 2) $('left').textContent = `Mã đổi sau ${Math.max(0, Math.ceil((until - Date.now()) / 1000))} giây`;
  }, 500);
  document.addEventListener('visibilitychange', () => next(0));
  new IntersectionObserver(([e]) => { const was = seen; seen = e.isIntersecting; if (seen !== was) next(0); }).observe($('demo'));
  // the floating Zalo button stays away while the demo is on screen
  const zf = document.querySelector('.zfloat'); zf.classList.add('nghi');
  new IntersectionObserver(([e]) => zf.classList.toggle('nghi', e.isIntersecting), { threshold: .25 }).observe($('demo'));
  $('tiep').addEventListener('click', () => { paused = false; started = Date.now(); $('tiep').hidden = true; next(0); });

  // ---- tap on the code: this device checks itself in, through the same server check ----
  let busy = false;
  $('qr').addEventListener('click', async () => {
    if (busy || !code) return;
    busy = true;
    try {
      const r = await fetch(API, { method: 'POST', body: JSON.stringify({ a: 'scan', s, k: code, dev }) });
      const j = await r.json();
      if (r.status === 410) say('Mã vừa đổi, bấm lại giúp em.');
      else if (!r.ok) say('Chưa ghi được, bấm lại giúp em.');
      else if (j.again) say(`Máy này đã điểm danh lúc ${gio(j.ts)}, không tính lần hai.`);
    } catch { say('Chưa nối được máy chủ, bấm lại giúp em.'); }
    busy = false;
    next(0);
  });

  // ---- send a link to a friend ----
  let invite = '';
  const getInvite = async () => { invite = link((await (await fetch(`${API}?s=${s}&invite=1`, { cache: 'no-store' })).json()).invite); };
  $('moi').addEventListener('click', async () => {
    started = Date.now();
    try {
      if (!invite) await getInvite();
      if (navigator.share) {
        await navigator.share({ text: 'Bấm link này, tên bạn hiện ngay trên máy mình:', url: invite });
        say('Giữ trang này mở, bạn bè bấm là tên hiện trong sổ.');
      } else {
        await navigator.clipboard.writeText(invite);
        say('Đã chép link. Dán gửi bạn bè rồi giữ trang này mở.');
      }
    } catch (e) { if (e?.name !== 'AbortError') say('Máy không cho gửi link từ đây. Mở trang bằng Chrome hoặc Safari giúp em.'); }
  });

  // ---- price buttons copy a ready message, then open Zalo ----
  document.querySelectorAll('[data-goi]').forEach(a => a.addEventListener('click', () => {
    navigator.clipboard?.writeText(`Chào em, mình muốn làm điểm danh QR gói ${a.dataset.goi}. Danh sách khoảng ... người, hiện đang điểm danh bằng ...`).catch(() => {});
  }));

  // ?tu=tiktok in the link: count the source, because the TikTok app sends no referrer
  const tu = new URLSearchParams(location.search).get('tu');
  if (/^[a-z0-9-]{1,20}$/.test(tu || '') && !navigator.webdriver && !store.get('lwNoTrack')) navigator.sendBeacon?.('/t', JSON.stringify({ p: '/diem-danh/', e: 'nguon: ' + tu, r: '' }));

  $('ngay').textContent = new Date().toLocaleDateString('vi-VN', { weekday: 'long', day: '2-digit', month: '2-digit', year: 'numeric' });
  draw(); poll();
})();
