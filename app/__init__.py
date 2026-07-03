"""UniLink Flask Application Factory."""

import os

from flask import Flask
from sqlalchemy import inspect, text
from werkzeug.security import safe_join

from app.config import config
import app.extensions as ext

__all__ = ['create_app']


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    app.config.from_object(config.get(config_name, config['default']))

    _ensure_upload_dirs(app)
    _init_extensions(app)
    _setup_database(app, config_name)
    _register_blueprints(app)
    _register_context_processors(app)
    _register_error_handlers(app)

    return app


def _ensure_upload_dirs(app):
    for folder in (
        app.config['UPLOAD_FOLDER'],
        app.config['AVATAR_FOLDER'],
        app.config['RESOURCE_FOLDER'],
        app.config['BANNER_FOLDER'],
        app.config['POST_IMAGE_FOLDER'],
    ):
        os.makedirs(folder, exist_ok=True)


def _init_extensions(app):
    ext.db.init_app(app)
    ext.migrate.init_app(app, ext.db)
    ext.login_manager.init_app(app)
    ext.mail.init_app(app)
    ext.csrf.init_app(app)
    ext.limiter.init_app(app)
    ext.socketio.init_app(app, cors_allowed_origins='*', async_mode='eventlet')

    from app.models import User

    @ext.login_manager.user_loader
    def load_user(user_id):
        return ext.db.session.get(User, int(user_id))


def _setup_database(app, config_name):
    if config_name == 'development' and app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite'):
        with app.app_context():
            ext.db.create_all()
            _sync_sqlite_dev_schema()


def _sync_sqlite_dev_schema():
    """Backfill lightweight schema drift for local SQLite development databases."""
    inspector = inspect(ext.db.engine)
    table_names = set(inspector.get_table_names())
    if not table_names:
        return

    missing_columns = []
    if 'posts' in table_names:
        existing_columns = {
            column['name'] for column in inspector.get_columns('posts')
        }
        missing_columns.extend(
            ddl for name, ddl in (
                ('url', "ALTER TABLE posts ADD COLUMN url VARCHAR(500) DEFAULT ''"),
                ('flair', "ALTER TABLE posts ADD COLUMN flair VARCHAR(50) DEFAULT ''"),
                ('is_spoiler', "ALTER TABLE posts ADD COLUMN is_spoiler BOOLEAN DEFAULT 0"),
                ('is_nsfw', "ALTER TABLE posts ADD COLUMN is_nsfw BOOLEAN DEFAULT 0"),
                ('is_locked', "ALTER TABLE posts ADD COLUMN is_locked BOOLEAN DEFAULT 0"),
                ('is_pinned', "ALTER TABLE posts ADD COLUMN is_pinned BOOLEAN DEFAULT 0"),
                ('image_filename', "ALTER TABLE posts ADD COLUMN image_filename VARCHAR(255) DEFAULT ''"),
                ('poll_allows_multiple', "ALTER TABLE posts ADD COLUMN poll_allows_multiple BOOLEAN DEFAULT 0 NOT NULL"),
            )
            if name not in existing_columns
        )

    if 'communities' in table_names:
        existing_columns = {
            column['name'] for column in inspector.get_columns('communities')
        }
        missing_columns.extend(
            ddl for name, ddl in (
                ('icon_image', "ALTER TABLE communities ADD COLUMN icon_image VARCHAR(255) DEFAULT ''"),
                ('is_banned', "ALTER TABLE communities ADD COLUMN is_banned BOOLEAN DEFAULT 0 NOT NULL"),
                ('banned_reason', "ALTER TABLE communities ADD COLUMN banned_reason TEXT DEFAULT ''"),
                ('banned_at', "ALTER TABLE communities ADD COLUMN banned_at DATETIME"),
            )
            if name not in existing_columns
        )

    if 'user_follows' in table_names:
        existing_columns = {
            column['name'] for column in inspector.get_columns('user_follows')
        }
        missing_columns.extend(
            ddl for name, ddl in (
                ('status', "ALTER TABLE user_follows ADD COLUMN status VARCHAR(20) DEFAULT 'accepted' NOT NULL"),
                ('accepted_at', "ALTER TABLE user_follows ADD COLUMN accepted_at DATETIME"),
            )
            if name not in existing_columns
        )

    if 'users' in table_names:
        existing_columns = {
            column['name'] for column in inspector.get_columns('users')
        }
        missing_columns.extend(
            ddl for name, ddl in (
                ('banned_until', "ALTER TABLE users ADD COLUMN banned_until DATETIME"),
                ('ban_reason', "ALTER TABLE users ADD COLUMN ban_reason TEXT DEFAULT ''"),
            )
            if name not in existing_columns
        )

    if not missing_columns:
        return

    with ext.db.engine.begin() as connection:
        for ddl in missing_columns:
            connection.execute(text(ddl))


def _register_blueprints(app):
    from app.auth.routes import auth_bp
    from app.communities.routes import communities_bp
    from app.posts.routes import posts_bp
    from app.comments.routes import comments_bp
    from app.chat.routes import chat_bp
    from app.resources.routes import resources_bp
    from app.notifications.routes import notifications_bp
    from app.admin.routes import admin_bp
    from app.api.routes import api_bp
    from app.main.routes import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(communities_bp, url_prefix='/communities')
    app.register_blueprint(posts_bp, url_prefix='/posts')
    app.register_blueprint(comments_bp, url_prefix='/comments')
    app.register_blueprint(chat_bp, url_prefix='/chat')
    app.register_blueprint(resources_bp, url_prefix='/resources')
    app.register_blueprint(notifications_bp, url_prefix='/notifications')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    ext.csrf.exempt(api_bp)

    from app.socketio.events import register_socketio_events
    register_socketio_events(ext.socketio)


def _register_context_processors(app):
    from flask_login import current_user

    @app.context_processor
    def inject_globals():
        from app.models import Community, Message, Notification

        unread_count = 0
        joined_communities = []
        saved_post_count = 0
        if current_user.is_authenticated:
            unread_count = Notification.query.filter_by(
                user_id=current_user.id, is_read=False
            ).count() + Message.query.filter_by(
                receiver_id=current_user.id, is_read=False
            ).count()
            joined_communities = [
                m.community for m in current_user.memberships.limit(10).all()
                if not m.community.is_banned
            ]
            saved_post_count = len(current_user.saved_posts)

        trending = Community.query.filter_by(is_banned=False).order_by(Community.created_at.desc()).limit(5).all()

        return {
            'unread_notifications': unread_count,
            'joined_communities': joined_communities,
            'saved_post_count': saved_post_count,
            'trending_communities': trending,
            'has_avatar_file': _has_avatar_file,
        }

    def _has_avatar_file(filename):
        if not filename or filename == 'default.png':
            return False
        avatar_path = safe_join(app.config['AVATAR_FOLDER'], filename)
        return avatar_path is not None and os.path.isfile(avatar_path)


def _register_error_handlers(app):
    from flask import render_template

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(429)
    def rate_limited(e):
        return render_template('errors/429.html'), 429

    @app.errorhandler(500)
    def internal_error(e):
        ext.db.session.rollback()
        return render_template('errors/500.html'), 500
