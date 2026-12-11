// /admin            dashboard (needs session) or login form
// /admin/login      POST code=123456  (TOTP from an authenticator app, secret ADMIN_TOTP)
// /admin/logout     clears the session
// /admin/api?days=N JSON for the dashboard
const enc = new TextEncoder();
const SESSION_H = 12;
const html = (body, status = 200, extra = {}) => new Response(body, { status, headers: { 'content-type': 'text/html;charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex', 'x-frame-options': 'DENY', ...extra } });
const hex = (buf) => [...new Uint8Array(buf)].map(x => x.toString(16).padStart(2, '0')).join('');

async function hmac(alg, keyBytes, msg) {
  const k = await crypto.subtle.importKey('raw', keyBytes, { name: 'HMAC', hash: alg }, false, ['sign']);
  return crypto.subtle.sign('HMAC', k, msg);
}
function base32(s) {
  const a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'; let bits = '', out = [];
  for (const c of s.replace(/=+$/, '').toUpperCase()) { const v = a.indexOf(c); if (v < 0) continue; bits += v.toString(2).padStart(5, '0'); }
  for (let i = 0; i + 8 <= bits.length; i += 8) out.push(parseInt(bits.slice(i, i + 8), 2));
  return new Uint8Array(out);
}
async function totp(secret, counter) {
  const msg = new ArrayBuffer(8); new DataView(msg).setUint32(4, counter);
  const h = new Uint8Array(await hmac('SHA-1', base32(secret), msg));
  const o = h[19] & 15;
  return String((((h[o] & 127) << 24) | (h[o + 1] << 16) | (h[o + 2] << 8) | h[o + 3]) % 1e6).padStart(6, '0');
}
const eq = (a, b) => a.length === b.length && [...a].reduce((d, c, i) => d | (c.charCodeAt(0) ^ b.charCodeAt(i)), 0) === 0;

async function makeSession(env) {
  const exp = String(Date.now() + SESSION_H * 3600e3);
  return exp + '.' + hex(await hmac('SHA-256', enc.encode(env.SESSION_SECRET), enc.encode(exp)));
}
async function validSession(request, env) {
  const m = (request.headers.get('cookie') || '').match(/(?:^|;\s*)lw_admin=([^;]+)/);
  if (!m) return false;
  const [exp, sig] = m[1].split('.');
  if (!exp || !sig || Number(exp) < Date.now()) return false;
  return eq(sig, hex(await hmac('SHA-256', enc.encode(env.SESSION_SECRET), enc.encode(exp))));
}

const PAGE_CSS = `:root{--paper:#f1f3ef;--card:#fafbf8;--ink:#141b18;--muted:#4f5a54;--faint:#7d8882;--rule:#d6ddd7;--wren:#8f5530;--focus:#1f5fbf}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 "IBM Plex Sans",system-ui,sans-serif}
a{color:var(--ink)}:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.mono,.num,td.n,th.n{font-family:"IBM Plex Mono",ui-monospace,Consolas,monospace;font-variant-numeric:tabular-nums}`;

