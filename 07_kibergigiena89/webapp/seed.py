from sqlalchemy import inspect, text
from .extensions import db
from .models import Question, User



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

    if Question.query.count() == 0:
        questions = [
            Question(
                question="Письмо просит срочно ввести пароль по ссылке из письма. Что делать?",
                options="Ввести пароль|Не переходить по ссылке и проверить отправителя|Ответить письмом с паролем",
                correct_index=1,
                explanation="Пароль нельзя вводить по ссылкам из неожиданных писем.",
            ),
            Question(
                question="Какой пароль надёжнее?",
                options="qwerty123|ivan2010|Длинная фраза с цифрами и разными буквами",
                correct_index=2,
                explanation="Надёжнее длинный пароль с разными символами.",
            ),
            Question(
                question="Незнакомец в сети просит адрес школы и фото документов. Что делать?",
                options="Отправить данные|Отказать и рассказать взрослым|Согласиться ради игры",
                correct_index=1,
                explanation="Личные данные нельзя отправлять незнакомцам.",
            ),
            Question(
                question="Ссылка выглядит так: school-login.example-secure-click.xyz. Это повод...",
                options="Насторожиться и не вводить пароль|Сразу войти|Переслать друзьям",
                correct_index=0,
                explanation="Подозрительный домен может быть фишинговым.",
            ),
            Question(
                question="В общественном Wi-Fi лучше всего...",
                options="Заходить в банк с паролем|Не совершать важных покупок и не вводить пароли|Отправлять документы",
                correct_index=1,
                explanation="В открытой сети не стоит вводить важные пароли.",
            ),
        ]
        db.session.add_all(questions)
        db.session.commit()
