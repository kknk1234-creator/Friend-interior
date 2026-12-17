#!/usr/bin/env python3
"""4차 SEO 구조 개편: 고객 가치 기반 정적 페이지 4종 생성 + index 내부 링크.

생성: bathroom-full.html / bathroom-part.html / price.html / process.html
      (cases.html 은 2차에서 생성된 시공사례 목록이 그대로 사용됨)
각 페이지: 고유 <title>·meta description·canonical·h1, index와 상호 링크, 같은 CSS/스크립트.
실행: python3 tools/step4_pages.py  (index.html 이 최종 상태일 때 실행)
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SITE = "https://kknk1234-creator.github.io/Friend-interior/"
PHONE = "010-3980-7566"
TODAY = "2026-12-17"

index = open("index.html", encoding="utf-8").read()

# 공통 조각: head 템플릿, 상단바, 푸터, 하단 상담바, 문자 시트, 라이트박스
HEAD = index[: index.index("</head>")]
HEAD = HEAD.replace(
    '<link rel="canonical" href="https://kknk1234-creator.github.io/Friend-interior/">',
    "@@CANON@@")
HEAD = re.sub(r"<title>.*?</title>", "@@TITLE_TAG@@", HEAD, flags=re.S)
HEAD = re.sub(r'<meta name="description" content="[^"]*">', "@@DESC_TAG@@", HEAD)
HEAD = HEAD.replace('content="부산 욕실 리모델링 견적·정찰가 | 프렌드인테리어"', 'content="@@TITLE@@"')
HEAD = HEAD.replace(
    'content="견적서에 적힌 금액, 그대로 받습니다. 도기·수전 정찰가 19종 공개, 실측·출장비 0원. 부산 16개 구·군·김해·양산 직영 시공."',
    'content="@@DESC@@"')
HEAD = HEAD.replace(
    '<link rel="preload" as="image" href="img/w/hero-800.webp" imagesrcset="img/w/hero-400.webp 400w, img/w/hero-800.webp 800w" imagesizes="(max-width: 460px) 100vw, 390px" type="image/webp" fetchpriority="high">',
    "")
HEAD = HEAD.replace(
    '<link rel="apple-touch-icon" href="https://kknk1234-creator.github.io/Friend-interior/img/hero.jpg">',
    '<link rel="apple-touch-icon" href="https://kknk1234-creator.github.io/Friend-interior/img/hero.jpg">')


def block(marker, tag):
    start = index.index(marker)
    depth = 0
    for m in re.finditer(rf"</?{tag}\b[^>]*>", index[start:]):
        t = m.group(0)
        if t.startswith("</"):
            depth -= 1
            if depth == 0:
                return index[start:start + m.end()]
        elif not t.endswith("/>"):
            depth += 1
    raise ValueError(marker)


TOPBAR = block('<header class="topbar">', "header")
FOOTER = block("<footer>", "footer")
BAR = block('<nav class="bar"', "nav")
SHEET = block('<div class="sheet" id="smsSheet"', "div")
LB = block('<div class="lb" id="lb"', "div")

# 정찰가 데이터(19종)
PD = json.loads(re.search(r'<script type="application/json" id="pdtData">(.*?)</script>', index, re.S).group(1))
ORDER = ["vigo-vc1500", "vigo-vc7200", "hsb-wb3000", "hsb-hsb600", "dl-cc724", "dl-cc735", "dl-cc282", "as-wave",
         "hsb-pb166", "dl-cl359", "as-flat",
         "dl-6a10", "dl-l2310", "as-fa1614", "dl-yb6a13", "dl-nera", "as-fb2615", "hsb-cello", "common-gun"]


def won(n):
    return f"{n:,}"


def price_table(cat_filter=None):
    rows = []
    for pid in ORDER:
        d = PD[pid]
        if cat_filter and cat_filter not in d["ty"] and cat_filter not in d["k1"]:
            continue
        rows.append(
            f'<tr><td><b>{d["br"]}</b><br>{d["nm"]}</td><td class="num">{won(d["v1"])}원</td>'
            f'<td class="num">{won(d["v2"])}원</td></tr>')
    return "\n".join(rows)


CSS_EXTRA = """
  /* ---------- 4차: 서비스 안내 정적 페이지 ---------- */
  .pg-crumb { display: flex; align-items: center; gap: 6px; margin: 2px 0 12px;
    font-size: 11.5px; color: var(--muted); }
  .pg-crumb a { color: var(--gold); border-bottom: 1px solid var(--line); padding-bottom: 1px; }
  .pg-hero { padding: 6px 0 4px; }
  .pg-hero h1 { font-size: 27px; }
  .pg-hero .rule { margin-bottom: 12px; }
  .pg-sec { margin-top: 34px; padding-top: 22px; border-top: 1px solid var(--line-2); }
  .pg-sec:first-of-type { border-top: 0; }
  .pg-sec h2 { font-size: 20px; }
  .pg-sec h3 { margin-top: 18px; font-size: 15.5px; font-weight: 700; letter-spacing: -0.02em; }
  .pg-sec p { margin-top: 8px; font-size: 13.2px; color: var(--text-2); line-height: 1.72; word-break: keep-all; }
  .pg-sec p b { color: var(--text); font-weight: 700; }
  .pg-sec ul { margin-top: 8px; padding-left: 0; list-style: none; display: grid; gap: 6px; }
  .pg-sec ul li { position: relative; padding-left: 13px; font-size: 12.8px; color: var(--text-2); line-height: 1.66; word-break: keep-all; }
  .pg-sec ul li::before { content: ""; position: absolute; left: 0; top: 8px; width: 5px; height: 5px;
    border: 1px solid var(--gold); border-radius: 50%; opacity: .8; }
  .pg-table { width: 100%; margin-top: 12px; border-collapse: collapse; font-size: 12.2px; }
  .pg-table th, .pg-table td { padding: 9px 8px; border-bottom: 1px solid var(--line-2); text-align: left;
    vertical-align: top; line-height: 1.55; word-break: keep-all; }
  .pg-table th { font-size: 10.5px; letter-spacing: .04em; color: var(--gold); font-weight: 700; background: rgba(216,182,127,.05); }
  .pg-table td b { color: var(--text); }
  .pg-table .num { font-family: 'JetBrains Mono', monospace; white-space: nowrap; color: var(--gold); }
  .pg-links { display: grid; gap: 8px; margin-top: 14px; }
  .pg-links a { display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 12px 13px; border: 1px solid var(--line); border-radius: var(--radius);
    font-size: 13px; color: var(--text); background: rgba(255,255,255,.02); }
  .pg-links a span.k { font-size: 10px; letter-spacing: .16em; color: var(--gold); text-transform: uppercase; }
  .pg-links a b { font-weight: 700; }
  .pg-note { margin-top: 14px; padding-left: 11px; border-left: 2px solid rgba(216,182,127,.34);
    font-size: 11.8px; color: var(--muted); line-height: 1.7; word-break: keep-all; }
  .pg-cta { display: grid; gap: 8px; margin-top: 18px; }
  .index-services { display: grid; gap: 8px; margin-top: 12px; }
  .index-services a { display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 13px 14px; border: 1px solid var(--line); border-radius: var(--radius);
    background: rgba(216, 182, 127, 0.045); font-size: 13px; }
  .index-services a b { font-weight: 700; }
  .index-services a i { font-style: normal; font-size: 11px; color: var(--muted); }
