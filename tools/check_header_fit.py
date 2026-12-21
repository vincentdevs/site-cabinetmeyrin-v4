import asyncio, glob, collections
from playwright.async_api import async_playwright
# hdrfit.py : on every page, does the header text stay inside its header, and how many lines is the title?
R='/home/claude/site-cabinetmeyrin-v4/v5/'
pages=[f[len(R):-10] for f in sorted(glob.glob(R+'**/index.html',recursive=True)) if 'http-equiv="refresh"' not in open(f).read()[:3000]]
JS="""() => { const h=document.querySelector('main > .ph'); if(!h) return null; const t=h.querySelector('.ph-txt'); if(!t) return null; const H=h.getBoundingClientRect(), T=t.getBoundingClientRect(); const h1=h.querySelector('h1:not(.kw), h2.hero-title'); const lh=parseFloat(getComputedStyle(h1).lineHeight)||1; const a=h.querySelector('.acts'); const A=a?a.getBoundingClientRect():T; const first=t.firstElementChild.getBoundingClientRect(); return [Math.round(first.top-H.top), Math.round(H.bottom-A.bottom), Math.round(h1.getBoundingClientRect().height/lh), Math.round(H.height), Math.round(parseFloat(getComputedStyle(h1).fontSize))] }"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        for w,h in ((1288,625),(1440,800),(1920,1000),(1100,800),(390,800)):
            pg=await (await b.new_context(viewport={"width":w,"height":h})).new_page(); bad=[]; lines=collections.Counter(); hs=[]
            for path in pages:
                await pg.goto(f"http://localhost:8765/site-cabinetmeyrin-v4/v5/{path}",wait_until="domcontentloaded"); await pg.wait_for_timeout(60)
                r=await pg.evaluate(JS)
                if not r: continue
                lines[r[2]]+=1; hs.append(r[3])
                if r[0]<12 or r[1]<12 or r[2]>4: bad.append((path,r))
            print(w,h,'title lines',dict(lines),'header height',min(hs),max(hs),'problems',len(bad),bad[:6]); await pg.close()
        await b.close()
asyncio.run(main())
