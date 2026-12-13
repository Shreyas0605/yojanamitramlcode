(function () {
  'use strict';
  var LANGS = ['en','hi','kn','te','ta','ml','bn','mr','gu','pa'];
  var initialized = false;
  var loading = false;
  var active = 'en';
  var retryTimer = 0;
  function readSaved() {
    try { var value = localStorage.getItem('ym_lang') || 'en'; return LANGS.indexOf(value) >= 0 ? value : 'en'; }
    catch (error) { return 'en'; }
  }
  function save(value) { try { localStorage.setItem('ym_lang', value); } catch (error) {} }
  function setCookie(value, expires) {
    var cookie = 'googtrans=' + value + '; path=/; SameSite=Lax' + (expires ? '; expires=' + expires : '');
    document.cookie = cookie;
    if (location.hostname && location.hostname.indexOf('.') >= 0) document.cookie = cookie + '; domain=.' + location.hostname;
  }
  function clearCookie() {
    var expired = 'Thu, 01 Jan 1970 00:00:00 GMT';
    document.cookie = 'googtrans=; expires=' + expired + '; path=/; SameSite=Lax';
    if (location.hostname && location.hostname.indexOf('.') >= 0) document.cookie = 'googtrans=; expires=' + expired + '; path=/; domain=.' + location.hostname + '; SameSite=Lax';
  }
  function combo() { return document.querySelector('select.goog-te-combo'); }
  function dispatchSelect(value) {
    var select = combo();
    if (!select) return false;
    select.value = value === 'en' ? '' : value;
    select.dispatchEvent(new Event('change', { bubbles: true }));
    return true;
  }
  function applyWhenReady(value, attempts) {
    if (dispatchSelect(value)) return;
    if (attempts <= 0) return;
    window.clearTimeout(retryTimer);
    retryTimer = window.setTimeout(function () { applyWhenReady(value, attempts - 1); }, 200);
  }
  function initWidget() {
    if (initialized || !window.google || !google.translate || !document.getElementById('google_translate_element')) return;
    initialized = true;
    new google.translate.TranslateElement({
      pageLanguage: 'en',
      includedLanguages: LANGS.join(','),
      layout: google.translate.TranslateElement.InlineLayout.SIMPLE,
      autoDisplay: false
    }, 'google_translate_element');
    if (active !== 'en') applyWhenReady(active, 60);
  }
  function loadWidget() {
    var host = document.getElementById('google_translate_element');
    if (!host) {
      host = document.createElement('div');
      host.id = 'google_translate_element';
      host.setAttribute('aria-hidden', 'true');
      host.style.cssText = 'position:fixed;left:-10000px;top:0;width:1px;height:1px;overflow:hidden;opacity:0;pointer-events:none;';
      document.body.appendChild(host);
    }
    window.googleTranslateElementInit = initWidget;
    if (window.google && google.translate) { initWidget(); return; }
    if (loading || document.querySelector('script[data-ym-google-translate]')) return;
    loading = true;
    var script = document.createElement('script');
    script.src = 'https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit';
    script.async = true;
    script.dataset.ymGoogleTranslate = 'true';
    script.onerror = function () { loading = false; };
    document.head.appendChild(script);
  }
  function syncControls(value) {
    document.querySelectorAll('.lang-opt[data-code], .lang-opt[data-c]').forEach(function (button) { button.classList.toggle('sel', (button.dataset.code || button.dataset.c) === value); });
    document.querySelectorAll('.tp-lang').forEach(function (button) { var match = (button.getAttribute('onclick') || '').match(/setLang\(['\"]([a-z]+)['\"]/); if (match) button.classList.toggle('active', match[1] === value); });
    document.querySelectorAll('.ym-pill-language-menu [data-lang]').forEach(function (button) { button.setAttribute('aria-pressed', String(button.dataset.lang === value)); });
  }
  function setLanguage(value) {
    value = LANGS.indexOf(value) >= 0 ? value : 'en';
    active = value;
    save(value);
    syncControls(value);
    if (value === 'en') {
      clearCookie();
      if (!dispatchSelect('en')) document.documentElement.classList.remove('translated-ltr','translated-rtl');
      return;
    }
    var expiry = new Date(Date.now() + 365 * 86400000).toUTCString();
    setCookie('/en/' + value, expiry);
    loadWidget();
    applyWhenReady(value, 60);
  }
  function refresh() {
    if (active !== 'en') dispatchSelect(active);
  }
  function watchDynamic(selector) {
    var targets = document.querySelectorAll(selector);
    if (!targets.length || !window.MutationObserver) return;
    var timer = 0, lastRefresh = 0;
    var observer = new MutationObserver(function (records) {
      if (active === 'en' || Date.now() - lastRefresh < 1200) return;
      if (!records.some(function (record) {
        var node = record.target.nodeType === 1 ? record.target : record.target.parentElement;
        return node && !node.closest('.goog-te-gadget, .goog-te-menu-frame, .skiptranslate, #google_translate_element');
      })) return;
      window.clearTimeout(timer);
      timer = window.setTimeout(function () { lastRefresh = Date.now(); refresh(); }, 450);
    });
    targets.forEach(function (target) { observer.observe(target, { subtree: true, childList: true, characterData: true }); });
  }
  window.YMTranslate = { set: setLanguage, init: initWidget, refresh: refresh, watchDynamic: watchDynamic, get: function () { return active; } };
  active = readSaved();
  syncControls(active);
  function watchLandingText() { if (document.querySelector('#m .ex')) { watchDynamic('#m .ex'); watchDynamic('#ct-txt'); } }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watchLandingText, { once: true });
  else watchLandingText();
  window.addEventListener('load', function () { if (active !== 'en') { setCookie('/en/' + active, new Date(Date.now() + 365 * 86400000).toUTCString()); loadWidget(); } }, { once: true });
})();