"""


def page(fname, title, desc, hero_lbl, h1_html, body_html, extra_head="", crumb="안내"):
    head = (HEAD.replace("@@TITLE_TAG@@", f"<title>{title}</title>")
                .replace("@@DESC_TAG@@", f'<meta name="description" content="{desc}">')
                .replace("@@TITLE@@", title)
                .replace("@@DESC@@", desc)
                .replace("@@CANON@@", f'<link rel="canonical" href="{SITE}{fname}">'))
    head = head.replace('<meta property="og:url" content="https://kknk1234-creator.github.io/Friend-interior/">',
                        f'<meta property="og:url" content="{SITE}{fname}">')
    head = head + extra_head + "</head>"
    head = head.replace("<style>", "<style>", 1)
    html = f"""{head}
<body>

{TOPBAR}

<main class="wrap">

  <nav class="pg-crumb" aria-label="현재 위치"><a href="index.html">홈</a><span>·</span><span>부산 욕실 리모델링</span><span>·</span><b>{crumb}</b></nav>

  <section class="pg-hero">
    <p class="rule">{hero_lbl}</p>
    <h1>{h1_html}</h1>
  </section>

{body_html}

  <section class="pg-sec">
    <div class="pg-cta">
      <a class="btn btn-call" href="tel:{PHONE}">전화로 상담 · {PHONE}</a>
      <button class="btn btn-sms js-sms" type="button">사진 보내고 문자 상담</button>
    </div>
    <p class="pg-note">실측·출장비는 받지 않습니다. 금액과 일정은 현장 실측 후 항목별 견적서로 확정하며, 확정된 견적 범위 밖의 추가 공사는 사진과 비용을 먼저 안내하고 동의를 받은 뒤 진행합니다.</p>
  </section>

