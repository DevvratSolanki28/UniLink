from app.extensions import db
from app.models import Notification, User
import re


def create_notification(user_id, title, message, notification_type='general', link=''):
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link,
    )
    db.session.add(notification)
    return notification


def notify_mention(content, sender, post=None):
    mentions = re.findall(r'@(\w+)', content)
    for username in set(mentions):
        user = User.query.filter_by(username=username).first()
        if user and user.id != sender.id:
            link = ''
            if post:
                from flask import url_for
                link = url_for('posts.view', post_id=post.id)
            create_notification(
                user_id=user.id,
                title='You were mentioned',
                message=f'{sender.display_name} mentioned you in a post/comment',
                notification_type='mention',
                link=link,
            )
    db.session.commit()
