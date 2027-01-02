// The editor shows the real home page next to the form. While you type, this changes the words in
// that preview. The website itself changes only after "Save".

const frame = document.querySelector('.preview iframe');
const inside = () => frame?.contentDocument;

/** Draws the page as wide as on a real screen, and then smaller, so that it fits. */
function fit() {
  if (!frame) return;
  const width = Number(document.querySelector('[data-width][aria-pressed=true]').dataset.width);
  const {clientWidth, clientHeight} = frame.parentElement;
  const scale = Math.min(clientWidth / width, 1);
  Object.assign(frame.style, {
    width: `${width}px`, height: `${clientHeight / scale}px`, transform: `scale(${scale})`,
    marginLeft: `${Math.max((clientWidth - width * scale) / 2, 0)}px`,
  });
}

function showWords(name, text) {
  const page = inside();
  if (name === 'brand_color') page.documentElement.style.setProperty('--main', text);
  if (name === 'accent_color') page.documentElement.style.setProperty('--accent', text);
  if (name === 'name') for (const item of page.querySelectorAll('.brand > span:last-child')) item.textContent = text;
  if (name === 'tagline' || name === 'changing_words') return showTagline(page);
  const place = page.querySelector(`[data-word="${name}"]`);
  if (!place || place.tagName === 'IMG') return;
  (place.classList.contains('badge') ? place.querySelector('span') : place).textContent = text;
  if (name === 'badge') place.hidden = !text;
  if (name === 'photo_name') place.parentElement.hidden = !text;
}

function showTagline(page) {
  const text = document.querySelector('[data-shows=tagline]').value;
  const [, before, after] = text.match(/^(.*?)_{2,}(.*)$/) ?? [];
  const mark = page.createElement('b');
  mark.className = 'turning';
  mark.textContent = document.querySelector('[data-shows=changing_words]').value.trim().split('\n')[0];
  page.querySelector('[data-word=tagline]').replaceChildren(...(before === undefined ? [text] : [before, mark, after]));
}

function showPhoto(name, file) {
  const picture = name === 'logo' ? inside().querySelector('.brand img') : inside().querySelector(`[data-word="${name}"]`);
  if (!picture) return;
  picture.hidden = false;
  picture.src = URL.createObjectURL(file);
}

if (frame) {
  const begin = () => {
    fit();
    // Links in the preview would lead away from the page that you are editing.
    inside().addEventListener('click', (event) => event.target.closest('a, button') && event.preventDefault(), true);
    for (const item of inside().querySelectorAll('.edit, .only-you, .floating')) item.remove();
    inside().documentElement.style.scrollBehavior = 'auto';
    if (frame.dataset.part !== 'top') inside().getElementById(frame.dataset.part)?.scrollIntoView();
  };
  frame.addEventListener('load', begin);
  if (inside()?.readyState === 'complete' && inside().querySelector('main')) begin();
  new ResizeObserver(fit).observe(frame.parentElement);
  for (const button of document.querySelectorAll('[data-width]')) {
    button.addEventListener('click', () => {
      for (const other of document.querySelectorAll('[data-width]')) other.setAttribute('aria-pressed', String(other === button));
      fit();
    });
  }
  document.querySelector('.editor form').addEventListener('input', ({target}) => {
    const name = target.dataset.shows;
    if (!name) return;
    if (target.type !== 'file') showWords(name, target.value);
    else if (target.files[0]) showPhoto(name, target.files[0]);
  });
}

// Ready-made pairs of colors.
for (const button of document.querySelectorAll('.pairs button')) {
  button.addEventListener('click', () => {
    for (const [name, color] of [['brand_color', button.dataset.main], ['accent_color', button.dataset.accent]]) {
      const box = document.querySelector(`[data-shows=${name}]`);
      box.value = color;
      box.dispatchEvent(new Event('input', {bubbles: true}));
    }
  });
}