</main>

{FOOTER}

{BAR}

{LB}

{SHEET}

<script src="app.js" defer></script>
<script src="analytics.js" defer></script>
</body>
</html>
"""
    # 페이지 전용 CSS를 인라인 <style> 끝에 덧붙인다
    html = html.replace("</style>", CSS_EXTRA + "\n</style>", 1)
    open(fname, "w", encoding="utf-8").write(html)
    print("written", fname, os.path.getsize(fname))


NAV_LINKS = f"""
    <div class="pg-links">
      <a href="bathroom-full.html"><span><b>욕실 전체 리모델링</b><br><i style="font-style:normal;color:var(--muted);font-size:11.5px;">철거·방수·타일·도기까지 한 번에</i></span><span class="k">보기 →</span></a>
      <a href="bathroom-part.html"><span><b>욕실 부분 교체</b><br><i style="font-style:normal;color:var(--muted);font-size:11.5px;">도기·수전·타일 부분만 바꾸기</i></span><span class="k">보기 →</span></a>
      <a href="price.html"><span><b>도기·수전 정찰가 19종</b><br><i style="font-style:normal;color:var(--muted);font-size:11.5px;">설치 포함가·자재만 가격 공개</i></span><span class="k">보기 →</span></a>
      <a href="cases.html"><span><b>실제 시공사례 167현장</b><br><i style="font-style:normal;color:var(--muted);font-size:11.5px;">부산·김해·양산 현장 사진</i></span><span class="k">보기 →</span></a>
      <a href="process.html"><span><b>시공 절차와 A/S</b><br><i style="font-style:normal;color:var(--muted);font-size:11.5px;">5단계 공정·방수 6단계·하자 처리</i></span><span class="k">보기 →</span></a>
    </div>
