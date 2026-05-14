from io import BytesIO
from secrets import token_urlsafe

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

from app.extensions import db
from app.models import Employee, Role, User

EXPECTED_HEADERS = ["ФИО", "Email", "Должность", "Здание", "Кабинет", "Предмет"]


def build_employee_template_xlsx() -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "Сотрудники"
    ws.append(EXPECTED_HEADERS)
    ws.append(["Иванова Анна Петровна", "ivanova@school.local", "Учитель", "Главный корпус", "215", "Математика"])
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")
    widths = [34, 30, 22, 28, 14, 24]
    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(index)].width = width
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def _create_teacher_user(employee: Employee, email: str, temp_password: str) -> None:
    user = User(full_name=employee.full_name, email=email, role=Role.TEACHER, employee=employee, is_active=employee.is_active)
    user.set_password(temp_password)
    db.session.add(user)


def import_employees_from_xlsx(file_storage) -> tuple[int, list[tuple[str, str, str]]]:
    wb = load_workbook(file_storage, data_only=True)
    ws = wb.active
    headers = [str(ws.cell(row=1, column=i).value or "").strip() for i in range(1, 7)]
    if headers != EXPECTED_HEADERS:
        raise ValueError("Неверный формат файла. Используйте шаблон XLSX: ФИО, Email, Должность, Здание, Кабинет, Предмет.")

    created = 0
    accounts: list[tuple[str, str, str]] = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        full_name = str(row[0] or "").strip()
        email = str(row[1] or "").strip().lower()
        position = str(row[2] or "").strip()
        building = str(row[3] or "").strip()
        cabinet = str(row[4] or "").strip()
        subject = str(row[5] or "").strip()
        if not full_name and not email and not position and not building and not cabinet and not subject:
            continue
        if not full_name or not position:
            raise ValueError("В каждой заполненной строке обязательны ФИО и Должность.")
        exists = Employee.query.filter_by(full_name=full_name, position=position, subject=subject, building=building, cabinet=cabinet).first()
        if exists:
            continue
        employee = Employee(full_name=full_name, position=position, subject=subject, building=building, cabinet=cabinet)
        db.session.add(employee)
        db.session.flush()
        if email:
            if User.query.filter_by(email=email).first():
                raise ValueError(f"Email уже занят: {email}")
            temp_password = token_urlsafe(8)
            _create_teacher_user(employee, email, temp_password)
            accounts.append((full_name, email, temp_password))
        created += 1
    db.session.commit()
    return created, accounts
