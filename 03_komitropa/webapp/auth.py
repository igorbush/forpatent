import uuid
from pathlib import Path

from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename
from .extensions import db
from .models import User

auth_bp = Blueprint("auth", __name__)


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


def require_login():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    return None



def save_avatar(upload, user_id):
    name = secure_filename(upload.filename)
    if not name:
        return ""
    parts = name.rsplit(".", 1)
    if len(parts) != 2 or parts[1].lower() not in ["jpg", "jpeg", "png", "webp", "gif"]:
        return ""
    stored = str(user_id) + "_" + uuid.uuid4().hex + "_" + name
    folder = Path(__file__).resolve().parent / "static" / "avatars"
    folder.mkdir(parents=True, exist_ok=True)
    upload.save(folder / stored)
    return stored


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    error = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3:
            error = "Логин должен быть не короче 3 символов."
        elif len(password) < 4:
            error = "Пароль должен быть не короче 4 символов."
        else:
            exists = User.query.filter_by(username=username).first()
            if exists:
                error = "Такой логин уже занят."
            else:
                user = User(username=username)
                user.set_password(password)
                db.session.add(user)
                db.session.commit()
                avatar = request.files.get("avatar")
                if avatar and avatar.filename:
                    user.avatar_filename = save_avatar(avatar, user.id)
                    db.session.commit()
                session["user_id"] = user.id
                session["username"] = user.username
                return redirect(url_for("main.index"))
    return render_template("auth.html", mode="register", error=error, user=None)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user is None or not user.check_password(password):
            error = "Неверный логин или пароль."
        else:
            session["user_id"] = user.id
            session["username"] = user.username
            return redirect(url_for("main.index"))
    return render_template("auth.html", mode="login", error=error, user=None)


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.index"))
