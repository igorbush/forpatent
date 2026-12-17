import re
from flask import Blueprint, Response, redirect, render_template, request, session, url_for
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


def snils_checksum(text_number):
    digits = []
    for ch in text_number:
        if ch.isdigit():
            digits.append(int(ch))
    total = 0
    position = 9
    for digit in digits[:9]:
        total = total + digit * position
        position = position - 1
    if total < 100:
        check = total
    elif total == 100 or total == 101:
        check = 0
    else:
        check = total % 101
        if check == 100:
            check = 0
    given = digits[9] * 10 + digits[10]
    return check == given


def suspicious_links(text):
    warnings = []
    found = re.findall(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+", text)
    for url in found:
        host = url.split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0]
        reasons = []
        if url.startswith("http://"):
            reasons.append("незащищённое соединение http")
        if re.match(r"^\d+\.\d+\.\d+\.\d+$", host):
            reasons.append("вместо домена стоит IP-адрес")
        lowered = host.lower()
        for word in ["secure", "login", "verify", "signin", "confirm", "bank"]:
            if word in lowered:
                reasons.append("в домене есть слово, похожее на страницу входа")
                break
        if len(host.split(".")) > 3:
            reasons.append("очень длинный домен с поддоменами")
        if reasons:
            warnings.append(url + " — " + ", ".join(reasons))
    return warnings


def check_text(text):
    counts = []
    clean = text
    snils_total = 0
    snils_ok = 0
    for name, pattern, label in PATTERNS:
        found = re.findall(pattern, clean)
        counts.append((name, len(found)))
        if name == "СНИЛС":
            snils_total = len(found)
            for number in found:
                if snils_checksum(number):
                    snils_ok = snils_ok + 1
        clean = re.sub(pattern, label, clean)
    links = suspicious_links(text)
    return clean, counts, links, snils_total, snils_ok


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
        warnings=[],
        snils_total=0,
        snils_ok=0,
        user=user,
    )


@main_bp.route("/download-clean", methods=["POST"])
def download_clean():
    denied = require_login()
    if denied:
        return denied
    text = request.form.get("text", "")
    return Response(text, mimetype="text/plain; charset=utf-8", headers={"Content-Disposition": "attachment; filename=cleaned.txt"})


@main_bp.route("/check", methods=["POST"])
def check():
    denied = require_login()
    if denied:
        return denied
    text = request.form.get("text", "")
    clean_text, counts, warnings, snils_total, snils_ok = check_text(text)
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
        warnings=warnings,
        snils_total=snils_total,
        snils_ok=snils_ok,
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
