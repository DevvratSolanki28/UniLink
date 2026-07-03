from flask_wtf import FlaskForm
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, ValidationError
from wtforms.fields import BooleanField, PasswordField, StringField, SubmitField, TextAreaField
import re

from app.models import User


class PasswordStrengthValidator:
    """Validate password strength: min 8 chars, must include uppercase, lowercase, number."""
    
    def __init__(self, message='Password must be at least 8 characters with uppercase, lowercase, and numbers.'):
        self.message = message
    
    def __call__(self, form, field):
        password = field.data
        if len(password) < 8:
            raise ValidationError('Password must be at least 8 characters long.')
        if not re.search(r'[A-Z]', password):
            raise ValidationError('Password must include at least one uppercase letter.')
        if not re.search(r'[a-z]', password):
            raise ValidationError('Password must include at least one lowercase letter.')
        if not re.search(r'\d', password):
            raise ValidationError('Password must include at least one number.')


class RegistrationForm(FlaskForm):
    username = StringField(
        'Username',
        validators=[
            DataRequired(),
            Length(min=3, max=80),
            Regexp(r'^[a-zA-Z0-9_]+$', message='Username may only contain letters, numbers, and underscores.'),
        ],
    )
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField(
        'Password',
        validators=[DataRequired(), PasswordStrengthValidator()],
    )
    confirm_password = PasswordField(
        'Confirm Password',
        validators=[DataRequired(), EqualTo('password', message='Passwords must match.')],
    )
    submit = SubmitField('Create Account')

    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError('Username already taken.')

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError('Email already registered.')


class LoginForm(FlaskForm):
    login = StringField('Username or Email', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Log In')


class ForgotPasswordForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Send Reset Link')


class ResetPasswordForm(FlaskForm):
    password = PasswordField(
        'New Password',
        validators=[DataRequired(), PasswordStrengthValidator()],
    )
    confirm_password = PasswordField(
        'Confirm Password',
        validators=[DataRequired(), EqualTo('password', message='Passwords must match.')],
    )
    submit = SubmitField('Reset Password')


class ProfileForm(FlaskForm):
    bio = TextAreaField('Bio', validators=[Length(max=500)])
    submit = SubmitField('Update Profile')
