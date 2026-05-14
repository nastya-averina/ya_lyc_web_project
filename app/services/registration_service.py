from datetime import datetime

from app.extensions import db
from app.models import Event, EventType, Registration, RegistrationStatus, TimeSlot


def active_registration_for_user(event_id: int, user_id: int):
    return Registration.query.filter_by(
        event_id=event_id,
        user_id=user_id,
        status=RegistrationStatus.ACTIVE,
    ).first()


def active_registration_for_guest(event_id: int, guest_email: str):
    return Registration.query.filter(
        Registration.event_id == event_id,
        Registration.guest_email == guest_email,
        Registration.status == RegistrationStatus.ACTIVE,
    ).first()


def _validate_common(event: Event):
    if not event.is_active:
        raise ValueError("Запись на мероприятие закрыта.")
    if event.end_datetime < datetime.now():
        raise ValueError("Нельзя записаться на прошедшее мероприятие.")
    if event.event_type == EventType.LIMITED and event.is_full:
        raise ValueError("Свободных мест больше нет.")


def _resolve_employee_and_slot(event: Event, employee_id: int | None, slot_id: int | None):
    if event.event_type == EventType.SLOT_BASED:
        if not slot_id:
            raise ValueError("Выберите свободный временной слот.")
        slot = TimeSlot.query.get(slot_id)
        if not slot or slot.event_id != event.id or not slot.is_active:
            raise ValueError("Выбранный слот недоступен.")
        if slot.is_booked:
            raise ValueError("Этот временной слот уже занят.")
        return slot.employee_id, slot.id

    if event.event_type == EventType.TEACHER_OPEN and not employee_id:
        raise ValueError("Выберите сотрудника.")

    return employee_id, None


def register_user(
    event: Event,
    user_id: int,
    employee_id: int | None = None,
    slot_id: int | None = None,
    comment: str | None = None,
):
    _validate_common(event)

    if active_registration_for_user(event.id, user_id):
        raise ValueError("Вы уже записаны на это мероприятие.")

    employee_id, slot_id = _resolve_employee_and_slot(event, employee_id, slot_id)

    registration = Registration(
        event_id=event.id,
        user_id=user_id,
        employee_id=employee_id,
        slot_id=slot_id,
        comment=comment,
        status=RegistrationStatus.ACTIVE,
    )
    db.session.add(registration)
    db.session.commit()
    return registration


def register_guest(
    event: Event,
    guest_name: str,
    guest_email: str,
    guest_phone: str,
    employee_id: int | None = None,
    slot_id: int | None = None,
    comment: str | None = None,
):
    _validate_common(event)

    guest_name = (guest_name or "").strip()
    guest_email = (guest_email or "").strip().lower()
    guest_phone = (guest_phone or "").strip()

    if not guest_name or not guest_email or not guest_phone:
        raise ValueError("Для гостевой записи заполните ФИО, email и телефон.")

    if active_registration_for_guest(event.id, guest_email):
        raise ValueError("С этим email уже есть активная запись на мероприятие.")

    employee_id, slot_id = _resolve_employee_and_slot(event, employee_id, slot_id)

    registration = Registration(
        event_id=event.id,
        user_id=None,
        guest_name=guest_name,
        guest_email=guest_email,
        guest_phone=guest_phone,
        employee_id=employee_id,
        slot_id=slot_id,
        comment=comment,
        status=RegistrationStatus.ACTIVE,
    )
    db.session.add(registration)
    db.session.commit()
    return registration


def cancel_registration(registration: Registration, user_id: int | None = None):
    if user_id is not None and registration.user_id != user_id:
        raise ValueError("Нельзя отменить чужую запись.")
    registration.status = RegistrationStatus.CANCELLED
    db.session.commit()
