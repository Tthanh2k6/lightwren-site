// lightwren analytics: one beacon per page view, one per click on a link or button. No cookies.
(() => {
  if (navigator.webdriver) return;
  // owner's browsers: visit any page with #notrack once (or #track to undo)
  if (location.hash === '#notrack') localStorage.lwNoTrack = '1';
  if (location.hash === '#track') localStorage.removeItem('lwNoTrack');
  if (localStorage.lwNoTrack) return;
  const send = (e) => {
    const body = JSON.stringify({ p: location.pathname, e, r: document.referrer });
    if (!(navigator.sendBeacon && navigator.sendBeacon('/t', new Blob([body], { type: 'application/json' }))))
      fetch('/t', { method: 'POST', body, keepalive: true, headers: { 'content-type': 'application/json' } }).catch(() => {});
  };
  send('view');
  document.addEventListener('click', (ev) => {
    const el = ev.target.closest('a,button,summary,[data-track]');
    if (!el) return;
    const label = el.dataset.track || (el.textContent || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 50);
    const where = el.tagName === 'A' && el.href ? ' -> ' + el.href.replace(/^https?:\/\//, '').replace(location.host, '').slice(0, 60) : '';
    send((el.tagName.toLowerCase()) + ': ' + label + where);
  }, { capture: true, passive: true });
})();
