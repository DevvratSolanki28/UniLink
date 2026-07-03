import json

from app.extensions import db
from app.models import Community, Post, User


def test_api_register(client):
    response = client.post('/api/v1/auth/register',
        data=json.dumps({'username': 'apiuser', 'email': 'api@test.com', 'password': 'ApiPass123'}),
        content_type='application/json')
    assert response.status_code == 201
    data = response.get_json()
    assert data['user']['username'] == 'apiuser'


def test_api_login(client, user):
    response = client.post('/api/v1/auth/login',
        data=json.dumps({'login': 'testuser', 'password': 'TestPass123'}),
        content_type='application/json')
    assert response.status_code == 200
    assert response.get_json()['user']['username'] == 'testuser'


def test_api_posts(client, user):
    with client.application.app_context():
        community = Community(name='API Test', slug='api-test', description='Test', creator_id=user.id)
        db.session.add(community)
        db.session.commit()
        post = Post(title='API Post', content='Test content for API', author_id=user.id, community_id=community.id)
        db.session.add(post)
        db.session.commit()

    response = client.get('/api/v1/posts')
    assert response.status_code == 200
    data = response.get_json()
    assert len(data['posts']) >= 1


def test_api_communities(client, user):
    with client.application.app_context():
        community = Community(name='Comm API', slug='comm-api', description='Test', creator_id=user.id)
        db.session.add(community)
        db.session.commit()

    response = client.get('/api/v1/communities')
    assert response.status_code == 200
    assert response.get_json()['total'] >= 1


def test_api_me_requires_auth(client):
    response = client.get('/api/v1/auth/me')
    assert response.status_code == 401
