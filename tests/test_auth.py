def test_register_page(client):
    response = client.get('/auth/register')
    assert response.status_code == 200
    assert b'Create Account' in response.data


def test_login_page(client):
    response = client.get('/auth/login')
    assert response.status_code == 200
    assert b'Welcome Back' in response.data


def test_missing_avatar_returns_svg_fallback(client):
    response = client.get('/auth/avatars/missing-avatar.png')
    assert response.status_code == 200
    assert response.mimetype == 'image/svg+xml'
    assert b'UL' in response.data


def test_profile_uses_initials_when_avatar_file_is_missing(client, app):
    from app.extensions import db
    from app.models import User

    with app.app_context():
        user = User(
            username='missingpic',
            email='missingpic@test.com',
            avatar='gone.png',
            is_verified=True,
        )
        user.set_password('Missing123')
        db.session.add(user)
        db.session.commit()

    response = client.get('/auth/profile/missingpic')
    assert response.status_code == 200
    assert b'gone.png' not in response.data
    assert b'avatar-fallback-text' in response.data


def test_profile_uploaded_avatar_hides_fallback_initials(client, app, tmp_path):
    from app.extensions import db
    from app.models import User

    avatar_dir = app.config['AVATAR_FOLDER']
    avatar_name = 'real-avatar.jpg'
    with open(f'{avatar_dir}/{avatar_name}', 'wb') as file:
        file.write(b'fake image bytes')

    with app.app_context():
        user = User(
            username='haspic',
            email='haspic@test.com',
            avatar=avatar_name,
            is_verified=True,
        )
        user.set_password('Haspic123')
        db.session.add(user)
        db.session.commit()

    response = client.get('/auth/profile/haspic')
    assert response.status_code == 200
    assert b'/auth/avatars/real-avatar.jpg' in response.data
    assert b'<span class="avatar-frame avatar-profile profile-avatar " aria-hidden="true">' in response.data
    assert b'<span class="avatar-fallback-text user-avatar-fallback" hidden>' in response.data


def test_register_user(client, app):
    response = client.post('/auth/register', data={
        'username': 'newuser',
        'email': 'newuser@test.com',
        'password': 'NewPass123',
        'confirm_password': 'NewPass123',
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Account created' in response.data


def test_login_user(client, user):
    response = client.post('/auth/login', data={
        'login': 'testuser',
        'password': 'TestPass123',
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Popular Posts' in response.data


def test_logout(auth_client):
    response = auth_client.get('/auth/logout', follow_redirects=True)
    assert response.status_code == 200
    assert b'logged out' in response.data


def test_follow_is_immediate_public_flow(auth_client, app):
    from app.extensions import db
    from app.models import User, UserFollow

    with app.app_context():
        target = User(username='friend', email='friend@test.com', role='user', is_verified=True)
        target.set_password('Friend123')
        db.session.add(target)
        db.session.commit()
        target_id = target.id

    response = auth_client.post('/auth/follow/friend', follow_redirects=True)
    assert response.status_code == 200
    assert b'Following Friend' in response.data

    with app.app_context():
        follow = UserFollow.query.filter_by(followed_id=target_id).first()
        assert follow is not None
        assert follow.status == 'accepted'


def test_protected_route_redirect(client):
    response = client.get('/communities/create', follow_redirects=True)
    assert response.status_code == 200
