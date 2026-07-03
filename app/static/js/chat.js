let socket = null;
let typingTimeout = null;
let localStream = null;
let currentRoomId = null;
let currentUserId = null;
let isInCall = false;
let isMuted = false;
const peerConnections = {};
const pendingIceCandidates = {};

function initChat(roomId, userId) {
    currentRoomId = roomId;
    currentUserId = userId;
    socket = io();

    socket.on('connect', function () {
        socket.emit('join', { room_id: roomId });
        socket.emit('get_online_users', { room_id: roomId });
    });

    socket.on('new_message', function (data) {
        appendMessage(data);
        scrollToBottom();
    });

    socket.on('user_joined', function (data) {
        appendSystemMessage((data.display_name || formatName(data.username)) + ' joined the chat');
        updateOnlineCount(data.online_count);
    });

    socket.on('user_left', function (data) {
        appendSystemMessage((data.display_name || formatName(data.username)) + ' left the chat');
        updateOnlineCount(data.online_count);
    });

    socket.on('user_typing', function (data) {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
            indicator.textContent = data.is_typing ? (data.display_name || formatName(data.username)) + ' is typing...' : '';
        }
    });

    socket.on('online_users', function (data) {
        updateOnlineCount(data.count);
    });

    socket.on('call_participants', function (data) {
        updateCallCount(data.count);
        data.users.forEach(function (userId) {
            createPeerConnection(userId, true);
        });
    });

    socket.on('call_user_joined', function (data) {
        updateCallCount(data.count);
        updateCallMessage((data.display_name || formatName(data.username)) + ' joined the call');
    });

    socket.on('call_user_left', function (data) {
        updateCallCount(data.count);
        closePeer(data.user_id);
        updateCallMessage((data.display_name || formatName(data.username)) + ' left the call');
    });

    socket.on('call_signal', async function (data) {
        await handleCallSignal(data.from_user_id, data.signal);
    });

    const input = document.getElementById('chat-input');
    const form = document.getElementById('chat-form');

    if (input) {
        input.addEventListener('input', function () {
            resizeChatInput(input);
            socket.emit('typing', { room_id: roomId, is_typing: true });
            clearTimeout(typingTimeout);
            typingTimeout = setTimeout(function () {
                socket.emit('typing', { room_id: roomId, is_typing: false });
            }, 2000);
        });
        input.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                form.requestSubmit();
            }
        });
        resizeChatInput(input);
    }

    if (form) {
        form.addEventListener('submit', function (e) {
            e.preventDefault();
            const message = input.value.trim();
            if (!message) return;
            socket.emit('send_message', { room_id: roomId, message: message });
            input.value = '';
            resizeChatInput(input);
            socket.emit('typing', { room_id: roomId, is_typing: false });
        });
    }

    const joinCallButton = document.getElementById('join-call');
    const muteButton = document.getElementById('mute-call');
    if (joinCallButton) {
        joinCallButton.addEventListener('click', toggleCall);
    }
    if (muteButton) {
        muteButton.addEventListener('click', toggleMute);
    }

    window.addEventListener('beforeunload', function () {
        socket.emit('leave', { room_id: roomId });
        leaveCall();
    });
}

