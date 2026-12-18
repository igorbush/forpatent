import random

from flask import Blueprint, redirect, render_template, request, session, url_for
from .auth import current_user, require_login
from .extensions import db
from .models import Progress, Word

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    user = current_user()
    all_words = Word.query.order_by(Word.komi).all()
    query = request.args.get("q", "").strip().lower()
    words = all_words
    if query:
        words = []
        for word in all_words:
            if query in word.komi.lower() or query in word.russian.lower():
                words.append(word)

    word_id = request.args.get("word_id", type=int)
    selected = None
    if word_id:
        selected = db.session.get(Word, word_id)
    if selected is None and request.args.get("random") == "1" and all_words:
        selected = random.choice(all_words)
    if selected is None and words:
        selected = words[0]
    if selected is None and all_words:
        selected = all_words[0]

    known_ids = []
    if user:
        rows = Progress.query.filter_by(user_id=user.id).all()
        for row in rows:
            known_ids.append(row.word_id)

    training = []
    if user:
        for word in all_words:
            if word.id not in known_ids:
                training.append(word)
        random.shuffle(training)
        training = training[:8]

    training_data = []
    for word in training:
        training_data.append({"id": word.id, "komi": word.komi, "russian": word.russian})

    forms = []
    if selected:
        for suffix in ["", "ö", "лы", "ысь", "öй"]:
            forms.append(selected.komi + suffix)

    return render_template(
        "index.html",
        words=words,
        total_count=len(all_words),
        query=query,
        training=training,
        training_data=training_data,
        selected=selected,
        forms=forms,
        user=user,
        known_ids=known_ids,
    )


@main_bp.route("/add", methods=["POST"])
def add_word():
    denied = require_login()
    if denied:
        return denied
    komi = request.form.get("komi", "").strip()
    russian = request.form.get("russian", "").strip()
    info = request.form.get("info", "").strip()
    if komi and russian:
        db.session.add(Word(komi=komi, russian=russian, info=info))
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/delete/<int:word_id>", methods=["POST"])
def delete_word(word_id):
    denied = require_login()
    if denied:
        return denied
    word = db.session.get(Word, word_id)
    if word:
        Progress.query.filter_by(word_id=word_id).delete()
        db.session.delete(word)
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/learn/<int:word_id>", methods=["POST"])
def learn_word(word_id):
    denied = require_login()
    if denied:
        return denied
    exists = Progress.query.filter_by(user_id=session["user_id"], word_id=word_id).first()
    if not exists:
        db.session.add(Progress(user_id=session["user_id"], word_id=word_id))
        db.session.commit()
    return redirect(url_for("main.index", word_id=word_id))


@main_bp.route("/forget/<int:word_id>", methods=["POST"])
def forget_word(word_id):
    denied = require_login()
    if denied:
        return denied
    row = Progress.query.filter_by(user_id=session["user_id"], word_id=word_id).first()
    if row:
        db.session.delete(row)
        db.session.commit()
    return redirect(url_for("main.index", word_id=word_id))
