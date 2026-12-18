import uuid
from pathlib import Path

from flask import Blueprint, Response, redirect, render_template, request, url_for
from PIL import Image, ImageOps
from werkzeug.utils import secure_filename
from .auth import current_user, require_login
from .extensions import db
from .models import Hazard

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


def risk_score(hazard):
    if hazard.status == "Убрано":
        return 0
    return hazard.size * hazard.people


@main_bp.route("/")
def index():
    user = current_user()
    hazards = Hazard.query.order_by(Hazard.id.desc()).all()
    for hazard in hazards:
        hazard.risk = risk_score(hazard)
    hazards.sort(key=lambda item: item.risk, reverse=True)

    new_count = 0
    work_count = 0
    done_count = 0
    for hazard in hazards:
        if hazard.status == "Новая":
            new_count = new_count + 1
        if hazard.status == "В работе":
            work_count = work_count + 1
        if hazard.status == "Убрано":
            done_count = done_count + 1

    status_filter = request.args.get("status", "").strip()
    if status_filter in ["Новая", "В работе", "Убрано"]:
        hazards = [hazard for hazard in hazards if hazard.status == status_filter]
    else:
        status_filter = ""

    hazards_data = []
    for hazard in hazards:
        try:
            lat = float(hazard.lat)
            lon = float(hazard.lon)
        except (TypeError, ValueError):
            continue
        reporter_name = hazard.reporter.username if hazard.reporter else "—"
        hazards_data.append(
            {
                "name": hazard.name,
                "lat": lat,
                "lon": lon,
                "risk": hazard.risk,
                "status": hazard.status,
                "reporter": reporter_name,
                "photo": hazard.photo_filename or "",
            }
        )

    return render_template(
        "index.html",
        hazards=hazards,
        new_count=new_count,
        work_count=work_count,
        done_count=done_count,
        status_filter=status_filter,
        hazards_data=hazards_data,
        user=user,
    )


@main_bp.route("/export.csv")
def export_csv():
    lines = ["name,size,people,risk,status,reporter,lat,lon"]
    for hazard in Hazard.query.order_by(Hazard.id).all():
        reporter_name = hazard.reporter.username if hazard.reporter else ""
        row = [
            hazard.name.replace(",", " "),
            str(hazard.size),
            str(hazard.people),
            str(risk_score(hazard)),
            hazard.status,
            reporter_name.replace(",", " "),
            str(hazard.lat or ""),
            str(hazard.lon or ""),
        ]
        lines.append(",".join(row))
    text = "\n".join(lines)
    return Response(text, mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=hazards.csv"})


@main_bp.route("/add", methods=["POST"])
def add_hazard():
    denied = require_login()
    if denied:
        return denied
    user = current_user()
    name = request.form.get("name", "").strip()
    lat = request.form.get("lat", "").strip()
    lon = request.form.get("lon", "").strip()
    try:
        size = int(request.form.get("size", "1"))
        people = int(request.form.get("people", "1"))
    except ValueError:
        return redirect(url_for("main.index"))
    coords_ok = True
    if lat:
        try:
            lat_number = float(lat)
            if lat_number < -90 or lat_number > 90:
                coords_ok = False
        except ValueError:
            coords_ok = False
    if lon:
        try:
            lon_number = float(lon)
            if lon_number < -180 or lon_number > 180:
                coords_ok = False
        except ValueError:
            coords_ok = False
    photo_filename = ""
    exif_text = ""
    upload = request.files.get("photo")
    if upload and upload.filename:
        photo_filename, photo_lat, photo_lon, exif_text = save_photo(upload)
        if not lat and photo_lat:
            lat = photo_lat
        if not lon and photo_lon:
            lon = photo_lon

    if name and size > 0 and people > 0 and coords_ok:
        db.session.add(
            Hazard(
                reporter_id=user.id,
                name=name,
                size=size,
                people=people,
                lat=lat,
                lon=lon,
                photo_filename=photo_filename,
                exif_text=exif_text,
            )
        )
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/status/<int:hazard_id>", methods=["POST"])
def change_status(hazard_id):
    denied = require_login()
    if denied:
        return denied
    status = request.form.get("status", "Новая")
    if status in ["Новая", "В работе", "Убрано"]:
        hazard = db.session.get(Hazard, hazard_id)
        if hazard:
            hazard.status = status
            db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/delete/<int:hazard_id>", methods=["POST"])
def delete_hazard(hazard_id):
    denied = require_login()
    if denied:
        return denied
    hazard = db.session.get(Hazard, hazard_id)
    if hazard:
        if hazard.photo_filename:
            folder = Path(__file__).resolve().parent / "static" / "uploads"
            (folder / hazard.photo_filename).unlink(missing_ok=True)
        db.session.delete(hazard)
        db.session.commit()
    return redirect(url_for("main.index"))
