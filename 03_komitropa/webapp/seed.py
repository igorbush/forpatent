from sqlalchemy import inspect, text
from .extensions import db
from .models import Place, Route, User



def ensure_user_columns():
    columns = [col["name"] for col in inspect(db.engine).get_columns("users")]
    if "avatar_filename" not in columns:
        db.session.execute(text("ALTER TABLE users ADD COLUMN avatar_filename VARCHAR(255) DEFAULT ''"))
        db.session.commit()
    if "bio" not in columns:
        db.session.execute(text("ALTER TABLE users ADD COLUMN bio VARCHAR(300) DEFAULT ''"))
        db.session.commit()

def seed_data():
    ensure_user_columns()
    if not User.query.filter_by(username="demo").first():
        demo = User(username="demo")
        demo.set_password("demo1234")
        db.session.add(demo)
        db.session.commit()

    if Place.query.count() == 0:
        places = [
            Place(name="Сыктывкар", lat=61.67, lon=50.82, kind="столица"),
            Place(name="Ыб", lat=61.49, lon=50.75, kind="село"),
            Place(name="Ухта", lat=63.57, lon=53.70, kind="город"),
            Place(name="Печора", lat=65.15, lon=57.22, kind="город"),
            Place(name="Воркута", lat=67.47, lon=64.04, kind="город"),
            Place(name="Усть-Цильма", lat=65.44, lon=52.18, kind="село"),
        ]
        db.session.add_all(places)
        db.session.commit()

    if Route.query.count() == 0:
        by_name = {}
        for place in Place.query.all():
            by_name[place.name] = place
        routes = [
            Route(start_id=by_name["Сыктывкар"].id, finish_id=by_name["Ыб"].id, km=45, summer_factor=1.0, winter_factor=1.3, danger="Участок у реки"),
            Route(start_id=by_name["Ыб"].id, finish_id=by_name["Ухта"].id, km=290, summer_factor=1.0, winter_factor=1.5, danger="Зимой дольше из-за снега"),
            Route(start_id=by_name["Сыктывкар"].id, finish_id=by_name["Ухта"].id, km=330, summer_factor=1.1, winter_factor=1.4, danger="Трасса с участками без связи"),
            Route(start_id=by_name["Ухта"].id, finish_id=by_name["Печора"].id, km=170, summer_factor=1.0, winter_factor=1.6, danger="Северный участок"),
            Route(start_id=by_name["Печора"].id, finish_id=by_name["Воркута"].id, km=560, summer_factor=1.2, winter_factor=1.9, danger="Дальняя дорога, нужна подготовка"),
            Route(start_id=by_name["Сыктывкар"].id, finish_id=by_name["Усть-Цильма"].id, km=380, summer_factor=1.1, winter_factor=1.8, danger="Зимник и переправы"),
        ]
        db.session.add_all(routes)
        db.session.commit()
