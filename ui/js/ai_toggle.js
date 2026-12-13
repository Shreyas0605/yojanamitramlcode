/**
 * YojanaMitra AI Engine Toggle v4
 * Shows immediately on all pages. Hot-swaps between Gemini and NVIDIA Mistral.
 */
(function () {
    // ── STYLES ────────────────────────────────────────────────────────────────
    var css = `
        #ym-ai-toggle {
            position: fixed;
            bottom: 90px;
            right: 20px;
            z-index: 2147483647;
            font-family: 'Inter', 'Outfit', system-ui, sans-serif;
        }
        #ym-ai-toggle.ym-in-chat {
            position: static;
            margin-left: auto;
            margin-right: 10px;
            z-index: auto;
        }
        #ym-ai-pill {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 6px 8px 6px 12px;
            border-radius: 100px;
            background: #232427;
            border: 1px solid #38393d;
            box-shadow: 0 4px 14px rgba(0,0,0,0.35);
            cursor: pointer;
            user-select: none;
            transition: transform 0.2s, box-shadow 0.2s, border-color 0.2s, background 0.2s;
        }
        #ym-ai-toggle.ym-in-chat #ym-ai-pill {
            padding: 4px 7px 4px 10px;
            gap: 6px;
            box-shadow: none;
        }
        #ym-ai-pill:hover {
            transform: translateY(-1px);
            background: #2b2c2f;
            border-color: #4c4d52;
        }
        #ym-ai-pill:active { transform: scale(0.97); }
        .ym-ai-label {
            font-size: 9.5px;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: #a2a4a9;
        }
        .ym-ai-name {
            font-size: 11.5px;
            font-weight: 600;
            color: #f2f2f3;
        }
        .ym-ai-track {
            width: 34px;
            height: 18px;
            border-radius: 100px;
            background: #3a3b3f;
            position: relative;
            transition: background 0.3s;
            flex-shrink: 0;
        }
        .ym-ai-thumb {
            position: absolute;
            top: 3px;
            left: 3px;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: #f2f2f3;
            transition: left 0.3s cubic-bezier(0.4,0,0.2,1);
            box-shadow: 0 1px 4px rgba(0,0,0,0.35);
        }
        /* NVIDIA / Mistral active state — Grey */
        #ym-ai-pill.is-nvidia .ym-ai-track { background: #6b6d74; }
        #ym-ai-pill.is-nvidia .ym-ai-thumb { left: 19px; }
        #ym-ai-pill.is-nvidia .ym-ai-name  { color: #f2f2f3; }
        #ym-ai-pill.is-nvidia              { border-color: #4c4d52; }
        /* Loading spinner */
        .ym-ai-spin {
            width: 12px; height: 12px;
            border: 2px solid rgba(255,255,255,0.2);
            border-top-color: #a2a4a9;
            border-radius: 50%;
            animation: ym-spin 0.7s linear infinite;
            flex-shrink: 0;
        }
        @keyframes ym-spin { to { transform: rotate(360deg); } }
        /* Toast */
        #ym-ai-toast {
            position: fixed;
            top: max(18px, env(safe-area-inset-top));
            left: 50%;
            right: auto;
            bottom: auto;
            z-index: 2147483647;
            background: rgba(28, 28, 30, 0.94);
            color: #f5f5f7;
            font-family: 'Inter', system-ui, sans-serif;
            font-size: 13px;
            font-weight: 600;
            padding: 10px 18px;
            border-radius: 10px;
            border: 1px solid rgba(255,255,255,0.14);
            box-shadow: 0 12px 36px rgba(0,0,0,0.35);
            opacity: 0;
            transform: translate(-50%, -12px);
            transition: opacity 0.3s, transform 0.3s;
            max-width: min(520px, calc(100vw - 32px));
            text-align: center;
            -webkit-backdrop-filter: blur(24px);
            backdrop-filter: blur(24px);
            pointer-events: none;
        }
        #ym-ai-toast.show { opacity: 1; transform: translate(-50%, 0); }
    `;

    // ── DOM CREATION ──────────────────────────────────────────────────────────
    var styleEl = document.createElement('style');
    styleEl.textContent = css;
    document.head.appendChild(styleEl);

    var root = document.createElement('div');
    root.id = 'ym-ai-toggle';
    root.innerHTML =
        '<div id="ym-ai-pill" title="Toggle AI Engine">' +
            '<span class="ym-ai-label">Engine</span>' +
            '<span class="ym-ai-name" id="ym-ai-name">Gemini</span>' +
            '<div class="ym-ai-track"><div class="ym-ai-thumb"></div></div>' +
        '</div>';

    function mountToggle() {
        var chatHeader = document.querySelector('#chatbox .chat-header');
        if (chatHeader) {
            root.classList.add('ym-in-chat');
            var closeBtn = chatHeader.querySelector('button');
            if (closeBtn) chatHeader.insertBefore(root, closeBtn);
            else chatHeader.appendChild(root);
        } else {
            root.classList.remove('ym-in-chat');
            document.body.appendChild(root);
        }
    }
    mountToggle();
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', mountToggle);
    }

    var toast = document.createElement('div');
    toast.id = 'ym-ai-toast';
    document.body.appendChild(toast);

    var pill = document.getElementById('ym-ai-pill');
    var nameEl = document.getElementById('ym-ai-name');
    var currentProvider = 'gemini';
    var busy = false;

    // ── UI UPDATE ─────────────────────────────────────────────────────────────
    function setProvider(provider) {
        currentProvider = provider;
        if (provider === 'nvidia') {
            pill.classList.add('is-nvidia');
            nameEl.textContent = 'Mistral';
        } else {
            pill.classList.remove('is-nvidia');
            nameEl.textContent = 'Gemini';
        }
    }

    function showToast(msg) {
        toast.textContent = msg;
        toast.classList.add('show');
        setTimeout(function () { toast.classList.remove('show'); }, 2500);
    }

    function showSpinner() {
        nameEl.innerHTML = '<span class="ym-ai-spin"></span>';
    }
    function clearSpinner() {
        nameEl.textContent = currentProvider === 'nvidia' ? 'Mistral' : 'Gemini';
    }

    // ── FETCH CURRENT STATE ───────────────────────────────────────────────────
    fetch('/api/current-ai', { credentials: 'include' })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (data) {
            if (data && data.provider) setProvider(data.provider);
        })
        .catch(function () { /* stay on gemini default */ });

    // ── TOGGLE CLICK ──────────────────────────────────────────────────────────
    pill.addEventListener('click', function () {
        if (busy) return;
        busy = true;
        var next = currentProvider === 'gemini' ? 'nvidia' : 'gemini';
        showSpinner();

        fetch('/api/toggle-ai', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ provider: next })
        })
        .then(function (r) { return r.json(); })
        .then(function (data) {
            if (data && data.status === 'success') {
                setProvider(next);
                clearSpinner();
                showToast('Switched to ' + (next === 'nvidia' ? '⚡ NVIDIA Mistral' : '✦ Google Gemini'));
            } else {
                clearSpinner();
                showToast('Switch failed, please retry');
            }
        })
        .catch(function () {
            clearSpinner();
            showToast('Unable to connect. Please try again.');
        })
        .finally(function () { busy = false; });
    });
})();
