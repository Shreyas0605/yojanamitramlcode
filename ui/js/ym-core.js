/*
 * YojanaMitra eligibility core — dashboard client (vanilla JS, no build step).
 *
 *  YM.profile   Edit Profile: loads/saves via /api/v2/profile with dirty tracking,
 *               conditional fields (children, ration card type, land size, course, ...)
 *  YM.matches   Find My Matches: three-way classification, background-analysis polling
 *  YM.q         Unified questionnaire: one question at a time, live re-evaluation
 *  YM.details   Scheme details: requirement-by-requirement breakdown with evidence
 *  YM.audit     Instant Strict Audit in the chat panel (same engine, same stored answers)
 *
 * The database is the single source of truth: nothing here keeps eligibility state that
 * the server does not also hold.
 */
(function () {
  'use strict';
  if (window.YM && window.YM.__loaded) return;

  // ------------------------------------------------------------------ utils
  var _decEl = null;
  function decodePlain(s) {
    var out = String(s == null ? '' : s);
    if (!out) return '';
    if (typeof document !== 'undefined') {
      _decEl = _decEl || document.createElement('textarea');
      for (var i = 0; i < 4; i++) {
        if (out.indexOf('&') === -1) break;
        _decEl.innerHTML = out;
        var next = _decEl.value;
        if (next === out) break;
        out = next;
      }
    }
    return out
      .replace(/\u00a0/g, ' ')
      .replace(/[\u200b-\u200f\u202a-\u202e\ufeff]/g, '')
      .replace(/<\s*(br|\/p|\/li|\/div)\s*\/?>/gi, '\n')
      .replace(/<[^>]+>/g, '');
  }
  window.YMDecodePlain = decodePlain;
  function esc(s) {
    return decodePlain(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function friendlyMessage(raw, status) {
    var s = String(raw || '').trim();
    if (!s || /^HTTP \d+$/i.test(s) || /failed to fetch|networkerror|load failed/i.test(s)) {
      if (status === 401) return 'Please sign in to continue.';
      if (status === 403) return 'You do not have permission to do that.';
      if (status === 404) return 'We could not find what you requested.';
      if (status === 413) return 'That file is too large. Please choose a smaller file.';
      if (status === 429) return 'Too many requests right now. Please wait a moment and try again.';
      if (status >= 500) return 'Something went wrong on our end. Please try again in a moment.';
      return 'Unable to connect. Please check your internet connection and try again.';
    }
    var map = {
      not_logged_in: 'Please sign in to continue.',
      admin_only: 'This action is restricted to administrators.',
      local_admin_only: 'Please sign in as a Cyber Center to continue.',
      user_not_found: 'We could not find that user account.',
      not_found: 'We could not find what you requested.',
      validation_failed: 'Please check the highlighted details and try again.',
      access_blocked: 'Cyber Center access is blocked. Please contact an administrator.'
    };
    return map[s] || s;
  }
  async function api(method, url, body) {
    var opts = { method: method, credentials: 'include', headers: {} };
    if (body !== undefined) { opts.headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(body); }
    var res;
    try {
      res = await fetch(url, opts);
    } catch (netErr) {
      var nErr = new Error(friendlyMessage(netErr && netErr.message, 0));
      nErr.status = 0; throw nErr;
    }
    var data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!res.ok) {
      var rawMsg = (data && (data.message || data.error)) || ('HTTP ' + res.status);
      var err = new Error(friendlyMessage(rawMsg, res.status));
      err.status = res.status; err.data = data; throw err;
    }
    return data;
  }
  function $(id) { return document.getElementById(id); }
  function toastSafeTop() {
    var topOffset = 18;
    var els = document.querySelectorAll('#global-header, .ym-nav-pill, header, nav');
    for (var i = 0; i < els.length; i++) {
      var r = els[i].getBoundingClientRect();
      if (r.height > 0 && r.top < 120 && r.left < 480) {
        topOffset = Math.max(topOffset, Math.ceil(r.bottom + 12));
      }
    }
    return topOffset;
  }
  function toast(msg, type) {
    if (typeof window.epShowToast === 'function' && $('ep-toast')) { window.epShowToast(msg, type); return; }
    document.querySelectorAll('.ym-toast').forEach(function (el) { el.remove(); });
    var t = document.createElement('div');
    t.className = 'ym-toast ' + (type || '');
    t.style.top = toastSafeTop() + 'px';
    t.textContent = msg; document.body.appendChild(t);
    setTimeout(function () { t.classList.add('show'); }, 10);
    setTimeout(function () { t.remove(); }, 3600);
  }
  function showConnectorPill(msg, actionLabel, onAction) {
    injectCSS();
    var p = document.querySelector('.ym-connector-pill');
    if (!p) {
      p = document.createElement('div');
      p.className = 'ym-connector-pill';
      p.setAttribute('role', 'status');
      document.body.appendChild(p);
    }
    p.replaceChildren();
    var dot = document.createElement('span'); dot.className = 'ym-cp-dot';
    var txt = document.createElement('span'); txt.textContent = msg;
    p.append(dot, txt);
    if (actionLabel && onAction) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ym-cp-btn';
      btn.textContent = actionLabel;
      btn.onclick = function () { p.classList.remove('show'); onAction(); };
      p.appendChild(btn);
    }
    requestAnimationFrame(function () { p.classList.add('show'); });
    clearTimeout(showConnectorPill._t);
    showConnectorPill._t = setTimeout(function () { p.classList.remove('show'); }, 5200);
  }
  function plural(n, w) { return n + ' ' + w + (n === 1 ? '' : 's'); }

  var CSS = '' +
    '.ym-chip{display:inline-flex;align-items:center;gap:5px;font-size:11px;font-weight:700;padding:3px 10px;border-radius:20px}' +
    '.ym-chip.eligible{background:#dcfce7;color:#166534}.ym-chip.possible{background:#fef3c7;color:#92400e}.ym-chip.ineligible{background:#f1f5f9;color:#475569}' +
    '.ym-card{background:#fff;border:.5px solid #e2e8f0;border-radius:12px;display:flex;flex-direction:column;height:100%;transition:transform .15s,box-shadow .15s}' +
    '.ym-card:hover{transform:translateY(-2px);box-shadow:0 6px 20px rgba(26,86,219,.08)}' +
    '.ym-card-body{padding:16px 16px 12px;flex:1;display:flex;flex-direction:column;gap:9px}' +
    '.ym-card h4{font-size:14px;font-weight:700;color:#0f172a;line-height:1.4;margin:0}' +
    '.ym-card p{font-size:12px;color:#64748b;line-height:1.55;margin:0}' +
    '.ym-why{font-size:11.5px;color:#475569;background:#f8fafc;border-radius:8px;padding:8px 10px;line-height:1.45}' +
    '.ym-card-foot{padding:12px 16px;border-top:.5px solid #e2e8f0}' +
    '.ym-btn{font-family:inherit;font-size:12.5px;font-weight:600;border:none;border-radius:8px;padding:8px 14px;cursor:pointer;transition:background .13s,color .13s}' +
    '.ym-btn.primary{background:#1a56db;color:#fff}.ym-btn.primary:hover{background:#1446b8}' +
    '.ym-btn.soft{background:#eff4ff;color:#1a56db}.ym-btn.soft:hover{background:#1a56db;color:#fff}' +
    '.ym-btn.ghost{background:transparent;color:#64748b;border:1px solid #e2e8f0}.ym-btn.ghost:hover{background:#f8fafc}' +
    '.ym-btn:disabled{opacity:.55;cursor:default}' +
    '.ym-overlay{position:fixed;inset:0;background:rgba(15,23,42,.55);z-index:10050;display:flex;align-items:center;justify-content:center;padding:16px}' +
    '.ym-modal{background:#fff;border-radius:16px;width:100%;max-width:640px;max-height:92vh;display:flex;flex-direction:column;box-shadow:0 20px 60px rgba(0,0,0,.25);overflow:hidden}' +
    '.ym-modal-head{padding:18px 22px;background:linear-gradient(135deg,#0f172a,#1e293b);color:#fff;display:flex;align-items:flex-start;justify-content:space-between;gap:12px}' +
    '.ym-modal-head h3{margin:0;font-size:17px;font-weight:800}.ym-modal-head small{color:#cbd5e1;font-size:12px}' +
    '.ym-x{background:rgba(255,255,255,.12);border:none;color:#fff;border-radius:8px;width:30px;height:30px;cursor:pointer;font-size:16px;flex-shrink:0}' +
    '.ym-modal-body{padding:20px 22px;overflow:auto}' +
    '.ym-modal-foot{padding:14px 22px;border-top:1px solid #e2e8f0;display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}' +
    '.ym-q-text{font-size:17px;font-weight:700;color:#0f172a;line-height:1.4;margin:6px 0 12px}' +
    '.ym-q-note{font-size:12.5px;background:#fff7ed;color:#9a3412;border-radius:8px;padding:8px 10px;margin-bottom:10px}' +
    '.ym-q-why{font-size:12px;color:#64748b;margin-top:14px;line-height:1.5}' +
    '.ym-opts{display:flex;flex-wrap:wrap;gap:8px}' +
    '.ym-opt{border:1.5px solid #cbd5e1;background:#fff;border-radius:10px;padding:9px 14px;font-size:13px;font-weight:600;color:#334155;cursor:pointer;font-family:inherit}' +
    '.ym-opt:hover{border-color:#1a56db;color:#1a56db}.ym-opt.sel{background:#1a56db;border-color:#1a56db;color:#fff}' +
    '.ym-input{width:100%;padding:10px 12px;border:1.5px solid #cbd5e1;border-radius:10px;font-size:14px;font-family:inherit}' +
    '.ym-progress{height:4px;background:#e2e8f0;border-radius:4px;overflow:hidden;margin-bottom:12px}.ym-progress>div{height:100%;background:#1a56db;transition:width .3s}' +
    '.ym-delta{font-size:12px;font-weight:600;color:#166534;background:#f0fdf4;border-radius:8px;padding:7px 10px;margin-bottom:10px}' +
    '.ym-req{display:flex;gap:10px;padding:10px 0;border-bottom:1px solid #f1f5f9;font-size:13px;color:#334155}' +
    '.ym-req .ic{width:22px;height:22px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:800;flex-shrink:0}' +
    '.ym-req .ic.met{background:#dcfce7;color:#166534}.ym-req .ic.not_met{background:#fee2e2;color:#991b1b}.ym-req .ic.unknown{background:#fef3c7;color:#92400e}.ym-req .ic.na{background:#f1f5f9;color:#94a3b8}' +
    '.ym-req .fact{font-size:11.5px;color:#64748b;margin-top:3px}.ym-req details{font-size:11.5px;color:#64748b;margin-top:3px}' +
    '.ym-sec{font-size:12px;font-weight:800;color:#64748b;text-transform:uppercase;letter-spacing:.05em;margin:18px 0 6px}' +
    '.ym-detail-section{background:rgba(255,255,255,0.035);border:1px solid rgba(255,255,255,0.07);border-radius:16px;padding:14px 18px;margin:0 0 12px}' +
    '.ym-detail-section .ym-sec{margin:2px 0 8px}' +
    '.ym-detail-section .ym-req:last-child{border-bottom:none}' +
    ':root[data-theme="light"] .ym-detail-section,body.light-theme .ym-detail-section{background:rgba(0,0,0,0.025);border-color:rgba(0,0,0,0.07)}' +
    '.ym-spin{width:34px;height:34px;border:3px solid #e2e8f0;border-top-color:#1a56db;border-radius:50%;animation:ymspin 1s linear infinite;margin:0 auto 14px}' +
    '@keyframes ymspin{to{transform:rotate(360deg)}}' +
    '.ym-toast{position:fixed;top:max(18px,env(safe-area-inset-top));left:max(18px,env(safe-area-inset-left));right:auto;bottom:auto;transform:translateY(-10px);background:rgba(28,28,32,.74);color:#f5f5f7;padding:10px 18px;border:1px solid rgba(255,255,255,.16);border-radius:9999px;font-size:13px;font-weight:500;letter-spacing:-.01em;opacity:0;transition:all .24s cubic-bezier(.22,1,.36,1);z-index:2147483647;max-width:min(460px,calc(100vw - 36px));text-align:left;backdrop-filter:blur(28px) saturate(190%);-webkit-backdrop-filter:blur(28px) saturate(190%);box-shadow:0 14px 36px rgba(0,0,0,.42),inset 0 1px 0 rgba(255,255,255,.14);pointer-events:none}' +
    ':root[data-theme="light"] .ym-toast{background:rgba(255,255,255,.78);color:#111113;border-color:rgba(0,0,0,.09);box-shadow:0 12px 32px rgba(0,0,0,.12),inset 0 1px 0 rgba(255,255,255,.85)}' +
    '.ym-toast.show{opacity:1;transform:translateY(0)}.ym-toast.error{color:#ff5a52;border-color:rgba(255,69,58,.42)}' +
    '.ym-connector-pill{position:fixed;top:max(18px,env(safe-area-inset-top));left:50%;transform:translateX(-50%) translateY(-14px);display:inline-flex;align-items:center;gap:10px;padding:8px 10px 8px 14px;border-radius:9999px;background:rgba(28,28,32,.84);color:#f5f5f7;border:1px solid rgba(255,255,255,.16);backdrop-filter:blur(28px) saturate(190%);-webkit-backdrop-filter:blur(28px) saturate(190%);box-shadow:0 16px 40px rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.14);font-size:13px;font-weight:500;letter-spacing:-.01em;z-index:2147483647;opacity:0;pointer-events:none;transition:all .26s cubic-bezier(.22,1,.36,1);max-width:min(520px,calc(100vw - 28px))}' +
    '.ym-connector-pill.show{opacity:1;transform:translateX(-50%) translateY(0);pointer-events:auto}' +
    '.ym-connector-pill .ym-cp-dot{width:8px;height:8px;border-radius:50%;background:#f97316;box-shadow:0 0 0 3px rgba(249,115,22,.22);flex-shrink:0}' +
    '.ym-connector-pill .ym-cp-btn{padding:6px 13px;border-radius:9999px;border:none;background:#f97316;color:#fff;font-size:12px;font-weight:700;cursor:pointer;white-space:nowrap;transition:background .15s}' +
    '.ym-connector-pill .ym-cp-btn:hover{background:#ea580c}' +
    ':root[data-theme="light"] .ym-connector-pill,body.light-theme .ym-connector-pill{background:rgba(255,255,255,.88);color:#111113;border-color:rgba(0,0,0,.1);box-shadow:0 14px 36px rgba(0,0,0,.14)}' +
    ':root[data-theme="light"] .ym-toast.error{color:#dc2626;border-color:rgba(220,38,38,.32)}' +
    '.ym-hidden{display:none!important}' +
    '.ym-banner{display:flex;align-items:center;gap:10px;background:#eff6ff;border:1px solid #bfdbfe;color:#1e3a8a;border-radius:10px;padding:10px 14px;font-size:12.5px;margin-bottom:14px}';
  var style = document.createElement('style'); style.textContent = CSS; document.head.appendChild(style);

  // ------------------------------------------------------------------ ReasoningText helper
  var YMReasoning = {
    create: function (opts) {
      opts = opts || {};
      var phrases = (opts.phrases && opts.phrases.length) ? opts.phrases : [
        'Thinking',
        'Reading the context',
        'Connecting the details',
        'Forming a response'
      ];
      var interval = Math.max(600, opts.interval || 1800);
      var wrap = document.createElement('span');
      wrap.className = 'ym-rt-wrap' + (opts.className ? ' ' + opts.className : '');
      wrap.setAttribute('role', 'status');
      wrap.setAttribute('aria-live', 'polite');

      var loader = document.createElement('span');
      loader.className = 'ym-rt-loader';
      loader.setAttribute('aria-hidden', 'true');
      var frames = ['|', '/', '-', '\\'];
      var fi = 0;
      loader.textContent = frames[0];
      var loaderTimer = setInterval(function () {
        fi = (fi + 1) % frames.length;
        loader.textContent = frames[fi];
      }, 110);

      var textBox = document.createElement('span');
      textBox.setAttribute('aria-hidden', 'true');

      function renderPhrase(p) {
        textBox.innerHTML = '';
        var full = p + '…';
        for (var i = 0; i < full.length; i++) {
          var ch = document.createElement('span');
          ch.className = 'ym-rt-char ym-rt-shimmer';
          ch.style.animationDelay = (i * 0.025) + 's, 0s';
          ch.textContent = full[i];
          textBox.appendChild(ch);
        }
      }

      var idx = 0;
      renderPhrase(phrases[0]);
      var phraseTimer = phrases.length > 1 ? setInterval(function () {
        idx = (idx + 1) % phrases.length;
        renderPhrase(phrases[idx]);
      }, interval) : null;

      wrap.appendChild(loader);
      wrap.appendChild(textBox);
      wrap._destroy = function () {
        clearInterval(loaderTimer);
        if (phraseTimer) clearInterval(phraseTimer);
      };
      return wrap;
    },
    fullscreen: function (opts) {
      opts = opts || {};
      var phrases = (opts.phrases && opts.phrases.length) ? opts.phrases : [
        'Analyzing your citizen profile',
        'Scanning central & state schemes',
        'Verifying eligibility rules',
        'Ranking high-fidelity matches'
      ];
      var ov = document.createElement('div');
      ov.className = 'ym-fullscreen-matching';

      var box = document.createElement('div');
      box.className = 'ms-container';
      box.style.height = '280px';

      var list = document.createElement('div');
      list.className = 'ms-list';
      list.style.top = '104px';
      list.style.transform = 'translateY(0px)';

      var steps = phrases.map(function (text, i) {
        var step = document.createElement('div');
        step.className = 'ms-step' + (i === 0 ? ' active' : '');
        step.innerHTML =
          '<div class="ms-step-dot"><svg class="ms-checkmark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg></div>' +
          '<div class="ms-step-label">' + esc(text) + '…</div>';
        list.appendChild(step);
        return step;
      });
      box.appendChild(list);
      ov.appendChild(box);

      if (opts.subtitle) {
        var sub = document.createElement('div');
        sub.className = 'ym-rt-sub';
        sub.style.marginTop = '14px';
        sub.textContent = opts.subtitle;
        ov.appendChild(sub);
      }

      var idx = 0;
      var stepTimer = steps.length > 1 ? setInterval(function () {
        if (idx < steps.length - 1) {
          steps[idx].classList.remove('active');
          steps[idx].classList.add('complete');
          idx++;
          steps[idx].classList.add('active');
          list.style.transform = 'translateY(' + (idx * -46) + 'px)';
        }
      }, Math.max(700, opts.interval || 1300)) : null;

      document.body.appendChild(ov);
      return {
        close: function () {
          if (stepTimer) clearInterval(stepTimer);
          if (ov.parentNode) ov.parentNode.removeChild(ov);
        }
      };
    }
  };
  window.YMReasoning = YMReasoning;

  // ------------------------------------------------------------------ attribute catalogue
  var CATALOG = null;
  async function catalog() {
    if (CATALOG) return CATALOG;
    var d = await api('GET', '/api/v2/attributes');
    CATALOG = {};
    (d.attributes || []).forEach(function (a) { CATALOG[a.id] = a; });
    return CATALOG;
  }
  function optLabel(attr, value) {
    var a = CATALOG && CATALOG[attr];
    if (!a || !a.options) return value;
    var o = a.options.find(function (x) { return x.value === value; });
    return o ? o.label : value;
  }

  // ================================================================== PROFILE
  var PF = [
    ['ep-dob', 'date_of_birth', 'date'], ['ep-gender-group', 'gender', 'tg'], ['ep-state', 'state', 'select'],
    ['ep-district', 'district', 'text'], ['ep-block_taluk', 'block_taluk', 'text'],
    ['ep-residence-group', 'residence_area', 'tg'], ['ep-marital_status', 'marital_status', 'select'],
    ['ep-citizen-group', 'is_citizen', 'tg'],
    ['ep-income', 'annual_income', 'number'], ['ep-annual_family_income', 'annual_family_income', 'number'],
    ['ep-income-slab-group', 'income_slab', 'tg'], ['ep-ration-avail-group', 'has_ration_card', 'tg'],
    ['ep-ration_card_type', 'ration_card_type', 'select'], ['ep-bank-group', 'has_bank_account', 'tg'],
    ['ep-aadhaar-group', 'has_aadhaar', 'tg'], ['ep-income-cert-group', 'has_income_certificate', 'tg'],
    ['ep-caste', 'social_category', 'select'], ['ep-religion', 'religion', 'select'],
    ['ep-widow-group', 'is_single_woman', 'tg'], ['ep-tribal-group', 'is_tribal', 'tg'],
    ['ep-domicile-group', 'has_domicile_certificate', 'tg'], ['ep-orphan-group', 'is_orphan', 'tg'],
    ['ep-minority-group', 'is_minority', 'tg'], ['ep-family_type', 'family_type', 'select'],
    ['ep-total_family_members', 'total_family_members', 'number'],
    ['ep-num_children', 'num_children', 'number'], ['ep-num_sons', 'num_sons', 'number'],
    ['ep-num_daughters', 'num_daughters', 'number'],
    ['ep-occupation', 'occupation', 'select'], ['ep-employment_status', 'employment_status', 'select'],
    ['ep-govt-emp-group', 'govt_employee_in_family', 'tg'], ['ep-farmer-group', 'is_farmer', 'tg'],
    ['ep-own-land-group', 'owns_agricultural_land', 'tg'], ['ep-land_size_acres', 'land_size_acres', 'number'],
    ['ep-father_occupation', 'father_occupation', 'select'], ['ep-mother_occupation', 'mother_occupation', 'select'],
    ['ep-highest_education_level', 'education_level', 'select'], ['ep-education_status', 'education_status', 'select'],
    ['ep-current_course', 'current_course', 'text'], ['ep-institution_type', 'institution_type', 'select'],
    ['ep-disability-group', 'is_disabled', 'tg'], ['ep-disability_type', 'disability_type', 'select'],
    ['ep-disability_percentage', 'disability_percentage', 'range'],
    ['ep-docs-group', 'documents_available', 'multi'],
    ['ep-pucca-house-group', 'has_pucca_house', 'tg'], ['ep-house_type', 'house_type', 'select'],
    ['ep-bocw-group', 'is_bocw_registered', 'tg'], ['ep-pensioner-group', 'is_pensioner', 'tg'],
    ['ep-dropout-group', 'is_school_dropout', 'tg'], ['ep-firstgen-group', 'is_first_gen_student', 'tg'],
    ['ep-landless-group', 'is_landless', 'tg'], ['ep-achievement-group', 'achievement_certificates', 'cert']
  ];
  function tgVal(gid) { var s = document.querySelector('#' + gid + ' .ep-tg-btn.sel'); return s ? s.textContent.trim() : null; }
  function selVal(id) { var el = $(id); return el && el.value ? el.value : null; }
  // Profile-form dependency rules: hidden => the dependent answer is cleared on save.
  var RULES = [
    { hide: ['ep-num_children', 'ep-num_sons', 'ep-num_daughters'], when: function () { return selVal('ep-marital_status') === 'never_married'; } },
    { hide: ['ep-ration_card_type'], when: function () { return tgVal('ep-ration-avail-group') === 'No'; } },
    { hide: ['ep-land_size_acres'], when: function () { return tgVal('ep-own-land-group') === 'No'; } },
    { hide: ['ep-current_course', 'ep-institution_type'], when: function () { var v = selVal('ep-education_status'); return !!v && v !== 'Currently Studying'; } },
    { hide: ['ep-widow-group'], when: function () { var g = tgVal('ep-gender-group'); return !!g && g !== 'Female'; } },
    { hide: ['ep-disability-details'], when: function () { return tgVal('ep-disability-group') !== 'Yes'; } }
  ];
  function container(id) {
    var el = $(id); if (!el) return null;
    if (id === 'ep-disability-details') return el;
    return el.closest('.ep-field') || el;
  }
  function hiddenIds() {
    var out = {};
    RULES.forEach(function (r) {
      var h = false; try { h = r.when(); } catch (e) { h = false; }
      r.hide.forEach(function (id) { if (h) out[id] = true; });
    });
    if (out['ep-disability-details']) { out['ep-disability_type'] = true; out['ep-disability_percentage'] = true; }
    return out;
  }
  function applyRules() {
    var hid = hiddenIds();
    RULES.forEach(function (r) {
      r.hide.forEach(function (id) {
        var c = container(id); if (!c) return;
        if (id === 'ep-disability-details') { c.style.display = hid[id] ? 'none' : 'block'; return; }
        c.classList.toggle('ym-hidden', !!hid[id]);
      });
    });
  }
  function isoToMDY(iso) { var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || ''); return m ? m[2] + '/' + m[3] + '/' + m[1] : ''; }
  function mdyToIso(s) {
    if (!s) return null;
    var m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(s.trim());
    if (m) return m[3] + '-' + ('0' + m[1]).slice(-2) + '-' + ('0' + m[2]).slice(-2);
    if (/^\d{4}-\d{2}-\d{2}$/.test(s.trim())) return s.trim();
    return s.trim();
  }
  function readField(f) {
    var id = f[0], kind = f[2], el = $(id);
    if (!el) return undefined;
    if (kind === 'tg') return tgVal(id);
    if (kind === 'multi') return Array.from(el.querySelectorAll('.ep-tg-btn.sel')).map(function (b) { return b.textContent.trim(); });
    if (kind === 'cert') return Array.from(el.querySelectorAll('.ep-tg-btn.sel')).map(function (b) { return b.getAttribute('data-cert'); });
    if (kind === 'date') return mdyToIso(el.value);
    if (kind === 'range') return el.value === '' ? null : Number(el.value);
    var v = (el.value || '').trim();
    if (!v) return null;
    if (kind === 'number') return v;
    return v;
  }
  function writeField(f, fact) {
    var id = f[0], attr = f[1], kind = f[2], el = $(id);
    if (!el) return;
    var v = fact ? fact.value : null;
    if (kind === 'tg') {
      var label = v == null ? null : (typeof v === 'boolean' ? (v ? 'Yes' : 'No') : optLabel(attr, v));
      el.querySelectorAll('.ep-tg-btn').forEach(function (b) { b.classList.toggle('sel', label != null && b.textContent.trim() === label); });
    } else if (kind === 'multi' || kind === 'cert') {
      var vals = Array.isArray(v) ? v : [];
      var labels = vals.map(function (x) { return optLabel(attr, x); });
      el.querySelectorAll('.ep-tg-btn').forEach(function (b) {
        var key = kind === 'cert' ? b.getAttribute('data-cert') : b.textContent.trim();
        b.classList.toggle('sel', kind === 'cert' ? vals.indexOf(key) >= 0 : labels.indexOf(key) >= 0);
      });
    } else if (kind === 'select') {
      var lab = v == null ? '' : optLabel(attr, v);
      var found = '';
      Array.from(el.options).forEach(function (o) {
        if (v != null && (o.text.trim() === lab || o.value === v || o.value === String(v).replace(/_/g, '-'))) found = o.value || o.text;
      });
      el.value = found;
    } else if (kind === 'date') {
      el.value = v ? isoToMDY(v) : '';
    } else if (kind === 'range') {
      el.value = v != null ? v : (el.defaultValue || 40);
      var dv = $('ep-dis-val'); if (dv) dv.textContent = el.value + '%';
    } else {
      el.value = v != null ? v : '';
    }
  }
  function sameVal(a, b) {
    var na = (a === '' || a === undefined || (Array.isArray(a) && !a.length)) ? null : a;
    var nb = (b === '' || b === undefined || (Array.isArray(b) && !b.length)) ? null : b;
    return JSON.stringify(na) === JSON.stringify(nb);
  }

  var Profile = {
    data: null, initial: {},
    load: async function () {
      try {
        await catalog();
        var d = await api('GET', '/api/v2/profile');
        Profile.data = d;
        var attrs = d.attributes || {};
        if ($('ep-name')) $('ep-name').value = (d.account && d.account.name) || '';
        if ($('ep-mobile')) $('ep-mobile').value = (d.account && d.account.mobile) || '';
        PF.forEach(function (f) {
          var fact = attrs[f[1]];
          writeField(f, fact && fact.kind === 'explicit' ? fact : null);
        });
        var age = attrs.age; if ($('ep-age')) $('ep-age').value = age && age.value != null ? age.value : '';
        applyRules();
        Profile.initial = {};
        PF.forEach(function (f) { Profile.initial[f[1]] = readField(f); });
        Profile.initial.__name = $('ep-name') ? $('ep-name').value.trim() : '';
        Profile.initial.__mobile = $('ep-mobile') ? $('ep-mobile').value.trim() : '';
        if (typeof window.epTrackProgress === 'function') window.epTrackProgress();
        Profile.loaded = true;
      } catch (e) {
        Profile.loaded = false;
        console.error('[YM] profile load failed', e);
        toast('Could not load your saved profile. Please refresh before editing.', 'error');
      }
    },
    save: async function () {
      var btn = $('epSaveBtn');
      if (!Profile.loaded) { toast('Your profile has not loaded yet — please refresh the page.', 'error'); return; }
      var name = $('ep-name') ? $('ep-name').value.trim() : '';
      if (!name) { toast('Please enter your name', 'error'); return; }
      var hid = hiddenIds();
      // Only fields the user actually changed are sent (no silent "re-confirmation" of untouched,
      // possibly outdated answers — those get an explicit confirm question instead).
      var changes = {};
      PF.forEach(function (f) {
        if ($(f[0]) == null) return;
        var cur = hid[f[0]] ? null : readField(f);
        if (cur === undefined) return;
        var ini = Profile.initial[f[1]];
        if (!sameVal(cur, ini)) changes[f[1]] = (cur === '' || (Array.isArray(cur) && !cur.length && ini == null)) ? null : cur;
      });
      var body = { attributes: changes, account: {} };
      if (name !== Profile.initial.__name) body.account.name = name;
      var mob = $('ep-mobile') ? $('ep-mobile').value.trim() : '';
      if (mob !== Profile.initial.__mobile) body.account.mobile = mob;
      if (btn) { btn.disabled = true; btn.dataset.label = btn.innerHTML; btn.textContent = 'Saving...'; }
      try {
        var res = await api('PUT', '/api/v2/profile', body);
        var r = res.result || {};
        var msg = 'Profile saved';
        if (r.invalidated && r.invalidated.length) msg += ' · ' + plural(r.invalidated.length, 'dependent answer') + ' cleared';
        toast(msg, 'success');
        Profile.data = res.profile;
        setTimeout(function () {
          if (typeof window.closeEditProfileModal === 'function') window.closeEditProfileModal();
          Matches.refresh(true);
        }, 700);
      } catch (e) {
        var errs = e.data && e.data.errors;
        if (errs) {
          var first = Object.keys(errs)[0];
          toast(errs[first], 'error');
          var f = PF.find(function (x) { return x[1] === first; });
          if (f && $(f[0])) { $(f[0]).classList.add('ep-invalid'); $(f[0]).scrollIntoView({ behavior: 'smooth', block: 'center' }); }
        } else toast(e.message || 'Save failed', 'error');
      } finally {
        if (btn) { btn.disabled = false; btn.innerHTML = btn.dataset.label || 'Save Profile'; }
      }
    }
  };
  document.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('#profileModal')) setTimeout(applyRules, 0); }, true);
  document.addEventListener('change', function (e) { if (e.target.closest && e.target.closest('#profileModal')) applyRules(); }, true);

  // ================================================================== MATCHES
  var Matches = {
    data: null, tab: 'eligible', search: '', pollTimer: null, lastDone: null, busy: false, skipped: {},
    boot: async function () {
      var btn = $('find-matches-btn'); if (btn) btn.style.display = 'flex';
      Matches.ensureTabs();
      await Matches.refresh(false);
    },
    ensureTabs: function () {
      if (!$('tab-ineligible') && $('tab-might')) {
        var b = document.createElement('button');
        b.className = 'elig-view-btn'; b.id = 'tab-ineligible';
        b.innerHTML = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg> Not Eligible <span id="ineligible-count-badge" style="font-size:10.5px;font-weight:700;padding:1px 7px;border-radius:999px;margin-left:2px;background:rgba(255,255,255,0.1);color:#e4e4e7;"></span>';
        b.onclick = function () { Matches.setTab('ineligible'); };
        $('tab-might').insertAdjacentElement('afterend', b);
      }
      var g = $('tab-guaranteed'); if (g) g.onclick = function () { Matches.setTab('eligible'); };
      var m = $('tab-might'); if (m) m.onclick = function () { Matches.setTab('possible'); };
      var r = $('resolve-match-trigger'); if (r) { r.onclick = function () { Q.open(); }; r.innerHTML = r.innerHTML.replace('Resolve &amp; Match', 'Answer questions'); }
      var f = $('find-matches-btn'); if (f) f.onclick = function () { Matches.run(); };
    },
    refresh: async function (silent) {
      try {
        var d = await api('GET', '/api/v2/matches' + Matches.excludeQS());
        Matches.render(d);
        Matches.maybePoll(d);
        return d;
      } catch (e) {
        var dsErr = $('ps-schemes-delta');
        if (e.status === 401) {
          if (dsErr && dsErr.textContent.indexOf('loading') !== -1) dsErr.textContent = 'Sign in to view';
          return null;
        }
        if (dsErr && dsErr.textContent.indexOf('loading') !== -1) {
          dsErr.textContent = 'Could not load';
          dsErr.style.color = '#ef4444';
        }
        if (!silent) toast('Could not load your matches: ' + e.message, 'error');
        return null;
      }
    },
    excludeQS: function () { var k = Object.keys(Matches.skipped); return k.length ? '?exclude=' + encodeURIComponent(k.join(',')) : ''; },
    isProfileIncomplete: async function () {
      try {
        var prof = Profile.data;
        if (!prof || !prof.attributes) {
          prof = await api('GET', '/api/v2/profile');
          Profile.data = prof;
        }
        var attrs = (prof && prof.attributes) || {};
        var has = function (k) { return attrs[k] && attrs[k].value !== null && attrs[k].value !== ''; };
        var hasIncome = has('annual_income') || has('annual_family_income');
        return !(prof.account && prof.account.name) || !has('state') || !has('date_of_birth') ||
          !has('gender') || !has('occupation') || !has('social_category') || !hasIncome;
      } catch (_) {
        var facts = Matches.data && Matches.data.summary && Matches.data.summary.profile_facts;
        return typeof facts === 'number' && facts < 6;
      }
    },
    run: async function () {
      if (Matches.busy) return;
      if (await Matches.isProfileIncomplete()) {
        showConnectorPill('Please update your profile first', 'Update Profile →', function () {
          if (typeof window.openEditProfileModal === 'function') window.openEditProfileModal();
        });
        return;
      }
      Matches.busy = true;
      var startedAt = Date.now();
      var ov = YMReasoning.fullscreen({
        phrases: [
          'Analyzing your citizen profile',
          'Scanning 4,200+ central & state schemes',
          'Cross-checking eligibility criteria',
          'Verifying document requirements',
          'Ranking your highest-fidelity matches'
        ],
        subtitle: 'Reading full scheme guidelines for your profile. This may take a few moments.'
      });
      try {
        var d = await api('POST', '/api/v2/matches', { exclude: Object.keys(Matches.skipped) });
        await new Promise(function (resolve) { setTimeout(resolve, Math.max(0, 2000 - (Date.now() - startedAt))); });
        Matches.render(d);
        Matches.maybePoll(d);
        var n = (d.questionnaire && d.questionnaire.questions || []).length;
        ov.close();
        if (n) Q.open(d);
      } catch (e) {
        await new Promise(function (resolve) { setTimeout(resolve, Math.max(0, 2000 - (Date.now() - startedAt))); });
        ov.close();
        toast('Could not run match analysis: ' + ((e && e.message) || 'Please try again.'), 'error');
      } finally { Matches.busy = false; }
    },
    maybePoll: function (d) {
      var s = d && d.summary || {};
      if (Matches.pollTimer) { clearTimeout(Matches.pollTimer); Matches.pollTimer = null; }
      if (!s.analysis_in_progress) return;
      Matches.pollTimer = setTimeout(async function () {
        try {
          var p = await api('GET', '/api/v2/matches/progress');
          var busy = (p.queued || 0) + (p.running || 0);
          if (Matches.lastDone !== null && p.done !== Matches.lastDone) await Matches.refresh(true);
          else if (!busy) { await Matches.refresh(true); return; }
          Matches.lastDone = p.done;
          Matches.maybePoll(Matches.data);
        } catch (e) { /* stop polling quietly */ }
      }, 8000);
    },
    render: function (d) {
      if (!d) return;
      Matches.data = d;
      window._ym_matches = d;
      var s = d.summary || {};
      var set = function (id, v) { var el = $(id); if (el) el.textContent = v; };
      set('guaranteed-count-badge', s.eligible || 0);
      set('might-count-badge', s.possible || 0);
      set('ineligible-count-badge', s.ineligible || 0);
      var cb = $('rec-count-badge'); if (cb) { cb.style.display = 'inline-block'; cb.textContent = (s.eligible || 0) + ' confirmed'; }
      var lr = $('rec-last-refreshed');
      if (lr) lr.textContent = 'Updated ' + new Date(d.generated_at || Date.now()).toLocaleTimeString() +
        (s.analysis_in_progress ? ' · ' + s.analysis_in_progress + ' being analysed' : '');
      var rt = $('resolve-match-trigger');
      var nq = (d.questionnaire && d.questionnaire.questions || []).length;
      if (rt) { rt.style.display = nq ? 'flex' : 'none'; }
      Matches.setTab(Matches.tab, true);
      Matches.renderStats();
      Matches.renderBanner(s);
      Matches.renderAuditPrompt(d);
    },
    renderAuditPrompt: function (d) {
      var s = (d && d.summary) || {};
      var total = (s.eligible || 0) + (s.possible || 0) + (s.ineligible || 0);
      var oldPrompt = $('ym-audit-prompt');
      if (oldPrompt) oldPrompt.remove();
      var btn = $('ym-run-audit-btn');
      var hint = $('ym-audit-hint');
      if (btn) {
        btn.style.display = total ? 'inline-flex' : 'none';
        btn.onclick = function () { Audit.start(); };
      }
      if (hint) {
        hint.style.display = total ? 'inline' : 'none';
      }
    },
    renderBanner: function (s) {
      var grid = $('eligibleGrid'); if (!grid) return;
      var b = $('ym-profile-banner');
      var sparse = (s.profile_facts || 0) < 6;
      var conflicts = s.conflicts || 0;
      if (!sparse && !conflicts) { if (b) b.remove(); return; }
      if (!b) { b = document.createElement('div'); b.id = 'ym-profile-banner'; b.className = 'ym-banner'; grid.parentNode.insertBefore(b, grid); }
      b.innerHTML = sparse ?
        '<span>Your profile has only a few details, so most schemes can\'t be decided yet. Completing it lets us confirm your matches.</span><button class="ym-btn primary" style="margin-left:auto" onclick="openEditProfileModal()">Complete profile</button>' :
        '<span>Some answers in your profile contradict each other, so the affected schemes are on hold.</span><button class="ym-btn primary" style="margin-left:auto" onclick="YM.q.open()">Fix now</button>';
    },
    renderStats: function () {
      var s = (Matches.data && Matches.data.summary) || {};
      var eligibleCount = s.eligible || 0;
      var possibleCount = s.possible || 0;
      var matchedTotal = eligibleCount + possibleCount;
      var schEl = $('ps-schemes-count');
      if (schEl) schEl.textContent = matchedTotal;
      var dsEl = $('ps-schemes-delta');
      if (dsEl) {
        dsEl.textContent = matchedTotal > 0 ? (eligibleCount + ' eligible matched') : 'No matches yet';
        dsEl.style.color = '';
      }
      var nowEl = $('fc-now-count');
      if (nowEl) nowEl.textContent = eligibleCount;
      var el = $('ps-score-count'); if (el && s.eligible != null) { /* profile score widget keeps its own value */ }
      var note = $('might-note');
      if (note) {
        var p = note.querySelector('p');
        if (p) p.textContent = 'These schemes match everything we know about you so far. A few unanswered details — or guidelines we are still reading — decide the final result. Answer the questions to confirm them.';
        var h = note.querySelector('h4'); if (h) h.textContent = 'A few details decide these';
      }
    },
    setTab: function (tab, keep) {
      Matches.tab = tab;
      var map = { eligible: 'tab-guaranteed', possible: 'tab-might', ineligible: 'tab-ineligible' };
      Object.keys(map).forEach(function (k) { var b = $(map[k]); if (b) b.classList.toggle('active', k === tab); });
      var note = $('might-note'); if (note) { note.classList.toggle('visible', tab === 'possible'); note.style.display = tab === 'possible' ? 'flex' : 'none'; }
      Matches.renderGrid();
    },
    renderSearchBar: function () {
      var grid = $('eligibleGrid'); if (!grid) return;
      var wrap = $('ym-matches-search-wrap');
      if (!wrap) {
        wrap = document.createElement('div');
        wrap.id = 'ym-matches-search-wrap';
        wrap.className = 'ym-matches-search-wrap';
        wrap.innerHTML =
          '<svg class="ym-ms-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>' +
          '<input type="search" id="ym-matches-search" placeholder="Search schemes in this section…" autocomplete="off" />' +
          '<button type="button" id="ym-matches-search-clear" aria-label="Clear search" style="display:none">✕</button>';
        grid.parentNode.insertBefore(wrap, grid);
        var inp = $('ym-matches-search');
        var clr = $('ym-matches-search-clear');
        inp.addEventListener('input', function () {
          Matches.search = inp.value || '';
          clr.style.display = Matches.search ? 'grid' : 'none';
          Matches.renderGrid();
        });
        clr.onclick = function () {
          inp.value = '';
          Matches.search = '';
          clr.style.display = 'none';
          Matches.renderGrid();
          inp.focus();
        };
      }
      var inpEl = $('ym-matches-search');
      if (inpEl) {
        var ph = {
          eligible: 'Search Fully Eligible schemes…',
          possible: 'Search Possibly Eligible schemes…',
          ineligible: 'Search Not Eligible schemes…'
        }[Matches.tab] || 'Search schemes…';
        inpEl.placeholder = ph;
      }
    },
    renderGrid: function () {
      var grid = $('eligibleGrid'); if (!grid) return;
      Matches.renderSearchBar();
      var d = Matches.data; grid.innerHTML = '';
      if (!d) { grid.innerHTML = '<div style="grid-column:1/-1;padding:40px;text-align:center;color:#64748b">Loading your matches…</div>'; return; }
      var rawList = d[Matches.tab] || [];
      var q = (Matches.search || '').trim().toLowerCase();
      var list = q ? rawList.filter(function (r) {
        return ((r.name || '') + ' ' + (r.category || '') + ' ' + (r.summary || r.description || '')).toLowerCase().indexOf(q) >= 0;
      }) : rawList;
      if (!list.length) {
        if (q) {
          grid.innerHTML = '<div class="ym-empty-state"><h4 style="font-size:16px;font-weight:600;margin-bottom:6px">No matching schemes found</h4>' +
            '<p style="font-size:13px;max-width:420px;margin:0 auto">No schemes in this section match "' + esc(Matches.search.trim()) + '".</p></div>';
          return;
        }
        if (Matches.tab === 'eligible') {
          var posCount = (d.summary && d.summary.possible) || 0;
          var line1 = posCount ? 'We found <b>' + posCount + ' schemes that may match your profile.</b>' : 'Keep your profile complete — every answer is saved and re-used for all schemes.';
          var line2 = 'Click <b>Find My Matches</b> to check which schemes you are eligible for and discover the benefits available to you.';
          grid.innerHTML = '<div class="ym-empty-state"><h4 style="font-size:17px;font-weight:700;margin-bottom:8px">No schemes confirmed yet</h4>' +
            '<p style="font-size:13.5px;max-width:480px;margin:0 auto 6px">' + line1 + '</p>' +
            '<p style="font-size:13.5px;max-width:480px;margin:0 auto">' + line2 + '</p></div>';
          return;
        }
        var msg = { possible: 'Nothing pending — every scheme has a definite answer.', ineligible: 'No schemes ruled out.' }[Matches.tab];
        grid.innerHTML = '<div class="ym-empty-state"><h4 style="font-size:17px;font-weight:700;margin-bottom:6px">' + msg + '</h4>' +
          '<p style="font-size:13.5px;max-width:460px;margin:0 auto">Keep your profile complete — every answer is saved and re-used for all schemes.</p></div>';
        return;
      }
      var frag = document.createDocumentFragment();
      list.slice(0, 120).forEach(function (r) { frag.appendChild(card(r)); });
      grid.appendChild(frag);
      if (list.length > 120) {
        var more = document.createElement('div');
        more.style.cssText = 'grid-column:1/-1;text-align:center;font-size:12.5px;color:#8b8d93;padding:10px';
        more.textContent = 'Showing 120 of ' + list.length + ' schemes — use the search bar above to find a specific scheme.';
        grid.appendChild(more);
      }
    }
  };
  var READINESS_ICON = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>';

  function renderSchemeCard(r, handlers) {
    handlers = handlers || {};
    var w = document.createElement('div');
    w.className = 'ym-card';
    var catText = r.category || { eligible: 'Fully Eligible', possible: 'Possibly Eligible', ineligible: 'Not Eligible', verified: 'Verified' }[r.status || 'verified'] || 'Scheme';
    var rawDesc = r.summary || r.description || '';
    var summaryText = rawDesc.slice(0, 120) + (rawDesc.length > 120 ? '…' : '');
    var needsReview = r.basis === 'incomplete' || r.reason_code === 'review_required' || r.reason_code === 'review_incomplete' ||
      r.reason_code === 'analysis_failed' || (Array.isArray(r.unresolved) && r.unresolved.some(function (u) { return u.needs_review; }));
    var reviewPending = !needsReview && (r.basis === 'pending' || r.reason_code === 'full_review_pending');

    w.innerHTML = '<div class="ym-card-body">' +
      '<div class="ym-card-pills"><span class="ym-cat-pill">' + esc(catText) + '</span>' +
      (needsReview ? '<span class="ym-cat-pill" title="Scheme eligibility analysis needs review">Review required</span>' :
        (reviewPending ? '<span class="ym-cat-pill" title="Scheme eligibility analysis is pending">Review pending</span>' : '')) + '</div>' +
      '<h4>' + esc(r.name) + '</h4>' +
      '<div class="ym-card-sep"></div>' +
      (summaryText ? '<p>' + esc(summaryText) + '</p>' : '') +
      '</div>' +
      '<div class="ym-card-foot">' +
      '<button type="button" class="ym-btn soft" data-action="details" style="width:100%">View</button>' +
      '</div>';

    w.querySelector('[data-action="details"]').onclick = function () {
      if (handlers.onDetails) handlers.onDetails(r);
      else Details.open(r.id);
    };
    return w;
  }

  function card(r) {
    return renderSchemeCard(r);
  }

  window.YMAppleUI = {
    renderSchemeCard: renderSchemeCard,
    openDetails: function (id, opts) { return Details.open(id, false, opts); },
    openReadiness: function (id) { return Details.open(id, false, { openReadiness: true }); },
    closeDetails: function () { if (Details.ov) Details.ov.close(); }
  };

  // ================================================================== OVERLAY helper
  function overlay(html, opts) {
    opts = opts || {};
    var o = document.createElement('div'); o.className = 'ym-overlay';
    o.innerHTML = '<div class="ym-modal" role="dialog" aria-modal="true">' + html + '</div>';
    if (!opts.noClose) o.addEventListener('click', function (e) { if (e.target === o) o.close(); });
    o.close = function () { o.remove(); if (opts.onClose) opts.onClose(); };
    document.body.appendChild(o);
    return o;
  }

  // ================================================================== QUESTIONNAIRE
  var Q = {
    ov: null, queue: [], page: 0, pageSize: 10, answers: {}, answered: 0, mode: 'matches', schemeId: null, lastSummary: null,
    open: function (matchesPayload, opts) {
      opts = opts || {};
      Q.mode = opts.mode || 'matches';
      Q.schemeId = opts.schemeId || null;
      Q.onDone = opts.onDone || null;
      var src = matchesPayload || Matches.data;
      Q.queue = Q.filter((src && src.questionnaire && src.questionnaire.questions) || []);
      Q.page = 0;
      Q.answers = {};
      Q.answered = 0;
      Q.lastSummary = src && src.summary ? Object.assign({}, src.summary) : null;
      if (Q.ov) Q.ov.close();
      Q.ov = overlay(
        '<div class="ym-modal-head ym-q-head">' +
        '  <div>' +
        '    <div class="ym-q-kicker">YOJANAMITRA</div>' +
        '    <h3>Questionnaire</h3>' +
        '    <small>' + (Q.mode === 'scheme' ? 'Scheme Eligibility Check' : 'Scheme Eligibility Check') + '</small>' +
        '  </div>' +
        '  <div class="ym-q-head-right">' +
        '    <div class="ym-q-page-info">' +
        '      <div id="ym-q-page-lbl">Page 1 of 1</div>' +
        '      <div class="ym-q-prog-track"><div id="ym-q-prog-fill" style="width:0%"></div></div>' +
        '    </div>' +
        '    <button class="ym-x" aria-label="Close">✕</button>' +
        '  </div>' +
        '</div>' +
        '<div class="ym-modal-body ym-q-body" id="ym-q-body"></div>' +
        '<div class="ym-modal-foot ym-q-foot" id="ym-q-foot"></div>',
        { onClose: function () { Q.ov = null; } }
      );
      Q.ov.querySelector('.ym-x').onclick = function () { Q.finish(true); };
      Q.show();
    },
    filter: function (qs) {
      return (Array.isArray(qs) ? qs : []).filter(function (q) {
        if (!q || !q.attribute || !String(q.text || '').trim()) return false;
        if (Matches.skipped[q.attribute]) return false;
        if (q.show_if && Matches.skipped[q.show_if.attribute]) return false;
        return true;
      });
    },
    show: function (delta) {
      var body = $('ym-q-body'), foot = $('ym-q-foot');
      if (!body) return;
      if (!Q.queue.length) { Q.finish(false); return; }

      var totalPages = Math.max(1, Math.ceil(Q.queue.length / Q.pageSize));
      if (Q.page >= totalPages) Q.page = totalPages - 1;
      if (Q.page < 0) Q.page = 0;

      var start = Q.page * Q.pageSize;
      var slice = Q.queue.slice(start, start + Q.pageSize);
      var pct = Math.round(((Q.page + 1) / totalPages) * 100);

      var pageLbl = $('ym-q-page-lbl');
      if (pageLbl) pageLbl.textContent = 'Page ' + (Q.page + 1) + ' of ' + totalPages;
      var progFill = $('ym-q-prog-fill');
      if (progFill) progFill.style.width = pct + '%';

      body.innerHTML = (delta ? '<div class="ym-delta">' + delta + '</div>' : '');

      slice.forEach(function (q, idx) {
        var qNum = start + idx + 1;
        var row = document.createElement('div');
        row.className = 'ym-q-row';

        var opts = (q.options || []).slice();
        var isInlineRadio = q.input === 'yesno' || (q.input === 'choice' && opts.length > 0 && opts.length <= 12);
        var isCompact = isInlineRadio && opts.length <= 3;

        if (isCompact) row.classList.add('compact');

        var left = document.createElement('div');
        left.className = 'ym-q-row-main';
        left.innerHTML = '<span class="ym-q-num">Q' + qNum + '</span><span class="ym-q-qtext">' + esc(q.text) + '</span>';
        row.appendChild(left);

        var ctrl = document.createElement('div');
        ctrl.className = 'ym-q-row-opts';

        if (isInlineRadio) {
          ctrl.setAttribute('role', 'group');
          ctrl.setAttribute('aria-label', q.text || 'Answer options');
          var withSkip = opts.concat([{ label: 'Not sure', value: '__skip__' }]);
          withSkip.forEach(function (o) {
            var b = document.createElement('button');
            b.type = 'button';
            b.className = 'ym-q-radio';
            var cur = Q.answers[q.attribute];
            if ((cur !== undefined && cur === o.value) || (o.value === '__skip__' && Matches.skipped[q.attribute])) {
              b.classList.add('sel');
            }
            b.setAttribute('aria-pressed', b.classList.contains('sel') ? 'true' : 'false');
            b.innerHTML = '<span class="ym-q-dot"></span><span>' + esc(o.label) + '</span>';
            b.onclick = function () {
              ctrl.querySelectorAll('.ym-q-radio').forEach(function (x) { x.classList.remove('sel'); x.setAttribute('aria-pressed', 'false'); });
              b.classList.add('sel');
              b.setAttribute('aria-pressed', 'true');
              if (o.value === '__skip__') {
                delete Q.answers[q.attribute];
                Matches.skipped[q.attribute] = true;
              } else {
                delete Matches.skipped[q.attribute];
                Q.answers[q.attribute] = o.value;
              }
            };
            ctrl.appendChild(b);
          });
        } else if (q.input === 'choice' && opts.length > 12) {
          var sel = document.createElement('select');
          sel.className = 'ym-input';
          sel.innerHTML = '<option value="">Select…</option>' + opts.map(function (o, i) { return '<option value="' + i + '">' + esc(o.label) + '</option>'; }).join('');
          if (Q.answers[q.attribute] !== undefined) {
            var foundIdx = opts.findIndex(function (o) { return o.value === Q.answers[q.attribute]; });
            if (foundIdx >= 0) sel.value = String(foundIdx);
          }
          sel.onchange = function () {
            if (sel.value === '') delete Q.answers[q.attribute];
            else Q.answers[q.attribute] = opts[+sel.value].value;
          };
          ctrl.appendChild(sel);
        } else if (q.input === 'date') {
          var wrap = document.createElement('div');
          wrap.className = 'ym-q-date-wrap';
          var dinp = document.createElement('input');
          dinp.className = 'ym-input ym-q-date-inp';
          dinp.type = 'text';
          dinp.readOnly = true;
          dinp.placeholder = 'Select date…';
          if (Q.answers[q.attribute] !== undefined) dinp.value = String(Q.answers[q.attribute]);
          var openWheel = function () {
            if (typeof window.openAppleDateWheel === 'function') {
              window.openAppleDateWheel(dinp, function (iso) {
                dinp.value = iso;
                Q.answers[q.attribute] = iso;
              });
            }
          };
          dinp.onclick = openWheel;
          var ico = document.createElement('i');
          ico.className = 'far fa-calendar ym-q-date-ico';
          wrap.appendChild(dinp);
          wrap.appendChild(ico);
          ctrl.appendChild(wrap);
        } else {
          var inp = document.createElement('input');
          inp.className = 'ym-input';
          inp.type = q.input === 'number' ? 'number' : 'text';
          inp.placeholder = q.input === 'number' ? 'Enter number…' : 'Enter answer…';
          if (Q.answers[q.attribute] !== undefined) inp.value = String(Q.answers[q.attribute]);
          inp.oninput = function () {
            var v = inp.value.trim();
            if (!v) delete Q.answers[q.attribute];
            else Q.answers[q.attribute] = q.input === 'number' ? Number(v) : v;
          };
          ctrl.appendChild(inp);
        }

        row.appendChild(ctrl);
        body.appendChild(row);
      });

      foot.innerHTML = '';
      var leftFoot = document.createElement('div');
      leftFoot.className = 'ym-q-foot-left';

      var prev = document.createElement('button');
      prev.type = 'button';
      prev.className = 'ym-btn ghost';
      prev.textContent = '← Previous';
      prev.disabled = Q.page === 0;
      prev.onclick = function () {
        if (Q.page > 0) { Q.page--; Q.show(); body.scrollTop = 0; }
      };
      leftFoot.appendChild(prev);

      var rightFoot = document.createElement('div');
      rightFoot.className = 'ym-q-foot-right';

      var isLast = Q.page >= totalPages - 1;
      var next = document.createElement('button');
      next.type = 'button';
      next.className = 'ym-btn ym-q-next';
      next.textContent = isLast ? 'Save & Finish →' : 'Next →';
      next.onclick = async function () {
        var batch = [];
        slice.forEach(function (q) {
          if (Q.answers[q.attribute] !== undefined) {
            batch.push({ attribute: q.attribute, value: Q.answers[q.attribute], question: q.text });
          }
        });
        if (batch.length) {
          next.disabled = true;
          next.textContent = 'Saving…';
          try {
            var res = await api('POST', '/api/v2/answers', {
              answers: batch,
              exclude: Object.keys(Matches.skipped),
              rerun: false,
              context: Q.mode === 'scheme' ? { scheme_id: Q.schemeId } : {}
            });
            Q.answered += batch.length;
            if (Q.mode === 'scheme' && res.scheme && Q.onDone) Q.onDone(res.scheme, true);
          } catch (e) {
            toast('Could not save answers: ' + e.message, 'error');
            next.disabled = false;
            next.textContent = isLast ? 'Save & Finish →' : 'Next →';
            return;
          }
        }
        if (isLast) {
          Q.finish(false);
        } else {
          Q.page++;
          Q.show();
          body.scrollTop = 0;
        }
      };
      rightFoot.appendChild(next);

      foot.appendChild(leftFoot);
      foot.appendChild(rightFoot);
    },
    submit: async function (q, value) {
      var body = $('ym-q-body');
      if (body) body.style.opacity = '.55';
      try {
        var payload = {
          answers: [{ attribute: q.attribute, value: value, question: q.text }],
          exclude: Object.keys(Matches.skipped), rerun: Q.mode === 'matches' ? 'fast' : false,
          context: Q.mode === 'scheme' ? { scheme_id: Q.schemeId } : {}
        };
        var res = await api('POST', '/api/v2/answers', payload);
        Q.answered++;
        var delta = '';
        if (Q.mode === 'scheme' && res.scheme) {
          Q.queue = Q.filter(res.scheme.questionnaire.questions || []);
          if (Q.onDone) Q.onDone(res.scheme, true);
          if (res.scheme.status !== 'possible') Q.queue = [];
        } else if (res.matches) {
          var before = Q.lastSummary || {}, after = res.matches.summary || {};
          var gained = (after.eligible || 0) - (before.eligible || 0), ruled = (after.ineligible || 0) - (before.ineligible || 0);
          var parts = [];
          if (gained > 0) parts.push('🎉 ' + plural(gained, 'scheme') + ' now fully eligible');
          if (ruled > 0) parts.push(plural(ruled, 'scheme') + ' ruled out');
          delta = parts.join(' · ');
          Q.lastSummary = Object.assign({}, after);
          Matches.render(res.matches);
          Q.queue = Q.filter(res.matches.questionnaire.questions || []);
        } else {
          Q.queue.shift();
        }
        if (body) body.style.opacity = '1';
        Q.show(delta);
      } catch (e) {
        if (body) body.style.opacity = '1';
        var errs = e.data && e.data.errors;
        toast(errs ? errs[Object.keys(errs)[0]] : ('Could not save: ' + e.message), 'error');
      }
    },
    finish: async function (closedEarly) {
      var body = $('ym-q-body'), foot = $('ym-q-foot');
      if (Q.mode === 'scheme') { if (Q.ov) Q.ov.close(); return; }
      if (!Q.answered) { if (Q.ov) Q.ov.close(); return; }
      if (body) body.innerHTML = '<div style="text-align:center;padding:26px 6px"><div class="ym-spin"></div><div style="font-weight:700;color:#0f172a">Updating your matches with your new answers…</div><div style="font-size:12.5px;color:#64748b;margin-top:6px">Re-checking every affected scheme.</div></div>';
      if (foot) foot.innerHTML = '';
      try {
        var d = await api('POST', '/api/v2/matches', { exclude: Object.keys(Matches.skipped) });
        Matches.render(d); Matches.maybePoll(d);
        var more = Q.filter(d.questionnaire && d.questionnaire.questions || []);
        var s = d.summary || {};
        if (!Q.ov) return;
        if (more.length && !closedEarly) {
          Q.queue = more; Q.answered = Q.answered;
          Q.show('Your answers unlocked ' + plural(more.length, 'more question') + '.');
          return;
        }
        body.innerHTML = '<div style="text-align:center;padding:20px 6px"><div style="font-size:34px">✅</div>' +
          '<div style="font-weight:800;font-size:17px;color:#0f172a;margin:6px 0">Thank you — your answers are saved</div>' +
          '<div style="font-size:13px;color:#475569">' + (s.eligible || 0) + ' fully eligible · ' + (s.possible || 0) + ' possibly eligible · ' + (s.ineligible || 0) + ' not eligible</div>' +
          (s.analysis_in_progress ? '<div style="font-size:12px;color:#64748b;margin-top:8px">' + s.analysis_in_progress + ' schemes are still being analysed — results update automatically.</div>' : '') + '</div>';
        var ok = document.createElement('button'); ok.className = 'ym-btn primary'; ok.textContent = 'See my matches';
        ok.onclick = function () { Q.ov.close(); Matches.setTab('eligible'); };
        foot.appendChild(ok);
      } catch (e) {
        toast('Could not refresh matches: ' + e.message, 'error');
        if (Q.ov) Q.ov.close();
      }
    }
  };

  // Shared input renderer for the questionnaire and the details view.
  function renderInput(host, q, foot, onAnswer) {
    host.innerHTML = '';
    function primary(label, fn) {
      var b = document.createElement('button'); b.className = 'ym-btn primary'; b.textContent = label; b.onclick = fn;
      foot.appendChild(b); return b;
    }
    if (q.kind === 'confirm' && q.current_value !== undefined) {
      var wrap = document.createElement('div'); wrap.className = 'ym-opts';
      var yes = document.createElement('button'); yes.className = 'ym-opt'; yes.textContent = 'Yes, still correct';
      var no = document.createElement('button'); no.className = 'ym-opt'; no.textContent = 'No, it has changed';
      yes.onclick = function () { onAnswer(q.current_value); };
      no.onclick = function () { var q2 = Object.assign({}, q, { kind: 'ask' }); foot.querySelectorAll('.ym-btn.primary').forEach(function (b) { b.remove(); }); renderInput(host, q2, foot, onAnswer); };
      wrap.appendChild(yes); wrap.appendChild(no); host.appendChild(wrap);
      return;
    }
    var inp = q.input;
    if ((inp === 'choice' || inp === 'multi' || inp === 'yesno') && !(q.options && q.options.length)) inp = 'text';
    if (inp === 'yesno' || (inp === 'choice' && q.options.length <= 12)) {
      var w = document.createElement('div'); w.className = 'ym-opts';
      (q.options || []).forEach(function (o) {
        var b = document.createElement('button'); b.className = 'ym-opt'; b.textContent = o.label;
        if (q.current_value !== undefined && q.current_value === o.value) b.classList.add('sel');
        b.onclick = function () { onAnswer(o.value); };
        w.appendChild(b);
      });
      host.appendChild(w);
    } else if (inp === 'choice') {
      var s = document.createElement('select'); s.className = 'ym-input';
      s.innerHTML = '<option value="">Select…</option>' + q.options.map(function (o, i) { return '<option value="' + i + '">' + esc(o.label) + '</option>'; }).join('');
      host.appendChild(s);
      primary('Save', function () { if (s.value === '') return toast('Please choose an option', 'error'); onAnswer(q.options[+s.value].value); });
    } else if (inp === 'multi') {
      var w2 = document.createElement('div'); w2.className = 'ym-opts'; var picked = {};
      (q.options || []).forEach(function (o) {
        var b = document.createElement('button'); b.className = 'ym-opt'; b.textContent = o.label;
        b.onclick = function () { picked[o.value] = !picked[o.value]; b.classList.toggle('sel', !!picked[o.value]); };
        w2.appendChild(b);
      });
      host.appendChild(w2);
      primary('Save', function () { onAnswer(Object.keys(picked).filter(function (k) { return picked[k]; })); });
    } else {
      var i = document.createElement('input'); i.className = 'ym-input';
      i.type = inp === 'number' ? 'number' : (inp === 'date' ? 'date' : 'text');
      if (q.min != null) i.min = q.min; if (q.max != null) i.max = q.max;
      if (q.unit) i.placeholder = q.unit;
      if (q.current_value != null) i.value = q.current_value;
      host.appendChild(i);
      if (q.unit && inp === 'number') { var u = document.createElement('div'); u.style.cssText = 'font-size:12px;color:#64748b;margin-top:6px'; u.textContent = 'Unit: ' + q.unit; host.appendChild(u); }
      var go = function () {
        var v = i.value.trim();
        if (!v) return toast('Please enter a value or skip', 'error');
        onAnswer(inp === 'number' ? Number(v) : v);
      };
      i.addEventListener('keydown', function (e) { if (e.key === 'Enter') go(); });
      primary('Save', go);
      setTimeout(function () { i.focus(); }, 30);
    }
  }

  // ================================================================== DETAILS
  var ICON = { met: '✓', not_met: '✕', unknown: '?', na: '–' };
  var Details = {
    ov: null,
    open: async function (id, analyse, opts) {
      // Keep the active scheme available to legacy dashboard actions such as
      // the AI readiness button, which are rendered outside this modal.
      window._currentReadinessSchemeId = Number(id) || null;
      window.currentSchemeId = window._currentReadinessSchemeId;
      opts = opts || {};
      if (Details.ov) Details.ov.close();
      Details.ov = overlay('<div class="ym-modal-head"><div><h3 id="ym-d-title">Loading…</h3><small id="ym-d-sub"></small></div><button class="ym-x" aria-label="Close">✕</button></div>' +
        '<div class="ym-modal-body" id="ym-d-body"><div style="text-align:center;padding:30px"><div class="ym-spin"></div>' + (analyse ? 'Reading the full scheme guidelines…' : 'Checking your eligibility…') + '</div></div><div class="ym-modal-foot" id="ym-d-foot"></div>',
        { onClose: function () { Details.ov = null; } });
      Details.ov.querySelector('.ym-x').onclick = function () { Details.ov.close(); };
      try {
        var d = await api('GET', '/api/v2/schemes/' + id + '/eligibility' + (analyse ? '?analyse=1' : ''));
        Details.render(d, opts);
      } catch (e) {
        if (e.status === 401) {
          try {
            var pub = await api('GET', '/api/schemes/' + id);
            if (pub && pub.scheme) {
              Details.renderPublic(pub.scheme);
              return;
            }
          } catch (pubErr) { /* fall through to login prompt */ }
        }
        $('ym-d-body').innerHTML = e.status === 401 ?
          '<p style="font-size:14px;color:#A1A1A6">Please <a href="auth.html#login" style="color:#FFFFFF;text-decoration:underline">log in</a> to check your eligibility. ' +
          'Your saved profile is used so you only answer what is still needed.</p>' :
          '<p style="color:#FFFFFF">Could not load this scheme: ' + esc(e.message) + '</p>';
      }
    },
    splitItems: function (raw, keepLineBreaks, preserveDuplicates) {
      if (!raw) return [];
      var cleaned = decodePlain(raw)
        .replace(/\[([^\]]+)\]\((?:https?:\/\/|\/)[^)]+\)/g, '$1')
        .replace(/\*\*|__|`/g, '')
        // Drop standalone boolean artifacts ("True", "False") from scraped scheme data
        .replace(/^\s*(?:true|false)\s*$/gim, '')
        // Attach standalone punctuation (".", ",", ";", ":") back onto the preceding line
        .replace(/\n+\s*([.,;:!?])/g, '$1')
        // Join "Step N:" label-only lines with their step text
        .replace(/(?:^|\n)\s*(Step\s+\d+\s*[:\-–]?)\s*\n+/gi, '\n$1 ');

      // Rejoin mid-sentence line breaks (e.g. "...to the\nDistrict Social Security Officer.")
      var rawLines = cleaned.split(/\n+/).map(function (l) { return l.trim(); }).filter(Boolean);
      var merged = [];
      for (var i = 0; i < rawLines.length; i++) {
        var line = rawLines[i];
        var startsNewItem = /^(?:[-*•●▪>#]|\d+[.)]|[ivxlcdm]+[.)]|step\s+\d+\b)/i.test(line);
        if (!keepLineBreaks && merged.length && !startsNewItem) {
          var prev = merged[merged.length - 1];
          // Merge if previous line ended mid-sentence (no terminal punctuation)
          if (!/[.!?:;]$/.test(prev) || /[,(\/\-]$/.test(prev)) {
            merged[merged.length - 1] = prev + ' ' + line;
            continue;
          }
        }
        merged.push(line);
      }

      var seen = {};
      var items = merged.join('\n')
        .split(/\n+|\s*[•●▪]\s*|\s+(?=(?:\d+[.)]|[ivxlcdm]+[.)]|Step\s+\d+[:\-–])\s+)/i)
        .map(function (item) {
          return item
            .replace(/^\s*(?:[-*•>#]+\s*)+/g, '')
            .replace(/^\s*(?:\d+[.)]|[ivxlcdm]+[.)])\s+/i, '')
            .replace(/\s+([.,;:!?])/g, '$1')
            .replace(/"\s+([^"]+?)\s+"/g, '"$1"')
            .replace(/“\s+([^”]+?)\s+”/g, '“$1”')
            .replace(/\s{2,}/g, ' ')
            .trim();
        })
        .filter(function (item) {
          if (!item) return false;
          if (/^(?:true|false)$/i.test(item)) return false;
          if (/^[.,;:!?'"()\[\]\-–—*_#>\s]+$/.test(item)) return false;
          var key = item.replace(/\(\s*https?:\/\/[^)]+\)/gi, '').replace(/https?:\/\/\S+/gi, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
          if (!key || (!preserveDuplicates && seen[key])) return false;
          seen[key] = true;
          return true;
        });
      if (!items.length) {
        var fallback = decodePlain(raw).replace(/\[([^\]]+)\]\((?:https?:\/\/|\/)[^)]+\)/g, '$1').replace(/[*_#>`]/g, '').replace(/^\s*(?:true|false)\s*$/gim, '').trim();
        if (fallback && !/^[.,;:!?\s]+$/.test(fallback)) items = [fallback];
      }
      return items;
    },
    sectionBox: function (title, bodyHtml) {
      if (!bodyHtml) return '';
      return '<div class="ym-detail-section">' + (title ? '<div class="ym-sec">' + esc(title) + '</div>' : '') + bodyHtml + '</div>';
    },
    renderDocuments: function (raw, documents) {
      var items = Array.isArray(documents) ? documents.slice() : [];
      var seen = {};
      items.forEach(function (it) {
        var key = String((it && it.name) || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
        if (key) seen[key] = true;
      });
      Details.splitItems(raw, true).forEach(function (name) {
        var key = String(name || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
        if (key && !seen[key]) {
          seen[key] = true;
          items.push({ name: name });
        }
      });
      var statuses = { available: 'You have it', missing: 'Missing', unknown: 'Not recorded' };
      var rows = items.map(function (item) {
        return '<li style="padding:5px 0">' + esc(item.name) +
          (item.mandatory === false ? ' <small>(if applicable)</small>' : '') +
          (statuses[item.status] ? ' <small style="color:#a2a4a9">· ' + statuses[item.status] + '</small>' : '') + '</li>';
      }).join('');
      return rows ? Details.sectionBox('Documents required', '<ul style="margin:0;padding-left:22px;list-style:disc">' + rows + '</ul>') : '';
    },
    renderDescription: function (raw) {
      var text = decodePlain(raw).replace(/\s{2,}/g, ' ').trim();
      if (!text) return '';
      var hasStructure = text.indexOf('•') !== -1 || /\s\d+\.\s+[A-Z]/.test(text);
      if (!hasStructure) {
        return '<p style="font-size:15px;color:#a2a4a9;line-height:1.55;margin:0 0 14px">' + esc(text) + '</p>';
      }
      var parts = text
        .replace(/\s+(?=\d+\.\s+[A-Z])/g, '\n')
        .replace(/\s*[•●▪]\s*/g, '\n• ')
        .split(/\n+/)
        .map(function (p) { return p.trim(); })
        .filter(Boolean);
      return '<div style="margin:0 0 14px">' + parts.map(function (part) {
        if (part.charAt(0) === '•') {
          return '<div class="ym-req" style="padding:6px 0"><div class="ic na">•</div><div style="flex:1;font-size:14.5px;color:#a2a4a9;line-height:1.5">' + esc(part.slice(1).trim()) + '</div></div>';
        }
        return '<p style="font-size:15px;color:#a2a4a9;line-height:1.55;margin:0 0 10px">' + esc(part) + '</p>';
      }).join('') + '</div>';
    },
    renderProcessItems: function (procItems, processLinks) {
      if (!procItems || !procItems.length) return '';
      var linkHeadings = procItems.filter(function (item) {
        return !/^step\s+\d+\b/i.test(item) && /:$/.test(item) && item.length <= 90;
      }).map(function (item) { return item.replace(/:$/, '').toLowerCase(); });
      var linksByLabel = {};
      (Array.isArray(processLinks) ? processLinks : []).forEach(function (link) {
        if (!link || !/^https?:\/\//i.test(link.href || '') && !/^\/(?!\/)/.test(link.href || '')) return;
        var key = String(link.label || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
        if (key) (linksByLabel[key] = linksByLabel[key] || []).push(link);
      });
      function itemHtml(item) {
        var key = String(item || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
        var matches = linksByLabel[key];
        var link = matches && matches.length ? matches.shift() : null;
        if (link) return '<a href="' + esc(link.href) + '" target="_blank" rel="noopener noreferrer">' + esc(item) + '</a>';
        return esc(item);
      }
      function repeatedLinkSummary(item) {
        var clickCount = (item.match(/\bclick\s+here\b/gi) || []).length;
        if (clickCount < 2) return false;
        var labelCount = linkHeadings.filter(function (label) {
          return label.length > 2 && item.toLowerCase().indexOf(label) >= 0;
        }).length;
        return labelCount >= 2;
      }
      var groups = [];
      var current = { title: 'How to apply', items: [] };
      var seenStep2Plus = false;
      var optionNum = 1;
      procItems.forEach(function (item) {
        var isHeading = !/^step\s+\d+\b/i.test(item) && /:$/.test(item) && item.length <= 90;
        if (isHeading) {
          if (current.items.length) groups.push(current);
          current = { title: 'How to apply · ' + item.replace(/:$/, ''), items: [] };
          seenStep2Plus = false;
          return;
        }
        if (/^step\s+1\b/i.test(item) && seenStep2Plus) {
          if (current.items.length) groups.push(current);
          optionNum += 1;
          current = { title: 'How to apply · Option ' + optionNum, items: [] };
          seenStep2Plus = false;
        } else if (/^step\s+[2-9]\d*\b/i.test(item)) {
          seenStep2Plus = true;
        }
        // Some scraped pages append a flattened duplicate of the link sections
        // (e.g. "User Manual: Click here - Contact Us: Click here"). The actual
        // sections above already contain the links, so don't repeat that summary.
        if (repeatedLinkSummary(item)) return;
        // A standalone link label without a destination or any surrounding
        // instruction is not useful application guidance.
        if (/^click\s+here\s*[.!]?$/i.test(item)) return;
        current.items.push(item);
      });
      if (current.items.length) groups.push(current);
      // Historical extracted text sometimes repeats the same process once as
      // plain text and again as formatted Markdown. Merge duplicate sections,
      // while keeping identical steps across distinct sections (registration
      // and login each need their own Step 1).
      var groupsByTitle = {};
      groups = groups.reduce(function (out, group) {
        var key = group.title.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
        var existing = groupsByTitle[key];
        if (!existing) {
          existing = groupsByTitle[key] = { title: group.title, items: [], seen: {} };
          out.push(existing);
        }
        group.items.forEach(function (item) {
          var itemKey = item.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
          if (itemKey && !existing.seen[itemKey]) {
            existing.seen[itemKey] = true;
            existing.items.push(item);
          }
        });
        return out;
      }, []);
      return groups.filter(function (g) { return g.items.length > 0; }).map(function (g) {
        var rows = g.items.map(function (item) {
          return '<div class="ym-req"><div class="ic na">→</div><div style="flex:1"><div style="font-size:15px">' + itemHtml(item) + '</div></div></div>';
        }).join('');
        return Details.sectionBox(g.title, rows);
      }).join('');
    },
    openOfficialPage: function (scheme) {
      if (!scheme) return;
      var link = scheme.application_link || scheme.applicationLink;
      if (!/^https?:\/\//i.test(String(link || ''))) {
        toast('Official page link is unavailable for this scheme.', 'error');
        return;
      }
      window.open(link, '_blank', 'noopener,noreferrer');
    },
    renderPublic: function (s) {
      if (!Details.ov || !s) return;
      $('ym-d-title').textContent = decodePlain(s.name || 'Scheme Details');
      $('ym-d-sub').textContent = s.category || 'General';
      var html = '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:16px">' +
        '<span class="ym-chip possible" style="font-size:13px;padding:5px 13px">Guest preview</span>' +
        '<span class="ym-cat-pill">Log in to check personal eligibility</span>' +
        '</div>';
      if (s.description) html += Details.sectionBox('', Details.renderDescription(s.description));
      var benefitItems = Details.splitItems(s.benefits);
      if (benefitItems.length) {
        html += Details.sectionBox('Benefits', benefitItems.map(function (item) {
          return '<div class="ym-req"><div class="ic na">✦</div><div style="flex:1"><div style="font-size:15px;font-weight:500">' + esc(item) + '</div></div></div>';
        }).join(''));
      }
      var eligItems = Details.splitItems(s.eligibility);
      if (eligItems.length) {
        html += Details.sectionBox('Eligibility conditions', eligItems.map(function (item) {
          return '<div class="ym-req"><div class="ic na">•</div><div style="flex:1"><div style="font-size:15px;font-weight:500">' + esc(item) + '</div></div></div>';
        }).join(''));
      }
      var cr = s.criteria || {};
      html += Details.renderDocuments(cr.documentsRequired);
      var procItems = Details.splitItems(cr.applicationProcess);
      html += Details.renderProcessItems(procItems);
      $('ym-d-body').innerHTML = html;
      var foot = $('ym-d-foot'); foot.innerHTML = '';
      var loginBtn = document.createElement('a');
      loginBtn.className = 'ym-btn primary';
      loginBtn.textContent = 'Log in to check eligibility';
      loginBtn.href = 'auth.html#login';
      foot.appendChild(loginBtn);
      if (s.applicationLink && /^https?:\/\//i.test(s.applicationLink)) {
        var l = document.createElement('a');
        l.className = 'ym-btn ghost';
        l.textContent = 'View on Official Page ↗';
        l.href = s.applicationLink;
        l.target = '_blank';
        l.rel = 'noopener noreferrer';
        foot.appendChild(l);
      }
    },
    runReadiness: function (schemeId, eligibilityDetail) {
      // Readiness must use the same deterministic evaluation as the scheme card.
      // An independent LLM summary can contradict saved facts or invent criteria.
      if (!eligibilityDetail || Number(eligibilityDetail.id) !== Number(schemeId)) {
        return Details.open(schemeId, false, { openReadiness: true });
      }
      Details.renderReadiness(schemeId, eligibilityDetail);
    },
    renderReadiness: function (schemeId, eligibilityDetail) {
      var host = $('ym-d-readiness-host');
      if (!host || !eligibilityDetail) return;
      var state = String(eligibilityDetail.status || 'possible').toLowerCase();
      var verdict = state === 'eligible' ? 'Eligible' : (state === 'ineligible' ? 'Not eligible' : 'Needs more information');
      var summary = state === 'ineligible'
        ? 'The saved profile does not meet one or more required conditions listed below.'
        : (state === 'eligible'
          ? 'The saved profile meets all currently verified required conditions.'
          : 'Some required conditions cannot yet be confirmed from the saved profile.');
      var requirements = (eligibilityDetail.requirements || []).filter(function (r) { return r.mandatory; });
      var labels = { met: 'Meets requirement', not_met: 'Does not meet', unknown: 'Needs information', na: 'Not applicable' };
      var html = '<div class="ym-readiness-panel">' +
        '<div class="ym-readiness-head">' +
        '<div style="font-size:14px;font-weight:600;color:#FFFFFF">Readiness Analysis</div>' +
        '<span class="ym-readiness-verdict">' + READINESS_ICON + ' ' + esc(verdict) + '</span>' +
        '</div>' +
        '<p style="font-size:13px;line-height:1.55;margin:0 0 12px;color:#A1A1A6">' + esc(summary) + '</p>';

      requirements.forEach(function (r) {
        var status = String(r.status || 'unknown').toLowerCase();
        var title = r.description || 'Eligibility condition';
        var facts = Array.isArray(r.facts) ? r.facts : [];
        var evidence = facts.map(function (f) {
          return (f.label || f.attribute || 'Profile detail') + ': ' + (f.display || 'recorded');
        });
        var detail;
        if (status === 'met') {
          detail = evidence.length ? 'Saved profile: ' + evidence.join('; ') + '. This satisfies the condition.' : 'The eligibility engine confirms this condition from the saved profile.';
        } else if (status === 'not_met') {
          detail = evidence.length ? 'Saved profile: ' + evidence.join('; ') + '. This does not satisfy the condition.' : 'The saved profile does not satisfy this condition.';
        } else if (status === 'na') {
          detail = 'This condition does not apply to the current profile.';
        } else {
          detail = r.needs_review ? 'The scheme wording needs verification before this can be decided.' : 'This is not confirmed in the saved profile yet.';
        }
        var label = r.needs_review ? 'Needs review' : (labels[status] || 'Needs information');
        html += '<div class="ym-readiness-item">' +
          '<div style="display:flex;justify-content:space-between;gap:8px;align-items:center">' +
          '<span style="font-size:13px;font-weight:600;color:#FFFFFF">' + esc(title) + '</span>' +
          '<span class="ym-cat-pill">' + esc(label) + '</span>' +
          '</div>' +
          '<div style="font-size:12px;color:#A1A1A6;margin-top:4px">' + esc(detail) + '</div>' +
          '</div>';
      });
      if (!requirements.length) {
        html += '<p style="font-size:12px;color:#A1A1A6">No structured conditions are available; see the eligibility conditions in the scheme details.</p>';
      }
      html += '<p style="font-size:11px;line-height:1.45;margin:12px 0 0;color:#85858B">Results use the same eligibility check as the scheme details. A condition marked “Needs information” is unknown, not a failed requirement.</p></div>';
      host.innerHTML = html;
      host.style.display = 'block';
      host.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    },
    render: function (d, opts) {
      opts = opts || {};
      if (!Details.ov) return;
      $('ym-d-title').textContent = decodePlain(d.name);
      $('ym-d-sub').textContent = decodePlain(d.category || 'General');
      var label = { eligible: 'You are fully eligible', possible: 'You may be eligible', ineligible: 'You are not eligible' }[d.status];
      var html = '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:16px">' +
        '<span class="ym-chip ' + d.status + '" style="font-size:13px;padding:5px 13px">' + label + '</span>' +
        (d.reviewed ? '<span class="ym-cat-pill">Full guidelines analysed</span>' :
          (d.analysis === 'incomplete' ? '<span class="ym-cat-pill">Guidelines partly analysed · needs review</span>' :
            '<span class="ym-cat-pill">Summary data · analysis ' + esc(d.analysis || 'pending') + '</span>')) +
        '</div>';
      if (d.summary || d.description) html += Details.sectionBox('', Details.renderDescription(d.summary || d.description));
      var benefitItems = Details.splitItems(d.benefits);
      if (benefitItems.length) {
        html += Details.sectionBox('Benefits', benefitItems.map(function (item) {
          return '<div class="ym-req"><div class="ic na">✦</div><div style="flex:1"><div style="font-size:15px;font-weight:500">' + esc(item) + '</div></div></div>';
        }).join(''));
      }
      html += '<div id="ym-d-readiness-host" style="display:none"></div>';
      if (d.status === 'ineligible' && d.blocking.length) {
        html += Details.sectionBox('Why not', d.blocking.map(function (b) { return '<div class="ym-readiness-panel" style="margin:6px 0">' + esc(b.reason || b.description) + '</div>'; }).join(''));
      }
      var reqs = (d.requirements || []).filter(function (r) { return r.mandatory; });
      var opt = (d.requirements || []).filter(function (r) { return !r.mandatory; });
      if (reqs.length) {
        html += Details.sectionBox('Eligibility conditions', reqs.map(function (r) {
          return '<div class="ym-req"><div class="ic ' + r.status + '">' + ICON[r.status] + '</div><div style="flex:1"><div style="font-size:15px;font-weight:500">' + esc(r.description) +
            (r.needs_review ? ' <span style="font-size:12px;color:#8b8d93">(to be verified)</span>' : '') + '</div></div></div>';
        }).join(''));
      } else {
        var eligItems = Details.splitItems(d.eligibility_text || d.eligibility);
        if (eligItems.length) {
          html += Details.sectionBox('Eligibility conditions', eligItems.map(function (item) {
            return '<div class="ym-req"><div class="ic na">•</div><div style="flex:1"><div style="font-size:15px;font-weight:500">' + esc(item) + '</div></div></div>';
          }).join(''));
        }
      }
      if (opt.length) html += Details.sectionBox('Preferences (not required)', opt.map(function (r) { return '<div class="ym-req"><div class="ic na">•</div><div style="font-size:15px">' + esc(r.description) + '</div></div>'; }).join(''));
      html += Details.renderDocuments(d.documents_required, d.documents);
      // The same step can legitimately occur in separate process sections.
      // Preserve duplicates here rather than deduping across the whole field.
      var procItems = Details.splitItems(d.application_process, false, true);
      html += Details.renderProcessItems(procItems, d.application_process_links);
      if (d.notes && d.notes.admin && d.notes.admin.length) html += Details.sectionBox('Good to know', '<ul style="font-size:14px;color:#a2a4a9;padding-left:18px;margin:0">' + d.notes.admin.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('') + '</ul>');
      $('ym-d-body').innerHTML = html;
      var foot = $('ym-d-foot'); foot.innerHTML = '';
      // Keep the entry point tied to real questions returned for this scheme.
      // A prior "Not sure" skip should not make the button disappear; clicking
      // it reopens those questions so the user can answer them later.
      var qs = ((d.questionnaire && d.questionnaire.questions) || []).filter(function (q) {
        return q && q.attribute && String(q.text || '').trim();
      });
      if (qs.length) {
        var b = document.createElement('button'); b.className = 'ym-btn primary';
        b.textContent = 'Answer questions (' + qs.length + ')';
        b.onclick = function () {
          qs.forEach(function (q) {
            delete Matches.skipped[q.attribute];
            if (q.show_if) delete Matches.skipped[q.show_if.attribute];
          });
          Q.open({ questionnaire: d.questionnaire }, { mode: 'scheme', schemeId: d.id, onDone: function (nd) { Details.render(nd); } });
        };
        foot.appendChild(b);
      }
      var rb = document.createElement('button'); rb.className = 'ym-btn readiness';
      rb.innerHTML = READINESS_ICON + '<span>Readiness Analysis</span>';
      rb.onclick = function () { Details.runReadiness(d.id, d); };
      foot.appendChild(rb);
      if (!d.reviewed && d.analysis !== 'unavailable') {
        var a = document.createElement('button'); a.className = 'ym-btn soft'; a.textContent = 'Analyse full guidelines';
        a.onclick = function () { Details.open(d.id, true); };
        foot.appendChild(a);
      }
      if (d.application_link && /^https?:\/\//i.test(d.application_link)) {
        var l = document.createElement('a');
        l.className = 'ym-btn ghost';
        l.textContent = 'View on Official Page ↗';
        l.href = d.application_link;
        l.target = '_blank';
        l.rel = 'noopener noreferrer';
        foot.appendChild(l);
      }
      if (opts.openReadiness) Details.runReadiness(d.id, d);
      // The possible-match card stays open underneath. Ask only the questions
      // returned for this scheme, and let the scheme answer endpoint save and re-evaluate.
      if (opts.autoAsk && qs.length) {
        Q.open({ questionnaire: d.questionnaire }, {
          mode: 'scheme', schemeId: d.id,
          onDone: function (updated) { Details.render(updated); }
        });
      }
    }
  };

  // ================================================================== STRICT AUDIT (chat)
  var Audit = {
    state: null,
    _suggestSeq: 0,
    _suggestTimer: null,
    hideSuggest: function () {
      var box = $('ym-audit-suggest');
      if (box) { box.style.display = 'none'; box.innerHTML = ''; }
    },
    bindSuggest: function () {
      var inp = $('chat-input');
      if (!inp || inp._ymSuggestBound) return;
      inp._ymSuggestBound = true;
      var area = inp.closest('.chat-input-area');
      if (area && !$('ym-audit-suggest')) {
        var box = document.createElement('div');
        box.id = 'ym-audit-suggest';
        box.className = 'ym-audit-suggest';
        box.style.display = 'none';
        area.insertBefore(box, area.firstChild);
      }
      inp.addEventListener('input', function () {
        clearTimeout(Audit._suggestTimer);
        if (!window._isAuditMode || !Audit.state || Audit.state.step !== 'finding') {
          Audit.hideSuggest();
          return;
        }
        var q = (inp.value || '').trim();
        if (q.length < 2) { Audit.hideSuggest(); return; }
        Audit._suggestTimer = setTimeout(async function () {
          var seq = ++Audit._suggestSeq;
          try {
            var res = await api('GET', '/api/schemes?q=' + encodeURIComponent(q) + '&limit=20');
            if (seq !== Audit._suggestSeq || !window._isAuditMode || !Audit.state || Audit.state.step !== 'finding') return;
            var rawList = (res && res.schemes) || [];
            var ql = q.toLowerCase();
            rawList.sort(function (a, b) {
              var an = (a.name || '').toLowerCase(), bn = (b.name || '').toLowerCase();
              var aStarts = an.indexOf(ql) === 0 ? 0 : (an.indexOf(ql) >= 0 ? 1 : 2);
              var bStarts = bn.indexOf(ql) === 0 ? 0 : (bn.indexOf(ql) >= 0 ? 1 : 2);
              return aStarts - bStarts;
            });
            var list = rawList.slice(0, 6);
            var box = $('ym-audit-suggest');
            if (!box) return;
            if (!list.length) { Audit.hideSuggest(); return; }
            box.innerHTML = '';
            list.forEach(function (s) {
              var btn = document.createElement('div');
              btn.setAttribute('role', 'button');
              btn.setAttribute('tabindex', '0');
              btn.className = 'ym-audit-item';
              btn.innerHTML = '<span class="ym-audit-item-name">' + esc(s.name) + '</span>' +
                (s.category ? '<span class="ym-audit-item-cat">' + esc(s.category) + '</span>' : '');
              btn.onclick = function () {
                Audit.hideSuggest();
                inp.value = '';
                Audit.say(esc(s.name), 'user');
                Audit.find({ scheme_id: s.id });
              };
              btn.onkeydown = function (ev) {
                if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); btn.onclick(); }
              };
              box.appendChild(btn);
            });
            box.style.display = 'block';
          } catch (e) { Audit.hideSuggest(); }
        }, 180);
      });
      document.addEventListener('click', function (e) {
        var box = $('ym-audit-suggest');
        if (box && e.target !== inp && !box.contains(e.target)) Audit.hideSuggest();
      });
    },
    start: function () {
      window._isAuditMode = true;
      Audit.state = { step: 'finding', schemeId: null, current: null, skipped: {}, answeredAny: false };
      var cb = $('chatbox'); if (cb && cb.style.display === 'none' && typeof window.toggleChat === 'function') window.toggleChat();
      var msgs = $('chat-messages'); if (msgs) msgs.innerHTML = '';
      Audit.hideSuggest();
      Audit.bindSuggest();
      Audit.say('Which scheme would you like me to audit? Type its name below. I\'ll use everything already in your profile and only ask what is still missing.');
      Audit.enableInput('Type a scheme name…');
    },
    say: function (html, who) {
      var c = $('chat-messages'); if (!c) return;
      var d = document.createElement('div'); d.className = 'message ' + (who || 'bot'); d.innerHTML = html;
      c.appendChild(d); c.scrollTop = c.scrollHeight; return d;
    },
    typing: function () { return typeof window.addTypingMsg === 'function' ? window.addTypingMsg() : null; },
    untype: function (id) { var el = id && $(id); if (el) el.remove(); },
    enableInput: function (ph) { var i = $('chat-input'); if (i) { i.disabled = false; i.placeholder = ph || 'Type your message...'; i.focus(); } },
    disableInput: function (ph) { var i = $('chat-input'); if (i) { i.disabled = true; i.placeholder = ph || 'Choose an option above...'; } },
    buttons: function (opts, cb) {
      var c = $('chat-messages'); var wrap = document.createElement('div'); wrap.className = 'ym-audit-actions';
      opts.forEach(function (o) {
        var b = document.createElement('button');
        b.type = 'button';
        b.textContent = o.label;
        b.className = 'ym-audit-btn' + (o.primary ? ' primary' : '');
        b.onclick = function () {
          wrap.querySelectorAll('button').forEach(function (x) { x.disabled = true; x.classList.remove('sel'); });
          b.classList.add('sel');
          cb(o);
        };
        wrap.appendChild(b);
      });
      c.appendChild(wrap); c.scrollTop = c.scrollHeight;
    },
    handle: async function (msg) {
      Audit.hideSuggest();
      var st = Audit.state; if (!st) return Audit.start();
      if (st.step === 'finding') return Audit.find({ query: msg });
      if (st.step === 'answering' && st.current) {
        var q = st.current;
        var v = msg.trim();
        if (/^skip$/i.test(v)) { st.skipped[q.attribute] = true; return Audit.next(st.detail); }
        if (q.input === 'number') { var n = Number(v.replace(/[,₹\s]/g, '')); if (isNaN(n)) { Audit.say('Please enter a number (or type "skip").'); return; } v = n; }
        return Audit.answer(q, v, null, true);
      }
    },
    find: async function (body) {
      var t = Audit.typing();
      try {
        var d = await api('POST', '/api/v2/strict-audit/start', body);
        Audit.untype(t);
        if (d.multiple) {
          Audit.say('I found several schemes. Which one do you mean?');
          Audit.buttons(d.schemes.map(function (s) { return { label: s.name, id: s.id }; }), function (o) { Audit.find({ scheme_id: o.id }); });
          return;
        }
        Audit.state.schemeId = d.id; Audit.state.detail = d;
        var known = (d.requirements || []).filter(function (r) { return r.mandatory && r.status !== 'unknown'; }).length;
        var statusNote = d.reviewed ? 'I read the full guidelines.' :
          (d.analysis === 'failed' ? 'Automatic guideline extraction failed for this scheme.' : 'Full guidelines analysis: ' + esc(d.analysis) + '.');
        Audit.say('<b>' + esc(d.name) + '</b><br><small>' + statusNote +
          (known ? ' I already checked ' + plural(known, 'condition') + ' using your saved profile.' : '') + '</small>');
        Audit.next(d);
      } catch (e) {
        Audit.untype(t);
        Audit.say(esc(e.status === 404 ? 'I couldn\'t find a scheme with that name. Try another name.' : ('Something went wrong: ' + e.message)));
      }
    },
    next: function (d) {
      var st = Audit.state; st.detail = d;
      var qs = ((d.questionnaire && d.questionnaire.questions) || []).filter(function (q) { return !st.skipped[q.attribute] && !(q.show_if && st.skipped[q.show_if.attribute]); });
      if (d.status === 'possible' && qs.length) {
        var q = qs[0]; st.current = q; st.step = 'answering';
        Audit.say(esc(q.text) + (q.note ? '<br><small>' + esc(q.note) + '</small>' : ''));
        var qopts = q.options || [];
        var opts = (qopts.length && (q.input === 'yesno' || (q.input === 'choice' && qopts.length <= 10))) ? qopts.slice() : null;
        if (opts) {
          opts.push({ label: 'Skip', value: '__skip__' });
          Audit.disableInput();
          Audit.buttons(opts, function (o) {
            if (o.value === '__skip__') { st.skipped[q.attribute] = true; Audit.next(st.detail); return; }
            Audit.answer(q, o.value, o.label);
          });
        } else Audit.enableInput(q.input === 'number' ? 'Type a number (or "skip")…' : 'Type your answer (or "skip")…');
        return;
      }
      Audit.verdict(d);
    },
    answer: async function (q, value, label, skipEcho) {
      Audit.state.answeredAny = true;
      if (!skipEcho) Audit.say(esc(label != null ? label : String(value)), 'user');
      var t = Audit.typing();
      try {
        var res = await api('POST', '/api/v2/strict-audit/answer', { scheme_id: Audit.state.schemeId, answers: [{ attribute: q.attribute, value: value, question: q.text }] });
        Audit.untype(t);
        Audit.next(res.scheme);
      } catch (e) {
        Audit.untype(t);
        var errs = e.data && e.data.errors;
        Audit.say(esc(errs ? errs[Object.keys(errs)[0]] : ('Could not save that answer: ' + e.message)));
      }
    },
    verdict: function (d) {
      var title = { eligible: 'Eligible', possible: 'Needs verification', ineligible: 'Not eligible' }[d.status] || 'Result';
      var known = (d.requirements || []).filter(function (r) { return r.mandatory && r.status !== 'unknown'; }).length;
      var lines = '';
      if (d.status === 'ineligible') lines = d.blocking.slice(0, 3).map(function (b) { return '• ' + esc(b.description); }).join('<br>');
      else if (d.status === 'possible') {
        if (d.analysis === 'failed' && !known) {
          lines = 'I couldn\'t extract the eligibility questions for this scheme right now, so nothing was checked against your profile. Click <b>View details</b> to read the eligibility rules.';
        } else if (d.reason_code === 'review_required') {
          lines = 'Part of this scheme’s guidelines could not be verified completely, so I can’t confirm eligibility yet. ' +
            'Click <b>View details</b> to read the official eligibility rules.';
        } else if (d.reason_code === 'analysis_failed') {
          lines = 'The full guidelines of this scheme could not be analysed, so eligibility can’t be confirmed. ' +
            'Click <b>View details</b> to read the official eligibility rules.';
        } else if (d.reason_code === 'full_review_pending' || d.reason_code === 'review_incomplete') {
          lines = known ?
            'You meet the ' + plural(known, 'condition') + ' I could check; the full guidelines still need to be verified.' :
            'The full guidelines for this scheme could not be verified yet, so no conditions were checked.';
        } else {
          lines = 'Still unknown:<br>' + d.unresolved.slice(0, 4).map(function (u) { return '• ' + esc(u.description); }).join('<br>');
        }
      }
      else lines = 'You meet every eligibility condition in the guidelines.';
      var savedNote = (Audit.state && Audit.state.answeredAny) ? '<div class="ym-audit-saved">Your answers are saved to your profile and used for all future matches.</div>' : '';
      var el = Audit.say('<div class="ym-audit-pill ' + esc(d.status) + '">' + title + '</div><div class="ym-audit-body">' + lines + '</div>' + savedNote);
      if (el) el.classList.add('ym-audit-verdict', d.status);
      Audit.buttons([{ label: 'View details', k: 'd', primary: true }, { label: 'Audit another scheme', k: 'a' }], function (o) { if (o.k === 'd') Details.open(d.id); else Audit.start(); });
      window._isAuditMode = false; Audit.state.step = 'done';
      Audit.enableInput('Type your message...');
      Matches.refresh(true);
    }
  };

  // ================================================================== ANSWER SHEETS (print / scan)
  var Sheet = {
    // Testing/diagnostic export: preserve the exact frozen questions and
    // metadata as JSON without loading hundreds of rendered PNG pages.
    printJson: async function (scope, schemeId) {
      var ov = YMReasoning.fullscreen({
        phrases: ['Collecting the current questionnaire', 'Preparing JSON export'],
        subtitle: 'Creating a machine-readable copy of the questions.'
      });
      try {
        var s = await api('POST', '/api/v2/sheets', { scope: scope || 'matches', scheme_id: schemeId || null });
        var blob = new Blob([JSON.stringify(s, null, 2)], { type: 'application/json;charset=utf-8' });
        var a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = 'yojanamitra-questionnaire-' + (s.code || 'export') + '.json';
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
        ov.close();
        toast('Questionnaire JSON downloaded', 'success');
      } catch (e) { ov.close(); toast((e.data && e.data.message) || ('Could not export JSON: ' + e.message), 'error'); }
    },
    print: async function (scope, schemeId) {
      var ov = YMReasoning.fullscreen({
        phrases: [
          'Creating personalised questions for you',
          'Grouping high-impact eligibility items',
          'Formatting your printable answer sheet',
          'Preparing bubble markers',
          'Almost done'
        ],
        subtitle: 'Building your personalised OMR answer sheet. This may take a few moments.'
      });
      try {
        var s = await api('POST', '/api/v2/sheets', { scope: scope || 'matches', scheme_id: schemeId || null });
        ov.close();
        // Pages are rendered by the server with corner markers + an encoded sheet code, so that the
        // scanner can measure every bubble exactly. Print them as images, never re-layout in HTML.
        var html = '';
        // The OMR page marker currently encodes four page bits (0–15). Keep
        // the printable preview within that safe range; the JSON export above
        // remains the complete, untruncated questionnaire for auditing.
        var renderPages = Math.min(s.pages || 1, 16);
        if ((s.pages || 1) <= 16) {
          for (var p = 1; p <= renderPages; p++) {
            html += '<img src="/api/v2/sheets/' + encodeURIComponent(s.code) + '/page/' + p + '.png" alt="Answer sheet page ' + p +
              '" style="display:block;width:100%;max-width:820px;margin:0 auto 16px;border:1px solid #e2e8f0;' + (p < renderPages ? 'page-break-after:always;' : '') + '">';
          }
        } else {
          html += '<div class="no-print" style="margin:24px auto;padding:18px;max-width:720px;border:1px solid #f59e0b;border-radius:12px;color:#92400e;background:#fffbeb;text-align:center">' +
            'This questionnaire has more than 16 pages, so its OMR image preview is disabled. Use <b>Export Questions as JSON</b> to inspect the complete question list.</div>';
        }
        html += '<p class="no-print" style="font-size:12px;color:#64748b;text-align:center">Sheet ' + esc(s.code) + ' · ' + plural(s.items.length, 'question') +
          ' on ' + plural(s.pages || 1, 'page') + (s.pages > renderPages ? ' · preview limited to 16 pages; use Export Questions as JSON for the complete list' : '') +
          '. Print, fill with a dark pen, then use “Upload sheet” to send a photo of each page.</p>';
        var host = $('omr-sheet-content'), modal = $('omr-modal');
        if (host && modal) {
          host.innerHTML = html;
          modal.style.display = 'flex'; document.body.style.overflow = 'hidden';
        } else {
          var w = window.open('', '_blank'); w.document.write('<html><head><title>' + s.code + '</title></head><body>' + html + '</body></html>'); w.document.close(); w.print();
        }
        toast('Answer sheet ' + s.code + ' is ready to print', 'success');
      } catch (e) { ov.close(); toast((e.data && e.data.message) || ('Could not create the sheet: ' + e.message), 'error'); }
    },
    upload: function () {
      var inp = document.createElement('input'); inp.type = 'file'; inp.accept = 'image/*';
      inp.onchange = async function () {
        var file = inp.files && inp.files[0]; if (!file) return;
        var ov = overlay('<div style="text-align:center;padding:30px 10px"><div class="ym-spin"></div><div style="font-weight:800;font-size:16px;color:#0f172a;margin-bottom:6px">Reading your answer sheet…</div>' +
          '<div style="font-size:13px;color:#64748b">We read every answer twice and only save the ones that are clear.</div></div>', { noClose: true });
        try {
          var fd = new FormData(); fd.append('file', file);
          var res = await fetch('/api/v2/sheets/scan', { method: 'POST', credentials: 'include', body: fd });
          var d = await res.json();
          ov.close();
          if (!res.ok) { toast(d.message || 'Could not read the sheet', 'error'); return; }
          if (d.matches) Matches.render(d.matches);
          Sheet.result(d);
        } catch (e) { ov.close(); toast('Upload failed: ' + e.message, 'error'); }
      };
      inp.click();
    },
    result: function (d) {
      var li = function (arr, fn) { return arr.length ? '<ul style="font-size:13px;color:#334155;padding-left:18px;margin:4px 0 0">' + arr.map(fn).join('') + '</ul>' : ''; };
      var html = '<div class="ym-modal-head"><div><h3>Sheet ' + esc(d.sheet_code) + ' · page ' + d.page + ' of ' + d.pages + ' scanned</h3><small>' + d.saved.length + ' of ' + d.total_questions + ' answers on this page saved to your profile</small></div><button class="ym-x">✕</button></div><div class="ym-modal-body">' +
        (d.saved.length ? '<div class="ym-sec">Saved</div>' + li(d.saved, function (s) { return '<li>Q' + s.no + ': ' + esc(s.question) + ' → <b>' + esc(s.display) + '</b></li>'; }) : '') +
        (d.needs_confirmation.length ? '<div class="ym-sec" style="color:#92400e">Please confirm (not saved)</div>' + li(d.needs_confirmation, function (s) { return '<li>Q' + s.no + ': ' + esc(s.question) + ' <span style="color:#92400e">— ' + esc(s.reason) + '</span></li>'; }) : '') +
        (d.unanswered.length ? '<div class="ym-sec">Left blank</div><div style="font-size:13px;color:#64748b">' + d.unanswered.map(function (s) { return 'Q' + s.no; }).join(', ') + '</div>' : '') +
        '</div><div class="ym-modal-foot" id="ym-s-foot"></div>';
      var ov = overlay(html); ov.querySelector('.ym-x').onclick = function () { ov.close(); };
      var foot = ov.querySelector('#ym-s-foot');
      if (d.needs_confirmation.length) {
        var b = document.createElement('button'); b.className = 'ym-btn primary'; b.textContent = 'Confirm ' + plural(d.needs_confirmation.length, 'answer') + ' now';
        b.onclick = async function () {
          ov.close();
          var m = await Matches.refresh(true);
          var want = {}; d.needs_confirmation.forEach(function (x) { want[x.attribute] = true; });
          var qs = (m && m.questionnaire && m.questionnaire.questions || []).filter(function (q) { return want[q.attribute]; });
          if (qs.length) Q.open({ questionnaire: { questions: qs }, summary: m.summary }); else toast('Those questions are no longer needed', 'success');
        };
        foot.appendChild(b);
      }
      var c = document.createElement('button'); c.className = 'ym-btn ghost'; c.textContent = 'Done'; c.onclick = function () { ov.close(); }; foot.appendChild(c);
    }
  };

  // Offer print / upload inside the questionnaire footer
  var _origShow = Q.show;
  Q.show = function (delta) {
    _origShow(delta);
    var foot = $('ym-q-foot'); if (!foot || Q.mode !== 'matches' || !Q.queue.length) return;
    var p = document.createElement('button'); p.className = 'ym-btn ghost'; p.textContent = 'Print as sheet'; p.title = 'Answer on paper and upload a photo later';
    p.onclick = function () { Sheet.print('matches'); };
    var j = document.createElement('button'); j.className = 'ym-btn ghost'; j.textContent = 'Export JSON'; j.title = 'Download the questions for review';
    j.onclick = function () { Sheet.printJson('matches'); };
    var u = document.createElement('button'); u.className = 'ym-btn ghost'; u.textContent = 'Upload filled sheet';
    u.onclick = function () { if (Q.ov) Q.ov.close(); Sheet.upload(); };
    var lf = foot.querySelector('.ym-q-foot-left') || foot;
    lf.appendChild(p); lf.appendChild(j); lf.appendChild(u);
  };

  // ================================================================== wiring
  window.YM = { __loaded: true, api: api, profile: Profile, matches: Matches, q: Q, details: Details, audit: Audit, sheet: Sheet };

  // Dashboard-only wiring (other pages, e.g. All Schemes, keep their own scheme-info modal and
  // only use YM.details for the eligibility check).
  var ON_DASHBOARD = !!document.getElementById('eligibleGrid') || /dashboard/.test(location.pathname);

  function wireDashboard() {
    window.openOMRQuestionnaire = function () { return Sheet.print('matches'); };
    window.showSchemeDetails = function (id) { return Details.open(id); };
    window.startStrictAudit = Audit.start;
    window.handleAuditMessage = function (msg) { return Audit.handle(msg); };
    window.runPhase2 = function () { return Matches.run(); };
    window.runPhase3 = function () { return Q.open(); };
    window.switchEligTab = function (t) { Matches.setTab({ guaranteed: 'eligible', might: 'possible' }[t] || t); };
  }

  function boot() {
    if (!$('eligibleGrid')) return;
    Matches.boot();
  }
  if (ON_DASHBOARD) {
    wireDashboard();
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { setTimeout(boot, 0); });
    else setTimeout(boot, 0);
    // the legacy dashboard closure re-assigns some globals on DOMContentLoaded; take them back
    window.addEventListener('load', function () { wireDashboard(); Matches.ensureTabs(); });
  }
})();
