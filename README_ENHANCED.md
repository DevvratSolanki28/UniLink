# UniLink 🎓

A modern, feature-rich community platform built with Flask. Connect with people, share resources, and build communities around shared interests.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- pip

### Installation & Setup

1. **Clone and navigate to the project:**
   ```bash
   cd UniLink
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Seed demo data (creates sample users, communities, and content):**
   ```bash
   python seed_demo.py
   ```
   This creates pre-verified demo accounts ready to test immediately!

5. **Start the application:**
   ```bash
   python run.py
   ```

   The app will start on port 5000 (or auto-select a free port if 5000 is in use).

6. **Open in browser:**
   ```
   http://localhost:5000
   ```

---

## 🔑 Demo Accounts

All demo accounts are **pre-verified and ready to login** immediately. No email verification needed!

| Username  | Email                      | Password    | Role       |
|-----------|----------------------------|-------------|------------|
| admin     | admin@UniLink.local   | Admin123    | Admin      |
| alice     | alice@UniLink.local   | Alice123    | User       |
| bob       | bob@UniLink.local     | Bob123      | User       |
| charlie   | charlie@UniLink.local | Charlie123  | admin  |
| diana     | diana@UniLink.local   | Diana123    | User       |
| mod_mira  | mod_mira@UniLink.local | Mira123    | admin  |
| alex_everyday | alex_everyday@UniLink.local | Alex123 | User |

**Try logging in** with any of these accounts to explore the platform!

---

## ✨ Key Features

### 🔐 Authentication System
- **Password Strength Requirements**: Passwords must include uppercase, lowercase, and numbers (min 8 characters)
- **Instant Access**: New accounts can use UniLink immediately without email verification
- **Development Mode**: Demo accounts are ready to use immediately
- **Production Mode**: Login does not require email verification
- **Login Feedback**: Clear error messages distinguish incorrect credentials and inactive accounts

### 💬 Real-Time Communication
- **WebSocket Chat**: Built with Flask-SocketIO for instant messaging
- **Community Discussions**: Post, comment, and engage with other members
- **Notifications**: Get notified of replies and interactions

### 🏛️ Community Management
- **Create Communities**: Start communities around shared interests
- **Join & Follow**: Discover and join active communities
- **Moderation Tools**: Community admins can manage discussions
- **Admin Dashboard**: Administrators can manage users and communities

### 📚 Resource Sharing
- **Upload Resources**: Share documents, templates, notes, and guides
- **Search & Browse**: Find resources by category and community
- **File Management**: Manage your uploaded resources

### 👥 User Profiles
- **Public Profiles**: Showcase your activity and contributions
- **Follow System**: Stay updated on activity from users you follow
- **Reputation System**: Earn reputation through community engagement

### ⚡ Developer-Friendly
- **SQLite Development**: No external database needed for development
- **Console Email Output**: In development mode, emails print to console instead of requiring SMTP
- **Comprehensive Tests**: 20+ test cases ensuring code quality
- **Rate Limiting**: Protect routes with configurable rate limits

---

## 🛠️ Development Mode Features

### Email Testing
In development mode, emails are printed directly to the console instead of sending via SMTP:

```
--- EMAIL ---
To: user@example.com
Subject: Email Verification
--- 
[Email HTML content with verification link]
--- END EMAIL ---
```

**To verify email** during development:
1. Check the console output for the verification link
2. Copy the verification token from the URL
3. Visit: `http://localhost:5000/auth/verify/<token>`

Or use a pre-verified demo account!

### Database
- Development uses **SQLite** (`dev.db`)
- No need for PostgreSQL or external database setup
- Database tables auto-create on first run
- Seed demo data with: `python seed_demo.py`

---

## 🧪 Testing

Run the test suite to verify everything works:

```bash
pytest tests/ -v      # Verbose output
pytest tests/ -q      # Quiet output
pytest tests/test_auth.py  # Test authentication only
```

