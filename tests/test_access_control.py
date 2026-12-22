from app.extensions import db
from app.models import AuditLog, Course, Enrollment, User

from .conftest import user_id


def test_student_sees_only_own_record(as_user):
    c = as_user("est1")
    assert c.get(f"/expedientes/{user_id('est1')}").status_code == 200
    assert c.get("/mi-expediente").status_code == 200


def test_idor_read_student_cannot_view_other_student(as_user):
    c = as_user("est1")
    for other in ("est2", "est3", "docente1", "admin"):
        assert c.get(f"/expedientes/{user_id(other)}").status_code == 404
    assert c.get("/expedientes/99999").status_code == 404
    assert AuditLog.query.filter_by(action="access_denied").count() >= 4


def test_teacher_sees_only_own_courses_in_a_record(as_user):
    page = as_user("docente2").get(f"/expedientes/{user_id('est1')}").get_data(as_text=True)
    assert "RED-301" in page and "SEG-101" not in page and "BD-201" not in page


def test_teacher_cannot_view_student_without_shared_course(as_user):
    assert as_user("docente2").get(f"/expedientes/{user_id('est3')}").status_code == 404


def test_admin_can_view_any_student(as_user):
    assert as_user("admin").get(f"/expedientes/{user_id('est4')}").status_code == 200


def test_idor_write_teacher_cannot_grade_foreign_course(as_user):
    foreign = Course.query.filter_by(code="SEG-101").one()  # dicta docente1
    enrollment = Enrollment.query.filter_by(course_id=foreign.id).first()
    before = enrollment.grade
    c = as_user("docente2")
    assert c.get(f"/cursos/{foreign.id}").status_code == 404
    assert c.post(f"/cursos/{foreign.id}/notas/{enrollment.id}", data={"grade": "100"}).status_code == 404
    db.session.expire_all()
    assert db.session.get(Enrollment, enrollment.id).grade == before


def test_teacher_cannot_mix_course_and_enrollment_ids(as_user):
    own = Course.query.filter_by(code="SEG-101").one()
    foreign_enrollment = Enrollment.query.join(Course).filter(Course.code == "RED-301").first()
    c = as_user("docente1")
    assert c.post(f"/cursos/{own.id}/notas/{foreign_enrollment.id}", data={"grade": "10"}).status_code == 404


def test_teacher_grades_own_course_and_change_is_audited(as_user):
    course = Course.query.filter_by(code="SEG-101").one()
    enrollment = Enrollment.query.filter_by(course_id=course.id).first()
    old = enrollment.grade
    c = as_user("docente1")
    assert c.get(f"/cursos/{course.id}").status_code == 200
    assert c.post(f"/cursos/{course.id}/notas/{enrollment.id}", data={"grade": "81.5"}).status_code == 302
    db.session.expire_all()
    assert db.session.get(Enrollment, enrollment.id).grade == 81.5
    entry = AuditLog.query.filter_by(action="grade_change").one()
    assert f'"old": {old:g}' in entry.detail and '"new": 81.5' in entry.detail


def test_invalid_grades_are_rejected(as_user):
    course = Course.query.filter_by(code="SEG-101").one()
    enrollment = Enrollment.query.filter_by(course_id=course.id).first()
    before = enrollment.grade
    c = as_user("docente1")
    for bad in ("150", "-1", "abc", ""):
        c.post(f"/cursos/{course.id}/notas/{enrollment.id}", data={"grade": bad})
    db.session.expire_all()
    assert db.session.get(Enrollment, enrollment.id).grade == before


def test_role_based_access_is_denied_by_default(as_user):
    student, teacher = as_user("est1"), as_user("docente1")
    for url in ("/admin/usuarios", "/admin/cursos", "/admin/auditoria", "/cursos"):
        assert student.get(url).status_code == 403
    for url in ("/admin/usuarios", "/admin/cursos", "/admin/auditoria", "/mi-expediente"):
        assert teacher.get(url).status_code == 403


def test_admin_cannot_grade(as_user):
    course = Course.query.filter_by(code="SEG-101").one()
    enrollment = Enrollment.query.filter_by(course_id=course.id).first()
    assert as_user("admin").post(f"/cursos/{course.id}/notas/{enrollment.id}", data={"grade": "100"}).status_code == 403


def test_student_cannot_escalate_privileges(as_user):
    c = as_user("est1")
    me = user_id("est1")
    assert c.post(f"/admin/usuarios/{me}/rol", data={"role": "admin"}).status_code == 403
    assert c.post("/admin/usuarios", data={"username": "x1x", "full_name": "X", "email": "x@example.test", "role": "admin", "password": "una-clave-larga-123"}).status_code == 403
    db.session.expire_all()
    assert db.session.get(User, me).role == "estudiante"


def test_admin_role_change_is_validated_audited_and_forces_relogin(as_user):
    c = as_user("admin")
    target = user_id("est4")
    c.post(f"/admin/usuarios/{target}/rol", data={"role": "superusuario"})
    db.session.expire_all()
    assert db.session.get(User, target).role == "estudiante"
    c.post(f"/admin/usuarios/{target}/rol", data={"role": "docente"})
    db.session.expire_all()
    user = db.session.get(User, target)
    assert user.role == "docente" and user.session_token is None
    assert AuditLog.query.filter_by(action="role_change").count() == 1


def test_admin_cannot_change_own_role_or_deactivate_self(as_user):
    c = as_user("admin")
    me = user_id("admin")
    c.post(f"/admin/usuarios/{me}/rol", data={"role": "estudiante"})
    c.post(f"/admin/usuarios/{me}/estado")
    db.session.expire_all()
    user = db.session.get(User, me)
    assert user.role == "admin" and user.active


def test_admin_deactivates_and_reactivates_user(as_user):
    c = as_user("admin")
    target = user_id("est2")
    c.post(f"/admin/usuarios/{target}/estado")
    db.session.expire_all()
    assert db.session.get(User, target).active is False
    c.post(f"/admin/usuarios/{target}/estado")
    db.session.expire_all()
    assert db.session.get(User, target).active is True
