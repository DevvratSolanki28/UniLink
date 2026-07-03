import secrets
from datetime import datetime, timedelta, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class EmailVerificationToken(db.Model):
    __tablename__ = 'email_verification_tokens'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    token = db.Column(db.String(128), unique=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)

    user = db.relationship('User', backref='verification_tokens')

    @staticmethod
    def generate(user_id, expiry_seconds=86400):
        token = secrets.token_urlsafe(32)
        record = EmailVerificationToken(
            user_id=user_id,
            token=token,
            expires_at=utcnow() + timedelta(seconds=expiry_seconds),
        )
        db.session.add(record)
        return record

    def is_valid(self):
        return self.expires_at > utcnow()


class PasswordResetToken(db.Model):
    __tablename__ = 'password_reset_tokens'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    token = db.Column(db.String(128), unique=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)

    user = db.relationship('User', backref='reset_tokens')

    @staticmethod
    def generate(user_id, expiry_seconds=3600):
        token = secrets.token_urlsafe(32)
        record = PasswordResetToken(
            user_id=user_id,
            token=token,
            expires_at=utcnow() + timedelta(seconds=expiry_seconds),
        )
        db.session.add(record)
        return record

    def is_valid(self):
        return not self.used and self.expires_at > utcnow()
