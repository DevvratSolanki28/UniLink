import pytest

from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def runner(app):
    return app.test_cli_runner()


@pytest.fixture
def user(app):
    with app.app_context():
        u = User(username='testuser', email='test@example.com', role='user', is_verified=True)
        u.set_password('TestPass123')  # Strong password: uppercase, lowercase, number
        db.session.add(u)
        db.session.commit()
        yield u


@pytest.fixture
def auth_client(client, user):
    client.post('/auth/login', data={
        'login': 'testuser',
        'password': 'TestPass123',  # Use strong password
    }, follow_redirects=True)
    return client
