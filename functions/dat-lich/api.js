// Live booking demo for /dat-lich/ (the owner's book) and /hen/ (opened by the phone that scans the code).
// GET  ?s=SESSION                                   -> {now, day, code, rows}
// POST {a:"book", s, code, dev, d, k, v, c, t}      -> 200 {booking, pass} · 409 {error:"taken", near, rows}
// POST {a:"name", s, dev, pass, name}               -> put a name on this device's booking
import { SETS, SLOTS, dayOf, busyOf, fits, nearest } from '../../dat-lich/sets.js';

const STEP = 10 * 60e3;       // the link in the QR is renewed every 10 minutes and works for 20 to 30
const DAY = 24 * 3600e3;
const MAX_PER_SESSION = 30, MAX_PER_HOUR = 3000;

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
const is = (re, x) => typeof x === 'string' && re.test(x);
const okS = (s) => is(/^[a-z0-9]{8}$/, s);
const okDev = (d) => is(/^[a-z0-9]{16}$/, d);
const int = (n, max) => Number.isInteger(n) && n >= 0 && n < max;

async function mac(env, text) {
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode('dl-demo' + (env.SALT || 'lw')), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const b = new Uint8Array(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(text)));
  return [...b].slice(0, 5).map(x => x.toString(16).padStart(2, '0')).join('');
}
const codeFor = async (env, s, exp) => `${exp.toString(36)}z${await mac(env, `c|${s}|${exp}`)}`;
async function validCode(env, s, code, now) {
  const m = is(/^[0-9a-z]{8}z[0-9a-f]{10}$/, code) && parseInt(code.slice(0, 8), 36);   // 8 base-36 digits hold a ms timestamp until 2059
  return !!m && m > now && m <= now + 3 * STEP && code === await codeFor(env, s, m);
}

async function rowsOf(env, s, d, now) {
  const { results } = await env.DB.prepare('SELECT k, c, t0 AS t, v, dev, ts, may, name FROM demo_bookings WHERE s=? AND d=? AND t=t0 AND ts>? ORDER BY ts LIMIT ?')
    .bind(s, d, now - DAY, MAX_PER_SESSION).all();
  // the device id stays on the server; a short tag lets a browser recognise its own line
  return Promise.all(results.map(async ({ dev, ...r }) => ({ ...r, n: SETS[r.k].svcs[r.v][1], who: await mac(env, `w|${s}|${dev}`) })));
}

export async function onRequestGet({ request, env }) {
  const s = new URL(request.url).searchParams.get('s');
  if (!okS(s)) return json({ error: 'bad session' }, 400);
  const now = Date.now(), day = dayOf(now);
  return json({ now, day, code: await codeFor(env, s, (Math.floor(now / STEP) + 3) * STEP), rows: await rowsOf(env, s, day, now) });
}

export async function onRequestPost({ request, env }) {
  try { if (new URL(request.headers.get('origin')).host !== new URL(request.url).host) throw 0; } catch { return json({ error: 'origin' }, 403); }
  let b;
  try { const raw = await request.text(); if (raw.length > 2000) throw 0; b = JSON.parse(raw) || {}; } catch { return json({ error: 'bad json' }, 400); }
  const { a, s, dev } = b;
  if (!okS(s) || !okDev(dev)) return json({ error: 'bad request' }, 400);
  const now = Date.now(), pass = await mac(env, `p|${s}|${dev}`);

  if (a === 'book') {
    const { k, v, c, t, d } = b;
    if (typeof k !== 'string' || !Object.hasOwn(SETS, k) || !int(v, SETS[k].svcs.length) || !int(c, SETS[k].cols.length) || !int(t, SLOTS)) return json({ error: 'bad request' }, 400);
    if (!await validCode(env, s, b.code, now)) return json({ error: 'expired' }, 410);
    const day = dayOf(now), n = SETS[k].svcs[v][1];
    if (d !== day) return json({ error: 'day', day }, 410);

    const taken = async () => {
      const rows = await rowsOf(env, s, day, now);
      return json({ error: 'taken', near: nearest(k, busyOf(k, rows), c, t, n, day, now), rows }, 409);
    };
    if (!fits(k, busyOf(k, []), c, t, n, day, now)) return taken();      // sample bookings, closing time, hours already gone

    const cap = await env.DB.prepare('SELECT (SELECT COUNT(*) FROM demo_bookings WHERE s=? AND t=t0 AND dev<>?) n, (SELECT COUNT(*) FROM demo_bookings WHERE ts>? AND t=t0) h').bind(s, dev, now - 3600e3).first();
    if (cap.n >= MAX_PER_SESSION || cap.h >= MAX_PER_HOUR) return json({ error: 'full' }, 429);

    const ua = request.headers.get('user-agent') || '';
    const may = /iphone|ipad/i.test(ua) ? 'iPhone' : /android/i.test(ua) ? 'Android' : 'Máy tính';
    const mine = await env.DB.prepare('SELECT name FROM demo_bookings WHERE s=? AND dev=? LIMIT 1').bind(s, dev).first();
    const name = mine?.name ?? null;
    const slots = Array.from({ length: n }, (_, i) => t + i);
    try {
      // One transaction: if any half hour is taken the primary key aborts it, and this device keeps the booking it had.
      await env.DB.batch([
        env.DB.prepare('DELETE FROM demo_bookings WHERE ts<?').bind(now - DAY),
        env.DB.prepare('DELETE FROM demo_bookings WHERE s=? AND dev=?').bind(s, dev),
        env.DB.prepare(`INSERT INTO demo_bookings (s, d, k, c, t, t0, v, dev, ts, may, name) VALUES ${slots.map(() => '(?,?,?,?,?,?,?,?,?,?,?)').join(',')}`)
          .bind(...slots.flatMap(x => [s, day, k, c, x, t, v, dev, now, may, name])),
      ]);
    } catch (e) {
      if (/UNIQUE|constraint/i.test(String(e?.message))) return taken();
      throw e;
    }
    return json({ ok: true, booking: { k, c, t, v, n, ts: now, may, name }, who: await mac(env, `w|${s}|${dev}`), pass });
  }

  if (a === 'name') {
    if (b.pass !== pass) return json({ error: 'pass' }, 403);
    const name = String(b.name ?? '').replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u2069]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40);
    if (!name) return json({ error: 'name' }, 400);
    const r = await env.DB.prepare('UPDATE demo_bookings SET name=? WHERE s=? AND dev=?').bind(name, s, dev).run();
    return r.meta.changes ? json({ ok: true, name }) : json({ error: 'gone' }, 404);
  }
  return json({ error: 'bad request' }, 400);
}
