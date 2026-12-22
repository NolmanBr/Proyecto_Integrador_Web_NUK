import logging
import os
import secrets
import sys
from datetime import timedelta

from flask import Flask, g, jsonify, render_template, session
from sqlalchemy import text
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from . import admin, auth, main
from .extensions import csrf, db, limiter
from .models import User
from .security import apply_security_headers
import hmac

ERROR_TEXT = {
    400: "La solicitud no es válida o la sesión del formulario venció. Vuelve a intentarlo.",
    403: "No tienes permiso para esta acción.",
    404: "No encontramos lo que buscas.",
    405: "Acción no permitida.",
    413: "La solicitud es demasiado grande.",
    429: "Demasiados intentos. Espera un minuto antes de volver a intentarlo.",
}


def _setup_logging():
    logger = logging.getLogger("security")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(asctime)s SECURITY %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    env = os.environ.get("APP_ENV", "production")
    os.makedirs(app.instance_path, exist_ok=True)

    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///" + os.path.join(app.instance_path, "app.db")),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=(env == "production"),
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        MAX_CONTENT_LENGTH=64 * 1024,
        DEBUG=False,
    )
    if test_config:
        app.config.update(test_config)

    secret = app.config.get("SECRET_KEY") or os.environ.get("SECRET_KEY")
    if not secret:
        if env == "production":
            raise RuntimeError("Falta la variable de entorno SECRET_KEY.")
        secret = secrets.token_hex(32)  # solo desarrollo: las sesiones no sobreviven a un reinicio
    app.config["SECRET_KEY"] = secret

    if env == "production" and not app.config.get("TESTING"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)  # IP real detrás de Render

    _setup_logging()
    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(admin.bp)

    @app.before_request
    def load_user():
        g.user = None
        uid, token = session.get("uid"), session.get("tok")
        if uid and token:
            user = db.session.get(User, uid)
            if user and user.active and user.session_token and hmac.compare_digest(user.session_token, token):
                g.user = user
            else:
                session.clear()

    @app.after_request
    def headers(response):
        response = apply_security_headers(response)
        if app.config["SESSION_COOKIE_SECURE"]:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    @app.route("/health")
    @limiter.exempt
    def health():
        try:
            db.session.execute(text("SELECT 1"))
        except Exception:
            app.logger.exception("health check falló")
            return jsonify(status="error"), 503
        return jsonify(status="ok")

    @app.errorhandler(HTTPException)
    def http_error(error):
        code = error.code or 500
        message = ERROR_TEXT.get(code, "No se pudo completar la acción.")
        return render_template("error.html", code=code, message=message), code

    @app.errorhandler(Exception)
    def unexpected_error(error):
        app.logger.exception("Error no controlado")  # el detalle queda solo en los logs
        db.session.rollback()
        return render_template("error.html", code=500, message="Ocurrió un error. Inténtalo de nuevo más tarde."), 500

    with app.app_context():
        db.create_all()
        from .seed import seed_demo

        demo_password = os.environ.get("DEMO_PASSWORD")
        if os.environ.get("SEED_DEMO_DATA") == "true" and demo_password and User.query.count() == 0:
            seed_demo(demo_password)

    @app.cli.command("seed-demo")
    def seed_command():
        """Carga datos ficticios. Usa DEMO_PASSWORD o genera una contraseña aleatoria."""
        from .seed import seed_demo

        password = os.environ.get("DEMO_PASSWORD") or secrets.token_urlsafe(16)
        if User.query.count():
            print("La base de datos ya tiene usuarios; no se hizo nada.")
            return
        seed_demo(password)
        print(f"Usuarios: admin, docente1, docente2, est1..est4. Contraseña común: {password}")

    return app
