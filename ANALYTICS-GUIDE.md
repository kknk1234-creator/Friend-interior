# 프렌드인테리어 홈페이지 전환 추적 가이드 (4차 — GA4 연결 완료)

작성 2026-12-17, 갱신 2026-12-17 (GA4 활성화), 대상: `work/friend-interior-site/`

이 문서는 8단계 전환 퍼널 중 **웹에서 자동으로 잡히는 5단계**와, **장부에 사람이 기록하는 3단계**를 잇는 방법을 정리한 것이다.
**2026-12-17 GA4 실수신까지 실측 확인 완료**(아래 6번). 이전 판의 "미검증" 상태는 해소되었다.

## 0. 연결된 GA4 (2026-12-17 생성)

| 항목 | 값 |
|---|---|
| Google 계정 | kknk1234@gmail.com |
| 계정 | 프렌드인테리어, ID `421433091` |
| 속성 | 프렌드인테리어 홈페이지, ID `570797764` |
| 웹 스트림 | 프렌드인테리어 홈페이지, ID `16569398749` |
| 측정 ID | **`G-36G6ML7SM8`** |
| 설정 | 시간대 Asia/Seoul, 통화 KRW, 업종 인테리어 및 조경, 규모 1~10명, 목표 리드 생성 |
| 리포트 바로가기 | https://analytics.google.com/analytics/web/#/a421433091p570797764/reports/realtime/overview |

측정 ID는 11개 HTML의 `window.FI_CONFIG = { ga4Id: "G-36G6ML7SM8", ... }`에 들어가 있다. 바꿀 때는 이 값만 고쳐 배포하면 된다.


---

## 1. 웹 자동 추적 5단계 (구현 완료, Mock 검증 완료)

| 단계 | 이벤트명 | 발생 시점 | 함께 실리는 값 |
|---|---|---|---|
| ① 방문 | `fi_page_view` | 페이지가 열릴 때 | `page_path`, `page_title`, `campaign`(UTM) |
| ② 상품, 사례 선택 | `select_item` | 도기, 수전 정찰가 카드 클릭 | `item_id`(예: `vigo-vc1500`), `section` |
| ② 상품, 사례 선택 | `select_case` | 시공사례 사진 크게 보기 | `section`, `page_path` |
| ③ 견적 시작 | `begin_quote` | 간편 견적 첫 선택 / 주문서 열기 / B2B 품목 첫 담기 | `tool`(quick_pick, order_form, b2b_cart), `method` |
| ④ 견적 완료 | `quote_complete` | 주문서 제출 성공 / 상담문구, B2B 견적문구 복사 | `tool`, `section` |
| ⑤ 상담 클릭 | `contact` | 전화, 문자, 복사 버튼 클릭 | `method`(tel, sms, copy), `section`, `page_path` |

- 구현 파일: `analytics.js` (모든 페이지에서 `defer`로 로드), 설정: 각 HTML `<head>`의 `window.FI_CONFIG`.
- **개인정보는 이벤트에 담지 않는다.** 성함, 연락처, 주소는 dataLayer에도, GA4에도 보내지 않는다(테스트로 확인: 주문서 작성 후 dataLayer 문자열에 연락처, 이름이 없음).
- 중복 방지: 같은 이벤트+대상이 1.2초 안에 두 번 발생하면 한 번만 기록.
- 내부 테스트 제외: 주소에 `?internal_test=1`을 붙이면 그 브라우저는 테스트로 표시되어 전송이 멈춘다(`?internal_test=0`으로 해제). 해제 전까지는 모든 페이지에서 계속 제외된다.

## 2. UTM 규칙 (유입 채널 표준값)

| 채널 | 붙일 주소 예 |
|---|---|
| 네이버 블로그, 카페 | `?utm_source=naver&utm_medium=blog&utm_campaign=busan_bath` |
| 당근 비즈프로필 | `?utm_source=danggeun&utm_medium=social&utm_campaign=busan_bath` |
| 인스타그램 | `?utm_source=instagram&utm_medium=social&utm_campaign=reels` |
| 구글 블로거 | `?utm_source=blogger&utm_medium=blog&utm_campaign=busan_bath` |
| 오늘의집 | `?utm_source=ohouse&utm_medium=profile&utm_campaign=busan_bath` |
| 문자, 카톡 발송 | `?utm_source=sms&utm_medium=message&utm_campaign=1217` |