"""

# ---------------------------------------------------------------- 욕실 전체 리모델링
full_body = f"""
  <section class="pg-sec">
    <h2>전체 리모델링은 <span>어디까지</span> 바뀌나</h2>
    <p>욕실 전체 리모델링은 기존 타일·도기를 모두 철거하고 바닥과 벽을 다시 만드는 작업입니다. 부산에서 저희가 하는 범위는 <b>철거 → 폐기물 반출 → 도막·미장 2겹 방수 → 타일 시공 → 도기·수전 설치 → 줄눈·실리콘 마감 → 검수</b>까지이고, 중간에 다른 업체가 들어오지 않습니다.</p>
    <ul>
      <li>철거·폐기물 반출·양생까지 포함 (별도 반출비 없음)</li>
      <li>방수는 수용성 아스팔트 도막 1차 + 미장 2차, 모서리·배수구 보강 포함</li>
      <li>도기·수전은 정찰가 19종 중에서 고르시면 설치·철거·기존 제품 수거까지 포함</li>
      <li>줄눈은 케라폭시(포세린·대형 타일) 또는 국산 줄눈으로 마감</li>
    </ul>
  </section>

  <section class="pg-sec">
    <h2>사양 세 가지 — <span>같은 팀</span>이 시공합니다</h2>
    <table class="pg-table">
      <tr><th>사양</th><th>바닥·벽</th><th>기간</th><th>이런 경우</th></tr>
      <tr><td><b>표준 습식</b></td><td>300×600 국산 타일, 2겹 방수</td><td>3~4일</td><td>예산을 지키면서 오래 쓰려는 경우</td></tr>
      <tr><td><b>대형 타일</b></td><td>600각·900각, 평탄클립·케라폭시 줄눈</td><td>4~5일</td><td>이음새를 줄이고 넓어 보이게 하려는 경우</td></tr>
      <tr><td><b>600×1200 포세린</b></td><td>대형 포세린, 정밀 졸리컷, 매립·간접조명</td><td>5~6일</td><td>호텔식 마감과 조명까지 원하는 경우</td></tr>
    </table>
    <p>기간은 욕실 1칸·철거 포함 기준입니다. 배관 이동이나 구조 변경이 들어가면 늘어납니다. 정확한 금액은 면적·타일 등급·조명 수량을 보고 견적서로 확정하며, 실측과 출장비는 받지 않습니다.</p>
    <p class="pg-note">건식(한샘 바스 판넬)을 원하시면 별도로 안내드립니다. 건식은 타일 철거와 양생 대기 없이 하루에 마감하는 방식이고, 습식과 건식을 섞은 복합 시공(벽 판넬 + 바닥 타일)도 합니다.</p>
  </section>

  <section class="pg-sec">
    <h2>계약 전에 <span>확인하실 것</span></h2>
    <ul>
      <li>철거 후 기존 배관 누수·구조 결함이 나오면 견적 범위 밖 공사입니다. 사진과 비용을 먼저 안내하고 서면(문자·카톡) 동의를 받은 뒤 진행합니다.</li>
      <li>욕조 철거·젠다이 설치·배관 이동은 사전 협의 항목입니다.</li>
      <li>A/S는 시공 하자 기준 <b>방수 3년, 그 외 2년</b>입니다. 제품 본체는 제조사 A/S 기간을 따르고 접수는 저희가 대행합니다.</li>
    </ul>
    <div class="pg-links">
      <a href="price.html"><span><b>도기·수전 정찰가 19종 보기</b></span><span class="k">가격 →</span></a>
      <a href="cases.html"><span><b>실제 시공사례 167현장</b></span><span class="k">사례 →</span></a>
      <a href="process.html"><span><b>시공 절차와 A/S 안내</b></span><span class="k">절차 →</span></a>
    </div>
  </section>
