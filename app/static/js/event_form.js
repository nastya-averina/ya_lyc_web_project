function updateEventForm() {
  const type = document.getElementById('eventType')?.value;
  document.querySelectorAll('.type-limited, .type-slot, .type-teacher-open, .type-employees').forEach(el => el.style.display = 'none');

  if (type === 'limited') {
    document.querySelectorAll('.type-limited').forEach(el => el.style.display = 'block');
  }
  if (type === 'slot_based') {
    document.querySelectorAll('.type-slot, .type-employees').forEach(el => el.style.display = 'block');
  }
  if (type === 'teacher_open') {
    document.querySelectorAll('.type-teacher-open, .type-employees').forEach(el => el.style.display = 'block');
  }
}

function updateRecurrenceBox() {
  const checkbox = document.getElementById('recurrenceEnabled');
  const box = document.querySelector('.recurrence-box');
  if (!checkbox || !box) return;
  box.style.display = checkbox.checked ? 'block' : 'none';
}

document.addEventListener('DOMContentLoaded', () => {
  const eventType = document.getElementById('eventType');
  const recurrenceEnabled = document.getElementById('recurrenceEnabled');
  if (eventType) eventType.addEventListener('change', updateEventForm);
  if (recurrenceEnabled) recurrenceEnabled.addEventListener('change', updateRecurrenceBox);
  updateEventForm();
  updateRecurrenceBox();
});
