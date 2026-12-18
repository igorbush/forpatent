from werkzeug.security import check_password_hash, generate_password_hash
from .extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    avatar_filename = db.Column(db.String(255), default="")
    bio = db.Column(db.String(300), default="")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Place(db.Model):
    __tablename__ = "places"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), unique=True, nullable=False)
    lat = db.Column(db.Float, nullable=False)
    lon = db.Column(db.Float, nullable=False)
    kind = db.Column(db.String(80), default="населённый пункт")


class Route(db.Model):
    __tablename__ = "routes"

    id = db.Column(db.Integer, primary_key=True)
    start_id = db.Column(db.Integer, db.ForeignKey("places.id"), nullable=False)
    finish_id = db.Column(db.Integer, db.ForeignKey("places.id"), nullable=False)
    km = db.Column(db.Float, nullable=False)
    summer_factor = db.Column(db.Float, nullable=False, default=1.0)
    winter_factor = db.Column(db.Float, nullable=False, default=1.0)
    danger = db.Column(db.String(255), default="")

    start_place = db.relationship("Place", foreign_keys=[start_id])
    finish_place = db.relationship("Place", foreign_keys=[finish_id])


class Favorite(db.Model):
    __tablename__ = "favorites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    start_id = db.Column(db.Integer, db.ForeignKey("places.id"), nullable=False)
    finish_id = db.Column(db.Integer, db.ForeignKey("places.id"), nullable=False)
    season = db.Column(db.String(20), nullable=False)
    path_text = db.Column(db.Text, nullable=False)
    hours = db.Column(db.Float, nullable=False)
    created = db.Column(db.DateTime, server_default=db.func.now())
