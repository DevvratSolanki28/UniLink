from app.extensions import db
from app.models import Community, CommunityMember, Message, Post, SavedPost, User, UserFollow


def test_index_page(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'UniLink' in response.data


def test_search_page(client):
    response = client.get('/search?q=test')
    assert response.status_code == 200


def test_communities_list(client):
    response = client.get('/communities/')
    assert response.status_code == 200


def test_resources_list(client):
    response = client.get('/resources/')
    assert response.status_code == 200


def test_saved_posts_requires_auth(client):
    response = client.get('/saved')
    assert response.status_code == 302


def test_saved_posts_page_lists_saved_content(auth_client, app, user):
    with app.app_context():
        community = Community(
            name='Saved Space',
            slug='saved-space',
            description='A place for saved posts',
            creator_id=user.id,
        )
        db.session.add(community)
        db.session.flush()

        membership = CommunityMember(user_id=user.id, community_id=community.id)
        db.session.add(membership)

        post = Post(
            title='Remember this post',
            content='Useful saved content',
            author_id=user.id,
            community_id=community.id,
        )
        db.session.add(post)
        db.session.flush()

        db.session.add(SavedPost(user_id=user.id, post_id=post.id))
        db.session.commit()

    response = auth_client.get('/saved')
    assert response.status_code == 200
    assert b'Remember this post' in response.data


def test_authenticated_home_feed_uses_joined_communities(auth_client, app, user):
    with app.app_context():
        joined = Community(
            name='Joined Community',
            slug='joined-community',
            description='Shows on home feed',
            creator_id=user.id,
        )
        other = Community(
            name='Other Community',
            slug='other-community',
            description='Should stay off home feed',
            creator_id=user.id,
        )
        db.session.add_all([joined, other])
        db.session.flush()

        db.session.add(CommunityMember(user_id=user.id, community_id=joined.id))
        db.session.add(Post(
            title='Visible on home feed',
            content='Joined community content',
            author_id=user.id,
            community_id=joined.id,
        ))
        db.session.add(Post(
            title='Hidden from home feed',
            content='Other community content',
            author_id=user.id,
            community_id=other.id,
        ))
        db.session.commit()

    response = auth_client.get('/')
    assert response.status_code == 200
    assert b'Visible on home feed' in response.data
    assert b'class="post-title d-block">Hidden from home feed</a>' not in response.data


def test_post_actions_show_like_between_comment_and_share(auth_client, app, user):
    with app.app_context():
        community = Community(
            name='Action Space',
            slug='action-space',
            description='Post action controls',
            creator_id=user.id,
        )
        db.session.add(community)
        db.session.flush()

        db.session.add(CommunityMember(user_id=user.id, community_id=community.id))
        post = Post(
            title='Action row post',
            content='Testing the post action row',
            author_id=user.id,
            community_id=community.id,
        )
        db.session.add(post)
        db.session.commit()
        post_id = post.id

    feed_response = auth_client.get('/')
    assert feed_response.status_code == 200
    feed_html = feed_response.data.decode()
    assert feed_html.index('action-icon-comment') < feed_html.index('action-icon-like')
    assert feed_html.index('action-icon-like') < feed_html.index('action-icon-share')

    detail_response = auth_client.get(f'/posts/{post_id}')
    assert detail_response.status_code == 200
    detail_html = detail_response.data.decode()
    assert detail_html.index('action-icon-comment') < detail_html.index('action-icon-like')
    assert detail_html.index('action-icon-like') < detail_html.index('action-icon-share')


def test_404_page(client):
    response = client.get('/nonexistent-page')
    assert response.status_code == 404


def test_community_creator_can_open_edit_page(auth_client, app, user):
    with app.app_context():
        community = Community(
            name='Creator Space',
            slug='creator-space',
            description='Owned by the logged in user',
            creator_id=user.id,
        )
        db.session.add(community)
        db.session.commit()

    response = auth_client.get('/communities/creator-space/edit')
    assert response.status_code == 200
    assert b'Edit r/creator-space' in response.data


def test_chat_requires_following(auth_client, app):
    with app.app_context():
        target = User(username='chatfriend', email='chatfriend@test.com', role='user', is_verified=True)
        target.set_password('Friend123')
        db.session.add(target)
        db.session.commit()

    response = auth_client.get('/notifications/messages/chatfriend', follow_redirects=True)
    assert response.status_code == 200
    assert b'Follow this user before starting a chat' in response.data


def test_share_post_to_followed_friend(auth_client, app, user):
    with app.app_context():
        friend = User(username='sharefriend', email='sharefriend@test.com', role='user', is_verified=True)
        friend.set_password('Friend123')
        db.session.add(friend)
        db.session.flush()

        community = Community(
            name='Share Space',
            slug='share-space',
            description='Sharing posts',
            creator_id=user.id,
        )
        db.session.add(community)
        db.session.flush()

        post = Post(
            title='Send this post',
            content='Useful link',
            author_id=user.id,
            community_id=community.id,
        )
        db.session.add(post)
        db.session.add(UserFollow(follower_id=user.id, followed_id=friend.id, status='accepted'))
        db.session.commit()
        post_id = post.id
        friend_id = friend.id

    response = auth_client.post(f'/posts/{post_id}/share', data={
        'friend_id': friend_id,
    }, follow_redirects=True)
    assert response.status_code == 200

    with app.app_context():
        message = Message.query.filter_by(receiver_id=friend_id).first()
        assert message is not None
        assert 'Send this post' in message.content
