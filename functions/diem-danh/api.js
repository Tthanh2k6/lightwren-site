// Live QR attendance demo for /diem-danh/ (shows the code) and /q/ (opened by the phone that scans it).
// GET  ?s=SESSION[&invite=1]              -> {now, code, left, rows, invite?}
// POST {a:"scan", s, k, dev}              -> tick this device (k = code from the QR)
// POST {a:"name", s, dev, pass, name}     -> put a name on the tick
const STEP = 30e3;            // the code changes every 30 s; the previous one still works, so a slow phone is not refused
const INVITE = 30 * 60e3;     // a link sent to a friend works for 30 minutes
const DAY = 24 * 3600e3;
const MAX_PER_SESSION = 30, MAX_PER_HOUR = 3000;

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
const okS = (s) => /^[a-z0-9]{8}$/.test(s || '');
const okDev = (d) => /^[a-z0-9]{16}$/.test(d || '');

async function mac(env, text) {
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode('dd-demo' + (env.SALT || 'lw')), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const b = new Uint8Array(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(text)));
  return [...b].slice(0, 5).map(x => x.toString(16).padStart(2, '0')).join('');
}
const codeAt = (env, s, bucket) => mac(env, `c|${s}|${bucket}`);
const inviteCode = async (env, s, exp) => `m${exp.toString(36)}z${await mac(env, `m|${s}|${exp}`)}`;

async function validCode(env, s, k, now) {
  const m = /^m([0-9a-z]{8})z([0-9a-f]{10})$/.exec(k);   // 8 base-36 digits hold a ms timestamp until 2059
  if (m) {
    const exp = parseInt(m[1], 36);
    return exp > now && exp <= now + INVITE && k === await inviteCode(env, s, exp);
  }
  const b = Math.floor(now / STEP);
  return k === await codeAt(env, s, b) || k === await codeAt(env, s, b - 1);
}

export async function onRequestGet({ request, env }) {
  const q = new URL(request.url).searchParams, s = q.get('s');
  if (!okS(s)) return json({ error: 'bad session' }, 400);
  const now = Date.now();
  const { results } = await env.DB.prepare('SELECT ts, kind, name FROM demo_checkins WHERE s=? AND ts>? ORDER BY ts LIMIT ?').bind(s, now - DAY, MAX_PER_SESSION).all();
  const out = { now, code: await codeAt(env, s, Math.floor(now / STEP)), left: STEP - now % STEP, rows: results };
  if (q.get('invite')) out.invite = await inviteCode(env, s, now + INVITE);
  return json(out);
}

export async function onRequestPost({ request, env }) {
  try { if (new URL(request.headers.get('origin')).host !== new URL(request.url).host) throw 0; } catch { return json({ error: 'origin' }, 403); }
  let b;
  try { b = await request.json(); } catch { return json({ error: 'bad json' }, 400); }
  const { a, s, dev } = b || {};
  if (!okS(s) || !okDev(dev)) return json({ error: 'bad request' }, 400);
  const now = Date.now();

  if (a === 'scan') {
    if (!await validCode(env, s, String(b.k || ''), now)) return json({ error: 'expired' }, 410);
    const pass = await mac(env, `p|${s}|${dev}`);
    const old = await env.DB.prepare('SELECT ts, name FROM demo_checkins WHERE s=? AND dev=?').bind(s, dev).first();
    if (old) return json({ ok: true, again: true, ts: old.ts, name: old.name, pass });
    const c = await env.DB.prepare('SELECT (SELECT COUNT(*) FROM demo_checkins WHERE s=?) n, (SELECT COUNT(*) FROM demo_checkins WHERE ts>?) h').bind(s, now - 3600e3).first();
    if (c.n >= MAX_PER_SESSION || c.h >= MAX_PER_HOUR) return json({ error: 'full' }, 429);
    const ua = request.headers.get('user-agent') || '';
    const kind = /iphone|ipad/i.test(ua) ? 'iPhone' : /android/i.test(ua) ? 'Android' : 'máy tính';
    await env.DB.batch([
      env.DB.prepare('DELETE FROM demo_checkins WHERE ts<?').bind(now - DAY),
      env.DB.prepare('INSERT OR IGNORE INTO demo_checkins (s, dev, ts, kind) VALUES (?,?,?,?)').bind(s, dev, now, kind),
    ]);
    return json({ ok: true, again: false, ts: now, name: null, pass });
  }

  if (a === 'name') {
    if (b.pass !== await mac(env, `p|${s}|${dev}`)) return json({ error: 'pass' }, 403);
    const name = String(b.name || '').replace(/[\u0000-\u001f\u007f​-‏‪-‮]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40);
    if (!name) return json({ error: 'name' }, 400);
    await env.DB.prepare('UPDATE demo_checkins SET name=? WHERE s=? AND dev=?').bind(name, s, dev).run();
    return json({ ok: true, name });
  }
  return json({ error: 'bad request' }, 400);
}
