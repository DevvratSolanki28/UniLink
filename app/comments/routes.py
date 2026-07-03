from flask import Blueprint, abort, flash, redirect, request, url_for
from flask_login import current_user, login_required

from app.comments.forms import CommentForm
from app.extensions import db
from app.models import Comment, CommentVote, Post
from app.services.notification_service import create_notification, notify_mention
from app.utils.decorators import verified_required
from app.utils.helpers import sanitize_html

comments_bp = Blueprint('comments', __name__)


@comments_bp.route('/post/<int:post_id>', methods=['POST'])
@login_required
@verified_required
def create(post_id):
    post = Post.query.get_or_404(post_id)
    form = CommentForm()
    if form.validate_on_submit():
        parent_id = request.form.get('parent_id', type=int)
        comment = Comment(
            content=sanitize_html(form.content.data),
            post_id=post.id,
            author_id=current_user.id,
            parent_comment_id=parent_id,
        )
        db.session.add(comment)
        db.session.commit()

        if post.author_id != current_user.id:
            post_label = 'question' if post.post_type == 'question' else 'post'
            create_notification(
                user_id=post.author_id,
                title=f'New reply on your {post_label}',
                message=f'{current_user.display_name} replied to your {post_label} "{post.title}"',
                notification_type='comment',
                link=url_for('posts.view', post_id=post.id),
            )
            db.session.commit()

        if parent_id:
            parent = Comment.query.get(parent_id)
            if parent and parent.author_id not in (current_user.id, post.author_id):
                create_notification(
                    user_id=parent.author_id,
                    title='New reply to your comment',
                    message=f'{current_user.display_name} replied in "{post.title}"',
                    notification_type='comment',
                    link=url_for('posts.view', post_id=post.id),
                )
                db.session.commit()

        notify_mention(form.content.data, current_user, post)
        flash('Comment posted!', 'success')
    return redirect(url_for('posts.view', post_id=post_id))


@comments_bp.route('/<int:comment_id>/edit', methods=['POST'])
@login_required
def edit(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    if comment.author_id != current_user.id:
        abort(403)
    content = request.form.get('content', '').strip()
    if content:
        comment.content = sanitize_html(content)
        db.session.commit()
        flash('Comment updated!', 'success')
    return redirect(url_for('posts.view', post_id=comment.post_id))


@comments_bp.route('/<int:comment_id>/delete', methods=['POST'])
@login_required
def delete(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    if comment.author_id != current_user.id and not current_user.can_moderate(comment.post.community):
        abort(403)
    post_id = comment.post_id
    if current_user.can_moderate(comment.post.community) and comment.author_id != current_user.id:
        comment.is_removed = True
        comment.content = '[removed by admin]'
    else:
        db.session.delete(comment)
    db.session.commit()
    flash('Comment deleted.', 'info')
    return redirect(url_for('posts.view', post_id=post_id))


@comments_bp.route('/<int:comment_id>/vote', methods=['POST'])
@login_required
@verified_required
def vote(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    vote_type = request.form.get('vote_type', type=int)
    if vote_type not in (1, -1):
        abort(400)

    existing = CommentVote.query.filter_by(
        user_id=current_user.id, comment_id=comment.id
    ).first()
    if existing:
        if existing.vote_type == vote_type:
            db.session.delete(existing)
        else:
            existing.vote_type = vote_type
    else:
        db.session.add(CommentVote(
            user_id=current_user.id, comment_id=comment.id, vote_type=vote_type
        ))
    db.session.commit()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        from flask import jsonify
        return jsonify({'score': comment.score, 'user_vote': comment.user_vote(current_user)})
    return redirect(url_for('posts.view', post_id=comment.post_id))
