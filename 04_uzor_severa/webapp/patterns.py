import json
import urllib.request
from io import BytesIO
from urllib.parse import urlencode
from xml.sax.saxutils import escape as xml_escape

from flask import Blueprint, Response, redirect, render_template, request, session, url_for
from PIL import Image, ImageDraw, ImageFont
from .auth import current_user, require_login, save_avatar
from .extensions import db
from .models import Pattern, Symbol

main_bp = Blueprint("main", __name__)


def make_pattern(main_picture, second_picture, rows):
    lines = []
    for row in range(rows):
        line = main_picture * 2 + " "
        for col in range(8):
            if (row + col) % 2 == 0:
                line = line + main_picture + second_picture
            else:
                line = line + second_picture + main_picture
        line = line + " " + main_picture * 2
        lines.append(line)
    return "\n".join(lines)


def fetch_commons():
    params = urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": "коми орнамент",
            "gsrnamespace": 6,
            "gsrlimit": 6,
            "prop": "imageinfo",
            "iiprop": "url",
            "iiurlwidth": 500,
            "format": "json",
        }
    )
    url = "https://commons.wikimedia.org/w/api.php?" + params
    req = urllib.request.Request(url, headers={"User-Agent": "UzorSevera/1.0"})
    with urllib.request.urlopen(req, timeout=4) as response:
        data = json.loads(response.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    ordered = []
    for page in pages.values():
        ordered.append((page.get("index", 99), page))
    ordered.sort(key=lambda row: row[0])

    items = []
    for number, page in ordered:
        info_list = page.get("imageinfo", [])
        if not info_list:
            continue
        info = info_list[0]
        title = page.get("title", "").replace("File:", "")
        items.append({"title": title, "thumb": info.get("thumburl", ""), "url": info.get("url", "")})
    return items


def second_picture_for(selected):
    river = Symbol.query.filter_by(name="Река").first()
    if river and selected and selected.name != "Река":
        return river.picture
    return "·"


@main_bp.route("/")
def index():
    user = current_user()
    symbols = Symbol.query.order_by(Symbol.name).all()
    patterns = []
    if user:
        patterns = Pattern.query.filter_by(user_id=user.id).order_by(Pattern.id.desc()).all()

    symbol_id = request.args.get("symbol_id", type=int)
    selected = None
    if symbol_id:
        selected = db.session.get(Symbol, symbol_id)
    if selected is None and symbols:
        selected = symbols[0]

    try:
        rows = int(request.args.get("rows", "5"))
    except ValueError:
        rows = 5
    if rows < 3:
        rows = 3
    if rows > 9:
        rows = 9

    pattern = ""
    if selected:
        pattern = make_pattern(selected.picture, second_picture_for(selected), rows)

    try:
        commons_items = fetch_commons()
    except Exception:
        commons_items = []

    return render_template(
        "index.html",
        symbols=symbols,
        patterns=patterns,
        selected=selected,
        pattern=pattern,
        rows=rows,
        commons_items=commons_items,
        user=user,
    )


@main_bp.route("/pattern.svg")
def pattern_svg():
    symbol_id = request.args.get("symbol_id", type=int)
    symbol = db.session.get(Symbol, symbol_id) if symbol_id else None
    if symbol is None:
        return redirect(url_for("main.index"))
    try:
        rows = int(request.args.get("rows", "5"))
    except ValueError:
        rows = 5
    if rows < 3:
        rows = 3
    if rows > 9:
        rows = 9
    text = make_pattern(symbol.picture, second_picture_for(symbol), rows)
    lines = text.split("\n")
    height = 40 + len(lines) * 30
    parts = []
    parts.append('<?xml version="1.0" encoding="UTF-8"?>')
    parts.append('<svg xmlns="http://www.w3.org/2000/svg" width="900" height="' + str(height) + '" viewBox="0 0 900 ' + str(height) + '">')
    parts.append('<rect width="900" height="' + str(height) + '" fill="#fff7e8"/>')
    y = 35
    for line in lines:
        parts.append('<text x="20" y="' + str(y) + '" font-family="monospace" font-size="24" fill="#7c2d12">' + xml_escape(line) + "</text>")
        y = y + 30
    parts.append("</svg>")
    svg = "\n".join(parts)
    return Response(svg, mimetype="image/svg+xml", headers={"Content-Disposition": "attachment; filename=pattern.svg"})


@main_bp.route("/pattern.png")
def pattern_png():
    symbol_id = request.args.get("symbol_id", type=int)
    symbol = db.session.get(Symbol, symbol_id) if symbol_id else None
    if symbol is None:
        return redirect(url_for("main.index"))
    try:
        rows = int(request.args.get("rows", "5"))
    except ValueError:
        rows = 5
    if rows < 3:
        rows = 3
    if rows > 9:
        rows = 9

    text = make_pattern(symbol.picture, second_picture_for(symbol), rows)
    lines = text.split("\n")
    width = 1000
    height = 190 + len(lines) * 56
    image = Image.new("RGB", (width, height), (255, 247, 232))
    draw = ImageDraw.Draw(image)
    colors = [(194, 65, 12), (250, 204, 21), (63, 98, 18)]
    x = 0
    while x < width:
        for color in colors:
            draw.rectangle([x, 0, x + 24, 26], fill=color)
            draw.rectangle([x, height - 26, x + 24, height], fill=color)
            x = x + 24
    try:
        font = ImageFont.load_default(size=30)
    except TypeError:
        font = ImageFont.load_default()
    y = 70
    for line in lines:
        line_width = draw.textlength(line, font=font)
        draw.text(((width - line_width) / 2, y), line, fill=(124, 45, 18), font=font)
        y = y + 56

    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)
    return Response(output.getvalue(), mimetype="image/png", headers={"Content-Disposition": "attachment; filename=pattern.png"})


