"""Screenshot of the real scanning app (DiemDanhQR) while it reads a sample card: fake camera video, fake Sheets reply.
Usage: python tools/shot_scan_app.py  -> .wrangler/cam/s*.png; the best frame is cropped to 780x1340 as diem-danh/app.webp"""
import subprocess, sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
W = Path('.wrangler/cam'); W.mkdir(parents=True, exist_ok=True)
NAMES = {'L02': 'Trần Gia Bảo', 'L03': 'Lê Khánh Linh', 'L01': 'Nguyễn Minh Anh'}
CARD = """<meta charset=utf-8><script src="{qr}"></script><style>body{{margin:0;width:720px;height:960px;background:#8d7a66 linear-gradient(115deg,#9c8872,#79675a);display:grid;place-items:center;font-family:'Segoe UI'}}
.c{{width:300px;background:#fff;border-radius:22px;padding:24px 24px 20px;text-align:center;transform:rotate(-3deg);box-shadow:0 18px 40px #0006}}svg{{width:252px;height:252px;display:block}}b{{font-size:27px;display:block;margin-top:14px}}span{{font-size:19px;color:#555}}</style>
<div class=c><svg id=q></svg><b>{name}</b><span>{id} · Lớp Toán 7</span></div><script>var q=qrcode(0,'M');q.addData('{id}');q.make();var n=q.getModuleCount(),d='';for(var y=0;y<n;y++)for(var x=0;x<n;x++)if(q.isDark(y,x))d+='M'+x+' '+y+'h1v1h-1z';document.getElementById('q').setAttribute('viewBox','0 0 '+n+' '+n);document.getElementById('q').innerHTML='<path d="'+d+'"/>'</script>"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 720, 'height': 960})
    qr = Path('diem-danh/qr.js').resolve().as_uri()
    for i, (k, n) in enumerate(NAMES.items()):
        f = W / f'{i}.html'; f.write_text(CARD.format(qr=qr, name=n, id=k), encoding='utf8'); pg.goto(f.resolve().as_uri()); pg.wait_for_timeout(300); pg.screenshot(path=str(W / f'c{i}.png'))
    b.close()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '1/4', '-i', str(W / 'c%d.png'), '-r', '15', '-pix_fmt', 'yuvj420p', '-q:v', '3', str(W / 'cam.mjpeg')], check=True)
    b = p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-video-capture={(W / "cam.mjpeg").resolve()}'])
    c = b.new_context(viewport={'width': 390, 'height': 800}, device_scale_factor=2, locale='vi-VN', timezone_id='Asia/Ho_Chi_Minh', permissions=['camera'])
    c.add_init_script("localStorage.setItem('qr_attendance_gas_url','https://script.google.com/macros/s/SAMPLE/exec')")
    def gas(r):
        i = parse_qs(urlparse(r.request.url).query).get('scannedId', [''])[0]
        r.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'}, body='{"result":"SUCCESS: %s"}' % (NAMES.get(i) or 'CONNECTION_OK'))
    c.route('https://script.google.com/**', gas)
    pg = c.new_page(); pg.on('console', lambda m: print('console', m.text[:150]) if m.type == 'error' else None)
    pg.goto('https://tthanh2k6.github.io/DiemDanhQR/', wait_until='networkidle'); pg.click('#btnStartCamera')
    for i in range(40):
        pg.wait_for_timeout(350)
        if len(pg.inner_text('#logList')) > 3 and int(pg.inner_text('#logCount').split()[0] or 0) >= 2: break
    print(i, pg.inner_text('#logCount'), '|', pg.inner_text('#logList')[:200].replace('\n', ' '), '|', pg.inner_text('#scanToastName'))
    for k in range(6):
        pg.screenshot(path=str(W / f's{k}.png'), full_page=True); pg.wait_for_timeout(500)
    b.close()