function appendMessage(data) {
    const container = document.getElementById('chat-messages');
    if (!container) return;
    container.querySelector('.chat-empty')?.remove();

    const article = document.createElement('article');
    const isOwn = data.user_id === currentUserId;
    article.className = 'chat-message message-row' + (isOwn ? ' is-own' : '');
    const time = new Date(data.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const avatar = buildMessageAvatar(data.initials || data.username.slice(0, 1));
    const stack = document.createElement('div');
    stack.className = 'message-stack';
    stack.innerHTML =
        '<div class="message-meta"><span>' + (isOwn ? 'You' : escapeHtml(data.display_name || formatName(data.username))) + '</span><time>' + time + '</time></div>' +
        '<div class="message-bubble">' + escapeHtml(data.message) + '</div>';

    if (!isOwn) article.appendChild(avatar);
    article.appendChild(stack);
    if (isOwn) article.appendChild(avatar);
    container.appendChild(article);
}

function appendSystemMessage(text) {
    const container = document.getElementById('chat-messages');
    if (!container) return;
    const div = document.createElement('div');
    div.className = 'system-message';
    div.textContent = text;
    container.appendChild(div);
    scrollToBottom();
}

function updateOnlineCount(count) {
    const el = document.getElementById('online-count');
    if (el) el.textContent = count;
}

function updateCallCount(count) {
    const el = document.getElementById('call-count');
    if (el) el.textContent = count;
}

function updateCallMessage(text) {
    const el = document.getElementById('call-message');
    if (el) el.textContent = text;
}

async function toggleCall() {
    if (isInCall) {
        leaveCall();
        return;
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        const isLocalhost = ['localhost', '127.0.0.1', '::1'].includes(window.location.hostname);
        updateCallMessage(isLocalhost || window.isSecureContext
            ? 'Voice chat is not supported by this browser.'
            : 'Voice chat needs HTTPS, or open the site on localhost.');
        return;
    }

    try {
        localStream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
        isInCall = true;
        isMuted = false;
        setCallUi(true);
        socket.emit('join_call', { room_id: currentRoomId });
    } catch (error) {
        updateCallMessage(error && error.name === 'NotAllowedError'
            ? 'Allow microphone access to join the call.'
            : 'Could not start the microphone for voice chat.');
    }
}

function leaveCall() {
    if (!isInCall) return;
    socket.emit('leave_call', { room_id: currentRoomId });
    Object.keys(peerConnections).forEach(closePeer);
    Object.keys(pendingIceCandidates).forEach(function (userId) {
        delete pendingIceCandidates[userId];
    });
    if (localStream) {
        localStream.getTracks().forEach(function (track) { track.stop(); });
    }
    localStream = null;
    isInCall = false;
    isMuted = false;
    setCallUi(false);
    updateCallCount(0);
}

function setCallUi(active) {
    const panel = document.getElementById('call-panel');
    const joinCallButton = document.getElementById('join-call');
    if (panel) panel.classList.toggle('d-none', !active);
    if (joinCallButton) {
        joinCallButton.textContent = active ? 'Leave call' : 'Join call';
        joinCallButton.classList.toggle('btn-cs-outline', active);
        joinCallButton.classList.toggle('btn-cs-primary', !active);
    }
    updateMuteUi(active);
    updateCallMessage(active ? 'Connected to voice chat.' : 'Call ended.');
}

function toggleMute() {
    if (!localStream || !isInCall) {
        updateMuteUi(false);
        return;
    }

    const audioTracks = localStream.getAudioTracks();
    if (!audioTracks.length) {
        updateCallMessage('No microphone track is available.');
        updateMuteUi(true);
        return;
    }

    isMuted = !isMuted;
    audioTracks.forEach(function (track) {
        track.enabled = !isMuted;
    });

    updateMuteUi(true);
    updateCallMessage(isMuted ? 'Microphone muted.' : 'Microphone unmuted.');
}

function updateMuteUi(active) {
    const muteButton = document.getElementById('mute-call');
    if (!muteButton) return;

    muteButton.disabled = !active;
    muteButton.textContent = isMuted ? 'Unmute' : 'Mute';
    muteButton.setAttribute('aria-pressed', isMuted ? 'true' : 'false');
    muteButton.classList.toggle('btn-cs-primary', isMuted);
    muteButton.classList.toggle('btn-cs-outline', !isMuted);
}

async function createPeerConnection(remoteUserId, shouldOffer) {
    if (!localStream || peerConnections[remoteUserId]) return peerConnections[remoteUserId];

    const pc = new RTCPeerConnection({
        iceServers: [{ urls: 'stun:stun.l.google.com:19302' }]
    });
    peerConnections[remoteUserId] = pc;

    localStream.getTracks().forEach(function (track) {
        pc.addTrack(track, localStream);
    });

    pc.ontrack = function (event) {
        attachRemoteAudio(remoteUserId, event.streams[0]);
    };

    pc.onicecandidate = function (event) {
        if (event.candidate) {
            socket.emit('call_signal', {
                room_id: currentRoomId,
                target_user_id: remoteUserId,
                signal: { type: 'ice', candidate: event.candidate }
            });
        }
    };

    pc.onconnectionstatechange = function () {
        if (['failed', 'closed'].includes(pc.connectionState)) {
            closePeer(remoteUserId);
        }
    };

    if (shouldOffer) {
        try {
            const offer = await pc.createOffer();
            await pc.setLocalDescription(offer);
            socket.emit('call_signal', {
                room_id: currentRoomId,
                target_user_id: remoteUserId,
                signal: { type: 'offer', description: pc.localDescription }
            });
        } catch (error) {
            closePeer(remoteUserId);
            updateCallMessage('Could not connect to a call participant.');
        }
    }

    return pc;
}

async function handleCallSignal(fromUserId, signal) {
    if (!isInCall || fromUserId === currentUserId) return;
    const pc = await createPeerConnection(fromUserId, false);
    if (!pc) return;

    try {
        if (signal.type === 'offer') {
            await pc.setRemoteDescription(new RTCSessionDescription(signal.description));
            await flushPendingIce(fromUserId, pc);
            const answer = await pc.createAnswer();
            await pc.setLocalDescription(answer);
            socket.emit('call_signal', {
                room_id: currentRoomId,
                target_user_id: fromUserId,
                signal: { type: 'answer', description: pc.localDescription }
            });
        } else if (signal.type === 'answer') {
            await pc.setRemoteDescription(new RTCSessionDescription(signal.description));
            await flushPendingIce(fromUserId, pc);
        } else if (signal.type === 'ice' && signal.candidate) {
            if (!pc.remoteDescription) {
                pendingIceCandidates[fromUserId] = pendingIceCandidates[fromUserId] || [];
                pendingIceCandidates[fromUserId].push(signal.candidate);
                return;
            }
            await pc.addIceCandidate(new RTCIceCandidate(signal.candidate));
        }
    } catch (error) {
        closePeer(fromUserId);
        updateCallMessage('Voice chat connection failed. Try rejoining the call.');
    }
}

async function flushPendingIce(userId, pc) {
    const candidates = pendingIceCandidates[userId] || [];
    delete pendingIceCandidates[userId];
    for (const candidate of candidates) {
        await pc.addIceCandidate(new RTCIceCandidate(candidate));
    }
}

function attachRemoteAudio(userId, stream) {
    const container = document.getElementById('remote-audio');
    if (!container) return;
    let audio = document.getElementById('remote-audio-' + userId);
    if (!audio) {
        audio = document.createElement('audio');
        audio.id = 'remote-audio-' + userId;
        audio.autoplay = true;
        audio.playsInline = true;
        container.appendChild(audio);
    }
    audio.srcObject = stream;
}

function closePeer(userId) {
    if (peerConnections[userId]) {
        peerConnections[userId].close();
        delete peerConnections[userId];
    }
    delete pendingIceCandidates[userId];
    const audio = document.getElementById('remote-audio-' + userId);
    if (audio) audio.remove();
}

function scrollToBottom() {
    const container = document.getElementById('chat-messages');
    if (container) container.scrollTop = container.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function buildMessageAvatar(initials) {
    const avatar = document.createElement('span');
    avatar.className = 'avatar-frame avatar-post message-avatar user-avatar-fallback';
    const fallback = document.createElement('span');
    fallback.className = 'avatar-fallback-text';
    fallback.textContent = initials.slice(0, 2).toUpperCase();
    avatar.appendChild(fallback);
    return avatar;
}

function formatName(username) {
    const raw = (username || '').trim();
    if (!raw) return 'User';
    const parts = raw.replace(/-/g, '_').split('_').filter(Boolean);
    const name = parts.length > 1 && ['mod', 'admin'].includes(parts[0].toLowerCase()) ? parts[1] : parts[0];
    return name.charAt(0).toUpperCase() + name.slice(1).toLowerCase();
}

function resizeChatInput(input) {
    if (!input || input.tagName !== 'TEXTAREA') return;
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight, 132) + 'px';
}
