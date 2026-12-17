#!/usr/bin/env python3
"""모바일 성능 실측 (5회 중앙값). 1차/2차 전후 비교용.

사용: python3 tests/perf.py <label> [runs] [url_path]
  예: python3 tests/perf.py baseline 5 index.html
조건: 로컬 gzip 서버(GitHub Pages 모사) · Mobile 390x844 · Slow 3G(400kbps/400ms RTT)
      · CPU 4x 스로틀 · 캐시 비활성 · 스크롤 없음(초기 로딩만)
측정: HTML 전송(gzip) 바이트, 초기 리소스 총 전송 바이트, 요청 수, DOM 노드 수, LCP, CLS, TBT
결과: tests/perf-<label>.json (회차별 값 + 중앙값)
"""
import gzip
import io
import json
import os
import statistics
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

_LIBS = "/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")

from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL = sys.argv[1] if len(sys.argv) > 1 else "run"
RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 5
PATH = sys.argv[3] if len(sys.argv) > 3 else "index.html"

OBSERVER = """
window.__perf = {lcp: 0, cls: 0, tbt: 0, lt: 0};
try {
  new PerformanceObserver(l => { for (const e of l.getEntries()) { if (e.startTime > window.__perf.lcp) { window.__perf.lcp = e.startTime; window.__perf.lcpType = (e.element && e.element.tagName) || 'text'; } } })
    .observe({type: 'largest-contentful-paint', buffered: true});
} catch (e) {}
try {
  new PerformanceObserver(l => { for (const e of l.getEntries()) { if (!e.hadRecentInput) window.__perf.cls += e.value; } })
    .observe({type: 'layout-shift', buffered: true});
} catch (e) {}
try {
  new PerformanceObserver(l => { for (const e of l.getEntries()) { window.__perf.tbt += Math.max(0, e.duration - 50); window.__perf.lt++; } })
    .observe({type: 'longtask', buffered: true});
} catch (e) {}
"""


class GzipHandler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".webp": "image/webp"}

    def send_head(self):
        path = self.translate_path(self.path)
        ctype = self.guess_type(path)
        wants = "gzip" in (self.headers.get("Accept-Encoding") or "")
        if wants and ctype.startswith(("text/", "application/javascript", "application/json", "image/svg")):
            try:
                raw = open(path, "rb").read()
            except OSError:
                return super().send_head()
            body = gzip.compress(raw, 9)
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return io.BytesIO(body)
        return super().send_head()

    def log_message(self, *a):
        pass


# PERF_BASE 를 주면 그 주소(예: 라이브 https://…/Friend-interior/)를 그대로 잰다.
PERF_BASE = os.environ.get("PERF_BASE", "").rstrip("/")
if PERF_BASE:
    URL = f"{PERF_BASE}/{PATH}"
else:
    srv = ThreadingHTTPServer(("127.0.0.1", 8097), partial(GzipHandler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    URL = f"http://127.0.0.1:8097/{PATH}"

runs = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    for i in range(RUNS):
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR")
        page = ctx.new_page()
        page.add_init_script(OBSERVER)
        cdp = ctx.new_cdp_session(page)
        cdp.send("Network.enable")
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
        cdp.send("Network.emulateNetworkConditions", {
            "offline": False, "latency": 400,
            "downloadThroughput": int(400 * 1024 / 8), "uploadThroughput": int(400 * 1024 / 8),
            "connectionType": "cellular3g",
        })
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})

        net = {"bytes": 0, "count": 0, "html": 0}

        def on_finished(ev, net=net):
            net["bytes"] += int(ev.get("encodedDataLength") or 0)
            net["count"] += 1

        def on_response(ev, net=net):
            r = ev.get("response", {})
            if r.get("url", "").endswith("/" + PATH) or r.get("mimeType") == "text/html":
                net["html"] = max(net["html"], int(r.get("encodedDataLength") or 0))

        cdp.on("Network.loadingFinished", on_finished)
        cdp.on("Network.responseReceived", on_response)

        page.goto(URL, wait_until="load", timeout=120000)
        page.wait_for_timeout(6000)
        perf = page.evaluate("window.__perf")
        dom = page.evaluate("""() => ({
            nodes: document.getElementsByTagName('*').length,
            imgs: document.images.length,
            height: Math.round(document.documentElement.scrollHeight)
        })""")
        # HTML gzip 크기(서버 응답 헤더와 무관하게 파일 기준 계산)
        raw = open(os.path.join(ROOT, PATH), "rb").read()
        row = {
            "html_gzip_kb": round(len(gzip.compress(raw, 9)) / 1024, 1),
            "html_raw_kb": round(len(raw) / 1024, 1),
            "transfer_kb": round(net["bytes"] / 1024, 1),
            "requests": net["count"],
            "dom_nodes": dom["nodes"],
            "imgs": dom["imgs"],
            "page_height_px": dom["height"],
            "lcp_ms": round(perf["lcp"]),
            "lcp_type": perf.get("lcpType"),
            "cls": round(perf["cls"], 4),
            "tbt_ms": round(perf["tbt"]),
            "longtasks": perf["lt"],
        }
        runs.append(row)
        print(f"run {i+1}: {json.dumps(row, ensure_ascii=False)}")
        ctx.close()
    browser.close()

keys = ["html_gzip_kb", "transfer_kb", "requests", "dom_nodes", "imgs", "page_height_px", "lcp_ms", "cls", "tbt_ms", "longtasks"]
median = {k: (round(statistics.median([r[k] for r in runs]), 4) if isinstance(runs[0][k], float) else int(statistics.median([r[k] for r in runs]))) for k in keys}
out = {"label": LABEL, "url": f"/{PATH}", "runs": runs, "median": median,
       "conditions": {"viewport": "390x844", "dsf": 2, "network": "Slow 3G 400kbps/400ms RTT",
                      "cpu": "4x", "cache": "disabled", "server": "local gzip (GitHub Pages 모사)", "scroll": "없음(초기 로딩)"}}
json.dump(out, open(os.path.join(ROOT, "tests", f"perf-{LABEL}.json"), "w"), ensure_ascii=False, indent=1)
print("\n중앙값:", json.dumps(median, ensure_ascii=False))
