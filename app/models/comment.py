from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Comment(db.Model):
    __tablename__ = 'comments'

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    parent_comment_id = db.Column(db.Integer, db.ForeignKey('comments.id'), nullable=True, index=True)
    is_removed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    replies = db.relationship(
        'Comment',
        backref=db.backref('parent', remote_side='Comment.id'),
        lazy='dynamic',
        cascade='all, delete-orphan',
    )
    votes = db.relationship('CommentVote', backref='comment', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def score(self):
        upvotes = self.votes.filter_by(vote_type=1).count()
        downvotes = self.votes.filter_by(vote_type=-1).count()
        return upvotes - downvotes

    def user_vote(self, user):
        if not user or not user.is_authenticated:
            return 0
        vote = self.votes.filter_by(user_id=user.id).first()
        return vote.vote_type if vote else 0

    def __repr__(self):
        return f'<Comment {self.id} on Post {self.post_id}>'


class CommentVote(db.Model):
    __tablename__ = 'comment_votes'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    comment_id = db.Column(db.Integer, db.ForeignKey('comments.id'), nullable=False, index=True)
    vote_type = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship('User', backref='comment_votes')

    __table_args__ = (
        db.UniqueConstraint('user_id', 'comment_id', name='uq_comment_vote'),
    )
