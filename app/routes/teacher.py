from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required

from app.models import Event, Role

teacher_bp = Blueprint("teacher", __name__, url_prefix="/teacher")


def teacher_required():
    if not current_user.is_authenticated or current_user.role != Role.TEACHER:
        abort(403)


@teacher_bp.route("/events")
@login_required
def events():
    teacher_required()
    if not current_user.employee_id:
        return render_template("teacher/events.html", events=[])
    events = Event.query.join(Event.employee_links).filter_by(employee_id=current_user.employee_id).order_by(Event.start_datetime.desc()).all()
    return render_template("teacher/events.html", events=events)


@teacher_bp.route("/events/<int:event_id>/registrations")
@login_required
def event_registrations(event_id):
    teacher_required()
    event = Event.query.get_or_404(event_id)
    if current_user.employee_id not in [link.employee_id for link in event.employee_links]:
        abort(403)
    registrations = event.registrations.order_by("created_at").all()
    return render_template("teacher/registrations.html", event=event, registrations=registrations)
