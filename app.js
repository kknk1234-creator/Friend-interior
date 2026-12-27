/* 프렌드인테리어 홈페이지 스크립트 (2차에서 index.html 인라인에서 분리) */
  /* 공통: 문구 복사 (sms: 링크가 안 열리는 기기 대비) */
  window.fiCopy = function (text, btn) {
    var idle = btn.getAttribute('data-idle') || '복사';
    var done = function () {
      btn.textContent = '복사됨, 붙여넣어 보내주세요';
      btn.classList.add('done');
      setTimeout(function () { btn.textContent = idle; btn.classList.remove('done'); }, 2400);
    };
    var fallback = function () {
      try {
        var ta = document.createElement('textarea');
        ta.value = text; ta.setAttribute('readonly', '');
        ta.style.position = 'fixed'; ta.style.top = '-1000px'; ta.style.opacity = '0';
        document.body.appendChild(ta); ta.select();
        var ok = document.execCommand('copy');
        document.body.removeChild(ta);
        if (ok) { done(); return; }
      } catch (e) {}
      btn.textContent = '문구를 길게 눌러 복사해 주세요';
      btn.classList.add('done');
      setTimeout(function () { btn.textContent = idle; btn.classList.remove('done'); }, 3200);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else { fallback(); }
  };

/* 해시 앵커(#work-img-...)로 들어오면 웹폰트 로드로 위쪽 높이가 달라져 목표 위치가 어긋난다.
   게다가 브라우저의 부드러운 스크롤이 폰트 교체와 겹치면 목표를 지나친다.
   폰트 준비가 끝난 뒤 몇 번 더 맞춰서 사진, 제목 윗부분이 고정 상단바와 필터바에 가리지 않게 한다. */
  (function () {
    if (!location.hash || location.hash.length < 2) return;
    var root = document.documentElement;
    root.style.scrollBehavior = 'auto';
    var last = false;
    var realignHash = function (isLast) {
      var id = location.hash.slice(1);
      var t = null;
      try { t = document.getElementById(decodeURIComponent(id)); } catch (e) { t = null; }
      if (t) {
        var sm = parseFloat(getComputedStyle(t).scrollMarginTop) || 0;
        var want = t.getBoundingClientRect().top + window.pageYOffset - sm;
        if (want < 0) want = 0;
        if (Math.abs(want - window.pageYOffset) > 2) window.scrollTo(0, want);
      }
      if (isLast) root.style.scrollBehavior = '';
    };
    window.addEventListener('load', function () {
      var go = function () {
        [0, 250, 600, 1000].forEach(function (ms, i, arr) {
          var isLast = i === arr.length - 1;
          setTimeout(function () { realignHash(isLast); }, ms);
        });
      };
      if (document.fonts && document.fonts.ready && document.fonts.ready.then) {
        document.fonts.ready.then(go, go);
      } else {
        go();
      }
    });
  })();

  (function () {
  // award chip → award section
  var chip = document.getElementById('awardChip');
  var awardSec = document.getElementById('award');
  if (chip && awardSec) {
    chip.addEventListener('click', function () {
      // 네이티브 앵커 이동으로 넘긴다. 위쪽 사진이 지연 로딩되며 문서가 길어져도
      // 브라우저의 스크롤 앵커링이 목적지 위치를 유지한다.
      if (location.hash === '#award') {
        awardSec.scrollIntoView({ block: 'start' });
      } else {
        location.hash = 'award';
      }
    });
  }

  // section reveal
  var items = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0 });

    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add('in'); });
  }

  // 도기, 수전 정찰가 필터 (전체 / 도기 4개 브랜드, 수전 3개 브랜드 / 수전류)
  var pfTabs = Array.prototype.slice.call(document.querySelectorAll('.pf-tab'));
  var pvItems = Array.prototype.slice.call(document.querySelectorAll('.pv'));
  var pGrps = Array.prototype.slice.call(document.querySelectorAll('.pgrp'));
  function setPrice(f) {
    pfTabs.forEach(function (b) {
      var on = b.getAttribute('data-p') === f;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    pvItems.forEach(function (el) {
      var cat = el.getAttribute('data-c') || '';
      var brands = (el.getAttribute('data-b') || '').split(' ');
      var show = f === 'all' || (f === 'faucet' ? cat === 'faucet' : brands.indexOf(f) > -1);
      el.hidden = !show;
    });
    pGrps.forEach(function (g) {
      var any = false;
      Array.prototype.slice.call(g.querySelectorAll('.pv')).forEach(function (el) {
        if (!el.hidden) any = true;
      });
      g.hidden = !any;
    });
    // 고른 필터의 첫 목록이 상단 바 + 필터 바 바로 아래로 오도록
    var pfBar = document.querySelector('.pf');
    var head = null;
    pGrps.forEach(function (g) { if (!head && !g.hidden) head = g.querySelector('.pgrp-head'); });
    if (!head) return;
    var top = head.getBoundingClientRect().top + window.pageYOffset - (52 + (pfBar ? pfBar.offsetHeight : 0));
    window.scrollTo({ top: top < 0 ? 0 : top, behavior: 'smooth' });
  }
  pfTabs.forEach(function (b) {
    b.addEventListener('click', function () { setPrice(b.getAttribute('data-p')); });
  });

  // 시공 사진 갤러리 필터 (전체 / 인테리어 / 600각 포세린 / 습식 타일 / 상가, 카페)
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

  // lightbox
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
  }
  function close() {
    lb.classList.remove('open');
    document.body.style.overflow = '';
  }
  allShots.forEach(function (el, i) {
    el.addEventListener('click', function () { open(i); });
    el.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(i); }
    });
  });
  document.getElementById('lbX').addEventListener('click', close);
  document.getElementById('lbPrev').addEventListener('click', function (e) { e.stopPropagation(); show(idx - 1); });
  document.getElementById('lbNext').addEventListener('click', function (e) { e.stopPropagation(); show(idx + 1); });
  lb.addEventListener('click', function (e) { if (e.target === lb || e.target === lbImg) close(); });

  // swipe
  var sx = 0, sy = 0, swiping = false;
  lb.addEventListener('touchstart', function (e) {
    sx = e.touches[0].clientX; sy = e.touches[0].clientY; swiping = true;
  }, { passive: true });
  lb.addEventListener('touchend', function (e) {
    if (!swiping) return;
    swiping = false;
    var dx = e.changedTouches[0].clientX - sx;
    var dy = e.changedTouches[0].clientY - sy;
    if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) { dx < 0 ? show(idx + 1) : show(idx - 1); }
  }, { passive: true });

  document.addEventListener('keydown', function (e) {
    if (!lb.classList.contains('open')) return;
    if (e.key === 'Escape') close();
    if (e.key === 'ArrowRight') show(idx + 1);
    if (e.key === 'ArrowLeft') show(idx - 1);
  });

  // 문자 링크: 모바일 터치에서는 <a href="sms:010-3980-7566"> 기본 동작으로 문자 앱을 바로 연다.
  // 데스크톱(비터치)에서는 sms: 앱이 없는 경우가 많아 번호, 문구를 볼 수 있는 안내 시트를 띄운다.
  var sheet = document.getElementById('smsSheet');
  function openSheet() {
    sheet.classList.add('open');
    document.body.style.overflow = 'hidden';
  }
  function closeSheet() {
    sheet.classList.remove('open');
    document.body.style.overflow = '';
  }
  var TOUCH_MOBILE = (window.matchMedia && window.matchMedia('(pointer: coarse)').matches) ||
    ('ontouchstart' in window && /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent));
  var sheetTpl = sheet.querySelector('.sheet-tpl');
  var SHEET_TPL_DEFAULT = sheetTpl ? sheetTpl.innerHTML : '';
  // 문자 버튼에 상담 양식을 미리 채운다 (빈 문자창 방지)
  var SMS_BODY = '[프렌드인테리어 상담]\n지역(동네): \n공사 종류(욕실 전체/부분 교체/기타): \n희망 시기: \n연락처: \n※ 욕실 전체 사진과 가까이 찍은 근접 사진을 함께 보내주세요.';
  document.querySelectorAll('.js-sms').forEach(function (a) {
    if (a.getAttribute('href') === 'sms:010-3980-7566') {
      var tplAttr = a.getAttribute('data-sms-tpl');
      var body = tplAttr ? tplAttr.replace(/<br\s*\/?>/gi, '\n') : SMS_BODY;
      a.setAttribute('href', 'sms:010-3980-7566?body=' + encodeURIComponent(body));
    }
    a.addEventListener('click', function (e) {
      var isSmsLink = a.getAttribute('href') && a.getAttribute('href').indexOf('sms:') === 0;
      if (TOUCH_MOBILE && isSmsLink) return;  // 모바일: 문자 앱 직행 (기본 동작 유지)
      if (isSmsLink) e.preventDefault();      // 데스크톱 폴백: 안내 시트
      // 버튼마다 다른 문자 양식(원스톱 케어 등)을 쓸 수 있게 한다.
      if (sheetTpl) {
        var tpl = a.getAttribute('data-sms-tpl');
        sheetTpl.innerHTML = tpl || SHEET_TPL_DEFAULT;
      }
      openSheet();
    });
  });
  // 문자 내용 복사: 문자 앱이 열리지 않는 기기나 PC에서도 같은 상담 양식을 바로 붙여넣게 한다.
  // 안내 시트(smsSheet)에는 복사 버튼을 자동으로 넣어 모든 페이지에서 쓸 수 있게 한다.
  var sheetActions = sheet.querySelector('.sheet-actions');
  if (sheetActions && !sheetActions.querySelector('[data-sms-copy]')) {
    var smsCopyBtn = document.createElement('button');
    smsCopyBtn.type = 'button';
    smsCopyBtn.className = 'btn btn-ghost';
    smsCopyBtn.setAttribute('data-sms-copy', 'sheet');
    smsCopyBtn.setAttribute('data-idle', '문자 내용 복사');
    smsCopyBtn.style.flex = '0 0 100%';
    smsCopyBtn.textContent = '문자 내용 복사';
    sheetActions.style.flexWrap = 'wrap';
    sheetActions.appendChild(smsCopyBtn);
  }
  function smsTplText(html) {
    return String(html || '').replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]+>/g, '').trim();
  }
  document.querySelectorAll('[data-sms-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var tpl = b.getAttribute('data-sms-tpl') || '';
      if (b.getAttribute('data-sms-copy') === 'sheet' && sheetTpl) tpl = sheetTpl.innerHTML;
      if (!tpl && b.parentNode) {
        var sib = b.parentNode.querySelector('.js-sms[data-sms-tpl]');
        if (sib) tpl = sib.getAttribute('data-sms-tpl') || '';
      }
      var body = tpl ? smsTplText(tpl) : SMS_BODY;
      if (window.fiCopy) window.fiCopy(body, b);
    });
  });
  document.getElementById('smsX').addEventListener('click', closeSheet);
  sheet.addEventListener('click', function (e) { if (e.target === sheet) closeSheet(); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && sheet.classList.contains('open')) closeSheet();
  });

  // 도기, 수전 카드 → 제품 상세 + 주문 신청 모달
  var pdt = document.getElementById('pdt');
  var pdtDataEl = document.getElementById('pdtData');
  if (pdt && pdtDataEl) {
    var PD = {};
    try { PD = JSON.parse(pdtDataEl.textContent) || {}; } catch (err) { PD = {}; }
    var pdtBody = document.getElementById('pdtBody');
    var pdtForm = document.getElementById('pdtForm');
    var pdtDone = document.getElementById('pdtDone');
    var pdtErr = document.getElementById('pdtErr');
    var pdtOpenForm = document.getElementById('pdtOpenForm');
    var pdtOpenFormT = document.getElementById('pdtOpenFormT');
    var pdtQtyEl = document.getElementById('pdtQty');
    var pdtTotalEl = document.getElementById('pdtTotal');
    var pdtFeat = document.getElementById('pdtFeat');
    var pdtTicket = document.getElementById('pdtTicket');
    var pdtSms = document.getElementById('pdtSms');
    var pdtSmsHint = document.getElementById('pdtSmsHint');
    var pdtCopy = document.getElementById('pdtCopy');
    var pdtLast = null;
    var cur = null;      // 지금 열린 제품
    var opt = 1;         // 1 = 설치, 교체 포함, 2 = 자재만
    var qty = 1;
    var ticketText = '';

    function won(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
    function unitPrice(d) { return opt === 1 ? d.v1 : d.v2; }

    function renderTotal() {
      var d = cur;
      if (!d) return;
      pdtQtyEl.textContent = qty;
      pdtTotalEl.textContent = won(unitPrice(d) * qty) + '원';
    }

    function setOpt(n) {
      opt = (n === 2) ? 2 : 1;
      Array.prototype.slice.call(pdt.querySelectorAll('.pdt-opt')).forEach(function (b) {
        var on = Number(b.getAttribute('data-opt')) === opt;
        b.classList.toggle('on', on);
        b.setAttribute('aria-checked', on ? 'true' : 'false');
      });
      renderTotal();
      if (!pdtDone.hidden) buildTicket();
    }

    function renderProduct(d) {
      document.getElementById('pdtBr').textContent = d.br;
      document.getElementById('pdtName').textContent = d.nm;
      document.getElementById('pdtTy').textContent = d.ty;
      document.getElementById('pdtDesc').textContent = d.desc;
      document.getElementById('pdtK1').textContent = d.k1;
      document.getElementById('pdtV1').innerHTML = won(d.v1) + '<small>원</small>';
      document.getElementById('pdtV2').innerHTML = won(d.v2) + '<small>원</small>';
      document.getElementById('pdtInc').textContent = d.inc;
      var ph = document.getElementById('pdtPhoto'), im = document.getElementById('pdtImg');
      if (ph && im) {
        if (d.img) { im.src = d.img; im.alt = d.br + ' ' + d.nm; ph.hidden = false; }
        else { ph.hidden = true; im.removeAttribute('src'); }
      }
      var sp = document.getElementById('pdtSpec');
      if (sp) {
        sp.innerHTML = '';
        (d.spec || []).forEach(function (r) {
          var row = document.createElement('div');
          var dt = document.createElement('dt'); dt.textContent = r[0];
          var dd = document.createElement('dd'); dd.textContent = r[1];
          row.appendChild(dt); row.appendChild(dd); sp.appendChild(row);
        });
      }
      pdtFeat.innerHTML = '';
      (d.feat || []).forEach(function (t) {
        var li = document.createElement('li');
        li.textContent = t;
        pdtFeat.appendChild(li);
      });
      var pdtNote = document.getElementById('pdtNote');
      var pdtNoteT = document.getElementById('pdtNoteT');
      if (pdtNote && pdtNoteT) {
        if (d.note) { pdtNoteT.textContent = d.note; pdtNote.hidden = false; }
        else { pdtNoteT.textContent = ''; pdtNote.hidden = true; }
      }
      pdtBody.scrollTop = 0;
    }

    function resetOrder() {
      pdtForm.hidden = true;
      pdtDone.hidden = true;
      pdtErr.hidden = true;
      pdtOpenForm.setAttribute('aria-expanded', 'false');
      pdtOpenFormT.textContent = '주문 신청하기';
      ticketText = '';
      pdtCopy.textContent = '주문서 내용 복사';
      pdtCopy.classList.remove('done');
      pdtSms.setAttribute('href', 'sms:010-3980-7566');
      if (pdtSmsHint) pdtSmsHint.hidden = true;
    }

    function summary(o) {
      var d = cur;
      var optTxt = opt === 1 ? d.k1 + ' (' + d.inc + ')' : '자재만 매장 직접 수령 (직배송은 별도 유료, 별도 견적)';
      var lines = [
        '[프렌드인테리어 주문 신청]',
        '- 제품 : ' + d.br + ' ' + d.nm,
        '- 유형 : ' + d.ty,
        '- 옵션 : ' + optTxt,
        '- 수량 : ' + qty + d.unit,
        '- 예상 금액 : ' + won(unitPrice(d) * qty) + '원',
        '- 성함 : ' + (o.who || '-'),
        '- 연락처 : ' + (o.tel || '-'),
        '- 주소 : ' + (o.addr || '-'),
        '- 희망일 : ' + (o.day || '-'),
        '- 요청 : ' + (o.memo || '-')
      ];
      if (opt === 1 && /세면기/.test(d.ty)) lines.splice(4, 0, '- 제외 : 새 수전 (별도 주문)');
      lines.push('※ 온라인 결제는 하지 않습니다. 현장 확인 후 계좌이체 또는 카드결제로 진행합니다.');
      return lines.join('\n');
    }

    function readForm() {
      var day = document.getElementById('pdtDay').value || '';
      return {
        who: document.getElementById('pdtWho').value.trim(),
        tel: document.getElementById('pdtTel').value.trim(),
        addr: document.getElementById('pdtAddr').value.trim(),
        day: /^\d{4}-\d{2}-\d{2}$/.test(day) ? day : '',
        memo: document.getElementById('pdtMemo').value.trim()
      };
    }

    function buildTicket() {
      ticketText = summary(readForm());
      pdtTicket.textContent = ticketText;
      pdtSms.setAttribute('href', 'sms:010-3980-7566?body=' + encodeURIComponent(ticketText));
    }

    function openModal(btn) {
      var d = PD[btn.getAttribute('data-pid')];
      if (!d) return;
      cur = d;
      opt = 1;
      qty = 1;
      renderProduct(d);
      setOpt(1);
      resetOrder();
      pdtLast = btn;
      pdt.classList.add('open');
      document.body.style.overflow = 'hidden';
      try { document.getElementById('pdtX').focus(); } catch (err) {}
    }

    function closeModal() {
      if (!pdt.classList.contains('open')) return;
      pdt.classList.remove('open');
      document.body.style.overflow = '';
      if (pdtLast) { try { pdtLast.focus(); } catch (err) {} pdtLast = null; }
    }

    Array.prototype.slice.call(document.querySelectorAll('.pv')).forEach(function (b) {
      b.addEventListener('click', function () { openModal(b); });
    });
    Array.prototype.slice.call(pdt.querySelectorAll('.pdt-opt')).forEach(function (b) {
      b.addEventListener('click', function () { setOpt(Number(b.getAttribute('data-opt'))); });
    });
    document.getElementById('pdtMinus').addEventListener('click', function () {
      if (qty > 1) { qty -= 1; renderTotal(); if (!pdtDone.hidden) buildTicket(); }
    });
    document.getElementById('pdtPlus').addEventListener('click', function () {
      if (qty < 9) { qty += 1; renderTotal(); if (!pdtDone.hidden) buildTicket(); }
    });
    pdtOpenForm.addEventListener('click', function () {
      var open = pdtForm.hidden;
      pdtForm.hidden = !open;
      pdtOpenForm.setAttribute('aria-expanded', open ? 'true' : 'false');
      pdtOpenFormT.textContent = open ? '주문서 접기' : '주문 신청하기';
      if (open) {
        pdtErr.hidden = true;
        setTimeout(function () {
          try { pdtForm.scrollIntoView({ block: 'nearest' }); } catch (err) {}
          try { document.getElementById('pdtWho').focus({ preventScroll: true }); } catch (err) {}
        }, 60);
      }
    });
    pdtForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var o = readForm();
      if (!o.who || !o.tel) {
        pdtErr.textContent = !o.who ? '성함을 적어 주세요.' : '연락처를 적어 주세요.';
        pdtErr.hidden = false;
        try { (!o.who ? document.getElementById('pdtWho') : document.getElementById('pdtTel')).focus(); } catch (err) {}
        return;
      }
      pdtErr.hidden = true;
      buildTicket();
      pdtForm.hidden = true;
      pdtDone.hidden = false;
      pdtOpenForm.setAttribute('aria-expanded', 'false');
      pdtOpenFormT.textContent = '주문 신청하기';
      try { pdtDone.scrollIntoView({ block: 'nearest' }); } catch (err) {}
    });
    ['pdtWho', 'pdtTel'].forEach(function (id) {
      document.getElementById(id).addEventListener('input', function () { pdtErr.hidden = true; });
    });
    document.getElementById('pdtEdit').addEventListener('click', function () {
      pdtDone.hidden = true;
      pdtForm.hidden = false;
      pdtOpenForm.setAttribute('aria-expanded', 'true');
      pdtOpenFormT.textContent = '주문서 접기';
    });
    function pdtSelectTicket() {
      // 앱 화면(안드로이드 웹뷰, 아이폰)에서는 클립보드 API 가 막혀 있다.
      // 주문서 텍스트를 선택해 두면 길게 눌러 복사할 수 있다.
      try {
        var r = document.createRange();
        r.selectNodeContents(pdtTicket);
        var sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(r);
      } catch (err) {}
    }
    pdtCopy.addEventListener('click', function () {
      var text = ticketText || summary(readForm());
      var reset = function () {
        pdtCopy.textContent = '주문서 내용 복사';
        pdtCopy.classList.remove('done');
      };
      var done = function () {
        pdtCopy.textContent = '복사됨 ✓ 다른 곳에 붙여넣어 보내주세요';
        pdtCopy.classList.add('done');
        setTimeout(reset, 2200);
      };
      var fallback = function () {
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.top = '-1000px';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try { ok = document.execCommand('copy'); } catch (err) { ok = false; }
        document.body.removeChild(ta);
        if (ok) { done(); return; }
        pdtSelectTicket();
        pdtCopy.textContent = '주문서를 길게 눌러 복사해 주세요';
        pdtCopy.classList.add('done');
        setTimeout(reset, 3200);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, fallback);
      } else { fallback(); }
    });
    pdtSms.addEventListener('click', function () {
      setTimeout(function () {
        if (!document.hidden && pdt.classList.contains('open')) pdtSmsHint.hidden = false;
      }, 900);
    });
    document.getElementById('pdtX').addEventListener('click', closeModal);
    document.getElementById('pdtClose').addEventListener('click', closeModal);
    pdt.addEventListener('click', function (e) { if (e.target === pdt) closeModal(); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && pdt.classList.contains('open')) closeModal();
    });
    pdt.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab' || !pdt.classList.contains('open')) return;
      var f = Array.prototype.slice.call(pdt.querySelectorAll('a[href], button, input, textarea')).filter(function (el) {
        return !el.disabled && el.offsetParent !== null;
      });
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    });
  }

  // 상단 바로가기: 먼 구간은 부드러운 스크롤이 중간에 멈추는 브라우저가 있어 목적지로 바로 이동
  Array.prototype.slice.call(document.querySelectorAll('.jump a')).forEach(function (a) {
    a.addEventListener('click', function (e) {
      var id = (a.getAttribute('href') || '').replace('#', '');
      var el = id ? document.getElementById(id) : null;
      if (!el) return;
      e.preventDefault();
      var y = Math.max(0, el.getBoundingClientRect().top + window.pageYOffset - 62);
      if (Math.abs(y - window.pageYOffset) > 2500) {
        var root = document.documentElement;
        var prev = root.style.scrollBehavior;
        root.style.scrollBehavior = 'auto';
        window.scrollTo(0, y);
        root.style.scrollBehavior = prev;
      } else {
        window.scrollTo({ top: y, behavior: 'smooth' });
      }
      try { history.replaceState(null, '', '#' + id); } catch (err) {}
    });
  });

  // 3단 패키지 간편 견적 (욕실 수, 타입, 철거/욕조)
  var pick = document.getElementById('pick');
  if (pick) {
    var st = { room: '1', type: 'undecided', demo: 'check', sym: 'none' };
    var TYPE = {
      undecided: {
        t: '상담 후 결정',
        d: '시공 방식을 아직 정하지 않으셔도 됩니다. 욕실 1칸 기준 250만~800만 원(부가세 포함) 선에서 범위를 먼저 안내드리고, 사진이나 실측으로 현장 상태를 확인한 뒤 맞는 방식으로 견적서를 드립니다. 욕실 2칸은 같은 기준으로 따로 안내드리며, 금액은 실측 후 확정합니다.',
        m: ['상담 후 방식 결정', '실측 후 확정']
      },
      por: {
        t: '600×1200 포세린 프리미엄',
        d: '대형 포세린에 정밀 졸리컷, 케라폭시 줄눈, 다단계 방수, 매립, 간접조명까지 얹은 사양입니다. 등급과 면적에 따라 금액이 달라 실측 후 확정합니다.',
        m: ['정밀 졸리컷', '케라폭시 줄눈', '매립, 간접조명']
      },
      large: {
        t: '대형 타일, 600각, 900각',
        d: '완전 철거 후 2겹 방수 위에 600각 이상 대형 타일을 깝니다. 평탄클립으로 높이를 맞추고 케라폭시 줄눈으로 마감해 이음새를 줄이는 방식입니다. 타일 등급과 면적에 따라 금액이 달라 실측 후 확정합니다.',
        m: ['600각 대형 타일', '평탄클립 시공', '케라폭시 줄눈']
      },
      mix: {
        t: '건, 습식 복합 시공',
        d: '벽은 판넬로 올리고 바닥은 타일로 까는 방식입니다. 물이 닿는 곳만 타일로 잡고 나머지는 판넬로 마감하니 철거와 양생 범위를 줄일 수 있습니다. 샤워부만 타일로 하고 나머지 벽은 판넬로 두는 조합도 합니다. 어느 쪽이든 방수 처리 범위가 달라지므로 실측 후 견적서로 확정합니다.',
        m: ['벽 판넬 + 바닥 타일', '샤워부 타일 + 나머지 판넬', '물 닿는 곳만 타일']
      },
      wet: {
        t: '표준 습식, 300×600 타일',
        d: '완전 철거 후 2겹 방수, 300×600 국산 타일, 도기, 수전 풀세트로 마감하는 기본 사양입니다. 예산을 지키면서 오래 쓰는 쪽입니다.',
        m: ['2겹 방수', '300×600 국산 타일', '도기, 수전 풀세트']
      },
      fix: {
        t: '도기, 수전만 교체',
        d: '욕실 전체를 뜯지 않고 양변기, 세면기, 수전만 바꾸는 경우입니다. 아래 정찰가 34종에 부속, 철거, 기존 도기 수거, 폐기가 다 포함되어 있습니다.',
        m: ['정찰가 34종 적용', '철거, 수거, 폐기 포함', '1대 1~2시간']
      },
      partial: {
        t: '표준 습식, 부분 보수',
        d: '깨졌거나 들뜬 타일만 같은 톤으로 보수하는 경우입니다. 남은 타일이 있는지, 방수증이 상했는지에 따라 범위가 달라져 실측 후 견적서로 확정합니다.',
        m: ['부분 철거', '같은 톤 타일 맞춤', '실측 후 확정']
      },
      leak: {
        t: '누수, 구조 변경, 현장 확인 먼저',
        d: '누수는 원인(배관, 방수, 배수)을 찾는 것이 먼저입니다. 구조 변경은 배관 이동과 벽체 작업이 들어가므로 실측 전에는 금액을 확정하지 않습니다.',
        m: ['원인 확인 우선', '2겹 방수', '배관, 구조 상담']
      }
    };
    var LAB = { undecided: '상담 후 결정', wet: '표준 습식', por: '포세린 프리미엄', large: '대형 타일', mix: '건, 습식 복합', fix: '도기, 수전만', partial: '부분 보수', leak: '누수, 구조 변경', off: '철거 필요', tub: '욕조 있음', check: '철거 여부 확인 필요' };
    var SYM_LAB = { none: '', fix: '도기, 수전이 낡았음', tilecut: '타일 일부 깨짐', tileall: '타일 전체가 낡았음', leak: '누수, 구조 변경 필요' };
    var SYM = { none: 'undecided', fix: 'fix', tilecut: 'partial', tileall: 'undecided', leak: 'leak' };
    var pkT = document.getElementById('pkT');
    var pkD = document.getElementById('pkD');
    var pkM = document.getElementById('pkM');
    var pkSay = document.getElementById('pkSay');
    var pkTicket = document.getElementById('pkTicket');
    var pkSms = document.getElementById('pkSms');
    var pkCopy = document.getElementById('pkCopy');

    function pkText() {
      var t = TYPE[st.type] || TYPE.undecided;
      var lines = ['[프렌드인테리어 욕실 상담]'];
      if (SYM_LAB[st.sym]) lines.push('- 지금 상태 : ' + SYM_LAB[st.sym]);
      lines.push('- 욕실 수 : ' + st.room + '칸');
      lines.push('- 방식 : ' + LAB[st.type]);
      lines.push('- 철거, 욕조 : ' + LAB[st.demo]);
      lines.push('- 추천 : ' + t.t);
      lines.push('지역(동네) : ');
      lines.push('희망 시기 : ');
      lines.push('※ 욕실 전체 사진과 가까이 찍은 근접 사진을 함께 보내주세요.');
      lines.push('※ 금액과 일정은 현장 실측 후 견적서로 확정합니다. (실측, 출장비 없음)');
      return lines.join('\n');
    }

    function pkRender() {
      var t = TYPE[st.type] || TYPE.undecided;
      var meta = [st.room === '2' ? '욕실 2칸' : '욕실 1칸'];
      if (st.demo === 'tub') meta.push('욕조 철거, 젠다이 협의');
      if (st.demo === 'check') meta.push('철거 여부는 실측 확인');
      meta = meta.concat(t.m);
      pkT.textContent = t.t;
      pkD.textContent = t.d;
      pkM.innerHTML = '';
      meta.forEach(function (x) {
        var s = document.createElement('span');
        s.textContent = x;
        pkM.appendChild(s);
      });
      pkSay.textContent = '욕실 ' + st.room + '칸, ' + LAB[st.type] + ', ' + LAB[st.demo];
      var txt = pkText();
      if (pkTicket) pkTicket.textContent = txt;
      if (pkSms) pkSms.setAttribute('href', 'sms:010-3980-7566?body=' + encodeURIComponent(txt));
    }

    if (pkCopy) {
      pkCopy.addEventListener('click', function () { fiCopy(pkTicket.textContent, pkCopy); });
    }

    Array.prototype.slice.call(pick.querySelectorAll('.pick-row')).forEach(function (row) {
      var g = row.getAttribute('data-g');
      var btns = Array.prototype.slice.call(row.querySelectorAll('.po'));
      btns.forEach(function (b) {
        b.addEventListener('click', function () {
          st[g] = b.getAttribute('data-v');
          btns.forEach(function (o) {
            var on = (o === b);
            o.classList.toggle('on', on);
            o.setAttribute('aria-pressed', on ? 'true' : 'false');
          });
          // 증상을 고르면 그에 맞는 방식을 먼저 잡아 준다(아래 타입 버튼으로 바꿀 수 있다)
          if (g === 'sym') {
            var mapped = SYM[st.sym];
            if (mapped) {
              st.type = mapped;
              var tRow = pick.querySelector('.pick-row[data-g="type"]');
              if (tRow) {
                Array.prototype.slice.call(tRow.querySelectorAll('.po')).forEach(function (o) {
                  var on = o.getAttribute('data-v') === st.type;
                  o.classList.toggle('on', on);
                  o.setAttribute('aria-pressed', on ? 'true' : 'false');
                });
              }
            }
          }
          pkRender();
        });
      });
    });
    pkRender();
  }
})();

