from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.models import Event, EventType
from app.services.slot_service import get_available_slots
from app.services.registration_service import register_guest, register_user

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def index():
    if current_user.is_authenticated and getattr(current_user, "role", None) == "admin":
        return redirect(url_for("admin.dashboard"))
    token = request.args.get("id")
    if token:
        return redirect(url_for("public.event_detail", public_token=token))
    return render_template("public/index.html")


@public_bp.route("/e/<public_token>")
def event_detail(public_token):
    event = Event.query.filter_by(public_token=public_token, is_active=True).first_or_404()
    available_slots = get_available_slots(event) if event.event_type == EventType.SLOT_BASED else []
    return render_template(
        "public/event_detail.html",
        event=event,
        event_types=EventType,
        available_slots=available_slots,
    )


@public_bp.route("/e/<public_token>/register", methods=["POST"])
def register_to_event(public_token):
    event = Event.query.filter_by(public_token=public_token, is_active=True).first_or_404()

    try:
        if event.requires_auth:
            if not current_user.is_authenticated:
                flash("Для записи на это мероприятие нужно войти в аккаунт.", "warning")
                return redirect(url_for("auth.login"))
            register_user(
                event=event,
                user_id=current_user.id,
                employee_id=request.form.get("employee_id", type=int),
                slot_id=request.form.get("slot_id", type=int),
                comment=request.form.get("comment", "").strip() or None,
            )
        else:
            if current_user.is_authenticated:
                register_user(
                    event=event,
                    user_id=current_user.id,
                    employee_id=request.form.get("employee_id", type=int),
                    slot_id=request.form.get("slot_id", type=int),
                    comment=request.form.get("comment", "").strip() or None,
                )
            else:
                register_guest(
                    event=event,
                    guest_name=request.form.get("guest_name", ""),
                    guest_email=request.form.get("guest_email", ""),
                    guest_phone=request.form.get("guest_phone", ""),
                    employee_id=request.form.get("employee_id", type=int),
                    slot_id=request.form.get("slot_id", type=int),
                    comment=request.form.get("comment", "").strip() or None,
                )
        flash("Вы успешно записались.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("public.event_detail", public_token=public_token))
