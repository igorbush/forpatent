import json
import time
import urllib.request
from datetime import datetime
from urllib.parse import urlencode

from flask import Blueprint, redirect, render_template, request, url_for
from .auth import current_user, require_login, save_avatar
from .extensions import db
from .models import Check

main_bp = Blueprint("main", __name__)

CITIES = [
    ("Сыктывкар", 61.67, 50.82),
    ("Воркута", 67.47, 64.04),
    ("Ухта", 63.57, 53.70),
    ("Печора", 65.15, 57.22),
    ("Инта", 66.04, 60.13),
    ("Усинск", 65.99, 57.54),
    ("Сосногорск", 63.58, 53.94),
    ("Емва", 62.59, 50.86),
    ("Вуктыл", 63.98, 57.13),
    ("Микунь", 62.35, 49.57),
]

WEATHER_CACHE = {}
HOURLY_CACHE = {}


def fetch_weather(city_name, lat, lon):
    now = time.time()
    cached = WEATHER_CACHE.get(city_name)
    if cached and now - cached[0] < 600:
        return cached[1], cached[2]
    url = "https://api.open-meteo.com/v1/forecast?latitude=" + str(lat) + "&longitude=" + str(lon) + "&current=temperature_2m,wind_speed_10m&wind_speed_unit=ms"
    req = urllib.request.Request(url, headers={"User-Agent": "MorozShkola/1.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
    temp = round(data["current"]["temperature_2m"])
    wind = round(data["current"]["wind_speed_10m"])
    WEATHER_CACHE[city_name] = (now, temp, wind)
    return temp, wind


def fetch_hourly(city_name, lat, lon, age_group):
    key = city_name + "|" + age_group
    now = time.time()
    cached = HOURLY_CACHE.get(key)
    if cached and now - cached[0] < 600:
        return cached[1]
    url = "https://api.open-meteo.com/v1/forecast?latitude=" + str(lat) + "&longitude=" + str(lon) + "&hourly=temperature_2m,wind_speed_10m&wind_speed_unit=ms&forecast_days=2&timezone=auto"
    req = urllib.request.Request(url, headers={"User-Agent": "MorozShkola/1.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))

    times = data["hourly"]["time"]
    temps = data["hourly"]["temperature_2m"]
    winds = data["hourly"]["wind_speed_10m"]
    start_label = datetime.now().strftime("%Y-%m-%dT%H:00")
    start_index = 0
    for i in range(len(times)):
        if times[i] >= start_label:
            start_index = i
            break

    hourly = []
    for i in range(start_index, min(start_index + 24, len(times))):
        temp = round(temps[i])
        wind = round(winds[i])
        feels = round(temp - wind * 0.3)
        height = round((feels + 45) * 100 / 55)
        if height < 8:
            height = 8
        if height > 100:
            height = 100
        hourly.append(
            {
                "label": times[i][11:16],
                "temp": temp,
                "wind": wind,
                "feels": feels,
                "advice": make_advice(feels, age_group),
                "height": height,
            }
        )
    HOURLY_CACHE[key] = (now, hourly)
    return hourly


def search_cities(query):
    params = urlencode({"name": query, "count": 5, "language": "ru", "format": "json"})
    url = "https://geocoding-api.open-meteo.com/v1/search?" + params
    req = urllib.request.Request(url, headers={"User-Agent": "MorozShkola/1.0"})
    with urllib.request.urlopen(req, timeout=5) as response:
        data = json.loads(response.read().decode("utf-8"))
    results = []
    for item in data.get("results", []):
        parts = []
        for key in ["name", "admin1", "country"]:
            value = str(item.get(key, "")).strip()
            if value and value not in parts:
                parts.append(value)
        results.append({"label": ", ".join(parts), "lat": item.get("latitude"), "lon": item.get("longitude")})
    return results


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


def build_result(user, city, temp, wind, age_group):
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
    return {
        "city": city,
        "temp": temp,
        "wind": wind,
        "feels": feels,
        "age_group": age_group,
        "advice": advice,
        "saved": user is not None,
    }


def render_page(user, result=None, error="", city_results=None, city_query="", city_age="средняя"):
    history = own_history(user)
    dangerous, min_feels = stats_for(history)
    return render_template(
        "index.html",
        history=history,
        result=result,
        error=error,
        cities=CITIES,
        city_results=city_results or [],
        city_query=city_query,
        city_age=city_age,
        dangerous=dangerous,
        min_feels=min_feels,
        user=user,
    )


@main_bp.route("/")
def index():
    user = current_user()
    return render_page(user)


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
    result = build_result(user, city, temp, wind, age_group)
    return render_page(user, result=result)


@main_bp.route("/by-city", methods=["POST"])
def by_city():
    user = current_user()
    city_name = request.form.get("city", "").strip()
    age_group = request.form.get("age_group", "средняя")
    selected = None
    try:
        lat_value = float(request.form.get("lat", ""))
        lon_value = float(request.form.get("lon", ""))
        if city_name and -90 <= lat_value <= 90 and -180 <= lon_value <= 180:
            selected = (city_name, lat_value, lon_value)
    except ValueError:
        selected = None
    if selected is None:
        for city in CITIES:
            if city[0] == city_name:
                selected = city
    if selected is None:
        return render_page(user, error="Город не найден в списке.")
    try:
        temp, wind = fetch_weather(selected[0], selected[1], selected[2])
    except Exception:
        return render_page(user, error="Не удалось получить погоду: нет интернета или сервис недоступен. Введите температуру вручную ниже.")
    result = build_result(user, selected[0], temp, wind, age_group)
    result["from_internet"] = True
    try:
        hourly = fetch_hourly(selected[0], selected[1], selected[2], age_group)
    except Exception:
        hourly = []
    result["hourly"] = hourly
    if hourly:
        coldest = hourly[0]
        for item in hourly:
            if item["feels"] < coldest["feels"]:
                coldest = item
        result["coldest"] = coldest
    return render_page(user, result=result)


@main_bp.route("/search-city")
def search_city():
    user = current_user()
    query = request.args.get("q", "").strip()
    age_group = request.args.get("age_group", "средняя")
    if age_group not in ["младшая", "средняя", "старшая"]:
        age_group = "средняя"
    results = []
    if query:
        try:
            results = search_cities(query)
        except Exception:
            results = []
    return render_page(user, city_results=results, city_query=query, city_age=age_group)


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

    history = own_history(user)
    dangerous, min_feels = stats_for(history)
    badges = []
    if len(history) >= 1:
        badges.append("Первая проверка погоды")
    if len(history) >= 5:
        badges.append("Погодный наблюдатель: 5 проверок")
    if dangerous >= 1:
        badges.append("Заметил опасный мороз")
    stats = [("Проверок", len(history)), ("Выводов «Остаться дома»", dangerous), ("Самая низкая ощущаемая", str(min_feels) + "°")]
    return render_template("profile.html", user=user, stats=stats, badges=badges)
