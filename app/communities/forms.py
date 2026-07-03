from flask_wtf import FlaskForm
from wtforms import BooleanField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length


class CommunityForm(FlaskForm):
    name = StringField('Community Name', validators=[DataRequired(), Length(min=3, max=100)])
    description = TextAreaField('Description', validators=[DataRequired(), Length(max=2000)])
    is_public = BooleanField('Public Community', default=True)
    submit = SubmitField('Create Community')


class CommunitySearchForm(FlaskForm):
    q = StringField('Search', validators=[Length(max=100)])
    submit = SubmitField('Search')
