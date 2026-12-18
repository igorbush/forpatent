import hashlib
import urllib.request

from flask import Blueprint, redirect, render_template, request, url_for
from .auth import current_user, require_login, save_avatar
from .extensions import db
from .models import Attempt, Question

main_bp = Blueprint("main", __name__)


def password_score(password):
    score = 0
    if len(password) >= 8:
        score = score + 1
    if len(password) >= 12:
        score = score + 1
    for ch in password:
        if ch.isdigit():
            score = score + 1
            break
    for ch in password:
        if ch.isupper():
            score = score + 1
            break
    for ch in password:
        if not ch.isalnum():
            score = score + 1
            break
    return score


def leak_count(password):
    digest = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix = digest[:5]
    suffix = digest[5:]
    url = "https://api.pwnedpasswords.com/range/" + prefix
    req = urllib.request.Request(url, headers={"User-Agent": "CyberHygiene89/1.0"})
    with urllib.request.urlopen(req, timeout=5) as response:
        body = response.read().decode("utf-8")
    for line in body.splitlines():
        parts = line.split(":")
        if parts[0].strip().upper() == suffix:
            return int(parts[1])
    return 0


def load_attempts(user):
    attempts = []
    best = 0
    if user:
        attempts = Attempt.query.filter_by(user_id=user.id).order_by(Attempt.id.desc()).limit(20).all()
        for attempt in attempts:
            if attempt.score > best:
                best = attempt.score
    return attempts, best


@main_bp.route("/")
def index():
    user = current_user()
    questions = Question.query.order_by(Question.id).all()
    attempts, best = load_attempts(user)
    return render_template(
        "index.html", questions=questions, attempts=attempts, result=None, user=user, best=best
    )


@main_bp.route("/check-password", methods=["POST"])
def check_password():
    user = current_user()
    password = request.form.get("password", "")
    score = password_score(password)
    if score <= 1:
        text = "Слабый пароль"
    elif score <= 3:
        text = "Средний пароль"
    else:
        text = "Хороший пароль"
    questions = Question.query.order_by(Question.id).all()
    attempts, best = load_attempts(user)
    try:
        leaks = leak_count(password) if password else None
    except Exception:
        leaks = None
    result = {"score": score, "text": text, "leaks": leaks}
    return render_template(
        "index.html", questions=questions, attempts=attempts, result=result, user=user, best=best
    )


@main_bp.route("/quiz", methods=["POST"])
def quiz():
    denied = require_login()
    if denied:
        return denied
    user = current_user()
    questions = Question.query.order_by(Question.id).all()
    score = 0
    details = []
    for question in questions:
        given = request.form.get("q" + str(question.id), type=int)
        right = given == question.correct_index
        if right:
            score = score + 1
        your_text = ""
        options = question.option_list
        if given is not None and 0 <= given < len(options):
            your_text = options[given]
        details.append(
            {
                "question": question.question,
                "your": your_text,
                "correct": options[question.correct_index],
                "explanation": question.explanation,
                "right": right,
            }
        )

    db.session.add(Attempt(user_id=user.id, score=score, total=len(questions)))
    db.session.commit()
    attempts, best = load_attempts(user)
    return render_template(
        "index.html",
        questions=questions,
        attempts=attempts,
        result=None,
        user=user,
        best=best,
        quiz_result={"score": score, "total": len(questions), "details": details},
    )


@main_bp.route("/add-question", methods=["POST"])
def add_question():
    denied = require_login()
    if denied:
        return denied
    question = request.form.get("question", "").strip()
    option1 = request.form.get("option1", "").strip()
    option2 = request.form.get("option2", "").strip()
    option3 = request.form.get("option3", "").strip()
    explanation = request.form.get("explanation", "").strip()
    try:
        correct_index = int(request.form.get("correct_index", "0"))
    except ValueError:
        correct_index = 0
    if question and option1 and option2 and option3 and correct_index in [0, 1, 2]:
        options = option1 + "|" + option2 + "|" + option3
        db.session.add(
            Question(question=question, options=options, correct_index=correct_index, explanation=explanation)
        )
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/delete-question/<int:question_id>", methods=["POST"])
def delete_question(question_id):
    denied = require_login()
    if denied:
        return denied
    question = db.session.get(Question, question_id)
    if question:
        db.session.delete(question)
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/delete-attempt/<int:attempt_id>", methods=["POST"])
def delete_attempt(attempt_id):
    denied = require_login()
    if denied:
        return denied
    user = current_user()
    attempt = Attempt.query.filter_by(id=attempt_id, user_id=user.id).first()
    if attempt:
        db.session.delete(attempt)
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/profile", methods=["GET", "POST"])
def profile():
    denied = require_login()
    if denied:
        return denied
    user = current_user()
    if request.method == "POST":
        user.bio = request.form.get("bio", "").strip()[:300]
        avatar = request.files.get("avatar")
        if avatar and avatar.filename:
            saved = save_avatar(avatar, user.id)
            if saved:
                user.avatar_filename = saved
        db.session.commit()
        return redirect(url_for("main.profile"))

    attempts = Attempt.query.filter_by(user_id=user.id).all()
    best = 0
    total_score = 0
    for attempt in attempts:
        total_score = total_score + attempt.score
        if attempt.score > best:
            best = attempt.score
    if best >= 5:
        rank = "Киберэксперт"
    elif best >= 3:
        rank = "Кибербоец"
    elif attempts:
        rank = "Новобранец"
    else:
        rank = "Ещё без игры"
    badges = []
    if attempts:
        badges.append("Первая игра пройдена")
    if best >= 3:
        badges.append("Точный глаз: 3+ правильных ответа")
    if best >= 5:
        badges.append("Киберэксперт: максимум в раунде")
    stats = [("Игр сыграно", len(attempts)), ("Лучший результат", best), ("Всего баллов", total_score), ("Ранг", rank)]
    return render_template("profile.html", user=user, stats=stats, badges=badges)
