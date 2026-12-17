from flask import Blueprint, redirect, render_template, request, session, url_for
from .auth import current_user, require_login
from .extensions import db
from .models import Favorite, Plant

main_bp = Blueprint("main", __name__)


def favorite_ids(user):
    ids = []
    if user:
        rows = Favorite.query.filter_by(user_id=user.id).all()
        for row in rows:
            ids.append(row.plant_id)
    return ids


@main_bp.route("/")
def index():
    user = current_user()
    color = request.args.get("color", "").strip()
    season = request.args.get("season", "").strip()
    place = request.args.get("place", "").strip()

    plants = Plant.query.order_by(Plant.name).all()
    result = []
    for plant in plants:
        if color and plant.color != color:
            continue
        if season and plant.season != season:
            continue
        if place and plant.place != place:
            continue
        result.append(plant)

    return render_template(
        "index.html",
        plants=result,
        color=color,
        season=season,
        place=place,
        user=user,
        favorite_ids=favorite_ids(user),
    )


@main_bp.route("/plant/<int:plant_id>")
def plant_page(plant_id):
    user = current_user()
    plant = db.session.get(Plant, plant_id)
    if plant is None:
        return redirect(url_for("main.index"))
    is_favorite = plant_id in favorite_ids(user)
    return render_template("plant.html", plant=plant, user=user, is_favorite=is_favorite)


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
