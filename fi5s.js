/* 프렌드인테리어 5초 진입 개편 — 시공사례 검색, 유형 필터, 썸네일 보기 (2026-12-25)
   - 현재 페이지 즉시 검색 + cases-index.json 로 전체 현장 검색
   - 욕실(습식) 글에 실제 근거가 있는 항목만 샤워형/욕조형으로 분류(data-wt)
   - 카드 보기 / 썸네일 보기(2열) 전환. 썸네일을 누르면 그 상세 카드로 펼침
   기존 article.case DOM(텍스트, 이미지, ID 앵커)은 지우거나 새로 만들지 않는다. */
(function () {
  'use strict';
  var root = document.getElementById('ctools');
  if (!root) return;

  var input = document.getElementById('cSearch');
  var clearBtn = document.getElementById('cSearchClear');
  var typeBox = root.querySelector('.c-type');
  var typeBtns = Array.prototype.slice.call(root.querySelectorAll('.ct-b'));
  var viewBtns = Array.prototype.slice.call(root.querySelectorAll('.cv-b'));
  var countEl = document.getElementById('cCount');
  var allBox = document.getElementById('cAll');
  var emptyEl = document.getElementById('cEmpty');
  var cases = Array.prototype.slice.call(document.querySelectorAll('article.case'));
  if (!cases.length) return;
  var groups = Array.prototype.slice.call(document.querySelectorAll('.case-group'));
  var boards = Array.prototype.slice.call(document.querySelectorAll('.cases'));
  var page = (location.pathname.split('/').pop() || 'cases.html').toLowerCase();
  if (page === '') page = 'index.html';
  var state = { q: '', type: 'all', view: 'card' };
  var indexData = null, indexPromise = null, indexFailed = false;
  var textCache = [];

  function norm(s) {
    return String(s || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }
  function textOf(c, i) {
    if (textCache[i] == null) {
      var t = c.textContent || '';
      var imgs = c.querySelectorAll('img');
      for (var k = 0; k < imgs.length; k++) t += ' ' + (imgs[k].getAttribute('alt') || '');
      textCache[i] = norm(t);
    }
    return textCache[i];
  }
  function tokensOf(q) {
    return norm(q).split(' ').filter(Boolean);
  }
  function hasAll(text, tokens) {
    for (var i = 0; i < tokens.length; i++) if (text.indexOf(tokens[i]) < 0) return false;
    return true;
  }
  function loadIndex() {
    if (indexData || indexFailed) return Promise.resolve(indexData);
    if (indexPromise) return indexPromise;
    indexPromise = fetch('cases-index.json').then(function (r) {
      if (!r.ok) throw new Error('index ' + r.status);
      return r.json();
    }).then(function (d) {
      indexData = d;
      return d;
    }).catch(function () {
      indexFailed = true;
      return null;
    });
    return indexPromise;
  }
  function pageNo(p) {
    if (!indexData || !indexData.pages) return '';
    var n = indexData.pages.indexOf(p);
    return n < 0 ? '' : (n + 1) + '페이지';
  }

  function renderAll(tokens, localShown) {
    if (!allBox) return;
    var items = (indexData && indexData.items) || [];
    while (allBox.firstChild) allBox.removeChild(allBox.firstChild);
    if (!tokens.length || !indexData) {
      allBox.hidden = true;
      return;
    }
    var hits = [];
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      if (it.p === page) continue;
      if (state.type !== 'all' && it.wt !== state.type) continue;
      if (!hasAll(it.k || '', tokens)) continue;
      hits.push(it);
    }
    var total = hits.length + localShown;
    var head = document.createElement('p');
    head.className = 'ca-head';
    head.textContent = '전체 현장 검색, ' + total + '건 일치' +
      (hits.length ? ' (다른 페이지 ' + hits.length + '건)' : '');
    allBox.appendChild(head);
    if (total === 0) {
      var none = document.createElement('p');
      none.className = 'ca-none';
      none.textContent = '일치하는 현장이 없습니다. 지역 이름이나 자재 이름으로 다시 검색해 보세요.';
      allBox.appendChild(none);
      allBox.hidden = false;
      return;
    }
    var show = hits.slice(0, 10);
    for (var j = 0; j < show.length; j++) {
      var h = show[j];
      var a = document.createElement('a');
      a.className = 'ca-item';
      a.href = h.p + '#' + h.id;
      var meta = document.createElement('span');
      meta.className = 'ca-p';
      meta.textContent = (pageNo(h.p) || h.p) + (h.d ? ', ' + h.d : '');
      var b = document.createElement('b');
      b.textContent = h.t;
      a.appendChild(meta);
      a.appendChild(b);
      allBox.appendChild(a);
    }
    if (hits.length > show.length) {
      var more = document.createElement('p');
      more.className = 'ca-more';
      more.textContent = '외 ' + (hits.length - show.length) + '건 — 검색어를 좁혀 보세요.';
      allBox.appendChild(more);
    }
    allBox.hidden = false;
  }

  function apply() {
    var tokens = tokensOf(state.q);
    var shown = 0, wet = 0;
    for (var i = 0; i < cases.length; i++) {
      var c = cases[i];
      var wt = c.getAttribute('data-wt') || '';
      if (wt) wet++;
      var ok = (!tokens.length || hasAll(textOf(c, i), tokens)) &&
               (state.type === 'all' || wt === state.type);
      c.hidden = !ok;
      if (ok) shown++;
    }
    for (var g = 0; g < groups.length; g++) {
      var arts = groups[g].getElementsByTagName('article');
      var any = false;
      for (var k = 0; k < arts.length; k++) if (!arts[k].hidden) { any = true; break; }
      groups[g].hidden = !any;
    }
    if (typeBox) {
      if (!wet) typeBox.hidden = true;
    }
    if (emptyEl) emptyEl.hidden = shown > 0;
    if (countEl) {
      var parts = [];
      if (!tokens.length && state.type === 'all') {
        parts.push('이 페이지 ' + cases.length + '현장');
      } else {
        parts.push('이 페이지 ' + shown + '현장');
        if (state.type !== 'all') parts.push(state.type === 'shower' ? '샤워형' : '욕조형');
      }
      countEl.textContent = parts.join(', ');
    }
    if (clearBtn) clearBtn.hidden = !state.q;
    if (tokens.length) {
      renderAll(tokens, shown);
      loadIndex().then(function () { renderAll(tokens, shown); updateCountWithIndex(tokens, shown); });
    } else if (allBox) {
      allBox.hidden = true;
    }
  }
  function updateCountWithIndex(tokens, localShown) {
    if (!countEl || !tokens.length || !indexData) return;
    var items = indexData.items || [];
    var n = 0;
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      if (state.type !== 'all' && it.wt !== state.type) continue;
      if (hasAll(it.k || '', tokens)) n++;
    }
    countEl.textContent = '이 페이지 ' + localShown + '현장, 전체 ' + n + '현장';
  }

  var timer = null;
  if (input) {
    input.addEventListener('input', function () {
      if (timer) clearTimeout(timer);
      var v = input.value;
      timer = setTimeout(function () {
        state.q = v;
        apply();
      }, 110);
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') {
        e.preventDefault();
        if (timer) clearTimeout(timer);
        state.q = input.value;
        apply();
        input.blur();
      }
    });
  }
  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      if (input) { input.value = ''; input.focus(); }
      state.q = '';
      apply();
    });
  }
  typeBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      state.type = b.getAttribute('data-t') || 'all';
      typeBtns.forEach(function (x) {
        var on = x === b;
        x.classList.toggle('on', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      apply();
    });
  });
  function setView(v) {
    state.view = v === 'thumb' ? 'thumb' : 'card';
    viewBtns.forEach(function (x) {
      var on = x.getAttribute('data-v') === state.view;
      x.classList.toggle('on', on);
      x.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    boards.forEach(function (b) { b.classList.toggle('cv-thumb', state.view === 'thumb'); });
  }
  viewBtns.forEach(function (b) {
    b.addEventListener('click', function () { setView(b.getAttribute('data-v')); });
  });

  /* 썸네일 보기에서 카드를 누르면 그 상세 카드로 펼친다(라이트박스 대신). */
  function expandFromThumb(e) {
    if (state.view !== 'thumb') return false;
    var t = e.target;
    var c = t && t.closest ? t.closest('article.case') : null;
    if (!c) return false;
    e.preventDefault();
    e.stopPropagation();
    setView('card');
    try { c.scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (err) { c.scrollIntoView(); }
    c.classList.add('cv-flash');
    setTimeout(function () { c.classList.remove('cv-flash'); }, 1400);
    return true;
  }
  document.addEventListener('click', function (e) { expandFromThumb(e); }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    expandFromThumb(e);
  }, true);

  apply();
})();
