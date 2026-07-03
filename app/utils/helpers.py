import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename


def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def save_upload(file, folder, allowed_extensions):
    if not file or file.filename == '':
        return None
    if not allowed_file(file.filename, allowed_extensions):
        return None
    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f'{uuid.uuid4().hex}.{ext}'
    os.makedirs(folder, exist_ok=True)
    filepath = os.path.join(folder, filename)
    file.save(filepath)
    return filename


def delete_file(folder, filename):
    if not filename or filename.startswith('default'):
        return
    filepath = os.path.join(folder, filename)
    if os.path.exists(filepath):
        os.remove(filepath)


def sanitize_html(text):
    import bleach
    allowed_tags = ['p', 'br', 'strong', 'em', 'u', 'a', 'ul', 'ol', 'li', 'code', 'pre', 'blockquote']
    allowed_attrs = {'a': ['href', 'title']}
    return bleach.clean(text, tags=allowed_tags, attributes=allowed_attrs, strip=True)


def format_datetime(dt):
    if dt is None:
        return ''
    return dt.strftime('%b %d, %Y %H:%M')


def time_ago(dt):
    from datetime import datetime, timezone
    if dt is None:
        return ''
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    diff = now - dt
    seconds = int(diff.total_seconds())
    if seconds < 60:
        return 'just now'
    if seconds < 3600:
        return f'{seconds // 60}m ago'
    if seconds < 86400:
        return f'{seconds // 3600}h ago'
    if seconds < 604800:
        return f'{seconds // 86400}d ago'
    return dt.strftime('%b %d, %Y')
