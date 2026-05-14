from datetime import datetime, timedelta

from app import create_app
from app.extensions import db
from app.models import Category, Employee, Event, EventEmployee, EventType, Role, User
from app.services.event_service import make_public_token
from app.services.slot_service import generate_slots_for_event

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    categories = [Category(name=x) for x in ["Консультация", "Олимпиада", "Родительский приём", "Мастер-класс", "Выставка"]]
    db.session.add_all(categories)

    employees = [
        Employee(full_name="Иванова Анна Петровна", position="Учитель", subject="Математика", cabinet="305"),
        Employee(full_name="Петров Сергей Иванович", position="Директор", subject="Администрация", cabinet="201"),
        Employee(full_name="Сидорова Мария Викторовна", position="Учитель", subject="Информатика", cabinet="212"),
    ]
    db.session.add_all(employees)
    db.session.flush()

    admin = User(full_name="Администратор", email="admin@example.com", role=Role.ADMIN)
    admin.set_password("admin")
    teacher = User(full_name="Иванова Анна Петровна", email="teacher@example.com", role=Role.TEACHER, employee_id=employees[0].id)
    teacher.set_password("teacher")
    student = User(full_name="Ученица Тестовая", email="student@example.com", role=Role.STUDENT)
    student.set_password("student")
    db.session.add_all([admin, teacher, student])
    db.session.flush()

    now = datetime.now().replace(second=0, microsecond=0) + timedelta(days=3)
    e1 = Event(public_token=make_public_token(), title="Мастер-класс по робототехнике", description="Практическое занятие для учеников 8–10 классов.", category_id=categories[3].id, event_type=EventType.LIMITED, start_datetime=now.replace(hour=14, minute=0), end_datetime=now.replace(hour=16, minute=0), capacity=20, created_by_id=admin.id)
    e2 = Event(public_token=make_public_token(), title="Выставка школьных проектов", description="Свободное посещение без ограничения количества участников.", category_id=categories[4].id, event_type=EventType.OPEN, start_datetime=now.replace(hour=10, minute=0), end_datetime=now.replace(hour=15, minute=0), requires_auth=False, created_by_id=admin.id)
    e3 = Event(public_token=make_public_token(), title="Консультации по математике", description="Индивидуальная запись по временным слотам.", category_id=categories[0].id, event_type=EventType.SLOT_BASED, start_datetime=now.replace(hour=13, minute=0), end_datetime=now.replace(hour=15, minute=0), created_by_id=admin.id)
    e4 = Event(public_token=make_public_token(), title="Приём директора", description="Свободная запись без слотов.", category_id=categories[2].id, event_type=EventType.TEACHER_OPEN, start_datetime=now.replace(hour=15, minute=0), end_datetime=now.replace(hour=17, minute=0), requires_auth=False, created_by_id=admin.id)
    db.session.add_all([e1, e2, e3, e4])
    db.session.flush()

    db.session.add(EventEmployee(event_id=e3.id, employee_id=employees[0].id))
    db.session.add(EventEmployee(event_id=e3.id, employee_id=employees[2].id))
    db.session.add(EventEmployee(event_id=e4.id, employee_id=employees[1].id))
    generate_slots_for_event(e3, [employees[0].id, employees[2].id], e3.start_datetime, e3.end_datetime, 20)

    db.session.commit()

    print("Seed completed")
    print("Admin: admin@example.com / admin")
    print("Teacher: teacher@example.com / teacher")
    print("Student: student@example.com / student")
    print(f"Example event URL: /e/{e3.public_token}")
