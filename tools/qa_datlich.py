"""End-to-end check of the live demo on /dat-lich/: reads the QR out of a screenshot like a phone camera would, books from a
second phone and waits for the line in the owner's book; races several customers for one slot; then layout, keyboard, reduced motion.
Usage: python tools/qa_datlich.py BASE [SHOT_DIR]
Local: npx wrangler d1 migrations apply lightwren-analytics --local && npx wrangler pages dev .dist (build .dist as in deploy.sh)"""
import sys, time, json, random, threading, urllib.request, urllib.error
from pathlib import Path
import cv2
import numpy as np
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/')
shots = Path(sys.argv[2] if len(sys.argv) > 2 else 'tools/shots'); shots.mkdir(parents=True, exist_ok=True)
api = base + '/dat-lich/api'
ABC = 'abcdefghijklmnopqrstuvwxyz234567'
rid = lambda n: ''.join(random.choice(ABC) for _ in range(n))
WAIT = 30000
bad = []


def check(name, ok, info=''):
    print(('ok   ' if ok else 'FAIL ') + name, info, flush=True)
    if not ok: bad.append(name)


def read_qr(page):
    img = cv2.imdecode(np.frombuffer(page.locator('#qr').screenshot(), np.uint8), cv2.IMREAD_COLOR)
    img = cv2.copyMakeBorder(img, 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    return cv2.QRCodeDetector().detectAndDecode(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))[0]


def call(body, origin=base, raw=None):
    rq = urllib.request.Request(api, data=raw if raw is not None else json.dumps(body).encode(), method='POST',
                                headers={'origin': origin, 'user-agent': 'Mozilla/5.0 (Windows NT 10.0) QA-lightwren'} if origin else {'user-agent': 'Mozilla/5.0 QA-lightwren'})
    try:
        with urllib.request.urlopen(rq, timeout=60) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        t = e.read()
        try: return e.code, json.loads(t)
        except ValueError: return e.code, {}


def get(s):
    try:
        with urllib.request.urlopen(urllib.request.Request(f'{api}?s={s}', headers={'user-agent': 'Mozilla/5.0 QA-lightwren'}), timeout=60) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, {}


def race(bodies):
    out, gate = [None] * len(bodies), threading.Barrier(len(bodies))
    def go(i): gate.wait(); out[i] = call(bodies[i])
    th = [threading.Thread(target=go, args=(i,)) for i in range(len(bodies))]
    [t.start() for t in th]; [t.join() for t in th]
    return out


# ---- 1. server: races and junk ----
st, g = get('qa' + rid(6)); check('GET answers', st == 200 and g['rows'] == [], g.get('day'))
for rnd in range(5):
    s = 'qa' + rid(6); g = get(s)[1]
    r = race([{'a': 'book', 's': s, 'code': g['code'], 'dev': rid(16), 'd': g['day'], 'k': 'san', 'v': 0, 'c': 1, 't': 16}] +
             [{'a': 'book', 's': s, 'code': g['code'], 'dev': rid(16), 'd': g['day'], 'k': 'san', 'v': 0, 'c': 1, 't': 16} for _ in range(rnd and 5 or 1)])
    codes = sorted(x[0] for x in r); rows = get(s)[1]['rows']
    check(f'race {rnd + 1}: {len(r)} at once, one wins', codes == [200] + [409] * (len(r) - 1) and len(rows) == 1, codes)