(function () {
  /* ---------- B2B 자재 견적 카트 ---------- */
  var listEl = document.getElementById('bcList');
  if (listEl) {
    var ITEMS = [
      { pid: 'vigo-vc1500', cat: 'toilet', br: 'VIGO 비고', nm: 'VC1500 치마형 투피스', pr: 170000 },
      { pid: 'vigo-vc7200', cat: 'toilet', br: 'VIGO 비고', nm: 'VC-7200 사각 치마형 투피스', pr: 170000 },
      { pid: 'vigo-vc8200', cat: 'toilet', br: 'VIGO 비고', nm: 'VC-8200 원피스 림리스', pr: 253000 },
      { pid: 'hsb-wb3000', cat: 'toilet', br: '한샘', nm: 'WB-3000 치마형 투피스', pr: 195000 },
      { pid: 'hsb-hsb600', cat: 'toilet', br: '한샘', nm: 'HSB-600 원피스 치마형', pr: 255000 },
      { pid: 'hsb-hsb3000', cat: 'toilet', br: '한샘', nm: 'HSB-3000 치마형 투피스', pr: 210000 },
      { pid: 'dl-cc724', cat: 'toilet', br: '대림바스', nm: 'CC-724 치마형 투피스', pr: 295000 },
      { pid: 'dl-cc735', cat: 'toilet', br: '대림바스', nm: 'CC-735 림리스 치마형 투피스', pr: 315000 },
      { pid: 'dl-cc282', cat: 'toilet', br: '대림바스', nm: 'CC-282 원피스 치마형', pr: 355000 },
      { pid: 'dl-cc283', cat: 'toilet', br: '대림바스', nm: 'CC-283 원피스 림리스', pr: 387000 },
      { pid: 'as-wave', cat: 'toilet', br: '아메리칸스탠다드', nm: '웨이브R/S 투피스', pr: 305000 },
      { pid: 'as-wave-square', cat: 'toilet', br: '아메리칸스탠다드', nm: '웨이브스퀘어 투피스', pr: 304000 },
      { pid: 'hsb-pb166', cat: 'basin', br: '한샘', nm: 'PB-166 반다리 일체형', pr: 145000 },
      { pid: 'hsb-pb191', cat: 'basin', br: '한샘', nm: 'PB-191 반다리 일체형', pr: 143000 },
      { pid: 'dl-cl359', cat: 'basin', br: '대림바스', nm: 'CL-359 / 아르노S 반다리 일체형', pr: 165000 },
      { pid: 'dl-cl370', cat: 'basin', br: '대림바스', nm: 'CL-370 반다리 일체형', pr: 182000 },
      { pid: 'as-flat', cat: 'basin', br: '아메리칸스탠다드', nm: '플랫 내추럴S 반다리 일체형', pr: 190000 },
      { pid: 'as-wave-r', cat: 'basin', br: '아메리칸스탠다드', nm: '웨이브R 반다리 일체형', pr: 205000 },
      { pid: 'vigo-vl40', cat: 'basin', br: 'VIGO 비고', nm: 'VL-40 사각 반다리 일체형', pr: 125000 },
      { pid: 'bs-bsl7001', cat: 'faucet', br: '베르사츠', nm: 'BSL-7001 무광 니켈 원홀 세면수전', pr: 72000 },
      { pid: 'bs-bsl7004', cat: 'faucet', br: '베르사츠', nm: 'BSL-7004 무광 니켈 원홀 샤워겸용', pr: 95000 },
      { pid: 'bs-bsb7005', cat: 'faucet', br: '베르사츠', nm: 'BSB-7005 무광 니켈 샤워, 욕조수전', pr: 126000 },
      { pid: 'bs-bsl4201', cat: 'faucet', br: '베르사츠', nm: 'BSL-4201 무광 니켈 원홀 세면수전', pr: 87000 },
      { pid: 'bs-bsb3005', cat: 'faucet', br: '베르사츠', nm: 'BSB-3005 SS 무광 욕조샤워수전', pr: 131000 },
      { pid: 'bs-bsb4005', cat: 'faucet', br: '베르사츠', nm: 'BSB-4005SS 무광 샤워수전', pr: 118000 },
      { pid: 'be-lt340', cat: 'faucet', br: '비엔트', nm: 'LT-340 NI 사틴 니켈 원홀 세면수전', pr: 76000 },
      { pid: 'be-lt6000', cat: 'faucet', br: '비엔트', nm: 'LT-6000 NB 사틴 니켈 욕조샤워수전', pr: 135000 },
      { pid: 'vi-rf340', cat: 'faucet', br: '비반트', nm: 'RF340(BS) 무광 실버 원홀 세면수전', pr: 150000 },
      { pid: 'vi-xb340', cat: 'faucet', br: '비반트', nm: 'XB340MS 매트실버 원홀 세면수전', pr: 140000 },
      { pid: 'vi-var340', cat: 'faucet', br: '비반트', nm: 'VAR340(MG) 매트그레이 원홀 세면수전', pr: 86000 },
      { pid: 'vi-va360', cat: 'faucet', br: '비반트', nm: 'VA360(MS) 무광 스텐 샤워겸용 수전', pr: 198000 },
      { pid: 'vi-ra4001', cat: 'faucet', br: '비반트', nm: 'RA4001(MS) 무광 해바라기 레인 샤워수전', pr: 283000 },
      { pid: 'dot-n4001', cat: 'faucet', br: '도트 DOT', nm: 'N-4001MS 무광 해바라기 샤워수전', pr: 139000 },
      { pid: 'vigo-g100', cat: 'faucet', br: 'VIGO 비고', nm: 'G-100 무광 메탈 스프레이건 세트', pr: 15000 }
    ];
    var qty = {};
    var cat = 'all';
    var totalEl = document.getElementById('bcTotal');
    var ticketEl = document.getElementById('bcTicket');
    var smsEl = document.getElementById('bcSms');
    var copyEl = document.getElementById('bcCopy');
    var resetEl = document.getElementById('bcReset');
    var coEl = document.getElementById('bcCo');
    var whoEl = document.getElementById('bcWho');
    var telEl = document.getElementById('bcTel');
    var areaEl = document.getElementById('bcArea');
    var dayEl = document.getElementById('bcDay');
    var taxEl = document.getElementById('bcTax');
    var PLACEHOLDER = '품목을 담으면 견적 문구가 여기에 만들어집니다.';

    function won(n) { return Number(n).toLocaleString('ko-KR'); }
    function val(el, fallback) {
      var v = el && el.value ? String(el.value).trim() : '';
      return v || fallback;
    }
    function picked() {
      return ITEMS.filter(function (it) { return qty[it.pid] > 0; });
    }
    function supply() {
      return picked().reduce(function (s, it) { return s + it.pr * qty[it.pid]; }, 0);
    }

    function render() {
      var rows = ITEMS.filter(function (it) { return cat === 'all' || it.cat === cat; });
      listEl.innerHTML = '';
      rows.forEach(function (it) {
        var q = qty[it.pid] || 0;
        var row = document.createElement('div');
        row.className = 'bc-item';
        var nm = document.createElement('div');
        nm.className = 'bc-nm';
        var b = document.createElement('b');
        var br = document.createElement('i');
        br.textContent = it.br;
        b.appendChild(br);
        b.appendChild(document.createTextNode(it.nm));
        var sp = document.createElement('span');
        sp.textContent = won(it.pr) + '원' + (q > 0 ? ', 소계 ' + won(it.pr * q) + '원' : '');
        nm.appendChild(b);
        nm.appendChild(sp);

        var ctl = document.createElement('div');
        ctl.className = 'bc-qty';
        var minus = document.createElement('button');
        minus.type = 'button';
        minus.setAttribute('data-pid', it.pid);
        minus.setAttribute('data-d', '-1');
        minus.setAttribute('aria-label', it.nm + ' 수량 줄이기');
        minus.textContent = '−';
        if (q <= 0) minus.disabled = true;
        var num = document.createElement('b');
        num.textContent = q;
        num.setAttribute('aria-label', it.nm + ' 수량');
        var plus = document.createElement('button');
        plus.type = 'button';
        plus.setAttribute('data-pid', it.pid);
        plus.setAttribute('data-d', '1');
        plus.setAttribute('aria-label', it.nm + ' 수량 늘리기');
        plus.textContent = '+';
        ctl.appendChild(minus);
        ctl.appendChild(num);
        ctl.appendChild(plus);

        row.appendChild(nm);
        row.appendChild(ctl);
        listEl.appendChild(row);
      });
      update();
    }

    function ticket() {
      var items = picked();
      var s = supply();
      var lines = ['[디엠세라믹 B2B 자재 견적 요청]'];
      lines.push('업체명: ' + val(coEl, '(미기재)'));
      lines.push('담당자: ' + val(whoEl, '(미기재)'));
      lines.push('연락처: ' + val(telEl, '(미기재)'));
      lines.push('납품지역: ' + val(areaEl, '(미기재)'));
      lines.push('희망 납품일: ' + val(dayEl, '(미기재)'));
      lines.push('세금계산서: ' + (taxEl ? taxEl.value : '필요'));
      lines.push('');
      lines.push('[요청 품목]');
      if (!items.length) {
        lines.push('- (품목을 담아 주세요)');
      } else {
        items.forEach(function (it) {
          lines.push('- ' + it.br + ' ' + it.nm + ' × ' + qty[it.pid] + ' = ' + won(it.pr * qty[it.pid]) + '원');
        });
        var vat = Math.round(s * 0.1);
        lines.push('');
        lines.push('공급가액: ' + won(s) + '원');
        lines.push('VAT(10%): ' + won(vat) + '원');
        lines.push('합계: ' + won(s + vat) + '원');
      }
      lines.push('');
      lines.push('출고 가능 여부와 납품일 확인 부탁드립니다. (금액은 자재 기준가, VAT 별도)');
      lines.push('디엠세라믹, 프렌드인테리어 010-3980-7566');
      return lines.join('\n');
    }

    function update() {
      var s = supply();
      if (totalEl) totalEl.textContent = won(s) + '원';
      var txt = ticket();
      if (ticketEl) ticketEl.textContent = txt;
      var empty = s === 0;
      if (smsEl) {
        smsEl.setAttribute('href', empty ? 'sms:010-3980-7566' : 'sms:010-3980-7566?body=' + encodeURIComponent(txt));
        smsEl.setAttribute('aria-disabled', empty ? 'true' : 'false');
        smsEl.style.opacity = empty ? '0.55' : '';
      }
      if (copyEl) copyEl.disabled = empty;
    }

    listEl.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('button[data-pid]') : null;
      if (!btn) return;
      var pid = btn.getAttribute('data-pid');
      var d = parseInt(btn.getAttribute('data-d'), 10);
      var next = (qty[pid] || 0) + d;
      if (next < 0) next = 0;
      if (next > 99) next = 99;
      qty[pid] = next;
      render();
    });

    Array.prototype.slice.call(document.querySelectorAll('.bc-chip')).forEach(function (c) {
      c.addEventListener('click', function () {
        cat = c.getAttribute('data-cat');
        Array.prototype.slice.call(document.querySelectorAll('.bc-chip')).forEach(function (o) {
          var on = o === c;
          o.classList.toggle('on', on);
          o.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        render();
      });
    });

    [coEl, whoEl, telEl, areaEl, dayEl].forEach(function (el) {
      if (el) el.addEventListener('input', update);
      if (el) el.addEventListener('change', update);
    });
    if (taxEl) taxEl.addEventListener('change', update);

    if (smsEl) {
      smsEl.addEventListener('click', function (e) {
        if (supply() === 0) {
          e.preventDefault();
          if (ticketEl) ticketEl.textContent = '품목을 먼저 담아 주세요.\n\n' + ticketEl.textContent;
        }
      });
    }
    if (copyEl) {
      copyEl.addEventListener('click', function () { fiCopy(ticketEl.textContent, copyEl); });
    }
    if (resetEl) {
      resetEl.addEventListener('click', function () {
        qty = {};
        render();
      });
    }

    if (ticketEl) ticketEl.textContent = PLACEHOLDER;
    render();
  }

  /* ---------- 자재 규격 안내 아코디언 ---------- */
  Array.prototype.slice.call(document.querySelectorAll('.gd-btn')).forEach(function (b) {
    b.addEventListener('click', function () {
      var item = b.parentNode;
      var open = item.classList.toggle('open');
      b.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });
})();
