from flask import Blueprint, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import and_, or_

from app.extensions import db
from app.models import Comment, Community, Post, Resource, SavedPost, User

main_bp = Blueprint('main', __name__)


def _build_feed(query, sort, page, per_page=20):
    if sort in ('hot', 'top'):
        posts = query.order_by(Post.created_at.desc()).limit(50).all()
        if sort == 'hot':
            posts.sort(
                key=lambda p: (p.score * 3) + (p.comment_count * 2),
                reverse=True,
            )
        else:
            posts.sort(key=lambda p: p.score, reverse=True)
        return posts

    return query.order_by(Post.created_at.desc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )


def _personalized_posts_query():
    joined_ids = [membership.community_id for membership in current_user.memberships.all()]
    followed_user_ids = [
        follow.followed_id for follow in current_user.following
        if follow.status == 'accepted'
    ]

    filters = []
    if joined_ids:
        filters.append(Post.community_id.in_(joined_ids))
    if followed_user_ids:
        filters.append(Post.author_id.in_(followed_user_ids))

    if not filters:
        return None

    return Post.query.join(Community).filter(
        Post.is_removed == False,
        Community.is_banned == False,
    ).filter(or_(*filters))


def _keyword_filter(terms, *columns):
    return and_(*[
        or_(*[column.ilike(f'%{term}%') for column in columns])
        for term in terms
    ])


@main_bp.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'hot')
    requested_feed = request.args.get('feed')
    if requested_feed not in ('home', 'all'):
        requested_feed = 'home' if current_user.is_authenticated else 'all'

    query = Post.query.join(Community).filter(
        Post.is_removed == False,
        Community.is_banned == False,
    )
    feed = requested_feed
    personalization_ready = False
    using_fallback_feed = False

    if current_user.is_authenticated and requested_feed == 'home':
        personalized_query = _personalized_posts_query()
        personalization_ready = personalized_query is not None
        if personalization_ready:
            query = personalized_query
        else:
            feed = 'all'
            using_fallback_feed = True

    posts = _build_feed(query, sort, page)

    trending_posts = Post.query.join(Community).filter(
        Post.is_removed == False,
        Community.is_banned == False,
    ).order_by(
        Post.created_at.desc()
    ).limit(10).all()
    trending_posts.sort(key=lambda p: (p.score * 3) + (p.comment_count * 2), reverse=True)
    trending_posts = trending_posts[:5]
    popular_communities = Community.query.filter_by(is_banned=False).order_by(Community.created_at.desc()).limit(8).all()
    recent_resources = Resource.query.join(Community).filter(Community.is_banned == False).order_by(Resource.created_at.desc()).limit(5).all()
    suggested_communities = Community.query.filter_by(is_banned=False).order_by(Community.created_at.desc()).limit(4).all()

    dashboard_stats = {
        'posts': Post.query.join(Community).filter(Post.is_removed == False, Community.is_banned == False).count(),
        'communities': Community.query.filter_by(is_banned=False).count(),
        'resources': Resource.query.join(Community).filter(Community.is_banned == False).count(),
        'comments': Comment.query.filter_by(is_removed=False).count(),
    }

    user_stats = {}
    if current_user.is_authenticated:
        user_stats = {
            'joined': current_user.memberships.count(),
            'posts': current_user.posts.filter_by(is_removed=False).count(),
            'saved': SavedPost.query.filter_by(user_id=current_user.id).count(),
            'resources': current_user.resources.count(),
        }

    return render_template(
        'main/index.html',
        posts=posts,
        sort=sort,
        feed=feed,
        requested_feed=requested_feed,
        personalization_ready=personalization_ready,
        using_fallback_feed=using_fallback_feed,
        trending_posts=trending_posts,
        popular_communities=popular_communities,
        recent_resources=recent_resources,
        suggested_communities=suggested_communities,
        dashboard_stats=dashboard_stats,
        user_stats=user_stats,
    )


@main_bp.route('/search')
def search():
    q = request.args.get('q', '').strip()
    if not q:
        return render_template('main/search.html', q='', results={})
    terms = [term for term in q.split() if term]

    users = User.query.filter(
        User.is_active == True,
        _keyword_filter(terms, User.username, User.bio),
    ).order_by(User.username.asc()).limit(15).all()

    communities = Community.query.filter(
        Community.is_banned == False,
        _keyword_filter(terms, Community.name, Community.slug, Community.description),
    ).order_by(Community.created_at.desc()).limit(15).all()

    posts = Post.query.join(Community).filter(
        Post.is_removed == False,
        Community.is_banned == False,
        _keyword_filter(terms, Post.title, Post.content, Post.flair, Post.post_type, Community.name, Community.slug),
    ).order_by(Post.created_at.desc()).limit(15).all()

    resources = Resource.query.join(Community).filter(
        Community.is_banned == False,
        _keyword_filter(terms, Resource.title, Resource.description, Resource.category, Resource.file_type, Community.name, Community.slug),
    ).order_by(Resource.created_at.desc()).limit(15).all()

    results = {
        'users': users,
        'communities': communities,
        'posts': posts,
        'resources': resources,
    }
    return render_template('main/search.html', q=q, results=results)


@main_bp.route('/saved')
@login_required
def saved_posts():
    page = request.args.get('page', 1, type=int)
    posts = Post.query.join(SavedPost, SavedPost.post_id == Post.id).filter(
        SavedPost.user_id == current_user.id,
        Post.is_removed == False,
    ).order_by(SavedPost.saved_at.desc()).paginate(
        page=page,
        per_page=20,
        error_out=False,
    )
    return render_template('main/saved.html', posts=posts)
