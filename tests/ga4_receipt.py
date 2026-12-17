#!/usr/bin/env python3
"""GA4 실수신 검증: 라이브 페이지에서 사용자 동작을 일으켜
google-analytics.com/g/collect 요청에 실린 이벤트 이름(en=)과 파라미터를 수집한다.

사용: python3 tests/ga4_receipt.py [URL]
결과: 수집된 이벤트 목록 + 개인정보(전화번호) 포함 여부 + JSON 저장 (tests/ga4-receipt-result.json)
"""
import json
import os
import re
import sys
import urllib.parse

_LIBS = "/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://kknk1234-creator.github.io/Friend-interior/"
BASE = BASE.split("?")[0] + "?internal_test=0"
collect = []


def on_request(req):
    u = req.url
    if "/g/collect" in u or "/g/collect/" in u:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
        body = req.post_data or ""
        # GA4는 여러 이벤트를 한 POST에 CRLF로 묶어 보낸다 → 조각별로 en=을 모두 추출
        parts = [body] + [seg for seg in body.split("\r\n") if seg]
        names = []
        for seg in parts:
            if "=" in seg:
                qq = urllib.parse.parse_qs(seg)
                for n in (qq.get("en") or []):
                    if n not in names:
                        names.append(n)
        if not names:
            names = [(q.get("en") or [""])[0]]
        for n in names:
            collect.append({
                "en": n,
                "tid": (q.get("tid") or [""])[0],
                "method": req.method,
                "raw_len": len(u) + len(body),
                "raw": u + "|" + body,
            })


def main():
    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844},
                            user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
                                       "(KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
        page = ctx.new_page()
        page.on("request", on_request)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.dismiss())
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(3000)

        # 1) 상품 카드(select_item)
        try:
            page.locator(".pv[data-pid]").first.click(timeout=3000)
            page.wait_for_timeout(600)
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
        except Exception as e:
            errors.append("select_item:" + repr(e))

        # 2) 시공사례 사진 크게 보기(select_case)
        try:
            page.locator("[data-full]").nth(1).click(timeout=3000)
            page.wait_for_timeout(600)
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
        except Exception as e:
            errors.append("select_case:" + repr(e))

        # 3) 간편견적 시작(begin_quote / quick_pick)
        try:
            page.locator(".pick .po").nth(1).click(timeout=3000)
            page.wait_for_timeout(500)
        except Exception as e:
            errors.append("begin_quote:" + repr(e))

        # 4) 상담 클릭 + 견적 완료(contact copy / quote_complete)
        try:
            page.locator("#pkCopy").click(timeout=3000)
            page.wait_for_timeout(600)
        except Exception as e:
            errors.append("contact_copy:" + repr(e))

        # 5) 전화 링크(contact tel)
        try:
            page.locator("a[href^='tel:']").first.click(timeout=3000)
            page.wait_for_timeout(800)
        except Exception as e:
            errors.append("contact_tel:" + repr(e))

        # 6) 주문서 열기 + 제출(quote_complete order_form)
        try:
            page.goto(BASE.split("?")[0] + "?internal_test=0#price", wait_until="load")
            page.wait_for_timeout(1500)
            page.locator("#pdtOpenForm").first.click(timeout=3000)
            page.wait_for_timeout(800)
            # 최소 입력
            for sel, val in [("#pdtName", "테스트"), ("#pdtTel", "01000000000")]:
                if page.locator(sel).count():
                    page.fill(sel, val)
            btns = page.locator("#pdtForm button[type=submit], #pdtSubmit")
            if btns.count():
                btns.first.click(timeout=3000)
            page.wait_for_timeout(1200)
        except Exception as e:
            errors.append("order_form:" + repr(e))

        page.wait_for_timeout(3500)   # GA 전송 배치 대기
        try:
            dl = page.evaluate("() => (window.dataLayer||[]).filter(x=>x&&x.event).map(x=>x.event)")
        except Exception as e:
            dl = [repr(e)]

        # ---------- 2단계: 내부 테스트 제외 · 중복 방지 ----------
        site = BASE.split("?")[0]
        # (a) ?internal_test=1 이면 전송 0건이어야 한다
        ctx2 = b.new_context(viewport={"width": 390, "height": 844})
        p2 = ctx2.new_page()
        start_int = len(collect)
        p2.on("request", on_request)
        p2.goto(site + "?internal_test=1", wait_until="load")
        p2.wait_for_timeout(4000)
        inside_hits = len(collect) - start_int
        # (b) 같은 브라우저에서 ?internal_test=0 으로 해제하면 다시 전송된다
        start_off = len(collect)
        p2.goto(site + "?internal_test=0", wait_until="load")
        p2.mouse.wheel(0, 600)          # GA 스크립트는 첫 상호작용에 로드된다
        p2.wait_for_timeout(4000)
        off_hits = len(collect) - start_off
        # (c) 같은 상품 카드를 1.2초 안에 두 번 누르면 1건만 기록
        start_dd = len(collect)
        p2.evaluate("window.fiTrack && 0")
        card = p2.locator(".pv[data-pid]").first
        card.click(timeout=3000)
        p2.wait_for_timeout(120)
        try:
            p2.keyboard.press("Escape")
            p2.wait_for_timeout(80)
            card.click(timeout=2000)
        except Exception:
            pass
        p2.wait_for_timeout(4000)
        dd_events = [c["en"] for c in collect[start_dd:]]
        ctx2.close()
        b.close()

        dedupe = {
            "internal_test_blocked": inside_hits == 0,
            "internal_hits": inside_hits,
            "resume_after_off": off_hits > 0,
            "off_hits": off_hits,
            "double_click_select_item": dd_events.count("select_item"),
            "double_click_deduped": dd_events.count("select_item") <= 1,
        }

    names = [c["en"] for c in collect if c["en"]]
    want = ["fi_page_view", "select_item", "select_case", "begin_quote", "contact", "quote_complete"]
    found = {w: names.count(w) for w in want}
    pii = [c["en"] for c in collect if re.search(r"3980|7566|010-?3980|김원일", c["raw"])]
    out = {
        "url": BASE,
        "sent_total": len(collect),
        "event_names": sorted(set(names)),
        "wanted": found,
        "all_six_received": all(v > 0 for v in found.values()),
        "pii_hits": pii,
        "tid": sorted({c["tid"] for c in collect if c["tid"]}),
        "requests": [{"en": c["en"], "method": c["method"], "len": c["raw_len"]} for c in collect],
        "datalayer": dl,
        "dedupe_and_test_flag": dedupe,
        "errors": errors,
    }
    with open("tests/ga4-receipt-result.json", "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out["all_six_received"] and not pii else 1


if __name__ == "__main__":
    sys.exit(main())
