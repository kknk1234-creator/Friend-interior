#!/usr/bin/env python3
"""프렌드인테리어 홈페이지 「5초 진입 모바일 구조 개편」 적용 스크립트 (2026-12-25).

수정 전 백업: work/backups/friend-interior-pre-5s-20261225/ (git branch backup/pre-5s-20261225)
변경 내용
 1) 12개 주요 페이지: 공통 상단 퀵 탭(홈/전체 리모델링/부분·도기교체/시공사례/정찰가/FAQ),
    sticky 기준선 52→92px, scroll-margin 보정, 푸터 숨고 링크·sameAs 제거, fi5s.js 로드
 2) index.html: 히어로 압축, 2×2 사진 메뉴, 공지·안내 목록, FAQ 상위 5개 목록+더보기,
    FAQ 섹션을 상단으로 이동, FAQPage JSON-LD를 눈에 보이는 5문항에 맞춤
 3) cases*.html: 검색창, 욕실(습식) 샤워형/욕조형 필터, 카드/썸네일 보기, data-wt 부여
 4) faq.html: 질문별 분류·기준일 표시, 공지·안내 목록 추가
 5) contract-checklist.html / busan-apartment.html / leak-repair.html: 상단 퀵 탭(디자인 맞춤)
 6) tools/build_cases_index.py 로 cases-index.json 재생성
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIG = ["index.html", "cases.html", "cases-2.html", "cases-3.html", "cases-4.html", "cases-5.html",
       "cases-6.html", "bathroom-full.html", "bathroom-part.html", "price.html", "process.html", "faq.html"]
CASES = ["cases.html", "cases-2.html", "cases-3.html", "cases-4.html", "cases-5.html", "cases-6.html"]

QNAV = [
    ("home", "index.html", "홈"),
    ("full", "bathroom-full.html", "전체 리모델링"),
    ("part", "bathroom-part.html", "부분·도기교체"),
    ("cases", "cases.html", "시공사례"),
    ("price", "price.html", "정찰가"),
    ("faq", "faq.html", "FAQ"),
]


def active_key(fn):
    if fn == "index.html":
        return "home"
    if fn == "bathroom-full.html":
        return "full"
    if fn == "bathroom-part.html":
        return "part"
    if fn.startswith("cases") or fn == "leak-repair.html":
        return "cases"
    if fn == "price.html":
        return "price"
    if fn == "faq.html":
        return "faq"
    return ""


def qnav_html(fn, indent="  "):
    act = active_key(fn)
    out = [indent + '<nav class="qnav" aria-label="빠른 메뉴">', indent + '  <div class="qnav-in">']
    for key, href, label in QNAV:
        if key == act:
            out.append(f'{indent}    <a href="{href}" class="on" aria-current="page">{label}</a>')
        else:
            out.append(f'{indent}    <a href="{href}">{label}</a>')
    out.append(indent + "  </div>")
    out.append(indent + "</nav>")
    return "\n".join(out)


COMMON_CSS = """
  /* ===== 5초 진입 개편 (2026-12-25): 상단 퀵 탭 ===== */
  .qnav { border-top: 1px solid var(--line-2); }
  .qnav-in { max-width: 430px; margin: 0 auto; padding: 0 12px; display: flex; align-items: stretch; gap: 2px;
    overflow-x: auto; scrollbar-width: none; -webkit-overflow-scrolling: touch; }
  .qnav-in::-webkit-scrollbar { display: none; }
  .qnav a { flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; min-height: 44px;
    padding: 0 12px; font-size: 13px; font-weight: 700; letter-spacing: -0.02em; color: var(--text-2);
    white-space: nowrap; border-bottom: 2px solid transparent; }
  .qnav a.on { color: var(--gold); border-bottom-color: var(--gold); }
  .qnav a:focus-visible { outline: 2px solid var(--gold); outline-offset: -3px; }
  @media (min-width: 900px) { .qnav-in { max-width: 780px; padding: 0 32px; } .qnav a { padding: 0 16px; } }

  /* ===== 5초 진입 개편: 2×2 사진 메뉴 ===== */
  .qmenu { margin: 10px 0 2px; padding: 0; }
  .qm-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .qm { position: relative; display: block; aspect-ratio: 1 / 0.64; border-radius: 10px; overflow: hidden;
    border: 1px solid var(--line); background: var(--card); }
  .qm picture { position: absolute; inset: 0; display: block; }
  .qm img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .qm::after { content: ""; position: absolute; inset: 0;
    background: linear-gradient(to top, rgba(6, 12, 21, 0.96) 0%, rgba(6, 12, 21, 0.62) 42%, rgba(6, 12, 21, 0.06) 82%); }
  .qm-b { position: absolute; left: 0; right: 0; bottom: 0; z-index: 1; display: block; padding: 8px 10px 9px; }
  .qm-b b { display: block; font-size: 14px; font-weight: 700; color: #F5F7FA; letter-spacing: -0.03em; line-height: 1.28; }
  .qm-b i { display: block; font-style: normal; margin-top: 2px; font-size: 10.5px; color: var(--gold); line-height: 1.3; }
  .qm-tag { position: absolute; top: 8px; left: 8px; z-index: 1; font-family: 'Barlow Condensed', sans-serif;
    font-size: 10px; font-weight: 600; letter-spacing: 0.08em; padding: 2px 6px; border-radius: 2px;
    background: rgba(10, 20, 34, 0.74); border: 1px solid rgba(216, 182, 127, 0.34); color: var(--gold); }
  .qm:active { transform: scale(0.99); }
  @media (min-width: 900px) { .qm-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }

  /* ===== 5초 진입 개편: 공지·안내 목록 ===== */
  .nlist { list-style: none; margin: 12px 0 0; padding: 0; border-top: 1px solid var(--line); }
  .nlist li { display: grid; grid-template-columns: 44px minmax(0, 1fr) auto; align-items: baseline; gap: 8px;
    padding: 11px 0; border-bottom: 1px solid var(--line-2); }
  .nlist .n-cat { font-size: 10.5px; font-weight: 700; color: var(--gold); letter-spacing: 0.03em; }
  .nlist a, .nlist .n-t { font-size: 12.8px; color: var(--text); line-height: 1.5; word-break: keep-all; }
  .nlist a { border-bottom: 1px solid transparent; }
  .nlist a:active { border-bottom-color: var(--gold); }
  .nlist time { font-family: 'Barlow Condensed', sans-serif; font-size: 10.5px; letter-spacing: 0.08em;
    color: var(--muted); white-space: nowrap; }

  /* ===== 5초 진입 개편: FAQ 목록 ===== */
  .faq-more { display: flex; align-items: center; min-height: 46px; padding: 8px 0; font-size: 12.6px;
    font-weight: 700; color: var(--gold); border-bottom: 1px solid var(--line-2); letter-spacing: -0.01em; }
  .faq-q summary { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; padding: 12px 30px 12px 0; }
  .faq-q summary::after { top: 12px; right: 4px; font-size: 19px; }
  .fq-m { display: inline-flex; align-items: center; gap: 6px; }
  .fq-m b { font-size: 10px; font-weight: 700; letter-spacing: 0.04em; color: var(--gold);
    border: 1px solid rgba(216, 182, 127, 0.34); border-radius: 2px; padding: 1px 5px; }
  .fq-m i { font-style: normal; font-family: 'Barlow Condensed', sans-serif; font-size: 10.5px;
    letter-spacing: 0.08em; color: var(--muted); }

  /* ===== 5초 진입 개편: index 첫 화면 압축 ===== */
  .hero-v2 { padding: 8px 0 2px; }
  .hero-v2 .hero-frame img { aspect-ratio: 16 / 9; object-position: 50% 62%; }
  .hero-v2 .hero-body { margin-top: 9px; }
  .hero-v2 .rule { margin-bottom: 4px; font-size: 10px; }
  .hero-v2 h1 { font-size: 23px; line-height: 1.2; margin-bottom: 3px; }
  .hero-v2 .lead { font-size: 12px; line-height: 1.5; }
  .hero-v2 .price-line { margin-top: 6px; padding: 5px 8px; font-size: 11px; }
  .hero-v2 .cta-pair { margin-top: 7px; }
  .hero-v2 .btn-hero, .hero-v2 .btn-sms { min-height: 48px; }
  .hero-v2 .btn-hero .bh-t { font-size: 13px; }
  .hero-v2 .btn-hero .bh-n { font-size: 11.5px; }
  .hero-v2 .btn-sms { font-size: 12.5px; }
  .hero-proof { margin-top: 5px; font-size: 10px; }
  @media (min-width: 900px) {
    .hero-v2 { padding: 18px 0 8px; }
    .hero-v2 .hero-frame img { aspect-ratio: 3 / 4; object-position: 50% 50%; }
    .hero-v2 .hero-body { margin-top: 0; }
    .hero-v2 h1 { font-size: 34px; }
    .hero-v2 .lead { font-size: 14px; }
    .hero-v2 .btn-hero, .hero-v2 .btn-sms { min-height: 50px; }
  }
"""

CASES_CSS = """
  /* ===== 5초 진입 개편: 시공사례 검색·유형·보기 도구 ===== */
  .ctools { margin: 12px 0 2px; }
  .c-search { position: relative; display: flex; align-items: center; gap: 8px; min-height: 46px;
    padding: 0 10px 0 36px; border: 1px solid var(--line); border-radius: 8px; background: rgba(255, 255, 255, 0.03); }
  .c-search .c-ico { position: absolute; left: 11px; top: 50%; width: 17px; height: 17px; transform: translateY(-50%);
    color: var(--gold); pointer-events: none; }
  .c-search input { flex: 1; min-width: 0; height: 44px; border: 0; outline: 0; background: none;
    color: var(--text); font: inherit; font-size: 13.5px; letter-spacing: -0.01em; }
  .c-search input::placeholder { color: var(--muted); opacity: 0.9; }
  .c-search input::-webkit-search-cancel-button { display: none; }
  .c-search button { flex: 0 0 auto; width: 34px; height: 34px; border-radius: 50%; color: var(--text-2);
    background: rgba(255, 255, 255, 0.07); font-size: 13px; line-height: 1; }
  .c-search button[hidden] { display: none; }
  .c-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 8px; }
  .c-type, .c-view { display: inline-flex; gap: 4px; padding: 3px; border: 1px solid var(--line-2); border-radius: 8px; }
  .c-type[hidden] { display: none; }
  .ct-b, .cv-b { min-height: 38px; padding: 0 11px; border-radius: 6px; font-size: 12.2px; font-weight: 700;
    color: var(--text-2); white-space: nowrap; }
  .ct-b.on, .cv-b.on { background: rgba(216, 182, 127, 0.16); color: var(--gold); box-shadow: inset 0 0 0 1px rgba(216, 182, 127, 0.45); }
  .c-count { margin-top: 8px; font-size: 11px; color: var(--muted); letter-spacing: -0.01em; }
  .c-empty { margin-top: 6px; padding: 10px 12px; border: 1px dashed var(--line); border-radius: 6px;
    font-size: 12px; color: var(--text-2); line-height: 1.55; word-break: keep-all; }
  .c-empty[hidden], .c-all[hidden] { display: none; }
  .c-all { margin-top: 8px; padding: 4px 10px 8px; border: 1px solid var(--line); border-radius: 8px;
    background: rgba(216, 182, 127, 0.05); }
  .ca-head { padding: 7px 0 5px; font-size: 11.5px; font-weight: 700; color: var(--gold); letter-spacing: -0.01em; }
  .ca-none, .ca-more { padding: 4px 0; font-size: 11.5px; color: var(--text-2); }
  .ca-item { display: flex; flex-direction: column; gap: 1px; padding: 9px 0; border-top: 1px solid var(--line-2); }
  .ca-item .ca-p { font-family: 'Barlow Condensed', sans-serif; font-size: 10px; letter-spacing: 0.08em; color: var(--muted); }
  .ca-item b { font-size: 12.6px; font-weight: 600; color: var(--text); line-height: 1.45; word-break: keep-all; }
  .ca-item:active b { color: var(--gold); }
  .case.cv-flash { box-shadow: 0 0 0 2px var(--gold); }
  .case:target { box-shadow: 0 0 0 2px rgba(216, 182, 127, 0.8); }
  article.case[hidden] { display: none !important; }

  /* ===== 5초 진입 개편: 2열 썸네일 보기 ===== */
  .cases.cv-thumb { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-top: 10px; }
  .cv-thumb .case { border-radius: 6px; box-shadow: none; }
  .cv-thumb .case-lead img { aspect-ratio: 1 / 1; object-fit: cover; height: auto; }
  .cv-thumb .case-tag { display: none; }
  .cv-thumb .case-body { padding: 7px 8px 8px; }
  .cv-thumb .case-top { display: block; }
  .cv-thumb .case-date { display: block; font-size: 9.5px; }
  .cv-thumb .case h3 { margin-top: 1px; font-size: 11.2px; line-height: 1.38; letter-spacing: -0.02em;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .cv-thumb .case p, .cv-thumb .case .chips, .cv-thumb .case .case-strip, .cv-thumb .case .case-gal { display: none; }
  @media (min-width: 900px) { .cases.cv-thumb { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
"""


def insert_before(s, anchor, text, count=1):
    assert anchor in s, anchor[:60]
    return s.replace(anchor, text + anchor, count)


def apply_big(fn):
    path = os.path.join(ROOT, fn)
    s = open(path, encoding="utf-8").read()
    orig = s

    # 1) 상단 퀵 탭 (header.topbar 안, topbar-in 뒤)
    if 'class="qnav"' not in s:
        m = re.search(r'<header class="topbar">.*?</header>', s, re.S)
        assert m, fn
        hdr = m.group(0)
        new_hdr = hdr.replace("  </div>\n</header>", "  </div>\n" + qnav_html(fn) + "\n</header>")
        assert new_hdr != hdr, fn
        s = s.replace(hdr, new_hdr, 1)

    # 2) 공통 CSS: </head> 앞
    css = COMMON_CSS
    if fn in CASES:
        css = css + CASES_CSS
    if 'id="fi5s-style"' not in s:
        block = '\n<style id="fi5s-style">' + css + "</style>\n"
        assert "</head>" in s, fn
        s = s.replace("</head>", block + "</head>", 1)

    # 3) fi5s.js 로드 (app.js 뒤)
    if 'fi5s.js' not in s:
        anchor = '<script src="app.js" defer></script>'
        assert anchor in s, fn
        s = s.replace(anchor, anchor + '\n<script src="fi5s.js" defer></script>', 1)

    # 4) sticky 기준선 52 → 92 (topbar 52 + 퀵탭 44 중첩 보정)
    s = s.replace("position: sticky; top: 52px;", "position: sticky; top: 98px;")
    # 5) 앵커 스크롤 여백 보정
    s = s.replace("scroll-margin-top:84px", "scroll-margin-top:130px")
    s = s.replace("scroll-margin-top: 62px", "scroll-margin-top: 108px")
    s = s.replace("scroll-margin-top: 60px", "scroll-margin-top: 106px")

    # 6) 숨고 링크 제거 (푸터) 및 sameAs 제거
    s2 = re.sub(r'\n\s*<a href="https://soomgo\.com/profile/users/9651738">숨고</a>', "", s)
    s2 = re.sub(r'\n\s*"https://soomgo\.com/profile/users/9651738",', "", s2)
    s = s2

    if s != orig:
        open(path, "w", encoding="utf-8").write(s)
        print("updated", fn)
    else:
        print("unchanged", fn)


# ---------------- index.html ----------------
QUICKMENU = """  <!-- 5S QUICK MENU: 2×2 사진 메뉴 -->
  <section class="qmenu reveal in" id="quickmenu" aria-label="바로 찾기">
    <div class="qm-grid">
      <a class="qm" href="bathroom-full.html">
        <picture><source type="image/webp" srcset="img/w/t161-21073-400.webp 400w, img/w/t161-21073-750.webp 750w" sizes="(max-width: 460px) 46vw, 200px"><img src="img/t161-21073.jpg" alt="부산 욕실 전체 리모델링 완공 — 연베이지 타일과 투명 유리 샤워 파티션" width="750" height="1000" loading="lazy" decoding="async"></picture>
        <span class="qm-b"><b>욕실 전체 리모델링</b><i>철거·방수·타일·도기 한 번에</i></span>
      </a>
      <a class="qm" href="bathroom-part.html">
        <picture><source type="image/webp" srcset="img/w/vigo-vc1500-750.webp"><img src="img/w/vigo-vc1500-750.webp" alt="욕실 부분·도기 교체 — 치마형 양변기" width="750" height="750" loading="lazy" decoding="async"></picture>
        <span class="qm-b"><b>부분·도기 교체</b><i>양변기·세면기·수전만</i></span>
      </a>
      <a class="qm" href="cases.html">
        <span class="qm-tag">169현장</span>
        <picture><source type="image/webp" srcset="img/w/t154-20226-400.webp 400w, img/w/t154-20226-750.webp 750w" sizes="(max-width: 460px) 46vw, 200px"><img src="img/t154-20226.jpg" alt="부산·김해·양산 욕실 시공사례 — 화이트 모자이크 타일과 신형 욕조" width="750" height="1000" loading="lazy" decoding="async"></picture>
        <span class="qm-b"><b>시공사례 169현장</b><i>지역·자재로 검색</i></span>
      </a>
      <a class="qm" href="price.html">
        <span class="qm-tag">19종</span>
        <picture><source type="image/webp" srcset="img/w/dl-nera-600.webp"><img src="img/w/dl-nera-600.webp" alt="도기·수전 정찰가 — 무광 니켈 샤워·욕조수전" width="600" height="600" loading="lazy" decoding="async"></picture>
        <span class="qm-b"><b>도기·수전 정찰가</b><i>설치 포함가 공개</i></span>
      </a>
    </div>
  </section>

"""

NOTICE_HTML = """  <!-- 5S NOTICE: 공지·안내 목록 -->
  <section class="reveal" id="notice">
    <div class="sec-head">
      <span class="lbl">Notice — 공지·안내</span>
      <h2>공지 <span>· 안내</span></h2>
    </div>
    <ul class="nlist">
      <li><span class="n-cat">A/S</span><a href="process.html">시공 하자 방수 3년 · 그 외 시공 2년 · 제품 본체는 제조사 A/S</a><time datetime="2026-12">2026.12</time></li>
      <li><span class="n-cat">상담</span><a href="process.html">무료 실측 · 방문 상담 — 부산 16개 구·군 + 김해·양산</a><time datetime="2026-12">2026.12</time></li>
      <li><span class="n-cat">계약</span><a href="contract-checklist.html">인테리어 계약 전 반드시 확인할 10가지 — 무료 체크리스트</a><time datetime="2026-12">2026.12</time></li>
      <li><span class="n-cat">가격</span><a href="price.html">도기·수전 정찰가 19종 공개 — 설치 포함가·자재만</a><time datetime="2026-12">2026.12</time></li>
      <li><span class="n-cat">사업자</span><span class="n-t">프렌드인테리어(사업자등록상 디엠세라믹) · 대표자 김원일 · 010-3980-7566</span><time datetime="2026-12">2026.12</time></li>
    </ul>
  </section>

"""

FAQ_INDEX = """  <!-- 5S FAQ: 자주 묻는 질문 상위 5개 (목록형) -->
  <section class="reveal" id="faq">
    <div class="sec-head">
      <span class="lbl">FAQ — 자주 묻는 질문</span>
      <h2>전화 전에 <span>많이 묻는 것</span></h2>
    </div>

    <div class="faq-list">
      <details class="faq-q">
        <summary>욕실 전체 리모델링 비용은 얼마인가요?</summary>
        <p>욕실 면적과 철거 범위, 타일·도기 사양에 따라 달라집니다. 전화 주시면 대표가 현장을 보고 <b>항목별 견적서</b>로 금액을 확정하며, 실측·출장비는 받지 않습니다.</p>
      </details>
      <details class="faq-q">
        <summary>견적을 받은 뒤에 금액이 더 붙나요?</summary>
        <p>확정된 견적 범위 안에서는 추가 비용을 청구하지 않습니다. 철거 후 확인되는 기존 배관 누수·구조적 결함이나 계약 범위 외 공사, 고객님이 요청으로 범위를 바꾸는 경우는 현장 사진과 비용을 먼저 안내하고 사전 동의를 받은 뒤 진행합니다.</p>
      </details>
      <details class="faq-q">
        <summary>도기·수전만 교체해도 되나요?</summary>
        <p>됩니다. 위 <b>정찰가 19종</b>에서 모델과 금액을 보시고 지역과 연락처만 문자로 보내주시면 됩니다. 자재만 구매하실 때는 매장 직접 수령 기준이며, 배송은 별도 유료(별도 견적)입니다.</p>
      </details>
      <details class="faq-q">
        <summary>시공 후 하자가 생기면 어떻게 하나요?</summary>
        <p>시공 하자는 방수 3년·그 외 2년 동안 대표가 직접 확인해 처리합니다(프렌드인테리어 직영). 제품 본체는 제조사 A/S 기간을 따르고 접수는 저희가 대행합니다. 자재가 휘는 밴딩 하자로 판넬을 무상 재시공한 사례도 있습니다.</p>
      </details>
      <details class="faq-q">
        <summary>부산 밖도 시공하나요?</summary>
        <p>부산 16개 구·군과 김해·양산을 방문합니다. 그 밖의 지역은 전화로 상담해 드립니다.</p>
      </details>
      <a class="faq-more" href="faq.html">+ 더보기 · 자주 묻는 질문 12가지 전체 보기 →</a>
    </div>

    <a class="btn btn-call price-cta" href="tel:010-3980-7566" style="margin-top:18px;">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2Z"/></svg>
      전화로 바로 물어보기 · 010-3980-7566
    </a>
  </section>

"""


def apply_index():
    path = os.path.join(ROOT, "index.html")
    s = open(path, encoding="utf-8").read()

    # 1) 히어로: 긴 lead → 짧은 한 줄, 원문은 #services 로 이동
    old_lead = '<p class="lead">아파트 전체·주택·빌라·상가·욕실 리모델링 상담. 아파트 전체 올수리·대형 상업시설 등 건설업 등록이 필요한 공사는 적법한 등록업체와 고객님 간 직접 계약으로 안내합니다.</p>'
    new_lead = '<p class="lead">욕실 전체·부분 교체, 도기·수전 정찰가. 실측·출장비 0원.</p>'
    if old_lead in s:
        s = s.replace(old_lead, new_lead, 1)
    old_svc = '전체 교체, 부분 교체, 가격, 사례, 절차와 A/S를 각각 한 장으로 정리했습니다.</p>'
    new_svc = ('전체 교체, 부분 교체, 가격, 사례, 절차와 A/S를 각각 한 장으로 정리했습니다. '
               '아파트 전체·주택·빌라·상가·욕실 리모델링 상담. 아파트 전체 올수리·대형 상업시설 등 건설업 등록이 필요한 공사는 '
               '적법한 등록업체와 고객님 간 직접 계약으로 안내합니다.</p>')
    if old_svc in s and '아파트 전체·주택·빌라·상가·욕실 리모델링 상담' not in s.split(old_svc)[0]:
        # services 섹션에만 없으면 추가
        s = s.replace(old_svc, new_svc, 1)

    # 2) 기존 FAQ 섹션 추출·제거 (새 목록형 FAQ 로 교체)
    m = re.search(r"  <!-- FAQ -->\n  <section class=\"reveal\" id=\"faq\">.*?\n  </section>\n\n", s, re.S)
    assert m, "old FAQ section not found"
    s = s.replace(m.group(0), "", 1)

    # 3) 히어로 뒤에 QUICKMENU + NOTICE + FAQ_INDEX 삽입 (WORK 앞)
    anchor = "  <!-- WORK · 시공 사진 -->"
    if 'id="quickmenu"' not in s:
        s = s.replace(anchor, QUICKMENU + NOTICE_HTML + FAQ_INDEX + anchor, 1)

    # 4) FAQPage JSON-LD: 화면에 보이는 5문항에 맞춰 '건식·습식' 문항 제거
    q_block = ('    {\n      "@type": "Question",\n      "name": "건식(판넬)과 습식(타일)은 무엇이 다른가요?",\n'
               '      "acceptedAnswer": { "@type": "Answer", "text": "건식은 패널·플로어로 타일 철거와 양생 대기 없이 하루에 마감하고, '
               '습식은 완전 철거 후 도막·미장 2겹 방수와 타일로 마감합니다. 두 방식 모두 대표가 직접 시공합니다." }\n    },\n')
    if q_block in s:
        s = s.replace(q_block, "", 1)

    open(path, "w", encoding="utf-8").write(s)
    print("index applied")


# ---------------- cases*.html ----------------
CTOOLS = """      <!-- 5S TOOLS: 검색·유형 필터·보기 전환 -->
      <div class="ctools" id="ctools">
        <div class="c-search">
          <svg class="c-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.4-3.4"/></svg>
          <input id="cSearch" type="search" inputmode="search" enterkeyhint="search" autocomplete="off" placeholder="지역·아파트명·자재 검색 (예: 해운대, 포세린)" aria-label="시공사례 검색">
          <button type="button" id="cSearchClear" aria-label="검색어 지우기" hidden>✕</button>
        </div>
        <div class="c-row">
          <div class="c-type" role="group" aria-label="욕실(습식) 유형">
            <button type="button" class="ct-b on" data-t="all" aria-pressed="true">전체</button>
            <button type="button" class="ct-b" data-t="shower" aria-pressed="false">샤워형</button>
            <button type="button" class="ct-b" data-t="tub" aria-pressed="false">욕조형</button>
          </div>
          <div class="c-view" role="group" aria-label="보기 방식">
            <button type="button" class="cv-b on" data-v="card" aria-pressed="true">카드</button>
            <button type="button" class="cv-b" data-v="thumb" aria-pressed="false">썸네일</button>
          </div>
        </div>
        <p class="c-count" id="cCount" aria-live="polite"></p>
        <p class="c-empty" id="cEmpty" hidden>이 페이지에는 검색 결과가 없습니다. 아래 전체 현장 검색 결과를 확인해 보세요.</p>
        <div class="c-all" id="cAll" hidden></div>
      </div>
"""


def apply_cases():
    idx_path = os.path.join(ROOT, "cases-index.json")
    idx = json.load(open(idx_path, encoding="utf-8"))
    wt = {it["id"]: it["wt"] for it in idx["items"] if it.get("wt")}
    for fn in CASES:
        path = os.path.join(ROOT, fn)
        s = open(path, encoding="utf-8").read()
        # 1) 도구 삽입 (첫 page-count 뒤)
        if 'id="ctools"' not in s:
            m = re.search(r'(<p class="page-count">[^<]*</p>\n)', s)
            assert m, fn
            s = s.replace(m.group(1), m.group(1) + CTOOLS, 1)
        # 2) data-wt 부여
        n = 0
        for aid, w in wt.items():
            pat = f'<article class="case" id="{aid}"'
            if pat in s and f'id="{aid}" data-wt=' not in s:
                s = s.replace(pat, f'<article class="case" id="{aid}" data-wt="{w}"', 1)
                n += 1
        open(path, "w", encoding="utf-8").write(s)
        print("cases applied", fn, "data-wt +", n)


# ---------------- faq.html ----------------
FAQ_CATS = ["비용", "가격", "시공", "시공", "A/S", "경력", "계약", "상담", "공사 범위", "기간", "계약", "사업자"]


def apply_faq():
    path = os.path.join(ROOT, "faq.html")
    s = open(path, encoding="utf-8").read()
    # 1) summary 에 분류·기준일 추가 (첫 <p>는 답변 그대로 유지 → FAQPage 본문 일치 테스트 보존)
    cnt = [0]

    def add_meta(m):
        i = cnt[0]
        cnt[0] += 1
        cat = FAQ_CATS[i] if i < len(FAQ_CATS) else ""
        return (m.group(1) + '<span class="fq-m"><b>' + cat + '</b><i>2026.12</i></span></summary>')

    if 'class="fq-m"' not in s:
        s = re.sub(r'(<details class="faq-q"><summary>(.*?))(</summary>)', add_meta, s)
        print("faq summaries tagged:", cnt[0])

    # 2) 공지·안내 목록 추가 (FAQ 목록 뒤, '질문별 자세한 안내' 앞)
    if 'id="notice"' not in s:
        notice = (
            '\n  <section class="pg-sec" id="notice">\n'
            '    <h2>공지 <span>· 안내</span></h2>\n'
            '    <ul class="nlist">\n'
            '      <li><span class="n-cat">A/S</span><a href="process.html">시공 하자 방수 3년 · 그 외 시공 2년 · 제품 본체는 제조사 A/S</a><time datetime="2026-12">2026.12</time></li>\n'
            '      <li><span class="n-cat">상담</span><a href="process.html">무료 실측 · 방문 상담 — 부산 16개 구·군 + 김해·양산</a><time datetime="2026-12">2026.12</time></li>\n'
            '      <li><span class="n-cat">계약</span><a href="contract-checklist.html">인테리어 계약 전 반드시 확인할 10가지 — 무료 체크리스트</a><time datetime="2026-12">2026.12</time></li>\n'
            '      <li><span class="n-cat">가격</span><a href="price.html">도기·수전 정찰가 19종 공개 — 설치 포함가·자재만</a><time datetime="2026-12">2026.12</time></li>\n'
            '      <li><span class="n-cat">사업자</span><span class="n-t">프렌드인테리어(사업자등록상 디엠세라믹) · 대표자 김원일 · 010-3980-7566</span><time datetime="2026-12">2026.12</time></li>\n'
            '    </ul>\n'
            '  </section>\n'
        )
        anchor = '\n  <section class="pg-sec">\n    <h2>질문별 <span>자세한 안내</span></h2>'
        assert anchor in s, "faq anchor"
        s = s.replace(anchor, notice + anchor, 1)
        print("faq notice added")
    open(path, "w", encoding="utf-8").write(s)


# ---------------- small pages ----------------
SMALL_LIGHT_CSS = """
.fi-tabs{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 18px}
.fi-tabs a{min-height:44px;display:inline-flex;align-items:center;padding:0 12px;border-radius:999px;border:1px solid #b9cfc7;color:#176b54;font-weight:700;font-size:.84rem;text-decoration:none;background:#f3f8f6;line-height:1.2}
.fi-tabs a.on{background:#176b54;border-color:#176b54;color:#fff}
@media print{.fi-tabs{display:none}}
"""
SMALL_DARK_CSS = """
.fi-tabs{display:flex;gap:4px;overflow-x:auto;margin:8px 0 0;padding:0 0 2px;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.fi-tabs::-webkit-scrollbar{display:none}
.fi-tabs a{flex:0 0 auto;display:inline-flex;align-items:center;min-height:44px;padding:0 12px;border:1px solid #354252;border-radius:999px;font-size:13.5px;font-weight:700;color:#cad4df;text-decoration:none;white-space:nowrap}
.fi-tabs a.on{color:#101d2f;background:#e6c48c;border-color:#e6c48c}
"""
# leak-repair 의 기존 nav{position:fixed...} 와 겹치지 않게 div 로 만든다
SMALL_TABS_DARK = (
    '<div class="fi-tabs" aria-label="빠른 메뉴">' +
    '<a href="index.html">홈</a><a href="bathroom-full.html">전체 리모델링</a><a href="bathroom-part.html">부분·도기교체</a>' +
    '<a href="cases.html">시공사례</a><a href="price.html">정찰가</a><a href="faq.html">FAQ</a></div>'
)
SMALL_TABS_DARK_LEAK = SMALL_TABS_DARK.replace('<a href="cases.html">시공사례</a>', '<a href="cases.html" class="on">시공사례</a>')
SMALL_TABS_LIGHT = SMALL_TABS_DARK


def apply_small():
    # busan-apartment.html, leak-repair.html
    for fn, tabs, css in [("busan-apartment.html", SMALL_TABS_DARK, SMALL_DARK_CSS),
                          ("leak-repair.html", SMALL_TABS_DARK_LEAK, SMALL_DARK_CSS)]:
        path = os.path.join(ROOT, fn)
        s = open(path, encoding="utf-8").read()
        if 'class="fi-tabs"' not in s:
            hdr = '<header><a href="./">프렌드인테리어</a><a href="tel:010-3980-7566">010-3980-7566</a></header>'
            assert hdr in s, fn
            s = s.replace(hdr, hdr + "\n" + tabs, 1)
        if ".fi-tabs{" not in s:
            assert "</style>" in s, fn
            s = s.replace("</style>", css + "</style>", 1)
        open(path, "w", encoding="utf-8").write(s)
        print("small applied", fn)

    # contract-checklist.html (밝은 인쇄용 문서 — 그 디자인에 맞춘 퀵 탭 + 전화/문자 버튼)
    path = os.path.join(ROOT, "contract-checklist.html")
    s = open(path, encoding="utf-8").read()
    if 'class="fi-tabs"' not in s:
        s = s.replace("<body><main>", "<body><main>" + SMALL_TABS_LIGHT, 1)
    if ".fi-tabs{" not in s:
        s = s.replace("</style>", SMALL_LIGHT_CSS + "</style>", 1)
    if 'href="tel:010-3980-7566"' not in s:
        old = '<a class="secondary" href="./">프렌드인테리어 홈페이지</a></nav>'
        assert old in s, "checklist actions"
        s = s.replace(old, '<a class="secondary" href="./">프렌드인테리어 홈페이지</a>'
                            '<a href="tel:010-3980-7566">전화 상담 010-3980-7566</a>'
                            '<a class="secondary" href="sms:010-3980-7566">문자 상담</a></nav>', 1)
    # 인쇄 시 actions 와 함께 fi-tabs 숨김(이미 CSS에 포함)
    open(path, "w", encoding="utf-8").write(s)
    print("small applied contract-checklist.html")


def main():
    for fn in BIG:
        apply_big(fn)
    apply_index()
    apply_cases()
    apply_faq()
    apply_small()
    # cases-index 재생성(결과 동일해야 함)
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "build_cases_index.py")])


if __name__ == "__main__":
    main()