"""
page("bathroom-full.html",
     "부산 욕실 리모델링 전체 교체 | 철거·방수·타일 시공 · 프렌드인테리어",
     "부산 욕실 리모델링 전체 교체. 철거·폐기물·2겹 방수·타일·도기·수전까지 대표 직영 시공. 표준 습식·대형 타일·600×1200 포세린 사양과 기간, 계약 전 확인사항, A/S 기준 안내. 실측·출장비 없음.",
     "부산 욕실 리모델링 · 전체 교체",
     "부산 욕실 리모델링,<br>철거부터 <em>마감까지</em><br>한 팀이 합니다",
     full_body,
     '<link rel="alternate" hreflang="ko" href="' + SITE + 'bathroom-full.html">',
     crumb="전체 리모델링")

# ---------------------------------------------------------------- 욕실 부분 교체
part_body = f"""
  <section class="pg-sec">
    <h2>전체를 뜯지 않고 <span>되는 것</span>부터</h2>
    <p>욕실이 전체적으로 낡은 게 아니라 <b>도기·수전만</b> 문제이거나, <b>타일 일부만</b> 깨졌다면 전체 리모델링을 하지 않아도 됩니다. 저희가 부분으로 처리하는 범위는 아래와 같습니다.</p>
    <table class="pg-table">
      <tr><th>작업</th><th>범위</th><th>시간</th></tr>
      <tr><td><b>양변기 교체</b></td><td>철거·기존 도기 수거·폐기·볼탑·플렉시블·앵글밸브·실리콘 마감 포함</td><td>1~2시간</td></tr>
      <tr><td><b>세면기 교체</b></td><td>반다리·일체형 세면기, 수전 포함 설치</td><td>2~3시간</td></tr>
      <tr><td><b>수전 교체</b></td><td>세면수전·샤워수전, 기존 수전 탈거 포함</td><td>1시간 안팎</td></tr>
      <tr><td><b>타일 부분 보수</b></td><td>깨지거나 들뜬 타일만 같은 톤으로 교체 (남은 타일 확인 필요)</td><td>반나절~1일</td></tr>
      <tr><td><b>샤워부스·파티션</b></td><td>기존 철거 후 신규 설치, 실리콘 마감</td><td>2~4시간</td></tr>
    </table>
    <p class="pg-note">부분 교체는 배관 상태에 따라 시간이 달라집니다. 배관 위치 이전·추가 배관·타일 철거가 필요하면 전체 공사에 준하는 작업이 되므로 실측 후 견적서로 확정합니다.</p>
  </section>

  <section class="pg-sec">
    <h2>부분 교체 <span>가격 기준</span></h2>
    <p>도기·수전은 정찰가 19종으로 금액을 미리 공개합니다. 아래는 대표 모델이고, <b>설치 포함가</b>에는 철거·수거·폐기·부속·실리콘 마감·시공비가 모두 들어 있습니다. 자재만 필요하시면 부산 전 지역 배송비 없이 보내드립니다(기존 도기 수거는 미포함).</p>
    <table class="pg-table">
      <tr><th>제품</th><th>설치 포함</th><th>자재만</th></tr>
      {price_table()}
    </table>
    <div class="pg-links">
      <a href="price.html"><span><b>정찰가 19종 전체와 제품 설명 보기</b></span><span class="k">가격 →</span></a>
      <a href="bathroom-full.html"><span><b>전체 리모델링이 나은 경우</b></span><span class="k">비교 →</span></a>
    </div>
  </section>

  <section class="pg-sec">
    <h2>부분 교체로 <span>안 되는 경우</span></h2>
    <ul>
      <li>방수층이 상해서 아래집에 누수가 보이는 경우 — 타일과 방수를 다시 해야 합니다.</li>
      <li>배관이 노후해 물이 새거나 녹물이 나오는 경우 — 배관 교체가 함께 들어갑니다.</li>
      <li>타일 들뜸이 넓게 퍼진 경우 — 부분 보수로는 같은 하자가 반복됩니다.</li>
      <li>욕조를 없애고 샤워부스로 바꾸는 경우 — 바닥 구배와 방수를 다시 잡아야 합니다.</li>
    </ul>
    <p>현장 사진 몇 장만 문자로 보내주시면 부분으로 되는지, 전체로 가야 하는지 먼저 답해 드립니다. 안 되는 건 안 된다고 말씀드립니다.</p>
  </section>
