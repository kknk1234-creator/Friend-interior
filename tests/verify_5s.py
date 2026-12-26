#!/usr/bin/env python3
"""5초 진입 개편 검증 (2026-12-25). 로컬 서버에서 Playwright headless Chrome 390×844.

2026-12-25 '01 Editorial Gallery' 디자인 전면 전환 반영 메모:
  · index 첫 화면의 2×2 사진 메뉴가 01~04 번호 인덱스 목록으로 바뀌어
    B3(사진 4장 로드)을 목록 구성 검사(번호 01~04·라벨·화살표·행 높이 36)로 현실화했다.
    기능 기준(첫 화면에서 메뉴·CTA가 하단바 위에 모두 보임, 탭 시 해당 페이지 이동,
    데스크톱 4열, 가로 넘침 0, 콘솔 오류 0)은 그대로 유지한다.
"""
import json
import os
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

_LIBS = "/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ":" + os.environ.get("LD_LIBRARY_PATH", "")

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tests", "shots", "step9-5s")
os.makedirs(OUT, exist_ok=True)
BASE_URL = ""

BIG = ["index.html", "cases.html", "cases-2.html", "cases-3.html", "cases-4.html", "cases-5.html",
       "cases-6.html", "bathroom-full.html", "bathroom-part.html", "price.html", "process.html", "faq.html"]
SMALL = ["contract-checklist.html", "busan-apartment.html", "leak-repair.html"]
ALL = BIG + SMALL
results = []


def check(name, ok, detail=""):
    results.append({"test": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + str(detail)[:400]))


