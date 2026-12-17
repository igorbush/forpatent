from flask import Blueprint, redirect, render_template, request, url_for
from .auth import current_user, require_login
from .extensions import db
from .models import Point

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    user = current_user()
    district = request.args.get("district", "").strip()
    query = Point.query.order_by(Point.id.desc())
    if district:
        query = query.filter(Point.district == district)
    points = query.all()
    all_points = Point.query.all()

    counts = {}
    for point in all_points:
        if point.district in counts:
            counts[point.district] = counts[point.district] + 1
        else:
            counts[point.district] = 1

    max_count = 1
    for count in counts.values():
        if count > max_count:
            max_count = count

    rows = []
    for name in counts:
        label = "обычная точка"
        if counts[name] >= 2:
            label = "очаг загрязнения"
        percent = round(counts[name] * 100 / max_count)
        rows.append((name, counts[name], label, percent))
    rows.sort(key=lambda row: row[1], reverse=True)

    return render_template(
        "index.html",
        points=points,
        rows=rows,
        district=district,
        total=len(all_points),
        user=user,
    )


@main_bp.route("/add", methods=["POST"])
def add_point():
    denied = require_login()
    if denied:
        return denied
    user = current_user()
    name = request.form.get("name", "").strip()
    district = request.form.get("district", "").strip()
    kind = request.form.get("kind", "").strip()
    lat = request.form.get("lat", "").strip()
    lon = request.form.get("lon", "").strip()
    try:
        volume = int(request.form.get("volume", "1"))
    except ValueError:
        volume = 1
    if name and district and volume > 0:
        db.session.add(
            Point(
                reporter_id=user.id,
                name=name,
                district=district,
                kind=kind,
                volume=volume,
                lat=lat,
                lon=lon,
            )
        )
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/status/<int:point_id>", methods=["POST"])
def change_status(point_id):
    denied = require_login()
    if denied:
        return denied
    status = request.form.get("status", "Новая")
    if status in ["Новая", "В работе", "Убрано"]:
        point = db.session.get(Point, point_id)
        if point:
            point.status = status
            db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/delete/<int:point_id>", methods=["POST"])
def delete_point(point_id):
    denied = require_login()
    if denied:
        return denied
    point = db.session.get(Point, point_id)
    if point:
        db.session.delete(point)
        db.session.commit()
    return redirect(url_for("main.index"))
