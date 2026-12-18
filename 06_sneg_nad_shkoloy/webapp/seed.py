from sqlalchemy import inspect, text
from .extensions import db
from .models import Hazard, User



def ensure_user_columns():
    columns = [col["name"] for col in inspect(db.engine).get_columns("users")]
    if "avatar_filename" not in columns:
        db.session.execute(text("ALTER TABLE users ADD COLUMN avatar_filename VARCHAR(255) DEFAULT ''"))
        db.session.commit()
    if "bio" not in columns:
        db.session.execute(text("ALTER TABLE users ADD COLUMN bio VARCHAR(300) DEFAULT ''"))
        db.session.commit()

def ensure_photo_columns():
    columns = [col["name"] for col in inspect(db.engine).get_columns("hazards")]
    if "photo_filename" not in columns:
        db.session.execute(text("ALTER TABLE hazards ADD COLUMN photo_filename VARCHAR(255) DEFAULT ''"))
        db.session.commit()
    if "exif_text" not in columns:
        db.session.execute(text("ALTER TABLE hazards ADD COLUMN exif_text VARCHAR(500) DEFAULT ''"))
        db.session.commit()
    if "address" not in columns:
        db.session.execute(text("ALTER TABLE hazards ADD COLUMN address VARCHAR(300) DEFAULT ''"))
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

    if Hazard.query.count() == 0:
        rows = [
            Hazard(reporter_id=demo.id, name="Сосульки над входом", size=8, people=100, lat="61.6680", lon="50.8160", status="Новая"),
            Hazard(reporter_id=demo.id, name="Наледь у крыльца", size=3, people=80, lat="61.6683", lon="50.8164", status="В работе"),
            Hazard(reporter_id=demo.id, name="Сугроб у дороги", size=5, people=50, lat="61.6675", lon="50.8155", status="Новая"),
            Hazard(reporter_id=demo.id, name="Лёд на тротуаре", size=2, people=120, lat="61.6687", lon="50.8170", status="Убрано"),
        ]
        db.session.add_all(rows)
        db.session.commit()
