from sqlalchemy import inspect, text
from .extensions import db
from .models import Plant, User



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

    if Plant.query.count() == 0:
        plants = [
            Plant(name="Морошка", color="белый", season="лето", place="болото", description="Северная ягода болот. Название подсказывает место роста."),
            Plant(name="Клюква", color="розовый", season="лето", place="болото", description="Вечнозелёный кустарничек с кислыми красными ягодами осенью."),
            Plant(name="Брусника", color="розовый", season="лето", place="лес", description="Лесной кустарничек с красными ягодами."),
            Plant(name="Черника", color="белый", season="весна", place="лес", description="Небольшой лесной кустарник с тёмными ягодами."),
            Plant(name="Карликовая берёза", color="зелёный", season="весна", place="тундра", description="Низкий кустарник тундры с мелкими листьями."),
            Plant(name="Ягель", color="серый", season="весь год", place="тундра", description="Лишайник, важный корм северного оленя."),
            Plant(name="Голубика", color="белый", season="лето", place="тундра", description="Кустарничек с синими ягодами в тундре и лесу."),
            Plant(name="Можжевельник", color="зелёный", season="весь год", place="лес", description="Хвойный кустарник с тёмными шишкоягодами."),
        ]
        db.session.add_all(plants)
        db.session.commit()
