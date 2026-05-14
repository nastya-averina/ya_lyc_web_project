async function loadSlots(publicToken, selectId) {
  const select = document.getElementById(selectId);
  if (!select) return;
  const response = await fetch(`/api/events/${publicToken}/slots`);
  const slots = await response.json();
  select.innerHTML = '';
  slots.forEach(slot => {
    const option = document.createElement('option');
    option.value = slot.id;
    option.textContent = `${slot.employee_name}: ${new Date(slot.start_datetime).toLocaleString()} — ${new Date(slot.end_datetime).toLocaleTimeString()}`;
    select.appendChild(option);
  });
}
