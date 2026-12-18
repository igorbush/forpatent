import json
import random
import urllib.request
from urllib.parse import quote

from flask import Blueprint, redirect, render_template, request, session, url_for
from .auth import current_user, require_login, save_avatar
from .extensions import db
from .models import Progress, Word

main_bp = Blueprint("main", __name__)

WORD_INFO_CACHE = {}


def fetch_word_info(word):
    if word in WORD_INFO_CACHE:
        return WORD_INFO_CACHE[word]
    result = None
    for host in ["en.wiktionary.org", "ru.wiktionary.org"]:
        url = (
            "https://" + host + "/w/api.php?action=query&prop=extracts&explaintext=1&exintro=1&titles="
            + quote(word) + "&format=json"
        )
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "KomikivLab/1.0"})
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read().decode("utf-8"))
        except Exception:
            continue
        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            extract = page.get("extract", "").strip()
            if "missing" not in page and extract:
                result = {
                    "text": extract[:600],
                    "source": "https://" + host + "/wiki/" + quote(word),
                    "host": host,
                }
                break
        if result:
            break
    WORD_INFO_CACHE[word] = result
    return result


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

    word_info = None
    if selected:
        try:
            word_info = fetch_word_info(selected.komi)
        except Exception:
            word_info = None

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
        word_info=word_info,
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

    known = Progress.query.filter_by(user_id=user.id).count()
    if known >= 10:
        level = "Мастер слова"
    elif known >= 6:
        level = "Знаток"
    elif known >= 3:
        level = "Ученик"
    else:
        level = "Новичок"
    badges = []
    if known >= 3:
        badges.append("Первые шаги: 3 слова")
    if known >= 6:
        badges.append("Серия знаний: 6 слов")
    if known >= 10:
        badges.append("Мастер слова: 10 слов")
    stats = [("Выучено слов", known), ("Всего слов", Word.query.count()), ("Ваш уровень", level)]
    return render_template("profile.html", user=user, stats=stats, badges=badges)
