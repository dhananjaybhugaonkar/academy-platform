// The "Print puzzles" page: a sheet of paper with puzzles for a class, and one with the answers.

import {Board} from './board.js';
import {addMove, inWords, newGame, toMove} from './game.js';
import {remember, remembered} from './memory.js';
import {levelOf, loadPuzzles} from './solver.js';

const CHOICES = ['level', 'kind', 'count'];
const MATES = {mateIn1: 'Checkmate in 1', mateIn2: 'Checkmate in 2', mateIn3: 'Checkmate in 3'};

const get = (id) => document.getElementById(id);
let puzzles = [];

/** Some puzzles that fit, without the same one twice. */
function choose() {
  const [level, kind, count] = [Number(get('level').value), get('kind').value, Number(get('count').value)];
  const left = puzzles.filter(({rating, kinds}) => levelOf(rating) === level && (!kind || kinds.includes(kind)));
  const chosen = [];
  while (left.length && chosen.length < count) {
    chosen.push(...left.splice(Math.floor(Math.random() * left.length), 1));
  }
  return chosen.sort((one, other) => one.rating - other.rating);
}

function make() {
  const chosen = choose();
  get('puzzles').className = `sheet-puzzles by-${get('count').value}`;
  get('puzzles').replaceChildren(...chosen.map(({fen, moves, kinds}) => {
    // In the list, the first move belongs to the other side. On paper the puzzle starts after it.
    const start = addMove(newGame(fen).root, toMove(moves[0]));
    const side = start.fen.split(' ')[1];
    const item = document.createElement('li');
    const box = document.createElement('div');
    new Board(box).show({fen: start.fen, side});
    const mate = kinds.map((kind) => MATES[kind]).find(Boolean);
    const words = document.createElement('p');
    words.textContent = [`${side === 'w' ? 'White' : 'Black'} to move`, mate].filter(Boolean).join('. ');
    item.append(box, words);
    return item;
  }));
  get('answer-list').replaceChildren(...chosen.map(({fen, moves}) => {
    const start = addMove(newGame(fen).root, toMove(moves[0]));
    return Object.assign(document.createElement('li'), {textContent: inWords(start.fen, moves.slice(1))});
  }));
  const few = chosen.length < Number(get('count').value);
  get('print').disabled = !chosen.length;
  get('status').textContent = !few ? '' : chosen.length
    ? `There are only ${chosen.length} puzzles of this kind at this level.`
    : 'There are no puzzles of this kind at this level. Please choose another level.';
}

function showWords() {
  get('sheet-name').textContent = get('name').value;
  get('answers').hidden = !get('with-answers').checked;
}

for (const id of CHOICES) {
  get(id).value = remembered(`sheet-${id}`, get(id).value);
  if (get(id).selectedIndex < 0) get(id).selectedIndex = id === 'count' ? 1 : 0;
  get(id).addEventListener('change', () => {
    remember(`sheet-${id}`, get(id).value);
    make();
  });
}
get('name').addEventListener('input', showWords);
get('with-answers').addEventListener('change', showWords);
get('setup').addEventListener('submit', (event) => {
  event.preventDefault();
  make();
});
get('print').addEventListener('click', () => window.print());
showWords();
try {
  puzzles = await loadPuzzles(get('desk').dataset.puzzles);
  make();
} catch {
  get('status').textContent = 'The puzzles could not be loaded. Please open this page again.';
}
