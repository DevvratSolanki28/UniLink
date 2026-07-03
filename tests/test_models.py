from app.extensions import db
from app.models import Community, Post, User


def test_user_password_hash(app):
    with app.app_context():
        user = User(username='alice', email='alice@test.com')
        user.set_password('secretpass')
        assert user.check_password('secretpass')
        assert not user.check_password('wrong')


def test_user_roles(app):
    with app.app_context():
        admin = User(username='admin', email='admin@test.com', role='admin')
        user = User(username='regular', email='regular@test.com', role='user')
        assert admin.is_admin
        assert admin.is_moderator
        assert not user.is_moderator
        assert not user.is_admin


def test_community_slug(app, user):
    with app.app_context():
        slug = Community.generate_slug('Computer Science')
        assert slug == 'computer-science'


def test_post_score(app, user):
    with app.app_context():
        community = Community(name='Test', slug='test', description='Test', creator_id=user.id)
        db.session.add(community)
        db.session.commit()

        post = Post(title='Test Post', content='Content here for testing', author_id=user.id, community_id=community.id)
        db.session.add(post)
        db.session.commit()

        from app.models import PostVote
        db.session.add(PostVote(user_id=user.id, post_id=post.id, vote_type=1))
        db.session.commit()
        assert post.score == 1
