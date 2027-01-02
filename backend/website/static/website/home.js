// Small things that make the public pages lively. The pages also work without them.

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Calls act(element) the first time each element comes into view. */
function whenSeen(elements, act) {
  const watcher = new IntersectionObserver((entries) => {
    for (const {isIntersecting, target} of entries) {
      if (!isIntersecting) continue;
      watcher.unobserve(target);
      act(target);
    }
  }, {threshold: 0.1});
  for (const element of elements) watcher.observe(element);
}

// The numbers count up: 0, 1, 2 … 200+
if (!calm) {
  whenSeen(document.querySelectorAll('[data-count]'), (element) => {
    const found = element.textContent.match(/^(\D*)(\d{2,6})(\D*)$/);
    if (!found) return;
    const [whole, before, number, after] = found;
    const start = performance.now();
    const step = (now) => {
      const done = Math.min((now - start) / 1100, 1);
      const value = Math.round(Number(number) * (1 - (1 - done) ** 3));
      element.textContent = done < 1 ? before + value + after : whole;
      if (done < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });

  // Cards slide in softly.
  const cards = document.querySelectorAll('.rise');
  for (const card of cards) card.classList.add('waiting');
  whenSeen(cards, (card) => card.classList.remove('waiting'));

  // Words that take turns in the line under the headline.
  for (const place of document.querySelectorAll('.turning')) {
    const words = place.dataset.words.split('|');
    let number = 0;
    if (words.length < 2) continue;
    setInterval(() => {
      if (document.hidden) return;
      number = (number + 1) % words.length;
      place.classList.add('leaving');
      setTimeout(() => {
        place.textContent = words[number];
        place.classList.remove('leaving');
      }, 260);
    }, 2800);
  }
}

// Reviews move to the next card by themselves. They wait while somebody points at them or reads with the
// keyboard, and after every move by hand. The pause button stops them.
const REVIEW_TIME = 5000;
for (const slider of document.querySelectorAll('[data-slider]')) {
  const list = slider.querySelector('ul');
  const buttons = slider.querySelector('.slider-buttons');
  const dots = slider.querySelector('.dots');
  const pages = () => Math.max(1, Math.ceil((list.scrollWidth - 4) / list.clientWidth));
  // The last page is often not full, so the list stops before it has moved a whole page.
  const isAtEnd = () => list.scrollLeft + list.clientWidth >= list.scrollWidth - 4;
  const page = () => (isAtEnd() ? pages() - 1 : Math.round(list.scrollLeft / list.clientWidth));
  const refresh = () => {
    buttons.hidden = list.scrollWidth <= list.clientWidth + 4;
    dots.replaceChildren(...Array.from({length: pages()}, (_, number) => {
      const dot = document.createElement('i');
      dot.classList.toggle('now', number === page());
      return dot;
    }));
  };
  const go = (step) => {
    const next = (page() + step + pages()) % pages();
    list.scrollTo({left: next * list.clientWidth, behavior: calm ? 'auto' : 'smooth'});
  };
  for (const button of buttons.querySelectorAll('[data-step]')) {
    button.addEventListener('click', () => go(Number(button.dataset.step)));
  }
  let lastMove = performance.now();
  list.addEventListener('scroll', () => {
    lastMove = performance.now();
    refresh();
  }, {passive: true});
  new ResizeObserver(refresh).observe(list);
  refresh();
  if (calm || list.children.length < 2) continue;

  const pause = slider.querySelector('[data-pause]');
  let isPaused = false;
  pause.hidden = false;
  pause.addEventListener('click', () => {
    isPaused = !isPaused;
    pause.setAttribute('aria-pressed', isPaused);
    lastMove = performance.now();
  });
  setInterval(() => {
    const isRead = document.hidden || list.matches(':hover, :focus-visible');
    if (isPaused || isRead || buttons.hidden) lastMove = performance.now();
    if (performance.now() - lastMove < REVIEW_TIME) return;
    lastMove = performance.now();
    const card = list.children[1].offsetLeft - list.children[0].offsetLeft;
    list.scrollTo({left: isAtEnd() ? 0 : list.scrollLeft + card, behavior: 'smooth'});
  }, 250);
}

// Photos open in a big window.
for (const gallery of document.querySelectorAll('[data-gallery]')) {
  const viewer = gallery.nextElementSibling;
  const links = [...gallery.querySelectorAll('a')];
  const picture = viewer.querySelector('img');
  let number = 0;
  const show = (next) => {
    number = (next + links.length) % links.length;
    const small = links[number].querySelector('img');
    picture.src = links[number].href;
    picture.alt = small.alt;
    viewer.querySelector('figcaption').textContent = small.alt;
  };
  links.forEach((link, place) => link.addEventListener('click', (event) => {
    event.preventDefault();
    show(place);
    viewer.showModal();
  }));
  viewer.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (button?.dataset.step) show(number + Number(button.dataset.step));
    else if (button || event.target === viewer) viewer.close();
  });
  viewer.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowLeft') show(number - 1);
    if (event.key === 'ArrowRight') show(number + 1);
  });
}

// The button at the bottom appears after the one at the top is gone.
const floating = document.querySelector('.float-demo');
const first = document.querySelector('.hero-buttons');
if (floating && first) {
  new IntersectionObserver(([entry]) => floating.classList.toggle('away', entry.isIntersecting)).observe(first);
}
