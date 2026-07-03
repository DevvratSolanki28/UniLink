from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Message, Notification

notifications_bp = Blueprint('notifications', __name__)


@notifications_bp.route('/')
@login_required
def list_notifications():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update(
        {'is_read': True}
    )
    Message.query.filter_by(receiver_id=current_user.id, is_read=False).update(
        {'is_read': True}
    )
    db.session.commit()

    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(
        Notification.created_at.desc()
    ).limit(50).all()
    incoming_messages = Message.query.filter_by(receiver_id=current_user.id).order_by(
        Message.created_at.desc()
    ).limit(20).all()
    return render_template(
        'notifications/list.html',
        notifications=notifications,
        incoming_messages=incoming_messages,
    )


@notifications_bp.route('/<int:notification_id>/read', methods=['POST'])
@login_required
def mark_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    if notification.user_id != current_user.id:
        return jsonify({'error': 'Forbidden'}), 403
    notification.mark_read()
    db.session.commit()
    if notification.link:
        return redirect(notification.link)
    return redirect(url_for('notifications.list_notifications'))


@notifications_bp.route('/mark-all-read', methods=['POST'])
@login_required
def mark_all_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update(
        {'is_read': True}
    )
    Message.query.filter_by(receiver_id=current_user.id, is_read=False).update(
        {'is_read': True}
    )
    db.session.commit()
    flash('Inbox marked as read.', 'success')
    return redirect(url_for('notifications.list_notifications'))


@notifications_bp.route('/messages')
@login_required
def messages():
    from app.models import UserFollow
    following = UserFollow.query.filter_by(
        follower_id=current_user.id,
        status='accepted',
    ).order_by(UserFollow.accepted_at.desc()).all()
    return render_template('notifications/messages.html', following=following)


@notifications_bp.route('/messages/<username>', methods=['GET', 'POST'])
@login_required
def conversation(username):
    from app.models import User, UserFollow
    from app.services.notification_service import create_notification

    other_user = User.query.filter_by(username=username).first_or_404()
    follows_other = UserFollow.query.filter_by(
        follower_id=current_user.id,
        followed_id=other_user.id,
        status='accepted',
    ).first()
    if other_user.id != current_user.id and not follows_other:
        flash('Follow this user before starting a chat.', 'warning')
        return redirect(url_for('auth.profile', username=other_user.username))

    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        if content:
            msg = Message(sender_id=current_user.id, receiver_id=other_user.id, content=content)
            db.session.add(msg)
            create_notification(
                user_id=other_user.id,
                title='New Message',
                message=f'{current_user.display_name} sent you a message',
                notification_type='message',
                link=url_for('notifications.conversation', username=current_user.username),
            )
            db.session.commit()
            flash('Message sent!', 'success')

    from sqlalchemy import and_, or_
    conversation_msgs = Message.query.filter(
        or_(
            and_(Message.sender_id == current_user.id, Message.receiver_id == other_user.id),
            and_(Message.sender_id == other_user.id, Message.receiver_id == current_user.id),
        )
    ).order_by(Message.created_at.asc()).all()

    Message.query.filter_by(
        sender_id=other_user.id, receiver_id=current_user.id, is_read=False
    ).update({'is_read': True})
    db.session.commit()

    return render_template(
        'notifications/conversation.html',
        other_user=other_user,
        messages=conversation_msgs,
    )
