from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user

from app.extensions import db
from app.models import Role, User


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("student.profile"))
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not full_name or not email or not password:
            flash("Заполните все поля.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("Пользователь с таким email уже существует.", "danger")
        else:
            user = User(full_name=full_name, email=email, role=Role.STUDENT)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Регистрация выполнена.", "success")
            return redirect(url_for("student.profile"))
    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("student.profile"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Неверный email или пароль.", "danger")
        elif not user.is_active:
            flash("Пользователь отключён.", "danger")
        else:
            login_user(user)
            flash("Вход выполнен.", "success")
            if user.role == Role.ADMIN:
                return redirect(url_for("admin.dashboard"))
            if user.role == Role.TEACHER:
                return redirect(url_for("teacher.events"))
            return redirect(url_for("student.profile"))
    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    logout_user()
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("public.index"))
