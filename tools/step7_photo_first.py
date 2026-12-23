#!/usr/bin/env python3
"""2026-12-23 사진 최우선 개편: 히어로·시공 사진 갤러리(인테리어·600각 포세린 중심).

- index.html: 히어로를 사진 우선(서면6차 600각 포세린)으로 교체, 바로 아래에 필터형
  시공 사진 갤러리(#work)를 새로 넣는다. 기존 18현장 대형 카드 47KB는 제거.
- 한샘 바스/건식/휴판넬 카드는 메인에서 빼고 분야별 전체 목록 링크로만 남긴다.
- cases.html: 인테리어 그룹에 전체 토탈 인테리어(hs55)·주방 타일(hs62)을 합치고
  좌동 42평 현장에 새 사진 sd-5~8을 붙인다.
- '보증' 문구는 제조사 A/S 표현으로 정리(금지어 0건).

실행: python3 tools/step7_photo_first.py
"""
import os
import re

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

# (이미지 base, 분류, 한 줄 캡션) — 순서 = 메인 갤러리 노출 순서
TILES = [
    # ── 인테리어 ─────────────────────────────────────────
    ("sd-1", "interior", "좌동 42평 · 거실 올수리"),
    ("sd-3", "interior", "좌동 42평 · 주방 화이트"),
    ("sd-2", "interior porcelain", "좌동 42평 · 욕실1 600각"),
    ("sd-4", "interior porcelain", "좌동 42평 · 욕실2 600각"),
    ("sd-5", "interior", "좌동 42평 · 거실 아치뷰"),
    ("sd-8", "interior", "좌동 42평 · 아치 드레스룸"),
    ("sd-6", "interior", "좌동 42평 · 안방 붙박이장"),
    ("sd-7", "interior", "좌동 42평 · 수납장"),
    ("hs55-13101", "interior", "부산 아파트 · 거실 마루"),
    ("hs55-13144", "interior", "전체 인테리어 · 주방"),
    ("hs55-13075", "interior", "전체 인테리어 · 거실"),
    ("hs55-13374", "interior", "전체 인테리어 · 복도 조명"),
    ("hs55-13286", "interior", "전체 인테리어 · 복도 수납"),
    ("hs62-13462", "interior", "주방 · 마블 타일"),
    # ── 600각 포세린 ─────────────────────────────────────
    ("hero", "porcelain", "범천동 · 600각 포세린"),
    ("t158-20690", "porcelain", "금정구 · 그레이 600각"),
    ("t155-20293", "porcelain", "양산 · 다크그레이 600각"),
    ("t153-19932", "porcelain", "부산 욕실 · 아이보리 600각"),
    ("t152-19880", "porcelain", "양산 · 베이지 600각"),
    ("t148-19784", "porcelain", "부산 욕실 · 다크그레이 600각"),
    ("t136-18582", "porcelain", "부산 욕실 · 600각 스톤"),
    ("t130-18202", "porcelain", "부산 욕실 · 베이지 600각"),
    ("t149-19976", "porcelain", "현관 · 600각 유광 마블"),
    ("t129-18226", "porcelain commercial", "부산 상가 · 공용 화장실"),
    # ── 습식 타일 ────────────────────────────────────────
    ("t163-21900", "wet", "부산 욕실 · 연그레이 스톤"),
    ("t162-21476", "wet", "부산 욕실 · 민트 세로 타일"),
    ("t161-21073", "wet", "부산 욕실 · 연베이지 타일"),
    ("t160-21202", "wet", "기장 정관 · 그레이 스톤"),
    ("t159-21026", "wet", "기장 정관 · 화이트 마블"),
    ("t164-21925", "wet", "부산 욕실 · 핑크 세로 타일"),
    ("t165-22097", "wet", "부산 욕실 · 브론즈 파티션"),
    ("t166-21565", "wet", "부산 욕실 · 그레이 타일"),
    ("t157-20328", "wet", "부산 욕실 · 브라운 투톤"),
    ("t156-20224", "wet", "부산 욕실 · 투명 유리"),
    ("t151-19788", "wet", "부산 욕실 · 격자 파티션"),
    ("t145-19557", "wet", "사직동 · 그레이 테라조"),
    ("t140-18585", "wet", "부산 욕실 · 화이트 마블"),
    ("t132-18154", "wet", "부산 욕실 · 투톤 타일"),
    ("t128-18290", "wet", "부산 욕실 · 간접조명 젠다이"),
    ("t125-17481", "wet", "부산 욕실 · 투톤 그레이"),
    ("t124-17485", "wet", "부산 욕실 · 화이트 수납장"),
    ("t121-17128", "wet", "부산 욕실 · 다크그레이"),
    ("t119-16806", "wet", "부산 욕실 · 그레이 유리"),
    ("t118-16619", "wet", "부산 욕실 · 블랙 젠다이"),
    ("t116-16432", "wet", "사하 다대포 · 투톤 그레이"),
    ("t114-16232", "wet", "반여동 · 다크그레이 욕조"),
    ("t111-15506", "wet", "반여4동 · 화이트 테라조"),
    ("t108-15627", "wet", "부산 아파트 · 다크그레이"),
    ("t107-15591", "wet", "부산 아파트 · 비앙코 마블"),
    ("t105-15845", "wet", "개금동 · 마블 샤워부스"),
    ("t104-15381", "wet", "해운대 · 그레이 스톤"),
    ("t103-15657", "wet", "부산 아파트 · 테라조 타일"),
    ("t102-14361", "wet", "부산 아파트 · 서브웨이 타일"),
    ("t97-14497", "wet", "부산 아파트 · 베이지 타일"),
    ("t96-14584", "wet", "부산 아파트 · 그린 에이프런"),
    ("t142-19127", "wet", "부산 욕실 · 조적 욕조"),
    ("t141-19189", "wet", "초읍 한신 · 블랙 젠다이"),
    ("t147-19972", "wet", "부산 욕실 · 그레이 테라조"),
    ("t146-19444", "wet", "부산 욕실 · 원목 손잡이"),
    ("t144-18970", "wet", "부산 욕실 · 비앙코 욕조형"),
    ("t143-18971", "wet", "부산 욕실 · 브론즈 파티션"),
    ("t139-18692", "wet", "부산 욕실 · 그레이 마블"),
    ("t131-18242", "wet", "부산 욕실 · 스트라이프 타일"),
    ("ws1-13216", "wet", "전원주택 · 300각 타일"),
    ("hs61-13532", "wet", "비앙코 마블 · 300×600"),
    ("k2-1", "wet", "김해 아파트 · 욕실 2칸"),
    # ── 상가·카페 ────────────────────────────────────────
    ("cafe-2", "commercial", "김해 카페 · 화이트 바"),
    ("cafe-3", "commercial", "김해 카페 · 고벽돌 아치"),
    ("cafe-4", "commercial", "김해 카페 · 원목 중문"),
    ("cafe-1", "commercial", "김해 카페 · 외관"),
    ("bc-1", "commercial", "범천동 상가 · 1주일 완성"),
    ("bc-2", "commercial", "범천동 상가 · 강화유리 도어"),
    ("bc-4", "commercial", "범천동 상가 · LVT 바닥"),
    ("t113-15824", "commercial", "부산 상가 · 비앙코 마블"),
]

