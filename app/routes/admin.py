from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Category, Employee, Event, EventEmployee, EventException, EventRecurrence, EventType, Registration, Role, User
from app.services.event_service import make_public_token
from app.services.export_service import build_event_registrations_xlsx
from app.services.employee_import_service import build_employee_template_xlsx, import_employees_from_xlsx
from app.services.slot_service import create_weekly_slots, generate_slots_for_event
from secrets import token_urlsafe

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required():
    if not current_user.is_authenticated or current_user.role != Role.ADMIN:
        abort(403)


def parse_dt(date_value, time_value):
    return datetime.strptime(f"{date_value} {time_value}", "%Y-%m-%d %H:%M")


@admin_bp.route("/")
@login_required
def dashboard():
    admin_required()
    upcoming_events = Event.query.order_by(Event.start_datetime.desc()).limit(8).all()
    return render_template(
        "admin/dashboard.html",
        events_count=Event.query.count(),
        employees_count=Employee.query.count(),
        users_count=User.query.filter(User.role != Role.TEACHER).count(),
        events=upcoming_events,
    )


@admin_bp.route("/events")
@login_required
def events():
    admin_required()
    q = request.args.get("q", "").strip()
    event_type = request.args.get("type", "")
    query = Event.query
    if q:
        query = query.filter(Event.title.ilike(f"%{q}%"))
    if event_type:
        query = query.filter_by(event_type=event_type)
    events = query.order_by(Event.start_datetime.desc()).all()
    return render_template("admin/events.html", events=events, event_types=EventType)


@admin_bp.route("/events/create", methods=["GET", "POST"])
@login_required
def create_event():
    admin_required()
    categories = Category.query.order_by(Category.name).all()
    employees = Employee.query.filter_by(is_active=True).order_by(Employee.full_name).all()
    if request.method == "POST":
        try:
            event_type = request.form["event_type"]
            start_dt = parse_dt(request.form["date"], request.form["start_time"])
            end_dt = parse_dt(request.form["date"], request.form["end_time"])
            if start_dt >= end_dt:
                raise ValueError("Дата и время окончания должны быть позже начала.")
            capacity = request.form.get("capacity", type=int) if event_type == EventType.LIMITED else None
            event = Event(
                public_token=make_public_token(),
                title=request.form["title"].strip(),
                description=request.form.get("description", "").strip(),
                category_id=request.form.get("category_id", type=int),
                event_type=event_type,
                start_datetime=start_dt,
                end_datetime=end_dt,
                capacity=capacity,
                requires_auth=request.form.get("requires_auth") == "on",
                address=request.form.get("address", "").strip(),
                created_by_id=current_user.id,
            )
            db.session.add(event)
            db.session.flush()

            employee_ids = request.form.getlist("employee_ids", type=int)
            for employee_id in employee_ids:
                db.session.add(EventEmployee(event_id=event.id, employee_id=employee_id))

            if event_type == EventType.SLOT_BASED:
                if not employee_ids:
                    raise ValueError("Для записи по слотам выберите сотрудников.")
                duration = request.form.get("slot_duration", type=int)
                if not duration:
                    raise ValueError("Укажите длительность одной консультации.")
                recurrence_enabled = request.form.get("recurrence_enabled") == "on"
                if recurrence_enabled:
                    weekdays = request.form.getlist("weekdays")
                    recurrence_start = datetime.strptime(request.form["recurrence_start"], "%Y-%m-%d").date()
                    recurrence_end = datetime.strptime(request.form["recurrence_end"], "%Y-%m-%d").date()
                    exception_dates = [x.strip() for x in request.form.get("exception_dates", "").splitlines() if x.strip()]
                    for value in exception_dates:
                        db.session.add(EventException(event_id=event.id, exception_date=datetime.strptime(value, "%Y-%m-%d").date(), reason="Исключение"))
                    db.session.flush()
                    db.session.add(EventRecurrence(event_id=event.id, frequency="weekly", weekdays=",".join(weekdays), start_date=recurrence_start, end_date=recurrence_end, slot_duration=duration))
                    create_weekly_slots(event, employee_ids, weekdays, recurrence_start, recurrence_end, start_dt.time(), end_dt.time(), duration)
                else:
                    generate_slots_for_event(event, employee_ids, start_dt, end_dt, duration)

            if event_type == EventType.TEACHER_OPEN and not employee_ids:
                raise ValueError("Для приёма сотрудника выберите хотя бы одного сотрудника.")

            db.session.commit()
            flash("Мероприятие создано.", "success")
            return redirect(url_for("admin.events"))
        except Exception as exc:
            db.session.rollback()
            flash(str(exc), "danger")
    return render_template("admin/event_form.html", categories=categories, employees=employees, event=None, event_types=EventType)


