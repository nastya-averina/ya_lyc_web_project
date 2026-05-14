document.addEventListener('DOMContentLoaded', () => {
  const hidden = document.getElementById('slot_id');
  document.querySelectorAll('.slot-option').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.slot-option').forEach(x => x.classList.remove('active'));
      btn.classList.add('active');
      if (hidden) hidden.value = btn.dataset.slotId;
    });
  });
});
