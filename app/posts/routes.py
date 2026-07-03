from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Community, CommunityBan, CommunityMember, Message, PollOption, PollVote, Post, PostVote, Report, SavedPost, User, UserFollow
from app.posts.forms import PostForm, ReportForm
from app.services.notification_service import notify_mention
from app.utils.decorators import verified_required
from app.utils.helpers import sanitize_html, save_upload

posts_bp = Blueprint('posts', __name__)


def _poll_options_from_text(text):
    seen = set()
    options = []
    for line in (text or '').splitlines():
        option = line.strip()
        key = option.lower()
        if option and key not in seen:
            seen.add(key)
            options.append(option)
    return options


def _sync_poll_options(post, options):
    post.poll_options.delete()
    for position, option in enumerate(options):
        db.session.add(PollOption(post=post, text=option, position=position))


@posts_bp.route('/images/<filename>')
def image_file(filename):
    return send_from_directory(current_app.config['POST_IMAGE_FOLDER'], filename)


@posts_bp.route('/create/<slug>', methods=['GET', 'POST'])
@login_required
@verified_required
def create(slug):
    community = Community.query.filter_by(slug=slug, is_banned=False).first_or_404()
    if not community.is_member(current_user):
        flash('Join the community before posting.', 'warning')
        return redirect(url_for('communities.view', slug=slug))

    ban = CommunityBan.query.filter_by(
        user_id=current_user.id, community_id=community.id
    ).first()
    if ban and ban.is_active():
        flash('You are banned from this community.', 'danger')
        return redirect(url_for('communities.view', slug=slug))

    form = PostForm()
    if form.validate_on_submit():
        image_filename = save_upload(
            form.image.data,
            current_app.config['POST_IMAGE_FOLDER'],
            current_app.config['ALLOWED_IMAGE_EXTENSIONS'],
        )
        post = Post(
            title=form.title.data,
            content=sanitize_html(form.content.data),
            post_type=form.post_type.data,
            poll_allows_multiple=form.poll_allows_multiple.data if form.post_type.data == 'poll' else False,
            image_filename=image_filename or '',
            author_id=current_user.id,
            community_id=community.id,
            anonymous=form.anonymous.data,
        )
        db.session.add(post)
        db.session.flush()
        if post.post_type == 'poll':
            _sync_poll_options(post, _poll_options_from_text(form.poll_options.data))
        db.session.commit()
        notify_mention(form.content.data, current_user, post)
        flash('Post published!', 'success')
        return redirect(url_for('posts.view', post_id=post.id))
    return render_template('posts/create.html', form=form, community=community)


@posts_bp.route('/<int:post_id>')
def view(post_id):
    post = Post.query.get_or_404(post_id)
    if post.community.is_banned:
        abort(404)
    if post.is_removed and not (current_user.is_authenticated and current_user.can_moderate(post.community)):
        abort(404)
    report_form = ReportForm()
    return render_template('posts/view.html', post=post, report_form=report_form)


