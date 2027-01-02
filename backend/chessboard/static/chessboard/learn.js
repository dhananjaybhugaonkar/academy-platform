// The "Learn the pieces" page. Every step gives one to three stars, and this browser remembers them.

import {Board} from './board.js';
import {START, addMove, look, newGame} from './game.js';
import {LESSONS, collect, reachesGoal, shortest, ways} from './lessons.js';
import {remember, remembered} from './memory.js';
import {writePieces} from './moves.js';

const get = (id) => document.getElementById(id);
const board = new Board(get('board'), move);
const stars = remembered('learn', {}); // {rook: [3, 2, 0, 0]}
let lesson = LESSONS[0];
let number = 0; // Which step of the lesson.
let state = null;

const step = () => lesson.steps[number];
const earned = (item, place) => stars[item.id]?.[place] ?? 0;
const isDone = (item) => item.steps.every((_, place) => earned(item, place));

function open(next, place = 0) {
  lesson = next;
  number = place;
  start();
  drawList();
}

function start(words = '') {
  const {from, fen} = step();
  state = {moves: 0, mistakes: 0, done: false, piece: lesson.piece, at: from, left: step().stars, fen};
  get('title').textContent = `${lesson.title} (${number + 1} of ${lesson.steps.length})`;
  say(words || [number ? '' : lesson.text, step().text ?? (number ? 'Collect all stars.' : 'Collect the star.')].filter(Boolean).join(' '));
  get('best').textContent = from ? `Can you do it in ${count(shortest(step(), lesson.piece))}?` : '';
  get('next').hidden = true;
  show();
}

const count = (moves) => `${moves} move${moves === 1 ? '' : 's'}`;

/** Draws the board of this step. */
function show(last = []) {
  if (state.fen) {
    const {legal, check} = look(state.fen);
    board.setMarks({});
    board.show({fen: state.fen, legal: state.done ? {} : legal, last, check});
    return;
  }
  const {piece, at, left} = state;
  board.show({fen: `${writePieces({...step().walls, [at]: `w${piece}`})}`, legal: state.done ? {} : {[at]: ways(step(), state)}, last});
  board.setMarks(Object.fromEntries(left.map((name) => [name, 'star'])));
}

function move({from, to, promotion}) {
  state.moves += 1;
  if (state.fen) {
    tryGoal({from, to, promotion});
    return;
  }
  Object.assign(state, collect(state, to, promotion));
  if (!state.left.length) {
    const more = state.moves - shortest(step(), lesson.piece);
    finish(more <= 0 ? 3 : more <= 2 ? 2 : 1, [from, to]);
  } else if (!ways(step(), state).length || shortest({...step(), from: state.at, stars: state.left}, state.piece) === null) {
    show([from, to]);
    say('The last star is out of reach now. Try again!', 'wrong');
    again();
  } else {
    show([from, to]);
  }
}

function tryGoal(tried) {
  const node = addMove(newGame(state.fen).root, tried);
  if (reachesGoal(step(), tried)) {
    state.fen = node.fen;
    finish(Math.max(3 - state.mistakes, 1), [node.from, node.to]);
    return;
  }
  state.mistakes += 1;
  board.show({fen: node.fen, last: [node.from, node.to]});
  say(`${step().text} Not this move. Try again!`, 'wrong');
  again();
}

/** Goes back to the start of this step a moment later. */
function again() {
  const {mistakes} = state;
  const current = state;
  setTimeout(() => {
    if (state !== current) return;
    const words = get('text').textContent;
    start(words);
    state.mistakes = mistakes;
  }, 900);
}

function finish(result, last) {
  const wasDone = LESSONS.every(isDone);
  state.done = true;
  show(last);
  stars[lesson.id] ??= lesson.steps.map(() => 0);
  stars[lesson.id][number] = Math.max(earned(lesson, number), result);
  remember('learn', stars);
  const words = {3: 'Perfect!', 2: 'Well done!', 1: 'You did it!'}[result];
  const extra = result < 3 && !state.fen ? ` It is also possible in ${count(shortest(step(), lesson.piece))}.` : '';
  say(`${words} ${'★'.repeat(result)}${'☆'.repeat(3 - result)}${extra}`, 'right');
  get('best').textContent = '';
  const isLast = number === lesson.steps.length - 1 && !LESSONS[LESSONS.indexOf(lesson) + 1];
  get('next').hidden = isLast;
  if (!wasDone && LESSONS.every(isDone)) say('You finished every lesson. Now play a game!', 'right');
  get('next').focus({preventScroll: true});
  drawList();
}

function say(text, mood = '') {
  get('text').textContent = text;
  get('says').className = `says ${mood}`;
}

/** The list of lessons, with a tick for each one that is done. */
function drawList() {
  for (const button of document.querySelectorAll('[data-lesson]')) {
    const item = LESSONS.find(({id}) => id === button.dataset.lesson);
    button.setAttribute('aria-pressed', String(item === lesson));
    button.classList.toggle('done', isDone(item));
  }
  get('steps').replaceChildren(...lesson.steps.map((_, place) => {
    const button = document.createElement('button');
    const have = earned(lesson, place);
    Object.assign(button, {type: 'button', textContent: have ? '★'.repeat(have) : String(place + 1)});
    button.setAttribute('aria-label', `Step ${place + 1}${have ? `, ${have} of 3 stars` : ''}`);
    button.setAttribute('aria-pressed', String(place === number));
    button.addEventListener('click', () => open(lesson, place));
    return button;
  }));
}

for (const button of document.querySelectorAll('[data-lesson]')) {
  button.addEventListener('click', () => {
    open(LESSONS.find(({id}) => id === button.dataset.lesson));
    board.comeIntoView();
  });
}
get('restart').addEventListener('click', () => start());
get('next').addEventListener('click', () => {
  if (number < lesson.steps.length - 1) open(lesson, number + 1);
  else open(LESSONS[LESSONS.indexOf(lesson) + 1]);
});

// Goes on with the first step that is not done yet.
const first = LESSONS.find((item) => !isDone(item)) ?? LESSONS[0];
const place = first.steps.findIndex((_, at) => !earned(first, at));
board.show({fen: START});
open(first, Math.max(place, 0));