"""
page("bathroom-part.html",
     "부산 욕실 부분 교체 | 양변기·세면기·수전 교체 가격 · 프렌드인테리어",
     "부산 욕실 부분 교체. 양변기·세면기·수전 교체는 1~3시간, 철거·수거·폐기·부속·실리콘 마감 포함 정찰가 공개. 타일 부분 보수·샤워부스 교체 범위와 부분으로 안 되는 경우 안내.",
     "부산 욕실 리모델링 · 부분 교체",
     "부산 욕실, 전체를 뜯지 않고<br><em>필요한 것만</em><br>바꿉니다",
     part_body, crumb="부분 교체")

# ---------------------------------------------------------------- 정찰가
price_body = f"""
  <section class="pg-sec">
    <h2>도기·수전 <span>정찰가 19종</span></h2>
    <p>온라인몰은 자재값만 표시합니다. 배송비·부속·철거·설치까지 더하면 아래 설치 포함가가 더 싼 경우가 많습니다. 표시 금액은 부가세 포함입니다.</p>
    <table class="pg-table">
      <tr><th>제품</th><th>설치 포함</th><th>자재만</th></tr>
      {price_table()}
    </table>
    <p class="pg-note">규격·구성은 제조사 공식 카탈로그 기준입니다. 출고 사양은 입고 시점에 따라 달라질 수 있어 주문 전 확인해 드립니다. 배관 위치 이전·추가 배관·타일 철거가 필요한 경우에는 금액이 달라지며, 실측 후 견적서로 확정합니다.</p>
  </section>

  <section class="pg-sec">
    <h2>설치 포함가에 <span>들어 있는 것</span></h2>
    <ul>
      <li>기존 도기·수전 탈거와 수거·폐기</li>
      <li>볼탑·플렉시블·앵글밸브 등 부속</li>
      <li>실리콘 마감과 시공비 (1대 기준 1~2시간)</li>
      <li>기존 비데는 탈거·분해 세척 후 재사용 가능</li>
    </ul>
    <h3>자재만 구매하실 때</h3>
    <ul>
      <li>부산 전 지역 배송비 없음 (저희 차로 직접 배송)</li>
      <li>기존 도기 수거는 포함되지 않습니다</li>
      <li>부산 외 지역은 운임을 따로 안내드립니다</li>
      <li>세금계산서 발행 가능 (사업자 거래)</li>
    </ul>
  </section>

  <section class="pg-sec">
    <h2>어떤 제품을 <span>고를까</span></h2>
    <table class="pg-table">
      <tr><th>상황</th><th>권하는 기준</th></tr>
      <tr><td>예산을 가장 아끼려면</td><td>VIGO 치마형 투피스 — 설치 포함 30만원대, 기본 구조에 충실</td></tr>
      <tr><td>청소가 편한 쪽</td><td>림리스(테두리 없는) 치마형 — 대림 CC-735 등</td></tr>
      <tr><td>공간이 좁다면</td><td>반다리 일체형 세면기 — 하부가 비어 있어 넓어 보입니다</td></tr>
      <tr><td>수전을 오래 쓰려면</td><td>무광 니켈·사틴 마감은 물때가 덜 보이지만 관리 방식은 크롬과 같습니다</td></tr>
    </table>
    <div class="pg-links">
      <a href="index.html#price"><span><b>사진과 상세 설명으로 고르기</b></span><span class="k">상세 →</span></a>
      <a href="bathroom-part.html"><span><b>부분 교체 범위와 시간</b></span><span class="k">안내 →</span></a>
    </div>
  </section>
