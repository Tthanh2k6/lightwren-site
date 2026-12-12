import sys
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser(description="Check note and shared page layouts.")
parser.add_argument('base')
parser.add_argument('tag')
parser.add_argument('pages', nargs='*', help='Page paths; defaults to all public pages')
args=parser.parse_args()
base=args.base.rstrip('/'); tag=args.tag
pages=args.pages or ['/notes/reading-structured-data/', '/notes/silent-chrome-tabs/', '/', '/privacy/', '/notes/', '/vi/', '/diem-danh/', '/q/', '/dat-lich/', '/hen/', '/404', '/ds/']
local=base.startswith('http://127.0.0.1')
shots=Path('tools/shots'); shots.mkdir(parents=True,exist_ok=True)
ok=True
with sync_playwright() as p:
    b=p.chromium.launch()
    context=b.new_context()
    for page in pages:
        for vw,vh in [(1920,1080),(1366,768),(390,844),(2560,1440)]:
            q=context.new_page();q.set_viewport_size({'width':vw,'height':vh})
            q.goto(base+('/404.html' if local and page=='/404' else page),wait_until='domcontentloaded',timeout=60000);q.wait_for_timeout(2500)
            if not q.evaluate('document.fonts.size'):
                print(f'{page} {vw}: font download unavailable; checking fallback layout')
            css=q.evaluate("[...document.styleSheets].map(s=>s.href).filter(Boolean).filter(h=>h.includes('lightwren')||h.includes('pages.dev')).join(' ')")
            over=q.evaluate('document.documentElement.scrollWidth')-vw
            R="(s=>{const e=document.querySelector(s);if(!e||getComputedStyle(e).display==='none')return null;const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.right)]})"
            if page == '/notes/reading-structured-data/':
                art=q.evaluate(R+"('.n-body')"); toc=q.evaluate(R+"('.n-toc')"); side=q.evaluate(R+"('.n-side')")
                top=[q.evaluate(R+"('.n-top .brand')")[0], q.evaluate(R+"('.n-top nav')")[1]]
                font=q.evaluate("getComputedStyle(document.querySelector('h1')).fontFamily.split(',')[0]")
                left=(toc or art)[0]; right=vw-(side or art)[1]
                gaps=[art[0]-toc[1] if toc else 0, (side[0]-art[1]) if side else 0]
                checks={'overflow':over<=0,'font':'Bricolage' not in font,
                  'edges_balanced':abs(left-right)<=40 if vw>1000 else True,
                  'edges_small':max(left,right)<=max(100,0.07*vw) if vw<=1920 else True,
                  'header_matches_content':abs(top[0]-left)<=4 and abs((vw-top[1])-right)<=4 if vw>1000 else True,
                  'side_shown_wide':(side is not None) if vw>=1440 else True,
                  'gaps_ok':max(gaps)<=260}
                print(f"{vw}: art={art} toc={toc} side={side} header={top} edges={left}/{right} gaps={gaps} font={font} "+' '.join(k+('=ok' if v else '=FAIL') for k,v in checks.items()))
            else:
                art=q.evaluate(R+"('main > .wide')")
                brand=q.evaluate(R+"('.site-top .brand')")
                nav=q.evaluate(R+"('.site-top nav')")
                if art is None:  # page without the LDS grid (old home with fixed sidebar): overflow only
                    checks={'overflow':over<=0}
                    print(f"{page} {vw}: no LDS grid, overflow={'ok' if over<=0 else 'FAIL'}")
                    if not all(checks.values()): ok=False
                    q.screenshot(path=str(shots / f'{tag}_{page.strip(chr(47)).replace(chr(47), chr(45)) or "home"}_{vw}.png'), full_page=True); q.close()
                    continue
                left=art[0]; right=vw-art[1]
                checks={'overflow':over<=0,
                    'edges_small':max(left,right)<=max(100,.07*vw),
                    'header_matches_content':abs(brand[0]-left)<=4 and abs(nav[1]-art[1])<=4 if brand and nav else True}
                print(f"{page} {vw}: content={art} header={brand}/{nav} "+' '.join(k+('=ok' if v else '=FAIL') for k,v in checks.items()))
            if not all(checks.values()): ok=False
            if page == '/notes/reading-structured-data/':
                q.evaluate("document.getElementById('why').scrollIntoView()");q.wait_for_timeout(300)
            q.screenshot(path=str(shots / f'{tag}_{page.strip(chr(47)).replace(chr(47), chr(45)) or "home"}_{vw}.png'), full_page=True); q.close()
    b.close()
    import urllib.request
    for path in ['/','/projects/','/projects/cdp-share/','/notes/reading-structured-data/','/notes/notes.css','/styles.css','/ds/','/ds/lds.css','/ds/lds.js','/ds/tokens.css','/privacy/','/notes/','/notes/feed.xml','/404.html','/notes/reading-structured-data/og.png','/notes/silent-chrome-tabs/','/notes/silent-chrome-tabs/og.png','/vi/','/vi/vi.css','/diem-danh/','/diem-danh/dd.js','/diem-danh/og.png','/q/','/tt','/diemdanh','/dat-lich/','/hen/','/datlich','/sitemap.xml','/llms.txt','/nope-404']:
        for _ in range(3):
            try: st=urllib.request.urlopen(urllib.request.Request(base+path,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).status
            except Exception as e: st=getattr(e,'code',str(e))
            if isinstance(st,int): break
        print(path, st)
        want=404 if path=='/nope-404' else 200
        if st!=want: ok=False
    if local:
        print('/t beacon, /admin, /admin/api: SKIP (local static server)')
        try:
            urllib.request.urlopen(base+'/stats',timeout=30)
            ok=False
        except urllib.error.HTTPError as e:
            print('/stats',e.code)
            if e.code!=404: ok=False
    else:
        import json as _j
        host=base.split('//')[1]
        try:
            rq=urllib.request.Request(base+'/t',data=_j.dumps({'p':'/qa-check','e':'view','r':''}).encode(),method='POST',
               headers={'content-type':'application/json','origin':base,'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140 QA-lightwren'})
            st=urllib.request.urlopen(rq,timeout=30).status
        except Exception as e: st=getattr(e,'code',str(e))
        print('/t beacon', st)
        if st!=204: ok=False
        for path,wants in [('/admin',(200,503) if 'pages.dev' in base else (200,)),('/admin/api',(401,503) if 'pages.dev' in base else (401,)),('/stats',(404,))]:
            for _ in range(3):
                try: st=urllib.request.urlopen(urllib.request.Request(base+path,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).status
                except Exception as e: st=getattr(e,'code',str(e))
                if isinstance(st,int): break
            print(path, st)
            if st not in wants: ok=False
print('PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
