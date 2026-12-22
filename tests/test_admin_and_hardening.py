from app.extensions import db
from app.models import AuditLog, Course, Enrollment, User

from .conftest import PASSWORD, login, user_id


def test_admin_creates_user_with_hashed_password(as_user, app):
    c = as_user("admin")
    new_password = "otra-clave-larga-456"
    response = c.post("/admin/usuarios", data={"username": "nuevo1", "full_name": "Nuevo Usuario", "email": "n@example.test", "role": "estudiante", "password": new_password})
    assert response.status_code == 302
    created = User.query.filter_by(username="nuevo1").one()
    assert new_password not in created.password_hash and created.password_hash.startswith("$argon2id$")
    assert login(app.test_client(), "nuevo1", new_password).status_code == 302


def test_admin_user_validation_and_duplicates(as_user):
    c = as_user("admin")
    short = c.post("/admin/usuarios", data={"username": "corto1", "full_name": "C", "email": "c@example.test", "role": "estudiante", "password": "corta"})
    assert short.status_code == 200 and User.query.filter_by(username="corto1").count() == 0
    dup = c.post("/admin/usuarios", data={"username": "est1", "full_name": "Dup", "email": "d@example.test", "role": "estudiante", "password": "una-clave-larga-123"}, follow_redirects=True)
    assert "ya existe" in dup.get_data(as_text=True)


def test_search_is_safe_against_sql_injection(as_user):
    c = as_user("admin")
    page = c.get("/admin/usuarios", query_string={"q": "' OR '1'='1"})
    assert page.status_code == 200
    assert "est1" not in page.get_data(as_text=True)
    assert "Camila" in c.get("/admin/usuarios", query_string={"q": "camila"}).get_data(as_text=True)


def test_output_is_escaped_against_xss(as_user):
    User.query.filter_by(username="est3").one().full_name = "<script>alert(1)</script>"
    db.session.commit()
    page = as_user("admin").get("/admin/usuarios").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page


def test_admin_manages_courses_and_enrollments(as_user):
    c = as_user("admin")
    teacher = user_id("docente2")
    assert c.get("/admin/cursos").status_code == 200
    c.post("/admin/cursos", data={"code": "NEW-1", "name": "Curso Nuevo", "teacher_id": teacher})
    course = Course.query.filter_by(code="NEW-1").one()
    c.post("/admin/cursos", data={"code": "NEW-1", "name": "Repetido", "teacher_id": teacher})
    assert Course.query.filter_by(code="NEW-1").count() == 1
    c.post("/admin/cursos", data={"course_id": course.id, "student_id": user_id("est1")})
    assert Enrollment.query.filter_by(course_id=course.id).count() == 1
    c.post("/admin/cursos", data={"course_id": course.id, "student_id": user_id("est1")})
    assert Enrollment.query.filter_by(course_id=course.id).count() == 1
    c.post("/admin/cursos", data={"course_id": 9999, "student_id": user_id("est1")})
    assert Enrollment.query.filter_by(course_id=9999).count() == 0


def test_audit_page_lists_events(as_user):
    page = as_user("admin").get("/admin/auditoria").get_data(as_text=True)
    assert "login_ok" in page


def test_teacher_and_student_pages_render(as_user):
    assert "SEG-101" in as_user("docente1").get("/cursos").get_data(as_text=True)
    assert "Aplicaciones Seguras" in as_user("est1").get("/mi-expediente").get_data(as_text=True)


def test_security_headers_present(client):
    response = client.get("/login")
    for header in ("Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy", "Permissions-Policy"):
        assert header in response.headers
    assert "script-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["Cache-Control"] == "no-store"


def test_hsts_only_when_secure(app):
    app.config["SESSION_COOKIE_SECURE"] = True
    assert "Strict-Transport-Security" in app.test_client().get("/login").headers


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200 and response.get_json() == {"status": "ok"}


def test_errors_do_not_leak_internals(app, client):
    @app.route("/boom")
    def boom():
        raise RuntimeError("detalle-interno-secreto")

    body = client.get("/boom")
    assert body.status_code == 500
    text = body.get_data(as_text=True)
    assert "detalle-interno-secreto" not in text and "Traceback" not in text
    not_found = client.get("/no-existe")
    assert not_found.status_code == 404 and "Traceback" not in not_found.get_data(as_text=True)
    assert client.post("/health").status_code == 405


def test_seed_requires_long_password(app):
    import pytest

    from app.seed import seed_demo

    with pytest.raises(ValueError):
        seed_demo("corta")
