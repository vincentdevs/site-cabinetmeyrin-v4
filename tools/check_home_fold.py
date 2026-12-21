import asyncio, sys
from playwright.async_api import async_playwright
from PIL import Image
# fold.py : does the home header end exactly at the bottom of the window? One row per screen size.
SIZES=[(1288,625),(1440,800),(1920,1000),(2560,1300),(1366,1024),(1280,560),(1024,768),(768,1024),(390,800),(360,640),(844,390)]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]); ims=[]
        for lang in ("","en/"):
            for w,h in SIZES:
                pg=await (await b.new_context(viewport={"width":w,"height":h})).new_page()
                await pg.goto(f"http://localhost:8765/site-cabinetmeyrin-v4/v5/{lang}",wait_until="networkidle")
                await pg.evaluate("document.querySelectorAll('.arrive').forEach(e=>e.classList.add('in'))"); await pg.wait_for_timeout(500)
                r=await pg.evaluate("(()=>{const h=document.querySelector('.hero5-home').getBoundingClientRect(); const t=document.querySelector('.hero5-home .ph-txt').getBoundingClientRect(); const a=document.querySelector('.hero5-home .acts').getBoundingClientRect(); return [Math.round(h.top),Math.round(h.bottom),innerHeight,Math.round(a.bottom),document.documentElement.scrollWidth>innerWidth]})()")
                print(lang or 'fr',w,h,'hero top/bottom',r[0],r[1],'window',r[2],'gap',r[2]-r[1],'cta bottom',r[3],'overflow-x',r[4])
                if lang=="":
                    await pg.screenshot(path='shots/_f.jpg',type='jpeg',quality=80); im=Image.open('shots/_f.jpg'); ims.append(im.resize((int(im.width*330/im.height),330)))
                await pg.close()
        W=1500; rows=[[]]; x=0
        for i in ims:
            if x+i.width>W: rows.append([]); x=0
            rows[-1].append(i); x+=i.width+8
        s=Image.new('RGB',(W,len(rows)*338),'red'); y=0
        for r in rows:
            x=0
            for i in r: s.paste(i,(x,y)); x+=i.width+8
            y+=338
        s.save('shots/fold.jpg',quality=82); await b.close()
asyncio.run(main())
