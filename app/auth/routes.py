import os
from datetime import datetime, timezone

from flask import Response, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth.forms import (
    ForgotPasswordForm,
    LoginForm,
    ProfileForm,
    RegistrationForm,
    ResetPasswordForm,
)
from app.auth.services import (
    authenticate_user,
    register_user,
    reset_password_with_token,
    send_password_reset_email,
    send_verification_email,
    verify_email_token,
)
from app.extensions import db, limiter
from app.models import User
from app.utils.decorators import verified_required
from app.utils.helpers import save_upload
from werkzeug.security import safe_join

from flask import Blueprint

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/avatars/<filename>')
def avatar_file(filename):
    avatar_path = safe_join(current_app.config['AVATAR_FOLDER'], filename)
    if not filename or avatar_path is None or not os.path.isfile(avatar_path):
        return Response(
            """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ff4500"/><stop offset="1" stop-color="#5b6fd8"/></linearGradient></defs>
<rect width="240" height="240" rx="120" fill="url(#g)"/>
<text x="120" y="140" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="82" font-weight="800" fill="#fff">UL</text>
</svg>""",
            mimetype='image/svg+xml',
        )
    return send_from_directory(current_app.config['AVATAR_FOLDER'], filename)


@auth_bp.route('/register', methods=['GET', 'POST'])
@limiter.limit('10 per hour')
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = RegistrationForm()
    if form.validate_on_submit():
        register_user(form.username.data, form.email.data, form.password.data)
        flash('Account created! You can use UniLink right away.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html', form=form)


@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit('20 per hour')
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = LoginForm()
    if form.validate_on_submit():
        user = authenticate_user(form.login.data, form.password.data)
        if user:
            login_user(user, remember=form.remember_me.data)
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('main.index')
            flash(f'Welcome back, {user.display_name}!', 'success')
            return redirect(next_page)
        flash('Invalid username/email or password.', 'danger')
    return render_template('auth/login.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/verify/<token>')
def verify_email(token):
    user = verify_email_token(token)
    if user:
        flash('Your email has been verified! You can now use all features.', 'success')
    else:
        flash('Invalid or expired verification link.', 'danger')
    return redirect(url_for('auth.login'))


@auth_bp.route('/resend-verification')
@login_required
def resend_verification():
    if current_user.is_verified:
        flash('Your email is already verified.', 'info')
        return redirect(url_for('main.index'))
    send_verification_email(current_user)
    flash('Verification email sent!', 'success')
    return redirect(url_for('main.index'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
@limiter.limit('5 per hour')
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user:
            send_password_reset_email(user)
        flash('If that email exists, a reset link has been sent.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/forgot_password.html', form=form)


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user = reset_password_with_token(token, form.password.data)
        if user:
            flash('Password reset successful! You can now log in.', 'success')
            return redirect(url_for('auth.login'))
        flash('Invalid or expired reset link.', 'danger')
    return render_template('auth/reset_password.html', form=form)


@auth_bp.route('/profile/<username>')
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    from app.models import Post, UserFollow

    can_view_private = True
    posts = Post.query.filter_by(author_id=user.id, is_removed=False).order_by(
        Post.created_at.desc()
    ).limit(10).all()

    follow_status = None
    if current_user.is_authenticated and current_user.id != user.id:
        follow = UserFollow.query.filter_by(
            follower_id=current_user.id,
            followed_id=user.id,
        ).first()
        follow_status = 'accepted' if follow else None

    return render_template(
        'auth/profile.html',
        profile_user=user,
        posts=posts,
        can_view_private=can_view_private,
        follow_status=follow_status,
        follower_count=UserFollow.query.filter_by(followed_id=user.id, status='accepted').count(),
        following_count=UserFollow.query.filter_by(follower_id=user.id, status='accepted').count(),
        community_count=user.memberships.count(),
    )


@auth_bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.bio = form.bio.data
        if 'avatar' in request.files:
            avatar = save_upload(
                request.files['avatar'],
                current_app.config['AVATAR_FOLDER'],
                current_app.config['ALLOWED_IMAGE_EXTENSIONS'],
            )
            if avatar:
                current_user.avatar = avatar
        db.session.commit()
        flash('Profile updated!', 'success')
        return redirect(url_for('auth.profile', username=current_user.username))
    return render_template('auth/edit_profile.html', form=form)


@auth_bp.route('/follow/<username>', methods=['POST'])
@login_required
@verified_required
def follow_user(username):
    from app.models import UserFollow
    user = User.query.filter_by(username=username).first_or_404()
    if user.id == current_user.id:
        flash('You cannot follow yourself.', 'warning')
        return redirect(url_for('auth.profile', username=username))

    existing = UserFollow.query.filter_by(
        follower_id=current_user.id, followed_id=user.id
    ).first()
    if existing:
        db.session.delete(existing)
        flash(f'Unfollowed {user.display_name}.', 'info')
    else:
        follow = UserFollow(
            follower_id=current_user.id,
            followed_id=user.id,
            status='accepted',
            accepted_at=datetime.now(timezone.utc),
        )
        db.session.add(follow)
        flash(f'Following {user.display_name}.', 'success')
    db.session.commit()
    return redirect(url_for('auth.profile', username=username))


@auth_bp.route('/friends')
@login_required
def friends():
    from app.models import UserFollow
    followers = UserFollow.query.filter_by(
        followed_id=current_user.id,
        status='accepted',
    ).order_by(UserFollow.accepted_at.desc()).all()
    following = UserFollow.query.filter_by(
        follower_id=current_user.id,
        status='accepted',
    ).order_by(UserFollow.accepted_at.desc()).all()
    return render_template(
        'auth/friends.html',
        followers=followers,
        following=following,
    )


@auth_bp.route('/friends/<int:follow_id>/respond', methods=['POST'])
@login_required
def respond_follow_request(follow_id):
    from app.models import UserFollow
    follow = UserFollow.query.get_or_404(follow_id)
    if follow.followed_id != current_user.id:
        return redirect(url_for('auth.friends'))

    action = request.form.get('action')
    if action == 'accept':
        follow.status = 'accepted'
        follow.accepted_at = datetime.now(timezone.utc)
        flash('Follow request accepted.', 'success')
    else:
        db.session.delete(follow)
        flash('Follow request declined.', 'info')
    db.session.commit()
    return redirect(url_for('auth.friends'))

