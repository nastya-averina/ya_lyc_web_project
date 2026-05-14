from openpyxl import load_workbook

from app.extensions import db
from app.models import Employee


def _cell(row, index):
    value = row[index].value if index < len(row) else None
    return str(value).strip() if value is not None else ""


def import_employees_from_xlsx(file_storage) -> int:
    wb = load_workbook(file_storage, data_only=True)
    ws = wb.active
    created = 0

    for row_number, row in enumerate(ws.iter_rows(), start=1):
        if row_number == 1:
            continue
        full_name = _cell(row, 0)
        position = _cell(row, 1)
        cabinet = _cell(row, 2)
        subject = _cell(row, 3)

        if not full_name:
            continue
        if not position:
            position = "Сотрудник"

        existing = Employee.query.filter(Employee.full_name == full_name).first()
        if existing:
            existing.position = position
            existing.cabinet = cabinet
            existing.subject = subject
            existing.is_active = True
        else:
            db.session.add(Employee(full_name=full_name, position=position, cabinet=cabinet, subject=subject, is_active=True))
            created += 1

    db.session.commit()
    return created