**Current Status**: ✅ 20 tests passing

---

## 📁 Project Structure

```
UniLink/
├── app/                    # Flask application package
│   ├── auth/              # Authentication routes & logic
│   ├── models/            # Database models
│   ├── templates/         # HTML templates
│   ├── static/            # CSS, JavaScript files
│   └── utils/             # Helper functions
├── tests/                 # Pytest test suite
├── migrations/            # Database migrations (Alembic)
├── run.py                 # Application entry point
├── seed_demo.py          # Demo data seeding script
└── requirements.txt      # Python dependencies
```

---

## 🔧 Configuration

### Environment Variables

Create a `.env` file to customize settings:

```env
FLASK_ENV=development        # development or production
PORT=5000                     # Server port
SECRET_KEY=your-secret-key   # Session encryption key
```

### Email Configuration (Production)

For production deployment, configure email in `.env`:

```env
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

---

## 🚀 Production Deployment

### Before deploying to production:

1. **Set environment**: `export FLASK_ENV=production`
2. **Use PostgreSQL**: Update `DATABASE_URL` to PostgreSQL connection
3. **Configure email**: Set SMTP credentials for email sending
4. **Enable HTTPS**: Deploy with SSL/TLS certificates
5. **Use production WSGI**: Deploy with Gunicorn or similar

Example production command:
```bash
gunicorn -w 4 -b 0.0.0.0:8000 "app:create_app('production')"
```

---

## 🐛 Troubleshooting

### Port Already in Use
The app automatically detects and uses a free port if 5000 is busy.

### Database Issues
Reset the database with:
```bash
rm dev.db  # Delete existing database
python run.py  # Auto-creates fresh database
python seed_demo.py  # Reload demo data
```

### Tests Failing
Ensure virtual environment is activated and dependencies are installed:
```bash
source venv/bin/activate
pip install -r requirements.txt -U
pytest tests/
```

### Emails Not Sending
In development, emails print to console. In production, verify SMTP settings in environment variables.

---

## 📚 Technology Stack

- **Backend**: Flask 3.1.3 with SQLAlchemy 2.0
- **Frontend**: HTML5, Bootstrap 5, JavaScript
- **Real-time**: Flask-SocketIO with WebSocket support
- **Database**: SQLite (development) / PostgreSQL (production)
- **Authentication**: Flask-Login with email verification
- **Forms**: Flask-WTF with comprehensive validation
- **Testing**: pytest with Flask test client
- **Email**: Flask-Mail with async sending capability
- **Security**: CSRF protection, rate limiting, password hashing

---

## 📖 Documentation

For more detailed information on specific features:

- **Authentication**: See `app/auth/routes.py` and `app/auth/services.py`
- **Models**: See `app/models/` directory
- **API**: See `app/api/routes.py`
- **Socket Events**: See `app/socketio/events.py`

---

## 🤝 Contributing

To extend UniLink:

1. Create a new feature branch
2. Follow the existing code structure
3. Write tests for new features
4. Ensure all tests pass: `pytest tests/`
5. Submit a pull request

---

## 📝 License

This project is provided as-is for educational purposes.

---

## ❓ FAQ

**Q: Do I need to verify my email to login?**
A: No. UniLink no longer blocks login or community actions behind email verification.

**Q: Can I use the app without internet/SMTP?**
A: Yes! In development mode, emails print to console. No SMTP server needed.

**Q: How do I add more demo users?**
A: Edit `seed_demo.py` to add more accounts, then run `python seed_demo.py` again.

**Q: What's the password policy?**
A: Passwords must be at least 8 characters with uppercase, lowercase, and at least one number.

**Q: How do I become an admin?**
A: Currently, the seed script creates demo admins. In production, manually set user roles in the database.

---

## 🎉 Ready to Explore?

```bash
python run.py
```

Then login with:
- **Username**: `alice`
- **Password**: `Alice123`

Happy exploring! 🚀



