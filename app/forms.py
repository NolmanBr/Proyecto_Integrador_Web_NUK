"""Formularios con campos explícitos: lo que no está aquí, el servidor lo ignora
(evita asignación masiva) y todos validan CSRF."""
from flask_wtf import FlaskForm
from wtforms import FloatField, PasswordField, SelectField, StringField
from wtforms.validators import DataRequired, Length, NumberRange, Regexp

from .models import ROLES

USERNAME_RE = r"^[a-z0-9._-]+$"
EMAIL_RE = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class LoginForm(FlaskForm):
    username = StringField("Usuario", validators=[DataRequired(), Length(max=40)])
    password = PasswordField("Contraseña", validators=[DataRequired(), Length(max=128)])


class GradeForm(FlaskForm):
    grade = FloatField(
        "Nota",
        validators=[DataRequired(message="Escribe una nota."), NumberRange(0, 100, "La nota va de 0 a 100.")],
    )


class UserForm(FlaskForm):
    username = StringField(
        "Usuario",
        validators=[DataRequired(), Length(3, 40), Regexp(USERNAME_RE, message="Solo minúsculas, números, punto, guion y guion bajo.")],
    )
    full_name = StringField("Nombre completo", validators=[DataRequired(), Length(max=120)])
    email = StringField("Correo", validators=[DataRequired(), Length(max=120), Regexp(EMAIL_RE, message="Correo no válido.")])
    role = SelectField("Rol", choices=[(r, r) for r in ROLES])
    password = PasswordField("Contraseña inicial", validators=[DataRequired(), Length(12, 128, "Mínimo 12 caracteres.")])


class RoleForm(FlaskForm):
    role = SelectField("Rol", choices=[(r, r) for r in ROLES])


class CourseForm(FlaskForm):
    code = StringField("Código", validators=[DataRequired(), Length(max=20)])
    name = StringField("Nombre", validators=[DataRequired(), Length(max=120)])
    teacher_id = SelectField("Docente", coerce=int, validators=[DataRequired()])


class EnrollForm(FlaskForm):
    course_id = SelectField("Curso", coerce=int, validators=[DataRequired()])
    student_id = SelectField("Estudiante", coerce=int, validators=[DataRequired()])


class EmptyForm(FlaskForm):
    """Solo valida el token CSRF (cerrar sesión, activar o desactivar)."""
