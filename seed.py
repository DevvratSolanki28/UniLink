"""Seed the database with sample data for development."""

from app import create_app
from app.extensions import db
from app.models import ChatRoom, Community, CommunityMember, Post, User


def seed():
    app = create_app('development')
    with app.app_context():
        if User.query.filter_by(username='admin').first():
            print('Database already seeded.')
            return

        admin = User(username='admin', email='admin@UniLink.local', role='admin', is_verified=True)
        admin.set_password('Admin123')
        db.session.add(admin)

        user = User(username='member', email='member@UniLink.local', role='user', is_verified=True)
        user.set_password('Member123')
        db.session.add(user)
        db.session.flush()

        communities_data = [
            ('Computer Science', 'computer-science', 'Discuss algorithms, programming, and CS topics.'),
            ('Mathematics', 'mathematics', 'Calculus, linear algebra, and more.'),
            ('Community Life', 'community-life', 'Events, groups, and community updates.'),
        ]

        for name, slug, desc in communities_data:
            community = Community(name=name, slug=slug, description=desc, creator_id=admin.id)
            db.session.add(community)
            db.session.flush()
            db.session.add(CommunityMember(user_id=admin.id, community_id=community.id, role='member'))
            db.session.add(CommunityMember(user_id=user.id, community_id=community.id))
            db.session.add(ChatRoom(community_id=community.id, name='general'))
            db.session.add(Post(
                title=f'Welcome to r/{slug}!',
                content=f'This is the official welcome post for the {name} community. Introduce yourself!',
                post_type='announcement',
                author_id=admin.id,
                community_id=community.id,
            ))

        db.session.commit()
        print('Database seeded successfully!')
        print('Admin: admin / Admin123')
        print('User:  member / Member123')


if __name__ == '__main__':
    seed()


