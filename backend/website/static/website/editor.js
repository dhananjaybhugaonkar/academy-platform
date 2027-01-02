// Changes the preview while you type. The public website changes only after "Save changes".
document.querySelectorAll('[data-shows]').forEach((box) => {
  const preview = document.getElementById(box.dataset.shows);
  if (!preview) return;
  box.addEventListener('input', () => {
    if (box.type !== 'file') {
      preview.textContent = box.value;
    } else if (box.files[0]) {
      preview.src = URL.createObjectURL(box.files[0]);
    }
  });
});
