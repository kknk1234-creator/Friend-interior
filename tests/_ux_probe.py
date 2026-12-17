import os,json
_LIBS="/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS): os.environ["LD_LIBRARY_PATH"]=_LIBS+":"+os.environ.get("LD_LIBRARY_PATH","")
from playwright.sync_api import sync_playwright
B="https://kknk1234-creator.github.io/Friend-interior/"
TARGETS=[("index",B),("price",B+"price.html"),("cases",B+"cases.html")]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox"]); ctx=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=2)
    for name,u in TARGETS:
        pg=ctx.new_page(); pg.goto(u,wait_until="load"); pg.wait_for_timeout(1200)
        r=pg.evaluate("""() => {
          const vh=innerHeight; const txt=document.body.innerText;
          const clickables=[...document.querySelectorAll('a,button,[role=button]')].map(e=>{const r=e.getBoundingClientRect();return {t:(e.innerText||e.getAttribute('aria-label')||'').slice(0,16),w:Math.round(r.width),h:Math.round(r.height)}}).filter(x=>x.h>0&&x.w>0);
          const tiny=clickables.filter(x=>x.h<44||x.w<44);
          const fs=[...document.querySelectorAll('p,li,dd,span,div')].map(e=>parseFloat(getComputedStyle(e).fontSize)).filter(n=>n>0).sort((a,b)=>a-b);
          return {screens:+(document.documentElement.scrollHeight/vh).toFixed(1), firstScreen:txt.slice(0,200).replace(/\\n+/g,' | '),
            priceIn2Screens:/원/.test(txt.slice(0,1400)), priceMentions:(txt.match(/[0-9,]+\\s?원/g)||[]).length,
            cta:clickables.length, tiny:tiny.length, minFont:fs[0], medFont:fs[Math.floor(fs.length/2)],
            tel:!!document.querySelector('a[href^="tel:"]'), sticky:!!document.querySelector('.mbar,.bottom-bar'),
            h2s:[...document.querySelectorAll('h2')].slice(0,8).map(h=>h.innerText.replace(/\\n/g,' ').slice(0,40)),
            sections:document.querySelectorAll('section[id]').length};
        }""")
        print(name, json.dumps(r,ensure_ascii=False))
        pg.close()
    b.close()
