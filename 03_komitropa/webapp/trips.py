from flask import Blueprint, redirect, render_template, request, session, url_for
from .auth import current_user, require_login
from .extensions import db
from .models import Favorite, Place, Route

main_bp = Blueprint("main", __name__)


def build_edges(season):
    edges = []
    for route in Route.query.all():
        if season == "winter":
            factor = route.winter_factor
        else:
            factor = route.summer_factor
        hours = route.km / 50 * factor
        edges.append((route.start_place.name, route.finish_place.name, hours))
    return edges


def find_dijkstra(edges, start, finish):
    graph = {}
    places = []
    for a, b, hours in edges:
        if a not in graph:
            graph[a] = []
        if b not in graph:
            graph[b] = []
        graph[a].append((b, hours))
        graph[b].append((a, hours))
        if a not in places:
            places.append(a)
        if b not in places:
            places.append(b)
    if start not in graph or finish not in graph:
        return [], 0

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
        return [], 0

    path = [finish]
    while path[-1] != start:
        if path[-1] not in prev:
            return [], 0
        path.append(prev[path[-1]])
    path.reverse()
    return path, round(dist[finish], 1)


@main_bp.route("/")
def index():
    user = current_user()
    places = Place.query.order_by(Place.name).all()
    routes = Route.query.all()

    start = request.args.get("start", places[0].name if places else "")
    finish = request.args.get("finish", places[-1].name if places else "")
    season = request.args.get("season", "summer")
    if season not in ["summer", "winter"]:
        season = "summer"

    path = []
    hours = 0
    route_path = []
    if start and finish and start != finish:
        path, hours = find_dijkstra(build_edges(season), start, finish)
        by_name = {}
        for place in places:
            by_name[place.name] = place
        for name in path:
            place = by_name.get(name)
            if place:
                route_path.append([place.lat, place.lon])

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
        route_path=route_path,
        places_data=places_data,
        user=user,
        favorites=favorites,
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
        path, hours = find_dijkstra(build_edges(season), start_name, finish_name)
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