# 기존 캡션(인스타 케이스 데이터)에서 data-cap·alt 로 쓸 문장을 가져온다.
CAPS = {
    "sd-1": "해운대 좌동 삼성아파트 42평대 · 올수리 완공 거실 (우물천장 간접조명·실링팬)",
    "sd-2": "좌동 42평 욕실 1 · 조적 욕조와 거울장 하부 간접등 (600각 포세린)",
    "sd-3": "좌동 42평 주방 · 무광 화이트 ㄱ자와 상부장 하부 간접조명",
    "sd-4": "좌동 42평 욕실 2 · 브론즈 유리 파티션과 사선 물매 (600각 포세린)",
    "sd-5": "해운대 좌동 삼성아파트 42평대 · 거실에서 본 아치형 주방 입구",
    "sd-6": "해운대 좌동 삼성아파트 42평대 · 안방 슬라이딩 붙박이장",
    "sd-7": "해운대 좌동 삼성아파트 42평대 · 시스템에어컨과 수납장",
    "sd-8": "해운대 좌동 삼성아파트 42평대 · 아치형 드레스룸 입구",
    "hs55-13101": "부산 아파트 전체 인테리어 · 거실 마루와 폴딩도어, 그레이 주방 완공",
    "hs55-13144": "완공 · 그레이 주방 싱크대와 블랙 후드",
    "hs55-13075": "완공 · 거실 마루와 간접등 전체",
    "hs55-13374": "완공 · 복도 끝 월워셔 간접조명",
    "hs55-13286": "완공 · 복도와 보조 수납장",
    "hs62-13462": "부산 아파트 · 주방 싱크대 벽면 마블 타일 시공",
    "hero": "부산진구 범천동 · 욕실 전체 리모델링 / 600각 포세린 · 힘펠 휴젠뜨 · 무광 니켈",
    "t158-20690": "완공 · 그레이 600각과 조적 하프 파티션",
    "t155-20293": "완공 · 다크그레이 600각과 LED 은경장",
    "t153-19932": "완공 · 아이보리 600각 타일과 타원거울",
    "t152-19880": "완공 · 베이지 600각 타일과 화이트 플루티드",
    "t148-19784": "완공 · 다크그레이 600각 타일과 블랙 상부장",
    "t136-18582": "완공 · 다크그레이 600각 스톤 타일과 레인샤워",
    "t130-18202": "완공 · 디딤 계단 조적 욕조와 베이지 600각 타일",
    "t92-13803": "부산 아파트 · 현관 600각 다크그레이 포세린 덧방 완공",
    "t149-19976": "완공 · 600각 유광 마블 타일 현관 바닥",
    "t129-18226": "완공 · 그레이 600각 타일과 양변기 (상가 공용 화장실)",
    "t163-21900": "완공 · 연그레이 스톤 타일과 다크그레이 상부장",
    "t162-21476": "완공 · 민트 세로 타일과 화이트 투톤",
    "t161-21073": "완공 · 연베이지 타일과 진그레이 바닥",
    "t160-21202": "완공 · 그레이 스톤 타일과 골드 프레임 LED 은경장",
    "t159-21026": "완공 · 화이트 비앙코 마블과 골드 샤워기",
    "t164-21925": "완공 · 비앙코 마블과 핑크 세로 타일",
    "t165-22097": "완공 · 비앙코 마블과 브론즈 유리 파티션",
    "t166-21565": "완공 · 그레이 타일과 브라운 거울 상부장",
    "t157-20328": "완공 · 화이트 마블과 브라운 투톤 타일",
    "t156-20224": "완공 · 그레이 타일과 투명 유리 파티션",
    "t151-19788": "완공 · 연그레이 타일과 블랙 격자 파티션",
    "t145-19557": "완공 · 그레이 테라조와 유리 파티션",
    "t140-18585": "완공 · 화이트 비앙코 마블과 유리 파티션",
    "t132-18154": "완공 · 투톤 타일과 브론즈 파티션",
    "t128-18290": "완공 · 간접조명 젠다이와 거울장",
    "t125-17481": "완공 · 투톤 그레이 타일과 샤워기",
    "t124-17485": "완공 · 투톤 그레이 타일과 화이트 수납장",
    "t121-17128": "완공 · 다크그레이 타일과 블랙 젠다이",
    "t119-16806": "완공 · 그레이 타일과 유리 파티션",
    "t118-16619": "완공 · 다크그레이 타일과 블랙 젠다이",
    "t116-16432": "완공 · 투톤 그레이 타일과 벽걸이 세면대",
    "t114-16232": "완공 · 다크그레이 타일과 욕조",
    "t111-15506": "완공 · 화이트 테라조 바닥과 젠다이",
    "t108-15627": "완공 · 다크그레이 타일과 은경장",
    "t107-15591": "완공 · 비앙코 마블 타일과 욕조",
    "t105-15845": "완공 · 마블 타일과 유리 샤워부스",
    "t104-15381": "완공 · 그레이 스톤 타일과 유리 파티션",
    "t103-15657": "완공 · 브론즈 파티션과 테라조 타일",
    "t102-14361": "완공 · 선반형 레인샤워와 서브웨이 타일",
    "t97-14497": "완공 · 베이지 타일과 은경 슬라이딩장",
    "t96-14584": "완공 · 욕조와 세면기, 우드 상부장",
    "t142-19127": "완공 · 우드 상단 타일과 테라조 조적 욕조",
    "t141-19189": "완공 · 화이트 타일과 블랙 젠다이",
    "t147-19972": "완공 · 그레이 테라조와 LED 거울장",
    "t146-19444": "완공 · 화이트 타일과 원목 안전손잡이",
    "t144-18970": "완공 · 비앙코 마블과 신형 욕조",
    "t143-18971": "완공 · 비앙코 마블과 브론즈 유리 파티션",
    "t139-18692": "완공 · 그레이 마블 타일과 레인샤워",
    "t131-18242": "완공 · 스트라이프 타일과 신형 욕조",
    "ws1-13216": "전원주택 창문형 욕실 · 화이트 300각 타일과 우드 오픈 거울장 완공",
    "hs61-13532": "부산 아파트 · 비앙코 마블 300×600 풀타일 욕실 완공",
    "k2-1": "김해 아파트 · 거실 욕실(욕조형) 완공 — 화이트 마블 벽타일·테라조",
    "cafe-2": "카페 바 · 화이트 카운터와 쇼케이스",
    "cafe-3": "고벽돌 아치 복도 · 벽 하단 간접조명",
    "cafe-4": "원목 간살 중문과 고벽돌 벽",
    "cafe-1": "김해 단독주택 1층 · 카페 인테리어 완공 외관",
    "bc-1": "부산진구 범천동 · 상가 내부 전체 인테리어 완공",
    "bc-2": "상가 입구 · 강화유리 도어",
    "bc-4": "상가 안쪽 게이트 · LVT 데코타일 마감",
    "t113-15824": "완공 · 비앙코 마블 벽과 베이지 바닥 (부산 상가 화장실)",
}


