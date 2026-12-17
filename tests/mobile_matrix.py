#!/usr/bin/env python3
"""국내 실사용 환경 매트릭스 검증 (헤드리스 에뮬레이션).

프로필: Android Chrome / iOS Safari / Samsung Internet / 카카오톡 인앱(Android) /
        네이버 앱 인앱(iOS) / 당근 인앱(Android)
검사: JS 오류, 가로 넘침, h1, tel:/sms: 링크, 견적 모달 열기, 이미지 로드, WebP 폴백(jpg 강제)

사용: python3 tests/mobile_matrix.py [BASE_URL]
결과: tests/mobile-matrix-result.json
"""
import json
import os
import sys

_LIBS = "/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")

from playwright.sync_api import sync_playwright

ROOT = (sys.argv[1] if len(sys.argv) > 1 else "https://kknk1234-creator.github.io/Friend-interior/").rstrip("/")
ROOT = ROOT.split("?")[0]
# 레이아웃 검증은 GA4에 실제 방문(해외 IP)을 남기면 안 되므로 내부 테스트 플래그를 붙인다.
BASE = ROOT + "/?internal_test=1"


def url_for(path):
    return (ROOT + "/" + path if path else ROOT + "/") + "?internal_test=1"

UA = {
    "android_chrome": ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/131.0.0.0 Mobile Safari/537.36", 390, 844, False),
    "ios_safari": ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
                   "Version/17.5 Mobile/15E148 Safari/604.1", 390, 844, True),
    "samsung_internet": ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "SamsungBrowser/25.0 Chrome/121.0.0.0 Mobile Safari/537.36", 412, 915, False),
    "kakaotalk_android": ("Mozilla/5.0 (Linux; Android 14; SM-S918N; wv) AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Version/4.0 Chrome/131.0.0.0 Mobile Safari/537.36 KAKAOTALK 10.5.5", 390, 844, False),
    "naver_inapp_ios": ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
                        "Mobile/15E148 NAVER(inapp; search; 1000; 12.5.1; 17.5)", 390, 844, True),
    "danggeun_android": ("Mozilla/5.0 (Linux; Android 14; SM-S918N; wv) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Version/4.0 Chrome/131.0.0.0 Mobile Safari/537.36;karrot", 390, 844, False),
}
PAGES = ["", "price.html", "process.html"]


def check_page(ctx, prof, path, block_webp=False):
    page = ctx.new_page()
    errs, ext = [], []
    page.on("pageerror", lambda e: errs.append(str(e)[:120]))
    page.on("console", lambda m: errs.append("console:" + m.text[:100]) if m.type == "error" else None)
    if block_webp:
        page.route("**/*.webp", lambda r: r.abort())
    out = {"profile": prof, "path": path or "index"}
    try:
        page.goto(url_for(path), wait_until="load", timeout=30000)
        page.wait_for_timeout(1200)
        info = page.evaluate("""() => {
            const de = document.documentElement;
            const imgs = [...document.images].filter(i => i.offsetWidth > 0);
            const broken = imgs.filter(i => i.complete && i.naturalWidth === 0).map(i => i.currentSrc.split('/').pop());
            const tel = document.querySelector('a[href^="tel:"]');
            const sms = document.querySelector('a[href^="sms:"]');
            return {
                overflow: de.scrollWidth - de.clientWidth,
                h1: (document.querySelector('h1')||{}).innerText || '',
                imgs: imgs.length, broken: broken.slice(0, 5),
                tel: tel ? tel.getAttribute('href') : null,
                sms: sms ? sms.getAttribute('href') : null,
                sheets: document.querySelectorAll('.sheet, .modal, dialog').length,
                webpUsed: imgs.some(i => (i.currentSrc||'').includes('.webp'))
            };
        }""")
        out.update(info)
        # 견적 모달: 상품 카드 클릭 → 모달 표시
        modal_ok = None
        try:
            card = page.locator(".pv[data-pid]").first
            if card.count():
                card.scroll_into_view_if_needed(timeout=4000)
                card.click(timeout=4000)
                page.wait_for_timeout(700)
                modal_ok = page.evaluate("""() => {
                    const d = [...document.querySelectorAll('[id*=Modal],[class*=modal],[class*=sheet]')]
                      .filter(e => e.offsetParent !== null);
                    return d.length > 0;
                }""")
                page.keyboard.press("Escape")
        except Exception as e:
            modal_ok = "err:" + str(e)[:60]
        out["modal"] = modal_ok
        # 하단 고정 상담바 클릭 가능 여부(가려짐 여부)
        out["bottomBar"] = page.evaluate("""() => {
            const b = document.querySelector('.mbar, .bottom-bar, #mbar');
            if (!b) return null;
            const r = b.getBoundingClientRect();
            const el = document.elementFromPoint(r.left + r.width/2, r.top + Math.min(r.height/2, r.height-5));
            return {visible: r.height > 0, onTop: !!(el && b.contains(el)), h: Math.round(r.height)};
        }""")
    except Exception as e:
        out["error"] = str(e)[:160]
    out["jsErrors"] = errs[:4]
    out["webpBlocked"] = block_webp
    page.close()
    return out


def main():
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        for prof, (ua, w, h, touch) in UA.items():
            ctx = b.new_context(user_agent=ua, viewport={"width": w, "height": h},
                                has_touch=touch, is_mobile=True, device_scale_factor=2)
            for path in PAGES:
                results.append(check_page(ctx, prof, path))
            ctx.close()
        # WebP 미지원 환경(구형 기기·인앱 일부) → jpg 폴백
        ctx = b.new_context(user_agent=UA["android_chrome"][0], viewport={"width": 390, "height": 844},
                            has_touch=True, is_mobile=True)
        results.append(check_page(ctx, "android_chrome_no_webp", "", block_webp=True))
        ctx.close()
        b.close()

    bad = [r for r in results if r.get("jsErrors") or r.get("overflow", 0) > 1 or r.get("broken")
           or r.get("error") or r.get("tel") is None]
    summary = {
        "base": BASE,
        "runs": len(results),
        "problems": len(bad),
        "problem_detail": [{k: r.get(k) for k in ("profile", "path", "jsErrors", "overflow", "broken", "tel", "error")} for r in bad],
        "results": results,
    }
    json.dump(summary, open("tests/mobile-matrix-result.json", "w"), ensure_ascii=False, indent=1)
    print(f"runs={len(results)} problems={len(bad)}")
    for r in results:
        print(f"  {r['profile']:22s} {(r['path'] or 'index'):12s} overflow={r.get('overflow')} imgs={r.get('imgs')} "
              f"broken={len(r.get('broken') or [])} modal={r.get('modal')} webp={r.get('webpUsed')} err={len(r.get('jsErrors') or [])}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
