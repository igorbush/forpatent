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


class Symbol(db.Model):
    __tablename__ = "symbols"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    picture = db.Column(db.String(10), nullable=False)
    meaning = db.Column(db.String(255), nullable=False)
    district = db.Column(db.String(120), default="")


class Pattern(db.Model):
    __tablename__ = "patterns"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    symbol_name = db.Column(db.String(120), nullable=False)
    pattern_text = db.Column(db.Text, nullable=False)
    created = db.Column(db.DateTime, server_default=db.func.now())
