import re
from flask import Blueprint, redirect, render_template, request, session, url_for
from .auth import current_user, require_login
from .extensions import db
from .models import Check

main_bp = Blueprint("main", __name__)

PATTERNS = [
    ("Телефоны", r"(?:\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}", "[телефон скрыт]"),
    ("Электронные почты", r"[\w.+-]+@[\w-]+\.[\w.-]+", "[почта скрыта]"),
    ("Даты рождения", r"\b\d{2}\.\d{2}\.\d{4}\b", "[дата скрыта]"),
    ("СНИЛС", r"\b\d{3}-\d{3}-\d{3}\s?\d{2}\b", "[СНИЛС скрыт]"),
]


def check_text(text):
    counts = []
    clean = text
    for name, pattern, label in PATTERNS:
        found = re.findall(pattern, clean)
        counts.append((name, len(found)))
        clean = re.sub(pattern, label, clean)
    return clean, counts


@main_bp.route("/")
def index():
    user = current_user()
    history = []
    if user:
        history = Check.query.filter_by(user_id=user.id).order_by(Check.id.desc()).limit(20).all()
    return render_template(
        "index.html",
        history=history,
        text="",
        clean_text="",
        counts=[],
        total=0,
        user=user,
    )


@main_bp.route("/check", methods=["POST"])
def check():
    denied = require_login()
    if denied:
        return denied
    text = request.form.get("text", "")
    clean_text, counts = check_text(text)
    total = 0
    for name, count in counts:
        total = total + count

    record = Check(
        user_id=session["user_id"],
        found_count=total,
        phone_count=counts[0][1],
        email_count=counts[1][1],
        date_count=counts[2][1],
        snils_count=counts[3][1],
    )
    db.session.add(record)
    db.session.commit()

    user = current_user()
    history = Check.query.filter_by(user_id=user.id).order_by(Check.id.desc()).limit(20).all()
    return render_template(
        "index.html",
        history=history,
        text=text,
        clean_text=clean_text,
        counts=counts,
        total=total,
        user=user,
    )


@main_bp.route("/delete/<int:check_id>", methods=["POST"])
def delete_check(check_id):
    denied = require_login()
    if denied:
        return denied
    record = Check.query.filter_by(id=check_id, user_id=session["user_id"]).first()
    if record:
        db.session.delete(record)
        db.session.commit()
    return redirect(url_for("main.index"))