def variants(base):
    vs = []
    for f in os.listdir("img/w"):
        m = re.match(re.escape(base) + r"-(\d+)\.webp$", f)
        if m:
            vs.append((int(m.group(1)), f))
    vs.sort()
    return vs


def tile_html(base, cats, cap):
    path = f"img/{base}.jpg"
    im = Image.open(path)
    w, h = im.size
    vs = variants(base)
    assert vs, f"webp variants missing: {base}"
    srcset = ", ".join(f"img/w/{f} {vw}w" for vw, f in vs)
    wide = w > h * 1.1
    cls = "ph wide" if wide else "ph"
    sizes = "(max-width: 899px) 100vw, 640px" if wide else "(max-width: 899px) 46vw, 300px"
    long = CAPS.get(base, cap)
    alt = long.replace('"', "&quot;")
    return (
        f'      <figure class="{cls}" role="button" tabindex="0" data-cat="{cats}" '
        f'data-full="img/{base}.jpg" data-cap="{alt}">\n'
        f'        <picture><source type="image/webp" srcset="{srcset}" sizes="{sizes}">'
        f'<img src="img/{base}.jpg" data-webp="1" alt="{alt}" loading="lazy" width="{w}" height="{h}"></picture>\n'
        f'        <figcaption>{cap}</figcaption>\n'
        f'      </figure>'
    )


HERO_HTML = '''  <!-- HERO -->
  <section class="hero hero-v2">
    <figure class="frame hero-frame" role="button" tabindex="0" aria-label="부산진구 범천동 서면6차 · 600각 그레이 포세린 욕실 크게 보기" data-full="img/s6-1.jpg" data-cap="부산진구 범천동 서면6차 아파트 · 욕실 전체 리모델링 (600각 그레이 포세린)">
      <picture><source type="image/webp" srcset="img/w/s6-1-400.webp 400w, img/w/s6-1-800.webp 800w" sizes="(max-width: 460px) 100vw, 340px"><img src="img/s6-1.jpg" data-webp="1" alt="부산진구 범천동 서면6차 아파트 600각 그레이 포세린 욕실 완공" loading="eager" width="1000" height="1333" fetchpriority="high"></picture>
      <span class="frame-tag">실제 시공</span>
      <figcaption class="frame-cap">
        <strong>범천동 서면6차 · 욕실 전체</strong>
        <span>600각 그레이 포세린</span>
      </figcaption>
    </figure>

    <div class="hero-body">
      <p class="rule">부산 인테리어 · 동래구 명장동 · 김해 · 양산 직영 시공</p>
      <h1>부산 인테리어,<br><em>600각 포세린</em> 타일</h1>
      <p class="lead">좌동 42평 올수리부터 욕실 한 칸까지, 대표가 직접 시공합니다.</p>

      <a class="price-line" href="#price" aria-label="도기·수전 정찰가 19종 보기">양변기 30만~ · 세면대 27만~ · 수전 9.5만~ · A/S 2년 직영</a>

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

'''

