from datetime import datetime, timedelta

from app.extensions import db
from app.models import Event, EventException, EventRecurrence, TimeSlot


def generate_slots_for_event(event: Event, employee_ids: list[int], start_dt: datetime, end_dt: datetime, duration_minutes: int) -> int:
    if duration_minutes <= 0:
        raise ValueError("Длительность консультации должна быть больше 0.")
    if start_dt >= end_dt:
        raise ValueError("Время начала должно быть меньше времени окончания.")

    count = 0
    for employee_id in employee_ids:
        current = start_dt
        while current + timedelta(minutes=duration_minutes) <= end_dt:
            db.session.add(TimeSlot(
                event_id=event.id,
                employee_id=employee_id,
                start_datetime=current,
                end_datetime=current + timedelta(minutes=duration_minutes),
            ))
            current += timedelta(minutes=duration_minutes)
            count += 1
    return count


def create_weekly_slots(event: Event, employee_ids: list[int], weekdays: list[str], start_date, end_date, start_time, end_time, duration_minutes: int) -> int:
    weekday_map = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
    wanted = {weekday_map[item] for item in weekdays if item in weekday_map}
    exceptions = {x.exception_date for x in event.exceptions}
    count = 0
    current_date = start_date
    while current_date <= end_date:
        if current_date.weekday() in wanted and current_date not in exceptions:
            start_dt = datetime.combine(current_date, start_time)
            end_dt = datetime.combine(current_date, end_time)
            count += generate_slots_for_event(event, employee_ids, start_dt, end_dt, duration_minutes)
        current_date += timedelta(days=1)
    return count


def get_available_slots(event: Event):
    return [slot for slot in event.slots if slot.is_active and not slot.is_booked and slot.start_datetime >= datetime.now()]
