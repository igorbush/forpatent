from .extensions import db
from .models import User, Word


def seed_data():
    if not User.query.filter_by(username="demo").first():
        demo = User(username="demo")
        demo.set_password("demo1234")
        db.session.add(demo)
        db.session.commit()

    if Word.query.count() == 0:
        words = [
            Word(komi="горт", russian="дом", info="основа слова"),
            Word(komi="ва", russian="вода", info="основа слова"),
            Word(komi="морт", russian="человек", info="основа слова"),
            Word(komi="ю", russian="река", info="основа слова"),
            Word(komi="пу", russian="дерево", info="основа слова"),
            Word(komi="сутки", russian="день", info="основа слова"),
            Word(komi="рыт", russian="вечер", info="основа слова"),
            Word(komi="кодз", russian="звезда", info="основа слова"),
        ]
        db.session.add_all(words)
        db.session.commit()
