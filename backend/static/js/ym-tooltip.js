/* Floating Tooltip (vanilla JS port of FloatingTooltip with 1s hover delay) */
(function () {
  var DELAY_MS = 1000;
  var tipEl = null;
  var titleEl = null;
  var descEl = null;
  var showTimer = null;
  var activeTarget = null;
  var isVisible = false;

  var targetX = 0, targetY = 0;
  var curX = 0, curY = 0;
  var prevX = 0, prevY = 0;
  var rafId = null;

  function ensureEl() {
    if (tipEl) return tipEl;
    tipEl = document.createElement('div');
    tipEl.className = 'ym-floating-tooltip';
    tipEl.setAttribute('role', 'tooltip');
    tipEl.innerHTML = '<span class="ym-ft-title"></span><span class="ym-ft-desc"></span>';
    titleEl = tipEl.querySelector('.ym-ft-title');
    descEl = tipEl.querySelector('.ym-ft-desc');
    document.body.appendChild(tipEl);
    return tipEl;
  }

  function clamp(v, min, max) {
    return Math.max(min, Math.min(max, v));
  }

  function tick() {
    if (!isVisible || !tipEl) {
      rafId = null;
      return;
    }
    curX += (targetX - curX) * 0.28;
    curY += (targetY - curY) * 0.28;
    var vx = curX - prevX;
    var vy = curY - prevY;
    prevX = curX;
    prevY = curY;

    var sx = clamp(1 + vx * 0.004, 0.92, 1.12);
    var sy = clamp(1 - vy * 0.004, 0.92, 1.12);
    var skx = clamp(vx * 0.08, -3, 3);
    var sky = clamp(vy * 0.08, -3, 3);

    var w = tipEl.offsetWidth || 160;
    var h = tipEl.offsetHeight || 40;
    var px = clamp(curX + 14, 8, window.innerWidth - w - 8);
    var py = clamp(curY + 14, 8, window.innerHeight - h - 8);

    tipEl.style.left = px.toFixed(1) + 'px';
    tipEl.style.top = py.toFixed(1) + 'px';
    tipEl.style.transform = 'scale(' + sx.toFixed(3) + ',' + sy.toFixed(3) + ') skew(' + skx.toFixed(2) + 'deg,' + sky.toFixed(2) + 'deg)';

    rafId = requestAnimationFrame(tick);
  }

  function getTooltipData(el) {
    if (!el || !el.closest) return null;
    var host = el.closest('[data-tooltip], [title], #utility-bar button, .ym-theme-switch');
    if (!host) return null;
    if (host.hasAttribute('title')) {
      var t = host.getAttribute('title');
      if (t) host.setAttribute('data-tooltip', t);
      host.removeAttribute('title');
    }
    var text = host.getAttribute('data-tooltip') || '';
    var desc = host.getAttribute('data-tooltip-desc') || '';
    if (!text) {
      var ut = host.querySelector('.util-tooltip');
      if (ut) text = (ut.textContent || '').trim();
    }
    if (!text && host.id === 'theme-switch') {
      text = 'Switch theme';
      desc = 'Toggle between Dark and Light Liquid Glass.';
    }
    if (!text) {
      var aria = host.getAttribute('aria-label');
      if (aria && host.closest('#utility-bar')) text = aria;
    }
    return text ? { host: host, text: text, desc: desc } : null;
  }

  function show(data) {
    ensureEl();
    titleEl.textContent = data.text;
    if (data.desc) {
      descEl.textContent = data.desc;
      descEl.style.display = 'block';
    } else {
      descEl.textContent = '';
      descEl.style.display = 'none';
    }
    curX = targetX;
    curY = targetY;
    prevX = curX;
    prevY = curY;
    isVisible = true;
    tipEl.classList.add('visible');
    if (!rafId) rafId = requestAnimationFrame(tick);
  }

  function hide() {
    clearTimeout(showTimer);
    showTimer = null;
    activeTarget = null;
    isVisible = false;
    if (tipEl) tipEl.classList.remove('visible');
  }

  document.addEventListener('mousemove', function (e) {
    targetX = e.clientX;
    targetY = e.clientY;
  }, { passive: true });

  document.addEventListener('mouseover', function (e) {
    var data = getTooltipData(e.target);
    if (!data) {
      if (activeTarget) hide();
      return;
    }
    if (activeTarget === data.host) return;
    hide();
    activeTarget = data.host;
    showTimer = setTimeout(function () {
      if (activeTarget === data.host) show(data);
    }, DELAY_MS);
  });

  document.addEventListener('mouseout', function (e) {
    if (!activeTarget) return;
    var rel = e.relatedTarget;
    if (!rel || !activeTarget.contains(rel)) hide();
  });

  document.addEventListener('mousedown', hide, { passive: true });
  window.addEventListener('scroll', hide, { passive: true });
})();
