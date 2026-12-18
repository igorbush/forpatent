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


class Check(db.Model):
    __tablename__ = "checks"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    found_count = db.Column(db.Integer, nullable=False, default=0)
    phone_count = db.Column(db.Integer, nullable=False, default=0)
    email_count = db.Column(db.Integer, nullable=False, default=0)
    date_count = db.Column(db.Integer, nullable=False, default=0)
    snils_count = db.Column(db.Integer, nullable=False, default=0)
    created = db.Column(db.DateTime, server_default=db.func.now())
