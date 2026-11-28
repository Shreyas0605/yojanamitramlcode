/* Apple-style Animated Gauge (vanilla JS port of Gauge / gauge-1.tsx) */
(function () {
  var COLORS = {
    danger: '#ef4444',
    warning: '#f59e0b',
    info: '#3b82f6',
    success: '#22c55e'
  };

  function resolveColor(val, primary) {
    if (primary && COLORS[primary]) return COLORS[primary];
    if (primary) return primary;
    if (val <= 25) return COLORS.danger;
    if (val <= 50) return COLORS.warning;
    if (val <= 75) return COLORS.info;
    return COLORS.success;
  }

  function renderGauge(host, opts) {
    if (!host) return;
    opts = opts || {};
    var targetVal = Math.max(0, Math.min(100, Number(opts.value != null ? opts.value : (host.dataset.value || 95))));
    var size = Number(opts.size || host.dataset.size || 72);
    var strokeWidth = Number(opts.strokeWidth || 10);
    var gapPercent = Number(opts.gapPercent != null ? opts.gapPercent : 5);
    var tickMarks = opts.tickMarks !== false;
    var gradient = opts.gradient !== false;
    var glow = opts.glowEffect !== false;
    var primaryColor = resolveColor(targetVal, opts.primary || host.dataset.primary || 'success');
    var secondaryColor = opts.secondary || 'rgba(255, 255, 255, 0.14)';

    var circleSize = 100;
    var radius = circleSize / 2 - strokeWidth / 2;
    var circumference = 2 * Math.PI * radius;
    var percentToPx = circumference / 100;
    var gradId = 'ymGaugeGrad_' + Math.random().toString(36).slice(2, 8);

    var ticksHtml = '';
    if (tickMarks) {
      var tickRadius = radius - strokeWidth / 2 - 1;
      for (var i = 0; i <= 8; i++) {
        var ang = (-90 + (i / 8) * 360) * (Math.PI / 180);
        var x1 = circleSize / 2 + (tickRadius - 5) * Math.cos(ang);
        var y1 = circleSize / 2 + (tickRadius - 5) * Math.sin(ang);
        var x2 = circleSize / 2 + tickRadius * Math.cos(ang);
        var y2 = circleSize / 2 + tickRadius * Math.sin(ang);
        ticksHtml += '<line x1="' + x1.toFixed(2) + '" y1="' + y1.toFixed(2) + '" x2="' + x2.toFixed(2) + '" y2="' + y2.toFixed(2) + '" stroke="currentColor" stroke-width="1" opacity="0.28" />';
      }
    }

    var glowStyle = glow
      ? 'filter:drop-shadow(0 0 3px ' + primaryColor + '66) drop-shadow(0 0 8px ' + primaryColor + '33);'
      : '';

    host.innerHTML =
      '<svg viewBox="0 0 100 100" width="' + size + '" height="' + size + '" fill="none" style="user-select:none;display:block;' + glowStyle + '">' +
      (gradient
        ? '<defs><linearGradient id="' + gradId + '" x1="0%" y1="0%" x2="100%" y2="0%">' +
          '<stop offset="0%" stop-color="' + primaryColor + '" stop-opacity="0.45" />' +
          '<stop offset="100%" stop-color="' + primaryColor + '" stop-opacity="1" /></linearGradient></defs>'
        : '') +
      ticksHtml +
      '<circle class="ym-g-sec" cx="50" cy="50" r="' + radius + '" stroke="' + secondaryColor + '" stroke-width="' + strokeWidth + '" stroke-linecap="round" style="transform-origin:50% 50%;" />' +
      '<circle class="ym-g-pri" cx="50" cy="50" r="' + radius + '" stroke="' + (gradient ? 'url(#' + gradId + ')' : primaryColor) + '" stroke-width="' + strokeWidth + '" stroke-linecap="round" style="transform-origin:50% 50%;transform:rotate(-90deg);" />' +
      '<text class="ym-g-txt" x="50" y="50" text-anchor="middle" dominant-baseline="middle" fill="#f4f4f6" font-size="28" font-weight="700" style="user-select:none;">0</text>' +
      '</svg>';

    var secEl = host.querySelector('.ym-g-sec');
    var priEl = host.querySelector('.ym-g-pri');
    var txtEl = host.querySelector('.ym-g-txt');

    function setFrame(pct) {
      var pLen = Math.max(0, pct * percentToPx);
      priEl.style.strokeDasharray = pLen.toFixed(2) + ' ' + circumference.toFixed(2);
      priEl.style.opacity = pct < 0.5 ? '0' : '1';

      var sub = pct < gapPercent * 2 ? pct : gapPercent * 2;
      var sLen = Math.max(0, (100 - pct) * percentToPx - sub * percentToPx);
      var sRot = 270 - (pct < gapPercent * 2 ? 0.5 * pct : gapPercent) * 3.6;
      secEl.style.strokeDasharray = sLen.toFixed(2) + ' ' + circumference.toFixed(2);
      secEl.style.transform = 'rotate(' + sRot.toFixed(2) + 'deg) scaleY(-1)';
      secEl.style.opacity = pct > 100 - gapPercent * 2 ? '0' : '1';

      txtEl.textContent = String(Math.round(pct));
    }

    var animated = false;
    function startAnim() {
      if (animated) return;
      animated = true;
      var dur = Number(opts.duration || 1100);
      var t0 = performance.now();
      function step(now) {
        var p = Math.min(1, (now - t0) / dur);
        var eased = 1 - Math.pow(1 - p, 3);
        setFrame(targetVal * eased);
        if (p < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    }

    setFrame(0);
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        if (entries.some(function (e) { return e.isIntersecting; })) {
          io.disconnect();
          startAnim();
        }
      }, { threshold: 0.2 });
      io.observe(host);
    } else {
      startAnim();
    }
  }

  function bootAll() {
    document.querySelectorAll('.ym-gauge[data-value]').forEach(function (el) {
      renderGauge(el);
    });
  }

  window.YMGauge = { render: renderGauge, bootAll: bootAll };
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootAll);
  } else {
    bootAll();
  }
})();
