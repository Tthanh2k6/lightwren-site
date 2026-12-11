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
        R="(s=>{const e=document.querySelector(s);if(!e||getComputedStyle(e).display==='none')return null;const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.right)]})"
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
        if not all(checks.values()): ok=False
        q.evaluate("document.getElementById('why').scrollIntoView()");q.wait_for_timeout(300)
        q.screenshot(path=f'qa_{tag}_{vw}.png'); b.close()
    import urllib.request
    for path in ['/','/notes/reading-structured-data/','/notes/notes.css','/styles.css','/notes/reading-structured-data/og.png','/sitemap.xml','/llms.txt','/nope-404']:
        for _ in range(3):
            try: st=urllib.request.urlopen(urllib.request.Request(base+path,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).status
            except Exception as e: st=getattr(e,'code',str(e))
            if isinstance(st,int): break
        print(path, st)
        want=404 if path=='/nope-404' else 200
        if st!=want: ok=False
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
