from flask_wtf import FlaskForm
from wtforms import BooleanField, FileField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from app.models.post import POST_TYPES


class PostForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(min=5, max=300)])
    content = TextAreaField('Content', validators=[DataRequired(), Length(min=10)])
    post_type = SelectField('Type', choices=[(t, t.title()) for t in POST_TYPES], default='discussion')
    poll_options = TextAreaField(
        'Poll Options',
        validators=[Optional()],
        description='Add one option per line.',
    )
    poll_allows_multiple = BooleanField('Allow people to choose multiple options')
    image = FileField('Photo')
    anonymous = BooleanField('Post Anonymously')
    submit = SubmitField('Publish Post')

    def validate_poll_options(self, field):
        if self.post_type.data != 'poll':
            return
        options = [
            option.strip()
            for option in (field.data or '').splitlines()
            if option.strip()
        ]
        if len(options) < 2:
            raise ValidationError('Polls need at least two options.')
        if len(options) > 12:
            raise ValidationError('Polls can have up to 12 options.')
        if any(len(option) > 200 for option in options):
            raise ValidationError('Each poll option must be 200 characters or fewer.')


class ReportForm(FlaskForm):
    reason = TextAreaField('Reason', validators=[DataRequired(), Length(min=10, max=1000)])
    submit = SubmitField('Submit Report')
