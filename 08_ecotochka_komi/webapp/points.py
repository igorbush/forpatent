import uuid
from pathlib import Path

from flask import Blueprint, Response, redirect, render_template, request, url_for
from PIL import Image, ImageOps
from werkzeug.utils import secure_filename
from .auth import current_user, require_login
from .extensions import db
from .models import Point

main_bp = Blueprint("main", __name__)


def gps_decimal(values, ref):
    try:
        result = float(values[0]) + float(values[1]) / 60 + float(values[2]) / 3600
    except Exception:
        return None
    if ref in ["S", "W"]:
        result = -result
    return round(result, 6)


def save_photo(upload):
    safe_name = secure_filename(upload.filename) or "photo.jpg"
    stored_name = uuid.uuid4().hex + "_" + safe_name
    folder = Path(__file__).resolve().parent / "static" / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / stored_name
    upload.save(path)

    lat_text = ""
    lon_text = ""
    parts = []
    try:
        with Image.open(path) as image:
            exif = image.getexif()
            gps = exif.get_ifd(0x8825) if exif else {}
            if gps and 1 in gps and 3 in gps:
                lat_value = gps_decimal(gps[2], gps.get(1, ""))
                lon_value = gps_decimal(gps[4], gps.get(3, ""))
                if lat_value is not None and lon_value is not None:
                    lat_text = str(lat_value)
                    lon_text = str(lon_value)
                    parts.append("GPS из фото: " + lat_text + ", " + lon_text)
            camera = str(exif.get(0x0110, "")).strip() if exif else ""
            if camera:
                parts.append("Камера: " + camera)
            when = str(exif.get(0x0132, "")).strip() if exif else ""
            if when:
                parts.append("Дата съёмки: " + when)
            parts.append("Кадр: " + str(image.width) + "x" + str(image.height))
            fixed = ImageOps.exif_transpose(image)
            fixed.thumbnail((1000, 1000))
            fixed.save(path)
    except Exception:
        parts.append("Фото сохранено, метаданные прочитать не удалось")

    return stored_name, lat_text, lon_text, " · ".join(parts)


@main_bp.route("/")
def index():
    user = current_user()
    district = request.args.get("district", "").strip()
    status_filter = request.args.get("status", "").strip()
    query = Point.query.order_by(Point.id.desc())
    if district:
        query = query.filter(Point.district == district)
    if status_filter in ["Новая", "В работе", "Убрано"]:
        query = query.filter(Point.status == status_filter)
    else:
        status_filter = ""
    points = query.all()
    all_points = Point.query.all()

    counts = {}
    volumes = {}
    for point in all_points:
        if point.district in counts:
            counts[point.district] = counts[point.district] + 1
            volumes[point.district] = volumes[point.district] + point.volume
        else:
            counts[point.district] = 1
            volumes[point.district] = point.volume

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
        rows.append((name, counts[name], label, percent, volumes[name]))
    rows.sort(key=lambda row: (row[1], row[4]), reverse=True)

    return render_template(
        "index.html",
        points=points,
        rows=rows,
        district=district,
        status_filter=status_filter,
        total=len(all_points),
        user=user,
    )


@main_bp.route("/export.csv")
def export_csv():
    lines = ["name,district,kind,volume,status,reporter,lat,lon"]
    for point in Point.query.order_by(Point.id).all():
        reporter_name = point.reporter.username if point.reporter else ""
        row = [
            point.name.replace(",", " "),
            point.district.replace(",", " "),
            point.kind.replace(",", " "),
            str(point.volume),
            point.status,
            reporter_name.replace(",", " "),
            str(point.lat or ""),
            str(point.lon or ""),
        ]
        lines.append(",".join(row))
    text = "\n".join(lines)
    return Response(text, mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=eco-points.csv"})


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
    photo_filename = ""
    exif_text = ""
    upload = request.files.get("photo")
    if upload and upload.filename:
        photo_filename, photo_lat, photo_lon, exif_text = save_photo(upload)
        if not lat and photo_lat:
            lat = photo_lat
        if not lon and photo_lon:
            lon = photo_lon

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
                photo_filename=photo_filename,
                exif_text=exif_text,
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
        if point.photo_filename:
            folder = Path(__file__).resolve().parent / "static" / "uploads"
            (folder / point.photo_filename).unlink(missing_ok=True)
        db.session.delete(point)
        db.session.commit()
    return redirect(url_for("main.index"))
