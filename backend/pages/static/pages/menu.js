// Opens and closes the menu in the top bar on phones.

const button = document.querySelector('.menu-button');
const bar = button?.closest('.top');

function show(open) {
  bar.classList.toggle('open', open);
  button.setAttribute('aria-expanded', String(open));
}

button?.addEventListener('click', () => show(!bar.classList.contains('open')));
bar?.addEventListener('click', (event) => {
  if (event.target.closest('nav a')) show(false); // A link to a part of the same page.
});
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && bar?.classList.contains('open')) {
    show(false);
    button.focus();
  }
});

// A row of tabs can be wider than a phone. Then it starts with the chosen tab in the middle.
const tab = document.querySelector('.tabs a[aria-current]');

function centerTab() {
  const row = tab?.parentElement;
  if (row) row.scrollLeft = tab.offsetLeft - (row.clientWidth - tab.offsetWidth) / 2;
}

centerTab();
document.fonts.ready.then(centerTab); // The words get another width when the font arrives.
