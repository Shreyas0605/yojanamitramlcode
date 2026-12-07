/* Hydrate index.html preview widgets with the logged-in user's real data without altering UI styles */
(function () {
  function esc(s) {
    var clean = window.YMDecodePlain ? window.YMDecodePlain(s) : String(s == null ? '' : s);
    return String(clean)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  async function hydrate() {
    try {
      var res = await fetch('/api/v2/matches', { credentials: 'include' });
      if (!res.ok) return;
      var d = await res.json();
      if (!d || !d.summary) return;

      var s = d.summary;
      var eligible = d.eligible || [];
      var possible = d.possible || [];
      var total = s.total || (eligible.length + possible.length + (s.ineligible || 0)) || 1;
      var decided = (s.eligible || 0) + (s.ineligible || 0);
      var exploredPct = Math.min(100, Math.round((decided / total) * 100));
      var eligScore = (s.eligible || 0) + (s.possible || 0) > 0
        ? Math.round(((s.eligible || 0) / ((s.eligible || 0) + (s.possible || 0))) * 100)
        : 0;
      var profileFacts = s.profile_facts || 0;
      var profilePct = Math.min(100, Math.round((profileFacts / 18) * 100));
      var grade = profilePct >= 80 ? 'Excellent' : profilePct >= 55 ? 'Good' : profilePct >= 30 ? 'Building' : 'Starter';

      var mock = document.querySelector('.dashboard-mock.bg2');
      if (mock) {
        var cards = mock.querySelectorAll('.top-row2 .sc2');
        if (cards[0]) {
          cards[0].querySelector('.sc2-val').textContent = String(s.eligible || 0);
          cards[0].querySelector('.sc2-fill').style.width = exploredPct + '%';
          cards[0].querySelector('.sc2-sub').textContent = exploredPct + '% explored';
        }
        if (cards[1]) {
          cards[1].querySelector('.sc2-val').textContent = eligScore + '%';
          cards[1].querySelector('.sc2-fill').style.width = eligScore + '%';
          cards[1].querySelector('.sc2-sub').textContent = (s.possible || 0) + ' pending review';
        }
        if (cards[2]) {
          cards[2].querySelector('.sc2-val').textContent = String(s.eligible || 0);
          cards[2].querySelector('.sc2-fill').style.width = profilePct + '%';
          cards[2].querySelector('.sc2-sub').textContent = profileFacts + ' profile facts saved';
        }

        var ring = mock.querySelector('.sr2-ring');
        if (ring) {
          ring.setAttribute('data-value', String(profilePct));
          ring.setAttribute('data-tooltip', 'Profile Score · ' + profilePct + '%');
          ring.setAttribute('data-tooltip-desc', 'Profile ' + profilePct + '% complete — ' + grade + ' match readiness.');
          if (window.YMGauge && typeof window.YMGauge.render === 'function') {
            window.YMGauge.render(ring, {
              value: profilePct,
              size: 68,
              primary: 'success'
            });
          }
        }
        var grEl = mock.querySelector('.sr2-grade');
        if (grEl) grEl.textContent = grade;
        var subEl = mock.querySelector('.sr2-sub');
        if (subEl) subEl.textContent = 'Profile ' + profilePct + '% complete';

        var bRows = mock.querySelector('.benefit-rows');
        if (bRows && eligible.length) {
          bRows.innerHTML = eligible.slice(0, 4).map(function (r) {
            return '<div class="br-row"><div><div class="br-name">' + esc(r.name) + '</div>' +
              '<div class="br-cat">' + esc(r.category || 'Welfare') + '</div></div>' +
              '<div class="br-right"><div class="br-amt">Eligible</div>' +
              '<div class="br-freq">confirmed</div></div></div>';
          }).join('');
        }

        var dList = mock.querySelector('.disc-list');
        if (dList) {
          var pool = possible.length ? possible : eligible;
          if (pool.length) {
            dList.innerHTML = pool.slice(0, 5).map(function (r) {
              return '<div class="disc-row"><span class="disc-name">' + esc(r.name) + '</span>' +
                '<span class="disc-tag">' + (r.status === 'eligible' ? 'Eligible' : 'Review') + '</span></div>';
            }).join('');
          }
        }
      }

      var eligSec = document.getElementById('eligibility');
      if (eligSec) {
        var wm = eligSec.querySelector('.cin-wm');
        if (wm) wm.textContent = String(profilePct);
        var big = eligSec.querySelector('.cin-score-big');
        if (big) big.textContent = String(profilePct);
        var badge = eligSec.querySelector('.cin-badge-green');
        if (badge && eligible[0]) {
          badge.innerHTML = '<span class="cin-green-dot"></span> ' + esc(eligible[0].name) + ' — Apply Now';
        }
        var pctSpan = eligSec.querySelector('.cin-prog-lbl-row span:last-child');
        if (pctSpan) pctSpan.textContent = profilePct + '%';
        var fill = eligSec.querySelector('.cin-prog-fill');
        if (fill) fill.style.width = profilePct + '%';
      }

      try {
        var vRes = await fetch('/api/vault', { credentials: 'include' });
        if (vRes.ok) {
          var vData = await vRes.json();
          var docs = Array.isArray(vData) ? vData : (vData.documents || []);
          var alertRow = eligSec && eligSec.querySelector('.cin-alert-row');
          if (alertRow) {
            alertRow.innerHTML = docs.length
              ? docs.length + ' document' + (docs.length === 1 ? '' : 's') + ' in vault —&nbsp;<a href="/vault.html">View Vault →</a>'
              : 'No documents uploaded —&nbsp;<a href="/vault.html">Fix now →</a>';
          }
        }
      } catch (ve) { /* ignore vault fetch errors */ }

      try {
        var pRes = await fetch('/api/profile', { credentials: 'include' });
        if (pRes.ok) {
          var pData = await pRes.json();
          var prof = pData.profile || {};
          var userObj = pData.user || {};
          var fullName = prof.name || userObj.name || '';
          var aadhaar = prof.aadhaar || prof.aadhaarNumber || '';
          var aadhaarVal = aadhaar ? ('XXXX XXXX ' + String(aadhaar).slice(-4)) : (prof.mobile || userObj.mobile || 'Not set');
          var aadhaarLbl = aadhaar ? 'Aadhaar Number' : 'Mobile';
          var incomeRaw = prof.income != null && prof.income !== '' ? Number(prof.income) : null;
          var incomeVal = incomeRaw != null && !isNaN(incomeRaw) ? ('₹' + incomeRaw.toLocaleString('en-IN')) : 'Not set';
          var locParts = [prof.district, prof.state].filter(Boolean);
          var addrVal = prof.address || (locParts.length ? locParts.join(', ') : 'Not set');

          var portalSec = document.getElementById('portal-assistant-section');
          if (portalSec) {
            var rows = [
              { lbl: 'Full Name', val: fullName || 'Not set', copy: fullName || '' },
              { lbl: aadhaarLbl, val: aadhaarVal, copy: aadhaar ? String(aadhaar) : (aadhaarVal === 'Not set' ? '' : aadhaarVal) },
              { lbl: 'Annual Income', val: incomeVal, copy: incomeRaw != null && !isNaN(incomeRaw) ? String(incomeRaw) : '' },
              { lbl: 'Location', val: addrVal, copy: addrVal === 'Not set' ? '' : addrVal }
            ];
            var readyCount = rows.filter(function (r) { return r.val !== 'Not set'; }).length;
            var numEl = portalSec.querySelector('.cin-portal-num');
            if (numEl) numEl.textContent = readyCount + ' field' + (readyCount === 1 ? '' : 's');
            var fieldsBox = portalSec.querySelector('.cin-fields');
            if (fieldsBox) {
              var copyIcon = '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';
              fieldsBox.innerHTML = rows.map(function (r) {
                return '<div class="cin-field-row">' +
                  '<span class="cin-field-lbl">' + esc(r.lbl) + '</span>' +
                  '<span class="cin-field-val">' + esc(r.val) + '</span>' +
                  '<button class="cin-copy" data-copy="' + esc(r.copy) + '">' + copyIcon + ' Copy</button>' +
                  '</div>';
              }).join('');
              fieldsBox.querySelectorAll('.cin-copy').forEach(function (btn) {
                btn.onclick = function () {
                  if (typeof window.cinCopy === 'function') window.cinCopy(btn, btn.getAttribute('data-copy') || '');
                };
              });
            }
          }
        }
      } catch (pe) { /* ignore profile fetch errors */ }
    } catch (e) { /* keep preview on error */ }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', hydrate);
  } else {
    hydrate();
  }
})();
