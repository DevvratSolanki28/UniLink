from datetime import datetime, timedelta, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from app.extensions import db
from app.models import (
    ChatMessage,
    Comment,
    Community,
    CommunityBan,
    CommunityFollow,
    Notification,
    Post,
    Report,
    Resource,
    User,
)
from app.utils.decorators import admin_required

admin_bp = Blueprint('admin', __name__)


def _recent_activity(limit=25):
    items = []
    for post in Post.query.order_by(Post.created_at.desc()).limit(12).all():
        items.append({
            'time': post.created_at,
            'type': 'Post',
            'title': post.title,
            'meta': f'{post.author.display_name} in r/{post.community.slug}',
            'url': url_for('posts.view', post_id=post.id),
        })
    for comment in Comment.query.order_by(Comment.created_at.desc()).limit(12).all():
        items.append({
            'time': comment.created_at,
            'type': 'Comment',
            'title': comment.content[:90],
            'meta': f'{comment.author.display_name} on post #{comment.post_id}',
            'url': url_for('posts.view', post_id=comment.post_id),
        })
    for user in User.query.order_by(User.created_at.desc()).limit(8).all():
        items.append({
            'time': user.created_at,
            'type': 'User',
            'title': f'{user.display_name} joined',
            'meta': user.email,
            'url': url_for('auth.profile', username=user.username),
        })
    for community in Community.query.order_by(Community.created_at.desc()).limit(8).all():
        items.append({
            'time': community.created_at,
            'type': 'Community',
            'title': f'r/{community.slug}',
            'meta': community.description[:90],
            'url': url_for('communities.view', slug=community.slug) if not community.is_banned else url_for('admin.communities'),
        })
    for report in Report.query.order_by(Report.created_at.desc()).limit(8).all():
        items.append({
            'time': report.created_at,
            'type': 'Report',
            'title': f'{report.target_type} #{report.target_id}',
            'meta': report.reason[:90],
            'url': url_for('admin.reports', status=report.status),
        })
    return sorted(items, key=lambda item: item['time'], reverse=True)[:limit]


@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    for user in User.query.filter(User.is_active == False, User.banned_until.isnot(None)).all():
        user.refresh_ban_status()
    db.session.commit()

    stats = {
        'users': User.query.count(),
        'active_users': User.query.filter_by(is_active=True).count(),
        'banned_users': User.query.filter_by(is_active=False).count(),
        'communities': Community.query.count(),
        'banned_communities': Community.query.filter_by(is_banned=True).count(),
        'posts': Post.query.count(),
        'removed_posts': Post.query.filter_by(is_removed=True).count(),
        'comments': Comment.query.count(),
        'resources': Resource.query.count(),
        'notifications': Notification.query.count(),
        'chat_messages': ChatMessage.query.count(),
        'pending_reports': Report.query.filter_by(status='pending').count(),
    }
    recent_reports = Report.query.filter_by(status='pending').order_by(
        Report.created_at.desc()
    ).limit(10).all()
    return render_template(
        'admin/dashboard.html',
        stats=stats,
        reports=recent_reports,
        activities=_recent_activity(),
    )


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    for user in User.query.filter(User.is_active == False, User.banned_until.isnot(None)).all():
        user.refresh_ban_status()
    db.session.commit()
    page = request.args.get('page', 1, type=int)
    users = User.query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=30, error_out=False
    )
    return render_template('admin/users.html', users=users)


@admin_bp.route('/users/<int:user_id>/role', methods=['POST'])
@login_required
@admin_required
def change_role(user_id):
    user = User.query.get_or_404(user_id)
    new_role = request.form.get('role')
    if new_role in ('user', 'admin'):
        user.role = new_role
        db.session.commit()
        flash(f'Role updated for {user.display_name}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/toggle-active', methods=['POST'])
@login_required
@admin_required
def toggle_active(user_id):
    user = User.query.get_or_404(user_id)
    if user.id != current_user.id:
        if user.is_active:
            reason = request.form.get('reason') or 'Temporarily banned by admin.'
            user.apply_temporary_ban(datetime.now(timezone.utc) + timedelta(days=2), reason)
            status = 'banned for 2 days'
        else:
            user.clear_ban()
            status = 'unbanned'
        db.session.commit()
        flash(f'User {user.display_name} {status}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/ban', methods=['POST'])
@login_required
@admin_required
def ban_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot ban your own admin account.', 'warning')
        return redirect(url_for('admin.users'))

    reason = request.form.get('reason') or 'Platform ban from admin panel.'
    duration = request.form.get('duration', 'permanent')
    if duration == 'permanent':
        user.is_active = False
        user.banned_until = None
        user.ban_reason = reason
        status = 'permanently banned'
    else:
        days = request.form.get('days', type=int) or 2
        days = max(1, min(days, 365))
        user.apply_temporary_ban(datetime.now(timezone.utc) + timedelta(days=days), reason)
        status = f'banned for {days} day{"s" if days != 1 else ""}'

    db.session.commit()
    flash(f'User {user.display_name} {status}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/unban', methods=['POST'])