- UTM은 `sessionStorage`에만 저장되고(개인 식별 정보 아님) 창을 닫으면 사라진다. 사이트 안에서 페이지를 옮겨도 같은 유입으로 집계된다.

## 3. 영업 3단계 — 장부 연결 (`work/ai-ops/일일-매출성과-장부.csv`)

현재 장부 열: `날짜, 파이프라인, 건명/고객, 매출(원), 상품원가(원), 배송비(원), 플랫폼수수료(원), 광고비(원), 외주비(원), 환불/기타(원), 순수익(원), 세금기준, 비고`

웹 5단계는 GA4가 세지만, **실제 상담 → 유효 고객 → 계약**은 장부에만 남는다. 열을 새로 만들지 않고 `파이프라인` 값에 단계 접두어를 붙여 세는 방식을 권한다.

| 단계 | `파이프라인` 값 예 | 판정 기준 |
|---|---|---|
| 실제 상담 | `상담-전화`, `상담-문자` | 통화, 문자로 조건(지역, 시공, 일정)을 주고받은 건 |
| 유효 고객 | `유효-실측` | 실측을 했거나 견적서를 보낸 건 |
| 계약 | `계약-오늘의집` 등 기존 표기 유지 | 계약금 입금 또는 착공 확정 |

- `비고`에 유입을 적으면 채널별 계약 전환을 셀 수 있다: `유입: naver/blog`, `유입: danggeun/social`.
- 예시 행:
  `2026-12-18, 상담-문자, 해운대구 우동 욕실 1칸, 0, ... , 유입: naver/blog, 견적 문구 발송`
- 주 1회 집계: 채널별 (계약 건수 ÷ 실제 상담 건수)를 보면 어느 채널에 시간을 더 쓸지 판단할 수 있다.

## 4. GA4 켜는 절차 (완료됨 — 재발급이 필요할 때만)

1. analytics.google.com 에서 속성 만들고 데이터 스트림(웹) 추가 → 측정 ID `G-XXXXXXXXXX` 확인. (무료)
2. 모든 HTML의 `<head>`에 있는 `window.FI_CONFIG = { ga4Id: "", ... }` 의 빈칸에 측정 ID를 넣는다.
3. 배포 후 휴대폰에서 `사이트주소/?internal_test=0` 으로 열고, GA4 **관리 → DebugView**에서 `fi_page_view`가 보이는지 확인한다.
4. 개인정보 처리 안내의 "방문 통계" 항목은 2026-12-17 **실제 수집 문구로 교체 완료**(Google LLC 위탁, 국외 이전, IP 익명, 최대 14개월 보관, DNT/차단 부가기능 안내).

## 6. 실측 검증 결과 (2026-12-17)

- GA4 실시간 개요: 활성 사용자 1(대한민국), 이벤트 표에 `fi_page_view`, `select_item`, `begin_quote` 표시 확인.
- 네트워크 실측(`tests/ga4_receipt.py`): 라이브 페이지에서 6개 이벤트(`fi_page_view`, `select_item`, `select_case`, `begin_quote`, `contact`, `quote_complete`)가 `google-analytics.com/g/collect` POST 본문에 `tid=G-36G6ML7SM8`로 실려 나가는 것을 확인. 여러 이벤트는 한 POST에 CRLF로 묶여 나가므로 본문 조각별 `en=`을 모두 읽어야 한다.
- 개인정보: 전송 본문에 전화번호(3980/7566), 성함이 0건.
- `?internal_test=1`: 전송 0건 / `?internal_test=0`으로 해제하면 다시 전송.
- 같은 상품 카드를 1.2초 안에 두 번 눌러도 `select_item`은 1건(중복 방지 동작).
- 회귀 테스트 `tests/regression.py` 35/35 통과(T10은 GA4 도메인만 예외 허용으로 갱신, T10a GA 태그 로드 검사 추가).

## 5. Microsoft Clarity — 보류

무료지만 세션 녹화, 히트맵은 화면에 입력된 값까지 캡처될 수 있어, 입력 폼 마스킹 설정과 전송 조건(국외 이전 고지) 검토가 끝나기 전에는 넣지 않는다. 도입 시에도 `pdt*`, `bc*` 입력란 마스킹을 먼저 켜고, 개인정보 처리 안내에 위탁 사실을 적어야 한다.
