/* Apple Liquid Glass Custom Select — replaces native OS <select> dropdowns app-wide */
(function () {
  if (window.__ymAppleSelectLoaded) return;
  window.__ymAppleSelectLoaded = true;

  var STYLE_ID = 'ym-asel-styles';
  function injectStyles() {
    if (document.getElementById(STYLE_ID)) return;
    var s = document.createElement('style');
    s.id = STYLE_ID;
    s.textContent =
      '.ym-asel-native{position:absolute!important;opacity:0!important;pointer-events:none!important;width:1px!important;height:1px!important;margin:0!important;padding:0!important;border:0!important;}' +
      '.ym-asel-wrap{position:relative;display:inline-flex;width:100%;align-items:center;}' +
      '.ym-asel-btn{width:100%;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 14px;border-radius:12px;background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.14);color:#f4f4f6;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Inter",sans-serif;font-size:13.5px;font-weight:500;text-align:left;cursor:pointer;transition:border-color .16s ease,background .16s ease,box-shadow .16s ease;outline:none;min-height:40px;}' +
      '.ym-asel-btn:hover{background:rgba(255,255,255,0.09);border-color:rgba(255,255,255,0.22);}' +
      '.ym-asel-btn.open,.ym-asel-btn:focus-visible{border-color:rgba(249,115,22,0.72);box-shadow:0 0 0 3px rgba(249,115,22,0.14);}' +
      '.ym-asel-btn.is-placeholder .ym-asel-lbl{color:#8b8d93;}' +
      '.ym-asel-btn:disabled{opacity:.5;cursor:not-allowed;}' +
      '.ym-asel-lbl{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}' +
      '.ym-asel-chev{width:14px;height:14px;flex-shrink:0;color:#8b8d93;transition:transform .18s ease;}' +
      '.ym-asel-btn.open .ym-asel-chev{transform:rotate(180deg);color:#f97316;}' +
      '.ym-asel-menu{position:fixed;z-index:100050;min-width:180px;max-height:280px;overflow-y:auto;padding:6px;border-radius:14px;background:rgba(24,24,27,0.94);backdrop-filter:blur(28px) saturate(180%);-webkit-backdrop-filter:blur(28px) saturate(180%);border:1px solid rgba(255,255,255,0.14);box-shadow:0 22px 60px rgba(0,0,0,0.78),inset 0 1px 0 rgba(255,255,255,0.10);display:none;flex-direction:column;gap:2px;}' +
      '.ym-asel-menu.open{display:flex;animation:ymAselIn .14s cubic-bezier(.22,1,.36,1);}' +
      '@keyframes ymAselIn{from{opacity:0;transform:translateY(-4px) scale(.98)}to{opacity:1;transform:translateY(0) scale(1)}}' +
      '.ym-asel-menu::-webkit-scrollbar{width:5px;}' +
      '.ym-asel-menu::-webkit-scrollbar-thumb{background:rgba(255,255,255,0.18);border-radius:999px;}' +
      '.ym-asel-opt{display:flex;align-items:center;justify-content:space-between;gap:10px;width:100%;padding:8px 11px;border:none;border-radius:9px;background:transparent;color:#e4e4e7;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Inter",sans-serif;font-size:13px;font-weight:500;text-align:left;cursor:pointer;transition:background .12s ease,color .12s ease;}' +
      '.ym-asel-opt:hover{background:rgba(255,255,255,0.09);color:#ffffff;}' +
      '.ym-asel-opt.sel{background:rgba(249,115,22,0.16);color:#fb923c;font-weight:600;}' +
      '.ym-asel-opt:disabled{opacity:.4;cursor:not-allowed;}' +
      '.ym-asel-chk{width:14px;height:14px;flex-shrink:0;color:#f97316;opacity:0;}' +
      '.ym-asel-opt.sel .ym-asel-chk{opacity:1;}' +
      ':root[data-theme="light"] .ym-asel-btn{background:rgba(255,255,255,0.88);border-color:rgba(15,23,42,0.14);color:#0f172a;}' +
      ':root[data-theme="light"] .ym-asel-btn.is-placeholder .ym-asel-lbl{color:#64748b;}' +
      ':root[data-theme="light"] #profileModal .ym-asel-btn,:root[data-theme="light"] .ym-modal .ym-asel-btn{background:rgba(255,255,255,0.06);border-color:rgba(255,255,255,0.14);color:#f4f4f6;}' +
      ':root[data-theme="light"] #profileModal .ym-asel-btn.is-placeholder .ym-asel-lbl,:root[data-theme="light"] .ym-modal .ym-asel-btn.is-placeholder .ym-asel-lbl{color:#8b8d93;}';
    document.head.appendChild(s);
  }

  var activeMenu = null;
  var activeBtn = null;

  function closeActive() {
    if (activeMenu) activeMenu.classList.remove('open');
    if (activeBtn) activeBtn.classList.remove('open');
    activeMenu = null;
    activeBtn = null;
  }

  document.addEventListener('click', function (e) {
    if (!activeMenu) return;
    if (activeMenu.contains(e.target) || (activeBtn && activeBtn.contains(e.target))) return;
    closeActive();
  }, true);

  window.addEventListener('resize', closeActive);
  document.addEventListener('scroll', function (e) {
    if (activeMenu && activeMenu.contains(e.target)) return;
    closeActive();
  }, true);

  // Intercept programmatic select.value = x so UI stays synced
  var valDesc = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value');
  if (valDesc && valDesc.set && !HTMLSelectElement.prototype.__ymAselPatched) {
    HTMLSelectElement.prototype.__ymAselPatched = true;
    Object.defineProperty(HTMLSelectElement.prototype, 'value', {
      configurable: true,
      enumerable: valDesc.enumerable,
      get: function () { return valDesc.get.call(this); },
      set: function (v) {
        valDesc.set.call(this, v);
        if (this.__ymSync) this.__ymSync();
      }
    });
  }

  function enhanceSelect(sel) {
    if (!sel || sel.__ymEnhanced || sel.multiple || sel.hasAttribute('data-no-apple-select')) return;
    if (sel.size && sel.size > 1) return;
    sel.__ymEnhanced = true;
    injectStyles();

    var wrap = document.createElement('div');
    wrap.className = 'ym-asel-wrap';
    sel.parentNode.insertBefore(wrap, sel);
    wrap.appendChild(sel);
    sel.classList.add('ym-asel-native');

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ym-asel-btn';
    btn.innerHTML =
      '<span class="ym-asel-lbl"></span>' +
      '<svg class="ym-asel-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6l4 4 4-4"/></svg>';
    wrap.appendChild(btn);

    var menu = document.createElement('div');
    menu.className = 'ym-asel-menu';
    menu.setAttribute('role', 'listbox');
    document.body.appendChild(menu);

    function syncLabel() {
      var opt = sel.options[sel.selectedIndex];
      var lbl = btn.querySelector('.ym-asel-lbl');
      lbl.textContent = opt ? opt.textContent : 'Select…';
      btn.classList.toggle('is-placeholder', !opt || opt.value === '');
      btn.disabled = !!sel.disabled;
    }

    function buildOptions() {
      menu.innerHTML = '';
      Array.from(sel.options).forEach(function (opt, idx) {
        var item = document.createElement('button');
        item.type = 'button';
        item.className = 'ym-asel-opt' + (idx === sel.selectedIndex ? ' sel' : '');
        item.disabled = !!opt.disabled;
        item.innerHTML =
          '<span></span>' +
          '<svg class="ym-asel-chk" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 8.5l3 3 6-6"/></svg>';
        item.firstChild.textContent = opt.textContent;
        item.onclick = function () {
          if (opt.disabled) return;
          sel.selectedIndex = idx;
          valDesc.set.call(sel, opt.value);
          syncLabel();
          closeActive();
          sel.dispatchEvent(new Event('input', { bubbles: true }));
          sel.dispatchEvent(new Event('change', { bubbles: true }));
        };
        menu.appendChild(item);
      });
    }

    sel.__ymSync = syncLabel;
    sel.addEventListener('change', syncLabel);

    var mo = new MutationObserver(function () {
      syncLabel();
      if (activeMenu === menu) buildOptions();
    });
    mo.observe(sel, { childList: true, subtree: true, attributes: true, attributeFilter: ['disabled'] });

    btn.onclick = function (e) {
      e.preventDefault();
      e.stopPropagation();
      if (sel.disabled) return;
      if (activeMenu === menu) { closeActive(); return; }
      closeActive();
      buildOptions();
      var r = btn.getBoundingClientRect();
      menu.style.width = Math.max(r.width, 180) + 'px';
      menu.style.left = Math.min(r.left, window.innerWidth - Math.max(r.width, 180) - 12) + 'px';
      menu.classList.add('open');
      var mh = Math.min(280, menu.scrollHeight || 220);
      if (r.bottom + 6 + mh > window.innerHeight - 12 && r.top - 6 - mh > 12) {
        menu.style.top = (r.top - 6 - mh) + 'px';
      } else {
        menu.style.top = (r.bottom + 6) + 'px';
      }
      btn.classList.add('open');
      activeMenu = menu;
      activeBtn = btn;
      var selEl = menu.querySelector('.ym-asel-opt.sel');
      if (selEl) selEl.scrollIntoView({ block: 'nearest' });
    };

    syncLabel();
  }

  function scanAll(root) {
    (root || document).querySelectorAll('select').forEach(enhanceSelect);
  }

  function boot() {
    scanAll(document);
    var docObs = new MutationObserver(function (muts) {
      muts.forEach(function (m) {
        m.addedNodes.forEach(function (n) {
          if (n.nodeType !== 1) return;
          if (n.tagName === 'SELECT') enhanceSelect(n);
          else if (n.querySelectorAll) n.querySelectorAll('select').forEach(enhanceSelect);
        });
      });
    });
    docObs.observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