V3_CSS = '''
  /* ---------- 2026-12-23 사진 최우선 개편 (v3) ---------- */
  .hero-v2 { padding: 12px 0 6px; }
  .hero-v2 .hero-frame { margin-top: 0; border-radius: 12px; }
  .hero-v2 .hero-frame img { aspect-ratio: 1 / 1.12; }
  .hero-v2 .hero-body { margin-top: 16px; }
  .hero-v2 .rule { margin-bottom: 8px; }
  .hero-v2 h1 { font-size: 27px; line-height: 1.28; margin-bottom: 8px; }
  .hero-v2 .lead { font-size: 13px; line-height: 1.55; }
  .hero-v2 .price-line { margin-top: 10px; }
  .hero-v2 .cta-pair { grid-template-columns: 1.12fr 1fr; gap: 8px; margin-top: 10px; }
  .hero-v2 .btn-hero { min-height: 54px; padding: 0 8px; }
  .hero-v2 .btn-sms { min-height: 54px; padding: 0 6px; font-size: 13.5px; line-height: 1.25; }
  .hero-v2 .btn-sms svg { display: none; }
  .hero-proof { margin-top: 9px; font-size: 11px; color: var(--muted); text-align: center; word-break: keep-all; }

  .gh { display: flex; align-items: flex-end; justify-content: space-between; gap: 10px; }
  .gh h2 { font-family: 'Hahmlet', serif; font-size: 24px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.25; margin-top: 6px; }
  .gh h2 span { color: var(--gold); }
  .gh-more { flex: 0 0 auto; font-size: 12px; font-weight: 700; color: var(--gold); border-bottom: 1px solid var(--line); padding-bottom: 1px; white-space: nowrap; }
  .gf { display: flex; gap: 4px; overflow-x: auto; margin: 14px -20px 12px; padding: 1px 20px 2px; scrollbar-width: none; -webkit-overflow-scrolling: touch; }
  .gf::-webkit-scrollbar { display: none; }
  .gf-b { flex: 0 0 auto; padding: 7px 8px; border-radius: 999px; border: 1px solid var(--line-2); background: rgba(255, 255, 255, 0.03); color: var(--text-2); font-size: 11.5px; font-weight: 600; letter-spacing: -0.01em; white-space: nowrap; }
  .gf-b.on { color: #0A1422; background: linear-gradient(180deg, #E4C692, #C79F63); border-color: transparent; font-weight: 700; }
  .pgrid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); grid-auto-flow: dense; gap: 8px; }
  .ph { position: relative; margin: 0; border-radius: 10px; overflow: hidden; background: var(--card); cursor: pointer; aspect-ratio: 3 / 4; }
  .ph.wide { grid-column: span 2; aspect-ratio: 16 / 10; }
  .ph[hidden] { display: none; }
  .ph picture { display: block; width: 100%; height: 100%; }
  .ph img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .ph figcaption { position: absolute; left: 0; right: 0; bottom: 0; padding: 30px 10px 9px; font-size: 10.5px; font-weight: 600; line-height: 1.35; letter-spacing: -0.02em; color: #F3F5F8; background: linear-gradient(to top, rgba(8, 16, 27, 0.92) 8%, rgba(8, 16, 27, 0) 100%); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .gf-note { margin: 12px 2px 0; font-size: 11px; color: var(--muted); }
  .wf-mini { position: static; margin: 13px 0 0; padding: 0; background: none; border: 0; -webkit-backdrop-filter: none; backdrop-filter: none; }
  .wf-mini .wf-tabs { flex-wrap: wrap; margin: 0; padding: 0; overflow: visible; gap: 2px 12px; align-items: center; }
  .wf-mini .wf-tab { flex: 0 0 auto; display: inline-flex; flex-direction: row; align-items: baseline; gap: 4px; padding: 3px 0; border: 0; background: none; }
  .wf-mini .wf-lbl { font-size: 11px; font-weight: 600; color: var(--muted); margin-right: 2px; }
  .wf-mini .wf-t { font-size: 11.5px; font-weight: 600; color: var(--text-2); }
  .wf-mini .wf-s { font-size: 10.5px; color: var(--muted); }
  .wf-mini a.wf-tab:hover .wf-t { color: var(--gold); }
  @media (min-width: 900px) {
    .hero-v2 { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 28px; align-items: center; padding: 22px 0 10px; }
    .hero-v2 .hero-frame { grid-column: 2; grid-row: 1; margin: 0; }
    .hero-v2 .hero-frame img { aspect-ratio: 3 / 4; }
    .hero-v2 .hero-body { grid-column: 1; grid-row: 1; margin-top: 0; }
    .hero-v2 h1 { font-size: 36px; line-height: 1.24; }
    .hero-v2 .lead { font-size: 15px; }
    .hero-v2 .cta-pair { grid-template-columns: 1.05fr 1fr; }
    .gf { margin: 16px 0 14px; padding: 0; flex-wrap: wrap; overflow: visible; }
    .pgrid { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
    .ph.wide { grid-column: span 3; aspect-ratio: 21 / 9; }
    .ph figcaption { font-size: 12px; padding: 34px 12px 10px; }
  }
'''

PKG_STAIR = '''    <div class="pkg-stair">
      <article class="pkg-card is-top">
        <div class="pkg-top">
          <span class="pkg-step">STEP 1</span>
          <span class="pkg-tag">타일 마감 기준 · 600각 포세린</span>
        </div>
        <h3>600각 <em>포세린</em> 타일 리모델링<small>이음새를 줄인 대형 타일, 물때와 줄눈까지 잡습니다.</small></h3>
        <div class="chips">
          <span class="chip gold">600각 · 600×1200 대형 포세린</span>
          <span class="chip">정밀 졸리컷</span>
          <span class="chip">케라폭시 고급 줄눈</span>
          <span class="chip">2겹 방수</span>
          <span class="chip">매립 · 간접조명</span>
        </div>
        <p class="pkg-note">완전 철거 후 도막·미장 2겹 방수 위에 대형 포세린을 깝니다. 타일 등급·면적·조명 수량에 따라 달라지므로 현장 실측과 상담으로 확정합니다.</p>
        <a class="btn btn-call" href="tel:010-3980-7566" style="margin-top:11px;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2Z"/></svg>
          포세린 견적 상담 <span class="num">010-3980-7566</span>
        </a>
      </article>

      <article class="pkg-card">
        <div class="pkg-top">
          <span class="pkg-step">STEP 2</span>
          <span class="pkg-tag">부분 교체 · 정찰가</span>
        </div>
        <h3>도기·수전만 <em>바꿔도</em> 됩니다<small>타일과 줄눈은 그대로 두고, 낡은 것만 새것으로.</small></h3>
        <ul class="pkg-list">
          <li><span>양변기 교체</span><b>300,000–490,000<small>원</small></b></li>
          <li><span>세면기 교체</span><b>270,000–320,000<small>원</small></b></li>
          <li><span>세면·샤워수전</span><b>95,000–270,000<small>원</small></b></li>
        </ul>
        <p class="pkg-note">자재 + 정품 부속 + 기존 제품 수거·폐기 + 직접 설치까지 포함한 금액입니다. 모델별 단가는 아래 정찰가 19종에 있습니다.</p>
        <a class="pkg-link" href="#price">정찰가 19종 보기 ›</a>
      </article>

      <article class="pkg-card">
        <div class="pkg-top">
          <span class="pkg-step">STEP 3</span>
          <span class="pkg-tag">표준 습식</span>
        </div>
        <h3>국산 타일 습식 <em>2겹 방수</em><small>완전 철거 후 도막·미장 2겹 방수, 300×600 국산 타일.</small></h3>
        <ul class="pkg-list">
          <li><span>도기·수전</span><b class="mut">정찰가 단가 그대로</b></li>
          <li><span>철거·방수·타일 시공</span><b class="mut">실측 후 확정</b></li>
        </ul>
        <p class="pkg-note">현장 면적과 배관 위치, 철거 범위를 보고 견적서로 최종 금액을 확정하며, 견적서에 적은 금액에서 더 받지 않습니다.</p>
      </article>
    </div>
'''

