from functools import wraps

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_user, logout_user

from app.auth.services import authenticate_user, register_user
from app.extensions import db
from app.models import ChatMessage, ChatRoom, Comment, Community, CommunityMember, Post, PostVote, User

api_bp = Blueprint('api', __name__)


def api_login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated


def user_to_dict(user):
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'bio': user.bio,
        'reputation': user.reputation,
        'role': user.role,
        'avatar': user.avatar,
        'created_at': user.created_at.isoformat(),
    }


def post_to_dict(post, include_content=True):
    data = {
        'id': post.id,
        'title': post.title,
        'post_type': post.post_type,
        'author': post.display_author(),
        'community': post.community.slug,
        'score': post.score,
        'comment_count': post.comment_count,
        'created_at': post.created_at.isoformat(),
        'updated_at': post.updated_at.isoformat(),
    }
    if include_content:
        data['content'] = post.content
    return data


def community_to_dict(community):
    return {
        'id': community.id,
        'name': community.name,
        'slug': community.slug,
        'description': community.description,
        'member_count': community.member_count,
        'creator_id': community.creator_id,
        'created_at': community.created_at.isoformat(),
    }


# --- Auth ---

@api_bp.route('/auth/register', methods=['POST'])
def api_register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400
    required = ('username', 'email', 'password')
    if not all(k in data for k in required):
        return jsonify({'error': 'Missing required fields'}), 400
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username taken'}), 409
    if User.query.filter_by(email=data['email'].lower()).first():
        return jsonify({'error': 'Email taken'}), 409
    user = register_user(data['username'], data['email'], data['password'])
    return jsonify({'message': 'Registration successful', 'user': user_to_dict(user)}), 201


@api_bp.route('/auth/login', methods=['POST'])
def api_login():
    data = request.get_json()
    if not data or 'login' not in data or 'password' not in data:
        return jsonify({'error': 'login and password required'}), 400
    user = authenticate_user(data['login'], data['password'])
    if not user:
        return jsonify({'error': 'Invalid credentials'}), 401
    login_user(user, remember=data.get('remember', False))
    return jsonify({'message': 'Login successful', 'user': user_to_dict(user)})


@api_bp.route('/auth/logout', methods=['POST'])
@api_login_required
def api_logout():
    logout_user()
    return jsonify({'message': 'Logged out'})


@api_bp.route('/auth/me')
@api_login_required
def api_me():
    return jsonify({'user': user_to_dict(current_user)})


# --- Posts ---

@api_bp.route('/posts')
def api_posts():
    page = request.args.get('page', 1, type=int)
    community_slug = request.args.get('community')
    query = Post.query.filter_by(is_removed=False)
    if community_slug:
        community = Community.query.filter_by(slug=community_slug).first()
        if community:
            query = query.filter_by(community_id=community.id)
    posts = query.order_by(Post.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return jsonify({
        'posts': [post_to_dict(p, include_content=False) for p in posts.items],
        'page': posts.page,
        'pages': posts.pages,
        'total': posts.total,
    })


@api_bp.route('/posts/<int:post_id>')
def api_post_detail(post_id):
    post = Post.query.get_or_404(post_id)
    if post.is_removed:
        return jsonify({'error': 'Post not found'}), 404
    comments = Comment.query.filter_by(post_id=post.id, is_removed=False).all()
    return jsonify({
        'post': post_to_dict(post),
        'comments': [{
            'id': c.id,
            'content': c.content,
            'author': c.author.username,
            'parent_id': c.parent_comment_id,
            'score': c.score,
            'created_at': c.created_at.isoformat(),
        } for c in comments],
    })


@api_bp.route('/posts/<int:post_id>/vote', methods=['POST'])
@api_login_required
def api_vote_post(post_id):
    post = Post.query.get_or_404(post_id)
    data = request.get_json() or {}
    vote_type = data.get('vote_type')
    if vote_type not in (1, -1):
        return jsonify({'error': 'vote_type must be 1 or -1'}), 400
    existing = PostVote.query.filter_by(user_id=current_user.id, post_id=post.id).first()
    if existing:
        if existing.vote_type == vote_type:
            db.session.delete(existing)
        else:
            existing.vote_type = vote_type
    else:
        db.session.add(PostVote(user_id=current_user.id, post_id=post.id, vote_type=vote_type))
    db.session.commit()
    return jsonify({'score': post.score, 'user_vote': post.user_vote(current_user)})


# --- Communities ---

@api_bp.route('/communities')
def api_communities():
    page = request.args.get('page', 1, type=int)
    communities = Community.query.order_by(Community.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return jsonify({
        'communities': [community_to_dict(c) for c in communities.items],
        'page': communities.page,
        'pages': communities.pages,
        'total': communities.total,
    })


@api_bp.route('/communities/<slug>')
def api_community_detail(slug):
    community = Community.query.filter_by(slug=slug).first_or_404()
    return jsonify({'community': community_to_dict(community)})


@api_bp.route('/communities/<slug>/join', methods=['POST'])
@api_login_required
def api_join_community(slug):
    community = Community.query.filter_by(slug=slug).first_or_404()
    if community.is_member(current_user):
        return jsonify({'message': 'Already a member'}), 200
    db.session.add(CommunityMember(user_id=current_user.id, community_id=community.id))
    db.session.commit()
    return jsonify({'message': 'Joined community'})


# --- Comments ---

@api_bp.route('/posts/<int:post_id>/comments', methods=['POST'])
@api_login_required
def api_create_comment(post_id):
    post = Post.query.get_or_404(post_id)
    data = request.get_json()
    if not data or 'content' not in data:
        return jsonify({'error': 'content required'}), 400
    comment = Comment(
        content=data['content'],
        post_id=post.id,
        author_id=current_user.id,
        parent_comment_id=data.get('parent_id'),
    )
    db.session.add(comment)
    db.session.commit()
    return jsonify({
        'comment': {
            'id': comment.id,
            'content': comment.content,
            'author': current_user.username,
            'created_at': comment.created_at.isoformat(),
        }
    }), 201


# --- Chat ---

@api_bp.route('/chat/<slug>/messages')
@api_login_required
def api_chat_messages(slug):
    community = Community.query.filter_by(slug=slug).first_or_404()
    if not community.is_member(current_user):
        return jsonify({'error': 'Not a member'}), 403
    room = ChatRoom.query.filter_by(community_id=community.id).first()
    if not room:
        return jsonify({'error': 'Chat room not found'}), 404
    messages = ChatMessage.query.filter_by(room_id=room.id).order_by(
        ChatMessage.timestamp.desc()
    ).limit(50).all()
    return jsonify({
        'room_id': room.id,
        'messages': [{
            'id': m.id,
            'sender': m.sender.username,
            'message': m.message,
            'timestamp': m.timestamp.isoformat(),
        } for m in reversed(messages)],
    })
