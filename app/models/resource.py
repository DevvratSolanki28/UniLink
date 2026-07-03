from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


RESOURCE_CATEGORIES = (
    'notes', 'assignments', 'lectures', 'exams', 'projects', 'other'
)


class Resource(db.Model):
    __tablename__ = 'resources'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(20), nullable=False)
    file_size = db.Column(db.Integer, default=0)
    category = db.Column(db.String(50), default='other', index=True)
    uploader_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'), nullable=False, index=True)
    download_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    downloads = db.relationship('ResourceDownload', backref='resource', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Resource {self.title}>'


class ResourceDownload(db.Model):
    __tablename__ = 'resource_downloads'

    id = db.Column(db.Integer, primary_key=True)
    resource_id = db.Column(db.Integer, db.ForeignKey('resources.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    downloaded_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship('User', backref='resource_downloads')