no = next(x[1] for x in r if x[0] == 409)
check('loser gets three nearest free times', no['error'] == 'taken' and len(no['near']) == 3 and {'c': 1, 't': 16} not in no['near'], no['near'])
s = 'qa' + rid(6); g = get(s)[1]
mk = lambda **k: {**{'a': 'book', 's': s, 'code': g['code'], 'dev': rid(16), 'd': g['day'], 'k': 'san', 'v': 0, 'c': 1, 't': 15}, **k}
r = race([mk(t=14), mk(t=15)])
check('race on overlapping halves, one wins', sorted(x[0] for x in r) == [200, 409], [x[0] for x in r])
me = rid(16)
win = {x['t'] for x in get(s)[1]['rows']}
check('sample booking cannot be taken', call(mk(c=0, t=14))[0] == 409)
a = call(mk(dev=me, k='lop', v=1, c=1, t=17)); b = call(mk(dev=me, k='lop', v=1, c=2, t=17))
mine = [x for x in get(s)[1]['rows'] if x['k'] == 'lop']
check('a device moves its booking instead of holding two', a[0] == b[0] == 200 and len(mine) == 1 and mine[0]['c'] == 2, mine)
lost = call(mk(dev=me, k='san', c=1, t=next(iter(win))))
check('a refused move keeps the old booking', lost[0] == 409 and [x['c'] for x in get(s)[1]['rows'] if x['k'] == 'lop'] == [2], lost[0])
check('device id never leaves the server', 'dev' not in mine[0] and me not in json.dumps(get(s)[1]))
late = call(mk(v=2, t=17))
check('service running past closing refused', late[0] == 409, late[0])
junk = {
    'bad session': mk(s="a'b"), 'session as list': mk(s=[s]), 'bad device': mk(dev='x'), 'unknown industry': mk(k='xx'), 'prototype key': mk(k='__proto__'), 'constructor key': mk(k='constructor'),
    'service 99': mk(v=99), 'negative column': mk(c=-1), 'slot 18': mk(t=18), 'slot as text': mk(t='3'), 'slot 2.5': mk(t=2.5), 'slot null': mk(t=None), 'unknown action': mk(a='drop'), 'body null': None, 'body list': [],
}
got = {k: call(v)[0] for k, v in junk.items()}
check('junk fields all answer 400', set(got.values()) == {400}, {k: v for k, v in got.items() if v != 400})
check('broken JSON and huge body answer 400', call(0, raw=b'{oops')[0] == 400 and call(0, raw=b'{"a":"' + b'x' * 9000 + b'"}')[0] == 400)
check('foreign or missing origin refused', call(mk(), origin='https://example.com')[0] == 403 and call(mk(), origin=None)[0] == 403)
flip = g['code'][:-1] + ('0' if g['code'][-1] != '0' else '1')
check('forged, foreign, missing link code refused', [call(mk(code=c))[0] for c in (flip, get('qa' + rid(6))[1]['code'], None, '0' * 19)] == [410] * 4)
check('wrong day refused', call(mk(d='2020-01-01'))[0] == 410)
check('name without a booking pass refused', call({'a': 'name', 's': s, 'dev': me, 'pass': 'x', 'name': 'A'})[0] == 403)
nm = call({'a': 'name', 's': s, 'dev': me, 'pass': b[1]['pass'], 'name': '  ‮Lan\x00\n ' + 'x' * 80})
check('name is cleaned and cut', nm[0] == 200 and len(nm[1]['name']) == 40 and nm[1]['name'].startswith('Lan x'), nm[1])
free = [(k, c, t) for k in ('nail', 'kham', 'lop') for c in range(3) for t in range(17)]
random.shuffle(free); full = []
for k, c, t in free:
    full.append(call(mk(k=k, v={'nail': 2, 'kham': 0, 'lop': 1}[k], c=c, t=t))[0])
    if full[-1] == 429: break
check('a session stops at 30 bookings', full[-1] == 429 and len(get(s)[1]['rows']) == 30, f'{full.count(200)} more accepted, then 429')

