from flask import Blueprint, jsonify, request
from app.models import Employee, Event, EventType
from app.services.slot_service import get_available_slots

api_bp = Blueprint("api", __name__, url_prefix="/api")


def event_to_dict(event):
    return {
        "id": event.id,
        "public_token": event.public_token,
        "title": event.title,
        "description": event.description,
        "category": event.category.name,
        "event_type": event.event_type,
        "start_datetime": event.start_datetime.isoformat(),
        "end_datetime": event.end_datetime.isoformat(),
        "capacity": event.capacity,
        "free_places": event.free_places,
        "requires_auth": event.requires_auth,
        "employees": [{"id": link.employee.id, "full_name": link.employee.full_name, "building": link.employee.building, "cabinet": link.employee.cabinet} for link in event.employee_links],
    }


@api_bp.route("/employees")
def employees():
    q = request.args.get("q", "").strip()
    query = Employee.query.filter_by(is_active=True)
    if q:
        query = query.filter(Employee.full_name.ilike(f"%{q}%"))
    data = [{"id": e.id, "full_name": e.full_name, "position": e.position, "subject": e.subject, "building": e.building, "cabinet": e.cabinet} for e in query.order_by(Employee.full_name).all()]
    return jsonify(data)


@api_bp.route("/events/<public_token>")
def event(public_token):
    event = Event.query.filter_by(public_token=public_token, is_active=True).first_or_404()
    return jsonify(event_to_dict(event))


@api_bp.route("/events/<public_token>/slots")
def event_slots(public_token):
    event = Event.query.filter_by(public_token=public_token, is_active=True).first_or_404()
    if event.event_type != EventType.SLOT_BASED:
        return jsonify([])
    slots = get_available_slots(event)
    return jsonify([{
        "id": s.id,
        "employee_id": s.employee_id,
        "employee_name": s.employee.full_name,
        "start_datetime": s.start_datetime.isoformat(),
        "end_datetime": s.end_datetime.isoformat(),
    } for s in slots])
