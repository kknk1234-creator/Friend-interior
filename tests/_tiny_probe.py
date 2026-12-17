import os,json
_LIBS="/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS): os.environ["LD_LIBRARY_PATH"]=_LIBS+":"+os.environ.get("LD_LIBRARY_PATH","")
from playwright.sync_api import sync_playwright
B="https://kknk1234-creator.github.io/Friend-interior/"
TARGETS=[("index",B),("price",B+"price.html"),("process",B+"process.html"),("cases",B+"cases.html"),("cases-6",B+"cases-6.html")]
JS=r"""() => {
  const out={};
  [...document.querySelectorAll('a,button,[role=button],summary,input,select')].forEach(e=>{
    const r=e.getBoundingClientRect();
    if(!(r.width>0&&r.height>0)) return;
    if(r.height>=44 && r.width>=44) return;
    const cls=(e.className&&typeof e.className==='string')?'.'+e.className.trim().split(/\s+/).join('.'):'';
    const key=e.tagName.toLowerCase()+cls;
    const t=(e.innerText||e.getAttribute('aria-label')||'').replace(/\s+/g,' ').slice(0,20);
    if(!out[key]) out[key]={n:0,h:[],w:[],sample:t};
    out[key].n++;
    out[key].h.push(Math.round(r.height)); out[key].w.push(Math.round(r.width));
  });
  return out;
}"""
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox"]); ctx=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=2)
    for name,u in TARGETS:
        pg=ctx.new_page(); pg.goto(u+"?internal_test=1",wait_until="load"); pg.wait_for_timeout(900)
        r=pg.evaluate(JS)
        tot=sum(v["n"] for v in r.values())
        print(f"== {name}: small targets {tot} in {len(r)} selector groups")
        for k,v in sorted(r.items(),key=lambda x:-x[1]["n"]):
            print(f"  {v['n']:3d}  {k:38s} h={min(v['h'])}~{max(v['h'])} w={min(v['w'])}~{max(v['w'])}  '{v['sample']}'")
        pg.close()
    b.close()
