from flask_wtf import FlaskForm
from wtforms import FileField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length

from app.models.resource import RESOURCE_CATEGORIES


class ResourceForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(min=3, max=200)])
    description = TextAreaField('Description', validators=[Length(max=2000)])
    category = SelectField('Category', choices=[(c, c.title()) for c in RESOURCE_CATEGORIES])
    file = FileField('File', validators=[DataRequired()])
    submit = SubmitField('Upload Resource')
