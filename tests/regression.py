#!/usr/bin/env python3
"""프렌드인테리어 홈페이지 회귀 테스트 (단계별 커밋 전 실행).

사용: python3 tests/regression.py [BASE_URL]
결과: JSON + 사람이 읽는 요약을 stdout 출력. 실패가 있으면 exit code 1.
검사 항목: 견적 계산(간편 견적·제품 주문·B2B 카트), tel:, sms:, 복사, 시공사례 필터,
          상품 정찰가 일치, 모바일 레이아웃, 개인정보 표기, 외부 요청 없음.
          2026-12-27 추가: 가격 요약 통일(pdtData 최저/최고 ↔ 공개 페이지·JSON-LD·메타),
          '수전 포함 설치'·옛 가격 요약 잔존 0, 가운뎃점·금지어 0, 내부 원가/공급처/개인정보 혼입 0,
          조건 선택기 기본값(상담 후 결정·철거 여부 확인 필요), 라이트박스, 문자 내용 복사, 해시 앵커 가림.
"""
import glob
import html as _html
import json
import os
import re
import subprocess
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

# 컨테이너에 없는 시스템 라이브러리를 작업용으로 추출해 둔 경로 (chromium 실행용)
_LIBS = "/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")

from playwright.sync_api import sync_playwright

ARG = sys.argv[1] if len(sys.argv) > 1 else "local"
PHONE = "010-3980-7566"
results = []


class GzipHandler(SimpleHTTPRequestHandler):
    """GitHub Pages 와 같이 텍스트 자산을 gzip 으로 내려주는 로컬 서버."""
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".webp": "image/webp", ".js": "text/javascript"}

    def send_head(self):
        path = self.translate_path(self.path)
        ctype = self.guess_type(path)
        wants_gzip = "gzip" in (self.headers.get("Accept-Encoding") or "")
        if wants_gzip and ctype.startswith(("text/", "application/javascript", "application/json", "image/svg")):
            try:
                raw = open(path, "rb").read()
            except OSError:
                return super().send_head()
            import gzip
            body = gzip.compress(raw, 9)
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            import io
            return io.BytesIO(body)
        return super().send_head()

    def log_message(self, *a):
        pass


def start_server(root, port=8088):
    handler = partial(GzipHandler, directory=root)
    srv = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if ARG == "local":
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    start_server(ROOT)
    BASE = "http://127.0.0.1:8088/index.html"
else:
    BASE = ARG


