#!/usr/bin/env python3
"""2026-12-23 신규 포트폴리오 배포 검증: HTTP 200 · 이미지 깨짐 0 · 가로 넘침 0 · 스크린샷.

사용: python3 tests/step8_verify.py [BASE_URL] [SHOT_DIR]
  BASE_URL 기본값 http://127.0.0.1:8088 (로컬 서버를 띄워서 검사)
"""
import json
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

_LIBS = "/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARG = sys.argv[1] if len(sys.argv) > 1 else "local"
SHOTS = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "tests", "shots", "step8-local")
os.makedirs(SHOTS, exist_ok=True)


class GzipHandler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".webp": "image/webp", ".js": "text/javascript"}

    def log_message(self, *a):
        pass


if ARG == "local":
    srv = ThreadingHTTPServer(("127.0.0.1", 8088), partial(GzipHandler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:8088/"
else:
    BASE = ARG.rstrip("/") + "/"

PAGES = ["index.html", "cases.html", "leak-repair.html"]
report = {"base": BASE, "pages": {}, "ok": True}

LOAD_IMGS = """async () => {
  document.querySelectorAll('img[loading="lazy"]').forEach(i => { i.loading = 'eager'; });
  await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
  await Promise.all([...document.images].map(i => i.decode ? i.decode().catch(() => 0) : 0));
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    for w, h, tag in ((390, 844, "m"), (1440, 900, "pc")):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if tag == "m" else 1,
                                  is_mobile=(tag == "m"), has_touch=(tag == "m"), locale="ko-KR")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        for path in PAGES:
            errs.clear()
            resp = page.goto(BASE + path + ("?internal_test=1" if path == "index.html" else ""), wait_until="load")
            page.wait_for_timeout(500)
            page.add_style_tag(content='html{scroll-behavior:auto!important}')
            page.evaluate(LOAD_IMGS)
            page.wait_for_timeout(300)
            m = page.evaluate("""() => {
                const de = document.documentElement;
                const imgs = [...document.images].filter(i => i.id !== 'lbImg' && i.id !== 'pdtImg');
                return {
                    imgs: imgs.length,
                    broken: imgs.filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src')),
                    sw: de.scrollWidth, cw: de.clientWidth,
                    h: de.scrollHeight,
                    tiles: document.querySelectorAll('.ph').length,
                    cases: document.querySelectorAll('.case').length
                };
            }""")
            m.update({"status": resp.status if resp else None, "js_errors": list(errs)})
            ok = m["status"] == 200 and not m["broken"] and m["sw"] <= m["cw"] + 1 and not m["js_errors"]
            m["ok"] = ok
            report["pages"][f"{path}:{tag}"] = m
            report["ok"] = report["ok"] and ok
            print(("PASS " if ok else "FAIL ") + f"{path} [{tag}]", m)

            if path == "index.html":
                if tag == "m":
                    page.evaluate("window.scrollTo(0,0)")
                    page.wait_for_timeout(200)
                    page.screenshot(path=os.path.join(SHOTS, "index-m-fold.png"))
                    page.evaluate("document.getElementById('work').scrollIntoView(); window.scrollBy(0, 90)")
                    page.wait_for_timeout(300)
                    page.screenshot(path=os.path.join(SHOTS, "index-m-gallery-top.png"))
                    page.click('.gf-b[data-g="interior"]')
                    page.wait_for_timeout(300)
                    page.screenshot(path=os.path.join(SHOTS, "index-m-filter-interior.png"))
                    page.click('.gf-b[data-g="porcelain"]')
                    page.wait_for_timeout(300)
                    page.screenshot(path=os.path.join(SHOTS, "index-m-filter-porcelain.png"))
                    page.click('.gf-b[data-g="all"]')
                    page.wait_for_timeout(200)
                    page.evaluate("document.querySelector('.leak-card').scrollIntoView({block:'center'})")
                    page.wait_for_timeout(300)
                    page.screenshot(path=os.path.join(SHOTS, "index-m-leak-card.png"))
                else:
                    page.evaluate("window.scrollTo(0,0)")
                    page.wait_for_timeout(200)
                    page.screenshot(path=os.path.join(SHOTS, "index-pc-fold.png"))
                    page.evaluate("document.getElementById('work').scrollIntoView(); window.scrollBy(0, 80)")
                    page.wait_for_timeout(300)
                    page.screenshot(path=os.path.join(SHOTS, "index-pc-gallery-top.png"))
            elif path == "cases.html":
                if tag == "m":
                    page.evaluate("window.scrollTo(0,0)")
                    page.wait_for_timeout(200)
                    page.screenshot(path=os.path.join(SHOTS, "cases-m-fold.png"))
                else:
                    page.screenshot(path=os.path.join(SHOTS, "cases-pc-fold.png"))
                page.evaluate("document.getElementById('work-img-dy-b04-04-jpg').scrollIntoView(); window.scrollBy(0, -70)")
                page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(SHOTS, f"cases-{tag}-dy.png"))
                page.evaluate("document.getElementById('work-img-sh-b03-07-jpg').scrollIntoView(); window.scrollBy(0, -70)")
                page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(SHOTS, f"cases-{tag}-sh.png"))
            else:
                page.evaluate("window.scrollTo(0,0)")
                page.wait_for_timeout(200)
                page.screenshot(path=os.path.join(SHOTS, f"leak-{tag}-fold.png"), full_page=False)
                page.evaluate("window.scrollBy(0, 900)")
                page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(SHOTS, f"leak-{tag}-mid.png"))
        ctx.close()
    browser.close()

json.dump(report, open(os.path.join(ROOT, "tests", "step8-verify-result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nALL OK" if report["ok"] else "\nSOME FAILED")
sys.exit(0 if report["ok"] else 1)
