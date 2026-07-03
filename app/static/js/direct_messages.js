(function () {
    const form = document.getElementById('dm-form');
    const input = document.getElementById('dm-input');
    const stream = document.getElementById('dm-messages');

    if (!form || !input || !stream || typeof io === 'undefined') {
        return;
    }

    const currentUserId = Number(form.dataset.currentUserId);
    const otherUserId = Number(form.dataset.otherUserId);
    const seenMessageIds = new Set(
        Array.from(stream.querySelectorAll('[data-message-id]'))
            .map((node) => Number(node.dataset.messageId))
            .filter(Boolean)
    );
    const socket = io();

    socket.on('connect', function () {
        socket.emit('join_dm', { other_user_id: otherUserId });
    });

    socket.on('new_dm_message', function (message) {
        if (!message || seenMessageIds.has(Number(message.id))) {
            return;
        }

        seenMessageIds.add(Number(message.id));
        appendMessage(message);
    });

    form.addEventListener('submit', function (event) {
        if (!socket.connected) {
            return;
        }

        event.preventDefault();
        const content = input.value.trim();
        if (!content) {
            return;
        }

        socket.emit('send_dm', {
            receiver_id: otherUserId,
            content: content
        });
        input.value = '';
        input.dispatchEvent(new Event('input', { bubbles: true }));
    });

    function appendMessage(message) {
        stream.querySelector('.chat-empty')?.remove();

        const isOwn = Number(message.sender_id) === currentUserId;
        const article = document.createElement('article');
        article.className = 'message-row' + (isOwn ? ' is-own' : '');
        article.dataset.messageId = message.id;

        const stack = document.createElement('div');
        stack.className = 'message-stack';
        stack.innerHTML =
            '<div class="message-meta"><span>' +
            (isOwn ? 'You' : escapeHtml(message.display_name || message.username || 'User')) +
            '</span><time>' + formatTime(message.timestamp) + '</time></div>' +
            '<div class="message-bubble">' + escapeHtml(message.content) + '</div>';

        if (isOwn) {
            article.appendChild(stack);
            article.appendChild(cloneAvatar('dm-current-avatar-template'));
        } else {
            article.appendChild(cloneAvatar('dm-other-avatar-template'));
            article.appendChild(stack);
        }

        stream.appendChild(article);
        stream.scrollTop = stream.scrollHeight;
    }

    function cloneAvatar(templateId) {
        const template = document.getElementById(templateId);
        if (template && template.content.firstElementChild) {
            return template.content.firstElementChild.cloneNode(true);
        }

        const fallback = document.createElement('span');
        fallback.className = 'avatar-frame avatar-post message-avatar user-avatar-fallback';
        fallback.textContent = '?';
        return fallback;
    }

    function formatTime(value) {
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) {
            return '';
        }
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    function escapeHtml(value) {
        return String(value || '').replace(/[&<>"']/g, function (char) {
            return {
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#039;'
            }[char];
        });
    }
})();
