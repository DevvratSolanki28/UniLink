from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


POST_TYPES = ('text', 'link', 'image', 'poll', 'discussion', 'question', 'resource', 'announcement')


class Post(db.Model):
    __tablename__ = 'posts'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    content = db.Column(db.Text, nullable=False)
    url = db.Column(db.String(500), default='')
    image_filename = db.Column(db.String(255), default='')
    flair = db.Column(db.String(50), default='', index=True)
    post_type = db.Column(db.String(20), default='discussion', nullable=False, index=True)
    poll_allows_multiple = db.Column(db.Boolean, default=False, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False, index=True)
    anonymous = db.Column(db.Boolean, default=False)
    is_removed = db.Column(db.Boolean, default=False)
    is_spoiler = db.Column(db.Boolean, default=False)
    is_nsfw = db.Column(db.Boolean, default=False)
    is_locked = db.Column(db.Boolean, default=False, index=True)
    is_pinned = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    comments = db.relationship('Comment', backref='post', lazy='dynamic', cascade='all, delete-orphan')
    votes = db.relationship('PostVote', backref='post', lazy='dynamic', cascade='all, delete-orphan')
    saved_by = db.relationship('SavedPost', backref='post', lazy='dynamic', cascade='all, delete-orphan')
    poll_options = db.relationship(
        'PollOption',
        backref='post',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='PollOption.position',
    )

    @property
    def score(self):
        upvotes = self.votes.filter_by(vote_type=1).count()
        downvotes = self.votes.filter_by(vote_type=-1).count()
        return upvotes - downvotes

    @property
    def comment_count(self):
        return self.comments.filter_by(is_removed=False).count()

    def user_vote(self, user):
        if not user or not user.is_authenticated:
            return 0
        vote = self.votes.filter_by(user_id=user.id).first()
        return vote.vote_type if vote else 0

    def is_saved_by(self, user):
        if not user or not user.is_authenticated:
            return False
        return self.saved_by.filter_by(user_id=user.id).first() is not None

    def display_author(self):
        if self.anonymous:
            return 'Anonymous'
        return self.author.username

    @property
    def poll_vote_count(self):
        return sum(option.vote_count for option in self.poll_options.all())

    def poll_user_option_ids(self, user):
        if not user or not user.is_authenticated:
            return set()
        return {
            vote.option_id
            for option in self.poll_options.all()
            for vote in option.votes.filter_by(user_id=user.id).all()
        }

    def __repr__(self):
        return f'<Post {self.title[:30]}>'


class PostVote(db.Model):
    __tablename__ = 'post_votes'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False, index=True)
    vote_type = db.Column(db.Integer, nullable=False)  # 1 = upvote, -1 = downvote
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship('User', backref='post_votes')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'post_id', name='uq_post_vote'),
    )


class PollOption(db.Model):
    __tablename__ = 'poll_options'

    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False, index=True)
    text = db.Column(db.String(200), nullable=False)
    position = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    votes = db.relationship('PollVote', backref='option', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def vote_count(self):
        return self.votes.count()

    def vote_percent(self, total_votes):
        if total_votes <= 0:
            return 0
        return round((self.vote_count / total_votes) * 100)


class PollVote(db.Model):
    __tablename__ = 'poll_votes'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    option_id = db.Column(db.Integer, db.ForeignKey('poll_options.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship('User', backref='poll_votes')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'option_id', name='uq_poll_vote_option'),
    )


class SavedPost(db.Model):
    __tablename__ = 'saved_posts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False, index=True)
    saved_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship('User', backref='saved_posts')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'post_id', name='uq_saved_post'),
    )