class H(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 8089), partial(H, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def static_checks():
    # 1) 파일 존재·JSON
    idx = json.load(open(os.path.join(ROOT, "cases-index.json"), encoding="utf-8"))
    check("S1 cases-index.json 153현장·샤워34·욕조19",
          idx["total"] == 153 and sum(1 for x in idx["items"] if x["wt"] == "shower") == 34
          and sum(1 for x in idx["items"] if x["wt"] == "tub") == 19
          and sum(1 for x in idx["items"] if x["wt"] == "") == 100, idx["total"])

    # 2) 숨고 흔적 0
    hits = []
    for fn in BIG + SMALL + ["fi5s.js", "cases-index.json", "app.js", "analytics.js", "sitemap.xml", "robots.txt"]:
        s = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        if "soomgo" in s or "숨고" in s:
            hits.append(fn)
    check("S2 숨고 링크·언급 0 (전 페이지·스크립트·인덱스)", not hits, hits)

    # 3) 금지어 신규 혼입 0 (백업 대비 증가 없음)
    bk = "/workspace/work/backups/friend-interior-pre-5s-20261225"
    words = ["건일디자인", "DY디자인", "010-8217-8038", "269-15-00694", "고뫄스", "100% 직영", "하청 없음", "보증", "전국 1위", "한샘바스", "휴판넬", "건식"]
    worse = {}
    for fn in ALL + ["fi5s.js"]:
        cur = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        old_path = os.path.join(bk, fn)
        old = open(old_path, encoding="utf-8").read() if os.path.exists(old_path) else ""
        for w in words:
            c, o = cur.count(w), old.count(w)
            if c > o:
                worse.setdefault(fn, {})[w] = (o, c)
    # 새 파일 fi5s.js 에는 금지어 자체가 0건이어야 한다
    js = open(os.path.join(ROOT, "fi5s.js"), encoding="utf-8").read()
    js_hits = {w: js.count(w) for w in words if js.count(w)}
    # cases-index.json 은 기존 사례 원문을 그대로 옮긴 검색 색인이므로,
    # 새로 쓴 문구(제목·설명이 아닌 원문 복사분) 외의 금지어가 없는지만 본다.
    idx_text = open(os.path.join(ROOT, "cases-index.json"), encoding="utf-8").read()
    idx_new_bad = [w for w in ["건일디자인", "DY디자인", "010-8217-8038", "269-15-00694", "고뫄스", "100% 직영", "하청 없음", "전국 1위", "숨고", "soomgo"] if w in idx_text]
    check("S3 금지어 신규 혼입 0 (기존 페이지 대비 증가 없음, fi5s.js 0건)", not worse and not js_hits and not idx_new_bad,
          {"worse": worse, "js": js_hits, "idx_new_bad": idx_new_bad})

    # 4) title·description·canonical·JSON-LD 블록 수 보존
    # 2026-12-26 '직영' 79건 정리에서 bathroom-full.html description을 자연어로 바꾼 1건을
    # 허용했고, 같은 날 가운뎃점(·) 일괄 정리에서 title/description 구분자가 바뀐 페이지는
    # 아래 허용치와 정확히 같을 때만 통과시킨다. canonical과 JSON-LD 블록 수는 그대로다.
    title_updates = {
        "index.html": "부산 인테리어, 600각 포세린 욕실 리모델링 | 프렌드인테리어",
        "cases-2.html": "부산 욕실 리모델링 시공 사례, 조적 욕조와 부분 교체 | 프렌드인테리어",
        "cases-5.html": "부산 건식 욕실 리모델링, 욕조 철거와 한샘 바스 | 프렌드인테리어",
        "bathroom-full.html": "부산 욕실, 화장실 리모델링 | 철거, 방수, 타일 시공 | 프렌드인테리어",
        "bathroom-part.html": "부산 욕실 부분 교체 | 양변기, 세면기, 수전 교체 가격 | 프렌드인테리어",
        "price.html": "부산 도기, 수전 정찰가 34종 | 양변기, 세면기 교체 가격 | 프렌드인테리어",
        "process.html": "부산 욕실 시공 절차와 A/S 기준 | 5단계 공정, 방수 6단계 | 프렌드인테리어",
        "busan-apartment.html": "부산 아파트 인테리어 견적, 시공 사례 | 프렌드인테리어",
        "leak-repair.html": "재송동 남성선파크 1동 누수작업, 배관 교체와 부분 복구 | 프렌드인테리어",
    }
    desc_updates = {
        "bathroom-full.html": "부산 화장실 리모델링 및 욕실 전체 교체. 철거와 폐기물 처리, 2겹 방수, 타일, 도기, 수전까지 대표가 직접 맡습니다. 표준 습식과 대형 타일, 600×1200 포세린 사양과 기간, 계약 전에 확인할 것과 A/S 기준도 정리했습니다. 실측과 출장비는 없습니다.",
        "index.html": "부산 인테리어, 욕실 리모델링. 욕실, 화장실 리모델링, 600각 포세린, 습식 타일 및 아파트 부분 인테리어 상담. 아파트 전체 올수리 시공사례와 등록 필요 공사 안내. 도기, 수전 정찰가 34종 공개, 실측, 출장비 0원, 견적서에 적힌 금액 그대로. 시공 하자는 방수 3년, 그 외 시공 2년, 제품 본체는 제조사 A/S. 010-3980-7566",
        "cases.html": "프렌드인테리어의 해운대 좌동 42평 아파트 인테리어와 부산 습식 욕실 시공 사진을 28개 현장별로 모았습니다. 부산 욕실, 연그레이 스톤 타일과 다크그레이 상부장 (타원거울, 타일 매립 사각 유가), 부산 욕실, 연베이지 타일과 진그레이 바닥 (투명 유리 샤워 파티션, 2일 공사) 등 현장별 마감과 작업 내용을 확인하세요.",
        "cases-2.html": "프렌드인테리어의 부산 욕실 리모델링 시공 사례, 조적 욕조와 부분 교체 사진을 26개 현장별로 모았습니다. 부산 욕실, 디딤 계단 조적 욕조와 베이지 600각 타일 (선반형 레인샤워), 부산 욕실, 그레이 타일과 간접조명 젠다이 등 현장별 마감과 작업 내용을 확인하세요.",
        "cases-3.html": "프렌드인테리어의 부산 아파트 욕실과 베란다 타일 시공 사례 사진을 26개 현장별로 모았습니다. 부산 아파트, 화이트 타일과 그린 욕조 에이프런 (우드 상부장), 부산 아파트, 민트 욕조 철거 후 투톤 그레이 샤워형 (창호 교체) 등 현장별 마감과 작업 내용을 확인하세요.",
        "cases-4.html": "프렌드인테리어의 해운대 반여동 베란다 타일과 부산 건식 욕실 시공 사진을 26개 현장별로 모았습니다. 부산 베란다, 바닥 미장 후 다크그레이 직사각 타일, 부산 해운대구 반여4동, 베란다, 다용도실 화단 철거와 타일 등 현장별 마감과 작업 내용을 확인하세요.",
        "cases-5.html": "프렌드인테리어의 부산 건식 욕실 리모델링, 욕조 철거와 한샘 바스 시공 사진을 26개 현장별로 모았습니다. 부산 아파트, 욕조 브레이커 철거 + 비앙코 마블, 부산 아파트, 매립장 단열 보강 + 트래버틴 등 현장별 마감과 작업 내용을 확인하세요.",
        "cases-6.html": "프렌드인테리어의 동래구 건식 욕실과 범천동 상가 인테리어 시공 사진을 19개 현장별로 모았습니다. 사상구 구축빌라, 건식 1일 완공, 금정구 아파트, 건식 1일 완공 등 현장별 마감과 작업 내용을 확인하세요.",
        "bathroom-part.html": "부산 욕실 부분 교체. 양변기, 세면기, 수전 교체는 1~3시간, 철거, 수거, 폐기, 부속, 실리콘 마감 포함 정찰가 공개. 타일 부분 보수, 샤워부스 교체 범위와 부분으로 안 되는 경우 안내.",
        "price.html": "부산 욕실 도기, 수전 정찰가 34종 공개. 양변기 300,000~517,000원, 세면기 250,000~330,000원, 원홀 세면수전 122,000원부터. 세면기 교체 시 새 수전 별도. 철거, 수거, 폐기, 부속, 실리콘 마감 포함. 자재만 구매 시 매장 직접 수령 기준, 배송은 별도 유료(별도 견적). 부가세 포함 금액.",
        "process.html": "부산 욕실 리모델링 진행 절차 5단계와 방수 6단계, A/S 기준 공개. 방수 3년, 그 외 시공 2년, 제품은 제조사 A/S, 접수 후 24시간 연락, 2~3일 방문, 제외 항목까지 정리.",
        "faq.html": "부산 욕실 리모델링 비용 기준, 600각 포세린 시공 순서, 방수 3년, 그 외 시공 2년 A/S, 도기, 수전 단품 교체 가격, 계약 전 체크리스트, 건설업 등록 필요 공사 안내까지 자주 묻는 질문 12가지를 정리했습니다.",
        "contract-checklist.html": "철거, 방수, 자재, 추가금, 부가세, 공사기간, 하자보수까지 계약 현장에서 직접 확인하는 무료 체크리스트. 회원가입 없이 저장, 인쇄하세요.",
        "leak-repair.html": "부산 해운대구 재송동 남성선파크 1동 바닥 누수작업 사진입니다. 열화상 카메라로 배관 라인을 찾아 욕실, 복도, 방 바닥을 최소 폭으로 절개하고 PB관을 다시 매립한 뒤 타일 부분 복구까지 마쳤습니다.",
    }
    changed = {}
    for fn in ALL:
        cur = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        old = open(os.path.join(bk, fn), encoding="utf-8").read()
        def grab(s):
            t = re.search(r"<title>(.*?)</title>", s, re.S)
            d = re.search(r'<meta name="description" content="([^"]*)"', s)
            c = re.search(r'<link rel="canonical" href="([^"]*)"', s)
            return (t.group(1) if t else "", d.group(1) if d else "", c.group(1) if c else "")
        gc, go = grab(cur), grab(old)
        title_ok = gc[0] == go[0] or (fn in title_updates and gc[0] == title_updates[fn])
        desc_ok = gc[1] == go[1] or (fn in desc_updates and gc[1] == desc_updates[fn])
        if gc != go and not (title_ok and gc[2] == go[2] and desc_ok):
            changed[fn] = "meta"
        n_old = len(re.findall(r'<script type="application/ld\+json">', old))
        n_cur = len(re.findall(r'<script type="application/ld\+json">', cur))
        if n_old != n_cur:
            changed[fn] = f"ld+json {n_old}->{n_cur}"
        # JSON-LD 파싱
        for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', cur, re.S):
            try:
                json.loads(b)
            except Exception as e:
                changed[fn] = f"json err {e}"
    check("S4 title·description·canonical·JSON-LD 블록 보존", not changed, changed)

    # 5) sitemap 15개·robots 동일
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    smold = open(os.path.join(bk, "sitemap.xml"), encoding="utf-8").read()
    check("S5 sitemap 15 URL 그대로", sm.count("<loc>") == 15 and sm == smold, sm.count("<loc>"))

    # 6) 12페이지 퀵 탭·fi5s·스타일 1개씩 / 3페이지 탭
    bad = []
    for fn in BIG:
        s = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        if s.count('class="qnav"') != 1 or s.count("fi5s.js") != 1 or s.count('id="fi5s-style"') != 1:
            bad.append(fn)
    for fn in SMALL:
        s = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        if s.count('class="fi-tabs"') != 1:
            bad.append(fn)
    check("S6 전 15페이지 공통 상단 퀵 탭 삽입", not bad, bad)

    # 7) cases-page data-wt
    n_wt = 0
    for fn in ["cases.html", "cases-2.html", "cases-3.html"]:
        s = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        n_wt += len(re.findall(r'data-wt="(?:shower|tub)"', s))
    check("S7 cases data-wt 53건(샤워34+욕조19)", n_wt == 53, n_wt)

    # 8) index FAQPage 5문항 = 화면 5문항
    s = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    d = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)]
    fq = next(x for x in d if x.get("@type") == "FAQPage")
    names = [q["name"] for q in fq["mainEntity"]]
    sums = re.findall(r'<details class="faq-q">\s*<summary>(.*?)</summary>', s)
    ok = len(names) == 5 and len(sums) == 5 and all(n == x for n, x in zip(names, sums))
    check("S8 index FAQ 목록 5개 = FAQPage JSON-LD 5문항", ok, {"ld": names, "ui": sums})


