from flask import Blueprint, abort, flash, g, redirect, render_template, url_for

from .audit import audit
from .extensions import db
from .forms import GradeForm
from .models import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER, Course, Enrollment, User
from .security import login_required, roles_required

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return redirect(url_for("main.dashboard"))


@bp.route("/inicio")
@login_required
def dashboard():
    destinos = {
        ROLE_STUDENT: "main.mi_expediente",
        ROLE_TEACHER: "main.cursos",
        ROLE_ADMIN: "admin.usuarios",
    }
    return redirect(url_for(destinos[g.user.role]))


def _enrollments_visible_to(viewer, student):
    """Autorización por objeto: qué filas del expediente de `student` puede ver `viewer`."""
    query = Enrollment.query.filter_by(student_id=student.id).join(Course)
    if viewer.role == ROLE_ADMIN:
        return query.all()
    if viewer.role == ROLE_TEACHER:
        return query.filter(Course.teacher_id == viewer.id).all()
    if viewer.id == student.id:
        return query.all()
    return []


@bp.route("/mi-expediente")
@roles_required(ROLE_STUDENT)
def mi_expediente():
    rows = _enrollments_visible_to(g.user, g.user)
    return render_template("expediente.html", student=g.user, rows=rows)


@bp.route("/expedientes/<int:student_id>")
@login_required
def expediente(student_id):
    student = db.session.get(User, student_id)
    if student is None or student.role != ROLE_STUDENT:
        rows, allowed = [], False
    else:
        rows = _enrollments_visible_to(g.user, student)
        allowed = g.user.role == ROLE_ADMIN or g.user.id == student.id or bool(rows)
    if not allowed:
        audit("access_denied", g.user.id, "expediente", student_id)
        db.session.commit()
        abort(404)  # mismo resultado exista o no, para no revelar ids
    return render_template("expediente.html", student=student, rows=rows)


@bp.route("/cursos")
@roles_required(ROLE_TEACHER)
def cursos():
    courses = Course.query.filter_by(teacher_id=g.user.id).order_by(Course.code).all()
    return render_template("cursos.html", courses=courses)


@bp.route("/cursos/<int:course_id>")
@roles_required(ROLE_TEACHER)
def curso(course_id):
    course = Course.query.filter_by(id=course_id, teacher_id=g.user.id).first()
    if course is None:
        audit("access_denied", g.user.id, "course", course_id)
        db.session.commit()
        abort(404)
    rows = Enrollment.query.filter_by(course_id=course.id).join(User, Enrollment.student_id == User.id).order_by(User.full_name).all()
    return render_template("curso.html", course=course, rows=rows, form=GradeForm())


@bp.route("/cursos/<int:course_id>/notas/<int:enrollment_id>", methods=["POST"])
@roles_required(ROLE_TEACHER)
def poner_nota(course_id, enrollment_id):
    course = Course.query.filter_by(id=course_id, teacher_id=g.user.id).first()
    enrollment = Enrollment.query.filter_by(id=enrollment_id, course_id=course_id).first() if course else None
    if enrollment is None:
        audit("access_denied", g.user.id, "enrollment", enrollment_id)
        db.session.commit()
        abort(404)
    form = GradeForm()
    if form.validate_on_submit():
        old, new = enrollment.grade, form.grade.data
        enrollment.grade = new
        audit(
            "grade_change", g.user.id, "enrollment", enrollment.id,
            {"course": course.code, "student": enrollment.student_id, "old": old, "new": new},
        )
        db.session.commit()  # nota y auditoría se guardan juntas o no se guarda nada
        flash("Nota guardada.")
    else:
        flash("Nota no válida: debe estar entre 0 y 100.")
    return redirect(url_for("main.curso", course_id=course.id))
