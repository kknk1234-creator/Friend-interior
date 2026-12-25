#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""프렌드인테리어 전 페이지 — '01 Editorial Gallery' 디자인 전환 스크립트 (2026-12-25).

  · 색 토큰 전환: 다크 네이비·골드 → 순백 #FFFFFF · 매트 블랙 #141414 · 서브 #6E6A63 · hairline #E6E2DC
  · 웹폰트: fonts/editorial-fonts.css (자체 호스팅 Noto Serif KR + Pretendard) 링크 추가
  · 공통 테마: editorial.css 링크 추가 (헤드 마지막)
  · 제목 계열 폰트 교체: 'Hahmlet' → 'Noto Serif KR', 'Barlow Condensed'/'JetBrains Mono' → 'Pretendard'
  · index.html 첫 화면: 풀블리드 히어로 + 사진 아래 캡션 + 명조 헤드라인 + 1px 가격 행
    + 매트 블랙/1px 테두리 CTA + 01~04 번호 인덱스 목록 (구 2×2 사진 메뉴 자리)
  · 도구 3페이지(contract-checklist·busan-apartment·leak-repair): 스타일 블록 전면 재작성

멱등: 이미 전환된 파일(editorial.css 링크 존재)은 건너뛴다.
사용: python3 tools/apply_editorial.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BIG = ["index.html", "cases.html", "cases-2.html", "cases-3.html", "cases-4.html", "cases-5.html",
       "cases-6.html", "bathroom-full.html", "bathroom-part.html", "price.html", "process.html", "faq.html"]
SMALL = ["contract-checklist.html", "busan-apartment.html", "leak-repair.html"]
ALL = BIG + SMALL

# ---------------------------------------------------------------- 색 매핑
HEX_MAP = {
    # 다크 네이비(배경·카드·그라디언트) → 순백
    "0a1422": "#FFFFFF", "0c1828": "#FFFFFF", "101e30": "#FFFFFF", "14253a": "#FFFFFF",
    "12233a": "#FFFFFF", "0c1a2b": "#FFFFFF", "13243c": "#FFFFFF", "0e1b2c": "#FFFFFF",
    "0a1420": "#FFFFFF", "0b1929": "#FFFFFF", "0c1a2c": "#FFFFFF", "101f33": "#FFFFFF",
    "0b1728": "#FFFFFF", "101d2f": "#FFFFFF", "112339": "#FFFFFF",
    "0a1422f7": "#FFFFFF", "0b1929f7": "#FFFFFF", "0a1420f7": "#FFFFFF",
    # 골드 → 매트 블랙
    "d8b67f": "#141414", "b78f52": "#141414", "e4c692": "#141414", "c79f63": "#141414",
    "ead09e": "#141414", "e6c48c": "#141414",
    # 밝은 글씨 → 잉크
    "eef1f5": "#141414", "f3f5f8": "#141414", "e9eef5": "#141414", "dce5ef": "#141414",
    "f5f7fa": "#141414", "eef2f6": "#141414", "f3f5f6": "#141414",
    # 보조 글씨 → 서브
    "bac5d3": "#6E6A63", "cad4df": "#6E6A63", "b5c4d4": "#6E6A63", "c4cbd7": "#6E6A63",
    "8191a6": "#6E6A63",
    # 의미색(초록·빨강·파랑) → 무채색
    "9fe0b8": "#141414", "f0a08a": "#6E6A63", "f3c7c7": "#6E6A63", "cfe0f2": "#6E6A63",
    "354252": "#E6E2DC", "24354a": "#E6E2DC", "20342f": "#141414",
    # 도구 3페이지(구 민트/그린 테마)
    "edf2f0": "#FFFFFF", "14785e": "#6E6A63", "176b54": "#141414", "e7f3ee": "#F9F8F6",
    "155c48": "#141414", "cbd9d3": "#E6E2DC", "475a52": "#6E6A63", "b9cfc7": "#E6E2DC",
    "f3f8f6": "#F9F8F6",
}
RGB_MAP = {
    (216, 182, 127): (20, 20, 20),      # gold → ink
    (129, 145, 166): (110, 106, 99),    # muted → sub
    (243, 199, 199): (20, 20, 20),
    (207, 224, 242): (20, 20, 20),
    (122, 182, 220): (20, 20, 20),
    (122, 200, 152): (20, 20, 20),
    (10, 20, 34): (255, 255, 255),      # dark navy rgba → white veil
    (8, 16, 27): (255, 255, 255),
    (6, 12, 21): (255, 255, 255),
    (4, 9, 16): (255, 255, 255),
    (255, 255, 255): (20, 20, 20),      # light surface tint → ink tint
}
SHADOW_RGB = (0, 0, 0)


