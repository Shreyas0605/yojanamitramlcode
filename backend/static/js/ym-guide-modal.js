(function () {
  'use strict';

  var GUIDE_URL = '/yojanamitra_guide%20(1).html';
  var overlay = null;
  var previousBodyOverflow = '';

  function closeGuide() {
    if (!overlay) return;
    overlay.remove();
    overlay = null;
    document.body.style.overflow = previousBodyOverflow;
  }

  function openGuide() {
    if (overlay) return;

    previousBodyOverflow = document.body.style.overflow;
    overlay = document.createElement('div');
    overlay.className = 'ym-guide-overlay';
    overlay.innerHTML =
      '<section class="ym-guide-dialog" role="dialog" aria-modal="true" aria-labelledby="ym-guide-title">' +
        '<header class="ym-guide-toolbar">' +
          '<span id="ym-guide-title">YojanaMitra Guide</span>' +
          '<button class="ym-guide-close" type="button" aria-label="Close guide" title="Close guide">×</button>' +
        '</header>' +
        '<iframe class="ym-guide-frame" title="Interactive YojanaMitra user guide" src="' + GUIDE_URL + '"></iframe>' +
      '</section>';

    overlay.addEventListener('click', function (event) {
      if (event.target === overlay || event.target.closest('.ym-guide-close')) closeGuide();
    });
    document.body.appendChild(overlay);
    document.body.style.overflow = 'hidden';
    overlay.querySelector('.ym-guide-close').focus();
  }

  document.addEventListener('click', function (event) {
    if (event.target.closest('[data-guide-open]')) {
      event.preventDefault();
      openGuide();
    }
  });
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') closeGuide();
  });
})();