@login_required
@admin_required
def unban_user(user_id):
    user = User.query.get_or_404(user_id)
    user.clear_ban()
    db.session.commit()
    flash(f'User {user.display_name} unbanned.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/communities')
@login_required
@admin_required
def communities():
    page = request.args.get('page', 1, type=int)
    communities = Community.query.order_by(Community.created_at.desc()).paginate(
        page=page, per_page=30, error_out=False
    )
    return render_template('admin/communities.html', communities=communities)


@admin_bp.route('/posts')
@login_required
@admin_required
def posts():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    query = Post.query
    if status == 'removed':
        query = query.filter_by(is_removed=True)
    elif status == 'active':
        query = query.filter_by(is_removed=False)
    posts = query.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=30, error_out=False
    )
    return render_template('admin/posts.html', posts=posts, status=status)


@admin_bp.route('/posts/<int:post_id>/remove', methods=['POST'])
@login_required
@admin_required
def remove_post(post_id):
    post = Post.query.get_or_404(post_id)
    post.is_removed = True
    db.session.commit()
    flash(f'Post "{post.title[:60]}" removed.', 'success')
    return redirect(request.referrer or url_for('admin.posts'))


@admin_bp.route('/posts/<int:post_id>/restore', methods=['POST'])
@login_required
@admin_required
def restore_post(post_id):
    post = Post.query.get_or_404(post_id)
    post.is_removed = False
    db.session.commit()
    flash(f'Post "{post.title[:60]}" restored.', 'success')
    return redirect(request.referrer or url_for('admin.posts'))


@admin_bp.route('/posts/<int:post_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    flash('Post permanently deleted.', 'info')
    return redirect(request.referrer or url_for('admin.posts'))


@admin_bp.route('/communities/<int:community_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_community(community_id):
    community = Community.query.get_or_404(community_id)
    CommunityFollow.query.filter_by(community_id=community.id).delete(synchronize_session=False)
    CommunityBan.query.filter_by(community_id=community.id).delete(synchronize_session=False)
    Report.query.filter_by(target_type='community', target_id=community.id).delete(synchronize_session=False)
    db.session.delete(community)
    db.session.commit()
    flash(f'Community {community.name} deleted.', 'success')
    return redirect(url_for('admin.communities'))


@admin_bp.route('/communities/<int:community_id>/toggle-ban', methods=['POST'])
@login_required
@admin_required
def toggle_community_ban(community_id):
    community = Community.query.get_or_404(community_id)
    community.is_banned = not community.is_banned
    if community.is_banned:
        community.banned_reason = request.form.get('reason', 'Marked inappropriate by admin.')
        community.banned_at = datetime.now(timezone.utc)
        status = 'banned'
    else:
        community.banned_reason = ''
        community.banned_at = None
        status = 'unbanned'
    db.session.commit()
    flash(f'Community {community.name} {status}.', 'success')
    return redirect(url_for('admin.communities'))


@admin_bp.route('/reports')
@login_required
@admin_required
def reports():
    status = request.args.get('status', 'pending')
    reports = Report.query.filter_by(status=status).order_by(
        Report.created_at.desc()
    ).all()
    return render_template('admin/reports.html', reports=reports, status=status)


@admin_bp.route('/reports/<int:report_id>/resolve', methods=['POST'])
@login_required
@admin_required
def resolve_report(report_id):
    report = Report.query.get_or_404(report_id)
    action = request.form.get('action', 'resolved')
    report.status = action
    report.reviewed_by_id = current_user.id
    report.resolved_at = datetime.now(timezone.utc)
    db.session.commit()
    flash(f'Report marked as {action}.', 'success')
    return redirect(url_for('admin.reports'))

@admin_bp.route('/statistics')
@login_required
@admin_required
def statistics():
    from app.models import Comment, Message, Resource
    stats = {
        'total_users': User.query.count(),
        'verified_users': User.query.filter_by(is_verified=True).count(),
        'total_communities': Community.query.count(),
        'total_posts': Post.query.count(),
        'total_comments': Comment.query.count(),
        'total_resources': Resource.query.count(),
        'total_messages': Message.query.count(),
        'posts_by_type': db.session.query(
            Post.post_type, func.count(Post.id)
        ).group_by(Post.post_type).all(),
        'reports_by_status': db.session.query(
            Report.status, func.count(Report.id)
        ).group_by(Report.status).all(),
    }
    return render_template('admin/statistics.html', stats=stats)
