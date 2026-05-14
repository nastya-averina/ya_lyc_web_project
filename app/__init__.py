from flask import Flask
from config import Config
from app.extensions import db, login_manager
from sqlalchemy import text


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from app.routes.public import public_bp
    from app.routes.auth import auth_bp
    from app.routes.student import student_bp
    from app.routes.teacher import teacher_bp
    from app.routes.admin import admin_bp
    from app.routes.api import api_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    with app.app_context():
        db.create_all()
        # Лёгкая совместимость со старыми SQLite-БД без Alembic:
        # create_all() не добавляет новые колонки в уже существующие таблицы.
        if app.config.get("SQLALCHEMY_DATABASE_URI", "").startswith("sqlite"):
            existing_employee_cols = {row[1] for row in db.session.execute(text("PRAGMA table_info(employees)")).fetchall()}
            if "building" not in existing_employee_cols:
                db.session.execute(text("ALTER TABLE employees ADD COLUMN building VARCHAR(255)"))
            existing_event_cols = {row[1] for row in db.session.execute(text("PRAGMA table_info(events)")).fetchall()}
            if "address" not in existing_event_cols:
                db.session.execute(text("ALTER TABLE events ADD COLUMN address TEXT"))
            db.session.commit()

    return app
