// The king and the grains: every square of the board holds twice as many as the one before.

const SQUARES = 64;
const get = (id) => document.getElementById(id);
const squares = Array.from({length: SQUARES}, (_, place) => {
  const square = document.createElement('span');
  square.className = (Math.floor(place / 8) + place) % 2 ? 'dark' : '';
  square.append(document.createElement('i'));
  square.style.setProperty('--part', (place + 1) / SQUARES); // The heaps grow.
  return square;
});
let full = 1; // How many squares have grains.
let timer = null;

/** The grains on one square: 1, 2, 4, 8 … BigInt keeps every digit right. */
const onSquare = (number) => 2n ** BigInt(number - 1);
const upTo = (number) => 2n ** BigInt(number) - 1n;
const years = Number(upTo(SQUARES)) / (365.25 * 24 * 60 * 60) / 1e9;

const WORDS = {
  1: 'One grain. That is easy!',
  8: 'The first row is full, and it is only a small handful. The king smiles.',
  16: 'Two rows. Now it is a few kilos of wheat.',
  32: 'Half of the board, and already more than a hundred tons. The king stops smiling.',
  40: 'The king sends people to all his fields…',
  64: `There is not enough wheat in the whole world. If you count one grain every second, you need about ${Math.round(years)} billion years.`,
};

function draw() {
  squares.forEach((square, place) => square.classList.toggle('full', place < full));
  squares.forEach((square, place) => square.classList.toggle('now', place === full - 1));
  get('square-words').textContent = `Square ${full}`;
  get('on-square').textContent = onSquare(full).toLocaleString('en-US');
  get('so-far').textContent = upTo(full).toLocaleString('en-US');
  if (WORDS[full]) get('word').textContent = WORDS[full];
  get('more').disabled = get('all').disabled = full === SQUARES;
}

function stop() {
  clearInterval(timer);
  timer = null;
}

get('grains').replaceChildren(...squares);
get('more').addEventListener('click', () => {
  stop();
  full += 1;
  draw();
});
get('all').addEventListener('click', () => {
  stop();
  timer = setInterval(() => {
    full += 1;
    draw();
    if (full === SQUARES) stop();
  }, 130);
});
get('again').addEventListener('click', () => {
  stop();
  full = 1;
  draw();
});
draw();