function loginPage(msg = '') {
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Sign in · lightwren admin</title>
<style>${PAGE_CSS}main{max-width:360px;margin:18vh auto;padding:0 1.5rem}h1{font-size:1.3rem;margin:0 0 .4rem}p{color:var(--muted);margin:0 0 1.4rem}
label{display:block;font-size:.85rem;color:var(--muted);margin-bottom:.4rem}input{width:100%;font:600 1.6rem/1 "IBM Plex Mono",monospace;letter-spacing:.3em;padding:.7rem .8rem;border:1px solid var(--rule);border-radius:6px;background:var(--card)}
button{margin-top:1rem;width:100%;padding:.75rem;border:0;border-radius:6px;background:var(--ink);color:#fff;font:600 1rem system-ui;cursor:pointer}.err{color:#a3261b;margin-top:1rem}</style>
<main><h1>lightwren admin</h1><p>Enter the 6-digit code from your authenticator app.</p>
<form method="post" action="/admin/login"><label for="c">Code</label><input id="c" name="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" required autofocus>
<button type="submit">Sign in</button></form>${msg ? `<p class="err" role="alert">${msg}</p>` : ''}</main></html>`;
}

async function login(request, env) {
  const ua = request.headers.get('user-agent') || '';
  const who = hex(await crypto.subtle.digest('SHA-256', enc.encode((request.headers.get('cf-connecting-ip') || '') + ua))).slice(0, 16);
  const since = Date.now() - 15 * 60e3;
  const fails = (await env.DB.prepare('SELECT COUNT(*) n FROM auth_fail WHERE who=? AND ts>?').bind(who, since).first()).n;
  if (fails >= 5) return html(loginPage('Too many wrong codes. Wait 15 minutes.'), 429);
  const code = String((await request.formData()).get('code') || '').replace(/\D/g, '');
  const step = Math.floor(Date.now() / 30000);
  const last = Number((await env.DB.prepare("SELECT v FROM kv WHERE k='totp_last'").first())?.v || 0);
  let ok = 0;
  for (const s of [step - 1, step, step + 1]) if (s > last && code.length === 6 && eq(code, await totp(env.ADMIN_TOTP, s))) ok = s;
  if (!ok) {
    await env.DB.prepare('INSERT INTO auth_fail (who, ts) VALUES (?, ?)').bind(who, Date.now()).run();
    return html(loginPage('That code did not work. Codes change every 30 seconds and each one works once.'), 401);
  }
  await env.DB.prepare("INSERT INTO kv (k, v) VALUES ('totp_last', ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v").bind(String(ok)).run();
  return new Response(null, { status: 303, headers: { location: '/admin', 'set-cookie': `lw_admin=${await makeSession(env)}; Path=/admin; HttpOnly; Secure; SameSite=Strict; Max-Age=${SESSION_H * 3600}` } });
}

async function api(url, env) {
  const days = Math.min(365, Math.max(1, Number(url.searchParams.get('days')) || 7));
  const today = new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10);
  const since = new Date(Date.now() + 7 * 3600e3 - (days - 1) * 86400e3).toISOString().slice(0, 10);
  const prevSince = new Date(Date.now() + 7 * 3600e3 - (2 * days - 1) * 86400e3).toISOString().slice(0, 10);
  const W = "host NOT LIKE '%.pages.dev' AND path!='/qa-check'";
  const all = (sql, ...b) => env.DB.prepare(sql).bind(...b).all().then(r => r.results);
  const [tot, prev, byDay, byPage, byClick, byRef, byCountry, byDevice, recent] = await Promise.all([
    all(`SELECT SUM(event='view') views, COUNT(DISTINCT CASE WHEN event='view' THEN visitor||day END) visitors, SUM(event!='view') clicks FROM hits WHERE day>=? AND ${W}`, since),
    all(`SELECT SUM(event='view') views, COUNT(DISTINCT CASE WHEN event='view' THEN visitor||day END) visitors, SUM(event!='view') clicks FROM hits WHERE day>=? AND day<? AND ${W}`, prevSince, since),
    all(`SELECT day, SUM(event='view') views, COUNT(DISTINCT CASE WHEN event='view' THEN visitor END) visitors, SUM(event!='view') clicks FROM hits WHERE day>=? AND ${W} GROUP BY day`, since),
    all(`SELECT host||path page, SUM(event='view') views, COUNT(DISTINCT CASE WHEN event='view' THEN visitor||day END) visitors, SUM(event!='view') clicks FROM hits WHERE day>=? AND ${W} GROUP BY page ORDER BY views DESC LIMIT 50`, since),
    all(`SELECT host||path page, event, COUNT(*) n FROM hits WHERE day>=? AND event!='view' AND ${W} GROUP BY page, event ORDER BY n DESC LIMIT 100`, since),
    all(`SELECT COALESCE(ref,'(direct / none)') ref, COUNT(*) n FROM hits WHERE day>=? AND event='view' AND ${W} GROUP BY ref ORDER BY n DESC LIMIT 30`, since),
    all(`SELECT COALESCE(country,'?') country, COUNT(*) n FROM hits WHERE day>=? AND event='view' AND ${W} GROUP BY country ORDER BY n DESC LIMIT 20`, since),
    all(`SELECT device, COUNT(*) n FROM hits WHERE day>=? AND event='view' AND ${W} GROUP BY device ORDER BY n DESC`, since),
    all(`SELECT ts, host||path page, event, ref, country, device FROM hits WHERE ${W} ORDER BY ts DESC LIMIT 40`),
  ]);
  // fill empty days so the chart has every day in range
  const map = Object.fromEntries(byDay.map(r => [r.day, r]));
  const series = [];
  for (let i = days - 1; i >= 0; i--) { const d = new Date(Date.now() + 7 * 3600e3 - i * 86400e3).toISOString().slice(0, 10); series.push(map[d] || { day: d, views: 0, visitors: 0, clicks: 0 }); }
  return new Response(JSON.stringify({ days, since, today, total: tot[0], prev: prev[0], series, byPage, byClick, byRef, byCountry, byDevice, recent }), { headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
}

function dashPage() {
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Traffic · lightwren admin</title>
<style>${PAGE_CSS}
header{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:1rem clamp(1rem,4vw,5rem);border-bottom:1px solid var(--rule);background:var(--card)}
header b{font-size:1.05rem}header nav{display:flex;gap:.4rem;align-items:center;flex-wrap:wrap}
.rng button{border:1px solid var(--rule);background:var(--card);border-radius:5px;padding:.35rem .7rem;font:500 .85rem system-ui;cursor:pointer}.rng button[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
header a{font-size:.85rem;color:var(--muted);margin-left:.8rem}
main{padding:1.5rem clamp(1rem,4vw,5rem) 4rem;display:grid;gap:1.25rem;grid-template-columns:repeat(12,minmax(0,1fr))}
section{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:1rem 1.1rem;min-width:0}
h2{font-size:.78rem;letter-spacing:.08em;text-transform:uppercase;color:var(--faint);margin:0 0 .8rem;font-weight:600}
.kpi{grid-column:span 3}.kpi .v{font:600 2.2rem/1.1 "IBM Plex Sans Condensed","IBM Plex Sans",sans-serif}.kpi .d{font-size:.85rem;color:var(--muted)}
.chart{grid-column:span 12}.w8{grid-column:span 8}.w4{grid-column:span 4}.w6{grid-column:span 6}
svg{display:block;width:100%;height:auto;overflow:visible}.bar{fill:var(--wren)}.bar:hover,.bar.hot{fill:#6e3f21}.ax{fill:var(--faint);font:11px "IBM Plex Mono",monospace}.grid{stroke:var(--rule)}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:#fff;font:12px/1.4 "IBM Plex Mono",monospace;padding:.4rem .55rem;border-radius:4px;display:none;z-index:9}
table{width:100%;border-collapse:collapse;font-size:.88rem}th{text-align:left;font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);font-weight:600;padding:.3rem .4rem;border-bottom:1px solid var(--rule)}
td{padding:.38rem .4rem;border-bottom:1px solid #e8ece8;vertical-align:top;word-break:break-word}td.n,th.n{text-align:right;white-space:nowrap}
td .b{height:4px;background:var(--wren);border-radius:2px;margin-top:4px;opacity:.55}
.empty{color:var(--faint);font-size:.9rem}details summary{cursor:pointer;color:var(--muted);font-size:.85rem;margin-top:.6rem}
@media (max-width:1000px){.kpi{grid-column:span 6}.w8,.w4,.w6{grid-column:span 12}}
@media (max-width:520px){.kpi{grid-column:span 12}}</style>
<header><b>lightwren · traffic</b><nav class="rng" aria-label="Range"><button data-d="1">Today</button><button data-d="7">7 days</button><button data-d="30">30 days</button><button data-d="90">90 days</button><a href="/admin/logout">Sign out</a></nav></header>
<main id="m" aria-live="polite"><p class="empty">Loading…</p></main><div id="tip" role="status"></div>
<script>
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt=n=>Number(n||0).toLocaleString('en-US');
const delta=(a,b)=>{a=+a||0;b=+b||0;if(!b)return a?'new':'no change';const p=Math.round((a-b)/b*100);return (p>0?'+':'')+p+'% vs previous period'};
function table(rows,cols,bar){if(!rows.length)return '<p class="empty">No data in this range yet.</p>';const max=Math.max(...rows.map(r=>+r[bar]||0),1);
 return '<table><thead><tr>'+cols.map(c=>'<th class="'+(c.n?'n':'')+'">'+c.t+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+cols.map(c=>c.n?'<td class="n">'+fmt(r[c.k])+'</td>':'<td>'+esc(r[c.k])+(c.k===cols[0].k&&bar?'<div class="b" style="width:'+Math.max(2,(+r[bar]||0)/max*100)+'%"></div>':'')+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
function chart(s){const W=1000,H=220,P=28,bw=(W-P)/s.length,max=Math.max(...s.map(d=>d.views),1);const ticks=[0,Math.ceil(max/2),max];
 let g=ticks.map(t=>{const y=H-20-(t/max)*(H-40);return '<line class="grid" x1="'+P+'" x2="'+W+'" y1="'+y+'" y2="'+y+'"/><text class="ax" x="0" y="'+(y+4)+'">'+t+'</text>'}).join('');
 s.forEach((d,i)=>{const h=(d.views/max)*(H-40),x=P+i*bw+Math.min(2,bw*.1),w=Math.max(1,bw-Math.min(4,bw*.2));
  g+='<rect class="bar" x="'+x+'" y="'+(H-20-h)+'" width="'+w+'" height="'+Math.max(h,d.views?2:0)+'" rx="'+Math.min(4,w/2)+'" data-t="'+d.day+': '+d.views+' views, '+d.visitors+' visitors, '+d.clicks+' clicks"/>';
  g+='<rect x="'+(P+i*bw)+'" y="0" width="'+bw+'" height="'+H+'" fill="transparent" data-t="'+d.day+': '+d.views+' views, '+d.visitors+' visitors, '+d.clicks+' clicks"/>';
  if(s.length<=10||i%Math.ceil(s.length/8)===0)g+='<text class="ax" x="'+(P+i*bw+bw/2)+'" y="'+(H-4)+'" text-anchor="middle">'+d.day.slice(5)+'</text>'});
 return '<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Page views per day">'+g+'</svg>'}
async function load(days){document.querySelectorAll('.rng button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.d==days));localStorage.lwAdminDays=days;
 const r=await fetch('/admin/api?days='+days);if(r.status===401){location.reload();return}const d=await r.json();const t=d.total||{},p=d.prev||{};
 document.getElementById('m').innerHTML=
 [['Page views','views'],['Visitors','visitors'],['Clicks','clicks']].map(([l,k])=>'<section class="kpi"><h2>'+l+'</h2><div class="v num">'+fmt(t[k])+'</div><div class="d">'+delta(t[k],p[k])+'</div></section>').join('')+
 '<section class="kpi"><h2>Clicks per view</h2><div class="v num">'+(t.views?(t.clicks/t.views).toFixed(2):'0')+'</div><div class="d">since '+d.since+' (UTC+7)</div></section>'+
 '<section class="chart"><h2>Page views per day</h2>'+chart(d.series)+'<details><summary>Show as table</summary>'+table([...d.series].reverse(),[{t:'Day',k:'day'},{t:'Views',k:'views',n:1},{t:'Visitors',k:'visitors',n:1},{t:'Clicks',k:'clicks',n:1}])+'</details></section>'+
 '<section class="w8"><h2>Pages</h2>'+table(d.byPage,[{t:'Page',k:'page'},{t:'Views',k:'views',n:1},{t:'Visitors',k:'visitors',n:1},{t:'Clicks',k:'clicks',n:1}],'views')+'</section>'+
 '<section class="w4"><h2>Where visitors came from</h2>'+table(d.byRef,[{t:'Referrer',k:'ref'},{t:'Views',k:'n',n:1}],'n')+'</section>'+
 '<section class="w8"><h2>Buttons and links clicked</h2>'+table(d.byClick,[{t:'Element',k:'event'},{t:'Page',k:'page'},{t:'Clicks',k:'n',n:1}],'n')+'</section>'+
 '<section class="w4"><h2>Countries</h2>'+table(d.byCountry,[{t:'Country',k:'country'},{t:'Views',k:'n',n:1}],'n')+'<h2 style="margin-top:1.2rem">Devices</h2>'+table(d.byDevice,[{t:'Device',k:'device'},{t:'Views',k:'n',n:1}],'n')+'</section>'+
 '<section class="chart"><h2>Latest 40 events</h2>'+table(d.recent.map(e=>({...e,time:new Date(e.ts).toLocaleString('vi-VN',{hour12:false})})),[{t:'Time',k:'time'},{t:'Page',k:'page'},{t:'Event',k:'event'},{t:'From',k:'ref'},{t:'Country',k:'country'},{t:'Device',k:'device'}])+'</section>'}
const tip=document.getElementById('tip');
document.addEventListener('mousemove',e=>{const t=e.target.closest('[data-t]');if(!t){tip.style.display='none';return}tip.textContent=t.dataset.t;tip.style.display='block';tip.style.left=Math.min(e.clientX+12,innerWidth-260)+'px';tip.style.top=(e.clientY+14)+'px'});
document.querySelectorAll('.rng button').forEach(b=>b.onclick=()=>load(b.dataset.d));
load(localStorage.lwAdminDays||7);setInterval(()=>{if(!document.hidden)load(localStorage.lwAdminDays||7)},60000);
</script></html>`;
}

export async function onRequest({ request, env }) {
  if (!env.ADMIN_TOTP || !env.SESSION_SECRET) return new Response('Not configured', { status: 503 });
  const url = new URL(request.url);
  const path = url.pathname.replace(/\/+$/, '') || '/admin';
  if (path === '/admin/login' && request.method === 'POST') return login(request, env);
  if (path === '/admin/logout') return new Response(null, { status: 303, headers: { location: '/admin', 'set-cookie': 'lw_admin=; Path=/admin; HttpOnly; Secure; SameSite=Strict; Max-Age=0' } });
  const ok = await validSession(request, env);
  if (path === '/admin/api') return ok ? api(url, env) : new Response('{"error":"auth"}', { status: 401, headers: { 'content-type': 'application/json' } });
  if (path === '/admin') return ok ? html(dashPage()) : html(loginPage());
  return new Response('Not found', { status: 404 });
}
