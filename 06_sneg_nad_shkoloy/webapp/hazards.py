from flask import Blueprint, Response, redirect, render_template, request, url_for
from .auth import current_user, require_login
from .extensions import db
from .models import Hazard

main_bp = Blueprint("main", __name__)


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
    if name and size > 0 and people > 0 and coords_ok:
        db.session.add(
            Hazard(reporter_id=user.id, name=name, size=size, people=people, lat=lat, lon=lon)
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
        db.session.delete(hazard)
        db.session.commit()
    return redirect(url_for("main.index"))
