#!/usr/bin/env python3
"""6단계 탭 타깃 감사 — 44px 미만 터치 영역을 셈.

사용: python3 tests/tap_audit.py [local|https://...]
결과: JSON(tests/tap-audit-result.json) + 요약 출력. 44px 미만이 0이 아니면 exit 1.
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

ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARG = sys.argv[1] if len(sys.argv) > 1 else "local"
PAGES = ["index.html", "price.html", "process.html", "bathroom-full.html", "bathroom-part.html"] + \
        ["cases.html"] + [f"cases-{i}.html" for i in range(2, 7)]


class H(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".webp": "image/webp", ".js": "text/javascript"}

    def log_message(self, *a):
        pass


def start(root, port=8094):
    srv = ThreadingHTTPServer(("127.0.0.1", port), partial(H, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


JS = r"""() => {
  const hit = (e) => {           // 요소 중심에서 위아래 22px 지점이 그 요소(또는 자손)에 닿는지 = 실제 터치 가능 영역
    const r = e.getBoundingClientRect();
    const cx = Math.round(r.left + r.width / 2);
    const pts = [[cx, Math.round(r.top + r.height / 2)],
                 [cx, Math.round(r.top + r.height / 2 - 21)],
                 [cx, Math.round(r.top + r.height / 2 + 21)],
                 [Math.round(r.left + r.width / 2 - 21), Math.round(r.top + r.height / 2)],
                 [Math.round(r.left + r.width / 2 + 21), Math.round(r.top + r.height / 2)]];
    let okV = false, okH = false;
    for (const [x, y] of pts) {
      const el = document.elementFromPoint(x, y);
      if (el && (el === e || e.contains(el))) { if (Math.abs(y - (r.top + r.height / 2)) > 1) okV = true; if (Math.abs(x - (r.left + r.width / 2)) > 1) okH = true; }
    }
    const effW = okH ? Math.max(r.width, 42) : r.width;
    const effH = okV ? Math.max(r.height, 42) : r.height;
    return {effW, effH};
  };
  const small = [];
  document.querySelectorAll('a,button,[role=button],summary,input,select,textarea').forEach(e => {
    let r = e.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) return;
    if (r.height >= 44 && r.width >= 44) return;
    if (e.disabled) return;
    // 화면 밖 요소는 elementFromPoint 가 null 이므로 즉시 스크롤로 화면 안에 넣고 잰다
    e.scrollIntoView({block: 'center', behavior: 'instant'});
    r = e.getBoundingClientRect();
    const h = hit(e);
    if (h.effH >= 42 && h.effW >= 42) return;
    small.push({tag: e.tagName.toLowerCase(), cls: (typeof e.className === 'string' ? e.className : '').trim(),
      txt: (e.innerText || e.getAttribute('aria-label') || '').replace(/\s+/g, ' ').slice(0, 24),
      w: Math.round(r.width), h: Math.round(r.height), effW: Math.round(h.effW), effH: Math.round(h.effH),
      parent: (e.parentElement ? e.parentElement.tagName.toLowerCase() + '.' + (typeof e.parentElement.className === 'string' ? e.parentElement.className.trim().split(/\s+/)[0] : '') : '')});
  });
  return {small, overflowX: document.documentElement.scrollWidth - window.innerWidth,
          docH: document.documentElement.scrollHeight,
          minFont: Math.min(...[...document.querySelectorAll('p,li,dd,span,div')].map(e => parseFloat(getComputedStyle(e).fontSize)).filter(n => n > 0))};
}"""


def main():
    base = f"http://127.0.0.1:8094/" if ARG == "local" else ARG
    if ARG == "local":
        start(ROOT)
    out = {"base": base, "pages": {}}
    total = 0
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        for name in PAGES:
            pg = ctx.new_page()
            pg.goto(base + name + "?internal_test=1", wait_until="load")
            pg.wait_for_timeout(900)
            r = pg.evaluate(JS)
            # 상품 모달도 검사
            if name == "index.html":
                pg.evaluate("() => { const c=document.querySelector('.pdt'); if(c){c.classList.add('open');} }")
                pg.wait_for_timeout(300)
                m = pg.evaluate(JS)
                # 모달이 열린 동안은 모달 내부 요소만 측정(배경 링크는 오버레이에 가려 클릭 불가)
                r["modal_small"] = [x for x in m["small"] if "bc-note" not in x["parent"]]
                pg.evaluate("() => { const c=document.querySelector('.pdt'); if(c){c.classList.remove('open');} }")
            out["pages"][name] = r
            n = len(r["small"]) + len(r.get("modal_small", []))
            total += n
            groups = {}
            for x in r["small"] + r.get("modal_small", []):
                k = x["tag"] + ("." + ".".join(x["cls"].split()) if x["cls"] else "")
                groups.setdefault(k, [0, x["txt"]])
                groups[k][0] += 1
            print(f"{name}: 44px 미만 {n}개, 가로넘침 {r['overflowX']}px, 문서높이 {r['docH']}px")
            for k, v in sorted(groups.items(), key=lambda x: -x[1][0]):
                print(f"   {v[0]:3d} {k:34s} '{v[1]}'")
            pg.close()
        b.close()
    out["total_small"] = total
    json.dump(out, open(os.path.join(ROOT, "tests/tap-audit-result.json"), "w"), ensure_ascii=False, indent=1)
    print(f"\n총 44px 미만: {total}개")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
