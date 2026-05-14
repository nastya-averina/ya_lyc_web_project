from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
from app.models import RegistrationStatus


def build_event_registrations_xlsx(event):
    wb = Workbook()
    ws = wb.active
    ws.title = "Записавшиеся"
    rows = [["Мероприятие", event.title], ["Тип", event.event_type], ["Аккаунт обязателен", "Да" if event.requires_auth else "Нет"], []]
    for row in rows:
        ws.append(row)

    headers = ["ФИО", "Email", "Телефон", "Тип записи", "Сотрудник", "Слот", "Статус", "Комментарий", "Дата записи"]
    ws.append(headers)
    for cell in ws[5]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    regs = event.registrations.order_by("created_at").all()
    for r in regs:
        slot_text = ""
        if r.slot:
            slot_text = f"{r.slot.start_datetime:%d.%m.%Y %H:%M}–{r.slot.end_datetime:%H:%M}"
        ws.append([
            r.participant_name,
            r.participant_email,
            r.participant_phone,
            "Аккаунт" if r.user else "Гость",
            r.employee.full_name if r.employee else "",
            slot_text,
            "Активна" if r.status == RegistrationStatus.ACTIVE else "Отменена",
            r.comment or "",
            r.created_at.strftime("%d.%m.%Y %H:%M"),
        ])

    for col in range(1, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(col)].width = 24

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
