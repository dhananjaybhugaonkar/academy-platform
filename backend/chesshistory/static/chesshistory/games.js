// Famous games to play through, with a few words about the important moves.

import {Board} from '../chessboard/board.js';
import {START, commentOf, look, readGame, splitGames} from '../chessboard/game.js';

const get = (id) => document.getElementById(id);
const games = JSON.parse(get('games').textContent);
const board = new Board(get('board'));
let game = null;
let line = []; // All positions of the game, from the first to the last.
let at = 0;
let show = null; // The timer while the game plays by itself.

function open(number) {
  stop();
  game = games[number];
  const {game: {root}} = readGame(splitGames(game.moves)[0]);
  line = [];
  for (let node = root; node; node = node.next[0]) line.push(node);
  const moves = line.slice(1).map(({uci}) => uci).join(',');
  get('look').href = `${get('look').dataset.page}?${new URLSearchParams({fen: START, moves})}`;
  drawMoves();
  go(0);
}

const nameOf = ({number, color, san}) => `${number}${color === 'w' ? '.' : '…'} ${san}`;

function go(next, side = board.side) {
  at = next;
  const node = line[at];
  board.show({fen: node.fen, last: node.san ? [node.from, node.to] : [], check: look(node.fen).check, side});
  const title = document.createElement('b');
  title.textContent = at ? nameOf(node) : `${game.place}, ${game.year}`;
  get('word').replaceChildren(title, ` ${at ? commentOf(node) : game.text}`);
  get('first').disabled = get('back').disabled = at === 0;
  get('next').disabled = get('last').disabled = at === line.length - 1;
  get('above').textContent = side === 'w' ? game.black : game.white;
  get('below').textContent = side === 'w' ? game.white : game.black;
  for (const button of get('moves').querySelectorAll('button')) {
    const isNow = Number(button.dataset.at) === at;
    button.toggleAttribute('aria-current', isNow);
    if (isNow) get('moves').scrollTop = button.offsetTop - get('moves').clientHeight / 2;
  }
  if (!at) get('moves').scrollTop = 0;
}

function drawMoves() {
  get('moves').replaceChildren(...line.slice(1).flatMap((node, place) => {
    const button = Object.assign(document.createElement('button'), {type: 'button', textContent: node.san});
    button.dataset.at = place + 1;
    button.classList.toggle('told', Boolean(commentOf(node)));
    button.addEventListener('click', () => {
      stop();
      go(place + 1);
    });
    if (node.color === 'b') return [button];
    return [Object.assign(document.createElement('span'), {className: 'number', textContent: node.number}), button];
  }));
}

function stop() {
  clearTimeout(show);
  show = null;
  get('watch').querySelector('span').textContent = 'Watch the game';
}

/** Plays one move after another. It waits longer when there is something to read. */
function watch() {
  const step = () => {
    if (at === line.length - 1) return stop();
    go(at + 1);
    show = setTimeout(step, commentOf(line[at]) ? 4500 : 1100);
  };
  if (at === line.length - 1) go(0);
  get('watch').querySelector('span').textContent = 'Stop';
  show = setTimeout(step, 400);
}

const walk = {first: () => 0, back: () => at - 1, next: () => at + 1, last: () => line.length - 1};
for (const [id, place] of Object.entries(walk)) {
  get(id).addEventListener('click', () => {
    stop();
    go(place());
  });
}
get('flip').addEventListener('click', () => go(at, board.side === 'w' ? 'b' : 'w'));
get('watch').addEventListener('click', () => (show ? stop() : watch()));
get('game').addEventListener('change', () => open(get('game').value));
document.addEventListener('keydown', (event) => {
  const next = at + ({ArrowLeft: -1, ArrowRight: 1}[event.key] ?? NaN);
  if (!line[next] || event.target.closest('select')) return;
  event.preventDefault();
  stop();
  go(next);
});
open(get('game').value);
