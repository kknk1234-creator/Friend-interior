#!/usr/bin/env python3
"""6단계: (1) 손가락 탭 타깃 44px 이상 보정 CSS 주입, (2) 시공사례 페이지에 '가격을 보는 방법' 안내 삽입.

- 멱등: 같은 표식(<!-- step6:tap --> / <!-- step6:price-guide -->)이 이미 있으면 건너뛴다.
- 대상: index.html price.html process.html bathroom-full.html bathroom-part.html cases.html cases-2~6.html
사용: python3 tools/step6_tap_price.py [--check]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["index.html", "price.html", "process.html", "bathroom-full.html", "bathroom-part.html"] + \
        ["cases.html"] + [f"cases-{i}.html" for i in range(2, 7)]

TAP_CSS = """  /* 6단계 — 손가락 탭 타깃 44px 이상 (WCAG 2.5.5 44px · 구글 권장 48px). 반올림 여유로 46px */
  .top-tel { min-height: 46px; }
  .jump a { min-height: 46px; min-width: 46px; display: inline-flex; align-items: center; justify-content: center; }
  .final-tel { min-height: 46px; }
  .btn-ghost { min-height: 46px; }
  .pkg-link { min-height: 46px; }
  .f-links { gap: 0 14px; }
  .f-links a { min-height: 46px; min-width: 46px; display: inline-flex; align-items: center; justify-content: center; padding: 0 2px;
    border-bottom: 0; text-decoration: underline; text-decoration-color: var(--line); text-underline-offset: 4px; }
  .po { min-height: 46px; }
  .pf-tab { min-height: 46px; display: inline-flex; align-items: center; }
  .bc-chip { min-height: 46px; }
  .bc-fields input, .bc-fields select { min-height: 46px; }
  .bc-qty button { width: 44px; height: 44px; }
  .pdt-step button { width: 44px; height: 44px; }
  .pdt-x { width: 44px; height: 44px; top: 9px; right: 9px; }
  .pdt-head .pdt-nm { padding-right: 46px; }
  .pdt-edit { display: inline-flex; align-items: center; min-height: 46px; }
  .pager { gap: 4px; }
  .pager a, .pager span { min-width: 46px; height: 46px; }
  /* 좁은 화면에서 페이지 번호 8개가 두 줄로 접히는 것을 막고 '이전 · 현재 · 다음'만 남긴다(현재 쪽 번호는 유지) */
  @media (max-width: 430px) {
    .pager { gap: 8px; }
    .pager a:not(.pager-nav):not([aria-current="page"]) { display: none; }
  }
  .case-page-nav a { min-height: 46px; display: inline-flex; align-items: center; justify-content: center; }
  .wf-note a { display: inline-flex; align-items: center; min-height: 46px; padding: 0 2px; }
  /* 문장 안 인라인 링크: 레이아웃은 그대로 두고 보이지 않는 44px 이상 터치 영역만 넓힌다 */
  .bc-note a, nav.pg-crumb a, .price-guide a { position: relative; }
  .bc-note a::after, nav.pg-crumb a::after, .price-guide a::after {
    content: ""; position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%);
    width: calc(100% + 12px); min-width: 46px; height: 46px; }
  /* 6단계 — 시공사례 ↔ 정찰가 안내 블록 */
  .price-guide { margin: 14px 0 4px; padding: 12px 13px; border: 1px solid var(--line);
    border-radius: var(--radius); background: rgba(216, 182, 127, 0.055); }
  .price-guide b { display: block; font-family: 'Barlow Condensed', 'Pretendard', sans-serif;
    font-size: 11px; font-weight: 600; letter-spacing: 0.16em; text-transform: uppercase; color: var(--gold); }
  .price-guide ul { margin: 7px 0 0; padding: 0; list-style: none; }
  .price-guide li { position: relative; padding-left: 9px; font-size: 11.6px; line-height: 1.62;
    color: var(--text-2); word-break: keep-all; }
  .price-guide li + li { margin-top: 5px; }
  .price-guide li::before { content: ""; position: absolute; left: 0; top: 0.68em; width: 3px; height: 3px;
    border-radius: 50%; background: var(--gold); opacity: .8; }
  .price-guide a { color: var(--gold); font-weight: 700; text-decoration: underline; text-underline-offset: 3px; }
"""

GUIDE = """
      <div class="price-guide" id="price-guide"><!-- step6:price-guide -->
        <b>가격을 보는 방법</b>
        <ul>
          <li>도기·수전 19종은 <a href="price.html">정찰가</a>에 설치 포함가(부가세 포함)로 공개합니다.</li>
          <li>욕실 전체 공사(철거·방수·타일·설비)는 면적과 철거 상태에 따라 달라 사례마다 금액을 적지 않습니다. 같은 사양이면 견적서에 적힌 금액 그대로 진행합니다.</li>
        </ul>
      </div>
"""


def patch_tap(path):
    html = open(path, encoding="utf-8").read()
    if "6단계 — 손가락 탭 타깃" in html:
        return "skip"
    if "</style>" not in html:
        return "no-style"
    # 첫 </style> 앞(마지막 규칙 뒤)에 삽입
    idx = html.rindex("</style>")
    html = html[:idx] + "\n" + TAP_CSS + html[idx:]
    open(path, "w", encoding="utf-8").write(html)
    return "ok"


def patch_guide(path):
    html = open(path, encoding="utf-8").read()
    if "step6:price-guide" in html:
        return "skip"
    m = re.search(r'(<p class="sec-lead">.*?</p>\s*\n)', html, re.S)
    if not m:
        return "no-anchor"
    html = html[:m.end()] + GUIDE + html[m.end():]
    open(path, "w", encoding="utf-8").write(html)
    return "ok"


def main():
    check = "--check" in sys.argv
    for name in PAGES:
        p = os.path.join(ROOT, name)
        if not os.path.exists(p):
            print(f"없음 {name}")
            continue
        if check:
            html = open(p, encoding="utf-8").read()
            print(f"{name}: tap={'y' if 'step6:tap' in html else 'n'} guide={'y' if 'step6:price-guide' in html else '-'}")
            continue
        t = patch_tap(p)
        g = patch_guide(p) if name.startswith("cases") else "-"
        print(f"{name}: tap={t} guide={g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