def check(name, ok, detail=""):
    results.append({"test": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + ("  " + str(detail) if detail and not ok else ""))


# ---------- 2026-12-27 정적 검사: 가격 통일·구조화 데이터·내부정보 노출 ----------
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICE_PAGES = ["index.html", "faq.html", "bathroom-part.html", "price.html"]
STALE_PRICE = [
    "수전 포함 설치", "수전 포함", "27만", "30만원대", "19종",
    "300,000원~490,000원", "270,000원~320,000원", "95,000원~125,000원", "120,000원~270,000원",
    "25,000원~355,000원", "300,000–490,000", "270,000–320,000", "122,000–353,000",
    "VC-7200 변기 30만 원", "PB-166 세면기 27만 원",
]
SECRET_WORDS = ["우성바스젠", "매입가", "매입원가", "pricing-sources", "build_faucet_"]
LEGACY_OK = {"건식": 151, "휴판넬": 185}  # 기존 시공사례 원문에만 남은 수(신규 추가 금지)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _src(fn):
    with open(os.path.join(REPO, fn), encoding="utf-8") as f:
        return f.read()


def _site_files():
    return sorted(os.path.relpath(x, REPO) for x in glob.glob(os.path.join(REPO, "*.html")) + glob.glob(os.path.join(REPO, "*.js")))


def _visible_text(s):
    s = re.sub(r"<script\b[^>]*>.*?</script>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<style\b[^>]*>.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", _html.unescape(s))


def _price_truth():
    idx = _src("index.html")
    data = json.loads(re.search(r'<script[^>]*id="pdtData"[^>]*>(.*?)</script>', idx, re.S).group(1))
    cat = dict(re.findall(r'class="pv" data-pid="([^"]+)" data-b="[^"]+" data-c="([^"]+)"', idx))
    by = {}
    for pid, c in cat.items():
        if pid in data:
            by.setdefault(c, []).append(data[pid])
    toilet, basin, faucet = by["toilet"], by["basin"], by["faucet"]
    one_hole = [d for d in faucet if "원홀" in d["ty"]]
    shower_tub = [d for d in faucet if ("샤워" in d["ty"] or "욕조" in d["ty"]) and "원홀" not in d["ty"]]
    spray = [d for d in faucet if "스프레이" in d["nm"]]
    rng = lambda xs: "%s~%s원" % (format(min(x["v1"] for x in xs), ","), format(max(x["v1"] for x in xs), ","))
    return {
        "n": len(data),
        "toilet": rng(toilet),
        "basin": rng(basin),
        "one_hole_from": "%s원부터" % format(min(x["v1"] for x in one_hole), ","),
        "shower_tub": rng(shower_tub),
        "spray": "%s원" % format(min(x["v1"] for x in spray), ","),
        "material": "%s~%s원" % (format(min(x["v2"] for x in data.values()), ","), format(max(x["v2"] for x in data.values()), ",")),
    }


def static_checks():
    truth = _price_truth()
    if truth["n"] != 34:
        check("T17 정찰가 34종 기준가 대조", False, truth)
        return
    # T17 공개 페이지 요약 가격 = pdtData 실제 최저/최고
    need = [
        ("양변기", truth["toilet"], r"양변기[^0-9]{0,8}" + re.escape(truth["toilet"])),
        ("세면기", truth["basin"], r"세면기[^0-9]{0,8}" + re.escape(truth["basin"])),
        ("원홀 세면수전", truth["one_hole_from"], r"원홀 세면수전[^0-9]{0,8}" + re.escape(truth["one_hole_from"])),
        ("새 수전 별도", "세면기 교체 시 새 수전 별도", re.escape("세면기 교체 시 새 수전 별도")),
    ]
    bad = []
    for fn in PRICE_PAGES:
        t = _visible_text(_src(fn))
        for label, val, rx in need:
            if not re.search(rx, t):
                bad.append({"file": fn, "need": label, "value": val})
    check("T17 가격 요약 통일(pdtData 최저/최고 ↔ index·faq·bathroom-part·price)",
          not bad, {"bad": bad, "truth": truth})

    # T17a 옛 가격 요약·오표기 잔존 0 (전 HTML·JS)
    hits = {}
    for fn in _site_files():
        s = _src(fn)
        for w in STALE_PRICE:
            if w in s:
                hits.setdefault(fn, []).append(w)
    check("T17a 옛 가격 요약·'수전 포함 설치' 잔존 0 (전 HTML·JS)", not hits, hits)

    # T17b 가운뎃점·금지어 0건 유지
    middot = {fn: _src(fn).count("·") for fn in _site_files() if "·" in _src(fn)}
    forbid = ["직영", "100% 직영", "하청 없음", "한샘바스", "169현장", "169곳", "A/S 2년"]
    f_hits, over = {}, {}
    counts = {}
    for fn in _site_files():
        s = _src(fn)
        for w in forbid:
            if w in s:
                f_hits.setdefault(fn, []).append(w)
        for w in LEGACY_OK:
            counts[w] = counts.get(w, 0) + s.count(w)
    for w, lim in LEGACY_OK.items():
        if counts[w] > lim:
            over[w] = (lim, counts[w])
    check("T17b 가운뎃점 0건·금지어 0건 유지(직영·한샘바스·169현장 등)", not middot and not f_hits and not over,
          {"middot": middot, "forbid": f_hits, "legacy_over": over, "legacy": counts})

    # T18 구조화 데이터(JSON-LD)·메타 description 가격 통일
    ld_bad, meta_bad = [], []
    faq_ld = None
    for fn in [f for f in _site_files() if f.endswith(".html")]:
        s = _src(fn)
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
        for b in blocks:
            try:
                d = json.loads(b)
            except Exception as e:
                ld_bad.append({"file": fn, "json": str(e)})
                continue
            txt = json.dumps(d, ensure_ascii=False)
            for w in STALE_PRICE:
                if w in txt:
                    ld_bad.append({"file": fn, "word": w, "type": d.get("@type")})
            if fn == "faq.html" and d.get("@type") == "FAQPage":
                faq_ld = d
        metas = re.findall(r'<meta\s+(?:name="description"|property="og:description"|name="twitter:description")\s+content="([^"]*)"', s)
        for m in metas:
            for w in STALE_PRICE:
                if w in m:
                    meta_bad.append({"file": fn, "word": w})
    need_ld = [truth["toilet"], truth["basin"], truth["one_hole_from"], truth["shower_tub"], truth["spray"], truth["material"], "세면기 교체 시 새 수전 별도"]
    faq_txt = json.dumps(faq_ld, ensure_ascii=False) if faq_ld else ""
    ld_missing = [x for x in need_ld if x not in faq_txt]
    check("T18 구조화 데이터·메타 description 가격 통일(옛 숫자 0, FAQPage=pdtData)",
          not ld_bad and not meta_bad and not ld_missing,
          {"ld_bad": ld_bad[:5], "meta_bad": meta_bad[:5], "faq_missing": ld_missing})

    # T18b 내부 원가·공급처·개인정보 노출 0
    ext_hits, email_hits, phone_hits = {}, {}, {}
    scan = [fn for fn in _site_files()] + ["cases-index.json", "sitemap.xml", "robots.txt", "README.md", "ANALYTICS-GUIDE.md"]
    web_scan = set(_site_files()) | {"cases-index.json", "sitemap.xml", "robots.txt"}
    for fn in scan:
        path = os.path.join(REPO, fn)
        if not os.path.exists(path):
            continue
        s = open(path, encoding="utf-8", errors="ignore").read()
        for w in SECRET_WORDS:
            if w in s:
                ext_hits.setdefault(fn, []).append(w)
        if fn in web_scan:  # 이메일·전화번호는 공개 HTML/JS/JSON/XML 에서만 찾는다
            for e in EMAIL_RE.findall(s):
                email_hits.setdefault(fn, []).append(e)
            for ph in re.findall(r"01[016789]-\d{3,4}-\d{4}", s):
                if ph not in ("010-3980-7566", "010-0000-0000"):
                    phone_hits.setdefault(fn, []).append(ph)
    try:
        tracked = subprocess.run(["git", "-C", REPO, "ls-files"], capture_output=True, text=True).stdout.splitlines()
    except Exception:
        tracked = []
    bad_files = [t for t in tracked if re.search(r"pricing-sources|build_faucet_|\.patch$|매입|원가", t)]
    check("T18b 내부 원가·공급처·개인정보 혼입 0 (추적 파일 포함)",
          not ext_hits and not email_hits and not phone_hits and not bad_files,
          {"words": ext_hits, "emails": email_hits, "phones": phone_hits, "files": bad_files[:5]})


def main():
    static_checks()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
        # 라이브(원격) 실행 시 실제 GA4로 전송되지 않도록 collect 엔드포인트만 차단한다.
        # (gtag.js 로드 자체는 허용해야 T10a 검사가 유효하고, dataLayer 이벤트도 그대로 쌓인다)
        if ARG != "local":
            page.route("**/google-analytics.com/**/collect**", lambda route: route.abort())
            page.route("**/analytics.google.com/**/collect**", lambda route: route.abort())
        external = []
        same_origin = "/".join(BASE.split("/")[:3])
        page.on("request", lambda r: external.append(r.url) if r.url.startswith(("http://", "https://")) and not r.url.startswith(same_origin) else None)
        console_errors = []
        page.on("pageerror", lambda e: console_errors.append(str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(600)

        # ---------- T1 간편 견적 ----------
        try:
            page.select_option  # noqa
            page.click('.pick-row[data-g="sym"] .po[data-v="tileall"]')
            page.wait_for_timeout(150)
            t = page.inner_text("#pkT")
            ticket = page.inner_text("#pkTicket")
            ok = "상담 후 결정" in t and "욕실 수 : 1칸" in ticket and "지금 상태" in ticket
            check("T1 간편견적 계산·문구 생성", ok, {"추천": t, "ticket": ticket[:80]})

            page.click('.pick-row[data-g="room"] .po[data-v="2"]')
            page.wait_for_timeout(150)
            ticket2 = page.inner_text("#pkTicket")
            check("T1b 간편견적 욕실 수 반영", "2칸" in ticket2, ticket2[:80])

            page.click("#pkCopy")
            page.wait_for_timeout(250)
            label = page.inner_text("#pkCopy")
            check("T1c 상담문구 복사 버튼 동작", "복사" in label, label)
        except Exception as e:
            check("T1 간편견적 계산·문구 생성", False, repr(e))

        # ---------- T2 제품 주문 모달 ----------
        try:
            page.eval_on_selector("#pdt", "el => el.scrollIntoView()")
            page.evaluate("document.getElementById('pdt').classList.remove('open')")
            page.click('.pv[data-pid="vigo-vc1500"]')
            page.wait_for_timeout(250)
            data = page.evaluate("JSON.parse(document.getElementById('pdtData').textContent)")
            v1, v2 = data["vigo-vc1500"]["v1"], data["vigo-vc1500"]["v2"]
            name = page.inner_text("#pdtName")
            total1 = page.inner_text("#pdtTotal")
            page.click("#pdtPlus")
            page.click("#pdtPlus")
            page.wait_for_timeout(150)
            total3 = page.inner_text("#pdtTotal")
            page.click('.pdt-opt[data-opt="2"]')
            page.wait_for_timeout(150)
            total_mat = page.inner_text("#pdtTotal")
            ok = (total1.replace(",", "") == f"{v1}원" and total3.replace(",", "") == f"{v1*3}원"
                  and total_mat.replace(",", "") == f"{v2*3}원")
            check("T2 제품 견적 계산(수량·옵션)", ok, {"v1": v1, "v2": v2, "t1": total1, "t3": total3, "tm": total_mat, "name": name})

            # 필수값 검증
            page.click("#pdtOpenForm")
            page.wait_for_timeout(200)
            page.click(".pdt-submit")
            page.wait_for_timeout(150)
            err = page.is_visible("#pdtErr")
            check("T2b 주문서 필수값 검증", err, "")

            page.fill("#pdtWho", "테스트")
            page.fill("#pdtTel", "010-0000-0000")
            page.click(".pdt-submit")
            page.wait_for_timeout(250)
            done = page.is_visible("#pdtDone")
            ticket = page.inner_text("#pdtTicket")
            href = page.get_attribute("#pdtSms", "href")
            ok = done and PHONE in href and href.startswith("sms:") and "010-0000-0000" in ticket
            check("T2c 주문서 생성·문자 링크", ok, {"done": done, "href": (href or "")[:60]})
            # 개인정보가 URL/스토리지에 남지 않는지
            leak = page.evaluate("""() => ({
                search: location.search,
                hash: location.hash,
                ls: JSON.stringify(Object.entries(localStorage)),
                ss: JSON.stringify(Object.entries(sessionStorage)),
                cookies: document.cookie
            })""")
            ok = ("010-0000-0000" not in json.dumps(leak, ensure_ascii=False))
            check("T2d 개인정보 URL·스토리지 잔존 없음", ok, leak)
            page.click("#pdtClose")
            page.wait_for_timeout(150)
        except Exception as e:
            check("T2 제품 견적 계산(수량·옵션)", False, repr(e))

        # ---------- T3 B2B 자재 카트 ----------
        try:
            page.eval_on_selector("#bcList", "el => el.scrollIntoView()")
            page.click('#bcList .bc-item:nth-child(1) button[data-d="1"]')
            page.click('#bcList .bc-item:nth-child(1) button[data-d="1"]')
            page.wait_for_timeout(200)
            total = page.inner_text("#bcTotal")
            ticket = page.inner_text("#bcTicket")
            ok = total.replace(",", "").replace("원", "") == "340000" and "VAT" in ticket
            check("T3 B2B 카트 합계·견적 문구", ok, {"total": total, "ticket": ticket[:80]})
            page.fill("#bcCo", "테스트업체")
            page.fill("#bcTel", "010-1111-2222")
            page.wait_for_timeout(150)
            href = page.get_attribute("#bcSms", "href")
            check("T3b B2B 문자 링크", href and href.startswith("sms:") and "body=" in href, (href or "")[:60])
            page.click("#bcReset")
            page.wait_for_timeout(150)
            check("T3c 카트 비우기", page.inner_text("#bcTotal").replace(",", "") in ("0원",), page.inner_text("#bcTotal"))
        except Exception as e:
            check("T3 B2B 카트 합계·견적 문구", False, repr(e))

        # ---------- T4 tel: ----------
        tels = page.eval_on_selector_all('a[href^="tel:"]', "els => els.map(e => e.getAttribute('href'))")
        bad = [h for h in tels if h.replace("tel:", "").replace("-", "") != PHONE.replace("-", "")]
        check("T4 tel: 링크 전화번호 일치", len(tels) >= 5 and not bad, {"count": len(tels), "bad": bad})

        # ---------- T5 sms: (모바일 직행 링크 + 데스크톱 폴백 시트) ----------
        try:
            page.eval_on_selector("body", "el => window.scrollTo(0,0)")
            sms_links = page.eval_on_selector_all(
                ".js-sms", "els => els.map(e => ({tag: e.tagName, href: e.getAttribute('href'), txt: (e.innerText||'').trim()}))")
            from urllib.parse import unquote
            def _sms_direct(h):
                if not h or not h.startswith("sms:" + PHONE):
                    return False
                if h == "sms:" + PHONE:
                    return True
                return "?body=" in h and "프렌드인테리어" in unquote(h.split("body=", 1)[1])
            ok_direct = (len(sms_links) >= 2 and all(x["tag"] == "A" and _sms_direct(x["href"]) for x in sms_links)
                         and any(x["href"].startswith("sms:" + PHONE + "?body=") for x in sms_links)
                         and any("사진 보내고 문자 상담" in x["txt"] for x in sms_links)
                         and any(x["txt"] == "문자" for x in sms_links))
            check("T5 문자 버튼 sms: 직행 링크(히어로·하단바)", ok_direct, sms_links[:5])
            # 모바일 터치 환경에서는 클릭해도 복사 시트를 띄우지 않는다(sms: 기본 동작 유지)
            sheet_open = page.evaluate("document.getElementById('smsSheet').classList.contains('open')")
            check("T5a 모바일 문자 버튼은 안내 시트를 띄우지 않음", not sheet_open, sheet_open)
            # 데스크톱(비터치) 폴백: 클릭하면 번호·문구를 볼 수 있는 안내 시트
            dctx = browser.new_context(viewport={"width": 1280, "height": 900}, has_touch=False, locale="ko-KR")
            dpage = dctx.new_page()
            dpage.goto(BASE, wait_until="load")
            dpage.wait_for_timeout(400)
            dpage.click(".js-sms")
            dpage.wait_for_timeout(250)
            dopen = dpage.evaluate("document.getElementById('smsSheet').classList.contains('open')")
            dtxt = dpage.inner_text("#smsSheet")
            check("T5b 데스크톱 문자 안내 시트 폴백", dopen and PHONE in dtxt, dopen)
            dctx.close()
        except Exception as e:
            check("T5 문자 버튼 sms: 직행 링크(히어로·하단바)", False, repr(e))

        # ---------- T6 시공사례 (index 사진 갤러리 + 정적 목록 페이지) ----------
        try:
            root = BASE.rsplit("/", 1)[0]
            # 2026-12-23 개편: index 는 필터형 시공 사진 갤러리(.ph)와 분야별 전체 목록 링크(.wf-tab)
            tiles = page.eval_on_selector_all(".ph", "els => els.length")
            catcount = page.evaluate("""() => {
                const out = {};
                document.querySelectorAll('.gf-b').forEach(b => {
                    b.click();
                    out[b.getAttribute('data-g')] = [...document.querySelectorAll('.ph')].filter(t => !t.hidden).length;
                });
                const all = document.querySelector('.gf-b[data-g="all"]'); if (all) all.click();
                return out;
            }""")
            navs = page.eval_on_selector_all("a.wf-tab", "els => els.map(e => ({href: e.getAttribute('href'), n:(e.querySelector('.wf-s')||{}).textContent||''}))")
            nums = []
            for n in navs[1:]:
                d = "".join(ch for ch in n["n"] if ch.isdigit())
                nums.append(int(d) if d else 0)
            ok = (tiles >= 60 and sum(nums) == 153 and all(catcount.get(k, 0) > 0 for k in ("all", "interior", "porcelain", "wet", "commercial"))
                  and catcount.get("interior", 0) >= 10 and catcount.get("porcelain", 0) >= 10 and catcount.get("all") == tiles)
            check("T6 index 시공 사진 갤러리 필터 + 분야 합계 153", ok, {"tiles": tiles, "cats": catcount, "sum": sum(nums), "navs": navs})
            check("T6a 전체 153현장 보기 링크", page.eval_on_selector_all('a[href="cases.html"]', "els => els.length") >= 2, "")
            bad = []
            for n in navs[1:]:
                target, _, anchor = n["href"].partition("#")
                page.goto(root + "/" + target, wait_until="load")
                found = page.evaluate(f"!!document.getElementById('{anchor}')") if anchor else True
                cnt = page.eval_on_selector_all(".case", "els => els.length")
                if not found or cnt < 10:
                    bad.append({"href": n["href"], "anchor": found, "cases": cnt})
            check("T6b 분야 링크 → 목록 페이지·앵커 연결", not bad, bad)
            page.goto(root + "/cases.html", wait_until="load")
            p1 = page.eval_on_selector_all(".case", "els => els.length")
            nxt = page.get_attribute('.pager a.pager-nav:not(.pager-off):last-child', "href")
            page.click('.pager a.pager-nav:not(.pager-off):last-child')
            page.wait_for_timeout(300)
            p2 = page.eval_on_selector_all(".case", "els => els.length")
            check("T6c 시공사례 페이지네이션", nxt == "cases-2.html" and p1 > 0 and p2 > 0, {"nxt": nxt, "p1": p1, "p2": p2})
            page.goto(BASE, wait_until="load")
            page.wait_for_timeout(400)
        except Exception as e:
            check("T6 시공사례 분리·링크", False, repr(e))

        # ---------- T7 상품 정찰가 ----------
        try:
            data = page.evaluate("JSON.parse(document.getElementById('pdtData').textContent)")
            cards = page.eval_on_selector_all(".pv", """els => els.map(e => ({
                pid: e.dataset.pid, v: e.querySelector('.pv-v').textContent, m: e.querySelector('.pv-m').textContent}))""")
            bad = []
            for c in cards:
                d = data.get(c["pid"])
                if not d:
                    bad.append({"pid": c["pid"], "why": "no data"})
                    continue
                v = int("".join(ch for ch in c["v"] if ch.isdigit()))
                m = int("".join(ch for ch in c["m"] if ch.isdigit()))
                if v != d["v1"] or m != d["v2"]:
                    bad.append({"pid": c["pid"], "card": (v, m), "json": (d["v1"], d["v2"])})
            check("T7 정찰가 카드 = 제품 데이터", len(cards) == 34 and not bad, {"cards": len(cards), "bad": bad})
        except Exception as e:
            check("T7 정찰가 카드 = 제품 데이터", False, repr(e))

        # ---------- T8 모바일 레이아웃 ----------
        try:
            page.evaluate("window.scrollTo(0,0)")
            page.wait_for_timeout(150)
            metrics = page.evaluate("""() => ({
                sw: document.documentElement.scrollWidth,
                cw: document.documentElement.clientWidth,
                h1: !!document.querySelector('h1'),
                h1w: document.querySelector('h1').getBoundingClientRect().width,
                bar: (() => { const b = document.querySelector('.bar'); const r = b.getBoundingClientRect(); return {b: Math.round(r.bottom), h: Math.round(r.height)}; })(),
                vh: window.innerHeight
            })""")
            ok = metrics["sw"] <= metrics["cw"] + 1 and metrics["h1"] and abs(metrics["bar"]["b"] - metrics["vh"]) < 3
            check("T8 모바일 레이아웃(가로 넘침·하단바)", ok, metrics)
        except Exception as e:
            check("T8 모바일 레이아웃(가로 넘침·하단바)", False, repr(e))

        # ---------- T9 개인정보 표기 ----------
        try:
            priv = page.evaluate("!!document.getElementById('privacy')")
            txt = page.inner_text("#privacy")
            ok = priv and "서버 전송 없음" in txt and "대표자" in txt
            check("T9 개인정보 처리 안내 섹션", ok, txt[:60])
            notices = page.eval_on_selector_all("a[href='#privacy']", "els => els.length")
            check("T9b 입력 폼·푸터 안내 링크", notices >= 3, notices)
        except Exception as e:
            check("T9 개인정보 처리 안내 섹션", False, repr(e))

        # ---------- T13 전환 추적(GA4 dataLayer) ----------
        try:
            root = BASE.rsplit("/", 1)[0]
            page.goto(root + "/index.html?utm_source=naver&utm_medium=cpc", wait_until="load")
            page.wait_for_timeout(600)
            dl = page.evaluate("window.dataLayer || []")
            names = [d.get("event") for d in dl if isinstance(d, dict)]
            camp = next((d.get("campaign") for d in dl if isinstance(d, dict) and d.get("campaign")), None)
            check("T13 방문 이벤트·UTM 수집", "fi_page_view" in names and camp and camp.get("utm_source") == "naver", {"names": names, "campaign": camp})

            page.click('.pv[data-pid="hsb-wb3000"]')
            page.wait_for_timeout(300)
            names = page.evaluate("window.dataLayer.map(d => d.event).filter(Boolean)")
            check("T13a 상품 선택 이벤트", "select_item" in names, names)
            page.click("#pdtClose")
            page.wait_for_timeout(150)

            page.click('.pick-row[data-g="room"] .po[data-v="2"]')
            page.wait_for_timeout(250)
            names = page.evaluate("window.dataLayer.map(d => d.event).filter(Boolean)")
            check("T13b 견적 시작 이벤트", "begin_quote" in names, names)

            page.goto(root + "/cases.html", wait_until="load")
            page.wait_for_timeout(500)
            camp2 = page.evaluate("(window.dataLayer.find(d => d && d.campaign) || {}).campaign || null")
            check("T13c UTM 페이지 이동 후 유지", camp2 and camp2.get("utm_source") == "naver", camp2)

            page.click('.bar a[href^="tel:"]')
            page.wait_for_timeout(250)
            ev = page.evaluate("window.dataLayer.filter(d => d && d.event === 'contact')")
            check("T13d 상담 클릭(tel) 이벤트", bool(ev) and ev[-1].get("method") == "tel", ev[-1] if ev else None)

            # 개인정보가 이벤트에 담기지 않는지 (주문서 작성 후)
            page.goto(root + "/index.html", wait_until="load")
            page.wait_for_timeout(400)
            page.eval_on_selector(".pv[data-pid='vigo-vc1500']", "el => el.click()")
            page.wait_for_timeout(250)
            page.click("#pdtOpenForm"); page.wait_for_timeout(200)
            page.fill("#pdtWho", "홍길동")
            page.fill("#pdtTel", "010-9999-8888")
            page.click(".pdt-submit"); page.wait_for_timeout(400)
            payload = page.evaluate("JSON.stringify(window.dataLayer)")
            names = page.evaluate("window.dataLayer.map(d => d.event).filter(Boolean)")
            ok = "quote_complete" in names and "010-9999-8888" not in payload and "홍길동" not in payload
            check("T13e 견적 완료 이벤트 + 개인정보 미전송", ok, {"names": names[-6:], "leak": ("010-9999-8888" in payload)})

            # 내부 테스트 트래픽 제외
            page.goto(root + "/index.html?internal_test=1", wait_until="load")
            page.wait_for_timeout(500)
            n2 = page.evaluate("window.dataLayer.length")
            page.goto(root + "/index.html?internal_test=0", wait_until="load")
            page.wait_for_timeout(300)
            check("T13f 내부 테스트 트래픽 제외", n2 == 0, {"dataLayer_len": n2})
        except Exception as e:
            check("T13 전환 추적", False, repr(e))

        # ---------- T14 SEO 정적 페이지(4차) ----------
        try:
            root = BASE.rsplit("/", 1)[0]
            specs = {
                "bathroom-full.html": "부산 욕실 리모델링",
                "bathroom-part.html": "부산 욕실",
                "price.html": "정찰가",
                "process.html": "A/S",
                "faq.html": "자주 묻는 질문",
            }
            bad = []
            for f, kw in specs.items():
                page.goto(root + "/" + f, wait_until="load")
                page.wait_for_timeout(250)
                r = page.evaluate("""() => ({
                    h1: (document.querySelector('h1')||{}).innerText || '',
                    can: (document.querySelector('link[rel=canonical]')||{}).href || '',
                    title: document.title,
                    desc: (document.querySelector('meta[name=description]')||{}).content || '',
                    links: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')),
                    rows: document.querySelectorAll('.pg-table tr').length
                })""")
                if kw not in r["h1"] or not r["can"].endswith(f) or len(r["title"]) > 75 or not (60 <= len(r["desc"]) <= 200):
                    bad.append({f: r})
                if not any(x in r["links"] for x in ("index.html", "./index.html", "/")):
                    bad.append({f: "index 링크 없음", "links": r["links"][:8]})
            check("T14 신규 정적 페이지 h1·title·description·canonical·내부링크", not bad, bad)

            page.goto(root + "/price.html", wait_until="load")
            rows = page.eval_on_selector_all(".pg-table", "els => els[0].querySelectorAll('tr').length")
            check("T14a 정찰가 표 34종", rows == 35, rows)

            page.goto(root + "/index.html", wait_until="load")
            page.wait_for_timeout(300)
            svc = page.eval_on_selector_all("#services a[href]", "els => els.map(e => e.getAttribute('href'))")
            h1 = page.inner_text("h1")
            check("T14b index h1·서비스 안내 링크", "부산 인테리어" in h1 and len(svc) >= 5, {"h1": h1.replace("\n", " "), "svc": svc})

            sm = page.evaluate("fetch('sitemap.xml').then(r => r.text())")
            urls = sm.count("<loc>")
            check("T14c sitemap URL(15개: leak-repair·contract-checklist·faq 포함)", urls == 15 and "price.html" in sm and "cases-6.html" in sm and "busan-apartment.html" in sm and "leak-repair.html" in sm and "contract-checklist.html" in sm and "faq.html" in sm, urls)

            # ---------- T14d FAQPage 구조화 데이터·질문 12개·모바일 가로 넘침 0 ----------
            page.goto(root + "/faq.html", wait_until="load")
            page.wait_for_timeout(300)
            faq = page.evaluate("""() => {
                const blocks = [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => JSON.parse(s.textContent));
                const fq = blocks.find(b => b['@type'] === 'FAQPage');
                const bc = blocks.find(b => b['@type'] === 'BreadcrumbList');
                const details = [...document.querySelectorAll('details.faq-q')];
                const jsonAns = fq ? fq.mainEntity.map(q => q.acceptedAnswer.text) : [];
                const visAns = details.map(d => (d.querySelector('p') || {}).textContent || '');
                const match = jsonAns.length === visAns.length && jsonAns.every((t, i) => t.replace(/\\s+/g, ' ').trim() === visAns[i].replace(/\\s+/g, ' ').trim());
                return {fq: !!fq, qn: jsonAns.length, bc: !!bc, details: details.length, match,
                        sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth};
            }""")
            ok = (faq["fq"] and faq["qn"] == 12 and faq["bc"] and faq["details"] == 12
                  and faq["match"] and faq["sw"] <= faq["cw"] + 1)
            check("T14d FAQPage JSON-LD 12문항·본문 일치·390 가로 넘침 0", ok, faq)
            page.goto(BASE, wait_until="load")
            page.wait_for_timeout(300)
        except Exception as e:
            check("T14 SEO 정적 페이지", False, repr(e))

        # ---------- T10 외부 요청 ----------
        # GA4(측정 ID 설정됨)만 허용. 그 밖의 외부 CDN·폰트·스크립트는 계속 금지.
        GA_HOSTS = ("https://www.googletagmanager.com/", "https://www.google-analytics.com/",
                    "https://analytics.google.com/")
        other = [u for u in external if not u.startswith(GA_HOSTS)]
        check("T10 외부 도메인 요청 없음(GA4 제외)", len(other) == 0, other[:5])
        ga_tag = [u for u in external if u.startswith("https://www.googletagmanager.com/gtag/js")]
        check("T10a GA4 태그 로드", bool(ga_tag), ga_tag[:2])
        check("T11 JS 런타임 오류 없음", len(console_errors) == 0, console_errors[:3])

        # ---------- T12 이미지 반응형·치수 ----------
        try:
            stats = page.evaluate("""() => {
                const imgs = [...document.images].filter(i => i.id !== 'lbImg' && i.id !== 'pdtImg');
                return {
                    total: imgs.length,
                    noDim: imgs.filter(i => !i.getAttribute('width') || !i.getAttribute('height')).length,
                    noLazy: imgs.filter(i => !i.getAttribute('loading') && !i.getAttribute('fetchpriority')).length,
                    inPicture: imgs.filter(i => i.closest('picture')).length,
                    hero: (() => { const h = document.querySelector('.frame img'); return h ? {fp: h.getAttribute('fetchpriority'), src: (h.currentSrc||'').split('/').slice(-1)[0]} : null; })()
                };
            }""")
            ok = stats["noDim"] == 0 and stats["noLazy"] == 0 and stats["inPicture"] == stats["total"] \
                and stats["hero"] and stats["hero"]["fp"] == "high"
            check("T12 이미지 picture·치수·지연로딩·hero 우선", ok, stats)
        except Exception as e:
            check("T12 이미지 picture·치수·지연로딩·hero 우선", False, repr(e))

        # ---------- T15 사진 우선 히어로 + 접힘 위 상담 버튼 ----------
        try:
            page.goto(BASE, wait_until="load")
            page.wait_for_timeout(500)
            hero = page.evaluate("""() => {
                const f = document.querySelector('.hero-frame img');
                const cta = document.querySelector('.hero .cta-pair');
                const price = document.querySelector('.hero .price-line');
                const h1 = (document.querySelector('h1') || {}).innerText || '';
                const bar = document.querySelector('.bar').getBoundingClientRect();
                const cr = cta ? cta.getBoundingClientRect() : null;
                const pr = price ? price.getBoundingClientRect() : null;
                return {src:(f && f.currentSrc || '').split('/').pop(), h1,
                        ctaBottom: cr ? Math.round(cr.bottom) : 9999,
                        priceTop: pr ? Math.round(pr.top) : -1, barTop: Math.round(bar.top),
                        firstTile: (document.querySelector('.ph figcaption') || {}).textContent || ''};
            }""")
            ok = ("s6-1" in hero["src"] and "아파트와 욕실" in hero["h1"] and "리모델링" in hero["h1"] and hero["priceTop"] > 0
                  and hero["ctaBottom"] <= hero["barTop"] and "대연동" in hero["firstTile"])
            check("T15 사진 우선 히어로·접힘 위 전화/문자/정찰가", ok, hero)
        except Exception as e:
            check("T15 사진 우선 히어로·접힘 위 전화/문자/정찰가", False, repr(e))

        # ---------- T16 누수·배관 복구 분리 및 신규 사진 검증 ----------
        try:
            root = BASE.rsplit("/", 1)[0]
            page.goto(BASE, wait_until="load")
            page.wait_for_timeout(500)
            sep = page.evaluate("""() => {
                const tiles = [...document.querySelectorAll('.ph')];
                return {
                    tiles: tiles.length,
                    leakInGallery: tiles.filter(t => (t.getAttribute('data-full')||'').includes('lk-')).length,
                    leakInCats: tiles.filter(t => (t.getAttribute('data-cat')||'').includes('leak')).length,
                    dyFirst: (tiles[0] && tiles[0].getAttribute('data-full')) || '',
                    dyFirstCap: (tiles[0] && tiles[0].querySelector('figcaption').textContent) || '',
                    shShown: (() => { document.querySelector('.gf-b[data-g="porcelain"]').click();
                        const n = tiles.filter(t => !t.hidden && (t.getAttribute('data-full')||'').includes('sh-b03')).length;
                        document.querySelector('.gf-b[data-g="all"]').click(); return n; })(),
                    excluded: tiles.filter(t => /dy-b04-11|dy-b04-14|dy-b05-03|dy-b05-05|dy-b05-15|b02-05|b05-06|b05-12/.test(t.getAttribute('data-full')||'')).length
                };
            }""")
            ok = (sep["tiles"] == 110 and sep["leakInGallery"] == 0 and sep["leakInCats"] == 0
                  and sep["dyFirst"].endswith("dy-b04-04.jpg") and "대연동" in sep["dyFirstCap"]
                  and sep["shShown"] == 9 and sep["excluded"] == 0)
            check("T16 index 갤러리 대연동·사하구 배치, 누수 분리, 제외 사진 0", ok, sep)

            r = page.goto(root + "/leak-repair.html", wait_until="load")
            page.wait_for_timeout(500)
            page.evaluate("""async () => {
                document.querySelectorAll('img[loading="lazy"]').forEach(i => { i.loading = 'eager'; });
                await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
                await Promise.all([...document.images].map(i => i.decode ? i.decode().catch(() => 0) : 0));
            }""")
            lk = page.evaluate("""() => ({
                imgs: [...document.images].length,
                broken: [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src')),
                h1: (document.querySelector('h1')||{}).innerText || '',
                sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
            })""")
            ok = r is not None and r.status == 200 and lk["imgs"] == 12 and not lk["broken"] \
                and "재송동" in lk["h1"] and "누수" in lk["h1"] and lk["sw"] <= lk["cw"] + 1
            check("T16a leak-repair.html 200·사진 12장·가로 넘침 0", ok, lk)
        except Exception as e:
            check("T16 index 갤러리 대연동·사하구 배치, 누수 분리, 제외 사진 0", False, repr(e))

        # ---------- T17c 조건 선택기: 상담 후 결정·철거 여부 확인 필요 + 고급형 기본 선택 없음 ----------
        try:
            page.goto(BASE, wait_until="load")
            page.wait_for_timeout(500)
            pick = page.evaluate("""() => {
                const rows = {};
                document.querySelectorAll('#pick .pick-row').forEach(r => {
                    const g = r.getAttribute('data-g');
                    const on = r.querySelector('.po.on');
                    rows[g] = {on: on ? on.getAttribute('data-v') : null,
                               labels: [...r.querySelectorAll('.po')].map(b => b.textContent.trim())};
                });
                return {rows, t: document.getElementById('pkT').textContent, d: document.getElementById('pkD').textContent,
                        ticket: document.getElementById('pkTicket').textContent, sms: document.getElementById('pkSms').getAttribute('href'),
                        say: document.getElementById('pkSay').textContent};
            }""")
            tr, dr = pick["rows"]["type"], pick["rows"]["demo"]
            ok = (tr["on"] == "undecided" and "상담 후 결정" in tr["labels"]
                  and dr["on"] == "check" and "철거 여부 확인 필요" in dr["labels"]
                  and pick["t"].strip() == "상담 후 결정" and "철거 여부 확인 필요" in pick["ticket"]
                  and "실측 후 확정" in pick["d"] and "포세린" not in pick["t"])
            check("T17c 조건 선택기 기본값: 상담 후 결정·철거 여부 확인 필요(고급형 강제 없음)", ok,
                  {"type": tr, "demo": dr, "t": pick["t"], "ticket": pick["ticket"][:160]})
            # 직접 고르고 되돌리기
            page.click('.pick-row[data-g="type"] .po[data-v="por"]')
            page.wait_for_timeout(150)
            t_por = page.inner_text("#pkT")
            page.click('.pick-row[data-g="type"] .po[data-v="undecided"]')
            page.wait_for_timeout(150)
            t_un = page.inner_text("#pkT")
            page.click('.pick-row[data-g="demo"] .po[data-v="off"]')
            page.wait_for_timeout(150)
            tk_off = page.inner_text("#pkTicket")
            page.click('.pick-row[data-g="demo"] .po[data-v="check"]')
            page.wait_for_timeout(150)
            tk_chk = page.inner_text("#pkTicket")
            d_chk = page.inner_text("#pkD")
            ok = ("포세린" in t_por and t_un.strip() == "상담 후 결정" and "철거 필요" in tk_off
                  and "철거 여부 확인 필요" in tk_chk and "실측 후 확정" in d_chk)
            check("T17d 조건 선택기: 고급형 수동 선택·상담 후 결정 되돌림·철거 확인 필요 안내", ok,
                  {"t_por": t_por, "t_un": t_un, "tk_off": tk_off[:120], "d_chk": d_chk[:80]})
            from urllib.parse import unquote as _unq
            body = _unq(pick["sms"].split("body=", 1)[1]) if "body=" in pick["sms"] else ""
            ok = all(x in body for x in ("지역(동네)", "희망 시기", "전체 사진", "근접 사진"))
            check("T17e 견적 문자 자동입력: 지역(동네)·희망 시기·전체/근접 사진", ok, body[:160])
            page.click('.pick-row[data-g="sym"] .po[data-v="none"]')
            page.wait_for_timeout(150)
            check("T17f '잘 모르겠어요' 선택 시 고급형 대신 상담 후 결정", page.inner_text("#pkT").strip() == "상담 후 결정",
                  page.inner_text("#pkT"))
        except Exception as e:
            check("T17c 조건 선택기 기본값", False, repr(e))

        # ---------- T18 사진 라이트박스(확대·다음·닫기) ----------
        try:
            page.goto(BASE, wait_until="load")
            page.wait_for_timeout(500)
            page.click(".ph")
            page.wait_for_timeout(350)
            lb1 = page.evaluate("""() => ({open: document.getElementById('lb').classList.contains('open'),
                src: document.getElementById('lbImg').getAttribute('src') || '',
                count: document.getElementById('lbCount').textContent})""")
            page.click("#lbNext")
            page.wait_for_timeout(250)
            lb2 = page.evaluate("() => document.getElementById('lbCount').textContent")
            page.click("#lbX")
            page.wait_for_timeout(250)
            lb3 = page.evaluate("() => document.getElementById('lb').classList.contains('open')")
            ok = lb1["open"] and lb1["src"] and " / " in lb1["count"] and lb2 != lb1["count"] and not lb3
            check("T18 사진 라이트박스 확대·다음·닫기(390x844)", ok, {"lb1": lb1, "lb2": lb2, "closed": not lb3})
        except Exception as e:
            check("T18 사진 라이트박스 확대·다음·닫기(390x844)", False, repr(e))

        # ---------- T19 문자 상담: 자동입력·복사 버튼·tel/sms 유효성(주요 페이지) ----------
        try:
            from urllib.parse import unquote as _unq2
            root = BASE.rsplit("/", 1)[0]
            bad = []
            for fn in ["index.html", "faq.html", "bathroom-part.html", "price.html", "cases.html"]:
                page.goto(root + "/" + fn, wait_until="load")
                page.wait_for_timeout(350)
                r = page.evaluate("""() => {
                    const telBad = [...document.querySelectorAll('a[href^="tel:"]')].map(a => a.getAttribute('href'))
                        .filter(h => h.replace('tel:', '').replace(/-/g, '') !== '01039807566');
                    const sms = [...document.querySelectorAll('.js-sms')].map(a => a.getAttribute('href') || '');
                    const smsBad = sms.filter(h => !h.startsWith('sms:010-3980-7566'));
                    const bodies = sms.map(h => decodeURIComponent((h.split('body=')[1] || '')));
                    const bodyBad = bodies.map((b, i) => (!b.includes('지역(동네)') || !b.includes('희망 시기') || !b.includes('근접 사진') || !b.includes('전체')) ? (i + ':' + b.slice(0, 60)) : '').filter(Boolean);
                    return {telBad, smsN: sms.length, smsBad, bodyBad,
                            cp: document.querySelectorAll('[data-sms-copy]').length};
                }""")
                if r["telBad"] or r["smsBad"] or r["bodyBad"] or r["smsN"] < 1 or r["cp"] < 1:
                    bad.append({"file": fn, **r})
            check("T19 tel:·sms: 유효 + 문자 본문(지역(동네)·희망 시기·전체/근접 사진) + 문자 내용 복사 버튼", not bad, bad[:3])
            # 복사 버튼 동작 (faq.html)
            page.goto(root + "/faq.html", wait_until="load")
            page.wait_for_timeout(400)
            btn = page.locator("[data-sms-copy]").first
            btn.click()
            page.wait_for_timeout(350)
            txt = btn.inner_text()
            check("T19a '문자 내용 복사' 버튼 동작(클립보드 또는 폴백)", "복사됨" in txt or "길게" in txt, txt)
            # 데스크톱 안내 시트에도 복사 버튼 자동 생성
            dctx2 = browser.new_context(viewport={"width": 1280, "height": 900}, has_touch=False, locale="ko-KR")
            dp2 = dctx2.new_page()
            dp2.goto(root + "/cases.html", wait_until="load")
            dp2.wait_for_timeout(400)
            dp2.click(".js-sms")
            dp2.wait_for_timeout(300)
            sheet_cp = dp2.evaluate("""() => { const s = document.getElementById('smsSheet');
                const b = s.querySelector('[data-sms-copy]');
                return {open: s.classList.contains('open'), btn: b ? b.textContent.trim() : ''}; }""")
            dctx2.close()
            check("T19b 문자 안내 시트(smsSheet)에 복사 버튼 생성", sheet_cp["open"] and sheet_cp["btn"] == "문자 내용 복사", sheet_cp)
        except Exception as e:
            check("T19 문자 상담 자동입력·복사", False, repr(e))

        # ---------- T20 해시 앵커 이동 시 고정 상단바·필터바에 가리지 않음 ----------
        try:
            root = BASE.rsplit("/", 1)[0]
            page.goto(root + "/cases.html", wait_until="load")
            page.wait_for_timeout(400)
            cid = page.evaluate("() => (document.querySelector('article.case[id]') || {}).id || ''")
            anchor_bad = []
            for fn, a in [("index.html", "work"), ("index.html", "price"), ("cases.html", cid)]:
                if not a:
                    anchor_bad.append({"file": fn, "anchor": a})
                    continue
                page.goto(root + "/" + fn + "#" + a, wait_until="load")
                r = None
                # 부드러운 스크롤이 끝날 때까지 최대 6초 기다린다(원격은 로드가 느려 중간값이 잡힌다)
                for _ in range(12):
                    page.wait_for_timeout(500)
                    r = page.evaluate("""(a) => {
                        const el = document.getElementById(a); if (!el) return null;
                        const top = el.getBoundingClientRect().top;
                        const bars = [...document.querySelectorAll('.topbar,.wf,.pf')].filter(e => {
                            const s = getComputedStyle(e); const b = e.getBoundingClientRect();
                            return (s.position === 'sticky' || s.position === 'fixed') && b.height > 0 && b.bottom > 0 && b.top < 300;
                        }).map(e => Math.round(e.getBoundingClientRect().bottom));
                        return {top: Math.round(top), cover: bars.length ? Math.max(...bars) : 0};
                    }""", a)
                    if r and r["top"] >= r["cover"] + 4:
                        break
                if not r or r["top"] < r["cover"] + 4:
                    anchor_bad.append({"file": fn, "anchor": a, **(r or {})})
            check("T20 해시 앵커(#work·#price·현장 #work-img) 상단 가림 없음", not anchor_bad, anchor_bad)
        except Exception as e:
            check("T20 해시 앵커 상단 가림 없음", False, repr(e))

        browser.close()

    passed = sum(1 for r in results if r["ok"])
    print(f"\n요약: {passed}/{len(results)} 통과")
    json.dump({"base": BASE, "passed": passed, "total": len(results), "results": results},
              open("tests/regression-result.json", "w"), ensure_ascii=False, indent=1)
    sys.exit(0 if passed == len(results) else 1)


main()
