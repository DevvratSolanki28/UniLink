import re
from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


def slugify(name):
    slug = name.lower().strip()
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[\s_-]+', '-', slug)
    return slug[:80]


class Community(db.Model):
    __tablename__ = 'communities'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, default='')
    icon_image = db.Column(db.String(255), default='')
    banner_image = db.Column(db.String(255), default='default_banner.jpg')
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    is_public = db.Column(db.Boolean, default=True)
    is_banned = db.Column(db.Boolean, default=False, nullable=False, index=True)
    banned_reason = db.Column(db.Text, default='')
    banned_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    members = db.relationship('CommunityMember', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    posts = db.relationship('Post', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    resources = db.relationship('Resource', backref='community', lazy='dynamic', cascade='all, delete-orphan')
    chat_rooms = db.relationship('ChatRoom', backref='community', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def member_count(self):
        return self.members.count()

    @staticmethod
    def generate_slug(name):
        base = slugify(name)
        slug = base
        counter = 1
        while Community.query.filter_by(slug=slug).first():
            slug = f'{base}-{counter}'
            counter += 1
        return slug

    def is_member(self, user):
        if not user or not user.is_authenticated:
            return False
        return self.members.filter_by(user_id=user.id).first() is not None

    def is_moderator(self, user):
        if not user or not user.is_authenticated:
            return False
        return user.can_moderate(self)

    def __repr__(self):
        return f'<Community {self.name}>'


class CommunityMember(db.Model):
    __tablename__ = 'community_members'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False, index=True)
    role = db.Column(db.String(20), default='member')
    joined_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'community_id', name='uq_community_member'),
    )


class CommunityBan(db.Model):
    __tablename__ = 'community_bans'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False, index=True)
    banned_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reason = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship('User', foreign_keys=[user_id], backref='bans')
    banned_by = db.relationship('User', foreign_keys=[banned_by_id])
    community = db.relationship('Community', backref='bans')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'community_id', name='uq_community_ban'),
    )

    def is_active(self):
        if self.expires_at is None:
            return True
        return self.expires_at > utcnow()
