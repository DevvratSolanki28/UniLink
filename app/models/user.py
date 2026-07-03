from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    avatar = db.Column(db.String(255), default='default.png')
    bio = db.Column(db.Text, default='')
    reputation = db.Column(db.Integer, default=0)
    role = db.Column(db.String(20), default='user', nullable=False, index=True)
    is_verified = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    banned_until = db.Column(db.DateTime, nullable=True)
    ban_reason = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    # Relationships
    posts = db.relationship('Post', backref='author', lazy='dynamic', foreign_keys='Post.author_id')
    comments = db.relationship('Comment', backref='author', lazy='dynamic', foreign_keys='Comment.author_id')
    communities_created = db.relationship('Community', backref='creator', lazy='dynamic')
    memberships = db.relationship('CommunityMember', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    sent_messages = db.relationship('Message', backref='sender', lazy='dynamic', foreign_keys='Message.sender_id')
    received_messages = db.relationship('Message', backref='receiver', lazy='dynamic', foreign_keys='Message.receiver_id')
    resources = db.relationship('Resource', backref='uploader', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def apply_temporary_ban(self, until, reason='Temporary admin ban'):
        self.is_active = False
        self.banned_until = until
        self.ban_reason = reason

    def clear_ban(self):
        self.is_active = True
        self.banned_until = None
        self.ban_reason = ''

    def refresh_ban_status(self):
        if not self.is_active and self.banned_until:
            now = utcnow()
            if self.banned_until.tzinfo is None:
                now = now.replace(tzinfo=None)
            if self.banned_until > now:
                return False
            self.clear_ban()
            return True
        return False

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_moderator(self):
        return self.is_admin

    @property
    def initials(self):
        return self.display_name[:1].upper()

    @property
    def display_name(self):
        name = (self.username or '').strip()
        if not name:
            return 'User'
        parts = [part for part in name.replace('-', '_').split('_') if part]
        if len(parts) > 1 and parts[0].lower() in {'mod', 'admin'}:
            name = parts[1]
        else:
            name = parts[0]
        return name[:1].upper() + name[1:].lower()

    def can_moderate(self, community=None):
        return self.is_admin

    def can_view_profile(self, other_user):
        return other_user is not None

    def __repr__(self):
        return f'<User {self.username}>'


class UserFollow(db.Model):
    __tablename__ = 'user_follows'

    id = db.Column(db.Integer, primary_key=True)
    follower_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    followed_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    status = db.Column(db.String(20), default='pending', nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    accepted_at = db.Column(db.DateTime, nullable=True)

    follower = db.relationship('User', foreign_keys=[follower_id], backref='following')
    followed = db.relationship('User', foreign_keys=[followed_id], backref='followers')

    __table_args__ = (
        db.UniqueConstraint('follower_id', 'followed_id', name='uq_user_follow'),
    )


class CommunityFollow(db.Model):
    __tablename__ = 'community_follows'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship('User', backref='community_follows')
    community = db.relationship('Community', backref='followers')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'community_id', name='uq_community_follow'),
    )
