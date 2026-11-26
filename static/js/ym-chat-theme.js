(function () {
  if (!document.getElementById('ym-chat-dark-theme')) {
    var s = document.createElement('style');
    s.id = 'ym-chat-dark-theme';
    s.textContent = [
      '@keyframes ym-text-shimmer{0%{background-position:100% 50%}100%{background-position:0% 50%}}',
      '@keyframes ym-char-in{from{opacity:0;transform:translateY(100%)}to{opacity:1;transform:translateY(0%)}}',
      '.ym-rt-wrap{display:inline-flex;align-items:center;gap:10px;font-weight:500;color:#a1a1aa}',
      '.ym-rt-loader{display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;font-weight:700;color:#f4f4f5;flex-shrink:0}',
      '.ym-rt-shimmer{background-image:linear-gradient(90deg,#71717a 0%,#71717a 35%,#ffffff 50%,#71717a 65%,#71717a 100%);background-size:250% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:ym-text-shimmer 2.2s linear infinite}',
      '.ym-rt-char{display:inline-block;white-space:pre;animation:ym-char-in .36s cubic-bezier(.21,.47,.32,.98) both}',
      '#chatbox.chatbox{background:rgba(17,17,17,.92)!important;backdrop-filter:blur(28px)!important;-webkit-backdrop-filter:blur(28px)!important;border:1px solid rgba(255,255,255,.16)!important;border-radius:20px!important;box-shadow:0 24px 64px rgba(0,0,0,.65)!important}',
      '#chatbox .chat-header{background:#1C1C1E!important;border-bottom:1px solid rgba(255,255,255,.10)!important;color:#fff!important}',
      '#chatbox .chat-messages{background:transparent!important;scrollbar-width:none!important;-ms-overflow-style:none!important}',
      '#chatbox .chat-messages::-webkit-scrollbar{display:none!important}',
      '#chatbox .message.bot{background:#1C1C1E!important;color:#fff!important;border:1px solid rgba(255,255,255,.10)!important;border-radius:14px 14px 14px 4px!important}',
      '#chatbox .message.user{background:#ffffff!important;color:#000000!important;border-radius:14px 14px 4px 14px!important;font-weight:500!important}',
      '#chatbox .chat-input-area{background:#1C1C1E!important;border-top:1px solid rgba(255,255,255,.10)!important;padding:12px!important}',
      '#chatbox .chat-input-area .input-group{background:#111111!important;border:1px solid rgba(255,255,255,.10)!important;border-radius:12px!important;padding:4px 6px!important}',
      '#chatbox #chat-input{background:transparent!important;color:#fff!important;border:none!important;box-shadow:none!important}',
      '#chatbox #chat-input::placeholder{color:#A1A1A6!important}',
      '#chatbox .chat-input-area button{background:#ffffff!important;color:#000000!important;border-radius:8px!important}',
      '#chatbox .chat-input-area button svg{stroke:#000000!important}',
      '.chatbot-bubble{background:#171718!important;border:1px solid #2d2e31!important;box-shadow:0 18px 42px rgba(0,0,0,.55)!important}',
      '.chatbot-bubble::after{border-top-color:#171718!important}',
      '.chatbot-bubble h6{color:#f2f2f3!important}',
      '.chatbot-bubble p{color:#a2a4a9!important}',
      '.print-report-btn,.chat-toggle-btn{background:#1e1f21!important;border:1px solid #38393d!important;color:#f2f2f3!important;box-shadow:0 10px 28px rgba(0,0,0,.5)!important}',
      '.print-report-btn:hover,.chat-toggle-btn:hover{background:#2b2c2f!important;border-color:#4c4d52!important;box-shadow:0 14px 34px rgba(0,0,0,.65)!important}'
    ].join('');
    document.head.appendChild(s);
  }

  if (!window.YMReasoning) {
    window.YMReasoning = {
      create: function (opts) {
        opts = opts || {};
        var phrases = (opts.phrases && opts.phrases.length) ? opts.phrases : [
          'Reading your profile context',
          'Searching eligible welfare schemes',
          'Checking scheme guidelines',
          'Forming your answer'
        ];
        var interval = Math.max(600, opts.interval || 1700);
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
      }
    };
  }
})();
