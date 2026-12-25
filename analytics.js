/* 프렌드인테리어 전환 추적 (3차)
 * - GA4 측정 ID가 설정되면 gtag 를 불러오고, 설정 전에는 dataLayer(Mock)에만 쌓는다.
 * - 개인정보(성함, 연락처, 주소)는 어떤 이벤트에도 담지 않는다. 상품, 분야, 방식 같은 비식별 값만 보낸다.
 * - 내부 테스트 트래픽 제외: 주소에 ?internal_test=1 이 붙으면 이 브라우저를 테스트로 표시(?internal_test=0 으로 해제).
 * - UTM 은 sessionStorage 에만 저장해 페이지 이동 후에도 유입 정보를 유지한다(개인 식별 정보 아님).
 */
(function () {
  'use strict';

  var CFG = window.FI_CONFIG || {};
  var GA_ID = (CFG.ga4Id || '').trim();
  var GA_OK = /^G-[A-Z0-9]{6,}$/.test(GA_ID) && GA_ID.indexOf('X') === -1;
  var LS_TEST = 'fi_internal_test';
  var SS_UTM = 'fi_campaign';
  var DEDUPE_MS = 1200;

  /* ---------- 내부 테스트 트래픽 ---------- */
  function readTestFlag() {
    try { return localStorage.getItem(LS_TEST) === '1'; } catch (e) { return false; }
  }
  function setTestFlag(on) {
    try { on ? localStorage.setItem(LS_TEST, '1') : localStorage.removeItem(LS_TEST); } catch (e) {}
  }
  var params = new URLSearchParams(location.search);
  if (params.get('internal_test') === '1') setTestFlag(true);
  if (params.get('internal_test') === '0') setTestFlag(false);
  var IS_INTERNAL = params.get('internal_test') === '1' || readTestFlag();
  var DNT = navigator.doNotTrack === '1' || window.doNotTrack === '1';

  /* ---------- UTM ---------- */
  var UTM_KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'gclid'];
  function readCampaign() {
    var saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(SS_UTM) || 'null'); } catch (e) {}
    var found = {};
    var hit = false;
    UTM_KEYS.forEach(function (k) {
      var v = params.get(k);
      if (v) { found[k] = v.slice(0, 80); hit = true; }
    });
    if (hit) {
      try { sessionStorage.setItem(SS_UTM, JSON.stringify(found)); } catch (e) {}
      return found;
    }
    return saved || {};
  }
  var CAMPAIGN = readCampaign();

  /* ---------- dataLayer / gtag ---------- */
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = window.gtag || gtag;

  /* ---------- GA4 스크립트 로딩 (초기 성능 보존) ----------
   * gtag.js(약 130KB, 메인스레드 작업 250ms 안팎)는 첫 화면 성능을 깎는다.
   * 그래서 명령(js, config, event)은 지금 dataLayer에 쌓아 두고, 스크립트만
   * 첫 상호작용(스크롤, 터치, 클릭, 키) 또는 로드 후 8초에 넣는다.
   * 스크립트가 늦게 와도 대기열이 순서대로 처리되어 방문, 클릭이 모두 전송된다.
   */
  var GA_ON = GA_OK && !IS_INTERNAL && !DNT;
  if (GA_ON) {
    gtag('js', new Date());
    gtag('config', GA_ID, { anonymize_ip: true, send_page_view: true });
  }
  var gaLoaded = false;
  function loadGtag() {
    if (gaLoaded || !GA_ON) return;
    gaLoaded = true;
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(GA_ID);
    document.head.appendChild(s);
  }
  window.fiLoadGtag = loadGtag;
  if (GA_ON) {
    ['scroll', 'pointerdown', 'touchstart', 'keydown', 'mousemove'].forEach(function (ev) {
      window.addEventListener(ev, loadGtag, { once: true, passive: true });
    });
    if (document.readyState === 'complete') setTimeout(loadGtag, 8000);
    else window.addEventListener('load', function () { setTimeout(loadGtag, 8000); });
  }

  var last = {};
  function send(name, payload) {
    if (IS_INTERNAL || DNT) {
      if (window.console && console.info) console.info('[FI] 내부 테스트/추적 거부 — 전송 안 함:', name, payload || {});
      return;
    }
    var key = name + '|' + (payload && (payload.item_id || payload.section || payload.method) || '');
    var now = Date.now();
    if (last[key] && now - last[key] < DEDUPE_MS) return;   // 중복 방지
    last[key] = now;
    var body = { event: name, event_time: new Date().toISOString() };
    if (CAMPAIGN && Object.keys(CAMPAIGN).length) body.campaign = CAMPAIGN;
    if (payload) for (var k in payload) if (Object.prototype.hasOwnProperty.call(payload, k)) body[k] = payload[k];
    window.dataLayer.push(body);
    if (GA_OK) gtag('event', name, body);
  }
  window.fiTrack = send;

  /* ---------- 이벤트 ---------- */
  // 방문
  send('fi_page_view', { page_path: location.pathname, page_title: document.title });

  function sectionOf(el) {
    var sec = el.closest ? el.closest('section[id]') : null;
    return sec ? sec.id : 'unknown';
  }

  // 사례 사진 크게 보기 / 상품 카드 선택
  document.addEventListener('click', function (e) {
    var el = e.target;
    var pv = el.closest ? el.closest('.pv[data-pid]') : null;
    if (pv) {
      send('select_item', { item_id: pv.getAttribute('data-pid'), section: 'price' });
      return;
    }
    var full = el.closest ? el.closest('[data-full]') : null;
    if (full) {
      send('select_case', { section: sectionOf(full), page_path: location.pathname });
      return;
    }
    var po = el.closest ? el.closest('.pick .po') : null;
    if (po) {
      send('begin_quote', { section: 'pkg', method: po.getAttribute('data-v'), tool: 'quick_pick' });
      return;
    }
    if (el.closest && el.closest('#pdtOpenForm')) {
      send('begin_quote', { section: 'price', tool: 'order_form' });
      return;
    }
    // 상담 연결: tel / sms / 복사
    var a = el.closest ? el.closest('a[href^="tel:"], a[href^="sms:"], .js-sms, #pdtCopy, #bcCopy, #pkCopy') : null;
    if (a) {
      var method = a.getAttribute('href') && a.getAttribute('href').indexOf('tel:') === 0 ? 'tel'
        : a.getAttribute('href') && a.getAttribute('href').indexOf('sms:') === 0 ? 'sms'
        : a.id === 'pdtCopy' || a.id === 'bcCopy' || a.id === 'pkCopy' ? 'copy' : 'sms';
      send('contact', { method: method, section: sectionOf(a), page_path: location.pathname });
      if (a.id === 'pkCopy' || a.id === 'bcCopy') send('quote_complete', { section: sectionOf(a), tool: a.id === 'pkCopy' ? 'quick_pick' : 'b2b_cart' });
    }
  }, true);

  // B2B 품목 담기(견적 시작)
  document.addEventListener('click', function (e) {
    var btn = e.target.closest ? e.target.closest('#bcList button[data-d="1"]') : null;
    if (btn) send('begin_quote', { section: 'quote', tool: 'b2b_cart' });
  }, true);

  // 주문서 제출 완료 = 견적 완료
  document.addEventListener('submit', function (e) {
    if (e.target && e.target.id === 'pdtForm') {
      // 폼 자체 핸들러가 먼저 실행되므로 결과 확인은 다음 틱에 한다
      setTimeout(function () {
        var done = document.getElementById('pdtDone');
        send(done && !done.hidden ? 'quote_complete' : 'quote_submit_error',
             { section: 'price', tool: 'order_form' });
      }, 0);
    }
  }, true);
})();