@admin_bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
def edit_event(event_id):
    admin_required()
    event = Event.query.get_or_404(event_id)
    categories = Category.query.order_by(Category.name).all()
    employees = Employee.query.filter_by(is_active=True).order_by(Employee.full_name).all()
    if request.method == "POST":
        try:
            event.title = request.form["title"].strip()
            event.description = request.form.get("description", "").strip()
            event.category_id = request.form.get("category_id", type=int)
            event.start_datetime = parse_dt(request.form["date"], request.form["start_time"])
            event.end_datetime = parse_dt(request.form["date"], request.form["end_time"])
            event.capacity = request.form.get("capacity", type=int) if event.event_type == EventType.LIMITED else None
            event.requires_auth = request.form.get("requires_auth") == "on"
            event.address = request.form.get("address", "").strip()
            event.is_active = request.form.get("is_active") == "on"
            EventEmployee.query.filter_by(event_id=event.id).delete()
            for employee_id in request.form.getlist("employee_ids", type=int):
                db.session.add(EventEmployee(event_id=event.id, employee_id=employee_id))
            db.session.commit()
            flash("Мероприятие обновлено.", "success")
            return redirect(url_for("admin.events"))
        except Exception as exc:
            db.session.rollback()
            flash(str(exc), "danger")
    selected_employee_ids = [link.employee_id for link in event.employee_links]
    return render_template("admin/event_form.html", categories=categories, employees=employees, event=event, selected_employee_ids=selected_employee_ids, event_types=EventType)


@admin_bp.route("/events/<int:event_id>/delete", methods=["POST"])
@login_required
def delete_event(event_id):
    admin_required()
    event = Event.query.get_or_404(event_id)
    db.session.delete(event)
    db.session.commit()
    flash("Мероприятие удалено.", "success")
    return redirect(url_for("admin.events"))


@admin_bp.route("/events/<int:event_id>/registrations")
@login_required
def event_registrations(event_id):
    admin_required()
    event = Event.query.get_or_404(event_id)
    return render_template("admin/registrations.html", event=event, registrations=event.registrations.order_by("created_at").all())