GALLERY = '''  <!-- WORK · 시공 사진 -->
  <section class="reveal" id="work">
    <div class="gh">
      <div>
        <span class="lbl">WORK — 시공 사진</span>
        <h2>실제 시공 <span>사진</span></h2>
      </div>
      <a class="gh-more" href="cases.html">전체 167현장 →</a>
    </div>

    <div class="gf" role="group" aria-label="시공 사진 분류">
      <button class="gf-b on" type="button" data-g="all" aria-pressed="true">전체</button>
      <button class="gf-b" type="button" data-g="interior" aria-pressed="false">인테리어</button>
      <button class="gf-b" type="button" data-g="porcelain" aria-pressed="false">600각 포세린</button>
      <button class="gf-b" type="button" data-g="wet" aria-pressed="false">습식 타일</button>
      <button class="gf-b" type="button" data-g="commercial" aria-pressed="false">상가·카페</button>
    </div>

    <div class="pgrid" id="pgrid">
__TILES__
    </div>
    <p class="gf-note" id="gfNote"></p>

    <div class="wf wf-mini">
      <div class="wf-tabs" role="group" aria-label="분야별 전체 목록">
        <span class="wf-lbl">분야별 전체 목록</span>
        <a class="wf-tab" href="cases.html"><span class="wf-t">전체</span><span class="wf-s">167현장</span></a>
        <a class="wf-tab" href="cases.html#g-interior"><span class="wf-t">인테리어</span><span class="wf-s">3현장</span></a>
        <a class="wf-tab" href="cases.html#g-wet"><span class="wf-t">욕실(습식)</span><span class="wf-s">78현장</span></a>
        <a class="wf-tab" href="cases-6.html#g-commercial"><span class="wf-t">상가</span><span class="wf-s">4현장</span></a>
        <a class="wf-tab" href="cases-3.html#g-etc"><span class="wf-t">베란다·현관</span><span class="wf-s">12현장</span></a>
        <a class="wf-tab" href="cases-4.html#g-dry"><span class="wf-t">욕실(건식)</span><span class="wf-s">68현장</span></a>
        <a class="wf-tab" href="cases-6.html#g-combo"><span class="wf-t">욕실(복합)</span><span class="wf-s">2현장</span></a>
      </div>
    </div>
  </section>

'''


def replace_boeung(s):
    """금지어 '보증' → 제조사 A/S 표현."""
    s = s.replace("제품 본체는 제조사 보증을 따릅니다", "제품 본체는 제조사 A/S를 따릅니다")
    s = s.replace("제품 본체는 제조사 보증.", "제품 본체는 제조사 A/S.")
    s = s.replace("제품은 제조사 보증.", "제품 본체는 제조사 A/S.")
    s = s.replace("제조사 보증기간", "제조사 A/S 기간")
    s = s.replace("제품은 제조사 보증 — 시공 A/S와 다릅니다", "제품 A/S는 제조사 기준 — 시공 A/S와 다릅니다")
    s = s.replace("<th>제품 보증</th>", "<th>제품 A/S</th>")
    s = s.replace("제품 고시 품질보증기준 1년 무상", "제조사 고시 품질기준 1년 무상")
    s = s.replace("시공 A/S(방수 3년·그 외 2년)와 제품 보증은 서로 다른 것이며, 제품 보증이 끝난 뒤의",
                  "시공 A/S(방수 3년·그 외 2년)와 제품 A/S는 서로 다른 것이며, 제품 A/S 기간이 끝난 뒤의")
    return s


