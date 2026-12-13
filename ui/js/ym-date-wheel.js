/* Apple 3D Date Wheel Picker (vanilla JS port of DateWheelPicker) */
(function () {
  var ITEM_HEIGHT = 40;
  var VISIBLE_ITEMS = 5;
  var CENTER_OFFSET = Math.floor(VISIBLE_ITEMS / 2) * ITEM_HEIGHT;
  var PERSPECTIVE_ORIGIN = ITEM_HEIGHT * 2;
  var MIN_YEAR = 1920;
  var MAX_YEAR = new Date().getFullYear();

  var MONTHS = Array.from({ length: 12 }, function (_, i) {
    return new Intl.DateTimeFormat('en-US', { month: 'long' }).format(new Date(2000, i, 1));
  });
  var YEARS = [];
  for (var y = MAX_YEAR; y >= MIN_YEAR; y--) YEARS.push(y);

  function daysInMonth(year, month) {
    return new Date(year, month + 1, 0).getDate();
  }

  function createWheelColumn(opts) {
    var col = document.createElement('div');
    col.className = 'ym-wheel-col ' + (opts.className || '');
    col.style.height = (ITEM_HEIGHT * VISIBLE_ITEMS) + 'px';
    col.tabIndex = 0;
    col.setAttribute('role', 'spinbutton');
    col.setAttribute('aria-label', opts.ariaLabel || 'Select');

    var fadeTop = document.createElement('div');
    fadeTop.className = 'ym-wheel-fade top';
    fadeTop.style.height = CENTER_OFFSET + 'px';

    var fadeBot = document.createElement('div');
    fadeBot.className = 'ym-wheel-fade bottom';
    fadeBot.style.height = CENTER_OFFSET + 'px';

    var band = document.createElement('div');
    band.className = 'ym-wheel-band';
    band.style.top = CENTER_OFFSET + 'px';
    band.style.height = ITEM_HEIGHT + 'px';

    var track = document.createElement('div');
    track.className = 'ym-wheel-track';
    track.style.paddingTop = CENTER_OFFSET + 'px';
    track.style.paddingBottom = CENTER_OFFSET + 'px';

    col.appendChild(fadeTop);
    col.appendChild(fadeBot);
    col.appendChild(band);
    col.appendChild(track);

    var items = opts.items || [];
    var value = opts.value || 0;
    var currentY = -value * ITEM_HEIGHT;
    var dragging = false;
    var startY = 0;
    var startTrackY = 0;
    var lastY = 0;
    var lastTime = 0;
    var velocity = 0;
    var wheelRemainder = 0;

    function applyTransforms(yPos, animate) {
      currentY = yPos;
      track.style.transition = animate ? 'transform 0.28s cubic-bezier(0.22, 1, 0.36, 1)' : 'none';
      track.style.transform = 'translateY(' + yPos + 'px)';
      var children = track.children;
      for (var i = 0; i < children.length; i++) {
        var offset = i * ITEM_HEIGHT + yPos + CENTER_OFFSET;
        var norm = (offset - CENTER_OFFSET) / CENTER_OFFSET;
        var clamped = Math.max(-1, Math.min(1, norm));
        var rotX = -clamped * 45;
        var scale = 1 - Math.abs(clamped) * 0.2;
        var opacity = 1 - Math.abs(clamped) * 0.7;
        var el = children[i];
        el.style.transform = 'rotateX(' + rotX.toFixed(2) + 'deg) scale(' + scale.toFixed(3) + ')';
        el.style.opacity = Math.max(0.28, opacity).toFixed(3);
        el.classList.toggle('sel', i === value);
      }
    }

    function renderItems(newItems, newValue) {
      items = newItems;
      value = Math.max(0, Math.min(items.length - 1, newValue));
      track.innerHTML = '';
      items.forEach(function (item, idx) {
        var row = document.createElement('div');
        row.className = 'ym-wheel-item';
        row.style.height = ITEM_HEIGHT + 'px';
        row.style.transformOrigin = 'center center -' + PERSPECTIVE_ORIGIN + 'px';
        row.textContent = String(item);
        row.addEventListener('click', function () {
          if (Math.abs(velocity) < 50) setValue(idx, true);
        });
        track.appendChild(row);
      });
      col.setAttribute('aria-valuemin', '0');
      col.setAttribute('aria-valuemax', String(items.length - 1));
      setValue(value, false);
    }

    function setValue(idx, notify) {
      value = Math.max(0, Math.min(items.length - 1, idx));
      col.setAttribute('aria-valuenow', String(value));
      col.setAttribute('aria-valuetext', String(items[value]));
      applyTransforms(-value * ITEM_HEIGHT, true);
      if (notify && opts.onChange) opts.onChange(value);
    }

    col.addEventListener('wheel', function (e) {
      e.preventDefault();
      e.stopPropagation();
      wheelRemainder += e.deltaY * 0.3;
      var steps = Math.trunc(wheelRemainder / ITEM_HEIGHT);
      if (steps) {
        wheelRemainder -= steps * ITEM_HEIGHT;
        var next = Math.max(0, Math.min(items.length - 1, value + steps));
        if (next !== value) setValue(next, true);
      }
    }, { passive: false });

    col.addEventListener('keydown', function (e) {
      var next = value;
      if (e.key === 'ArrowUp') next = Math.max(0, value - 1);
      else if (e.key === 'ArrowDown') next = Math.min(items.length - 1, value + 1);
      else if (e.key === 'PageUp') next = Math.max(0, value - 5);
      else if (e.key === 'PageDown') next = Math.min(items.length - 1, value + 5);
      else if (e.key === 'Home') next = 0;
      else if (e.key === 'End') next = items.length - 1;
      else return;
      e.preventDefault();
      if (next !== value) setValue(next, true);
    });

    track.addEventListener('pointerdown', function (e) {
      dragging = true;
      startY = e.clientY;
      startTrackY = currentY;
      lastY = e.clientY;
      lastTime = Date.now();
      velocity = 0;
      track.setPointerCapture(e.pointerId);
    });

    track.addEventListener('pointermove', function (e) {
      if (!dragging) return;
      var now = Date.now();
      var dt = Math.max(1, now - lastTime);
      velocity = ((e.clientY - lastY) / dt) * 1000 * 0.3;
      lastY = e.clientY;
      lastTime = now;
      var minT = -(items.length - 1) * ITEM_HEIGHT;
      var raw = startTrackY + (e.clientY - startY) * 0.3;
      if (raw > 0) raw *= 0.25;
      else if (raw < minT) raw = minT + (raw - minT) * 0.25;
      applyTransforms(raw, false);
    });

    function endDrag() {
      if (!dragging) return;
      dragging = false;
      var projected = currentY + velocity * 0.18;
      var idx = Math.round(-projected / ITEM_HEIGHT);
      idx = Math.max(0, Math.min(items.length - 1, idx));
      setValue(idx, true);
    }

    track.addEventListener('pointerup', endDrag);
    track.addEventListener('pointercancel', endDrag);

    renderItems(items, value);
    return {
      el: col,
      setValue: function (idx) { setValue(idx, false); },
      updateItems: renderItems
    };
  }

  function ensureModal() {
    var existing = document.getElementById('ym-wheel-backdrop');
    if (existing) return existing;

    var bd = document.createElement('div');
    bd.id = 'ym-wheel-backdrop';
    bd.className = 'ym-wheel-backdrop';
    bd.innerHTML =
      '<div class="ym-wheel-modal" role="dialog" aria-modal="true" aria-label="Select Date of Birth">' +
      '  <div class="ym-wheel-head">' +
      '    <div><div class="ym-wheel-kicker">Date of Birth</div><div class="ym-wheel-preview" id="ym-wheel-preview"></div></div>' +
      '    <button type="button" class="ym-x" id="ym-wheel-x" aria-label="Close">✕</button>' +
      '  </div>' +
      '  <div class="ym-wheel-stage" id="ym-wheel-stage"></div>' +
      '  <div class="ym-wheel-foot">' +
      '    <button type="button" class="ym-btn ghost" id="ym-wheel-cancel">Cancel</button>' +
      '    <button type="button" class="ym-btn primary" id="ym-wheel-save">Done</button>' +
      '  </div>' +
      '</div>';
    document.body.appendChild(bd);

    var state = { day: 15, month: 5, year: 1995 };
    var stage = bd.querySelector('#ym-wheel-stage');
    var preview = bd.querySelector('#ym-wheel-preview');

    function updatePreview() {
      var d = new Date(state.year, state.month, state.day);
      preview.textContent = d.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
    }

    function dayList() {
      var n = daysInMonth(state.year, state.month);
      return Array.from({ length: n }, function (_, i) { return i + 1; });
    }

    var dayCol = createWheelColumn({
      items: dayList(),
      value: state.day - 1,
      className: 'w-day',
      ariaLabel: 'Select day',
      onChange: function (idx) {
        state.day = idx + 1;
        updatePreview();
      }
    });

    var monthCol = createWheelColumn({
      items: MONTHS,
      value: state.month,
      className: 'w-month',
      ariaLabel: 'Select month',
      onChange: function (idx) {
        state.month = idx;
        var maxD = daysInMonth(state.year, state.month);
        if (state.day > maxD) state.day = maxD;
        dayCol.updateItems(dayList(), state.day - 1);
        updatePreview();
      }
    });

    var yearCol = createWheelColumn({
      items: YEARS,
      value: Math.max(0, YEARS.indexOf(state.year)),
      className: 'w-year',
      ariaLabel: 'Select year',
      onChange: function (idx) {
        state.year = YEARS[idx] || state.year;
        var maxD = daysInMonth(state.year, state.month);
        if (state.day > maxD) state.day = maxD;
        dayCol.updateItems(dayList(), state.day - 1);
        updatePreview();
      }
    });

    stage.appendChild(dayCol.el);
    stage.appendChild(monthCol.el);
    stage.appendChild(yearCol.el);

    function close() { bd.classList.remove('open'); }

    bd.querySelector('#ym-wheel-x').onclick = close;
    bd.querySelector('#ym-wheel-cancel').onclick = close;
    bd.addEventListener('click', function (e) { if (e.target === bd) close(); });

    bd.querySelector('#ym-wheel-save').onclick = function () {
      var mm = String(state.month + 1).padStart(2, '0');
      var dd = String(state.day).padStart(2, '0');
      var iso = state.year + '-' + mm + '-' + dd;
      var mdy = mm + '/' + dd + '/' + state.year;
      if (typeof bd._onSave === 'function') {
        bd._onSave(iso, mdy);
      } else {
        var inp = bd._targetInput || document.getElementById('ep-dob');
        if (inp) {
          inp.value = mdy;
          if (typeof window.epTrackProgress === 'function') window.epTrackProgress();
          if (typeof window.epCalcAge === 'function') window.epCalcAge();
        }
      }
      close();
    };

    bd._openWithDate = function (dt) {
      state.year = Math.min(MAX_YEAR, Math.max(MIN_YEAR, dt.getFullYear()));
      state.month = dt.getMonth();
      state.day = Math.min(daysInMonth(state.year, state.month), dt.getDate());
      yearCol.setValue(Math.max(0, YEARS.indexOf(state.year)));
      monthCol.setValue(state.month);
      dayCol.updateItems(dayList(), state.day - 1);
      updatePreview();
      bd.classList.add('open');
    };

    return bd;
  }

  function parseDobValue(val) {
    if (!val) return new Date(1995, 5, 15);
    var dmy = /^(\d{1,2})\s+\/\s+(\d{1,2})\s+\/\s+(\d{4})$/.exec(val.trim());
    if (dmy) return new Date(Number(dmy[3]), Number(dmy[2]) - 1, Number(dmy[1]));
    var mdy = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(val.trim());
    if (mdy) return new Date(Number(mdy[3]), Number(mdy[1]) - 1, Number(mdy[2]));
    var iso = /^(\d{4})-(\d{2})-(\d{2})/.exec(val.trim());
    if (iso) return new Date(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3]));
    var d = new Date(val);
    return isNaN(d.getTime()) ? new Date(1995, 5, 15) : d;
  }

  function openAppleDateWheel(targetInput, onSave) {
    var bd = ensureModal();
    var inp = targetInput || document.getElementById('ep-dob');
    bd._targetInput = inp || null;
    bd._onSave = typeof onSave === 'function' ? onSave : null;
    bd._openWithDate(parseDobValue(inp ? inp.value : ''));
  }

  window.openAppleDateWheel = openAppleDateWheel;
  window.openMuiDatePicker = function () { openAppleDateWheel(); };
  window.addEventListener('load', function () {
    window.openAppleDateWheel = openAppleDateWheel;
    window.openMuiDatePicker = function () { openAppleDateWheel(); };
  });
})();
