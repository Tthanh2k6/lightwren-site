// GET /stats?key=...&days=30  Simple read-only report. Key lives in the STATS_KEY secret.
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

export async function onRequestGet({ request, env }) {
  const u = new URL(request.url);
  if (!env.STATS_KEY || u.searchParams.get('key') !== env.STATS_KEY) return new Response('Not found', { status: 404 });
  const days = Math.min(365, Math.max(1, Number(u.searchParams.get('days')) || 30));
  const since = new Date(Date.now() + 7 * 3600e3 - (days - 1) * 86400e3).toISOString().slice(0, 10);
  const q = (sql) => env.DB.prepare(sql).bind(since).all().then(r => r.results);

  const [total, byDay, byPage, byClick, byRef, byCountry, byDevice] = await Promise.all([
    q(`SELECT SUM(event='view') views, COUNT(DISTINCT CASE WHEN event='view' THEN visitor END) visitors, SUM(event!='view') clicks FROM hits WHERE day>=? AND host NOT LIKE '%.pages.dev' AND path!='/qa-check'`),
    q(`SELECT day, SUM(event='view') views, COUNT(DISTINCT visitor) visitors, SUM(event!='view') clicks FROM hits WHERE day>=? AND host NOT LIKE '%.pages.dev' AND path!='/qa-check' GROUP BY day ORDER BY day DESC`),
    q(`SELECT host||path page, SUM(event='view') views, COUNT(DISTINCT visitor) visitors, SUM(event!='view') clicks FROM hits WHERE day>=? AND host NOT LIKE '%.pages.dev' AND path!='/qa-check' GROUP BY page ORDER BY views DESC LIMIT 50`),
    q(`SELECT host||path page, event, COUNT(*) n FROM hits WHERE day>=? AND host NOT LIKE '%.pages.dev' AND path!='/qa-check' AND event!='view' GROUP BY page, event ORDER BY n DESC LIMIT 100`),
    q(`SELECT ref, COUNT(*) n FROM hits WHERE day>=? AND host NOT LIKE '%.pages.dev' AND path!='/qa-check' AND event='view' AND ref IS NOT NULL GROUP BY ref ORDER BY n DESC LIMIT 30`),
    q(`SELECT country, COUNT(*) n FROM hits WHERE day>=? AND host NOT LIKE '%.pages.dev' AND path!='/qa-check' AND event='view' GROUP BY country ORDER BY n DESC LIMIT 20`),
    q(`SELECT device, COUNT(*) n FROM hits WHERE day>=? AND host NOT LIKE '%.pages.dev' AND path!='/qa-check' AND event='view' GROUP BY device ORDER BY n DESC`),
  ]);
  const t = total[0] || {};
  const table = (title, rows, cols) => `<h2>${title}</h2><table><tr>${cols.map(c => `<th>${c}</th>`).join('')}</tr>${
    rows.map(r => `<tr>${cols.map(c => `<td>${esc(r[c])}</td>`).join('')}</tr>`).join('') || `<tr><td colspan="${cols.length}">No data yet</td></tr>`}</table>`;
  const html = `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>lightwren stats</title><style>body{font:15px/1.5 system-ui,sans-serif;margin:2rem auto;max-width:960px;padding:0 1rem;color:#141b18;background:#f2f4f1}
h1{font-size:1.4rem}h2{font-size:1rem;margin:2rem 0 .5rem}.k{display:flex;gap:2rem;flex-wrap:wrap}.k b{display:block;font-size:2rem}
table{border-collapse:collapse;width:100%;background:#fff}th,td{text-align:left;padding:.35rem .6rem;border-bottom:1px solid #dde3de;font-variant-numeric:tabular-nums}th{font-size:.75rem;text-transform:uppercase;color:#5d6862}</style>
<h1>lightwren.com, last ${days} days (since ${since}, UTC+7)</h1>
<div class="k"><div><b>${t.views || 0}</b>page views</div><div><b>${t.visitors || 0}</b>visitors (daily unique)</div><div><b>${t.clicks || 0}</b>tracked clicks</div></div>
${table('By day', byDay, ['day', 'views', 'visitors', 'clicks'])}
${table('By page', byPage, ['page', 'views', 'visitors', 'clicks'])}
${table('Clicks by button / link', byClick, ['page', 'event', 'n'])}
${table('Referrers', byRef, ['ref', 'n'])}
${table('Countries', byCountry, ['country', 'n'])}
${table('Devices', byDevice, ['device', 'n'])}
<p><a href="?key=${esc(u.searchParams.get('key'))}&days=1">Today</a> · <a href="?key=${esc(u.searchParams.get('key'))}&days=7">7 days</a> · <a href="?key=${esc(u.searchParams.get('key'))}&days=90">90 days</a></p>`;
  return new Response(html, { headers: { 'content-type': 'text/html;charset=utf-8', 'cache-control': 'no-store' } });
}
