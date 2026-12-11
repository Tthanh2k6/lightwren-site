import sys
from playwright.sync_api import sync_playwright
base=sys.argv[1].rstrip('/'); tag=sys.argv[2]
ok=True
with sync_playwright() as p:
    for vw,vh in [(1920,1080),(1366,768),(390,844)]:
        b=p.chromium.launch();q=b.new_page(viewport={'width':vw,'height':vh})
        q.goto(base+'/notes/reading-structured-data/',wait_until='domcontentloaded',timeout=60000);q.wait_for_timeout(2500)
        css=q.evaluate("[...document.styleSheets].map(s=>s.href).filter(Boolean).filter(h=>h.includes('lightwren')||h.includes('pages.dev')).join(' ')")
        over=q.evaluate('document.documentElement.scrollWidth')-vw
        art=q.evaluate("(()=>{const r=document.querySelector('.n-body').getBoundingClientRect();return [Math.round(r.left),Math.round(r.right)]})()")
        rail=q.evaluate("(()=>{const e=document.querySelector('.n-rail');if(getComputedStyle(e).display==='none')return null;const r=document.querySelector('.n-rail-in').getBoundingClientRect();return [Math.round(r.left),Math.round(r.right)]})()")
        font=q.evaluate("getComputedStyle(document.querySelector('h1')).fontFamily.split(',')[0]")
        left=art[0]; right_space = vw-(rail[1] if rail else art[1])
        bal = abs(left-right_space)<=40 if vw>1000 else True
        gap = (rail[0]-art[1]) if rail else None
        print(f"{vw}: overflow={over} article={art} rail={rail} gap={gap} leftMargin={left} rightMargin={right_space} balanced={bal} h1font={font}")
        if over>0 or not bal or 'Bricolage' in font: ok=False
        q.evaluate("document.getElementById('why').scrollIntoView()");q.wait_for_timeout(300)
        q.screenshot(path=f'qa_{tag}_{vw}.png'); b.close()
    import urllib.request
    for path in ['/','/notes/reading-structured-data/','/notes/notes.css','/styles.css','/notes/reading-structured-data/og.png','/sitemap.xml','/llms.txt','/nope-404']:
        try: st=urllib.request.urlopen(urllib.request.Request(base+path,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).status
        except Exception as e: st=getattr(e,'code',str(e))
        print(path, st)
print('PASS' if ok else 'FAIL')
