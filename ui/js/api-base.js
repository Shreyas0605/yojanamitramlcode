/*
 * YojanaMitra frontend → ym_api base URL.
 *
 * The pages call the backend with root-relative URLs (fetch('/api/...'), <img src="/api/...">).
 * When the UI is served from its own static host, this script points those at the API origin.
 *
 * Resolution order:
 *   1. `?api=https://api.example.com` query param (also persisted to localStorage)
 *   2. localStorage key `ym_api_base` (set by scripts/set-api-base.js or the param above)
 *   3. window.YM_API (set in an inline <script> before this file loads)
 *   4. <meta name="ym-api-base" content="...">
 *   5. default: http://localhost:5000 when the UI itself is served from localhost, else same origin
 *
 * Configure once per deployment with `YM_API_BASE_URL=... scripts/build-config.sh`,
 * which rewrites the window.YM_API line below.
 */
(function () {
  'use strict';

  var DEFAULT_API_BASE = 'http://localhost:5000';

  function fromLocation() {
    try {
      var p = new URLSearchParams(window.location.search).get('api');
      if (p) {
        var u = new URL(p, window.location.href).href.replace(/\/+$/, '');
        try { window.localStorage.setItem('ym_api_base', u); } catch (e) {}
        return u;
      }
    } catch (e) {}
    try {
      var stored = window.localStorage.getItem('ym_api_base');
      if (!stored) return '';
      return new URL(stored, window.location.href).href.replace(/\/+$/, '');
    } catch (e) {
      return '';
    }
  }

  var explicit = fromLocation();
  var configured = explicit;
  if (!configured && window.YM_API) {
    configured = String(window.YM_API).replace(/\/+$/, '');
  }
  if (!configured) {
    var meta = document.querySelector('meta[name="ym-api-base"]');
    if (meta && meta.content) configured = meta.content.replace(/\/+$/, '');
  }
  if (!configured) {
    var host = window.location.hostname;
    configured = (host === 'localhost' || host === '127.0.0.1') ? DEFAULT_API_BASE : window.location.origin;
  }

  var API_BASE = configured;
  window.YM_API_BASE = API_BASE;

  // Nothing configured (served from a plain static host at the API's own origin, e.g. Render)?
  // Ask this same origin for its public API URL. Runs on DOMContentLoaded, ahead of the pages'
  // deferred init code in the normal case; if a page loads data sooner than the answer arrives,
  // configure the base explicitly (?api=, localStorage, window.YM_API or meta tag).
  if (!explicit && !configured) {
    document.addEventListener('DOMContentLoaded', function () {
      var probe = window.YM_API_BASE + '/api/config';
      try {
        var xhr = new XMLHttpRequest();
        xhr.open('GET', probe, true);
        xhr.withCredentials = true;
        xhr.onreadystatechange = function () {
          if (xhr.readyState !== 4) return;
          var cfg = null;
          try { cfg = JSON.parse(xhr.responseText); } catch (e) { return; }
          if (!cfg || !cfg.api_base) return;
          var api = String(cfg.api_base).replace(/\/+$/, '');
          if (api === window.location.origin.replace(/\/+$/, '')) return;
          try { window.localStorage.setItem('ym_api_base', api); } catch (e) {}
          // Only rewrite URLs the previous cascade can't already produce; with the key stored,
          // this won't loop.
          var sep = window.location.search ? '&' : '?';
          window.location.replace(window.location.pathname + window.location.search + sep +
            'api=' + encodeURIComponent(api) + window.location.hash);
        };
        xhr.send();
      } catch (e) {}
    });
  }

  function apiUrl(url) {
    url = String(url == null ? '' : url);
    if (url.charAt(0) !== '/') url = '/' + url;
    if (API_BASE === window.location.origin) return url;
    return API_BASE + url;
  }
  window.ymApiUrl = apiUrl;

  // fetch() bound to the API origin with same-origin-equivalent semantics.
  window.apiFetch = function (input, init) {
    var url = typeof input === 'string' ? input : (input && input.url);
    var target = (typeof url === 'string') ? apiUrl(url) : input;
    return window.fetch(target, init);
  };

  // When the API says the visitor needs the development-access code, send them to the
  // interstitial on the UI origin (never /api/dev-access/verify itself — that's the form).
  function currentPage() {
    var p = window.location.pathname.split('/').pop() || '';
    return p + window.location.search + window.location.hash;
  }
  window.ymHandleApiAuth = function (res) {
    if (!res || res.status !== 403) return false;
    var page = currentPage();
    if (page.indexOf('dev_access.html') === 0) return false;
    var cloned;
    try { cloned = res.clone(); } catch (e) { cloned = res; }
    return Promise.resolve(cloned.json()).then(function (data) {
      if (data && data.error === 'dev_access_required') {
        window.location.replace('dev_access.html?next=' + encodeURIComponent(page));
        return true;
      }
      return false;
    }).catch(function () { return false; });
  };

  function wrapFetch(nativeFetch) {
    return function (input, init) {
      var url = typeof input === 'string' ? input : (input && input.url) || '';
      var out = nativeFetch.call(window, input, init);
      if (String(url).indexOf('/api/dev-access/') !== -1) return out;
      return out.then(function (res) {
        window.ymHandleApiAuth(res);
        return res;
      });
    };
  }

  if (API_BASE === window.location.origin) return;

  function rewriteRequest(request) {
    try {
      var u = new URL(typeof request === 'string' ? request : request.url, window.location.href);
      if (u.origin !== window.location.origin) return request;
      if (u.pathname !== '/api' && u.pathname.indexOf('/api/') !== 0) return request;
      var next = apiUrl(u.pathname + u.search + u.hash);
      return typeof request === 'string' ? next : new Request(next, request);
    } catch (e) {
      return request;
    }
  }

  // Root-relative API URLs in existing inline scripts resolve against the API origin.
  var nativeFetch = window.fetch;
  var redirectingFetch = wrapFetch(nativeFetch);
  window.fetch = function (input, init) {
    return redirectingFetch(rewriteRequest(input), init);
  };

  // <img>, <iframe>, <video>, <a download>, etc. that point at /api/...
  var nativeSetAttribute = Element.prototype.setAttribute;
  Element.prototype.setAttribute = function (name, value) {
    if ((name === 'src' || name === 'href') && typeof value === 'string' &&
        (value.indexOf('/api/') === 0 || value === '/api')) {
      value = apiUrl(value);
    }
    return nativeSetAttribute.call(this, name, value);
  };

  function rewriteProperty(proto, prop) {
    var desc = Object.getOwnPropertyDescriptor(proto, prop);
    if (!desc || !desc.set) return;
    Object.defineProperty(proto, prop, {
      configurable: true,
      enumerable: desc.enumerable,
      get: desc.get,
      set: function (value) {
        if (typeof value === 'string' && (value.indexOf('/api/') === 0 || value === '/api')) {
          value = apiUrl(value);
        }
        return desc.set.call(this, value);
      }
    });
  }
  [HTMLImageElement, HTMLIFrameElement, HTMLScriptElement, HTMLSourceElement, HTMLVideoElement, HTMLAudioElement]
    .forEach(function (proto) { rewriteProperty(proto.prototype, 'src'); });
  [HTMLAnchorElement, HTMLLinkElement, HTMLAreaElement].forEach(function (proto) {
    rewriteProperty(proto.prototype, 'href');
  });

  // After the UI is split out, the API must not send a visitor here: a /api page load
  // is the dev-access gate answering instead of the static host.
  window.addEventListener('DOMContentLoaded', function () {
    if (location.pathname !== '/api' && location.pathname.indexOf('/api/') !== 0) return;
    var qs = location.search ? '?' + location.search.slice(1) : '';
    location.replace(apiUrl('/api/dev-access/verify' + qs));
  });
})();
