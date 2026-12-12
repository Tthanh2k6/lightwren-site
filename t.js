// Shared by lightwren.com and its subdomains: copies the address when an email link is clicked, then counts views and clicks.

// Email links do nothing on computers without a mail app, so a click also copies the address and says so.
(() => {
  let box, timer;
  const say = (text) => {
    if (!box) {
      box = document.createElement('div');
      box.setAttribute('role', 'status');
      box.style.cssText = 'position:fixed;left:0;right:0;bottom:88px;margin:0 auto;width:max-content;z-index:2147483000;max-width:calc(100vw - 32px);border:1px solid #5d6b64;box-sizing:border-box;padding:10px 16px;border-radius:6px;background:#141b18;color:#eef2ee;font:500 15px/1.4 system-ui,sans-serif;text-align:center;box-shadow:0 2px 10px rgba(0,0,0,.25)';
      document.body.append(box);
    }
    box.hidden = false;
    box.textContent = text;
    clearTimeout(timer);
    timer = setTimeout(() => { box.hidden = true; }, 5000);
  };
  document.addEventListener('click', (ev) => {
    const a = ev.target.closest('a[href^="mailto:"]');
    if (!a) return;
    const mail = decodeURIComponent(a.href.slice(7).split('?')[0]);
    const vi = document.documentElement.lang === 'vi';
    const copied = navigator.clipboard ? navigator.clipboard.writeText(mail) : Promise.reject();
    copied.then(() => say((vi ? 'Đã chép ' : 'Copied ') + mail), () => say('Email: ' + mail));
  });
})();

// Analytics: one beacon per page view, one per click on a link or button. No cookies.
// <script data-clicks="named"> counts only email links and elements that carry data-track (AppLeakCheck: scan results stay out).
(() => {
  const namedOnly = document.currentScript?.dataset.clicks === 'named';
  if (navigator.webdriver) return;
  // owner's browsers: visit any page with #notrack once per site (or #track to undo)
  if (location.hash === '#notrack') localStorage.lwNoTrack = '1';
  if (location.hash === '#track') localStorage.removeItem('lwNoTrack');
  if (localStorage.lwNoTrack) return;
  const url = location.hostname.endsWith('.lightwren.com') ? 'https://lightwren.com/t' : '/t';
  const send = (e) => {
    const body = JSON.stringify({ p: location.pathname, e, r: document.referrer });
    // A plain string is sent as text/plain, which needs no CORS preflight from a subdomain.
    if (!(navigator.sendBeacon && navigator.sendBeacon(url, body)))
      fetch(url, { method: 'POST', body, keepalive: true, mode: 'no-cors' }).catch(() => {});
  };
  send('view');
  document.addEventListener('click', (ev) => {
    const el = ev.target.closest(namedOnly ? '[data-track],a[href^="mailto:"]' : 'a,button,summary,[data-track]');
    if (!el) return;
    const label = el.dataset.track || (el.textContent || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 50);
    const where = el.tagName === 'A' && el.href ? ' -> ' + el.href.replace(/^https?:\/\//, '').replace(location.host, '').slice(0, 60) : '';
    send((el.tagName.toLowerCase()) + ': ' + label + where);
  }, { capture: true, passive: true });
})();
