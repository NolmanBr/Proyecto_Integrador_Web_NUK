import secrets

import pytest

from app import create_app
from app.extensions import db, limiter
from app.models import User
from app.seed import seed_demo

PASSWORD = secrets.token_urlsafe(16)  # contraseña aleatoria solo para las pruebas


@pytest.fixture
def app():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": secrets.token_hex(32),
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SESSION_COOKIE_SECURE": False,
            "WTF_CSRF_ENABLED": False,
            "PROPAGATE_EXCEPTIONS": False,
        }
    )
    with app.app_context():
        db.drop_all()
        db.create_all()
        seed_demo(PASSWORD)
        limiter.reset()
        yield app
        db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username, password=PASSWORD):
    return client.post("/login", data={"username": username, "password": password})


def user_id(username):
    return User.query.filter_by(username=username).one().id


@pytest.fixture
def as_user(app):
    """Devuelve una función que entrega un cliente ya autenticado."""

    def make(username):
        c = app.test_client()
        assert login(c, username).status_code == 302
        return c

    return make