def run_browser():
    srv = start_server()
    base = "http://127.0.0.1:8089/"
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="ko-KR")
        pg = ctx.new_page()

        # ---------- 전 페이지 공통 ----------
        for fn in ALL:
            errs = []
            pg2 = ctx.new_page()
            pg2.on("pageerror", lambda e: errs.append(str(e)))
            pg2.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            resp = pg2.goto(base + fn, wait_until="load")
            pg2.wait_for_timeout(500)
            r = pg2.evaluate("""() => {
                const nav = document.querySelector('.qnav, .fi-tabs');
                const navLinks = nav ? [...nav.querySelectorAll('a')].map(a => a.getAttribute('href')) : [];
                const on = nav ? (nav.querySelector('a.on') || {}).textContent || '' : '';
                const tel = document.querySelectorAll('a[href^="tel:010-3980-7566"]').length;
                const sms = document.querySelectorAll('a[href^="sms:010-3980-7566"]').length;
                return {nav: !!nav, navLinks, on, tel, sms, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                        status: 0};
            }""")
            ok = (resp.status == 200 and r["nav"] and len(r["navLinks"]) == 6 and r["tel"] >= 1 and r["sms"] >= 1
                  and r["sw"] <= r["cw"] + 1 and not errs)
            check(f"B1 {fn} 200·퀵탭 6개·전화/문자 링크·가로 넘침 0·콘솔 오류 0", ok, {**r, "errs": errs[:2]})
            pg2.close()

        # ---------- index ----------
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "index.html", wait_until="load")
        pg.wait_for_timeout(700)
        pg.screenshot(path=os.path.join(OUT, "v-index-1-first.png"))
        r = pg.evaluate("""() => {
            const rct = s => { const el = document.querySelector(s); if (!el) return null; const b = el.getBoundingClientRect(); return {top: Math.round(b.top + scrollY), bottom: Math.round(b.bottom + scrollY)}; };
            const qm = [...document.querySelectorAll('#quickmenu .qm')].map(a => ({href: a.getAttribute('href'), t: a.querySelector('.qm-b b').textContent}));
            const bar = rct('.bar'); const qmg = rct('.qm-grid'); const cta = rct('.hero .cta-pair');
            const hdr = rct('.topbar');
            const h1 = (document.querySelector('h1') || {}).innerText || '';
            const fl = [...document.querySelectorAll('#notice .nlist li')].map(li => li.innerText.replace(/\\s+/g, ' ').trim());
            return {qm, bar, qmg, cta, hdr, h1, notice: fl, faqN: document.querySelectorAll('#faq details.faq-q').length,
                    more: !!(document.querySelector('#faq a.faq-more[href="faq.html"]')),
                    proof: (document.querySelector('.hero-proof') || {}).textContent || ''};
        }""")
        ok = (len(r["qm"]) == 4 and [x["href"] for x in r["qm"]] == ["bathroom-full.html", "bathroom-part.html", "cases.html", "price.html"]
              and r["qmg"]["bottom"] <= r["bar"]["top"] and r["cta"]["bottom"] <= r["bar"]["top"]
              and "아파트와 욕실" in r["h1"] and "리모델링" in r["h1"] and r["hdr"]["bottom"] == 98)
        check("B2 index 첫 화면(390×844): 01~04 인덱스 메뉴·CTA가 하단바 위에 모두 보임", ok, r)

        # 2026-12-25 '01 Editorial Gallery' 디자인 전환으로 첫 화면 2×2 사진 메뉴가
        # 번호(01~04) 매긴 얇은 구분선 목록으로 바뀌었다. 사진 깨짐 검사 대신
        # 목록 구성(번호 4개·라벨 4개·화살표 4개·순서 01~04)을 검사한다.
        pg.evaluate("document.querySelector('#quickmenu').scrollIntoView()")
        pg.wait_for_timeout(400)
        rows = pg.evaluate("""() => [...document.querySelectorAll('#quickmenu .qm')].map(a => ({
            no: (a.querySelector('.no') || {}).textContent || '',
            t: (a.querySelector('.qm-b b') || {}).textContent || '',
            arr: !!a.querySelector('svg.arr'),
            h: Math.round(a.getBoundingClientRect().height)
        }))""")
        check("B3 01~04 인덱스 목록 4행(번호·라벨·화살표·행 높이 36)",
              len(rows) == 4 and [x["no"] for x in rows] == ["01", "02", "03", "04"]
              and all(x["t"].strip() and x["arr"] and x["h"] == 36 for x in rows), rows)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        pg.click('#quickmenu .qm[href="cases.html"]')
        pg.wait_for_load_state("load")
        pg.wait_for_timeout(400)
        check("B4 01~04 '시공사례 153현장' 행 → cases.html 이동", pg.url.endswith("/cases.html"), pg.url)

        # ---------- cases 검색·필터·썸네일 ----------
        errs2 = []
        pg2 = ctx.new_page()
        pg2.on("pageerror", lambda e: errs2.append(str(e)))
        pg2.on("console", lambda m: errs2.append(m.text) if m.type == "error" else None)
        pg2.goto(base + "cases.html", wait_until="load")
        pg2.wait_for_timeout(500)
        pg2.screenshot(path=os.path.join(OUT, "v-cases-1-top.png"))

        # 검색(현재 페이지 + 전체 인덱스)
        pg2.fill("#cSearch", "해운대")
        pg2.wait_for_timeout(600)
        s1 = pg2.evaluate("""() => ({
            vis: [...document.querySelectorAll('article.case')].filter(c => !c.hidden).length,
            count: document.getElementById('cCount').textContent,
            allHidden: document.getElementById('cAll').hidden,
            allHead: (document.querySelector('#cAll .ca-head') || {}).textContent || '',
            items: [...document.querySelectorAll('#cAll .ca-item')].map(a => a.getAttribute('href')),
            groups: [...document.querySelectorAll('.case-group')].filter(g => !g.hidden).length
        })""")
        pg2.screenshot(path=os.path.join(OUT, "v-cases-2-search.png"))
        ok = (s1["vis"] >= 1 and "전체" in s1["count"] and not s1["allHidden"] and "일치" in s1["allHead"]
              and len(s1["items"]) >= 1 and s1["items"][0].startswith("cases-") and "#work-img-" in s1["items"][0])
        check("B5 cases 검색 '해운대' — 현재 페이지 필터 + 전체 현장 결과 링크", ok, s1)

        # 검색 결과 링크 이동 + 앵커 존재
        href = s1["items"][0]
        pg2.click(f'#cAll .ca-item[href="{href}"]')
        pg2.wait_for_load_state("load")
        pg2.wait_for_timeout(400)
        landed = pg2.evaluate("""() => ({url: location.href, hash: location.hash, found: !!document.getElementById(location.hash.slice(1)),
            sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        check("B6 전체 검색 결과 링크 → 해당 페이지 앵커 이동", landed["found"] and "#work-img-" in landed["hash"]
              and landed["sw"] <= landed["cw"] + 1, landed)

        # 다시 cases.html: 유형 필터
        pg2.goto(base + "cases.html", wait_until="load")
        pg2.wait_for_timeout(500)
        pg2.click('.ct-b[data-t="shower"]')
        pg2.wait_for_timeout(250)
        f1 = pg2.evaluate("""() => ({
            vis: [...document.querySelectorAll('article.case')].filter(c => !c.hidden).map(c => c.getAttribute('data-wt')),
            count: document.getElementById('cCount').textContent })""")
        pg2.click('.ct-b[data-t="tub"]')
        pg2.wait_for_timeout(250)
        f2 = pg2.evaluate("""() => ({
            vis: [...document.querySelectorAll('article.case')].filter(c => !c.hidden).map(c => c.getAttribute('data-wt')),
            count: document.getElementById('cCount').textContent })""")
        pg2.click('.ct-b[data-t="all"]')
        pg2.wait_for_timeout(200)
        f3 = pg2.evaluate("() => [...document.querySelectorAll('article.case')].filter(c => !c.hidden).length")
        ok = (len(f1["vis"]) > 0 and all(x == "shower" for x in f1["vis"]) and len(f2["vis"]) > 0
              and all(x == "tub" for x in f2["vis"]) and f3 == 30 and "샤워형" in f1["count"] and "욕조형" in f2["count"])
        check("B7 욕실(습식) 유형 필터: 샤워형/욕조형 정확 분류·개수 표시", ok, {"shower": f1, "tub": f2, "all": f3})

        # 카드/썸네일 토글
        pg2.click('.cv-b[data-v="thumb"]')
        pg2.wait_for_timeout(400)
        t1 = pg2.evaluate("""() => ({
            thumb: document.querySelectorAll('.cases.cv-thumb').length,
            cards: document.querySelector('article.case').getBoundingClientRect().width,
            cols: getComputedStyle(document.querySelector('.cases')).gridTemplateColumns.split(' ').length,
            textLen: document.querySelector('article.case').textContent.length,
            anchors: document.querySelectorAll('article.case[id]').length
        })""")
        pg2.evaluate("document.querySelector('.cases').scrollIntoView()")
        pg2.wait_for_timeout(300)
        pg2.screenshot(path=os.path.join(OUT, "v-cases-3-thumbs.png"))
        ok = t1["thumb"] >= 1 and t1["cols"] == 2 and t1["anchors"] == 30 and t1["textLen"] > 100
        check("B8 썸네일 보기: 2열 그리드 전환, article 텍스트·ID 앵커 DOM 유지", ok, t1)

        # 썸네일 카드 탭 → 상세 카드로 펼침
        pg2.evaluate("document.querySelector('.cases').scrollIntoView()")
        pg2.wait_for_timeout(200)
        pg2.click("article.case .case-lead", position={"x": 40, "y": 30})
        pg2.wait_for_timeout(500)
        t2 = pg2.evaluate("""() => ({
            thumb: document.querySelectorAll('.cases.cv-thumb').length,
            lbOpen: document.getElementById('lb').classList.contains('open'),
            cardOn: document.querySelector('.cv-b[data-v="card"]').classList.contains('on')
        })""")
        check("B9 썸네일 카드 탭 → 상세 카드로 펼침(라이트박스 안 열림)", t2["thumb"] == 0 and t2["cardOn"] and not t2["lbOpen"], t2)
        pg2.click('.cv-b[data-v="card"]')
        pg2.wait_for_timeout(100)
        check("B10 cases 콘솔 오류 0", not errs2, errs2[:3])
        pg2.close()

        # cases-4 (wet 없음 → 유형 필터 숨김 확인)
        pg3 = ctx.new_page()
        pg3.goto(base + "cases-4.html", wait_until="load")
        pg3.wait_for_timeout(400)
        hid = pg3.evaluate("() => getComputedStyle(document.querySelector('.c-type')).display")
        check("B11 wet 없는 페이지(cases-4)는 유형 필터 숨김", hid == "none", hid)
        pg3.close()

        # ---------- faq.html ----------
        pg4 = ctx.new_page()
        errs4 = []
        pg4.on("pageerror", lambda e: errs4.append(str(e)))
        pg4.on("console", lambda m: errs4.append(m.text) if m.type == "error" else None)
        pg4.goto(base + "faq.html", wait_until="load")
        pg4.wait_for_timeout(500)
        pg4.screenshot(path=os.path.join(OUT, "v-faq-top.png"))
        fq = pg4.evaluate("""() => ({
            q: document.querySelectorAll('details.faq-q').length,
            meta: document.querySelectorAll('details.faq-q .fq-m').length,
            notice: document.querySelectorAll('#notice .nlist li').length,
            firstP: (document.querySelector('details.faq-q p') || {}).textContent.length
        })""")
        check("B12 faq.html: 질문 12·분류/기준일 12·공지 5줄", fq["q"] == 12 and fq["meta"] == 12 and fq["notice"] == 5 and fq["firstP"] > 20, fq)
        pg4.click('details.faq-q summary')
        pg4.wait_for_timeout(200)
        pg4.screenshot(path=os.path.join(OUT, "v-faq-open.png"))
        check("B13 faq.html 콘솔 오류 0", not errs4, errs4[:3])
        pg4.close()

        # ---------- 나머지 페이지 스크린샷 ----------
        for fn in ["bathroom-full.html", "bathroom-part.html", "price.html", "process.html", "contract-checklist.html",
                   "busan-apartment.html", "leak-repair.html"]:
            pg5 = ctx.new_page()
            pg5.goto(base + fn, wait_until="load")
            pg5.wait_for_timeout(500)
            pg5.screenshot(path=os.path.join(OUT, "v-" + fn.replace(".html", "") + ".png"))
            pg5.close()

        # ---------- 데스크톱 1280 확인 ----------
        dctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        dp = dctx.new_page()
        derr = []
        dp.on("pageerror", lambda e: derr.append(str(e)))
        dp.goto(base + "index.html", wait_until="load")
        dp.wait_for_timeout(600)
        dp.screenshot(path=os.path.join(OUT, "v-desktop-index.png"))
        dm = dp.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
            qm: getComputedStyle(document.querySelector('.qm-grid')).gridTemplateColumns.split(' ').length,
            hdr: document.querySelector('.topbar').getBoundingClientRect().height})""")
        check("B14 데스크톱 1280: 가로 넘침 0·인덱스 메뉴 4열", dm["sw"] <= dm["cw"] + 1 and dm["qm"] == 4 and not derr, dm)
        dctx.close()
        b.close()
    srv.shutdown()
    check("B15 index 콘솔 오류 0", not errs, errs[:3])


def main():
    static_checks()
    run_browser()
    passed = sum(1 for r in results if r["ok"])
    print(f"\n요약: {passed}/{len(results)} 통과")
    json.dump({"passed": passed, "total": len(results), "results": results},
              open(os.path.join(ROOT, "tests", "verify-5s-result.json"), "w"), ensure_ascii=False, indent=1)
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
