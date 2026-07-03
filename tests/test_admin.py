from datetime import datetime, timezone

from app.extensions import db
from app.models import Community, CommunityBan, CommunityFollow, Post, Report, User


def login_admin(client, app):
    with app.app_context():
        admin = User(username='admin', email='admin@test.com', role='admin', is_verified=True)
        admin.set_password('Admin123')
        db.session.add(admin)
        db.session.commit()

    return client.post('/auth/login', data={
        'login': 'admin',
        'password': 'Admin123',
    }, follow_redirects=True)


def test_admin_can_access_dashboard(client, app):
    login_response = login_admin(client, app)
    assert login_response.status_code == 200

    response = client.get('/admin/')
    assert response.status_code == 200
    assert b'Platform Command Center' in response.data


def test_regular_user_cannot_access_dashboard(auth_client):
    response = auth_client.get('/admin/')
    assert response.status_code == 403


def test_admin_can_ban_user_for_two_days(client, app):
    login_admin(client, app)
    with app.app_context():
        user = User(username='target', email='target@test.com', role='user', is_verified=True)
        user.set_password('Target123')
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    response = client.post(f'/admin/users/{user_id}/toggle-active', data={
        'reason': 'Test ban',
    }, follow_redirects=True)
    assert response.status_code == 200

    with app.app_context():
        banned_user = db.session.get(User, user_id)
        assert not banned_user.is_active
        assert banned_user.banned_until is not None
        now = datetime.now(timezone.utc)
        if banned_user.banned_until.tzinfo is None:
            now = now.replace(tzinfo=None)
        assert banned_user.banned_until > now
        assert banned_user.ban_reason == 'Test ban'


def test_admin_can_permanently_ban_user(client, app):
    login_admin(client, app)
    with app.app_context():
        user = User(username='badactor', email='badactor@test.com', role='user', is_verified=True)
        user.set_password('Target123')
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    response = client.post(f'/admin/users/{user_id}/ban', data={
        'reason': 'Unsafe activity',
        'duration': 'permanent',
    }, follow_redirects=True)
    assert response.status_code == 200

    with app.app_context():
        banned_user = db.session.get(User, user_id)
        assert not banned_user.is_active
        assert banned_user.banned_until is None
        assert banned_user.ban_reason == 'Unsafe activity'


def test_admin_can_delete_post(client, app):
    login_admin(client, app)
    with app.app_context():
        author = User(username='author', email='author@test.com', role='user', is_verified=True)
        author.set_password('Author123')
        db.session.add(author)
        db.session.flush()
        community = Community(name='Test Community', slug='test-community', description='Testing', creator_id=author.id)
        db.session.add(community)
        db.session.flush()
        post = Post(title='Delete me', content='admin cleanup', author_id=author.id, community_id=community.id)
        db.session.add(post)
        db.session.commit()
        post_id = post.id

    response = client.post(f'/admin/posts/{post_id}/delete', follow_redirects=True)
    assert response.status_code == 200

    with app.app_context():
        assert db.session.get(Post, post_id) is None


def test_admin_can_delete_community_with_related_records(client, app):
    login_admin(client, app)
    with app.app_context():
        creator = User(username='creator', email='creator@test.com', role='user', is_verified=True)
        creator.set_password('Creator123')
        follower = User(username='follower', email='follower@test.com', role='user', is_verified=True)
        follower.set_password('Follower123')
        db.session.add_all([creator, follower])
        db.session.flush()
        community = Community(name='Bad Community', slug='bad-community', description='Remove me', creator_id=creator.id)
        db.session.add(community)
        db.session.flush()
        db.session.add(CommunityFollow(user_id=follower.id, community_id=community.id))
        db.session.add(CommunityBan(user_id=follower.id, community_id=community.id, banned_by_id=creator.id, reason='Old ban'))
        db.session.add(Report(reporter_id=follower.id, target_type='community', target_id=community.id, reason='Bad space'))
        db.session.commit()
        community_id = community.id

    response = client.post(f'/admin/communities/{community_id}/delete', follow_redirects=True)
    assert response.status_code == 200

    with app.app_context():
        assert db.session.get(Community, community_id) is None
        assert CommunityFollow.query.filter_by(community_id=community_id).count() == 0
        assert CommunityBan.query.filter_by(community_id=community_id).count() == 0
        assert Report.query.filter_by(target_type='community', target_id=community_id).count() == 0
