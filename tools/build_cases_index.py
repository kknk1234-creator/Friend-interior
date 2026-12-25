#!/usr/bin/env python3
"""시공사례 6개 페이지에서 경량 검색 인덱스(cases-index.json)를 만들고,
욕실(습식) 사례에 샤워형/욕조형 근거(data-wt)를 부여한다.

- data-wt: 'shower' = 글에 '샤워' 근거가 있고 새 욕조가 없음,
           'tub'    = 결과에 욕조가 남아 있음(욕조형/신형 욕조/매립 욕조/조적 욕조 등),
           ''       = 근거 부족 → '전체'에만 표시.
- 욕실(습식) 그룹(wet) 기사에만 부여한다.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["cases.html", "cases-2.html", "cases-3.html", "cases-4.html", "cases-5.html", "cases-6.html"]

TUB_POS = [
    r"욕조형", r"욕조\s*에이프런", r"신형\s*욕조", r"새\s*욕조", r"매립형\s*욕조", r"매립\s*수납\s*욕조",
    r"매립\s*욕조", r"조적\s*욕조", r"코너\s*욕조", r"욕조\s*교체", r"욕조를\s*앉힌", r"욕조,\s*은경",
    r"욕조\s*옆\s*조적\s*젠다이",
]
OLD_TUB = [r"기존\s*욕조", r"오래된\s*욕조", r"구형\s*욕조", r"노후\s*욕조", r"민트[색]?의?\s*욕조", r"노란\s*욕조",
           r"욕조(?:와|가|를|를|)\s*(?:있던|철거|걷어)", r"욕조\s*철거", r"욕조를\s*철거", r"욕조가\s*있던",
           r"기존\s*욕조형", r"노후\s*욕조형"]


def strip_tags(x):
    return html.unescape(re.sub(r"<[^>]+>", " ", x)).strip()


def norm_ws(x):
    return re.sub(r"\s+", " ", x).strip()


RESULT_ALT_BAD = ("시공 전", "철거", "보양", "시공 중", "공정", "방수", "조적", "타일 완료", "A/S", "세팅 전")


def classify_wet(title, chips, body, tag, alts):
    """wet 기사 하나의 결과 형태를 판정.

    근거는 제목·태그·칩·본문과, 완공 사진의 alt(‘완공 · …’)만 쓴다.
    시공 전/철거/공정 사진 설명은 결과 근거에서 뺀다.
    """
    head = " ".join([title, tag, " ".join(chips)])
    full = head + " " + body
    result_alts = " ".join(a for a in alts if not any(b in a for b in RESULT_ALT_BAD))
    # '욕실 2칸'처럼 욕조형·파티션형이 섞인 사례는 구분 불가 → ''
    if re.search(r"욕조형\s*[·,]\s*파티션형|파티션형\s*[·,]\s*욕조형|욕조형[^ ]*\s*파티션형", full + " " + result_alts):
        return ""
    if re.search(r"욕조\s*없이", full):
        return "shower"
    # 1) 결과에 욕조가 남는 경우 (단, '기존/오래된 욕조'처럼 과거 서술 제외)
    cleaned = full
    for pat in OLD_TUB:
        cleaned = re.sub(pat, " ", cleaned)
    if any(re.search(p, cleaned) for p in TUB_POS) or any(re.search(p, result_alts) for p in TUB_POS):
        return "tub"
    # 2) 욕조 없이 샤워 근거(샤워부스/샤워 파티션/샤워 자리/샤워 공간/샤워실/레인샤워/해바라기 샤워/샤워형/샤워기)
    shower_txt = re.sub(r"[가-힣]*\s*샤워부스가\s*있던", " ", cleaned)
    shower_txt = re.sub(r"기존\s*샤워부스[^ ]*", " ", shower_txt)
    if re.search(r"샤워", shower_txt) or "샤워" in result_alts:
        return "shower"
    return ""


def main():
    items = []
    for pg in PAGES:
        s = open(os.path.join(ROOT, pg), encoding="utf-8").read()
        parts = re.split(r'<div class="case-group" data-g="([^"]+)">', s)
        for k in range(1, len(parts), 2):
            g = parts[k]
            content = parts[k + 1]
            for m in re.finditer(r'<article class="case"[^>]*>.*?</article>', content, re.S):
                a = m.group(0)
                aid = re.search(r'<article class="case" id="([^"]+)"', a)
                aid = aid.group(1) if aid else ""
                h3 = re.search(r"<h3>(.*?)</h3>", a, re.S)
                title = norm_ws(strip_tags(h3.group(1))) if h3 else ""
                date = re.search(r'<span class="case-date">(.*?)</span>', a)
                tag = re.search(r'<span class="case-tag">(.*?)</span>', a)
                tag = html.unescape(tag.group(1)).strip() if tag else ""
                pb = re.search(r"<div class=\"case-body\">.*?<p>(.*?)</p>", a, re.S)
                body = norm_ws(strip_tags(pb.group(1))) if pb else ""
                chips = [html.unescape(c).strip() for c in re.findall(r'<span class="chip[^"]*">(.*?)</span>', a)]
                caps = [html.unescape(c).strip() for c in re.findall(r"<figcaption>(.*?)</figcaption>", a)]
                alts = [html.unescape(c).strip() for c in re.findall(r'alt="([^"]*)"', a)]
                so = re.search(r'<source type="image/webp" srcset="([^"]+)"', a)
                img = so.group(1).split()[0] if so else ""
                wt = classify_wet(title, chips, body, tag, alts) if g == "wet" else ""
                q = " ".join([title, tag, " ".join(chips), body[:220], " ".join(caps), " ".join(alts[:2])]).lower()
                items.append({
                    "p": pg, "id": aid, "t": title, "d": date.group(1) if date else "",
                    "g": g, "wt": wt, "i": img,
                    "k": norm_ws(q),
                })
    # 중복 id 확인
    ids = [x["id"] for x in items]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    out = {
        "updated": "2026-12-26",
        "total": len(items),
        "pages": PAGES,
        "items": items,
    }
    with open(os.path.join(ROOT, "cases-index.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    wet = [x for x in items if x["g"] == "wet"]
    from collections import Counter
    print("total", len(items), "dup ids", dup)
    print("groups", Counter(x["g"] for x in items))
    print("wet class", Counter(x["wt"] for x in wet), "wet total", len(wet))
    if "-v" in sys.argv:
        for x in wet:
            print(f"{x['wt'] or '-':6} | {x['p']:12} | {x['id']:26} | {x['t'][:70]}")
    if "--json" in sys.argv:
        for x in wet:
            print(json.dumps({"id": x["id"], "p": x["p"], "wt": x["wt"], "t": x["t"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
