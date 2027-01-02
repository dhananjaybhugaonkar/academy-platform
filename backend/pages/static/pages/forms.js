// Two small helpers for every form on the website.
// 1. data-ask="..." asks a question before something is removed.
// 2. Some forms take a few seconds, for example when Zoom makes a class. A second click in
//    that time would send the form twice, so it does nothing.
document.addEventListener('submit', (event) => {
  const form = event.target;
  if (event.defaultPrevented || form.method !== 'post') return;
  if (form.dataset.ask && !window.confirm(form.dataset.ask)) {
    event.preventDefault();
    return;
  }
  if (form.target === '_blank') return; // This page stays open, so the button may be used again.
  if (form.classList.contains('sending')) {
    event.preventDefault();
    return;
  }
  form.classList.add('sending');
  // If the visitor stopped the page from loading, the form works again after a while.
  setTimeout(() => form.classList.remove('sending'), 30000);
});

// After the Back button, the form can be sent again.
window.addEventListener('pageshow', () => {
  document.querySelectorAll('.sending').forEach((form) => form.classList.remove('sending'));
});
