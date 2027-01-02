// The old moves and the new ones on a board with a single piece.

import {Board} from '../chessboard/board.js';
import {reach, stepFrom, writePieces} from '../chessboard/moves.js';
import {oldReach} from './oldmoves.js';

const get = (id) => document.getElementById(id);
const board = new Board(get('board'), ({to}) => {
  at = to;
  draw();
});
board.free = true;
let kind = 'q';
let when = 'then';
let at = 'd4';

function draw() {
  const pieces = {[at]: `w${kind}`};
  const [then, today] = [oldReach(kind, at), reach(pieces, at)];
  board.show({fen: writePieces(pieces)});
  board.setMarks(Object.fromEntries((when === 'then' ? then : today).map((name) => [name, 'reach'])));
  const count = ({length}) => `${length} square${length === 1 ? '' : 's'}`;
  get('count').textContent = then.length === today.length
    ? `From ${at}: ${count(today)}, then and today.`
    : `From ${at}: ${count(then)} then, and ${count(today)} today.`;
  for (const button of document.querySelectorAll('[data-kind]')) {
    button.setAttribute('aria-pressed', String(button.dataset.kind === kind));
  }
  for (const button of document.querySelectorAll('[data-when]')) {
    button.setAttribute('aria-pressed', String(button.dataset.when === when));
  }
  for (const text of document.querySelectorAll('[data-rule]')) text.hidden = text.dataset.rule !== kind;
  for (const text of document.querySelectorAll('[data-for]')) text.hidden = text.dataset.for !== when;
}

for (const button of document.querySelectorAll('[data-kind]')) {
  button.addEventListener('click', () => {
    kind = button.dataset.kind;
    at = kind === 'p' ? stepFrom('e1', 0, 1) : 'd4';
    draw();
  });
}
for (const button of document.querySelectorAll('[data-when]')) {
  button.addEventListener('click', () => {
    when = button.dataset.when;
    draw();
  });
}
draw();