def _hex_repl(m):
    h = m.group(1).lower()
    if h in HEX_MAP:
        return HEX_MAP[h]
    if len(h) == 8 and h[:6] in HEX_MAP and HEX_MAP[h[:6]] == "#FFFFFF":
        return "#FFFFFF"
    return m.group(0)


def _rgba_repl(m):
    r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
    a = m.group(4)
    key = (r, g, b)
    if key == SHADOW_RGB:
        return "rgba(20, 20, 20, 0.06)"
    if key in RGB_MAP:
        nr, ng, nb = RGB_MAP[key]
    else:
        return m.group(0)
    if a is None:
        return "rgb(%d, %d, %d)" % (nr, ng, nb)
    return "rgba(%d, %d, %d, %s)" % (nr, ng, nb, a.strip())


def map_colors(css: str) -> str:
    css = re.sub(r"#([0-9a-fA-F]{3,8})\b", _hex_repl, css)
    css = re.sub(r"rgba?\(\s*([0-9]+)\s*,\s*([0-9]+)\s*,\s*([0-9]+)\s*(?:,\s*([0-9.]+)\s*)?\)", _rgba_repl, css)
    return css


def map_fonts(css: str) -> str:
    css = css.replace("'Hahmlet', serif", "'Noto Serif KR', 'Nanum Myeongjo', serif")
    css = css.replace("'Hahmlet',serif", "'Noto Serif KR', 'Nanum Myeongjo', serif")
    css = css.replace("'Hahmlet', serif;", "'Noto Serif KR', 'Nanum Myeongjo', serif;")
    css = css.replace("'JetBrains Mono', monospace", "'Pretendard', sans-serif")
    css = css.replace("'JetBrains Mono', 'Pretendard', monospace", "'Pretendard', sans-serif")
    css = css.replace("'Barlow Condensed', 'Pretendard', sans-serif", "'Pretendard', sans-serif")
    css = css.replace("'Barlow Condensed', sans-serif", "'Pretendard', sans-serif")
    css = css.replace("'Barlow Condensed',sans-serif", "'Pretendard', sans-serif")
    css = css.replace("'Hahmlet', serif", "'Noto Serif KR', 'Nanum Myeongjo', serif")
    return css


ROOT_BLOCK = """:root {
    color-scheme: light;
    --bg: #FFFFFF;
    --bg-2: #F9F8F6;
    --card: #FFFFFF;
    --card-2: #F9F8F6;
    --gold: #141414;
    --gold-2: #141414;
    --text: #141414;
    --text-2: #6E6A63;
    --muted: #6E6A63;
    --line: #E6E2DC;
    --line-2: #E6E2DC;
    --radius: 1px;
  }"""

HEAD_LINKS = ('<link rel="stylesheet" href="fonts/editorial-fonts.css">\n'
              '<link rel="stylesheet" href="editorial.css">\n')


def transform_big(name: str) -> bool:
    path = os.path.join(ROOT, name)
    s = open(path, encoding="utf-8").read()
    if 'editorial.css' in s:
        print("skip (already):", name)
        return False
    orig = s

    # 1) 메타: 다크 → 라이트
    s = s.replace('<meta name="color-scheme" content="dark">', '<meta name="color-scheme" content="light">')
    s = s.replace('<meta name="theme-color" content="#0A1422">', '<meta name="theme-color" content="#FFFFFF">')

    # 2) 스타일 블록 색·폰트 전환
    def style_sub(m):
        return m.group(1) + map_fonts(map_colors(m.group(2))) + m.group(3)

    s = re.sub(r"(<style[^>]*>)(.*?)(</style>)", style_sub, s, flags=re.S)

    # 3) :root 블록 교체
    s = re.sub(r":root\s*\{[^}]*\}\s*", ROOT_BLOCK + "\n", s, count=1)

    # 4) 브랜드 영문 서브 문구 (워드마크)
    s = s.replace('<span class="brand-sub">BUSAN DIRECT</span>', '<span class="brand-sub">FRIEND INTERIOR</span>')

    # 5) 헤드 끝에 폰트·테마 링크
    s = s.replace("</head>", HEAD_LINKS + "</head>", 1)

    # 6) index 첫 화면 재구성
    if name == "index.html":
        s = rebuild_index_first_screen(s)

    if s == orig:
        print("no change:", name)
        return False
    open(path, "w", encoding="utf-8").write(s)
    print("updated:", name)
    return True


