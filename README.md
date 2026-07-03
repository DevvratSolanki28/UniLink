# UniLink

A production-quality community platform inspired by **Reddit** and **Discord**. UniLink lets people discuss topics, ask questions, share resources, create communities, participate in discussions, and communicate through real-time chat.

## Features

- **Authentication** — Registration, login, logout, email verification, password reset, remember me
- **Communities** — Create, join, leave, follow, search communities
- **Posts** — Question, discussion, resource, poll, announcement types with voting and saving
- **Comments** — Nested threads with voting, edit, and delete
- **Real-time Chat** — Flask-SocketIO community chat with typing indicators and online users
- **Resources** — Upload/download PDF, DOCX, PPTX, ZIP with download tracking
- **Notifications** — Comments, messages, mentions, community updates
- **Private Messages** — Direct messaging between users
- **Search** — Global search across users, communities, posts, resources
- **Moderation** — Report content, ban users, remove posts, admin dashboard
- **Admin Panel** — User/community management, reports, statistics
- **REST API** — JSON endpoints for auth, posts, communities, comments, chat
- **Dark Mode UI** — Responsive Bootstrap 5 design with Reddit + Discord aesthetics

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12+, Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF, Flask-SocketIO, Flask-Mail, Flask-Limiter |
| Database | PostgreSQL |
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript, Jinja2 |
| Optional | Redis (SocketIO message queue, rate limiting) |

## Installation Guide

### Prerequisites

- Python 3.12+
- PostgreSQL 14+
- (Optional) Redis 7+

### 1. Clone and set up virtual environment

```bash
cd UniLink
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
SECRET_KEY=your-random-secret-key
DATABASE_URL=postgresql://user:password@localhost:5432/UniLink
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

### 3. Create PostgreSQL database

```sql
CREATE USER UniLink WITH PASSWORD 'UniLink';
CREATE DATABASE UniLink OWNER UniLink;
```

### 4. Initialize database

```bash
set FLASK_APP=run.py
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

### 5. Run the application

```bash
python run.py
```

Visit `http://localhost:5000`

### Running Tests

```bash
pytest tests/ -v
```

## Project Structure

```
UniLink/
├── app/
│   ├── __init__.py          # App factory
│   ├── config.py            # Configuration classes
│   ├── extensions.py        # Flask extensions
│   ├── models/              # SQLAlchemy models
│   ├── auth/                # Authentication blueprint
│   ├── communities/         # Communities blueprint
│   ├── posts/               # Posts blueprint
│   ├── comments/            # Comments blueprint
│   ├── chat/                # Chat blueprint
│   ├── resources/           # Resources blueprint
│   ├── notifications/       # Notifications blueprint
│   ├── admin/               # Admin blueprint
│   ├── api/                 # REST API blueprint
│   ├── main/                # Main routes (home, search)
│   ├── services/            # Business logic
│   ├── socketio/            # WebSocket events
│   ├── utils/               # Helpers and decorators
│   ├── templates/           # Jinja2 templates
│   └── static/              # CSS, JS assets
├── migrations/              # Alembic migrations
├── tests/                   # pytest test suite
├── uploads/                 # User uploads (auto-created)
├── requirements.txt
├── run.py
└── README.md
```

## Database Schema

### users
| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | User ID |
| username | String(80) | Unique username |
| email | String(120) | Unique email |
| password_hash | String(256) | Hashed password |
| avatar | String(255) | Avatar filename |
| bio | Text | User biography |
| reputation | Integer | Reputation score |
| role | String(20) | user, admin, admin |
| is_verified | Boolean | Email verified |
| is_active | Boolean | Account active |
| created_at | DateTime | Registration date |

### communities
| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Community ID |
| name | String(100) | Display name |
| slug | String(100) | URL slug |
| description | Text | Community description |
| banner_image | String(255) | Banner filename |
| creator_id | FK → users | Creator |
| is_public | Boolean | Public visibility |
| created_at | DateTime | Creation date |

### community_members
| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Membership ID |
| user_id | FK → users | Member |
| community_id | FK → communities | Community |
| role | String(20) | member, admin |
| joined_at | DateTime | Join date |

### posts
| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Post ID |
| title | String(300) | Post title |
| content | Text | Post body |
| post_type | String(20) | question, discussion, resource, poll, announcement |
| author_id | FK → users | Author |
| community_id | FK → communities | Community |
| anonymous | Boolean | Anonymous posting |
| is_removed | Boolean | admin removed |
| created_at / updated_at | DateTime | Timestamps |

### comments
| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Comment ID |
| content | Text | Comment body |
| post_id | FK → posts | Parent post |
| author_id | FK → users | Author |
| parent_comment_id | FK → comments | Parent comment (nested) |
| is_removed | Boolean | admin removed |
| created_at / updated_at | DateTime | Timestamps |

### post_votes / comment_votes
| Column | Type | Description |
|--------|------|-------------|
| user_id | FK → users | Voter |
| post_id / comment_id | FK | Target |
| vote_type | Integer | 1 = upvote, -1 = downvote |

### resources
| Column | Type | Description |
|--------|------|-------------|
| id | Integer PK | Resource ID |
| title | String(200) | Title |
| description | Text | Description |
| file_path | String(500) | Stored filename |
| file_type | String(20) | Extension |
| category | String(50) | notes, templates, guides, etc. |
| uploader_id | FK → users | Uploader |
| community_id | FK → communities | Community |
| download_count | Integer | Download counter |

### notifications / messages / chat_rooms / chat_messages / reports
See model files in `app/models/` for full schema definitions.

## API Documentation

Base URL: `/api/v1`

All responses are JSON. Authentication uses Flask-Login session cookies.

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register `{username, email, password}` |
| POST | `/auth/login` | Login `{login, password, remember?}` |
| POST | `/auth/logout` | Logout (requires auth) |
| GET | `/auth/me` | Current user (requires auth) |

### Posts

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/posts?page=1&community=slug` | List posts |
| GET | `/posts/<id>` | Post detail with comments |
| POST | `/posts/<id>/vote` | Vote `{vote_type: 1\|-1}` |

### Communities

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/communities?page=1` | List communities |
| GET | `/communities/<slug>` | Community detail |
| POST | `/communities/<slug>/join` | Join community |

### Comments

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/posts/<id>/comments` | Create `{content, parent_id?}` |

### Chat

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/chat/<slug>/messages` | Recent chat messages |

## User Roles

| Role | Permissions |
|------|-------------|
| Guest | View public content |
| User | Create posts, comment, vote, upload resources |
| admin | Remove posts, ban users, moderate communities |
| Admin | Full platform control |

## Security

- Password hashing with Werkzeug
- CSRF protection on all forms (API exempt)
- Strong session protection via Flask-Login
- Role-based access control decorators
- Rate limiting on auth endpoints
- HTML sanitization with Bleach

## License

MIT License


