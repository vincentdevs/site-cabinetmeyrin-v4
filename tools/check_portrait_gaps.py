import asyncio, glob
from playwright.async_api import async_playwright
# circles.py : smallest gap between neighbouring round portraits on every v5 page, at several widths
pages=[f[len('/home/claude/site-cabinetmeyrin-v4/v5/'):-10] for f in glob.glob('/home/claude/site-cabinetmeyrin-v4/v5/**/index.html',recursive=True)]
JS="""() => { const r=[...document.querySelectorAll('.tc-pic, .person .disc, .ql-pic, .pf-pic, [class*=avatar], .disc')].map(e=>({c:e.className,b:e.getBoundingClientRect()})).filter(x=>x.b.width>0);
 let m=1e9, who='';
 for(let i=0;i<r.length;i++)for(let j=i+1;j<r.length;j++){const a=r[i].b,b=r[j].b; const dx=Math.max(0,Math.max(a.left,b.left)-Math.min(a.right,b.right)); const dy=Math.max(0,Math.max(a.top,b.top)-Math.min(a.bottom,b.bottom)); const d=Math.hypot(dx,dy); if(d<m){m=d;who=r[i].c+' / '+r[j].c+' w'+Math.round(a.width)}}
 return [r.length,Math.round(m),who]}"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        for w in (390,768,1100,1440):
            pg=await (await b.new_context(viewport={"width":w,"height":900})).new_page()
            seen={}
            for path in pages:
                if 'http-equiv="refresh"' in open('/home/claude/site-cabinetmeyrin-v4/v5/'+path+'index.html').read()[:3000]: continue
                try:
                    await pg.goto(f"http://localhost:8765/site-cabinetmeyrin-v4/v5/{path}",wait_until="domcontentloaded")
                    n,m,who=await pg.evaluate(JS)
                except Exception as e: print('ERR',path); continue
                if n>1 and m<20: seen.setdefault((m,who),[]).append(path)
            for k,v in sorted(seen.items()): print(w,k,len(v),v[:3])
        await b.close()
asyncio.run(main())
