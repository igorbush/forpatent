from .extensions import db
from .models import Check, User


def seed_data():
    demo = User.query.filter_by(username="demo").first()
    if demo is None:
        demo = User(username="demo")
        demo.set_password("demo1234")
        db.session.add(demo)
        db.session.commit()

    if Check.query.count() == 0:
        rows = [
            Check(user_id=demo.id, city="Сыктывкар", temp=-30, wind=10, feels=-33, age_group="средняя", advice="Обычная учёба, тёплая одежда"),
            Check(user_id=demo.id, city="Воркута", temp=-38, wind=15, feels=-42, age_group="средняя", advice="Остаться дома"),
            Check(user_id=demo.id, city="Ухта", temp=-25, wind=5, feels=-27, age_group="старшая", advice="Обычная учёба, тёплая одежда"),
        ]
        db.session.add_all(rows)
        db.session.commit()
