from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1280,'height':800}, device_scale_factor=1.5)
    pg.goto('https://appleakcheck.vercel.app/', wait_until='networkidle'); pg.wait_for_timeout(1500)
    pg.screenshot(path='assets/appleakcheck.png'); b.close()
