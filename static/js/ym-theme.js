(function () {
  var t = null;
  try { t = localStorage.getItem('ym-theme'); } catch (e) {}
  if (t !== 'light' && t !== 'dark') {
    t = 'dark';
  }
  document.documentElement.setAttribute('data-theme', t);

  function syncPageTheme(mode) {
    var dark = mode === 'dark';
    document.documentElement.setAttribute('data-theme', mode);
    if (document.body) {
      document.body.classList.toggle('as-dark-mode', dark);
    }
    if (typeof window.setAuroraTheme === 'function') {
      window.setAuroraTheme(dark);
    }
    var sw = document.getElementById('theme-switch');
    if (sw) sw.setAttribute('aria-checked', String(dark));
  }

  function mountGuideButton() {
    var sw = document.getElementById('theme-switch') || document.querySelector('.ym-pill-switch');
    if (!sw || !sw.parentElement || sw.parentElement.querySelector('.ym-guide-button')) return;
    var guide = document.createElement('button');
    guide.className = 'ym-guide-button';
    guide.type = 'button';
    guide.setAttribute('data-guide-open', '');
    guide.textContent = '?';
    guide.setAttribute('aria-label', 'Open YojanaMitra user guide');
    guide.title = 'YojanaMitra user guide';
    sw.parentElement.insertBefore(guide, sw.nextSibling);
  }

  function mountSwitch() {
    syncPageTheme(document.documentElement.getAttribute('data-theme') || 'dark');
    if (document.getElementById('theme-switch')) { mountGuideButton(); return; }

    var slot = document.querySelector('.ym-pill-theme-slot');
    var bar = document.getElementById('utility-bar');
    var btn = document.createElement('button');
    btn.className = 'ym-theme-switch';
    btn.id = 'theme-switch';
    btn.type = 'button';
    btn.setAttribute('role', 'switch');
    btn.setAttribute('aria-label', 'Toggle light and dark theme');
    btn.setAttribute('aria-checked', String((document.documentElement.getAttribute('data-theme') || 'dark') === 'dark'));
    btn.innerHTML =
      '<svg class="ic sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>' +
      '<svg class="ic moon" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>' +
      '<span class="knob"></span>';

    btn.addEventListener('click', function () {
      var cur = document.documentElement.getAttribute('data-theme') || 'dark';
      var next = cur === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('ym-theme', next); } catch (e) {}
      syncPageTheme(next);
    });

    if (slot) {
      slot.appendChild(btn);
    } else if (bar) {
      bar.insertBefore(btn, bar.firstChild);
    } else {
      btn.classList.add('ym-theme-switch-floating');
      document.body.appendChild(btn);
    }
    mountGuideButton();
  }

  window.YMTheme = {
    get: function () { return document.documentElement.getAttribute('data-theme') || 'dark'; },
    set: function (mode) {
      try { localStorage.setItem('ym-theme', mode); } catch (e) {}
      syncPageTheme(mode);
    },
    toggle: function () {
      var next = window.YMTheme.get() === 'dark' ? 'light' : 'dark';
      window.YMTheme.set(next);
    }
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountSwitch);
  } else {
    mountSwitch();
  }

  if (!document.querySelector('script[src*="ym-tooltip.js"]')) {
    var ts = document.createElement('script');
    ts.src = 'js/ym-tooltip.js?v=1';
    ts.defer = true;
    document.head.appendChild(ts);
  }
})();
