from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from app.communities.forms import CommunityForm
from app.extensions import db
from app.models import ChatRoom, Community, CommunityBan, CommunityMember, User
from app.services.notification_service import create_notification
from app.utils.decorators import verified_required
from app.utils.helpers import save_upload

communities_bp = Blueprint('communities', __name__)


@communities_bp.route('/banners/<filename>')
def banner_file(filename):
    return send_from_directory(current_app.config['BANNER_FOLDER'], filename)


@communities_bp.route('/')
def list_communities():
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '').strip()
    query = Community.query.filter_by(is_banned=False)
    if q:
        terms = [term for term in q.split() if term]
        for term in terms:
            like = f'%{term}%'
            query = query.filter(
                or_(
                    Community.name.ilike(like),
                    Community.slug.ilike(like),
                    Community.description.ilike(like),
                )
            )
    communities = query.order_by(Community.created_at.desc()).paginate(
        page=page,
        per_page=current_app.config['COMMUNITIES_PER_PAGE'],
        error_out=False,
    )
    return render_template('communities/list.html', communities=communities, q=q)


@communities_bp.route('/create', methods=['GET', 'POST'])
@login_required
@verified_required
def create():
    form = CommunityForm()
    if form.validate_on_submit():
        slug = Community.generate_slug(form.name.data)
        community = Community(
            name=form.name.data,
            slug=slug,
            description=form.description.data,
            creator_id=current_user.id,
            is_public=form.is_public.data,
        )
        if 'icon' in request.files:
            icon = save_upload(
                request.files['icon'],
                current_app.config['AVATAR_FOLDER'],
                current_app.config['ALLOWED_IMAGE_EXTENSIONS'],
            )
            if icon:
                community.icon_image = icon

        if 'banner' in request.files:
            banner = save_upload(
                request.files['banner'],
                current_app.config['BANNER_FOLDER'],
                current_app.config['ALLOWED_IMAGE_EXTENSIONS'],
            )
            if banner:
                community.banner_image = banner

        db.session.add(community)
        db.session.flush()

        membership = CommunityMember(
            user_id=current_user.id,
            community_id=community.id,
            role='member',
        )
        db.session.add(membership)

        chat_room = ChatRoom(community_id=community.id, name='general')
        db.session.add(chat_room)
        db.session.commit()

        flash(f'Community r/{community.slug} created!', 'success')
        return redirect(url_for('communities.view', slug=community.slug))
    return render_template('communities/create.html', form=form)


@communities_bp.route('/<slug>')
def view(slug):
    community = Community.query.filter_by(slug=slug, is_banned=False).first_or_404()
    page = request.args.get('page', 1, type=int)
    from app.models import Post, Resource
    posts = Post.query.filter_by(
        community_id=community.id, is_removed=False
    ).order_by(Post.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    resources = Resource.query.filter_by(community_id=community.id).order_by(
        Resource.created_at.desc()
    ).limit(5).all()
    members = CommunityMember.query.filter_by(community_id=community.id).order_by(
        CommunityMember.joined_at.desc()
    ).all()
    is_member = community.is_member(current_user)
    return render_template(
        'communities/view.html',
        community=community,
        posts=posts,
        resources=resources,
        members=members,
        is_member=is_member,
    )


@communities_bp.route('/<slug>/edit', methods=['GET', 'POST'])
@login_required
def edit(slug):
    community = Community.query.filter_by(slug=slug, is_banned=False).first_or_404()
    if community.creator_id != current_user.id and not current_user.is_admin:
        abort(403)

    form = CommunityForm(obj=community)
    if form.validate_on_submit():
        community.name = form.name.data
        community.description = form.description.data
        community.is_public = form.is_public.data

        if 'icon' in request.files:
            icon = save_upload(
                request.files['icon'],
                current_app.config['AVATAR_FOLDER'],
                current_app.config['ALLOWED_IMAGE_EXTENSIONS'],
            )
            if icon:
                community.icon_image = icon

        if 'banner' in request.files:
            banner = save_upload(
                request.files['banner'],
                current_app.config['BANNER_FOLDER'],
                current_app.config['ALLOWED_IMAGE_EXTENSIONS'],
            )
            if banner:
                community.banner_image = banner

        db.session.commit()
        flash(f'r/{community.slug} updated.', 'success')
        return redirect(url_for('communities.view', slug=community.slug))

    return render_template('communities/edit.html', form=form, community=community)


@communities_bp.route('/<slug>/join', methods=['POST'])
@login_required
@verified_required
def join(slug):
    community = Community.query.filter_by(slug=slug, is_banned=False).first_or_404()
    ban = CommunityBan.query.filter_by(
        user_id=current_user.id, community_id=community.id
    ).first()
    if ban and ban.is_active():
        flash('You are banned from this community.', 'danger')
        return redirect(url_for('communities.view', slug=slug))

    if community.is_member(current_user):
        flash('You are already a member.', 'info')
        return redirect(url_for('communities.view', slug=slug))

    membership = CommunityMember(user_id=current_user.id, community_id=community.id)
    db.session.add(membership)
    db.session.commit()
    flash(f'Joined r/{community.slug}!', 'success')
    return redirect(url_for('communities.view', slug=slug))


@communities_bp.route('/<slug>/leave', methods=['POST'])
@login_required
def leave(slug):
    community = Community.query.filter_by(slug=slug, is_banned=False).first_or_404()
    membership = CommunityMember.query.filter_by(
        user_id=current_user.id, community_id=community.id
    ).first()
    if membership:
        if community.creator_id == current_user.id:
            flash('Community creators cannot leave their community.', 'warning')
        else:
            db.session.delete(membership)
            db.session.commit()
            flash(f'Left r/{community.slug}.', 'info')
    return redirect(url_for('communities.view', slug=slug))


@communities_bp.route('/<slug>/ban/<int:user_id>', methods=['POST'])
@login_required
def ban_user(slug, user_id):
    community = Community.query.filter_by(slug=slug, is_banned=False).first_or_404()
    if not current_user.is_admin:
        abort(403)

    target = db.session.get(User, user_id)
    if not target or target.is_admin:
        flash('Cannot ban this user.', 'danger')
        return redirect(url_for('communities.view', slug=slug))

    reason = request.form.get('reason', 'Violation of community rules')
    ban = CommunityBan.query.filter_by(user_id=user_id, community_id=community.id).first()
    if not ban:
        ban = CommunityBan(
            user_id=user_id,
            community_id=community.id,
            banned_by_id=current_user.id,
            reason=reason,
        )
        db.session.add(ban)

    membership = CommunityMember.query.filter_by(user_id=user_id, community_id=community.id).first()
    if membership:
        db.session.delete(membership)

    create_notification(
        user_id=user_id,
        title='Community Ban',
        message=f'You have been banned from r/{community.slug}: {reason}',
        notification_type='ban',
    )
    db.session.commit()
    flash(f'User {target.username} has been banned.', 'success')
    return redirect(url_for('communities.view', slug=slug))
