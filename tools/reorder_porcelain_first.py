#!/usr/bin/env python3
"""2026-12-27 대표 지시: 첫 화면·시공사례 앞쪽을 600각 이상 포세린으로 채우고
300x600 도기질 현장은 뒤로 보낸다(삭제 없음, id·앵커 그대로).

- index.html: #pgrid 안의 <figure class="ph"> 를
  1) 600각 이상 포세린 사진(porcelain)  2) 인테리어  3) 상가, 카페  4) 습식 타일(뒤에 300x600 확인분)
  순으로 재배치한다. 맨 첫 사진은 대연동(dy-b04-04) 그대로 둔다(회귀 T15/T16 고정).
- cases.html ~ cases-4.html: 각 case-group 안 <article class="case"> 를
  1) 600각 이상 확인(POR600)  2) 그 외(원래 순서)  3) 300x600 확인(TILE300)
  순으로 안정 정렬한다. 페이지 간 이동은 하지 않는다(외부 #work-img-... 앵커 유지).

분류 근거: 제목·칩·본문에 600각/600×600/600×1200/1200×600/800×800/포세린 표기,
index.html '600각 포세린' 분류, '대형 타일' 표기 현장은 대표 완공 사진 육안 대조(사각 대형 확인).
300x600 확인은 문구(300×600, 300각, 모자이크, 서브웨이, 격자)와 사진 육안(가로 2:1 타일) 기준.

실행: python3 tools/reorder_porcelain_first.py   (여러 번 실행해도 결과 같음)
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 시공사례 기사 id(work-img-<id>-jpg) 기준
POR600 = {
    "dy-b04-04",   # 대연동 올수리, 욕실 1200×600 포세린, 거실 600각, 싱크 800×800
    "sd-1",        # 좌동 42평, 욕실 600각 포세린 2칸
    "sh-b03-07",   # 사하구 600각 다크그레이 포세린
    "t158-20690",  # 금정구 그레이 600각
    "t155-20293",  # 양산 다크그레이 600각 대형
    "t153-19932",  # 아이보리 600각
    "t152-19880",  # 베이지 600각
    "t136-18582",  # 다크그레이 600각 스톤
    "t130-18202",  # 베이지 600각
    "t108-15627",  # 다크그레이 대형 타일(사진 사각 대형 확인)
    "s6-1",        # 범천동 서면6차 600각 포세린
    "t97-14497",   # 베이지 대형 타일(사진 사각 대형 확인)
    "t88-13941",   # 라이트 그레이 대형 타일(사진 사각 대형 확인)
    "hs57-13382",  # 다크그레이 대형 타일(사진 사각 대형 확인)
    "hs59-13636",  # 다크그레이 대형 타일(사진 사각 대형 확인)
    "t149-19976",  # 현관 600각 유광 마블
    "t138-18805",  # 해운대 마리나 베란다 600각
    "t92-13803",   # 현관 600각 다크그레이 포세린 덧방
}

# 300x600 도기질(또는 300x300·모자이크·서브웨이·격자 등 600각 아님이 확인된 현장)
TILE300 = {
    "t154-20226",  # 화이트 모자이크
    "t125-17481",  # 투톤 그레이, 사진 2:1 타일
    "t103-15657",  # 하단 테라조, 상단 세로 소형 타일
    "t102-14361",  # 서브웨이 타일
    "t95-14775",   # 투톤 그레이, 사진 2:1 타일
    "t94-14346",   # 투톤 그레이, 사진 2:1 타일
    "t90-14402",   # 화이트 격자 타일
    "ws1-13216",   # 300각
    "hs61-13532",  # 300×600 풀타일
    "gj-1",        # 300×600 그레이
}

# index.html 사진 data-full 파일명에서 쓰는 id
PG_TILE300 = {"ws1-13216", "hs61-13532", "t102-14361"}
PAGES = ["cases.html", "cases-2.html", "cases-3.html", "cases-4.html", "cases-5.html", "cases-6.html"]

ART_RE = re.compile(r'<article class="case".*?</article>', re.S)
FIG_RE = re.compile(r'<figure class="ph[^"]*"[^>]*>.*?</figure>', re.S)


def art_id(block):
    m = re.search(r'<article class="case" id="work-img-([^"]+)-jpg"', block)
    if not m:
        m = re.search(r'<article class="case" id="([^"]+)"', block)
    return m.group(1) if m else ""


def tier(aid):
    if aid in POR600:
        return 0
    if aid in TILE300:
        return 2
    return 1


def reorder_cases():
    changed = []
    for pg in PAGES:
        path = os.path.join(ROOT, pg)
        s = open(path, encoding="utf-8").read()
        out = []
        pos = 0
        for gm in re.finditer(r'<div class="case-group" data-g="[^"]+">', s):
            # 이 그룹에 속한 기사 구간: 그룹 시작부터 다음 그룹 시작(또는 </main>)까지
            seg_start = gm.end()
            nxt = s.find('<div class="case-group"', seg_start)
            if nxt < 0:
                nxt = s.find('</main>', seg_start)
            arts = list(ART_RE.finditer(s, seg_start, nxt))
            if len(arts) < 2:
                continue
            blocks = [a.group(0) for a in arts]
            ids = [art_id(b) for b in blocks]
            order = sorted(range(len(blocks)), key=lambda i: (tier(ids[i]), i))
            new_order = [ids[i] for i in order]
            if new_order == ids:
                continue
            new_blocks = "\n".join(blocks[i] for i in order)
            out.append(s[pos:arts[0].start()])
            out.append(new_blocks)
            pos = arts[-1].end()
            changed.append((pg, gm.group(0), ids, new_order))
        out.append(s[pos:])
        new_s = "".join(out)
        if new_s != s:
            open(path, "w", encoding="utf-8").write(new_s)
    return changed


PROCESS_WORDS = ("시공 전", "철거", "시공 중", "조적 폐쇄", "점검", "소통 확인", "공사 중", "비포", "폐쇄")


def is_process(fig):
    cap = re.search(r'<figcaption>(.*?)</figcaption>', fig).group(1)
    m = re.search(r'data-cap="([^"]*)"', fig)
    txt = cap + " " + (m.group(1) if m else "")
    return any(w in txt for w in PROCESS_WORDS)


def pg_tier(fig):
    cat = re.search(r'data-cat="([^"]*)"', fig).group(1).split()
    full = re.search(r'data-full="([^"]*)"', fig).group(1)
    stem = os.path.splitext(os.path.basename(full))[0]
    if "porcelain" in cat:
        # 600각 포세린 중에서도 완공 사진을 먼저, 시공 전·철거·시공 중 사진은 그 뒤에
        return (0, 1 if is_process(fig) else 0)
    if "interior" in cat:
        return (1, 0)
    if "commercial" in cat:
        return (2, 0)
    # wet
    if stem in PG_TILE300:
        return (4, 0)
    return (3, 0)


def reorder_index():
    path = os.path.join(ROOT, "index.html")
    s = open(path, encoding="utf-8").read()
    start_tok = '<div class="pgrid" id="pgrid">'
    i = s.find(start_tok)
    if i < 0:
        raise SystemExit("pgrid not found")
    end_tok = "\n    </div>\n    <p class=\"gf-note\""
    j = s.find(end_tok, i)
    if j < 0:
        raise SystemExit("pgrid end not found")
    block = s[i + len(start_tok):j]
    figs = list(FIG_RE.finditer(block))
    if len(figs) != 110:
        raise SystemExit("expected 110 figures, got %d" % len(figs))
    rest = block[:figs[0].start()] + block[figs[-1].end():]
    if rest.strip():
        raise SystemExit("unexpected content between figures: %r" % rest.strip()[:200])
    blocks = [f.group(0) for f in figs]
    order = sorted(range(len(blocks)), key=lambda k: (pg_tier(blocks[k]), k))
    new_blocks = "\n      ".join(blocks[k] for k in order)
    new_block = block[:figs[0].start()] + new_blocks + block[figs[-1].end():]
    new_s = s[:i + len(start_tok)] + new_block + s[j:]
    if new_s != s:
        open(path, "w", encoding="utf-8").write(new_s)
    return [os.path.splitext(os.path.basename(re.search(r'data-full="([^"]*)"', blocks[k]).group(1)))[0] for k in order]


def sync_jsonld():
    """각 시공사례 페이지 JSON-LD CollectionPage ItemList 순서·position 을 새 DOM 순서에 맞춘다."""
    import json
    updated = []
    for pg in PAGES:
        path = os.path.join(ROOT, pg)
        s = open(path, encoding="utf-8").read()
        dom = re.findall(r'<article class="case" id="(work-img-[^"]+)"', s)

        def fix(m):
            raw = m.group(1)
            try:
                d = json.loads(raw)
            except Exception:
                return m.group(0)
            if d.get("@type") != "CollectionPage":
                return m.group(0)
            me = d.get("mainEntity") or {}
            items = me.get("itemListElement") or []
            if len(items) != len(dom):
                return m.group(0)
            by_anchor = {it["item"]["url"].split("#")[-1]: it for it in items}
            if set(by_anchor) != set(dom):
                return m.group(0)
            me["itemListElement"] = [dict(by_anchor[a], position=i + 1) for i, a in enumerate(dom)]
            d["mainEntity"] = me
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "</script>"

        new = re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)
        if new != s:
            open(path, "w", encoding="utf-8").write(new)
            updated.append(pg)
    return updated


if __name__ == "__main__":
    ch = reorder_cases()
    for pg, g, before, after in ch:
        print("[" + pg + "]")
        print("  before:", ", ".join(before))
        print("  after :", ", ".join(after))
    jl = sync_jsonld()
    if jl:
        print("[json-ld synced]", ", ".join(jl))
    idx_order = reorder_index()
    print("[index.html] first 12:", ", ".join(idx_order[:12]))
    print("[index.html] last 5:", ", ".join(idx_order[-5:]))
