import secrets
from datetime import timedelta

from flask import Blueprint, flash, g, redirect, render_template, session, url_for

from .audit import audit
from .extensions import db, limiter
from .forms import EmptyForm, LoginForm
from .models import User, utcnow
from .security import burn_verification, check_password, login_required

bp = Blueprint("auth", __name__)

MAX_FAILED = 5
LOCK_MINUTES = 5
GENERIC_ERROR = "Usuario o contraseña incorrectos."


def _authenticate(user, password):
    """Devuelve True si las credenciales son válidas. Mismo trabajo en todos los casos."""
    if user is None:
        burn_verification(password)
        return False
    if (user.locked_until and user.locked_until > utcnow()) or not user.active:
        burn_verification(password)
        return False
    if check_password(user.password_hash, password):
        return True
    user.failed_logins += 1
    if user.failed_logins >= MAX_FAILED:
        user.locked_until = utcnow() + timedelta(minutes=LOCK_MINUTES)
        user.failed_logins = 0
        audit("account_locked", user.id, "user", user.id)
    return False


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if g.user is not None:
        return redirect(url_for("main.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        username = form.username.data.strip().lower()
        user = User.query.filter_by(username=username).first()
        if _authenticate(user, form.password.data):
            session.clear()  # nueva sesión: evita fijación de sesión
            session.permanent = True
            user.session_token = secrets.token_hex(32)
            user.failed_logins = 0
            user.locked_until = None
            session["uid"] = user.id
            session["tok"] = user.session_token
            audit("login_ok", user.id, "user", user.id)
            db.session.commit()
            return redirect(url_for("main.dashboard"))
        audit("login_fail", user.id if user else None, detail={"username": username[:40]})
        db.session.commit()
        flash(GENERIC_ERROR)
        return render_template("login.html", form=form), 401
    return render_template("login.html", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    form = EmptyForm()
    if form.validate_on_submit():
        g.user.session_token = None  # invalida la cookie en el servidor
        audit("logout", g.user.id, "user", g.user.id)
        db.session.commit()
        session.clear()
    return redirect(url_for("auth.login"))