@main_bp.route("/save", methods=["POST"])
def save_pattern():
    denied = require_login()
    if denied:
        return denied
    title = request.form.get("title", "").strip()
    symbol_id = request.form.get("symbol_id", type=int)
    try:
        rows = int(request.form.get("rows", "5"))
    except ValueError:
        rows = 5
    if rows < 3:
        rows = 3
    if rows > 9:
        rows = 9

    symbol = db.session.get(Symbol, symbol_id) if symbol_id else None
    if symbol and title:
        pattern = make_pattern(symbol.picture, second_picture_for(symbol), rows)
        db.session.add(
            Pattern(
                user_id=session["user_id"],
                title=title,
                symbol_name=symbol.name,
                pattern_text=pattern,
            )
        )
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/add-symbol", methods=["POST"])
def add_symbol():
    denied = require_login()
    if denied:
        return denied
    name = request.form.get("name", "").strip()
    picture = request.form.get("picture", "").strip()
    meaning = request.form.get("meaning", "").strip()
    district = request.form.get("district", "").strip()
    if name and picture and meaning:
        db.session.add(Symbol(name=name, picture=picture[0], meaning=meaning, district=district))
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/delete-pattern/<int:pattern_id>", methods=["POST"])
def delete_pattern(pattern_id):
    denied = require_login()
    if denied:
        return denied
    pattern = Pattern.query.filter_by(id=pattern_id, user_id=session["user_id"]).first()
    if pattern:
        db.session.delete(pattern)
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

    pattern_count = Pattern.query.filter_by(user_id=user.id).count()
    if pattern_count >= 10:
        level = "Хранитель узоров"
    elif pattern_count >= 5:
        level = "Мастер"
    elif pattern_count >= 1:
        level = "Ученик мастера"
    else:
        level = "Гость мастерской"
    badges = []
    if pattern_count >= 1:
        badges.append("Первый узор сохранён")
    if pattern_count >= 5:
        badges.append("Мастер: 5 узоров")
    if pattern_count >= 10:
        badges.append("Хранитель узоров: 10 узоров")
    stats = [("Сохранено узоров", pattern_count), ("Знаков в базе", Symbol.query.count()), ("Ваш уровень", level)]
    return render_template("profile.html", user=user, stats=stats, badges=badges)