"""
page("price.html",
     "부산 도기·수전 정찰가 19종 | 양변기·세면기 교체 가격 · 프렌드인테리어",
     "부산 욕실 도기·수전 정찰가 19종 공개. 양변기 설치 포함 30만원대부터, 철거·수거·폐기·부속·실리콘 마감 포함. 자재만 구매 시 부산 전 지역 배송비 없음. 부가세 포함 금액.",
     "부산 도기·수전 정찰가",
     "부산 도기·수전<br><em>정찰가</em> 19종을<br>그대로 공개합니다",
     price_body, crumb="도기·수전 정찰가")

# ---------------------------------------------------------------- 절차·A/S
process_body = f"""
  <section class="pg-sec">
    <h2>계약하고 나서 <span>다섯 단계</span></h2>
    <table class="pg-table">
      <tr><th>단계</th><th>고객님이 하실 일</th><th>저희가 할 일</th></tr>
      <tr><td><b>01 상담</b></td><td>지역과 원하는 작업을 문자·전화로 알려주세요 (사진 한 장이면 충분)</td><td>가능 범위와 금액대를 바로 회신. 안 되는 건 안 된다고 말씀드립니다</td></tr>
      <tr><td><b>02 실측</b></td><td>방문 가능한 시간만 알려주세요</td><td>대표가 직접 방문해 칸수·배수 위치·철거 범위·배관 상태 확인 (실측·출장비 없음)</td></tr>
      <tr><td><b>03 견적</b></td><td>빠진 항목이나 바꾸고 싶은 자재 확인</td><td>자재·공정·기간을 항목별로 적은 견적서. 확정 범위 안에서는 추가 청구 없음</td></tr>
      <tr><td><b>04 시공</b></td><td>화장실을 쓰기 어려운 시간대만 알려주세요</td><td>09:00~16:30 작업, 3중 보양·진공 집진·매일 청소·폐기물 반출</td></tr>
      <tr><td><b>05 검수·A/S</b></td><td>마감 상태를 함께 확인 (기울기·줄눈·배수)</td><td>줄눈·실리콘·배수 확인 후 인계, 하자 접수는 대표가 직접 처리</td></tr>
    </table>
  </section>

  <section class="pg-sec">
    <h2>새는 욕실은 <span>방수</span>에서 갈립니다</h2>
    <p>철거하고 나면 아무도 다시 못 보는 부분입니다. 저희는 방수를 다음 순서로 합니다.</p>
    <ul>
      <li>바탕 정리 — 철거 후 남은 모르타르·먼지 제거</li>
      <li>모서리·배수구 보강 — 취약부 먼저 보강</li>
      <li>수용성 아스팔트 도막방수 1차</li>
      <li>미장방수 2차</li>
      <li>경화 후 담수 테스트로 누수 확인</li>
      <li>타일 시공 전 바탕 정리</li>
    </ul>
  </section>

  <section class="pg-sec">
    <h2>A/S — <span>무엇이</span> 무상인가</h2>
    <table class="pg-table">
      <tr><th>공종</th><th>무상 A/S</th><th>기준</th></tr>
      <tr><td><b>방수</b> (욕실 바닥·벽)</td><td>3년</td><td>건설산업기본법 시행령 별표4의 법정 기준과 동일</td></tr>
      <tr><td><b>급배수·설비</b> (배관·수전·도기 설치)</td><td>2년</td><td>법정 기준과 동일</td></tr>
      <tr><td><b>타일·도배·도장·마루·장판·전기·조명</b></td><td>2년</td><td>법정 기준(1년)보다 1년 길게</td></tr>
      <tr><td><b>제조사 제품</b> (도기·수전·조명·환풍기 본체)</td><td>제조사 A/S 기간</td><td>제조사가 처리하며 저희가 접수를 대행</td></tr>
    </table>
    <p>무상 범위는 하자 부위의 보수입니다. 하자 부위를 다시 하기 위한 철거·재시공은 포함되지만, 하자와 무관한 부분의 교체·변경은 포함되지 않습니다. 법정 하자담보책임기간보다 짧게 정하지 않습니다.</p>
    <h3>무상에서 빠지는 것</h3>
    <ul>
      <li>소모품 — 실리콘·코킹·줄눈 보수·전구·패킹·필터·호스</li>
      <li>사용자 과실 — 충격·찍힘·긁힘·이염·곰팡이·결로·임의 분해·개조</li>
      <li>기존 설비 — 기존 급수관 누수·배수관 막힘·노후 배관·기존 방수층</li>
      <li>외부 요인 — 윗집·옆집 누수, 건물 구조 변형, 자연재해</li>
      <li>경미 하자 — 허용 기준 이내의 색차·미세 균열·단차</li>
    </ul>
    <div class="pg-links">
      <a href="cases.html"><span><b>실제 시공사례 167현장 보기</b></span><span class="k">사례 →</span></a>
      <a href="price.html"><span><b>도기·수전 정찰가 19종</b></span><span class="k">가격 →</span></a>
    </div>
    <h3>접수·처리</h3>
    <ul>
      <li>증상과 사진을 문자로 보내주시면 대표가 직접 확인합니다.</li>
      <li>접수 후 24시간 안에 연락드리고, 방문 확인은 2~3일 안에 일정을 잡습니다.</li>
      <li>자재 교체가 필요한 하자는 입고 일정을 먼저 알려드리고 그 주 안에 시공합니다.</li>
      <li>하자 처리 방문 비용은 받지 않습니다.</li>
    </ul>
  </section>
