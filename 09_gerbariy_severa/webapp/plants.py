import json
import random
import urllib.request
from urllib.parse import urlencode

from flask import Blueprint, redirect, render_template, request, session, url_for
from PIL import Image
from .auth import current_user, require_login, save_avatar
from .extensions import db
from .models import Favorite, Plant

main_bp = Blueprint("main", __name__)

PHOTO_CACHE = {}


def fetch_commons_photo(name):
    if name in PHOTO_CACHE:
        return PHOTO_CACHE[name]
    result = None
    params = urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": name,
            "gsrnamespace": 6,
            "gsrlimit": 1,
            "prop": "imageinfo",
            "iiprop": "url",
            "iiurlwidth": 700,
            "format": "json",
        }
    )
    url = "https://commons.wikimedia.org/w/api.php?" + params
    req = urllib.request.Request(url, headers={"User-Agent": "GerbariySevera/1.0"})
    with urllib.request.urlopen(req, timeout=4) as response:
        data = json.loads(response.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        info_list = page.get("imageinfo", [])
        if info_list:
            info = info_list[0]
            result = {
                "thumb": info.get("thumburl", ""),
                "url": info.get("url", ""),
                "title": page.get("title", "").replace("File:", ""),
            }
            break
    PHOTO_CACHE[name] = result
    return result


def favorite_ids(user):
    ids = []
    if user:
        rows = Favorite.query.filter_by(user_id=user.id).all()
        for row in rows:
            ids.append(row.plant_id)
    return ids


def render_index(photo_result=None, error=""):
    user = current_user()
    color = request.args.get("color", "").strip()
    season = request.args.get("season", "").strip()
    place = request.args.get("place", "").strip()
    query = request.args.get("q", "").strip()

    plants = Plant.query.order_by(Plant.name).all()

    colors = []
    seasons = []
    places = []
    for plant in plants:
        if plant.color not in colors:
            colors.append(plant.color)
        if plant.season not in seasons:
            seasons.append(plant.season)
        if plant.place not in places:
            places.append(plant.place)

    result = list(plants)
    steps = []
    if color:
        result = [plant for plant in result if plant.color == color]
        steps.append(("Цвет", color, len(result)))
    if season:
        result = [plant for plant in result if plant.season == season]
        steps.append(("Сезон", season, len(result)))
    if place:
        result = [plant for plant in result if plant.place == place]
        steps.append(("Место", place, len(result)))
    if query:
        lowered = query.lower()
        result = [plant for plant in result if lowered in plant.name.lower()]
        steps.append(("Название", query, len(result)))

    random_plant = random.choice(result) if result else None

    return render_template(
        "index.html",
        plants=result,
        color=color,
        season=season,
        place=place,
        query=query,
        colors=colors,
        seasons=seasons,
        places=places,
        steps=steps,
        random_plant=random_plant,
        photo_result=photo_result,
        error=error,
        user=user,
        favorite_ids=favorite_ids(user),
    )


@main_bp.route("/")
def index():
    return render_index()


def classify_color(red, green, blue):
    highest = max(red, green, blue)
    lowest = min(red, green, blue)
    average = (red + green + blue) / 3
    if highest - lowest < 30:
        if average > 175:
            return "белый"
        return "серый"
    if green == highest and green >= red and green >= blue:
        return "зелёный"
    if red == highest and red > blue:
        return "розовый"
    if average > 175:
        return "белый"
    return "серый"


def analyze_photo(upload):
    image = Image.open(upload.stream).convert("RGB")
    image.thumbnail((120, 120))
    quantized = image.quantize(colors=5, method=Image.Quantize.MEDIANCUT)
    palette = quantized.getpalette()
    counts = sorted(quantized.getcolors() or [], reverse=True)
    total = 0
    for count, index in counts:
        total = total + count

    swatches = []
    for count, index in counts[:4]:
        red = palette[index * 3]
        green = palette[index * 3 + 1]
        blue = palette[index * 3 + 2]
        percent = round(count * 100 / total) if total else 0
        swatches.append(
            {
                "rgb": "rgb(" + str(red) + ", " + str(green) + ", " + str(blue) + ")",
                "percent": percent,
            }
        )

    if not counts:
        return None
    first_index = counts[0][1]
    detected = classify_color(
        palette[first_index * 3],
        palette[first_index * 3 + 1],
        palette[first_index * 3 + 2],
    )
    candidates = Plant.query.filter_by(color=detected).order_by(Plant.name).all()
    return {"swatches": swatches, "detected": detected, "candidates": candidates}


@main_bp.route("/identify-photo", methods=["POST"])
def identify_photo():
    upload = request.files.get("photo")
    if upload is None or not upload.filename:
        return render_index(error="Выберите фотографию растения.")
    try:
        result = analyze_photo(upload)
    except Exception:
        return render_index(error="Не удалось прочитать фотографию. Попробуйте другой файл.")
    if result is None:
        return render_index(error="Не удалось определить цвета на фотографии.")
    return render_index(photo_result=result)


@main_bp.route("/plant/<int:plant_id>")
def plant_page(plant_id):
    user = current_user()
    plant = db.session.get(Plant, plant_id)
    if plant is None:
        return redirect(url_for("main.index"))
    is_favorite = plant_id in favorite_ids(user)
    try:
        plant_photo = fetch_commons_photo(plant.name)
    except Exception:
        plant_photo = None
    return render_template("plant.html", plant=plant, user=user, is_favorite=is_favorite, plant_photo=plant_photo)


@main_bp.route("/favorite/<int:plant_id>", methods=["POST"])
def add_favorite(plant_id):
    denied = require_login()
    if denied:
        return denied
    if db.session.get(Plant, plant_id):
        exists = Favorite.query.filter_by(user_id=session["user_id"], plant_id=plant_id).first()
        if not exists:
            db.session.add(Favorite(user_id=session["user_id"], plant_id=plant_id))
            db.session.commit()
    return redirect(url_for("main.plant_page", plant_id=plant_id))


@main_bp.route("/unfavorite/<int:plant_id>", methods=["POST"])
def remove_favorite(plant_id):
    denied = require_login()
    if denied:
        return denied
    row = Favorite.query.filter_by(user_id=session["user_id"], plant_id=plant_id).first()
    if row:
        db.session.delete(row)
        db.session.commit()
    return redirect(url_for("main.plant_page", plant_id=plant_id))


@main_bp.route("/add", methods=["POST"])
def add_plant():
    denied = require_login()
    if denied:
        return denied
    name = request.form.get("name", "").strip()
    color = request.form.get("color", "").strip()
    season = request.form.get("season", "").strip()
    place = request.form.get("place", "").strip()
    description = request.form.get("description", "").strip()
    if name and color and season and place:
        db.session.add(
            Plant(name=name, color=color, season=season, place=place, description=description)
        )
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/delete/<int:plant_id>", methods=["POST"])
def delete_plant(plant_id):
    denied = require_login()
    if denied:
        return denied
    plant = db.session.get(Plant, plant_id)
    if plant:
        Favorite.query.filter_by(plant_id=plant_id).delete()
        db.session.delete(plant)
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

    own_favorites = Favorite.query.filter_by(user_id=user.id).count()
    if own_favorites >= 5:
        level = "Хранитель гербария"
    elif own_favorites >= 3:
        level = "Коллекционер"
    elif own_favorites >= 1:
        level = "Начинающий коллекционер"
    else:
        level = "Гость коллекции"
    badges = []
    if own_favorites >= 1:
        badges.append("Первый лист в наблюдениях")
    if own_favorites >= 3:
        badges.append("Коллекционер: 3 листа")
    if own_favorites >= 5:
        badges.append("Хранитель гербария: 5 листов")
    stats = [("В наблюдениях", own_favorites), ("Всего растений", Plant.query.count()), ("Ваш уровень", level)]
    return render_template("profile.html", user=user, stats=stats, badges=badges)