NEW_FIRST_SCREEN = """  <!-- HERO — 01 에디토리얼 갤러리 (순백 · 매트 블랙 · 명조) -->
  <section class="hero hero-v2 ed-hero">
    <figure class="frame hero-frame" role="button" tabindex="0" aria-label="부산진구 범천동 서면6차 · 600각 그레이 포세린 욕실 크게 보기" data-full="img/s6-1.jpg" data-cap="부산진구 범천동 서면6차 아파트 · 욕실 전체 리모델링 (600각 그레이 포세린)">
      <picture><source type="image/webp" srcset="img/w/s6-1-400.webp 400w, img/w/s6-1-800.webp 800w" sizes="(max-width: 460px) 100vw, 340px"><img src="img/s6-1.jpg" data-webp="1" alt="부산진구 범천동 서면6차 아파트 600각 그레이 포세린 욕실 완공" loading="eager" width="1000" height="1333" fetchpriority="high"></picture>
      <figcaption class="frame-cap">
        <strong>범천동 서면6차 · 욕실 전체 리모델링</strong>
        <span>600각 그레이 포세린</span>
      </figcaption>
    </figure>

    <div class="hero-body">
      <p class="rule">BUSAN — BATHROOM REMODELING</p>
      <h1>부산 인테리어,<br><em>아파트·욕실</em> 리모델링</h1>

      <a class="price-line" href="#pick"><span class="pl-l">욕실 1칸 전체</span><span class="pl-r"><b>250만~800만 원</b><small>(부가세 포함)</small></span><span class="pl-go">조건 고르기 →</span></a>

      <div class="cta-pair">
        <a class="btn btn-call btn-hero" href="tel:010-3980-7566">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2Z"/></svg>
          <span class="bh-tx"><span class="bh-t">전화 상담</span><span class="bh-n num">010-3980-7566</span></span>
        </a>
        <a class="btn btn-sms js-sms" href="sms:010-3980-7566">사진 보내고 문자 상담</a>
      </div>
      <p class="hero-proof">오늘의집 ★4.8 · 실제 계약자 리뷰 58개 · 시공 하자 A/S 2년(방수 3년)</p>
    </div>
  </section>

  <!-- 01~04 인덱스 메뉴 (에디토리얼 갤러리) -->
  <section class="qmenu reveal in" id="quickmenu" aria-label="바로 찾기">
    <div class="qm-grid">
      <a class="qm" href="bathroom-full.html"><span class="no">01</span><span class="qm-b"><b>욕실 전체 리모델링</b></span><svg class="arr" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><path d="M2 8h12M9.5 3.5 14 8l-4.5 4.5"/></svg></a>
      <a class="qm" href="bathroom-part.html"><span class="no">02</span><span class="qm-b"><b>부분·도기 교체</b></span><svg class="arr" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><path d="M2 8h12M9.5 3.5 14 8l-4.5 4.5"/></svg></a>
      <a class="qm" href="cases.html"><span class="no">03</span><span class="qm-b"><b>시공사례 169현장</b></span><svg class="arr" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><path d="M2 8h12M9.5 3.5 14 8l-4.5 4.5"/></svg></a>
      <a class="qm" href="price.html"><span class="no">04</span><span class="qm-b"><b>도기·수전 정찰가</b></span><svg class="arr" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><path d="M2 8h12M9.5 3.5 14 8l-4.5 4.5"/></svg></a>
    </div>
    <a class="apt-line" href="busan-apartment.html" aria-label="아파트 전체 인테리어 올수리 안내 보기">아파트 전체 인테리어 · 올수리 안내 보기 →</a>
  </section>

"""


