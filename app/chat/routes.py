from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required

from app.models import ChatMessage, ChatRoom, Community

chat_bp = Blueprint('chat', __name__)


@chat_bp.route('/<slug>')
@login_required
def room(slug):
    community = Community.query.filter_by(slug=slug).first_or_404()
    if not community.is_member(current_user):
        abort(403)

    chat_room = ChatRoom.query.filter_by(community_id=community.id).first()
    if not chat_room:
        abort(404)

    messages = ChatMessage.query.filter_by(room_id=chat_room.id).order_by(
        ChatMessage.timestamp.desc()
    ).limit(100).all()
    messages.reverse()

    return render_template(
        'chat/room.html',
        community=community,
        chat_room=chat_room,
        messages=messages,
    )
