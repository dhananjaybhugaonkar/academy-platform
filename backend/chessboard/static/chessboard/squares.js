// "Name the square": find as many squares as possible in 30 seconds.

import {Board} from './board.js';
import {remember, remembered} from './memory.js';

const SECONDS = 30;

const get = (id) => document.getElementById(id);
const board = new Board(get('board'), () => {}, {onPress: press});
let round = null; // {found, mistakes, end, now, then, timer}

function anySquare(not) {
  let name;
  do name = 'abcdefgh'[Math.floor(Math.random() * 8)] + Math.ceil(Math.random() * 8);
  while (name === not);
  return name;
}

/** The best result has its own place for each way to play. */
const bestKey = () => `${get('letters').checked ? 'letters' : 'plain'}`;

function showBoard() {
  const side = new FormData(get('setup')).get('side');
  const random = Math.random() < 0.5 ? 'w' : 'b';
  board.show({fen: '8/8/8/8/8/8/8/8', side: side === 'any' ? random : side});
  get('board').classList.toggle('bare', !get('letters').checked);
  get('best').textContent = remembered('squares', {})[bestKey()] ?? 0;
}

function start() {
  clearInterval(round?.timer);
  showBoard();
  round = {found: 0, mistakes: 0, end: performance.now() + SECONDS * 1000, now: anySquare(), timer: setInterval(tick, 100)};
  round.then = anySquare(round.now);
  get('find').hidden = false;
  say('Find this square', 'Click it on the board.');
  get('start').lastChild.textContent = 'Start again';
  showRound();
  board.comeIntoView();
}

function showRound() {
  get('now').textContent = round.now;
  get('then').textContent = round.then;
  get('found').textContent = round.found;
  board.squares[0].parentElement.setAttribute('aria-label', `Chess board. Find ${round.now}`);
}

function tick() {
  const left = Math.max(round.end - performance.now(), 0);
  get('left').textContent = Math.ceil(left / 1000);
  if (!left) finish();
}

function press(name) {
  if (!round) return true;
  const right = name === round.now;
  board.setMarks({[name]: right ? 'right' : 'wrong'});
  setTimeout(() => board.setMarks({}), 250);
  if (right) {
    round.found += 1;
    round.now = round.then;
    round.then = anySquare(round.now);
    showRound();
  } else {
    round.mistakes += 1;
    say('Find this square', `That was ${name}. Look for ${round.now}.`, 'wrong');
  }
  return true;
}

function finish() {
  const {found, mistakes, timer} = round;
  clearInterval(timer);
  round = null;
  get('find').hidden = true;
  get('left').textContent = SECONDS;
  const best = remembered('squares', {});
  const isBest = found > (best[bestKey()] ?? 0);
  if (isBest) remember('squares', {...best, [bestKey()]: found});
  get('best').textContent = Math.max(found, best[bestKey()] ?? 0);
  say(
    isBest ? 'Your best result!' : 'Time is over',
    `You found ${found} square${found === 1 ? '' : 's'}${mistakes ? `, with ${mistakes} mistake${mistakes === 1 ? '' : 's'}` : ''}.`,
    'right',
  );
}

function say(title, text, mood = '') {
  get('title').textContent = title;
  get('text').textContent = text;
  get('says').className = `says ${mood}`;
}

get('start').addEventListener('click', start);
get('setup').addEventListener('change', () => {
  if (round) start(); // Another side or other help starts a new round.
  else showBoard();
});
showBoard();
