import pytest

from app import create_app
from app.extensions import db, limiter
from app.models import AuditLog, User

from .conftest import PASSWORD, login, user_id


def test_password_is_stored_as_argon2id(app):
    assert User.query.filter_by(username="est1").one().password_hash.startswith("$argon2id$")


def test_login_ok_sets_secure_cookie_flags(client):
    response = login(client, "est1")
    assert response.status_code == 302
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


def test_production_config_requires_secret_and_secure_cookie(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    app = create_app({"TESTING": True, "SECRET_KEY": "x" * 40, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["DEBUG"] is False


def test_same_error_for_unknown_user_and_wrong_password(client):
    wrong = login(client, "est1", "incorrecta-123")
    limiter.reset()
    unknown = login(client, "no-existe", "incorrecta-123")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_data() == unknown.get_data()


def test_rate_limit_blocks_brute_force(client):
    codes = [login(client, "est1", f"intento-{i}").status_code for i in range(7)]
    assert codes[:5] == [401] * 5
    assert 429 in codes[5:]


def test_account_locks_after_five_failures(client):
    for i in range(5):
        login(client, "est2", f"mala-{i}")
    limiter.reset()  # aislar el bloqueo de la cuenta del límite por IP
    assert login(client, "est2").status_code == 401  # ni con la contraseña correcta
    assert AuditLog.query.filter_by(action="account_locked").count() == 1


def test_failed_login_is_audited_without_password(client):
    secret_attempt = "contraseña-secreta-123"
    login(client, "est1", secret_attempt)
    entry = AuditLog.query.filter_by(action="login_fail").one()
    assert secret_attempt not in (entry.detail or "")


def test_logout_invalidates_old_cookie(app, client):
    login(client, "est1")
    with client.session_transaction() as old_session:
        saved = dict(old_session)
    assert client.post("/logout").status_code == 302
    replay = app.test_client()
    with replay.session_transaction() as s:
        s.update(saved)
    assert replay.get("/mi-expediente").status_code == 302  # redirige al login


def test_deactivated_user_loses_access(app, as_user):
    client = as_user("est1")
    User.query.filter_by(username="est1").one().active = False
    db.session.commit()
    assert client.get("/mi-expediente").status_code == 302


def test_csrf_is_enforced(app):
    app.config["WTF_CSRF_ENABLED"] = True
    c = app.test_client()
    assert c.post("/login", data={"username": "est1", "password": PASSWORD}).status_code == 400


def test_session_requires_login(client):
    assert client.get("/mi-expediente").status_code == 302
    assert client.get("/admin/usuarios").status_code == 302


def test_root_and_dashboard_redirect_by_role(as_user):
    assert as_user("est1").get("/inicio").headers["Location"].endswith("/mi-expediente")
    assert as_user("docente1").get("/inicio").headers["Location"].endswith("/cursos")
    assert as_user("admin").get("/inicio").headers["Location"].endswith("/admin/usuarios")
    assert as_user("est1").get("/login").status_code == 302
