#!/usr/bin/env python3
"""2차 성능 최적화 1단계: 구조 분리 스크립트 (1회성 빌드).

- index.html 인라인 <style>은 인라인 유지(외부 CSS는 실측 악화), JS는 app.js로 분리
- 인라인 <script> 3개 → app.js (defer)
- 방수 공정 사진 base64(308KB) → img/waterproof-process.jpg 참조로 교체
- 시공사례 167건 중 18건만 index.html에 남기고, 나머지는 cases*.html 정적 페이지로 분리
- 분야 필터(JS) → 페이지 간 정적 링크로 교체

실행: python3 tools/step2_structure.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SITE = "https://kknk1234-creator.github.io/Friend-interior/"
PHONE = "010-3980-7566"
PER_PAGE = 26

html = open("index.html", encoding="utf-8").read()

# ---------------------------------------------------------------- 1) CSS
m = re.search(r"<style>\n(.*?)\n</style>\n", html, re.S)
css = m.group(1)
# 실측 결과: 외부 styles.css는 Slow 3G에서 왕복 1회 추가로 FCP 4.8s→2.7s 악화(4x CPU 기준).
# CSS는 인라인 유지하고, 아래 추가 스타일을 같은 <style> 블록에 합쳐 넣는다.
HTML_HEAD_START = m.start()

# 페이지네이션·시공사례 목록용 스타일 추가
EXTRA_CSS = """
  /* ---------- 시공사례 정적 목록·페이지네이션 (2차) ---------- */
  .wf-note { display: flex; align-items: center; justify-content: space-between; gap: 10px;
    margin: 2px 0 14px; padding: 10px 12px; border: 1px solid var(--line); border-radius: var(--radius);
    background: rgba(216, 182, 127, 0.05); font-size: 11.5px; color: var(--text-2); line-height: 1.55; }
  .wf-note b { color: var(--gold); font-weight: 700; }
  .wf-note a { flex: 0 0 auto; color: var(--gold); font-weight: 700; white-space: nowrap;
    border-bottom: 1px solid var(--line); padding-bottom: 1px; }
  .wf a.wf-tab { text-decoration: none; }
  .wf a.wf-tab.on { pointer-events: default; }
  .g-cont { padding-top: 4px; }
  .g-cont h3 { font-size: 13.5px; }
  .pager { display: flex; flex-wrap: wrap; align-items: center; justify-content: center;
    gap: 6px; margin: 22px 0 6px; }
  .pager a, .pager span { min-width: 34px; height: 34px; padding: 0 9px; display: inline-flex;
    align-items: center; justify-content: center; font-size: 12.5px; color: var(--text-2);
    border: 1px solid var(--line-2); border-radius: var(--radius); }
  .pager a[aria-current="page"] { color: #0A1422; background: var(--gold); border-color: var(--gold); font-weight: 700; }
  .pager .pager-nav { color: var(--gold); border-color: var(--line); }
  .pager .pager-off { opacity: .35; }
  .page-count { text-align: center; margin-top: 10px; font-size: 11px; color: var(--muted); }
  .case-page-nav { display: flex; gap: 8px; margin-top: 18px; }
  .case-page-nav a { flex: 1; text-align: center; padding: 11px 8px; font-size: 12px;
    border: 1px solid var(--line); border-radius: var(--radius); color: var(--text-2); }
  .case-page-nav a.gold { color: var(--gold); border-color: rgba(216, 182, 127, .5); font-weight: 700; }
  picture { display: block; line-height: 0; }
"""
# 미사용 규칙 제거: 스타일 필터(.ws-tab/.ws-tabs/.ws-count)는 정적 분야 링크로 대체됨
css = css.replace(", .ws-tabs::-webkit-scrollbar", "")
_out = []
_skip = False
for _line in css.split(chr(10)):
    if _line.strip().startswith(('.ws-tabs', '.ws-tab', '.ws-count')):
        _skip = not _line.rstrip().endswith('}')
        continue
    if _skip:
        if _line.rstrip().endswith('}'):
            _skip = False
        continue
    _out.append(_line)
css = chr(10).join(_out)
assert ".ws-tab" not in css, "ws-tab 규칙 잔존"
CSS_EXTRA_MARK = "<style>\n" + css + EXTRA_CSS + "\n</style>\n"
html = html[:HTML_HEAD_START] + CSS_EXTRA_MARK + html[m.end():]

# ---------------------------------------------------------------- 2) base64 방수 사진
html = re.sub(r"    <script>/\* 사진 파일 80장 제한 대응.*?</script>\n", "", html, flags=re.S)
html = html.replace(
    '<figure class="water-fig" role="button" tabindex="0" aria-label="욕실 방수 공정 사진 크게 보기" data-cap="욕실 방수 공정 · 바탕 정리 후 도막방수">\n      <img alt="욕실 철거 후 방수 공정 사진" loading="lazy">',
    '<figure class="water-fig" role="button" tabindex="0" aria-label="욕실 방수 공정 사진 크게 보기" data-full="img/waterproof-process.jpg" data-cap="욕실 방수 공정 · 바탕 정리 후 도막방수">\n      <img src="img/waterproof-process.jpg" alt="욕실 철거 후 방수 공정 사진" loading="lazy" width="1000" height="1333">',
)
assert 'waterproof-process.jpg' in html, "방수 사진 교체 실패"

# ---------------------------------------------------------------- 3) JS → app.js
js_blocks = [
    ("  /* 공통: 문구 복사", "<script>\n"),
    ("(function () {\n  // award chip", "<script>\n"),
    ("(function () {\n  /* ---------- B2B 자재 견적 카트", "<script>\n"),
]
js_parts = []
for marker, _ in js_blocks:
    i = html.index(marker)
    start = html.rindex("<script>", 0, i)
    end = html.index("</script>", i) + len("</script>")
    js_parts.append(html[start + len("<script>"): end - len("</script>")].strip("\n"))
    html = html[:start] + "@@JS_SLOT@@" + html[end:]
assert html.count("@@JS_SLOT@@") == 3
html = html.replace("@@JS_SLOT@@", "")
js_all = "\n\n".join(js_parts)
# 미사용 코드 제거: 시공사례 클라이언트 필터(분야·스타일) → 정적 링크·페이지네이션으로 대체
js_all = re.sub(r"  // work field & style combined filter.*?\n  wsTabs\.forEach\(function \(b\) \{\n.*?\n  \}\);\n",
                "", js_all, flags=re.S)
assert "applyWorkFilter" not in js_all, "필터 코드 잔존"
open("app.js", "w", encoding="utf-8").write(
    "/* 프렌드인테리어 홈페이지 스크립트 (2차에서 index.html 인라인에서 분리) */\n" + js_all + "\n"
)
html = html.replace("</body>", '<script src="app.js" defer></script>\n</body>')

# ---------------------------------------------------------------- 4) 시공사례 분리
sec_start = html.index('  <section class="reveal" id="work">')
award = html.index("  <!-- AWARD -->")
sec_end = html.rindex("  </section>\n", sec_start, award) + len("  </section>\n")
section = html[sec_start:sec_end]
body_start = section.index('<div class="wf">')
body_end = section.rindex("  </section>")
head_html = section[:body_start]
groups_html = section[body_start:body_end]

# 4-1) 그룹 헤더 블록과 사례 목록 분리
chunks = groups_html.split('<div class="case-group"')
groups = []
for ch in chunks[1:]:
    g = re.search(r'data-g="([^"]+)"', ch).group(1)
    items = re.findall(r"<article class=\"case\">.*?</article>", ch, re.S)
    gh = re.search(r'(<div class="g-head">.*?</div>\s*</div>)', ch, re.S)
    groups.append({"g": g, "articles": items, "head": gh.group(1) if gh else "", "raw": ch})

total = sum(len(g["articles"]) for g in groups)
print("그룹:", [(g["g"], len(g["articles"])) for g in groups], "합계", total)
assert total == 167, total

# 4-2) index 대표 사례 선정 (분야별 앞쪽 현장)
FEATURED = {"interior": 2, "wet": 6, "dry": 6, "combo": 1, "commercial": 2, "etc": 1}
idx_groups, rest_groups = [], []
for g in groups:
    n = FEATURED.get(g["g"], 0)
    idx_groups.append({"g": g["g"], "head": g["head"], "articles": g["articles"][:n]})
    rest = g["articles"][n:]
    if rest:
        rest_groups.append({"g": g["g"], "head": g["head"], "articles": rest})
featured_total = sum(len(g["articles"]) for g in idx_groups)
print("index 대표", featured_total, "이동", sum(len(g["articles"]) for g in rest_groups))

# 4-3) 분야 링크용: 각 분야가 처음 나오는 페이지 계산 (cases.html = 1페이지)
pages = []          # [{"groups":[(g, head, articles, cont)]}]
cur = []
count = 0
for g in rest_groups:
    arts = g["articles"]
    i = 0
    while i < len(arts):
        room = PER_PAGE - count
        if room <= 0:
            pages.append(cur)
            cur, count = [], 0
            room = PER_PAGE
        take = arts[i: i + room]
        cur.append({"g": g["g"], "head": g["head"], "articles": take, "cont": i > 0})
        count += len(take)
        i += len(take)
        if count >= PER_PAGE:
            pages.append(cur)
            cur, count = [], 0
if cur:
    pages.append(cur)

first_page = {}
for pi, pg in enumerate(pages):
    for blk in pg:
        if blk["g"] not in first_page:
            first_page[blk["g"]] = pi
print("페이지 수", len(pages), "분야 첫 페이지", first_page)

FIELD_LABEL = {
    "all": ("전체", "167현장"),
    "interior": ("🏠 인테리어", None),
    "wet": ("💧 욕실(습식)", None),
    "dry": ("⚡ 욕실(건식)", None),
    "combo": ("🔀 욕실(복합)", None),
    "commercial": ("🏪 상가", None),
    "etc": ("🧱 베란다·현관", None),
}
counts = {g["g"]: len(g["articles"]) for g in groups}


def page_url(pi):
    return "cases.html" if pi == 0 else f"cases-{pi + 1}.html"


def field_nav(active="all"):
    out = ['      <div class="wf">', '        <div class="wf-tabs" role="group" aria-label="시공 분야 보기">']
    out.append(f'          <a class="wf-tab{" on" if active == "all" else ""}" href="cases.html"'
               f'{" aria-current=\"page\"" if active == "all" else ""}><span class="wf-t">전체</span><span class="wf-s">167현장</span></a>')
    for g in ["interior", "wet", "dry", "combo", "commercial", "etc"]:
        lbl = FIELD_LABEL[g][0]
        href = page_url(first_page[g]) + f"#g-{g}"
        cls = "wf-tab" + (" on" if active == g else "")
        out.append(f'          <a class="{cls}" href="{href}"><span class="wf-t">{lbl}</span>'
                   f'<span class="wf-s">{counts[g]}현장</span></a>')
    out.append("        </div>")
    out.append("      </div>")
    return "\n".join(out)


def render_group(blk, page_no):
    head = blk["head"]
    if blk["cont"]:
        g = blk["g"]
        head = (f'      <div class="g-head g-cont">\n'
                f'        <span class="g-ico" aria-hidden="true">↳</span>\n'
                f'        <div class="g-txt"><h3>{FIELD_LABEL[g][0].split(" ",1)[-1]} 이어서 '
                f'<span class="g-n">{len(blk["articles"])}</span></h3>'
                f'<p>앞 페이지에서 이어지는 현장입니다.</p></div>\n      </div>')
    if not blk["cont"]:
        anchor = f' id="g-{blk["g"]}"'
        head = head.replace('<div class="g-head">', f'<div class="g-head"{anchor}>', 1)
    return ('    <div class="case-group" data-g="%s">\n%s\n      <div class="cases">\n%s\n      </div>\n    </div>'
            % (blk["g"], head, "\n".join(blk["articles"])))


# 4-4) index의 #work 본문 재구성
idx_body = [field_nav("all"),
            '      <p class="wf-note"><span>최근 대표 시공 <b>18현장</b>만 먼저 보여드립니다. 전체 167현장은 목록에서 분야별로 보실 수 있습니다.</span><a href="cases.html">전체 167현장 보기 →</a></p>']
for g in idx_groups:
    if not g["articles"]:
        continue
    total_n = counts[g["g"]]
    shown_n = len(g["articles"])
    ghead = g["head"].replace(f'<span class="g-n">{total_n}</span>', f'<span class="g-n">{shown_n}</span>')
    ghead = re.sub(r"<p>", f"<p>전체 {total_n}현장 중 대표 {shown_n}현장입니다. ", ghead, count=1)
    idx_body.append('    <div class="case-group" data-g="%s">\n%s\n      <div class="cases">\n%s\n      </div>\n    </div>'
                    % (g["g"], ghead, "\n".join(g["articles"])))
idx_body.append('      <div class="case-page-nav"><a class="gold" href="cases.html">전체 167현장 보기</a>'
                '<a href="#quote">자재 견적 보기</a></div>')
new_section = head_html + "\n".join(idx_body) + "\n  </section>\n"
html = html[:sec_start] + new_section + html[sec_end:]

# 4-5) cases 페이지 생성 (index의 머리·꼬리 재사용)
HEAD = html[: html.index("</head>")]
HEAD = HEAD.replace('<link rel="canonical" href="https://kknk1234-creator.github.io/Friend-interior/">', "@@CANON@@")
HEAD = re.sub(r"<title>.*?</title>", "@@TITLE_TAG@@", HEAD, flags=re.S)
HEAD = re.sub(r'<meta name="description" content="[^"]*">', "@@DESC_TAG@@", HEAD)
HEAD = HEAD.replace('content="부산 욕실 리모델링 견적·정찰가 | 프렌드인테리어"', 'content="@@TITLE@@"')
HEAD = HEAD.replace('content="견적서에 적힌 금액, 그대로 받습니다. 도기·수전 정찰가 19종 공개, 실측·출장비 0원. 부산 16개 구·군·김해·양산 직영 시공."', 'content="@@DESC@@"')
HEAD = HEAD.replace('<meta property="og:url" content="https://kknk1234-creator.github.io/Friend-interior/">', '<meta property="og:url" content="@@OGURL@@">')
HEAD = HEAD.replace('<link rel="preload" as="image" href="img/hero.jpg" fetchpriority="high">', "")

TOPBAR = html[html.index('<header class="topbar">'): html.index("</header>") + len("</header>")]
FOOTER = html[html.index("  <footer>"): html.index("</footer>") + len("</footer>")]
BAR = html[html.index('<nav class="bar"'): html.index("</nav>", html.index('<nav class="bar"')) + len("</nav>")]


def extract_block(src, marker):
    """중첩 div가 있는 블록을 태그 깊이로 정확히 잘라낸다."""
    start = src.index(marker)
    tag = re.match(r"<(\w+)", src[start:]).group(1)
    depth = 0
    pos = start
    for m in re.finditer(rf"</?{tag}\b[^>]*>", src[start:]):
        token = m.group(0)
        if token.startswith("</"):
            depth -= 1
            if depth == 0:
                pos = start + m.end()
                break
        elif not token.endswith("/>"):
            depth += 1
    return src[start:pos]


LB = extract_block(html, '<div class="lb" id="lb"')
SHEET = extract_block(html, '<div class="sheet" id="smsSheet"')


def build_case_page(pi):
    blk = pages[pi]
    n_from = sum(len(b["articles"]) for pg in pages[:pi] for b in pg) + featured_total + 1
    n_to = n_from + sum(len(b["articles"]) for b in blk) - 1
    title = f"부산 욕실 시공사례 {n_from}~{n_to}번째 현장 ({pi + 1}/{len(pages)}페이지) | 프렌드인테리어"
    desc = (f"부산·김해·양산 욕실 리모델링 실제 시공사례 {n_from}~{n_to}번째 현장 모음. "
            f"습식 타일·한샘 바스 건식·복합 시공 현장을 사진과 공정 설명으로 확인하세요. 전체 167현장.")
    head = (HEAD.replace("@@TITLE_TAG@@", f"<title>{title}</title>")
                .replace("@@DESC_TAG@@", f'<meta name="description" content="{desc}">')
                .replace("@@TITLE@@", title)
                .replace("@@DESC@@", desc)
                .replace("@@OGURL@@", SITE + page_url(pi))
                .replace("@@CANON@@", f'<link rel="canonical" href="{SITE}{page_url(pi)}">'))
    prev_link = (f'<link rel="prev" href="{SITE}{page_url(pi - 1)}">' if pi > 0 else "")
    next_link = (f'<link rel="next" href="{SITE}{page_url(pi + 1)}">' if pi + 1 < len(pages) else "")
    head = head + prev_link + next_link + "</head>"
    # 목록 페이지에는 index 전용 FAQ 구조화 데이터를 넣지 않는다
    head = re.sub(r'<script type="application/ld\+json">\s*\{\s*"@context".*?"@type": "FAQPage".*?</script>\n?', "", head, flags=re.S)

    pager = ['      <nav class="pager" aria-label="시공사례 페이지">']
    pager.append(f'        <a class="pager-nav{" pager-off" if pi == 0 else ""}" href="{page_url(max(0, pi - 1))}" '
                 f'{"aria-disabled=\"true\"" if pi == 0 else ""}>이전</a>')
    for i in range(len(pages)):
        cur = ' aria-current="page"' if i == pi else ""
        pager.append(f'        <a href="{page_url(i)}"{cur}>{i + 1}</a>')
    pager.append(f'        <a class="pager-nav{" pager-off" if pi == len(pages) - 1 else ""}" '
                 f'href="{page_url(min(len(pages) - 1, pi + 1))}" '
                 f'{"aria-disabled=\"true\"" if pi == len(pages) - 1 else ""}>다음</a>')
    pager.append("      </nav>")
    pager = "\n".join(pager)

    body = f"""{head}
<body>

{TOPBAR}

<main class="wrap">

  <section class="reveal in" id="work">
    <div class="sec-head">
      <span class="lbl">06 — Work</span>
      <h2>시공사례 <span>전체 167현장</span></h2>
      <p class="sec-lead">타일·방수로 제대로 하는 습식, 하루 한 칸에 끝내는 한샘 바스 건식. 같은 팀이 두 분야를 모두 시공합니다. 이 페이지는 {n_from}~{n_to}번째 현장입니다.</p>
    </div>

{field_nav("all")}

{pager}
      <p class="page-count">{pi + 1} / {len(pages)}페이지 · 이 페이지 {sum(len(b["articles"]) for b in blk)}현장</p>

{chr(10).join(render_group(b, pi) for b in blk)}

{pager}

    <div class="case-page-nav">
      <a class="gold" href="index.html">홈으로</a>
      <a href="index.html#price">도기·수전 정찰가</a>
    </div>
  </section>

</main>

{FOOTER}

{BAR}

{LB}

{SHEET}

<script src="app.js" defer></script>
</body>
</html>
"""
    return body


for pi in range(len(pages)):
    open(page_url(pi), "w", encoding="utf-8").write(build_case_page(pi))

open("index.html", "w", encoding="utf-8").write(html)
print("완료: index.html", os.path.getsize("index.html"),
      "app.js", os.path.getsize("app.js"), "cases", len(pages))