@posts_bp.route('/<int:post_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(post_id):
    post = Post.query.get_or_404(post_id)
    if post.author_id != current_user.id and not current_user.can_moderate(post.community):
        abort(403)

    form = PostForm(obj=post)
    if request.method == 'GET' and post.post_type == 'poll':
        form.poll_options.data = '\n'.join(option.text for option in post.poll_options.all())
    if form.validate_on_submit():
        post.title = form.title.data
        post.content = sanitize_html(form.content.data)
        post.post_type = form.post_type.data
        post.poll_allows_multiple = form.poll_allows_multiple.data if form.post_type.data == 'poll' else False
        post.anonymous = form.anonymous.data
        if post.post_type == 'poll':
            _sync_poll_options(post, _poll_options_from_text(form.poll_options.data))
        else:
            post.poll_options.delete()
        db.session.commit()
        flash('Post updated!', 'success')
        return redirect(url_for('posts.view', post_id=post.id))
    return render_template('posts/edit.html', form=form, post=post)


@posts_bp.route('/<int:post_id>/delete', methods=['POST'])
@login_required
def delete(post_id):
    post = Post.query.get_or_404(post_id)
    if post.author_id != current_user.id and not current_user.can_moderate(post.community):
        abort(403)
    slug = post.community.slug
    db.session.delete(post)
    db.session.commit()
    flash('Post deleted.', 'info')
    return redirect(url_for('communities.view', slug=slug))


@posts_bp.route('/<int:post_id>/vote', methods=['POST'])
@login_required
@verified_required
def vote(post_id):
    post = Post.query.get_or_404(post_id)
    if post.community.is_banned:
        abort(404)
    vote_type = request.form.get('vote_type', type=int)
    if vote_type not in (1, -1):
        abort(400)

    existing = PostVote.query.filter_by(user_id=current_user.id, post_id=post.id).first()
    if existing:
        if existing.vote_type == vote_type:
            db.session.delete(existing)
        else:
            existing.vote_type = vote_type
    else:
        db.session.add(PostVote(user_id=current_user.id, post_id=post.id, vote_type=vote_type))
    db.session.commit()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        from flask import jsonify
        return jsonify({'score': post.score, 'user_vote': post.user_vote(current_user)})
    return redirect(url_for('posts.view', post_id=post.id))


@posts_bp.route('/<int:post_id>/poll-vote', methods=['POST'])
@login_required
@verified_required
def poll_vote(post_id):
    post = Post.query.get_or_404(post_id)
    if post.community.is_banned:
        abort(404)
    if post.post_type != 'poll' or post.is_locked:
        abort(400)

    option_ids = [
        int(option_id)
        for option_id in request.form.getlist('option_id')
        if option_id.isdigit()
    ]
    if not option_ids:
        flash('Choose at least one poll option.', 'warning')
        return redirect(url_for('posts.view', post_id=post.id))

    valid_options = {
        option.id: option
        for option in post.poll_options.all()
    }
    selected_ids = [option_id for option_id in option_ids if option_id in valid_options]
    if not selected_ids:
        abort(400)

    if post.poll_allows_multiple:
        for option in valid_options.values():
            PollVote.query.filter_by(user_id=current_user.id, option_id=option.id).delete()
        for option_id in selected_ids:
            db.session.add(PollVote(user_id=current_user.id, option_id=option_id))
        flash('Poll choices updated.', 'success')
    else:
        for option in valid_options.values():
            PollVote.query.filter_by(user_id=current_user.id, option_id=option.id).delete()
        db.session.add(PollVote(user_id=current_user.id, option_id=selected_ids[0]))
        flash('Poll vote saved.', 'success')

    db.session.commit()
    return redirect(url_for('posts.view', post_id=post.id))


@posts_bp.route('/<int:post_id>/save', methods=['POST'])
@login_required
@verified_required
def save(post_id):
    post = Post.query.get_or_404(post_id)
    if post.community.is_banned:
        abort(404)
    existing = SavedPost.query.filter_by(user_id=current_user.id, post_id=post.id).first()
    if existing:
        db.session.delete(existing)
        flash('Post unsaved.', 'info')
    else:
        db.session.add(SavedPost(user_id=current_user.id, post_id=post.id))
        flash('Post saved!', 'success')
    db.session.commit()
    return redirect(request.referrer or url_for('posts.view', post_id=post.id))


@posts_bp.route('/<int:post_id>/share', methods=['POST'])
@login_required
def share(post_id):
    post = Post.query.get_or_404(post_id)
    if post.community.is_banned or post.is_removed:
        abort(404)

    friend_id = request.form.get('friend_id', type=int)
    friend = db.session.get(User, friend_id) if friend_id else None
    follows_friend = friend and UserFollow.query.filter_by(
        follower_id=current_user.id,
        followed_id=friend.id,
        status='accepted',
    ).first()
    if not friend or friend.id == current_user.id or not follows_friend:
        flash('Choose someone you follow to share this post with.', 'warning')
        return redirect(request.referrer or url_for('posts.view', post_id=post.id))

    link = url_for('posts.view', post_id=post.id, _external=True)
    content = f'Shared a post: {post.title}\n{link}'
    db.session.add(Message(sender_id=current_user.id, receiver_id=friend.id, content=content))
    db.session.commit()
    flash(f'Shared with {friend.display_name}.', 'success')
    return redirect(request.referrer or url_for('posts.view', post_id=post.id))


@posts_bp.route('/<int:post_id>/report', methods=['POST'])
@login_required
def report(post_id):
    post = Post.query.get_or_404(post_id)
    if post.community.is_banned:
        abort(404)
    form = ReportForm()
    if form.validate_on_submit():
        report = Report(
            reporter_id=current_user.id,
            target_type='post',
            target_id=post.id,
            reason=form.reason.data,
        )
        db.session.add(report)
        db.session.commit()
        flash('Report submitted. Admins will review it.', 'success')
    return redirect(url_for('posts.view', post_id=post.id))


@posts_bp.route('/<int:post_id>/remove', methods=['POST'])
@login_required
def remove(post_id):
    post = Post.query.get_or_404(post_id)
    if not current_user.can_moderate(post.community):
        abort(403)
    post.is_removed = True
    db.session.commit()
    flash('Post removed by admin.', 'success')
    return redirect(url_for('communities.view', slug=post.community.slug))
