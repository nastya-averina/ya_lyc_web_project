from datetime import datetime, date
from enum import Enum
from secrets import token_urlsafe

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class Role:
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


class EventType:
    LIMITED = "limited"
    OPEN = "open"
    SLOT_BASED = "slot_based"
    TEACHER_OPEN = "teacher_open"


class RegistrationStatus:
    ACTIVE = "active"
    CANCELLED = "cancelled"


class RecurrenceFrequency:
    NONE = "none"
    WEEKLY = "weekly"


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default=Role.STUDENT)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship("Employee", back_populates="user", uselist=False)
    registrations = db.relationship("Registration", back_populates="user", lazy="dynamic")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def has_role(self, *roles: str) -> bool:
        return self.role in roles


class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(160), nullable=False)
    position = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(120), nullable=True)
    cabinet = db.Column(db.String(40), nullable=True)
    building = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    user = db.relationship("User", back_populates="employee", uselist=False)
    event_links = db.relationship("EventEmployee", back_populates="employee", cascade="all, delete-orphan")
    slots = db.relationship("TimeSlot", back_populates="employee", cascade="all, delete-orphan")


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    events = db.relationship("Event", back_populates="category")


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    public_token = db.Column(db.String(80), unique=True, nullable=False, index=True, default=lambda: token_urlsafe(16))
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    event_type = db.Column(db.String(40), nullable=False)
    start_datetime = db.Column(db.DateTime, nullable=False)
    end_datetime = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, nullable=True)
    requires_auth = db.Column(db.Boolean, default=True, nullable=False)
    address = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    category = db.relationship("Category", back_populates="events")
    created_by = db.relationship("User")
    employee_links = db.relationship("EventEmployee", back_populates="event", cascade="all, delete-orphan")
    slots = db.relationship("TimeSlot", back_populates="event", cascade="all, delete-orphan")
    registrations = db.relationship("Registration", back_populates="event", lazy="dynamic", cascade="all, delete-orphan")
    recurrence = db.relationship("EventRecurrence", back_populates="event", uselist=False, cascade="all, delete-orphan")
    exceptions = db.relationship("EventException", back_populates="event", cascade="all, delete-orphan")

    @property
    def active_registrations_count(self):
        return self.registrations.filter_by(status=RegistrationStatus.ACTIVE).count()

    @property
    def free_places(self):
        if self.capacity is None:
            return None
        return max(self.capacity - self.active_registrations_count, 0)

    @property
    def is_full(self):
        return self.capacity is not None and self.free_places <= 0


class EventEmployee(db.Model):
    __tablename__ = "event_employees"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)

    event = db.relationship("Event", back_populates="employee_links")
    employee = db.relationship("Employee", back_populates="event_links")

    __table_args__ = (db.UniqueConstraint("event_id", "employee_id", name="uq_event_employee"),)


class TimeSlot(db.Model):
    __tablename__ = "time_slots"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    start_datetime = db.Column(db.DateTime, nullable=False)
    end_datetime = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    event = db.relationship("Event", back_populates="slots")
    employee = db.relationship("Employee", back_populates="slots")
    registrations = db.relationship("Registration", back_populates="slot")

    @property
    def is_booked(self):
        return any(r.status == RegistrationStatus.ACTIVE for r in self.registrations)


class Registration(db.Model):
    __tablename__ = "registrations"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    guest_name = db.Column(db.String(160), nullable=True)
    guest_email = db.Column(db.String(160), nullable=True)
    guest_phone = db.Column(db.String(60), nullable=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("time_slots.id"), nullable=True)
    status = db.Column(db.String(30), default=RegistrationStatus.ACTIVE, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    comment = db.Column(db.Text, nullable=True)

    event = db.relationship("Event", back_populates="registrations")
    user = db.relationship("User", back_populates="registrations")
    employee = db.relationship("Employee")
    slot = db.relationship("TimeSlot", back_populates="registrations")

    @property
    def participant_name(self):
        return self.user.full_name if self.user else (self.guest_name or "Гость")

    @property
    def participant_email(self):
        return self.user.email if self.user else (self.guest_email or "")

    @property
    def participant_phone(self):
        return self.guest_phone or ""


class EventRecurrence(db.Model):
    __tablename__ = "event_recurrences"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    frequency = db.Column(db.String(30), default=RecurrenceFrequency.NONE)
    weekdays = db.Column(db.String(40), nullable=True)  # mon,tue,wed,thu,fri,sat,sun
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    slot_duration = db.Column(db.Integer, nullable=True)

    event = db.relationship("Event", back_populates="recurrence")


class EventException(db.Model):
    __tablename__ = "event_exceptions"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    exception_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(255), nullable=True)

    event = db.relationship("Event", back_populates="exceptions")

    __table_args__ = (db.UniqueConstraint("event_id", "exception_date", name="uq_event_exception"),)
