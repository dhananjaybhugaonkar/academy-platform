// The map: one stop after another. Without JavaScript, all texts stand below each other.

const get = (id) => document.getElementById(id);
const stops = [...document.querySelectorAll('[data-stop]')];
const texts = [...document.querySelectorAll('[data-text]')];
const ways = [...document.querySelectorAll('[data-way]')];
let now = 0;
let ride = null;

function show(next) {
  now = next;
  stops.forEach((stop, place) => {
    stop.classList.toggle('seen', place < now);
    stop.classList.toggle('now', place === now);
    stop.setAttribute('aria-pressed', String(place === now));
    texts[place].hidden = place !== now;
  });
  for (const way of ways) way.classList.toggle('drawn', Number(way.dataset.way) <= now);
  get('before').disabled = now === 0;
  get('after').disabled = now === stops.length - 1;
}

/** Travels through all stops by itself, until somebody presses a button. */
function travel(going) {
  clearInterval(ride);
  ride = null;
  if (going) {
    if (now === stops.length - 1) show(0);
    ride = setInterval(() => {
      if (now < stops.length - 1) show(now + 1);
      else travel(false);
    }, 4500);
  }
  get('ride').querySelector('span').textContent = going ? 'Stop' : 'Travel';
}

stops.forEach((stop, place) => stop.addEventListener('click', () => {
  travel(false);
  show(place);
}));
for (const [id, step] of [['before', -1], ['after', 1]]) {
  get(id).addEventListener('click', () => {
    travel(false);
    show(now + step);
  });
}
get('ride').addEventListener('click', () => travel(!ride));
get('journey').classList.add('live');
get('buttons').hidden = false;
show(0);
