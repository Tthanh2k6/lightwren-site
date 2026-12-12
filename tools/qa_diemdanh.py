"""End-to-end check of the live demo on /diem-danh/: reads the QR out of a screenshot like a phone camera would,
opens the decoded link in a phone browser and waits for the tick on the first screen.
Usage: python tools/qa_diemdanh.py BASE [SHOT_DIR]"""
import sys, time, json
from pathlib import Path
import cv2
import numpy as np
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/')
shots = Path(sys.argv[2] if len(sys.argv) > 2 else 'tools/shots'); shots.mkdir(parents=True, exist_ok=True)
bad = []


def check(name, ok, info=''):
    print(('ok   ' if ok else 'FAIL ') + name, info)
    if not ok: bad.append(name)


def read_qr(page):
    img = cv2.imdecode(np.frombuffer(page.locator('#qr').screenshot(), np.uint8), cv2.IMREAD_COLOR)
    img = cv2.copyMakeBorder(img, 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    return cv2.QRCodeDetector().detectAndDecode(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))[0]


with sync_playwright() as p:
    b = p.chromium.launch()
    errors = []

    def ctx(**kw):
        c = b.new_context(locale='vi-VN', timezone_id='Asia/Ho_Chi_Minh', **kw)
        c.on('weberror', lambda e: errors.append(str(e.error)))
        return c

    phone = {k: v for k, v in p.devices['iPhone 13'].items() if k != 'default_browser_type'}
    android = {k: v for k, v in p.devices['Pixel 7'].items() if k != 'default_browser_type'}

    # 1. computer shows the code, two phones scan it
    pc = ctx(viewport={'width': 1440, 'height': 900}).new_page()
    pc.goto(base + '/diem-danh/', wait_until='load')
    pc.wait_for_selector('#qr path'); pc.wait_for_timeout(1500)
    pc.screenshot(path=str(shots / 'dd_pc_truoc.png'))
    url = read_qr(pc)
    check('QR on the screen decodes to our own link', url.startswith(base + '/q/?c='), url)
    c1 = ctx(**phone); m1 = c1.new_page(); t0 = time.time()
    m1.goto(url, wait_until='load'); m1.wait_for_selector('main.ok', timeout=10000)
    pc.wait_for_selector('tr.you.ok', timeout=10000)
    check('tick shows on the computer', True, f'{time.time() - t0:.1f} s after opening the link')
    check('counter moved to 3/5', pc.inner_text('#dem') == '3/5', pc.inner_text('#dem'))
    m1.fill('#n', '<b>Lan</b> Anh'); m1.click('text=Ghi tên >> nth=-1')
    pc.wait_for_function("document.querySelector('tr.you .nm').textContent.includes('Lan')", timeout=10000)
    check('typed name shows as plain text', pc.inner_text('tr.you .nm') == '<b>Lan</b> Anh', pc.inner_text('tr.you .nm'))
    m1.screenshot(path=str(shots / 'dd_phone_ok.png'))
    pc.wait_for_timeout(400); pc.screenshot(path=str(shots / 'dd_pc_sau.png'))
    m1.goto(read_qr(pc), wait_until='load'); m1.wait_for_selector('main.ok')
    check('same phone again is refused a second row', 'đã điểm danh' in m1.inner_text('#h') and pc.locator('tr.you').count() == 1, m1.inner_text('#h'))
    m2 = ctx(**android).new_page(); m2.goto(read_qr(pc), wait_until='load'); m2.wait_for_selector('main.ok')
    pc.wait_for_function("document.querySelectorAll('tr.you.ok').length===2", timeout=10000)
    check('second phone adds a second row', 'Android' in pc.inner_text('tr.you >> nth=1'), pc.inner_text('tr.you >> nth=1').replace('\n', ' ').replace('\t', ' '))
    for k in ('clb', 'nv'):
        pc.click(f'.so-tabs [data-k={k}]'); check(f'tab {k} keeps the scans', pc.locator('tr.you.ok').count() == 2, pc.inner_text('#h-ten'))

    # 2. one phone only: tap the code
    c3 = ctx(**phone); one = c3.new_page(); one.goto(base + '/diem-danh/', wait_until='load'); one.wait_for_selector('#qr path'); one.wait_for_timeout(800)
    one.screenshot(path=str(shots / 'dd_mobile_truoc.png'))
    one.tap('#qr'); one.wait_for_selector('tr.you.ok', timeout=10000)
    one.wait_for_timeout(500); one.screenshot(path=str(shots / 'dd_mobile_sau.png'))
    box = one.locator('tr.you.ok').bounding_box()
    check('tick is inside the first phone screen', box['y'] + box['height'] <= one.viewport_size['height'], f"row bottom {box['y'] + box['height']:.0f} of {one.viewport_size['height']}")
    one.tap('#qr'); one.wait_for_function("document.getElementById('say').textContent.includes('không tính lần hai')", timeout=8000)
    check('second tap is not counted', one.locator('tr.you.ok').count() == 1)

    # 3. server rules
    r = pc.request
    H = {'origin': base}
    api = base + '/diem-danh/api'
    s, dev = 'qaqaqa22', 'qaqaqaqaqaqaqa22'
    j = r.get(f'{api}?s={s}&invite=1').json()
    post = lambda o, h=H: r.post(api, data=json.dumps(o), headers=h).status
    check('wrong code refused', post({'a': 'scan', 's': s, 'k': '0000000000', 'dev': dev}) == 410)
    check('code of another session refused', post({'a': 'scan', 's': 'qaqaqa33', 'k': j['code'], 'dev': dev}) == 410)
    check('foreign origin refused', post({'a': 'scan', 's': s, 'k': j['code'], 'dev': dev}, {'origin': 'https://example.com'}) == 403)
    check('name without a scan refused', post({'a': 'name', 's': s, 'dev': dev, 'pass': 'x', 'name': 'A'}) == 403)
    check('bad session id refused', r.get(f"{api}?s=a'b").status == 400)
    check('invite link works', post({'a': 'scan', 's': s, 'k': j['invite'], 'dev': dev}) == 200)
    check('changed invite refused', post({'a': 'scan', 's': s, 'k': j['invite'][:-1] + ('0' if j['invite'][-1] != '0' else '1'), 'dev': dev}) == 410)

    # 4. an old screenshot of the code stops working (two changes = at least 60 s)
    old = read_qr(pc); t0 = time.time()
    pc.wait_for_timeout(61500)
    m4 = ctx(**phone).new_page(); m4.goto(old, wait_until='load')
    m4.wait_for_function("!document.getElementById('h').textContent.includes('Đang')")
    check('photo of the code expired after a minute', 'hết hạn' in m4.inner_text('#h'), m4.inner_text('#h'))
    m4.screenshot(path=str(shots / 'dd_phone_hethan.png'))
    check('code on the screen did change', read_qr(pc) != old)

    # 5. layout at every size
    for w, h in [(320, 640), (360, 740), (390, 844), (430, 932), (768, 1024), (1024, 768), (1366, 768), (1440, 900), (1920, 1080), (2560, 1440)]:
        q = ctx(viewport={'width': w, 'height': h}, has_touch=w < 800, is_mobile=w < 800).new_page()
        q.goto(base + '/diem-danh/', wait_until='load'); q.wait_for_selector('#qr path'); q.wait_for_timeout(600)
        over = q.evaluate('document.documentElement.scrollWidth - innerWidth')
        clip = q.evaluate("[...document.querySelectorAll('.so-list td,.so-list th,.tp,.zbtn,h1,h2,h3')].filter(e=>e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline').map(e=>e.textContent.slice(0,30))")
        small = q.evaluate("[...document.querySelectorAll('main button,main a.zbtn')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<43).map(e=>e.textContent.trim().slice(0,30))")
        check(f'layout {w}', over <= 0 and not clip and not small, f'overflow={over} clipped={clip} small={small}')
        q.screenshot(path=str(shots / f'dd_full_{w}.png'), full_page=True)
        q.close()
    check('no script errors', not errors, errors[:3])
    b.close()
print('PASS' if not bad else f'FAIL {bad}')
sys.exit(bool(bad))