def patch_index():
    p = "index.html"
    s = open(p, encoding="utf-8").read()
    assert "hero-v2" not in s, "already patched"

    # 1) preload / meta
    s = s.replace(
        '<link rel="preload" as="image" href="img/w/hero-800.webp" imagesrcset="img/w/hero-400.webp 400w, img/w/hero-800.webp 800w" imagesizes="(max-width: 460px) 100vw, 390px" type="image/webp" fetchpriority="high">',
        '<link rel="preload" as="image" href="img/w/s6-1-800.webp" imagesrcset="img/w/s6-1-400.webp 400w, img/w/s6-1-800.webp 800w" imagesizes="(max-width: 460px) 100vw, 340px" type="image/webp" fetchpriority="high">')
    s = s.replace(
        '<title>부산 인테리어·욕실 리모델링 견적·정찰가 | 프렌드인테리어</title>',
        '<title>부산 인테리어·600각 포세린 욕실 리모델링 | 프렌드인테리어</title>')
    old_desc = '부산 인테리어·욕실 리모델링. 부산 16개 구·군·김해·양산 직영 시공. 습식·건식·600×1200 포세린 시공, 도기·수전 정찰가 19종 공개, 실측·출장비 0원, 견적서에 적힌 금액 그대로. 한샘 바스 시공 출신 대표 직영, 시공 하자 A/S 2년(방수 3년)·제품은 제조사 보증. 010-3980-7566'
    new_desc = '부산 인테리어·욕실 리모델링. 아파트 전체 올수리부터 600각 포세린·습식 타일 시공까지 대표 직영. 도기·수전 정찰가 19종 공개, 실측·출장비 0원, 견적서에 적힌 금액 그대로. 시공 하자 A/S 2년(방수 3년)·제품 본체는 제조사 A/S. 010-3980-7566'
    assert old_desc in s
    s = s.replace(old_desc, new_desc)
    s = s.replace('<meta property="og:title" content="부산 인테리어·욕실 리모델링 견적·정찰가 | 프렌드인테리어">',
                  '<meta property="og:title" content="부산 인테리어·600각 포세린 욕실 리모델링 | 프렌드인테리어">')
    s = s.replace('<meta name="twitter:title" content="부산 인테리어·욕실 리모델링 견적·정찰가 | 프렌드인테리어">',
                  '<meta name="twitter:title" content="부산 인테리어·600각 포세린 욕실 리모델링 | 프렌드인테리어">')
    s = s.replace('<meta property="og:description" content="부산 인테리어. 견적서에 적힌 금액, 그대로 받습니다. 도기·수전 정찰가 19종 공개, 실측·출장비 0원. 부산 16개 구·군·김해·양산 직영 시공.">',
                  '<meta property="og:description" content="부산 인테리어. 좌동 42평 올수리·600각 포세린 시공 사진 공개. 견적서에 적힌 금액, 그대로 받습니다. 실측·출장비 0원.">')

    # 2) jump nav + hero 교체
    i = s.find('  <nav class="jump"')
    j = s.find('  <!-- 3-STEP PACKAGE -->')
    assert i > 0 and j > i
    s = s[:i] + HERO_HTML + s[j:]
    # hero section 이전에 있던 스타일 인라인 제거됨

    # 3) work 섹션 교체 (hero 바로 뒤로 이동)
    tiles = "\n".join(tile_html(b, c, cap) for b, c, cap in TILES)
    gallery = GALLERY.replace("__TILES__", tiles)
    wi = s.find('  <!-- WORK -->')
    wa = s.find('  <!-- AWARD -->')
    assert wi > 0 and wa > wi
    # 기존 work 블록 제거
    s = s[:wi] + s[wa:]
    # 새 갤러리를 package 섹션 앞에 삽입
    pi = s.find('  <!-- 3-STEP PACKAGE -->')
    assert pi > 0
    s = s[:pi] + gallery + s[pi:]

    # 4) pkg 카드 교체
    a = s.find('    <div class="pkg-stair">')
    b = s.find('    <div class="pick" id="pick">')
    assert a > 0 and b > a
    s = s[:a] + PKG_STAIR + "\n" + s[b:]
    s = s.replace('<p class="sec-lead">바꾸고 싶은 만큼만 고르시면 됩니다. 단품 교체부터 포세린 프리미엄까지 같은 팀이 같은 기준으로 시공합니다.</p>',
                  '<p class="sec-lead">600각 포세린 타일을 기준으로, 도기·수전 부분 교체부터 표준 습식까지 같은 팀이 시공합니다.</p>')
    s = s.replace('<h2>욕실 한 칸,<br><span>세 가지 길</span></h2>', '<h2>욕실 한 칸,<br><span>세 가지 길</span></h2>')

    # 5) CSS 주입
    s = s.replace('  /* reveal */', V3_CSS + '\n  /* reveal */', 1)

    # 6) FAQ·JSON-LD 한샘 바스 문구 정리
    s = s.replace('<summary>한샘 바스 건식과 타일 습식은 무엇이 다른가요?</summary>\n        <p>건식은 한샘 바스 판넬·휴플로어로 타일 철거와 양생 대기 없이 하루에 마감하고, 습식은 완전 철거 후 도막·미장 2겹 방수와 타일로 마감합니다. 두 방식 모두 대표가 직접 시공합니다.</p>',
                  '<summary>건식(판넬)과 습식(타일)은 무엇이 다른가요?</summary>\n        <p>건식은 패널·플로어로 타일 철거와 양생 대기 없이 하루에 마감하고, 습식은 완전 철거 후 도막·미장 2겹 방수와 타일로 마감합니다. 두 방식 모두 대표가 직접 시공합니다.</p>')
    s = s.replace('"name": "한샘 바스 건식과 타일 습식은 무엇이 다른가요?",\n      "acceptedAnswer": { "@type": "Answer", "text": "건식은 한샘 바스 판넬·휴플로어로 타일 철거와 양생 대기 없이 하루에 마감하고, 습식은 완전 철거 후 도막·미장 2겹 방수와 타일로 마감합니다. 두 방식 모두 대표가 직접 시공합니다." }',
                  '"name": "건식(판넬)과 습식(타일)은 무엇이 다른가요?",\n      "acceptedAnswer": { "@type": "Answer", "text": "건식은 패널·플로어로 타일 철거와 양생 대기 없이 하루에 마감하고, 습식은 완전 철거 후 도막·미장 2겹 방수와 타일로 마감합니다. 두 방식 모두 대표가 직접 시공합니다." }')

    # 7) 정찰가 신뢰 배지 문구
    s = s.replace('<span class="mg-t"><b>한샘 바스 출신</b><span>대표 직접 시공</span></span>',
                  '<span class="mg-t"><b>대표 직접 시공</b><span>하청 없음 · A/S 2년</span></span>')

    # 8) 섹션 번호 정리 (work 를 히어로 아래로 옮겨 06 이 비었음)
    for a, b in [('07 — Review &amp; Award', '06 — Review &amp; Award'), ('08 — B2B Supply', '07 — B2B Supply'),
                 ('09 — Site Rule', '08 — Site Rule'), ('10 — Area', '09 — Area')]:
        s = s.replace(a, b)

    # 9) 보증 문구 정리
    s = replace_boeung(s)

    open(p, "w", encoding="utf-8").write(s)
    print("index.html patched. tiles:", len(TILES))