def rebuild_index_first_screen(s: str) -> str:
    a = s.find("  <!-- HERO -->")
    b = s.find("  <!-- 5S NOTICE: 공지·안내 목록 -->")
    if a < 0 or b < 0 or b <= a:
        raise SystemExit("index.html: HERO~NOTICE 구간을 찾지 못했습니다")
    return s[:a] + NEW_FIRST_SCREEN + s[b:]


# ---------------------------------------------------------------- 도구 3페이지
SMALL_CSS_COMMON = """
  *{box-sizing:border-box}
  html{background:#FFFFFF}
  body{margin:auto;max-width:980px;padding:0 5% 120px;color:#141414;background:#FFFFFF;font:16px/1.75 'Pretendard',-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo',sans-serif;word-break:keep-all;overflow-wrap:anywhere;-webkit-font-smoothing:antialiased;font-feature-settings:"tnum" 1}
  a{color:inherit;text-decoration:none}
  small{color:#6E6A63}
  header,nav,.row{display:flex;align-items:center;justify-content:space-between;gap:12px}
  header{padding:18px 0;border-bottom:1px solid #E6E2DC;font-weight:600}
  header a:first-child{font-family:'Noto Serif KR','Nanum Myeongjo',serif;font-size:18px;font-weight:600;letter-spacing:-0.015em}
  header a:last-child{font-size:13px;font-weight:500;color:#6E6A63}
  h1,h2{font-family:'Noto Serif KR','Nanum Myeongjo',serif;font-weight:500;line-height:1.3;letter-spacing:-0.02em;margin:.5em 0}
  h1{font-size:clamp(28px,5vw,42px)}
  h2{font-size:clamp(22px,4vw,28px)}
  p{color:#6E6A63;margin:12px 0 20px}
  p b{color:#141414}
  section{padding:32px 0;border-bottom:1px solid #E6E2DC}
  figure{margin:14px 0;flex:1;min-width:0}
  img{width:100%;display:block;border-radius:0}
  figcaption{font-size:13.5px;color:#6E6A63;margin-top:7px}
  .row{align-items:start}
  .row img{aspect-ratio:4/3;object-fit:cover}
  nav{position:fixed;bottom:0;left:0;width:100%;padding:10px 5% calc(10px + env(safe-area-inset-bottom));background:rgba(255,255,255,.97);border-top:1px solid #E6E2DC;justify-content:center;gap:8px;-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
  nav a,.go,button{display:inline-flex;align-items:center;justify-content:center;text-align:center;font:600 15px/1.4 'Pretendard',sans-serif;padding:12px 14px;border-radius:1px;background:#141414;color:#FFFFFF;text-decoration:none;border:1px solid #141414;cursor:pointer}
  nav a{flex:1;max-width:390px}
  nav a + a,button{background:#FFFFFF;color:#141414;border:1px solid #141414}
  label{display:block;margin:10px 0;font-size:13px;color:#6E6A63}
  select,textarea{width:100%;padding:12px;border-radius:1px;font:16px/1.6 'Pretendard',sans-serif;color:#141414;background:#FFFFFF;border:1px solid #E6E2DC}
  textarea{min-height:184px}
  footer{font-size:13.5px;margin:25px 0;color:#6E6A63;border-top:1px solid #E6E2DC;padding-top:16px}
  footer a{border-bottom:1px solid #E6E2DC}
  @media(max-width:420px){header{font-size:14px}nav a{font-size:14px;padding:12px 5px}}
  .fi-tabs{display:flex;gap:4px;overflow-x:auto;margin:8px 0 0;padding:0 0 2px;scrollbar-width:none;-webkit-overflow-scrolling:touch}
  .fi-tabs::-webkit-scrollbar{display:none}
  .fi-tabs a{flex:0 0 auto;display:inline-flex;align-items:center;min-height:44px;padding:0 12px;border:1px solid #E6E2DC;border-radius:1px;font-size:13px;font-weight:500;color:#6E6A63;text-decoration:none;white-space:nowrap;background:#FFFFFF}
  .fi-tabs a.on{color:#FFFFFF;background:#141414;border-color:#141414;font-weight:600}
"""

