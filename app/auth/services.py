from flask import current_app, render_template, url_for
from flask_mail import Message
import os

from app.extensions import db, mail
from app.models import EmailVerificationToken, PasswordResetToken, User


def send_async_email(subject, recipient, template, **kwargs):
    """Send email via SMTP or print to console in development mode."""
    html_content = render_template(template, **kwargs)
    
    # In development mode, print email to console instead of sending
    if os.environ.get('FLASK_ENV') != 'production':
        print(f'\n--- EMAIL ---')
        print(f'To: {recipient}')
        print(f'Subject: {subject}')
        print(f'---\n{html_content}\n--- END EMAIL ---\n')
        return True
    
    msg = Message(
        subject=subject,
        recipients=[recipient],
        html=html_content,
    )
    try:
        mail.send(msg)
        return True
    except Exception:
        current_app.logger.exception('Failed to send email to %s', recipient)
        return False


def send_verification_email(user):
    EmailVerificationToken.query.filter_by(user_id=user.id).delete()
    token_record = EmailVerificationToken.generate(
        user.id,
        expiry_seconds=current_app.config['EMAIL_VERIFICATION_EXPIRY'],
    )
    db.session.commit()
    verify_url = url_for('auth.verify_email', token=token_record.token, _external=True)
    return send_async_email(
        'Verify your UniLink account',
        user.email,
        'emails/verify_email.html',
        user=user,
        verify_url=verify_url,
    )


def send_password_reset_email(user):
    PasswordResetToken.query.filter_by(user_id=user.id, used=False).delete()
    token_record = PasswordResetToken.generate(
        user.id,
        expiry_seconds=current_app.config['PASSWORD_RESET_EXPIRY'],
    )
    db.session.commit()
    reset_url = url_for('auth.reset_password', token=token_record.token, _external=True)
    return send_async_email(
        'Reset your UniLink password',
        user.email,
        'emails/reset_password.html',
        user=user,
        reset_url=reset_url,
    )


def register_user(username, email, password):
    user = User(
        username=username,
        email=email.lower(),
        role='user',
        is_verified=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def authenticate_user(login, password):
    """Authenticate user by email/username and password."""
    user = User.query.filter(
        (User.email == login.lower()) | (User.username == login)
    ).first()
    
    if not user or not user.check_password(password):
        return None

    if user.refresh_ban_status():
        db.session.commit()

    if not user.is_active:
        return None
    
    return user


def verify_email_token(token):
    record = EmailVerificationToken.query.filter_by(token=token).first()
    if not record or not record.is_valid():
        return None
    user = record.user
    user.is_verified = True
    EmailVerificationToken.query.filter_by(user_id=user.id).delete()
    db.session.commit()
    return user


def reset_password_with_token(token, new_password):
    record = PasswordResetToken.query.filter_by(token=token).first()
    if not record or not record.is_valid():
        return None
    user = record.user
    user.set_password(new_password)
    record.used = True
    db.session.commit()
    return user