def patch_cases():
    p = "cases.html"
    s = open(p, encoding="utf-8").read()
    if 'data-full="img/hs55-13101.jpg"' not in s:
        # 좌동 42평 스트립에 sd-5~8 추가
        anchor = '<figure role="button" tabindex="0" data-full="img/sd-4.jpg"'
        i = s.find(anchor)
        assert i > 0
        end = s.find("</figure>", i) + len("</figure>")
        extra = []
        for base, cap in [
            ("sd-5", "좌동 42평 · 거실에서 본 아치형 주방 입구"),
            ("sd-6", "좌동 42평 · 안방 슬라이딩 붙박이장"),
            ("sd-7", "좌동 42평 · 수납장과 시스템에어컨"),
            ("sd-8", "좌동 42평 · 아치형 드레스룸 입구"),
        ]:
            im = Image.open(f"img/{base}.jpg"); w, h = im.size
            vs = variants(base)
            srcset = ", ".join(f"img/w/{f} {vw}w" for vw, f in vs)
            extra.append(
                f'<figure role="button" tabindex="0" data-full="img/{base}.jpg" data-cap="{cap}">'
                f'<picture><source type="image/webp" srcset="{srcset}" sizes="(max-width: 460px) 42vw, 180px">'
                f'<img src="img/{base}.jpg" data-webp="1" alt="{cap}" loading="lazy" width="{w}" height="{h}"></picture>'
                f'<figcaption>{cap.split(" · ")[-1]}</figcaption></figure>')
        # 기존 </div> 직전에 삽입
        s = s[:end] + "\n              " + "\n              ".join(extra) + s[end:]

        # 인테리어 그룹에 전체 토탈 인테리어(hs55)·주방 타일(hs62) 추가 (인덱스에서 옮김)
        interior_cases = '''<article class="case">
          <figure class="case-lead" role="button" tabindex="0" aria-label="부산 아파트 전체 인테리어 · 거실 마루와 폴딩도어, 그레이 주방 완공 크게 보기" data-full="img/hs55-13101.jpg" data-cap="부산 아파트 전체 인테리어 · 거실 마루와 폴딩도어, 그레이 주방 완공">
            <picture><source type="image/webp" srcset="img/w/hs55-13101-400.webp 400w, img/w/hs55-13101-750.webp 750w" sizes="(max-width: 460px) 100vw, 390px"><img src="img/hs55-13101.jpg" data-webp="1" alt="부산 아파트 토탈 인테리어 거실 주방 마루 폴딩도어 완공" loading="lazy" width="750" height="1000"></picture>
            <span class="case-tag">전체 인테리어</span>
          </figure>
          <div class="case-body">
            <div class="case-top"><span class="case-date">전체 인테리어</span><h3>부산 아파트 · 전체 토탈 인테리어 (거실·주방·복도 간접조명)</h3></div>
            <p>욕실만이 아니라 아파트 전체를 직접 시공한 사례입니다. 거실은 마루와 간접조명, 폴딩도어와 블랙 펜던트 조명까지 맞췄고, 주방은 그레이 싱크대와 블랙 후드로 정리했습니다. 복도 끝에는 월워셔 간접조명을 넣어 집 안 조도와 분위기를 잡았습니다. 도배·마루·조명·주방·중문(폴딩도어)을 한 팀이 이어서 하니 마감선과 색을 맞추기 쉽습니다.</p>
            <div class="chips">
              <span class="chip gold">아파트 전체 시공</span>
              <span class="chip">거실 마루·간접조명</span>
              <span class="chip">폴딩도어·블랙 펜던트</span>
              <span class="chip">그레이 주방·블랙 후드</span>
              <span class="chip">복도 월워셔 간접조명</span>
            </div>
            <div class="case-strip">
              <figure role="button" tabindex="0" data-full="img/hs55-13075.jpg" data-cap="완공 · 거실 마루와 간접등 전체"><picture><source type="image/webp" srcset="img/w/hs55-13075-400.webp 400w, img/w/hs55-13075-750.webp 750w" sizes="(max-width: 460px) 42vw, 180px"><img src="img/hs55-13075.jpg" data-webp="1" alt="완공 · 거실 마루와 간접등 전체" loading="lazy" width="750" height="1000"></picture><figcaption>거실 마루와 간접등 전체</figcaption></figure>
              <figure role="button" tabindex="0" data-full="img/hs55-13144.jpg" data-cap="완공 · 그레이 주방 싱크대와 블랙 후드"><picture><source type="image/webp" srcset="img/w/hs55-13144-400.webp 400w, img/w/hs55-13144-750.webp 750w" sizes="(max-width: 460px) 42vw, 180px"><img src="img/hs55-13144.jpg" data-webp="1" alt="완공 · 그레이 주방 싱크대와 블랙 후드" loading="lazy" width="750" height="1000"></picture><figcaption>그레이 주방 싱크대와 블랙 후드</figcaption></figure>
              <figure role="button" tabindex="0" data-full="img/hs55-13286.jpg" data-cap="완공 · 복도와 보조 수납장"><picture><source type="image/webp" srcset="img/w/hs55-13286-400.webp 400w, img/w/hs55-13286-750.webp 750w" sizes="(max-width: 460px) 42vw, 180px"><img src="img/hs55-13286.jpg" data-webp="1" alt="완공 · 복도와 보조 수납장" loading="lazy" width="750" height="1000"></picture><figcaption>복도와 보조 수납장</figcaption></figure>
              <figure role="button" tabindex="0" data-full="img/hs55-13374.jpg" data-cap="완공 · 복도 끝 월워셔 간접조명"><picture><source type="image/webp" srcset="img/w/hs55-13374-400.webp 400w, img/w/hs55-13374-750.webp 750w" sizes="(max-width: 460px) 42vw, 180px"><img src="img/hs55-13374.jpg" data-webp="1" alt="완공 · 복도 끝 월워셔 간접조명" loading="lazy" width="750" height="1000"></picture><figcaption>복도 끝 월워셔 간접조명</figcaption></figure>
            </div>
          </div>
        </article>
<article class="case">
          <figure class="case-lead" role="button" tabindex="0" aria-label="부산 아파트 · 주방 싱크대 벽면 마블 타일 시공 크게 보기" data-full="img/hs62-13462.jpg" data-cap="부산 아파트 · 주방 싱크대 벽면 마블 타일 시공">
            <picture><source type="image/webp" srcset="img/w/hs62-13462-400.webp 400w, img/w/hs62-13462-750.webp 750w" sizes="(max-width: 460px) 100vw, 390px"><img src="img/hs62-13462.jpg" data-webp="1" alt="부산 아파트 주방 싱크대 벽면 마블 타일 시공" loading="lazy" width="750" height="1000"></picture>
            <span class="case-tag">주방 타일</span>
          </figure>
          <div class="case-body">
            <div class="case-top"><span class="case-date">주방 타일</span><h3>부산 아파트 · 주방 벽면 마블 타일</h3></div>
            <p>욕실뿐 아니라 주방 싱크대 벽면에도 마블 타일을 시공했습니다. 기름이 튀는 자리를 타일로 처리해 물청소가 되고, 상부장과 하부장 사이 마감선을 맞춰 주방 전체 톤이 정리됩니다.</p>
            <div class="chips">
              <span class="chip gold">주방 벽면 마블 타일</span>
              <span class="chip">싱크대 상·하부장 사이 마감</span>
              <span class="chip">물청소 가능</span>
            </div>
          </div>
        </article>
'''
        # 좌동 삼성 article 끝나기 전(인테리어 그룹의 </div>\n    </div> 직전)에 추가
        k = s.find('data-g="interior"')
        k_end = s.find('<div class="case-group" data-g="wet">', k)
        seg = s[k:k_end]
        pos = seg.rfind('      </div>\n    </div>')
        assert pos > 0, seg[-300:]
        newseg = seg[:pos] + "        " + interior_cases + seg[pos:]
        s = s[:k] + newseg + s[k_end:]

    s = s.replace('<p class="sec-lead">타일·방수로 제대로 하는 습식, 하루 한 칸에 끝내는 한샘 바스 건식. 같은 팀이 두 분야를 모두 시공합니다. 이 페이지는 19~44번째 현장입니다.</p>',
                  '<p class="sec-lead">아파트 전체 올수리부터 600각 포세린·습식 타일 욕실까지, 대표가 직접 시공한 현장 사진입니다. 이 페이지는 19~44번째 현장입니다.</p>')
    s = s.replace('습식 타일·한샘 바스 건식·복합 시공 현장', '아파트 인테리어·600각 포세린·습식 타일 시공 현장')
    s = replace_boeung(s)
    open(p, "w", encoding="utf-8").write(s)
    print("cases.html patched")


