// POST /t  {p: path, e: "view" | element name, r: referrer}
// Stores one row per page view or tracked click. No cookies, no IP address.
const BOT = /bot|crawl|spider|slurp|preview|headless|lighthouse|curl|wget|python|node-fetch|playwright/i;

export async function onRequestPost({ request, env }) {
  const ua = request.headers.get('user-agent') || '';
  if (BOT.test(ua)) return new Response(null, { status: 204 });
  let b;
  try { b = await request.json(); } catch { return new Response(null, { status: 400 }); }
  const origin = request.headers.get('origin') || '';
  let host = '';
  try { host = new URL(origin).hostname; } catch {}
  if (!/(^|\.)lightwren\.com$|\.pages\.dev$/.test(host)) return new Response(null, { status: 403 });

  const clip = (s, n) => String(s || '').slice(0, n);
  const path = clip(b.p, 200) || '/';
  const event = clip(b.e, 80) || 'view';
  let ref = null;
  try { const r = new URL(b.r); if (r.hostname !== host) ref = r.hostname.replace(/^www\./, ''); } catch {}
  const now = Date.now();
  const day = new Date(now + 7 * 3600e3).toISOString().slice(0, 10);
  const country = request.cf?.country || null;
  const device = /mobi|android|iphone/i.test(ua) ? 'mobile' : 'desktop';
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(day + country + ua + (env.SALT || 'lw')));
  const visitor = [...new Uint8Array(buf).slice(0, 8)].map(x => x.toString(16).padStart(2, '0')).join('');

  await env.DB.prepare('INSERT INTO hits (ts, day, host, path, event, ref, country, device, visitor) VALUES (?,?,?,?,?,?,?,?,?)')
    .bind(now, day, host, path, event, event === 'view' ? ref : null, country, device, visitor).run();
  return new Response(null, { status: 204 });
}
