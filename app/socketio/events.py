from collections import defaultdict

from flask import request
from flask_login import current_user
from flask_socketio import emit, join_room, leave_room

from app.extensions import db
from app.models import ChatMessage, ChatRoom, Community, Message, User, UserFollow

online_users = defaultdict(set)
call_participants = defaultdict(dict)


def _can_use_room(room_id):
    room = db.session.get(ChatRoom, room_id)
    if not room:
        return None, None
    community = db.session.get(Community, room.community_id)
    if not community or not community.is_member(current_user):
        return None, None
    return room, community


def _dm_room_name(user_id, other_user_id):
    first, second = sorted((int(user_id), int(other_user_id)))
    return f'dm:{first}:{second}'


def _coerce_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _can_message_user(other_user):
    if not other_user or not current_user.is_authenticated:
        return False
    if other_user.id == current_user.id:
        return True
    return UserFollow.query.filter_by(
        follower_id=current_user.id,
        followed_id=other_user.id,
        status='accepted',
    ).first() is not None


def _dm_payload(msg):
    sender = db.session.get(User, msg.sender_id)
    return {
        'id': msg.id,
        'sender_id': msg.sender_id,
        'receiver_id': msg.receiver_id,
        'username': sender.username,
        'display_name': sender.display_name,
        'initials': sender.initials,
        'content': msg.content,
        'timestamp': msg.created_at.isoformat(),
    }


def register_socketio_events(sio):
    @sio.on('join')
    def on_join(data):
        if not current_user.is_authenticated:
            return
        room_id = data.get('room_id')
        room, community = _can_use_room(room_id)
        if not room:
            return

        join_room(str(room_id))
        online_users[room_id].add(current_user.id)
        emit('user_joined', {
            'username': current_user.username,
            'display_name': current_user.display_name,
            'user_id': current_user.id,
            'online_count': len(online_users[room_id]),
        }, room=str(room_id))

    @sio.on('leave')
    def on_leave(data):
        if not current_user.is_authenticated:
            return
        room_id = data.get('room_id')
        leave_room(str(room_id))
        if room_id in online_users:
            online_users[room_id].discard(current_user.id)
        emit('user_left', {
            'username': current_user.username,
            'display_name': current_user.display_name,
            'user_id': current_user.id,
            'online_count': len(online_users.get(room_id, set())),
        }, room=str(room_id))

    @sio.on('send_message')
    def on_send_message(data):
        if not current_user.is_authenticated:
            return
        room_id = data.get('room_id')
        message_text = (data.get('message') or '').strip()
        if not message_text or len(message_text) > 2000:
            return

        room, community = _can_use_room(room_id)
        if not room:
            return

        msg = ChatMessage(
            room_id=room_id,
            sender_id=current_user.id,
            message=message_text,
        )
        db.session.add(msg)
        db.session.commit()

        emit('new_message', {
            'id': msg.id,
            'username': current_user.username,
            'display_name': current_user.display_name,
            'user_id': current_user.id,
            'initials': current_user.initials,
            'message': msg.message,
            'timestamp': msg.timestamp.isoformat(),
        }, room=str(room_id))

    @sio.on('typing')
    def on_typing(data):
        if not current_user.is_authenticated:
            return
        room_id = data.get('room_id')
        is_typing = data.get('is_typing', False)
        emit('user_typing', {
            'username': current_user.username,
            'display_name': current_user.display_name,
            'user_id': current_user.id,
            'is_typing': is_typing,
        }, room=str(room_id), include_self=False)

    @sio.on('join_dm')
    def on_join_dm(data):
        if not current_user.is_authenticated:
            return
        other_user_id = _coerce_int(data.get('other_user_id'))
        if other_user_id is None:
            return

        other_user = db.session.get(User, other_user_id)
        if not _can_message_user(other_user):
            return

        join_room(_dm_room_name(current_user.id, other_user.id))

    @sio.on('send_dm')
    def on_send_dm(data):
        if not current_user.is_authenticated:
            return

        receiver_id = _coerce_int(data.get('receiver_id'))
        if receiver_id is None:
            return

        other_user = db.session.get(User, receiver_id)
        content = (data.get('content') or '').strip()
        if not content or len(content) > 2000 or not _can_message_user(other_user):
            return

        msg = Message(
            sender_id=current_user.id,
            receiver_id=other_user.id,
            content=content,
        )
        db.session.add(msg)

        from app.services.notification_service import create_notification
        create_notification(
            user_id=other_user.id,
            title='New Message',
            message=f'{current_user.display_name} sent you a message',
            notification_type='message',
            link=f'/notifications/messages/{current_user.username}',
        )
        db.session.commit()

        emit('new_dm_message', _dm_payload(msg), room=_dm_room_name(current_user.id, other_user.id))

    @sio.on('get_online_users')
    def on_get_online_users(data):
        if not current_user.is_authenticated:
            return
        room_id = data.get('room_id')
        user_ids = list(online_users.get(room_id, set()))
        emit('online_users', {'user_ids': user_ids, 'count': len(user_ids)})

    @sio.on('join_call')
    def on_join_call(data):
        if not current_user.is_authenticated:
            return
        room_id = _coerce_int(data.get('room_id'))
        if room_id is None:
            return
        room, community = _can_use_room(room_id)
        if not room:
            return

        existing_user_ids = [
            user_id for user_id in call_participants[room_id].keys()
            if user_id != current_user.id
        ]
        call_participants[room_id][current_user.id] = request.sid
        join_room(f'call-{room_id}')

        emit('call_participants', {
            'users': existing_user_ids,
            'count': len(call_participants[room_id]),
        })
        emit('call_user_joined', {
            'user_id': current_user.id,
            'username': current_user.username,
            'display_name': current_user.display_name,
            'count': len(call_participants[room_id]),
        }, room=f'call-{room_id}', include_self=False)

    @sio.on('leave_call')
    def on_leave_call(data):
        if not current_user.is_authenticated:
            return
        room_id = _coerce_int(data.get('room_id'))
        if room_id is None:
            return
        call_participants[room_id].pop(current_user.id, None)
        leave_room(f'call-{room_id}')
        emit('call_user_left', {
            'user_id': current_user.id,
            'username': current_user.username,
            'display_name': current_user.display_name,
            'count': len(call_participants.get(room_id, {})),
        }, room=f'call-{room_id}')

    @sio.on('call_signal')
    def on_call_signal(data):
        if not current_user.is_authenticated:
            return
        room_id = _coerce_int(data.get('room_id'))
        target_user_id = _coerce_int(data.get('target_user_id'))
        signal = data.get('signal')
        if not room_id or not target_user_id or not signal:
            return
        if call_participants.get(room_id, {}).get(current_user.id) != request.sid:
            return
        target_sid = call_participants.get(room_id, {}).get(target_user_id)
        if target_sid:
            emit('call_signal', {
                'from_user_id': current_user.id,
                'from_username': current_user.username,
                'from_display_name': current_user.display_name,
                'signal': signal,
            }, to=target_sid)

    @sio.on('disconnect')
    def on_disconnect():
        if not current_user.is_authenticated:
            return
        for room_id, participants in list(call_participants.items()):
            if participants.get(current_user.id) == request.sid:
                participants.pop(current_user.id, None)
                emit('call_user_left', {
                    'user_id': current_user.id,
                    'username': current_user.username,
                    'display_name': current_user.display_name,
                    'count': len(participants),
                }, room=f'call-{room_id}')