"""
page("process.html",
     "부산 욕실 시공 절차와 A/S 기준 | 5단계 공정·방수 6단계 · 프렌드인테리어",
     "부산 욕실 리모델링 진행 절차 5단계와 방수 6단계, A/S 기준 공개. 방수 3년·그 외 시공 2년·제품은 제조사 A/S, 접수 후 24시간 연락·2~3일 방문, 제외 항목까지 정리.",
     "부산 욕실 시공 절차 · A/S",
     "부산 욕실 시공,<br>5단계 절차와<br><em>A/S 기준</em>",
     process_body, crumb="시공 절차·A/S")

# ---------------------------------------------------------------- index 내부 링크 · h1
if 'id="services"' not in index:
    services = f"""
  <!-- 서비스 안내 (4차 SEO 내부 링크) -->
  <section class="reveal" id="services">
    <div class="sec-head">
      <span class="lbl">Guide — 서비스 안내</span>
      <h2>궁금한 것만<br><span>골라서</span> 보세요</h2>
      <p class="sec-lead">전체 교체, 부분 교체, 가격, 사례, 절차와 A/S를 각각 한 장으로 정리했습니다.</p>
    </div>
{NAV_LINKS}
  </section>
"""
    anchor = '  <!-- PRIVACY -->'
    index = index.replace(anchor, services + "\n" + anchor, 1)

index = index.replace(
    '<h2 class="rule">부산 욕실 리모델링 · 김해 · 양산 직영 시공</h2>\n    <h1>견적서에 적힌 금액,<br><em>그대로</em> 받습니다.</h1>',
    '<p class="rule">부산 욕실 리모델링 · 김해 · 양산 직영 시공</p>\n'
    '    <h1>부산 욕실 리모델링,<br>견적서에 적힌 금액<br><em>그대로</em> 받습니다.</h1>')

# 시공사례 목록 페이지 h1 (기존 h2와 같은 크기로 보이게)
CASE_H1_CSS = """
  .page-h1 { font-family: 'Hahmlet', serif; font-weight: 700; font-size: 22px;
    line-height: 1.42; letter-spacing: -0.03em; }
  .page-h1 span { color: var(--gold); }
"""
for f in ["cases.html"] + [f"cases-{i}.html" for i in range(2, 7)]:
    s = open(f, encoding="utf-8").read()
    if "<h1" not in s:
        s = s.replace('<h2>시공사례 <span>전체 167현장</span></h2>',
                      '<h1 class="page-h1">부산 욕실 시공사례<br><span>전체 167현장</span></h1>')
        s = s.replace("</style>", CASE_H1_CSS + "</style>", 1)
        open(f, "w", encoding="utf-8").write(s)
        print("h1 added", f)

if "4차: 서비스 안내 정적 페이지" not in index:
    index = index.replace("</style>", CSS_EXTRA + "\n</style>", 1)

open("index.html", "w", encoding="utf-8").write(index)
print("index updated", os.path.getsize("index.html"))
