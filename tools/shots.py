import sys, pathlib
from playwright.sync_api import sync_playwright
root = pathlib.Path(sys.argv[1]).resolve(); out = pathlib.Path(sys.argv[2])
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width':1200,'height':630})
    pg.goto((root/'tools/og.html').as_uri()); pg.wait_for_timeout(1500)
    pg.screenshot(path=str(root/'og.png'))
    for name,vw,vh in [('desk',1920,1080),('mob',390,844)]:
        pg = b.new_page(viewport={'width':vw,'height':vh})
        pg.goto('http://127.0.0.1:8799/'); pg.wait_for_timeout(1500)
        print(name,'overflow', pg.evaluate('document.documentElement.scrollWidth')-vw)
        pg.screenshot(path=str(out/f'{name}.png'), full_page=(name=='mob'))
    b.close()
