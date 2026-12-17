from .extensions import db
from .models import Point, User


def seed_data():
    demo = User.query.filter_by(username="demo").first()
    if demo is None:
        demo = User(username="demo")
        demo.set_password("demo1234")
        db.session.add(demo)
        db.session.commit()

    if Point.query.count() == 0:
        rows = [
            Point(reporter_id=demo.id, name="Мусор у реки", district="Сыктывкар", kind="бытовые отходы", volume=5, lat="61.6500", lon="50.8000", status="Новая"),
            Point(reporter_id=demo.id, name="Свалка у леса", district="Сыктывкар", kind="строительный мусор", volume=8, lat="61.6600", lon="50.8300", status="В работе"),
            Point(reporter_id=demo.id, name="Мусор у дороги", district="Ухта", kind="бытовые отходы", volume=3, lat="63.5700", lon="53.7000", status="Новая"),
            Point(reporter_id=demo.id, name="Старые шины", district="Ухта", kind="шины", volume=4, lat="63.5800", lon="53.7100", status="Новая"),
            Point(reporter_id=demo.id, name="Мусор у озера", district="Воркута", kind="бытовые отходы", volume=6, lat="67.4700", lon="64.0000", status="Убрано"),
        ]
        db.session.add_all(rows)
        db.session.commit()
