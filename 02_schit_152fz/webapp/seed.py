from .extensions import db
from .models import User


def seed_data():
    if not User.query.filter_by(username="demo").first():
        demo = User(username="demo")
        demo.set_password("demo1234")
        db.session.add(demo)
        db.session.commit()
