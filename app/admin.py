from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from .audit import audit
from .extensions import db
from .forms import CourseForm, EmptyForm, EnrollForm, RoleForm, UserForm
from .models import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER, AuditLog, Course, Enrollment, User
from .security import hash_password, roles_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/usuarios", methods=["GET", "POST"])
@roles_required(ROLE_ADMIN)
def usuarios():
    form = UserForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            full_name=form.full_name.data.strip(),
            email=form.email.data.strip(),
            role=form.role.data,
            password_hash=hash_password(form.password.data),
        )
        db.session.add(user)
        try:
            db.session.flush()
        except IntegrityError:
            db.session.rollback()
            flash("Ese usuario ya existe.")
            return redirect(url_for("admin.usuarios"))
        audit("user_created", g.user.id, "user", user.id, {"role": user.role})
        db.session.commit()
        flash("Usuario creado.")
        return redirect(url_for("admin.usuarios"))
    q = request.args.get("q", "").strip()[:60]
    query = User.query
    if q:
        query = query.filter(User.full_name.ilike(f"%{q}%"))  # parámetro enlazado, no texto armado
    users = query.order_by(User.username).all()
    return render_template("admin_usuarios.html", users=users, form=form, q=q)


@bp.route("/usuarios/<int:user_id>/rol", methods=["POST"])
@roles_required(ROLE_ADMIN)
def cambiar_rol(user_id):
    user = db.session.get(User, user_id) or abort(404)
    form = RoleForm()
    if user.id == g.user.id:
        flash("No puedes cambiar tu propio rol.")
    elif form.validate_on_submit():
        old = user.role
        user.role = form.role.data
        user.session_token = None  # obliga a iniciar sesión de nuevo con el rol nuevo
        audit("role_change", g.user.id, "user", user.id, {"old": old, "new": user.role})
        db.session.commit()
        flash("Rol actualizado.")
    else:
        flash("Rol no válido.")
    return redirect(url_for("admin.usuarios"))


@bp.route("/usuarios/<int:user_id>/estado", methods=["POST"])
@roles_required(ROLE_ADMIN)
def cambiar_estado(user_id):
    user = db.session.get(User, user_id) or abort(404)
    form = EmptyForm()
    if user.id == g.user.id:
        flash("No puedes desactivar tu propia cuenta.")
    elif form.validate_on_submit():
        user.active = not user.active
        user.session_token = None
        audit("user_active_change", g.user.id, "user", user.id, {"active": user.active})
        db.session.commit()
        flash("Estado actualizado.")
    return redirect(url_for("admin.usuarios"))


@bp.route("/cursos", methods=["GET", "POST"])
@roles_required(ROLE_ADMIN)
def cursos():
    teachers = User.query.filter_by(role=ROLE_TEACHER, active=True).order_by(User.full_name).all()
    students = User.query.filter_by(role=ROLE_STUDENT, active=True).order_by(User.full_name).all()
    courses = Course.query.order_by(Course.code).all()
    course_form, enroll_form = CourseForm(), EnrollForm()
    course_form.teacher_id.choices = [(t.id, t.full_name) for t in teachers]
    enroll_form.course_id.choices = [(c.id, c.code) for c in courses]
    enroll_form.student_id.choices = [(s.id, s.full_name) for s in students]
    if request.method == "POST":
        if "code" in request.form and course_form.validate_on_submit():
            course = Course(code=course_form.code.data.strip(), name=course_form.name.data.strip(), teacher_id=course_form.teacher_id.data)
            db.session.add(course)
            try:
                db.session.flush()
            except IntegrityError:
                db.session.rollback()
                flash("Ese código de curso ya existe.")
                return redirect(url_for("admin.cursos"))
            audit("course_created", g.user.id, "course", course.id)
            db.session.commit()
            flash("Curso creado.")
        elif "course_id" in request.form and enroll_form.validate_on_submit():
            db.session.add(Enrollment(course_id=enroll_form.course_id.data, student_id=enroll_form.student_id.data))
            try:
                db.session.flush()
            except IntegrityError:
                db.session.rollback()
                flash("El estudiante ya está matriculado.")
                return redirect(url_for("admin.cursos"))
            audit("enrollment_created", g.user.id, "course", enroll_form.course_id.data, {"student": enroll_form.student_id.data})
            db.session.commit()
            flash("Matrícula registrada.")
        else:
            flash("Datos no válidos.")
        return redirect(url_for("admin.cursos"))
    return render_template("admin_cursos.html", courses=courses, course_form=course_form, enroll_form=enroll_form)


@bp.route("/auditoria")
@roles_required(ROLE_ADMIN)
def auditoria():
    entries = AuditLog.query.order_by(AuditLog.id.desc()).limit(200).all()
    return render_template("admin_auditoria.html", entries=entries)
