// POST {source, plan, email, target?, scan?}: stores a checkout request in D1 and emails the owner.
// Called by the AppLeakCheck server (src/app/api/intent/route.ts). It can only email the owner, so the worst abuse is noise: both writes and mails are capped.
import { EmailMessage } from 'cloudflare:email';

const OWNER = 'ttrungthanh90@gmail.com';
const FROM = 'leads@lightwren.com';
const line = (v, n) => String(v ?? '').replace(/[\x00-\x1f\x7f]+/g, ' ').trim().slice(0, n);
const b64 = (s) => btoa(String.fromCharCode(...new TextEncoder().encode(s)));
const json = (o, status) => new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json' } });

export default {
  async fetch(request, env, ctx) {
    if (request.method !== 'POST') return json({ error: 'POST only' }, 405);
    let b;
    try { b = await request.json(); } catch { return json({ error: 'bad json' }, 400); }
    const lead = { source: line(b?.source, 40), plan: line(b?.plan, 80), email: line(b?.email, 180), target: line(b?.target, 250), scan: line(b?.scan, 100) };
    if (!lead.source || !lead.plan || !/^[^\s@<>,;:"]+@[^\s@<>,;:"]+\.[^\s@<>,;:"]+$/.test(lead.email)) return json({ error: 'bad lead' }, 400);

    const now = Date.now();
    const recent = await env.DB.prepare('SELECT COUNT(*) n, COALESCE(SUM(mailed),0) m FROM leads WHERE ts>?').bind(now - 3600e3).first();
    if (recent.n >= 100) return json({ error: 'too many requests' }, 429);
    const row = await env.DB.prepare('INSERT INTO leads (ts, source, plan, email, target, scan) VALUES (?,?,?,?,?,?) RETURNING id')
      .bind(now, lead.source, lead.plan, lead.email, lead.target || null, lead.scan || null).first();
    if (recent.m >= 20) return json({ ok: true }, 200);

    const body = [
      `Khách ${lead.email} vừa xin link thanh toán trên ${lead.source}.`, '',
      `Gói: ${lead.plan}`, `App đã quét: ${lead.target || '(không có)'}`, `Mã quét: ${lead.scan || '(không có)'}`,
      `Lúc: ${new Date(now + 7 * 3600e3).toISOString().slice(0, 16).replace('T', ' ')} (giờ VN)`, '',
      'Trang đã hứa gửi link thanh toán qua email. Bấm Trả lời là thư đi thẳng tới khách.',
    ].join('\r\n');
    const raw = [
      `From: Lightwren leads <${FROM}>`, `To: <${OWNER}>`, `Reply-To: <${lead.email}>`,
      `Subject: =?utf-8?B?${b64(`[Khách] ${lead.plan}`)}?=`, `Message-ID: <lead-${row.id}-${now}@lightwren.com>`, `Date: ${new Date(now).toUTCString()}`,
      'MIME-Version: 1.0', 'Content-Type: text/plain; charset=utf-8', 'Content-Transfer-Encoding: base64', '', b64(body).replace(/.{76}/g, '$&\r\n'),
    ].join('\r\n');
    // The lead is stored, so answer now: mail delivery takes seconds and the visitor is waiting.
    ctx.waitUntil((async () => {
      try {
        await env.MAIL.send(new EmailMessage(FROM, OWNER, raw));
        await env.DB.prepare('UPDATE leads SET mailed=1 WHERE id=?').bind(row.id).run();
      } catch (e) {
        console.error('lead mail failed', row.id, e?.message);
      }
    })());
    return json({ ok: true }, 200);
  },
};