def patch_other_pages():
    for f in ["cases-2.html", "cases-3.html", "cases-4.html", "cases-5.html", "cases-6.html",
              "price.html", "process.html", "bathroom-full.html", "bathroom-part.html"]:
        s = open(f, encoding="utf-8").read()
        o = s
        s = s.replace('습식 타일·한샘 바스 건식·복합 시공 현장', '아파트 인테리어·600각 포세린·습식 타일 시공 현장')
        s = replace_boeung(s)
        # 배송비 표현 → 운임 (정책 문구는 그대로 유지)
        s = s.replace('배송비·부속·철거·설치까지 더하면', '운임·부속·철거·설치까지 더하면')
        if s != o:
            open(f, "w", encoding="utf-8").write(s)
            print("patched", f)


def patch_app_js():
    p = "app.js"
    s = open(p, encoding="utf-8").read()
    if "시공 사진 갤러리 필터" in s:
        return
    # 1) lightbox: 현재 필터에서 보이는 사진만 넘기기
    old = """  // lightbox
  var shots = Array.prototype.slice.call(document.querySelectorAll('[data-full]'));
  var lb = document.getElementById('lb');
  var lbImg = document.getElementById('lbImg');
  var lbCap = document.getElementById('lbCap');
  var lbCount = document.getElementById('lbCount');
  var idx = 0;

  function show(i) {
    if (!shots.length) return;
    idx = (i + shots.length) % shots.length;
    var el = shots[idx];
    lbImg.src = el.getAttribute('data-full');
    lbImg.alt = el.getAttribute('data-cap') || '';
    lbCap.textContent = el.getAttribute('data-cap') || '';
    lbCount.textContent = ('0' + (idx + 1)).slice(-2) + ' / ' + ('0' + shots.length).slice(-2);
  }
  function open(i) {
    show(i);
    lb.classList.add('open');
    document.body.style.overflow = 'hidden';
  }"""
    new = """  // lightbox
  var allShots = Array.prototype.slice.call(document.querySelectorAll('[data-full]'));
  var shots = allShots;
  var lb = document.getElementById('lb');
  var lbImg = document.getElementById('lbImg');
  var lbCap = document.getElementById('lbCap');
  var lbCount = document.getElementById('lbCount');
  var idx = 0;

  function visibleShots() {
    var vis = allShots.filter(function (el) {
      if (el.hidden) return false;
      if (el.closest && el.closest('[hidden]')) return false;
      return true;
    });
    return vis.length ? vis : allShots;
  }
  function show(i) {
    if (!shots.length) return;
    idx = (i + shots.length) % shots.length;
    var el = shots[idx];
    lbImg.src = el.getAttribute('data-full');
    lbImg.alt = el.getAttribute('data-cap') || '';
    lbCap.textContent = el.getAttribute('data-cap') || '';
    lbCount.textContent = ('0' + (idx + 1)).slice(-2) + ' / ' + ('0' + shots.length).slice(-2);
  }
  function open(i) {
    shots = visibleShots();
    var j = shots.indexOf(allShots[i]);
    show(j < 0 ? 0 : j);
    lb.classList.add('open');
    document.body.style.overflow = 'hidden';
  }"""
    assert old in s
    s = s.replace(old, new)
    s = s.replace("""  shots.forEach(function (el, i) {
    el.addEventListener('click', function () { open(i); });""",
                  """  allShots.forEach(function (el, i) {
    el.addEventListener('click', function () { open(i); });""")

    # 2) 시공 사진 갤러리 필터
    marker = "  // lightbox"
    filt = """  // 시공 사진 갤러리 필터 (전체 / 인테리어 / 600각 포세린 / 습식 타일 / 상가·카페)
  var gBtns = Array.prototype.slice.call(document.querySelectorAll('.gf-b'));
  var gTiles = Array.prototype.slice.call(document.querySelectorAll('.ph'));
  var gNote = document.getElementById('gfNote');
  if (gBtns.length && gTiles.length) {
    var gSet = function (g) {
      gBtns.forEach(function (b) {
        var on = b.getAttribute('data-g') === g;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      var shown = 0;
      gTiles.forEach(function (t) {
        var cats = (t.getAttribute('data-cat') || '').split(' ');
        var show = g === 'all' || cats.indexOf(g) > -1;
        t.hidden = !show;
        if (show) shown++;
      });
      if (gNote) gNote.textContent = shown + '장';
    };
    gBtns.forEach(function (b) {
      b.addEventListener('click', function () { gSet(b.getAttribute('data-g')); });
    });
    gSet('all');
  }

"""
    s = s.replace(marker, filt + marker, 1)
    open(p, "w", encoding="utf-8").write(s)
    print("app.js patched")


if __name__ == "__main__":
    patch_index()
    patch_cases()
    patch_other_pages()
    patch_app_js()
