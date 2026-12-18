from sqlalchemy import inspect, text
from .extensions import db
from .models import Point, User



def ensure_user_columns():
    columns = [col["name"] for col in inspect(db.engine).get_columns("users")]
    if "avatar_filename" not in columns:
        db.session.execute(text("ALTER TABLE users ADD COLUMN avatar_filename VARCHAR(255) DEFAULT ''"))
        db.session.commit()
    if "bio" not in columns:
        db.session.execute(text("ALTER TABLE users ADD COLUMN bio VARCHAR(300) DEFAULT ''"))
        db.session.commit()

def ensure_photo_columns():
    columns = [col["name"] for col in inspect(db.engine).get_columns("points")]
    if "photo_filename" not in columns:
        db.session.execute(text("ALTER TABLE points ADD COLUMN photo_filename VARCHAR(255) DEFAULT ''"))
        db.session.commit()
    if "exif_text" not in columns:
        db.session.execute(text("ALTER TABLE points ADD COLUMN exif_text VARCHAR(500) DEFAULT ''"))
        db.session.commit()
    if "address" not in columns:
        db.session.execute(text("ALTER TABLE points ADD COLUMN address VARCHAR(300) DEFAULT ''"))
        db.session.commit()


def seed_data():
    ensure_photo_columns()
    ensure_user_columns()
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