CONTRACT_CSS = """
  *{box-sizing:border-box}
  html{background:#FFFFFF}
  body{margin:0;background:#FFFFFF;color:#141414;font:16px/1.55 'Pretendard',-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo',sans-serif;-webkit-font-smoothing:antialiased}
  main{max-width:840px;margin:24px auto;padding:32px;background:#FFFFFF;border:1px solid #E6E2DC;border-radius:1px}
  .kicker{font-size:.78rem;font-weight:500;letter-spacing:.2em;text-transform:uppercase;color:#6E6A63}
  h1,h2{font-family:'Noto Serif KR','Nanum Myeongjo',serif;font-weight:500;letter-spacing:-0.02em}
  h1{font-size:clamp(28px,6vw,42px);line-height:1.25;margin:10px 0}
  .intro{white-space:pre-line;font-weight:500;color:#141414}
  .actions{display:flex;gap:8px;flex-wrap:wrap;margin:20px 0}
  .actions a{padding:12px 16px;text-decoration:none;border-radius:1px;background:#141414;color:#FFFFFF;border:1px solid #141414;font-weight:600;font-size:14px}
  .actions a.secondary{background:#FFFFFF;color:#141414;border:1px solid #141414}
  ol{list-style:none;padding:0;margin:0}
  li{padding:14px 0;border-top:1px solid #E6E2DC;break-inside:avoid}
  .row{display:flex;gap:12px;align-items:flex-start}
  .box{border:1px solid #141414;width:19px;height:19px;flex:0 0 19px;margin-top:5px;border-radius:0}
  h2{font-size:1.15rem;font-weight:600;margin:0}
  p{margin:4px 0;color:#141414}
  small{color:#6E6A63;font-size:.85rem}
  footer{margin-top:16px;border-top:1px solid #141414;padding-top:14px;font-size:.85rem;color:#6E6A63}
  footer p{color:#6E6A63}
  .brand{font-weight:600;color:#141414}
  a{color:#141414}
  .fi-tabs{display:flex;gap:4px;flex-wrap:wrap;margin:0 0 18px}
  .fi-tabs a{min-height:44px;display:inline-flex;align-items:center;padding:0 12px;border-radius:1px;border:1px solid #E6E2DC;color:#6E6A63;font-weight:500;font-size:.84rem;text-decoration:none;background:#FFFFFF;line-height:1.2}
  .fi-tabs a.on{background:#141414;border-color:#141414;color:#FFFFFF;font-weight:600}
  @media(max-width:560px){main{margin:0;padding:20px;border:0;border-top:1px solid #E6E2DC}}
  @page{size:A4;margin:10mm}
  @media print{
    body{background:#FFFFFF;font-size:10pt;line-height:1.36}
    main{margin:0;padding:0;max-width:none;border:0}
    h1{font-size:24pt;margin:4px 0}
    .kicker{font-size:9pt}
    .intro{font-size:10pt}
    .actions,.nav,.fi-tabs{display:none}
    li{padding:5px 0}
    h2{font-size:11pt}
    p{margin:2px 0}
    small{font-size:8.5pt}
    footer{font-size:8pt;margin-top:7px;padding-top:6px}
    .box{width:13px;height:13px;flex-basis:13px;margin-top:3px}
  }
"""


def transform_small(name: str) -> bool:
    path = os.path.join(ROOT, name)
    s = open(path, encoding="utf-8").read()
    if 'editorial-fonts.css' in s:
        print("skip (already):", name)
        return False
    css = CONTRACT_CSS if name == "contract-checklist.html" else SMALL_CSS_COMMON
    # 기존 <style> … </style> 한 개를 통째로 교체
    s2, n = re.subn(r"<style>.*?</style>", "<style>" + css + "</style>", s, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("style block not found: " + name)
    s = s2.replace("</head>", '<link rel="stylesheet" href="fonts/editorial-fonts.css">\n</head>', 1)
    open(path, "w", encoding="utf-8").write(s)
    print("updated (small):", name)
    return True


def main():
    for f in BIG:
        transform_big(f)
    for f in SMALL:
        transform_small(f)


if __name__ == "__main__":
    main()
