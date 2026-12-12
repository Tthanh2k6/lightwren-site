// The customer's side: pick service, person and time, book it, then get a slip. Used on /dat-lich/ and on /hen/.
import { SETS, SLOTS, gio, lau, busyOf, fits } from './sets.js?v=1';

const API = '/dat-lich/api';
const ABC = 'abcdefghijklmnopqrstuvwxyz234567';
export const rnd = (n) => [...crypto.getRandomValues(new Uint8Array(n))].map(x => ABC[x & 31]).join('');
export const store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };
export const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
export function device() {
  let d = store.get('dlDev');
  if (!/^[a-z0-9]{16}$/.test(d || '')) { d = rnd(16); store.set('dlDev', d); }
  return d;
}
export const load = async (s) => { const r = await fetch(`${API}?s=${s}`, { cache: 'no-store' }); if (!r.ok) throw 0; return r.json(); };
export const post = async (b) => { const r = await fetch(API, { method: 'POST', body: JSON.stringify(b) }); return { status: r.status, j: await r.json().catch(() => ({})) }; };

const SHORT = 7;      // times shown before "Giờ khác", so the button stays on the first phone screen
let uid = 0;

// st: { s, dev, code, day, now(), rows }, kept fresh by the page. on.booked(j) after a booking, on.rows(rows) after a refusal.
export function customer(box, st, on) {
  const id = 'f' + ++uid;
  let kind = 'nail', v = 0, c = 0, t = -1, all = false, shown = '', sending = false, slipKey = '';

  const form = el('form', 'fm'); form.noValidate = true;
  const alertBox = el('div', 'fm-no'); alertBox.setAttribute('role', 'alert'); alertBox.hidden = true;
  const go = el('button', 'fm-go'); go.type = 'submit';
  const group = (key) => { const f = el('fieldset', 'fm-g g-' + key); const l = el('legend'); const d = el('div', 'fm-o'); f.append(l, d); return { f, l, d }; };
  const gV = group('v'), gC = group('c'), gT = group('t');
  form.append(gV.f, gC.f, gT.f, alertBox, go, el('p', 'fm-note', 'Đặt thử thôi, không cần số điện thoại.'));
  const slip = el('div', 'slip'); slip.hidden = true;
  box.replaceChildren(form, slip);

  function radio(g, val, main, sub, on) {
    const l = el('label', 'op'), i = el('input');
    i.type = 'radio'; i.name = id + g; i.value = val; i.checked = on;
    const s = el('span'); s.append(el('b', '', main)); if (sub) s.append(' ', el('small', '', sub));
    l.append(i, s); return l;
  }
  const set = () => SETS[kind];
  const len = () => set().svcs[v][1];
  const label = (cc, tt) => `${gio(kind, tt)}${set().voi}${set().cols[cc]}`;

  function chips() {
    gV.l.textContent = set().hSvc; gC.l.textContent = set().hCol; gT.l.textContent = 'Giờ còn trống';
    gV.d.replaceChildren(...set().svcs.map(([n, x], i) => radio('v', i, n, lau(x), i === v)));
    gC.d.replaceChildren(...set().cols.map((n, i) => radio('c', i, n, '', i === c)));
    shown = ''; times();
  }
  function times() {
    const busy = busyOf(kind, st.rows), free = [];
    for (let i = 0; i < SLOTS; i++) if (fits(kind, busy, c, i, len(), st.day, st.now())) free.push(i);
    if (t < 0) t = free[0] ?? -1;
    // a time picked a moment ago stays on the list even if someone else just took it: the server is the one that says no
    const list = t >= 0 && !free.includes(t) ? [...free, t].sort((a, b) => a - b) : free;
    let cut = all || list.length <= SHORT + 1 ? list : list.slice(0, SHORT);
    if (cut !== list && t >= 0 && !cut.includes(t)) cut = [...cut.slice(0, -1), t];
    const key = [kind, v, c, t, cut, list.length].join('|');
    if (key !== shown) {
      shown = key;
      const had = gT.d.contains(document.activeElement);
      const items = cut.map((i) => radio('t', i, gio(kind, i), '', i === t));
      if (cut.length < list.length) { const b = el('button', 'op-more', 'Giờ khác'); b.type = 'button'; b.addEventListener('click', () => { all = true; times(); gT.d.querySelector('input:checked')?.focus(); }); items.push(b); }
      if (!items.length) items.push(el('p', 'fm-kin', `${set().cols[c]} đã kín giờ cho dịch vụ này, anh/chị chọn ${set().kin}.`));
      gT.d.replaceChildren(...items);
      if (had) gT.d.querySelector('input:checked')?.focus();
    }
    if (!sending) { go.textContent = t >= 0 ? `Đặt ${label(c, t)}` : 'Chưa có giờ trống'; go.disabled = t < 0; }
  }
  form.addEventListener('change', (e) => {
    const g = e.target.name.slice(id.length), x = +e.target.value;
    if (g === 'v') { v = x; t = -1; } else if (g === 'c') { c = x; t = -1; } else t = x;
    alertBox.hidden = true; times();
  });

  const say = (text) => { alertBox.replaceChildren(el('b', '', text)); alertBox.hidden = false; };
  function refuse(near, where) {
    const b = el('b', '', 'Giờ này vừa có người đặt'), p = el('span', '', near.length ? 'Gần nhất còn trống:' : 'Không còn giờ trống, anh/chị chọn dịch vụ khác.');
    const row = el('div', 'near');
    near.forEach((n) => {
      const x = el('button', '', label(n.c, n.t)); x.type = 'button';
      x.addEventListener('click', () => { c = n.c; t = n.t; chips(); alertBox.hidden = true; go.focus(); });
      row.append(x);
    });
    where.replaceChildren(b, p, row); where.hidden = false;
  }
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (sending || t < 0) return;
    if (!st.code) return say('Chưa nối được máy chủ, đợi vài giây rồi bấm lại giúp em.');
    sending = true; alertBox.hidden = true; go.textContent = 'Đang ghi vào sổ…'; go.setAttribute('aria-disabled', 'true');
    try {
      const { status, j } = await post({ a: 'book', s: st.s, code: st.code, dev: st.dev, d: st.day, k: kind, v, c, t });
      if (status === 200) on.booked(j);
      else if (status === 409) { on.rows(j.rows); refuse(j.near, alertBox); }
      else if (status === 410) { say(j.error === 'day' ? 'Sổ vừa sang trang ngày mới, anh/chị chọn lại giờ giúp em.' : on.expired); on.stale?.(); }
      else if (status === 429) say('Bản thử đang quá đông, đợi vài phút rồi đặt lại giúp em.');
      else throw 0;
    } catch { say('Chưa ghi được, kiểm tra mạng rồi bấm lại giúp em.'); }
    sending = false; go.removeAttribute('aria-disabled'); times();
  });

  // ---- the slip after booking ----
  function drawSlip(m) {
    const top = el('div', 'slip-top');
    top.append(el('b', 'slip-t', gio(kind, m.t)), el('h2', '', `Đã đặt${set().voi}${set().cols[m.c]}`), el('p', '', `${set().svcs[m.v][0]}, ${lau(m.n)}. ${on.look}`));
    top.setAttribute('role', 'status'); top.tabIndex = -1;

    const nf = el('form', 'slip-n'), lb = el('label', '', 'Ghi tên vào sổ'), inp = el('input'), nb = el('button', '', 'Ghi tên');
    inp.id = id + 'n'; lb.htmlFor = inp.id; inp.name = 'name'; inp.maxLength = 40; inp.autocomplete = 'off'; inp.placeholder = 'Ví dụ: Lan…'; inp.value = m.name || ''; nb.type = 'submit';
    const row = el('div'); row.append(inp, nb); nf.append(lb, row);
    const out = el('div', 'fm-no'); out.setAttribute('role', 'alert'); out.hidden = true;
    nf.addEventListener('submit', async (e) => {
      e.preventDefault();
      const name = inp.value.trim(); if (!name) return inp.focus();
      try {
        const { status, j } = await post({ a: 'name', s: st.s, dev: st.dev, pass: st.pass, name });
        if (status !== 200) throw 0;
        nb.textContent = 'Đã ghi'; setTimeout(() => { nb.textContent = 'Ghi tên'; }, 2500);
        on.named?.(j.name);
      } catch { out.replaceChildren(el('b', '', 'Chưa ghi được tên, bấm lại giúp em.')); out.hidden = false; }
    });

    const acts = el('div', 'slip-a'), dup = el('button', '', 'Thử đặt trùng giờ này'), again = el('button', '', 'Đổi giờ');
    dup.type = again.type = 'button';
    // a second, made-up customer asks the server for the very same time
    dup.addEventListener('click', async () => {
      try {
        const { status, j } = await post({ a: 'book', s: st.s, code: st.code, dev: rnd(16), d: st.day, k: m.k, v: m.v, c: m.c, t: m.t });
        if (status !== 409) throw 0;
        out.replaceChildren(el('b', '', 'Giờ này vừa có người đặt'), el('span', '', `Người đến sau thấy câu trên và được mời: ${j.near.map(x => label(x.c, x.t).replaceAll(' ', '\u00a0')).join('; ')}.`));
      } catch { out.replaceChildren(el('b', '', 'Chưa thử được, bấm lại giúp em.')); }
      out.hidden = false;
    });
    again.addEventListener('click', () => { editing = true; v = m.v; c = m.c; t = -1; view(); gT.d.querySelector('input:checked')?.focus(); });
    acts.append(dup, again);
    slip.replaceChildren(top, nf, acts, out, ...(on.after ? [on.after()] : []));
  }

  let editing = false;
  function view() {
    const m = editing ? null : st.mine(kind);
    form.hidden = !!m; slip.hidden = !m;
    const key = m ? [m.k, m.c, m.t, m.v].join() : '';
    if (m && key !== slipKey) drawSlip(m);
    slipKey = key;
    if (!m) { if (gV.d.childElementCount) times(); else chips(); }
  }
  return {
    kind(k) { if (k === kind && gV.d.childElementCount) return; kind = k; v = c = 0; t = -1; all = false; editing = false; alertBox.hidden = true; slipKey = ''; chips(); view(); },
    refresh: view,
    done() { editing = false; t = -1; view(); slip.firstElementChild?.focus({ preventScroll: true }); },
  };
}