@admin_bp.route("/events/<int:event_id>/export")
@login_required
def export_event(event_id):
    admin_required()
    event = Event.query.get_or_404(event_id)
    buffer = build_event_registrations_xlsx(event)
    return send_file(buffer, as_attachment=True, download_name=f"registrations_event_{event.id}.xlsx", mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def _make_temp_password() -> str:
    return token_urlsafe(8)


def _create_or_update_employee_user(employee: Employee, email: str | None, reset_password: bool = False) -> str | None:
    email = (email or "").strip().lower()
    if not email:
        return None
    existing = User.query.filter(User.email == email, User.employee_id != employee.id).first()
    if existing:
        raise ValueError("Пользователь с таким email уже существует.")
    user = employee.user or User(full_name=employee.full_name, role=Role.TEACHER, employee=employee)
    user.full_name = employee.full_name
    user.email = email
    user.role = Role.TEACHER
    user.is_active = employee.is_active
    if not user.id:
        db.session.add(user)
        reset_password = True
    temp_password = None
    if reset_password:
        temp_password = _make_temp_password()
        user.set_password(temp_password)
    return temp_password


@admin_bp.route("/employees", methods=["GET", "POST"])
@login_required
def employees():
    admin_required()
    if request.method == "POST":
        try:
            employee = Employee(
                full_name=request.form["full_name"].strip(),
                position=request.form["position"].strip(),
                subject=request.form.get("subject", "").strip(),
                cabinet=request.form.get("cabinet", "").strip(),
                building=request.form.get("building", "").strip(),
                is_active=request.form.get("is_active", "on") == "on",
            )
            db.session.add(employee)
            db.session.flush()
            temp_password = _create_or_update_employee_user(employee, request.form.get("email"), reset_password=True)
            db.session.commit()
            if temp_password:
                flash(f"Сотрудник добавлен. Временный пароль для входа: {temp_password}", "success")
            else:
                flash("Сотрудник добавлен без учётной записи. Email можно указать позже при редактировании.", "success")
        except Exception as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        return redirect(url_for("admin.employees"))
    employees_list = Employee.query.order_by(Employee.full_name.asc()).all()
    return render_template("admin/employees.html", employees=employees_list)


@admin_bp.route("/employees/<int:employee_id>/edit", methods=["POST"])
@login_required
def edit_employee(employee_id):
    admin_required()
    employee = Employee.query.get_or_404(employee_id)
    try:
        employee.full_name = request.form["full_name"].strip()
        employee.position = request.form["position"].strip()
        employee.subject = request.form.get("subject", "").strip()
        employee.cabinet = request.form.get("cabinet", "").strip()
        employee.building = request.form.get("building", "").strip()
        employee.is_active = request.form.get("is_active") == "on"
        temp_password = _create_or_update_employee_user(employee, request.form.get("email"), reset_password=request.form.get("reset_password") == "on")
        db.session.commit()
        if temp_password:
            flash(f"Сотрудник обновлён. Новый временный пароль: {temp_password}", "success")
        else:
            flash("Сотрудник обновлён.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("admin.employees"))


@admin_bp.route("/employees/<int:employee_id>/delete", methods=["POST"])
@login_required
def delete_employee(employee_id):
    admin_required()
    employee = Employee.query.get_or_404(employee_id)
    if employee.user:
        db.session.delete(employee.user)
    db.session.delete(employee)
    db.session.commit()
    flash("Сотрудник удалён.", "success")
    return redirect(url_for("admin.employees"))


@admin_bp.route("/employees/import", methods=["POST"])
@login_required
def import_employees():
    admin_required()
    file = request.files.get("file")
    if not file or not file.filename.lower().endswith(".xlsx"):
        flash("Загрузите файл в формате .xlsx.", "danger")
        return redirect(url_for("admin.employees"))
    try:
        created, accounts = import_employees_from_xlsx(file)
        if accounts:
            passwords = "; ".join([f"{name} / {email}: {password}" for name, email, password in accounts])
            flash(f"Импорт завершён. Добавлено сотрудников: {created}. Временные пароли: {passwords}", "success")
        else:
            flash(f"Импорт завершён. Добавлено сотрудников: {created}.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("admin.employees"))


@admin_bp.route("/employees/template")
@login_required
def employee_template():
    admin_required()
    buffer = build_employee_template_xlsx()
    return send_file(buffer, as_attachment=True, download_name="employee_import_template.xlsx", mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@admin_bp.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    admin_required()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name and not Category.query.filter_by(name=name).first():
            db.session.add(Category(name=name))
            db.session.commit()
            flash("Категория добавлена.", "success")
        return redirect(url_for("admin.categories"))
    return render_template("admin/categories.html", categories=Category.query.order_by(Category.name).all())


@admin_bp.route("/users")
@login_required
def users():
    admin_required()
    users_list = User.query.filter(User.role != Role.TEACHER).order_by(User.full_name.asc()).all()
    return render_template("admin/users.html", users=users_list, roles=Role)


@admin_bp.route("/users/<int:user_id>/edit", methods=["POST"])
@login_required
def edit_user(user_id):
    admin_required()
    user = User.query.get_or_404(user_id)
    if user.role == Role.TEACHER:
        flash("Учётные записи сотрудников редактируются в разделе «Сотрудники».", "danger")
        return redirect(url_for("admin.users"))

    try:
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", user.role)

        if not full_name:
            raise ValueError("Укажите ФИО пользователя.")
        if not email:
            raise ValueError("Укажите email пользователя.")
        if role not in [Role.STUDENT, Role.ADMIN]:
            raise ValueError("Некорректная роль пользователя.")

        duplicate = User.query.filter(User.email == email, User.id != user.id).first()
        if duplicate:
            raise ValueError("Пользователь с таким email уже существует.")

        user.full_name = full_name
        user.email = email
        user.role = role
        user.is_active = request.form.get("is_active") == "on"
        db.session.commit()
        flash("Пользователь обновлён.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
def delete_user(user_id):
    admin_required()
    user = User.query.get_or_404(user_id)

    if user.role == Role.TEACHER:
        flash("Сотрудника нужно удалять в разделе «Сотрудники».", "danger")
        return redirect(url_for("admin.users"))
    if user.id == current_user.id:
        flash("Нельзя удалить текущую учётную запись администратора.", "danger")
        return redirect(url_for("admin.users"))

    try:
        # Сохраняем историю записей: отвязываем пользователя, но оставляем ФИО и email в самой записи.
        for registration in Registration.query.filter_by(user_id=user.id).all():
            registration.guest_name = registration.guest_name or user.full_name
            registration.guest_email = registration.guest_email or user.email
            registration.user_id = None

        db.session.delete(user)
        db.session.commit()
        flash("Пользователь удалён. Его прошлые записи сохранены как гостевые.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("admin.users"))
