import json
import time
import urllib.request
from urllib.parse import urlencode
from xml.sax.saxutils import escape as xml_escape

from flask import Blueprint, Response, redirect, render_template, request, session, url_for
from .auth import current_user, require_login, save_avatar
from .extensions import db
from .models import Favorite, Place, Route

main_bp = Blueprint("main", __name__)

WEATHER_CACHE = {}


def search_places(query):
    params = urlencode({"q": query, "format": "jsonv2", "limit": 5, "countrycodes": "ru", "accept-language": "ru"})
    url = "https://nominatim.openstreetmap.org/search?" + params
    req = urllib.request.Request(url, headers={"User-Agent": "KomitropaSchool/1.0"})
    with urllib.request.urlopen(req, timeout=5) as response:
        data = json.loads(response.read().decode("utf-8"))
    results = []
    for item in data:
        display = item.get("display_name", "")
        results.append(
            {
                "name": display.split(",")[0] if display else query,
                "display": display,
                "lat": item.get("lat", ""),
                "lon": item.get("lon", ""),
                "kind": item.get("type", item.get("class", "")),
            }
        )
    return results


def fetch_weather(lat, lon):
    key = str(lat) + "," + str(lon)
    now = time.time()
    cached = WEATHER_CACHE.get(key)
    if cached and now - cached[0] < 600:
        return cached[1], cached[2]
    url = "https://api.open-meteo.com/v1/forecast?latitude=" + str(lat) + "&longitude=" + str(lon) + "&current=temperature_2m,wind_speed_10m&wind_speed_unit=ms"
    req = urllib.request.Request(url, headers={"User-Agent": "Komitropa/1.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
    temp = round(data["current"]["temperature_2m"])
    wind = round(data["current"]["wind_speed_10m"])
    WEATHER_CACHE[key] = (now, temp, wind)
    return temp, wind


def build_edges(season):
    edges = []
    for route in Route.query.all():
        if season == "winter":
            factor = route.winter_factor
        else:
            factor = route.summer_factor
        hours = route.km / 50 * factor
        edges.append((route.start_place.name, route.finish_place.name, hours, route.km, route.danger))
    return edges


def find_dijkstra(edges, start, finish):
    graph = {}
    places = []
    info = {}
    for a, b, hours, km, danger in edges:
        if a not in graph:
            graph[a] = []
        if b not in graph:
            graph[b] = []
        graph[a].append((b, hours))
        graph[b].append((a, hours))
        key = tuple(sorted((a, b)))
        info[key] = (km, danger)
        if a not in places:
            places.append(a)
        if b not in places:
            places.append(b)
    if start not in graph or finish not in graph:
        return [], 0, 0, []

    dist = {}
    prev = {}
    for place in places:
        dist[place] = 1000000
    dist[start] = 0
    visited = []

    while len(visited) < len(places):
        current = ""
        best = 1000000
        for place in places:
            if place not in visited and dist[place] < best:
                best = dist[place]
                current = place
        if current == "":
            break
        visited.append(current)
        if current == finish:
            break
        for neighbor, hours in graph[current]:
            new_dist = dist[current] + hours
            if new_dist < dist[neighbor]:
                dist[neighbor] = new_dist
                prev[neighbor] = current

    if dist.get(finish, 1000000) >= 1000000:
        return [], 0, 0, []

    path = [finish]
    while path[-1] != start:
        if path[-1] not in prev:
            return [], 0, 0, []
        path.append(prev[path[-1]])
    path.reverse()

    total_km = 0
    dangers = []
    for i in range(len(path) - 1):
        key = tuple(sorted((path[i], path[i + 1])))
        km, danger = info.get(key, (0, ""))
        total_km = total_km + km
        if danger and danger not in dangers:
            dangers.append(danger)
    return path, round(dist[finish], 1), round(total_km, 1), dangers


@main_bp.route("/")
def index():
    user = current_user()
    places = Place.query.order_by(Place.name).all()
    routes = Route.query.all()

    place_query = request.args.get("place_q", "").strip()
    place_results = []
    if place_query:
        try:
            place_results = search_places(place_query)
        except Exception:
            place_results = []

    start = request.args.get("start", places[0].name if places else "")
    finish = request.args.get("finish", places[-1].name if places else "")
    season = request.args.get("season", "summer")
    if season not in ["summer", "winter"]:
        season = "summer"

    path = []
    hours = 0
    total_km = 0
    dangers = []
    weather = None
    route_path = []
    if start and finish and start != finish:
        path, hours, total_km, dangers = find_dijkstra(build_edges(season), start, finish)
        by_name = {}
        for place in places:
            by_name[place.name] = place
        for name in path:
            place = by_name.get(name)
            if place:
                route_path.append([place.lat, place.lon])
        finish_place = by_name.get(finish)
        if path and finish_place:
            try:
                weather = fetch_weather(finish_place.lat, finish_place.lon)
            except Exception:
                weather = None

    favorites = []
    if user:
        favorites = Favorite.query.filter_by(user_id=user.id).order_by(Favorite.id.desc()).all()

    places_data = []
    for place in places:
        places_data.append({"name": place.name, "lat": place.lat, "lon": place.lon, "kind": place.kind})

    return render_template(
        "index.html",
        places=places,
        routes=routes,
        start=start,
        finish=finish,
        season=season,
        path=path,
        hours=hours,
        total_km=total_km,
        dangers=dangers,
        weather=weather,
        route_path=route_path,
        places_data=places_data,
        place_query=place_query,
        place_results=place_results,
        user=user,
        favorites=favorites,
    )


@main_bp.route("/route.gpx")
def route_file():
    start = request.args.get("start", "").strip()
    finish = request.args.get("finish", "").strip()
    season = request.args.get("season", "summer")
    if season not in ["summer", "winter"]:
        season = "summer"
    path, hours, total_km, dangers = find_dijkstra(build_edges(season), start, finish)
    if not path:
        return redirect(url_for("main.index", start=start, finish=finish, season=season))
    by_name = {}
    for place in Place.query.all():
        by_name[place.name] = place
    lines = []
    lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lines.append('<gpx version="1.1" creator="Komitropa" xmlns="http://www.topografix.com/GPX/1/1">')
    lines.append("<trk><name>" + xml_escape(start) + " - " + xml_escape(finish) + "</name><trkseg>")
    for name in path:
        place = by_name.get(name)
        if place:
            lines.append('<trkpt lat="' + str(place.lat) + '" lon="' + str(place.lon) + '"><name>' + xml_escape(place.name) + "</name></trkpt>")
    lines.append("</trkseg></trk></gpx>")
    gpx = "\n".join(lines)
    return Response(gpx, mimetype="application/gpx+xml", headers={"Content-Disposition": "attachment; filename=route.gpx"})


@main_bp.route("/memo")
def memo():
    start = request.args.get("start", "").strip()
    finish = request.args.get("finish", "").strip()
    season = request.args.get("season", "summer")
    if season not in ["summer", "winter"]:
        season = "summer"
    path, hours, total_km, dangers = find_dijkstra(build_edges(season), start, finish)
    weather = None
    finish_place = Place.query.filter_by(name=finish).first()
    if path and finish_place:
        try:
            weather = fetch_weather(finish_place.lat, finish_place.lon)
        except Exception:
            weather = None

    checklist = []
    if season == "winter":
        checklist.append("Тёплая одежда, шапка и запасные носки")
        checklist.append("Термос с горячим питьём")
        checklist.append("Пауэрбанк: телефоны на морозе разряжаются быстрее")
    else:
        checklist.append("Запас воды и головной убор")
        checklist.append("Защита от клещей и насекомых")
        checklist.append("Солнцезащитные средства")
    if hours >= 3:
        checklist.append("Перекус на весь путь")
    if weather and weather[0] <= -20:
        checklist.append("Сильный мороз: проверяйте открытые участки кожи каждые 15 минут")
    if weather and weather[1] >= 10:
        checklist.append("Сильный ветер: закройте шею и лицо")
    checklist.append("Загруженный GPX-трек или карта маршрута")
    checklist.append("Сообщите дома начало и конец маршрута")

    return render_template(
        "memo.html",
        start=start,
        finish=finish,
        season=season,
        path=path,
        hours=hours,
        total_km=total_km,
        dangers=dangers,
        weather=weather,
        checklist=checklist,
    )


@main_bp.route("/add-place", methods=["POST"])
def add_place():
    denied = require_login()
    if denied:
        return denied
    name = request.form.get("name", "").strip()
    kind = request.form.get("kind", "").strip()
    try:
        lat = float(request.form.get("lat", "0"))
        lon = float(request.form.get("lon", "0"))
    except ValueError:
        return redirect(url_for("main.index"))
    if name and -90 <= lat <= 90 and -180 <= lon <= 180 and not Place.query.filter_by(name=name).first():
        db.session.add(Place(name=name, lat=lat, lon=lon, kind=kind))
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/add", methods=["POST"])
def add_route():
    denied = require_login()
    if denied:
        return denied
    start_id = request.form.get("start_id", type=int)
    finish_id = request.form.get("finish_id", type=int)
    danger = request.form.get("danger", "").strip()
    try:
        km = float(request.form.get("km", "0"))
        summer_factor = float(request.form.get("summer_factor", "1"))
        winter_factor = float(request.form.get("winter_factor", "1"))
    except ValueError:
        return redirect(url_for("main.index"))
    if start_id and finish_id and start_id != finish_id and km > 0 and summer_factor > 0 and winter_factor > 0:
        db.session.add(
            Route(
                start_id=start_id,
                finish_id=finish_id,
                km=km,
                summer_factor=summer_factor,
                winter_factor=winter_factor,
                danger=danger,
            )
        )
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/delete/<int:route_id>", methods=["POST"])
def delete_route(route_id):
    denied = require_login()
    if denied:
        return denied
    route = db.session.get(Route, route_id)
    if route:
        db.session.delete(route)
        db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/save-favorite", methods=["POST"])
def save_favorite():
    denied = require_login()
    if denied:
        return denied
    start_name = request.form.get("start", "").strip()
    finish_name = request.form.get("finish", "").strip()
    season = request.form.get("season", "summer")
    if season not in ["summer", "winter"]:
        season = "summer"
    start_place = Place.query.filter_by(name=start_name).first()
    finish_place = Place.query.filter_by(name=finish_name).first()
    if start_place and finish_place:
        path, hours, total_km, dangers = find_dijkstra(build_edges(season), start_name, finish_name)
        if path:
            favorite = Favorite(
                user_id=session["user_id"],
                start_id=start_place.id,
                finish_id=finish_place.id,
                season=season,
                path_text=" → ".join(path),
                hours=hours,
            )
            db.session.add(favorite)
            db.session.commit()
    return redirect(url_for("main.index", start=start_name, finish=finish_name, season=season))


@main_bp.route("/delete-favorite/<int:favorite_id>", methods=["POST"])
def delete_favorite(favorite_id):
    denied = require_login()
    if denied:
        return denied
    favorite = Favorite.query.filter_by(id=favorite_id, user_id=session["user_id"]).first()
    if favorite:
        db.session.delete(favorite)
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

    favorites = Favorite.query.filter_by(user_id=user.id).all()
    total_hours = 0
    winter_count = 0
    for item in favorites:
        total_hours = total_hours + item.hours
        if item.season == "winter":
            winter_count = winter_count + 1
    badges = []
    if len(favorites) >= 1:
        badges.append("Первая тропа сохранена")
    if len(favorites) >= 3:
        badges.append("Путешественник: 3 маршрута")
    if winter_count >= 1:
        badges.append("Зимняя тропа пройдена")
    stats = [("Сохранено маршрутов", len(favorites)), ("Часов в пути", round(total_hours, 1)), ("Зимних маршрутов", winter_count)]
    return render_template("profile.html", user=user, stats=stats, badges=badges, favorites=favorites)
