import os,json,sys
_LIBS="/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS): os.environ["LD_LIBRARY_PATH"]=_LIBS+":"+os.environ.get("LD_LIBRARY_PATH","")
from playwright.sync_api import sync_playwright
B="https://kknk1234-creator.github.io/Friend-interior/"
JS=r"""(sel) => {
  const res=[];
  document.querySelectorAll(sel).forEach(e=>{
    const r=e.getBoundingClientRect();
    if(!(r.width>0&&r.height>0)) return;
    if(r.height>=44&&r.width>=44) return;
    res.push({tag:e.tagName.toLowerCase(),cls:(typeof e.className==='string'?e.className:''),txt:(e.innerText||e.getAttribute('aria-label')||'').trim().slice(0,30).replace(/\s+/g,' '),h:Math.round(r.height),w:Math.round(r.width),parent:(e.parentElement?e.parentElement.tagName.toLowerCase()+'.'+(typeof e.parentElement.className==='string'?e.parentElement.className.trim().split(/\s+/)[0]:''):''),href:(e.getAttribute('href')||'').slice(0,40)});
  });
  return res;
}"""
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox"]); ctx=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=2)
    for name,u in [("index",B),("cases",B+"cases.html"),("price",B+"price.html")]:
        pg=ctx.new_page(); pg.goto(u+"?internal_test=1",wait_until="load"); pg.wait_for_timeout(800)
        r=pg.evaluate(JS, sys.argv[1] if len(sys.argv)>1 else "a")
        print("==",name,len(r))
        for x in r: print(json.dumps(x,ensure_ascii=False))
        pg.close()
    b.close()
