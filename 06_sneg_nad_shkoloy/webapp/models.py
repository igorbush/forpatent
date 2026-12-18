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


class Hazard(db.Model):
    __tablename__ = "hazards"

    id = db.Column(db.Integer, primary_key=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    name = db.Column(db.String(200), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    people = db.Column(db.Integer, nullable=False)
    lat = db.Column(db.String(40), default="")
    lon = db.Column(db.String(40), default="")
    status = db.Column(db.String(40), nullable=False, default="Новая")
    photo_filename = db.Column(db.String(255), default="")
    exif_text = db.Column(db.String(500), default="")
    address = db.Column(db.String(300), default="")

    reporter = db.relationship("User", foreign_keys=[reporter_id])
