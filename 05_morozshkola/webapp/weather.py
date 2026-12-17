from flask import Blueprint, redirect, render_template, request, url_for
from .auth import current_user, require_login
from .extensions import db
from .models import Check

main_bp = Blueprint("main", __name__)


def make_advice(feels, age_group):
    if age_group == "младшая":
        if feels <= -30:
            return "Остаться дома"
        if feels <= -25:
            return "Очень холодно, идти с осторожностью"
    if age_group == "средняя":
        if feels <= -40:
            return "Остаться дома"
        if feels <= -35:
            return "Очень опасно, идти с осторожностью"
    if feels <= -40:
        return "Остаться дома"
    if feels <= -35:
        return "Очень опасно, идти с осторожностью"
    if feels <= -25:
        return "Обычная учёба, тёплая одежда"
    return "Обычная учёба"


def own_history(user):
    if user is None:
        return []
    return Check.query.filter_by(user_id=user.id).order_by(Check.id.desc()).limit(30).all()


def stats_for(history):
    dangerous = 0
    min_feels = 0
    if history:
        min_feels = history[0].feels
    for row in history:
        if row.feels < min_feels:
            min_feels = row.feels
        if row.advice == "Остаться дома":
            dangerous = dangerous + 1
    return dangerous, min_feels


@main_bp.route("/")
def index():
    user = current_user()
    history = own_history(user)
    dangerous, min_feels = stats_for(history)
    return render_template(
        "index.html",
        history=history,
        result=None,
        dangerous=dangerous,
        min_feels=min_feels,
        user=user,
    )


@main_bp.route("/calculate", methods=["POST"])
def calculate():
    user = current_user()
    city = request.form.get("city", "").strip()
    age_group = request.form.get("age_group", "средняя")
    try:
        temp = int(request.form.get("temp", "0"))
        wind = int(request.form.get("wind", "0"))
    except ValueError:
        return redirect(url_for("main.index"))
    if wind < 0:
        wind = 0
    feels = round(temp - wind * 0.3)
    advice = make_advice(feels, age_group)

    if user:
        db.session.add(
            Check(
                user_id=user.id,
                city=city,
                temp=temp,
                wind=wind,
                feels=feels,
                age_group=age_group,
                advice=advice,
            )
        )
        db.session.commit()

    history = own_history(user)
    dangerous, min_feels = stats_for(history)
    result = {
        "city": city,
        "temp": temp,
        "wind": wind,
        "feels": feels,
        "age_group": age_group,
        "advice": advice,
        "saved": user is not None,
    }
    return render_template(
        "index.html",
        history=history,
        result=result,
        dangerous=dangerous,
        min_feels=min_feels,
        user=user,
    )


@main_bp.route("/delete/<int:check_id>", methods=["POST"])
def delete_check(check_id):
    denied = require_login()
    if denied:
        return denied
    user = current_user()
    record = Check.query.filter_by(id=check_id, user_id=user.id).first()
    if record:
        db.session.delete(record)
        db.session.commit()
    return redirect(url_for("main.index"))
