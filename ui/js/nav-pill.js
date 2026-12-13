(function () {
  'use strict';
  var header = document.getElementById('global-header');
  if (!header || header.querySelector('.ym-nav-pill')) return;

  var oldThemeButton = header.querySelector('.nav-theme-toggle');
  if (oldThemeButton) oldThemeButton.remove();
  var actions = header.querySelector('.header-actions');
  if (!actions) return;

  var isDashboardPage = /(?:^|\/)dashboard(?:\.html)?\/?$/.test(location.pathname);
  var isVaultPage = /(?:^|\/)vault(?:\.html)?\/?$/.test(location.pathname);
  var hidePaletteControl = isDashboardPage || isVaultPage;
  var pill = document.createElement('div');
  pill.className = 'ym-nav-pill';
  pill.setAttribute('role', 'group');
  pill.setAttribute('aria-label', 'Display and language settings');
  pill.innerHTML = '<div class="ym-pill-theme-slot"></div>' +
    (hidePaletteControl ? '' : '<button type="button" class="ym-pill-palette" aria-label="Choose display theme" title="Choose display theme"><i class="fa-solid fa-palette" aria-hidden="true"></i></button>') +
    '<div class="ym-pill-language-slot"></div>' +
    (hidePaletteControl ? '' : '<div class="ym-pill-popover" hidden><button type="button" data-mode="dark"><i class="fa-solid fa-moon"></i> Dark appearance</button><button type="button" data-mode="light"><i class="fa-regular fa-sun"></i> Light appearance</button></div>');
  document.body.appendChild(pill);
  function alignPillWithMainNav() {
    var headerRect = header.getBoundingClientRect();
    pill.style.top = Math.max(0, headerRect.top) + 'px';
    if (headerRect.height > 0) pill.style.height = headerRect.height + 'px';
  }
  alignPillWithMainNav();
  window.addEventListener('resize', alignPillWithMainNav, {passive:true});
  if (window.MutationObserver) new MutationObserver(alignPillWithMainNav).observe(header, {attributes:true, attributeFilter:['style']});
  var languageSlot = pill.querySelector('.ym-pill-language-slot');
  var translateWrap = document.getElementById('header-translate-wrap');
  var motionToggle = document.getElementById('perf-motion-toggle');
  if (translateWrap) {
    languageSlot.appendChild(translateWrap);
  } else {
    languageSlot.innerHTML = '<button type="button" class="ym-pill-language" aria-label="Language" title="Language"><i class="fa-solid fa-globe" aria-hidden="true"></i></button><div class="ym-pill-language-menu" hidden><button type="button" data-lang="en">English</button><button type="button" data-lang="hi">हिन्दी</button><button type="button" data-lang="kn">ಕನ್ನಡ</button><button type="button" data-lang="ta">தமிழ்</button><button type="button" data-lang="te">తెలుగు</button><button type="button" data-lang="ml">മലയാളം</button><button type="button" data-lang="bn">বাংলা</button><button type="button" data-lang="mr">मराठी</button></div>';
  }
  var isAllSchemesPage = /(?:^|\/)all[-_]schemes(?:\.html)?(?:$|[?#])/.test(location.pathname + location.search + location.hash);
  if (motionToggle && isAllSchemesPage) pill.appendChild(motionToggle);
  else if (motionToggle) motionToggle.remove();
  var utilityBar = document.getElementById('utility-bar');
  if (utilityBar && utilityBar.children.length === 0) utilityBar.style.setProperty('display', 'none', 'important');

  function savedCenterAccess() {
    try { return sessionStorage.getItem('ym-local-admin-active') === '1'; } catch (error) { return false; }
  }
  function saveCenterAccess(active) {
    try {
      if (active) sessionStorage.setItem('ym-local-admin-active', '1');
      else sessionStorage.removeItem('ym-local-admin-active');
    } catch (error) {}
  }
  function syncCyberCenterTab() {
    var nav = header.querySelector('nav');
    if (!nav) return;
    var tab = nav.querySelector('#cyber-center-tab');
    var existingCenterLink = nav.querySelector('a[href*="local_admin.html"]');
    if (existingCenterLink && existingCenterLink.classList.contains('active')) return;
    if (!tab && existingCenterLink) tab = existingCenterLink;
    if (!tab) {
      tab = document.createElement('a');
      tab.id = 'cyber-center-tab';
      tab.href = 'local_admin.html';
      tab.textContent = 'Cyber Center';
      nav.appendChild(tab);
    }
    tab.style.display = savedCenterAccess() ? '' : 'none';
    function refresh() {
      fetch('/api/local-admin/me', {credentials:'include',cache:'no-store'})
        .then(function (response) {
          if (response.ok) return response.json().then(function (data) {
            var allowed = !!data.is_local_admin;
            saveCenterAccess(allowed);
            tab.style.display = allowed ? '' : 'none';
            if (allowed) tab.title = data.center_name || 'Cyber Center tools';
          });
          if (response.status === 401 || response.status === 403) {
            saveCenterAccess(false);
            tab.style.display = 'none';
          }
        })
        .catch(function () { if (savedCenterAccess()) tab.style.display = ''; });
    }
    refresh();
    window.addEventListener('focus', refresh);
    window.addEventListener('pageshow', function (event) { if (event.persisted) refresh(); });
    window.setInterval(refresh, 60000);
  }
  syncCyberCenterTab();

  function currentTheme() {
    if (window.YMTheme && typeof window.YMTheme.get === 'function') return window.YMTheme.get();
    try { return localStorage.getItem('ym-center-theme') || 'dark'; } catch (error) { return 'dark'; }
  }
  function applyTheme(mode) {
    if (window.YMTheme && typeof window.YMTheme.set === 'function') {
      window.YMTheme.set(mode);
    } else if (typeof window.setCenterTheme === 'function') {
      window.setCenterTheme(mode);
    } else {
      document.documentElement.setAttribute('data-theme', mode);
      document.body.classList.toggle('as-dark-mode', mode === 'dark');
      try { localStorage.setItem('ym-theme', mode); } catch (error) {}
    }
    updateThemeControls();
  }
  function updateThemeControls() {
    var mode = currentTheme();
    var switchButton = pill.querySelector('.ym-theme-switch, .ym-pill-switch');
    if (switchButton) switchButton.setAttribute('aria-checked', String(mode === 'dark'));
    pill.querySelectorAll('[data-mode]').forEach(function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.mode === mode));
    });
  }

  if (!window.YMTheme) {
    var switchButton = document.createElement('button');
    switchButton.type = 'button';
    switchButton.className = 'ym-pill-switch';
    switchButton.setAttribute('role', 'switch');
    switchButton.setAttribute('aria-label', 'Toggle light and dark theme');
    switchButton.innerHTML = '<svg class="sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg><span class="knob"></span>';
    pill.querySelector('.ym-pill-theme-slot').appendChild(switchButton);
    switchButton.addEventListener('click', function () { applyTheme(currentTheme() === 'dark' ? 'light' : 'dark'); });
  }

  var guideSlot = pill.querySelector('.ym-pill-theme-slot');
  if (guideSlot && !guideSlot.querySelector('.ym-guide-button')) {
    var guideButton = document.createElement('button');
    guideButton.className = 'ym-guide-button';
    guideButton.type = 'button';
    guideButton.setAttribute('data-guide-open', '');
    guideButton.textContent = '?';
    guideButton.setAttribute('aria-label', 'Open YojanaMitra user guide');
    guideButton.title = 'YojanaMitra user guide';
    guideSlot.appendChild(guideButton);
  }

  var popover = pill.querySelector('.ym-pill-popover');
  var paletteButton = pill.querySelector('.ym-pill-palette');
  if (paletteButton && popover) {
    paletteButton.addEventListener('click', function (event) {
      event.stopPropagation();
      popover.hidden = !popover.hidden;
      updateThemeControls();
    });
    popover.addEventListener('click', function (event) {
      var button = event.target.closest('[data-mode]');
      if (!button) return;
      applyTheme(button.dataset.mode);
      popover.hidden = true;
    });
  }
  var languageButton = pill.querySelector('.ym-pill-language');
  var languageMenu = pill.querySelector('.ym-pill-language-menu');
  if (languageButton && languageMenu) {
    languageButton.addEventListener('click', function (event) {
      event.stopPropagation();
      languageMenu.hidden = !languageMenu.hidden;
    });
    languageMenu.addEventListener('click', function (event) {
      var button = event.target.closest('[data-lang]');
      if (!button) return;
      if (window.YMTranslate) window.YMTranslate.set(button.dataset.lang);
      languageMenu.hidden = true;
    });
  }
  document.addEventListener('click', function (event) {
    if (!pill.contains(event.target)) { if (popover) popover.hidden = true; if (languageMenu) languageMenu.hidden = true; }
  });
  updateThemeControls();
})();