with sync_playwright() as p:
    b = p.chromium.launch()
    errors = []

    def ctx(**kw):
        c = b.new_context(locale='vi-VN', timezone_id='Asia/Ho_Chi_Minh', **kw)
        c.set_default_timeout(WAIT); c.set_default_navigation_timeout(60000)
        c.on('weberror', lambda e: errors.append(str(e.error)))
        return c

    def go(page, url, sel):
        page.goto(url, wait_until='domcontentloaded'); page.wait_for_selector(sel, state='attached'); page.evaluate('document.fonts.ready.then(()=>1)')

    phone = {k: v for k, v in p.devices['iPhone 13'].items() if k != 'default_browser_type'} | {'viewport': {'width': 390, 'height': 664}}
    android = {k: v for k, v in p.devices['Pixel 7'].items() if k != 'default_browser_type'}

    # ---- 2. the big screen shows the code, phones book ----
    pc = ctx(viewport={'width': 1440, 'height': 900}).new_page()
    go(pc, base + '/dat-lich/', '#qr path'); pc.wait_for_timeout(600)
    pc.screenshot(path=str(shots / 'dl_pc_truoc.png'))
    url = read_qr(pc)
    check('QR on the screen decodes to our own link', url.startswith(base + '/hen/?c='), url)
    m1 = ctx(**phone).new_page(); go(m1, url, '.fm-go'); m1.screenshot(path=str(shots / 'dl_phone_chon.png'))
    m2 = ctx(**android).new_page(); go(m2, url, '.fm-go')      # opened before the first one books, so its list goes stale
    for m in (m1, m2):
        m.locator('.g-v .op', has_text='Gội đầu').click(); m.locator('.g-c .op', has_text='Vy').click()
        m.locator('.op-more').click(); m.locator('.g-t .op', has_text='14:00').click()
    check('button says what it will do', m1.inner_text('.fm-go') == 'Đặt 14:00 với Vy', m1.inner_text('.fm-go'))
    t0 = time.time(); m1.click('.fm-go'); m1.wait_for_selector('.slip:not([hidden])')
    pc.wait_for_selector('.l.moi')
    took = time.time() - t0; line = pc.inner_text('.l.moi')
    check('booking from the phone lands in the book', 'iPhone vừa đặt' in line and 'Gội đầu' in line, f'{took:.1f} s after the tap')
    cell = pc.evaluate("(()=>{const l=document.querySelector('.l.moi'),r=l.getBoundingClientRect(),h=[...document.querySelectorAll('.hrs li')].find(x=>x.textContent==='14:00').getBoundingClientRect();return [l.closest('.col').querySelector('h3').textContent, Math.abs(r.top-h.top)]})()")
    check('it sits in column Vy on the 14:00 row', cell[0] == 'Vy' and cell[1] <= 2, cell)
    check('screen announces it', 'iPhone vừa đặt 14:00 với Vy' in pc.inner_text('#say'), pc.inner_text('#say'))
    m1.fill('.slip-n input', '<b>Lan</b> Anh'); m1.click('.slip-n button')
    pc.wait_for_function("document.querySelector('.l.moi b').textContent.includes('Lan')")
    check('typed name shows as plain text', pc.inner_text('.l.moi b') == '<b>Lan</b> Anh')
    m1.screenshot(path=str(shots / 'dl_phone_xong.png')); pc.wait_for_timeout(400); pc.screenshot(path=str(shots / 'dl_pc_sau.png'))

    m2.click('.fm-go'); m2.wait_for_selector('.fm-no:not([hidden])')
    near = m2.locator('.near button').all_inner_texts()
    check('second phone is told the time is gone', m2.inner_text('.fm-no b') == 'Giờ này vừa có người đặt' and len(near) == 3, near)
    m2.screenshot(path=str(shots / 'dl_phone_trung.png'))
    m2.locator('.near button').first.click(); m2.click('.fm-go'); m2.wait_for_selector('.slip:not([hidden])')
    pc.wait_for_function("document.querySelectorAll('.l.moi').length===2")
    check('offered time can be booked', True, near[0])
    pc.click('.tab[data-k=san]'); pc.wait_for_timeout(300)
    check('industry switch changes columns and services', pc.locator('.col h3').all_inner_texts() == ['Sân 1', 'Sân 2', 'Sân 3'] and pc.locator('.l.moi').count() == 0, pc.inner_text('#so-ten'))
    m3 = ctx(**phone).new_page(); go(m3, read_qr(pc), '.fm-go')
    check('phone opens the industry shown on the screen', m3.inner_text('h1') == 'Đặt sân cầu lông', m3.inner_text('h1'))
    pc.click('.tab[data-k=lop]'); m3.click('.fm-go'); pc.wait_for_selector('.l.moi')
    check('screen turns to the book that got the booking', pc.inner_text('#so-ten') == 'Sổ của sân')
    for k in ('kham', 'lop'):
        pc.click(f'.tab[data-k={k}]'); pc.wait_for_timeout(250); pc.screenshot(path=str(shots / f'dl_pc_{k}.png'))
    x = ctx(**phone).new_page()
    go(x, base + '/hen/?c=' + url.split('c=')[1].split('&')[0][:9] + 'mx00000az0123456789', 'h1'); x.wait_for_function("!document.getElementById('h').textContent.includes('Đang')")
    check('old code says it has expired', x.inner_text('h1') == 'Mã này đã hết hạn', x.inner_text('h1'))
    go(x, base + '/hen/', 'h1'); x.wait_for_function("!document.getElementById('h').textContent.includes('Đang')")
    check('link without a code explains itself', 'thiếu mã' in x.inner_text('h1'))

    # ---- 3. one phone only ----
    one = ctx(**phone).new_page(); go(one, base + '/dat-lich/', '#qr path'); one.wait_for_timeout(500)
    one.screenshot(path=str(shots / 'dl_mobile_truoc.png'))
    r = one.locator('.fm-go').bounding_box(); peek = one.locator('.ngay').bounding_box()
    check('book button is on the first phone screen', r['y'] + r['height'] <= 664, f"button bottom {r['y'] + r['height']:.0f}, book starts {peek['y']:.0f} of 664")
    one.tap('.fm-go'); one.wait_for_selector('.l.minh'); one.wait_for_timeout(900)
    r = one.locator('.l.minh').bounding_box()
    check('own line is in view in the book below', r['y'] >= 0 and r['y'] + r['height'] <= 664, f"{r['y']:.0f} to {r['y'] + r['height']:.0f}")
    one.screenshot(path=str(shots / 'dl_mobile_sau.png'))
    one.click('text=Thử đặt trùng giờ này'); one.wait_for_selector('.slip .fm-no:not([hidden])')
    check('try-a-clash button gets a real refusal', 'Giờ này vừa có người đặt' in one.inner_text('.slip .fm-no') and one.locator('.l.moi').count() == 1, one.inner_text('.slip .fm-no').replace('\n', ' '))
    one.screenshot(path=str(shots / 'dl_mobile_trung.png'))
    one.click('.slip-a button:has-text("Đổi giờ")'); one.locator('.g-c .op', has_text='Ngân').click(); one.locator('.g-t .op').last.click(); one.click('.fm-go')
    one.wait_for_function("document.querySelector('.l.minh')?.closest('.col').querySelector('h3').textContent==='Ngân'"); one.wait_for_timeout(900)
    r = one.locator('.l.minh').bounding_box()
    check('changing the time moves the line and shows it', one.locator('.l.moi').count() == 1 and r['y'] >= 0 and r['y'] + r['height'] <= 664, f"{r['y']:.0f} to {r['y'] + r['height']:.0f}")
    one.wait_for_timeout(2500); check('polling does not undo it', one.locator('.l.moi').count() == 1)

    # ---- 4. opening day rule, same file the server uses ----
    days = pc.evaluate("""async()=>{const m=await import('/dat-lich/sets.js');const D=s=>Date.parse(s+'+07:00');
      const free=(k,now)=>{const d=m.dayOf(now);let n=0;for(let c=0;c<3;c++)for(let t=0;t<18;t++)if(m.fits(k,m.busyOf(k,[]),c,t,m.SETS[k].svcs[0][1],d,now))n++;return n};
      const seedOk=Object.entries(m.SETS).every(([k,x])=>{const b=new Set();return x.seed.every(([c,t,n])=>{for(let i=0;i<n;i++){const z=c+':'+(t+i);if(b.has(z)||t+i>=18)return false;b.add(z)}return true})});
      return {a:m.dayOf(D('2026-12-12T00:01')),b:m.dayOf(D('2026-12-12T13:59')),c:m.dayOf(D('2026-12-12T14:00')),d:m.dayOf(D('2026-12-31T23:50')),seedOk,least:Object.keys(m.SETS).map(k=>free(k,D('2026-12-12T13:59'))),past:m.fits('nail',new Set(),0,0,1,'2026-12-12',D('2026-12-12T10:00'))}}""")
    check('today until 14:00, then tomorrow; hours gone are closed; samples do not overlap', [days[k] for k in 'abcd'] == ['2026-12-12', '2026-12-12', '2026-12-13', '2027-01-01'] and days['seedOk'] and not days['past'] and min(days['least']) >= 3, days)

    # ---- 5. keyboard only, on a computer ----
    kb = ctx(viewport={'width': 1440, 'height': 900}).new_page(); go(kb, base + '/dat-lich/', '#qr path')
    active = lambda: kb.evaluate("(()=>{const a=document.activeElement;return a.id||a.className||a.textContent.trim().slice(0,20)})()")
    for _ in range(14):
        kb.keyboard.press('Tab')
        if active() == 'doi': break
    kb.keyboard.press('Enter'); kb.wait_for_selector('.fm-go', state='visible')
    check('keyboard opens the form and lands in it', kb.evaluate("document.activeElement.type==='radio'"))
    kb.keyboard.press('ArrowRight'); kb.keyboard.press('Tab'); kb.keyboard.press('ArrowRight'); kb.keyboard.press('Tab'); kb.keyboard.press('ArrowRight')
    ring = kb.evaluate("getComputedStyle(document.activeElement.nextElementSibling).outlineStyle")
    kb.screenshot(path=str(shots / 'dl_pc_banphim.png'))
    kb.wait_for_timeout(2200)      # a poll comes in: focus must survive it
    check('focus ring shows and survives polling', ring == 'solid' and kb.evaluate("document.activeElement.type==='radio'"), ring)
    want = kb.inner_text('.fm-go'); kb.keyboard.press('Enter'); kb.wait_for_selector('.l.minh')
    check('Enter books the chosen time', 'Vy' in want and kb.evaluate("document.activeElement.className") == 'slip-top', want)

    # ---- 6. reduced motion ----
    rm = ctx(reduced_motion='reduce', **phone).new_page(); go(rm, base + '/dat-lich/', '#qr path'); rm.tap('.fm-go'); rm.wait_for_selector('.l.minh')
    anim = rm.evaluate("[getComputedStyle(document.querySelector('.l.minh')).animationName, getComputedStyle(document.documentElement).scrollBehavior, document.getAnimations().length]")
    check('reduced motion: nothing animates', anim == ['none', 'auto', 0], anim)

    # ---- 7. layout, before and after booking ----
    for w, h in [(320, 640), (360, 740), (390, 664), (430, 932), (768, 1024), (1024, 768), (1366, 768), (1440, 900), (1920, 1080), (2560, 1440)]:
        mob = w < 800
        q = ctx(viewport={'width': w, 'height': h}, has_touch=mob, is_mobile=mob).new_page()
        go(q, base + '/dat-lich/', '#qr path'); q.wait_for_timeout(300)
        for k in ('nail', 'san', 'kham', 'lop'):
            q.click(f'.tab[data-k={k}]')
            over = q.evaluate('document.documentElement.scrollWidth - innerWidth')
            clip = q.evaluate("[...document.querySelectorAll('.tab,.op span,.op b,.fm-go,.col h3,.l b,.l .s,.tp,.zbtn,h1,h2,h3')].filter(e=>e.offsetParent&&e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline').map(e=>e.textContent.slice(0,30))")
            small = q.evaluate("[...document.querySelectorAll('main button,main a.zbtn,.op')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<43.5).map(e=>e.textContent.trim().slice(0,30))")
            if k == 'nail': q.screenshot(path=str(shots / f'dl_full_{w}.png'), full_page=True)
            if over > 0 or clip or small: break
        check(f'layout {w}', over <= 0 and not clip and not small, f'{k}: overflow={over} clipped={clip} small={small}')
        if w in (320, 1440):
            if not mob: q.click('#doi')
            q.click('.fm-go'); q.wait_for_selector('.l.minh'); q.click('text=Thử đặt trùng giờ này'); q.wait_for_selector('.slip .fm-no:not([hidden])')
            over = q.evaluate('document.documentElement.scrollWidth - innerWidth'); q.screenshot(path=str(shots / f'dl_dat_{w}.png'))
            check(f'layout {w} after booking', over <= 0, f'overflow={over}')
        q.close()
        if w <= 430:
            hp = ctx(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True).new_page(); go(hp, url, '.fm-go')
            over = hp.evaluate('document.documentElement.scrollWidth - innerWidth'); check(f'/hen/ layout {w}', over <= 0, f'overflow={over}'); hp.close()
    check('no script errors', not errors, errors[:3])
    b.close()
print('PASS' if not bad else f'FAIL {bad}')
sys.exit(bool(bad))
