from sqlalchemy import inspect, text
from .extensions import db
from .models import Symbol, User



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

    if Symbol.query.count() == 0:
        symbols = [
            Symbol(name="Солнце", picture="◉", meaning="свет и тепло", district="общий"),
            Symbol(name="Река", picture="≋", meaning="вода и путь", district="общий"),
            Symbol(name="Гора", picture="▲", meaning="земля и защита", district="север"),
            Symbol(name="Ромб", picture="◆", meaning="плодородие", district="юг"),
            Symbol(name="Звезда", picture="✻", meaning="небо", district="север"),
            Symbol(name="Дерево", picture="♣", meaning="лес и жизнь", district="общий"),
        ]
        db.session.add_all(symbols)
        db.session.commit()
