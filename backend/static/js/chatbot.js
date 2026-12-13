/**
 * YojanaMitra Global Chatbot JS
 * Automatically injects the chatbot UI and handles messaging logic.
 */

(function () {
    // 1. Inject CSS for portability
    const chatbotStyles = `
    .chatbot-fab-container {
        position: fixed;
        bottom: 24px;
        right: 24px;
        z-index: 100000;
        pointer-events: none;
    }
    .chatbot-bubble {
        position: absolute;
        bottom: 70px;
        right: 36px;
        background: #0c0a1c;
        padding: 16px 36px 16px 18px;
        border-radius: 14px 14px 0 14px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
        width: 210px;
        pointer-events: auto;
        cursor: pointer;
        animation: chatBubbleIn 0.3s ease-out;
    }
    .chatbot-bubble::after {
        content: '';
        position: absolute;
        bottom: -13px;
        right: -1px;
        width: 0;
        height: 0;
        border-left: 15px solid transparent;
        border-top: 14px solid #0c0a1c;
    }
    .chatbot-bubble .close-btn {
        position: absolute;
        top: 10px;
        right: 12px;
        font-size: 15px;
        color: #bbb;
        cursor: pointer;
        background: none;
        border: none;
        padding: 0;
        line-height: 1;
    }
    .chatbot-bubble .close-btn:hover { color: #888; }
    .chatbot-bubble h6 { margin: 0; font-size: 14px; font-weight: 700; color: #fff; margin-bottom: 6px; }
    .chatbot-bubble p { margin: 0; font-size: 13px; color: rgba(255, 255, 255, 0.6); line-height: 1.55; }

    .chat-toggle-btn {
        width: 54px;
        height: 54px;
        border-radius: 50%;
        background: #0c0a1c;
        color: white;
        border: 1px solid rgba(249, 115, 22, 0.58);
        box-shadow: 0 4px 18px rgba(249, 115, 22, 0.42);
        cursor: pointer;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        display: flex;
        align-items: center;
        justify-content: center;
        pointer-events: auto;
        outline: none;
    }
    .chat-toggle-btn:hover { transform: scale(1.06); box-shadow: 0 6px 22px rgba(249, 115, 22, 0.55); }
    .chat-toggle-btn:active { transform: scale(0.97); }

    @keyframes chatBubbleIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .chatbox {
        position: fixed;
        bottom: 100px;
        right: 30px;
        width: 360px;
        height: 500px;
        max-height: 80vh;
        background: #0c0a1c;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 20px;
        box-shadow: 0 24px 70px rgba(0, 0, 0, 0.65), inset 0 0 0 1px rgba(255, 255, 255, 0.04);
        z-index: 100001;
        display: flex;
        flex-direction: column;
        overflow: hidden;
        font-family: 'Segoe UI', system-ui, sans-serif;
    }
    .chat-header { background: rgba(255, 255, 255, 0.03); border-bottom: 1px solid rgba(255, 255, 255, 0.06); color: white; padding: 1rem 1.25rem; display: flex; justify-content: space-between; align-items: center; font-weight: 700; }
    .chat-messages { flex-grow: 1; padding: 1rem; overflow-y: auto; background: transparent; display: flex; flex-direction: column; gap: 10px; }
    .message { padding: 0.75rem 1rem; border-radius: 12px; max-width: 85%; font-size: 13px; line-height: 1.5; }
    .message.bot { background: rgba(255, 255, 255, 0.04); color: #e4e4e7; border-bottom-left-radius: 4px; border: 1px solid rgba(255, 255, 255, 0.08); align-self: flex-start; }
    .message.bot .chat-response { display: grid; gap: 8px; min-width: 0; }
    .message.bot .chat-response p { margin: 0; white-space: normal; }
    .message.bot .chat-response h4 { margin: 4px 0 0; color: #fff; font-size: 13px; line-height: 1.4; font-weight: 700; }
    .message.bot .chat-response ol, .message.bot .chat-response ul { margin: 0; padding-left: 20px; display: grid; gap: 7px; }
    .message.bot .chat-response li { padding-left: 2px; }
    .message.bot .chat-response strong { color: #fff; font-weight: 700; }
    .message.user { background: linear-gradient(135deg, rgba(249, 115, 22, 0.95), rgba(194, 65, 12, 0.95)); color: white; border-bottom-right-radius: 4px; align-self: flex-end; box-shadow: 0 4px 14px rgba(249, 115, 22, 0.24); }
    .chat-input-area { padding: 0.75rem; border-top: 1px solid rgba(255, 255, 255, 0.06); background: rgba(255, 255, 255, 0.02); }
    .chat-input-area .input-group { background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px; padding: 4px; display: flex; align-items: center; }
    .chat-input-area input { border: none; background: transparent; padding: 8px 12px; flex-grow: 1; outline: none; font-size: 13px; color: white; box-shadow: none !important; }
    .chat-input-area input::placeholder { color: rgba(255, 255, 255, 0.4); }
    .chat-header button {
        background: transparent !important;
        border: none !important;
        color: white !important;
        opacity: 0.8;
        transition: opacity 0.2s;
        box-shadow: none !important;
    }
    .chat-header button:hover { opacity: 1; background: transparent !important; }
    .chat-input-area button { width: 36px; height: 36px; padding: 0; display: flex; align-items: center; justify-content: center; border-radius: 10px; background: #f97316; color: white; border: none; transition: background 0.2s; }
    .chat-input-area button:hover { background: #ea580c; }
    .ym-chat-dots { display: inline-flex; align-items: center; gap: 5px; padding: 2px 0; }
    .ym-chat-dots span { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: #94a3b8; animation: ym-chat-glow 1.2s ease-in-out infinite; }
    .ym-chat-dots span:nth-child(2) { animation-delay: 180ms; }
    .ym-chat-dots span:nth-child(3) { animation-delay: 360ms; }
    @keyframes ym-chat-glow { 0%,100% { opacity:.25; transform:scale(.85); } 50% { opacity:1; transform:scale(1.15); } }
    `;

    const styleSheet = document.createElement("style");
    styleSheet.innerText = chatbotStyles;
    document.head.appendChild(styleSheet);

    // 2. Inject HTML
    const path = window.location.pathname;
    const isDashboard = path.endsWith('dashboard') || path.endsWith('dashboard.html') || path.includes('/dashboard');

    let chatbotHTML =
        '<div class="chatbot-fab-container">' +
        '    <!-- Round button with headset icon -->' +
        '    <button class="chat-toggle-btn" onclick="toggleChat()" title="Ask YojanaMitra AI">' +
        '        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">' +
        '            <path d="M5 10a7 7 0 0 1 14 0" stroke="white" stroke-width="1.9" stroke-linecap="round"/>' +
        '            <rect x="3" y="10" width="3.5" height="5.5" rx="1.5" fill="white"/>' +
        '            <rect x="17.5" y="10" width="3.5" height="5.5" rx="1.5" fill="white"/>' +
        '            <path d="M21 16c0 2-1.5 3.5-3.5 3.5H13" stroke="white" stroke-width="1.9" stroke-linecap="round"/>' +
        '            <circle cx="12" cy="19.5" r="1.2" fill="white"/>' +
        '        </svg>' +
        '    </button>';

    // Only add bubble if not on dashboard
    if (!isDashboard) {
        chatbotHTML +=
            '<!-- Tooltip -->' +
            '<div class="chatbot-bubble" id="chatbot-bubble" onclick="toggleChat()">' +
            '    <button class="close-btn" onclick="event.stopPropagation(); document.getElementById(\'chatbot-bubble\').style.display=\'none\'">×</button>' +
            '    <h6>Ask YojanaMitra AI</h6>' +
            '    <p>Ask me about schemes you qualify for.</p>' +
            '</div>';
    }

    chatbotHTML +=
        '</div>' +
        '<div id="chatbox" class="chatbox" style="display:none;">' +
        '    <div class="chat-header">' +
        '        <span><i class="fas fa-headset me-2"></i>YojanaMitra AI</span>' +
        '        <button onclick="toggleChat()" title="Close Chat">' +
        '            <i class="fas fa-times"></i>' +
        '        </button>' +
        '    </div>' +
        '    <div class="chat-messages" id="chat-messages">' +
        '        <div class="message bot">' +
        '            Hello! I\'m your official AI assistant. How can I help you navigate government schemes today?' +
        '        </div>' +
        '    </div>' +
        '    <div class="chat-input-area">' +
        '        <div class="input-group">' +
        '            <input type="text" id="chat-input" placeholder="Type your message..." ' +
        '                onkeypress="if(event.key===\'Enter\') sendChatMessage()">' +
        '            <button type="button" onclick="sendChatMessage()" title="Send Message">' +
        '                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>' +
        '            </button>' +
        '        </div>' +
        '        <div class="text-center mt-1" style="font-size: 9px; color: #94a3b8;">Verbatim AI responses may vary. Powered by NVIDIA.</div>' +
        '    </div>' +
        '</div>';

    function injectChatbot() {
        if (document.getElementById('yojanmitra-chatbot-container')) return; // already injected
        const div = document.createElement('div');
        div.id = 'yojanmitra-chatbot-container';
        div.innerHTML = chatbotHTML;
        document.body.appendChild(div);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', injectChatbot);
    } else {
        // DOM already ready — inject immediately
        injectChatbot();
    }

    // --- Expose functions to window for HTML onclick handlers ---
    window.toggleChat = function () {
        const chatbox = document.getElementById('chatbox');
        if (!chatbox) return;
        chatbox.style.display = chatbox.style.display === 'none' ? 'flex' : 'none';
        // Opening the mobile chat must not summon the keyboard or move Safari's viewport.
        if (chatbox.style.display === 'flex' && !window.matchMedia('(max-width: 900px)').matches) {
            document.getElementById('chat-input').focus();
        }
    };

    window.sendChatMessage = async function () {
        const input = document.getElementById('chat-input');
        const message = input.value.trim();
        if (!message) return;

        // The mobile dashboard uses the shared strict-audit flow inside this chat.
        if (window._isAuditMode && window.YM && window.YM.audit) {
            input.value = '';
            await window.YM.audit.handle(message);
            return;
        }

        addMessage(message, 'user');
        input.value = '';

        const typingId = addTypingIndicator();

        try {
            const res = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: message })
            });
            const data = await res.json().catch(() => ({}));

            const typingEl = document.getElementById(typingId);
            if (typingEl) typingEl.remove();

            if (!res.ok || !data.response) {
                addMessage(data.error || 'The assistant could not respond right now. Please try again.', 'bot', true);
                return;
            }
            addMessage(data.response, 'bot');
        } catch (e) {
            const typingEl = document.getElementById(typingId);
            if (typingEl) typingEl.remove();
            addMessage('Error connecting to assistant. Please check your connection and try again.', 'bot', true);
        }
    };

    function addTypingIndicator() {
        const container = document.getElementById('chat-messages');
        if (!container) return;
        const div = document.createElement('div');
        div.className = 'message bot';
        div.id = 'msg-' + Date.now() + Math.random().toString(36).substr(2, 5);
        div.textContent = 'Thinking....';
        container.appendChild(div);
        container.scrollTop = container.scrollHeight;
        return div.id;
    }

    function addMessage(text, sender, isError) {
        const container = document.getElementById('chat-messages');
        if (!container) return;

        const div = document.createElement('div');
        div.className = 'message ' + sender;
        if (sender === 'bot') {
            div.innerHTML = formatAssistantResponse(text);
            if (isError) div.style.color = '#ef4444';
        } else {
            div.textContent = text;
        }
        div.id = 'msg-' + Date.now() + Math.random().toString(36).substr(2, 5);
        container.appendChild(div);
        container.scrollTop = container.scrollHeight;
        return div.id;
    }

    // Render a small, safe Markdown-like subset so assistant answers with
    // headings, paragraphs, numbered steps, and bullets remain scannable.
    function formatAssistantResponse(value) {
        const decode = (t) => {
            if (window.YMDecodePlain) return window.YMDecodePlain(t);
            let out = String(t == null ? '' : t);
            const el = document.createElement('textarea');
            for (let i = 0; i < 4 && out.includes('&'); i++) {
                el.innerHTML = out;
                if (el.value === out) break;
                out = el.value;
            }
            return out.replace(/<\s*br\s*\/?\s*>/gi, '\n').replace(/<[^>]+>/g, '');
        };
        const escapeHtml = (text) => decode(text).replace(/[&<>"']/g, (ch) => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
        }[ch]));
        let source = decode(value).replace(/\r\n?/g, '\n').trim();
        if (!source) return '<div class="chat-response"><p></p></div>';

        source = source
            .replace(/\s+(?=(?:\d+)[.)]\s+)/g, '\n')
            .replace(/\s*[•●▪]\s*/g, '\n• ')
            .replace(/\s+(Key Schemes to Check|Actionable Guidance|Required Documents|Important Note|Next Step):\s*/gi, '\n\n$1:\n');

        const inline = (text) => escapeHtml(text)
            .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
            .replace(/__(.+?)__/g, '<strong>$1</strong>')
            .replace(/(^|\s)\*(\S(?:.*?\S)?)\*(?=\s|$)/g, '$1<em>$2</em>');

        const output = [];
        let paragraph = [];
        let listType = null;
        let listItems = [];
        const flushParagraph = () => {
            if (paragraph.length) output.push('<p>' + inline(paragraph.join(' ')) + '</p>');
            paragraph = [];
        };
        const flushList = () => {
            if (!listItems.length) return;
            const tag = listType === 'ordered' ? 'ol' : 'ul';
            output.push('<' + tag + '>' + listItems.map((item) => '<li>' + inline(item) + '</li>').join('') + '</' + tag + '>');
            listItems = [];
            listType = null;
        };

        source.split('\n').forEach((rawLine) => {
            const line = rawLine.trim();
            if (!line) { flushParagraph(); flushList(); return; }
            const heading = line.match(/^\*\*(.+?)\*\*:?$/) || line.match(/^([^:]{2,70}):$/);
            if (heading) {
                flushParagraph(); flushList();
                output.push('<h4>' + inline(heading[1]) + '</h4>');
                return;
            }
            const ordered = line.match(/^\d+[.)]\s+(.+)$/);
            const bullet = line.match(/^[-•*]\s+(.+)$/);
            if (ordered || bullet) {
                flushParagraph();
                const nextType = ordered ? 'ordered' : 'unordered';
                if (listType && listType !== nextType) flushList();
                listType = nextType;
                listItems.push((ordered || bullet)[1]);
                return;
            }
            flushList();
            paragraph.push(line);
        });
        flushParagraph(); flushList();
        return '<div class="chat-response">' + output.join('') + '</div>';
    }
})();
