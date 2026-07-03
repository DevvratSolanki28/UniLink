import os

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required
from sqlalchemy import and_, or_

from app.extensions import db
from app.models import Community, Resource, ResourceDownload
from app.resources.forms import ResourceForm
from app.utils.decorators import verified_required
from app.utils.helpers import save_upload

resources_bp = Blueprint('resources', __name__)


def _keyword_filter(terms, *columns):
    return and_(*[
        or_(*[column.ilike(f'%{term}%') for column in columns])
        for term in terms
    ])


@resources_bp.route('/')
def list_resources():
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '')

    query = Resource.query.join(Community).filter(Community.is_banned == False)
    if q:
        terms = [term for term in q.split() if term]
        query = query.filter(
            _keyword_filter(
                terms,
                Resource.title,
                Resource.description,
                Resource.category,
                Resource.file_type,
                Community.name,
                Community.slug,
            )
        )
    if category:
        query = query.filter_by(category=category)

    resources = query.order_by(Resource.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    from app.models.resource import RESOURCE_CATEGORIES
    return render_template(
        'resources/list.html',
        resources=resources,
        q=q,
        category=category,
        categories=RESOURCE_CATEGORIES,
    )


@resources_bp.route('/upload/<slug>', methods=['GET', 'POST'])
@login_required
@verified_required
def upload(slug):
    community = Community.query.filter_by(slug=slug, is_banned=False).first_or_404()
    if not community.is_member(current_user):
        abort(403)

    form = ResourceForm()
    if form.validate_on_submit():
        filename = save_upload(
            form.file.data,
            current_app.config['RESOURCE_FOLDER'],
            current_app.config['ALLOWED_RESOURCE_EXTENSIONS'],
        )
        if not filename:
            flash('Invalid file type. Allowed: PDF, DOCX, PPTX, ZIP.', 'danger')
            return render_template('resources/upload.html', form=form, community=community)

        ext = filename.rsplit('.', 1)[1].lower()
        file_size = os.path.getsize(os.path.join(current_app.config['RESOURCE_FOLDER'], filename))

        resource = Resource(
            title=form.title.data,
            description=form.description.data,
            file_path=filename,
            file_type=ext,
            file_size=file_size,
            category=form.category.data,
            uploader_id=current_user.id,
            community_id=community.id,
        )
        db.session.add(resource)
        db.session.commit()
        flash('Resource uploaded!', 'success')
        return redirect(url_for('resources.view', resource_id=resource.id))
    return render_template('resources/upload.html', form=form, community=community)


@resources_bp.route('/<int:resource_id>')
def view(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    if resource.community.is_banned:
        abort(404)
    return render_template('resources/view.html', resource=resource)


@resources_bp.route('/<int:resource_id>/download')
def download(resource_id):
    resource = Resource.query.get_or_404(resource_id)
    if resource.community.is_banned:
        abort(404)
    resource.download_count += 1
    download = ResourceDownload(
        resource_id=resource.id,
        user_id=current_user.id if current_user.is_authenticated else None,
    )
    db.session.add(download)
    db.session.commit()
    return send_from_directory(
        current_app.config['RESOURCE_FOLDER'],
        resource.file_path,
        as_attachment=True,
        download_name=f'{resource.title}.{resource.file_type}',
    )
