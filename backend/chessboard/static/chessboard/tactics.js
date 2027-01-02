// The "Tactics" page: puzzles from real games. The other side moves first, and then you
// must find the best move. Most puzzles need more than one.

import {Board} from './board.js';
import {addMove, look, newGame} from './game.js';
import {remember, remembered} from './memory.js';

const LEVELS = [900, 1200, 1500, 1800, Infinity]; // Level 1 has puzzles rated below 900.

const get = (id) => document.getElementById(id);
const board = new Board(get('board'), answer);
const solved = new Set([remembered('solved', [])].flat());
let row = Number(remembered('row', 0)) || 0; // Solved one after another, without help.
let puzzles = [];
let puzzle = null;

/** Does something a moment later, but only if the same puzzle is still on the board. */
function soon(wait, act) {
  const current = puzzle;
  setTimeout(() => {
    if (puzzle === current) act();
  }, wait);
}

function toMove(uci) {
  return {from: uci.slice(0, 2), to: uci.slice(2, 4), promotion: uci[4]};
}

function levelOf(rating) {
  return LEVELS.findIndex((end) => rating < end) + 1;
}

// ------------------------------------------------------------------------- Choosing a puzzle

function nextPuzzle() {
  const [kind, level] = [get('kind').value, Number(get('level').value)];
  const fitting = puzzles.filter(
    ({id, rating, kinds}) => levelOf(rating) === level && (!kind || kinds.includes(kind)) && id !== puzzle?.id,
  );
  const fresh = fitting.filter(({id}) => !solved.has(id));
  const choices = fresh.length ? fresh : fitting;
  if (!choices.length) {
    puzzle = null;
    board.show({fen: '8/8/8/8/8/8/8/8'});
    say('No puzzles here', 'There are no puzzles of this kind at this level. Please choose another level.');
    showButtons();
    return;
  }
  start(choices[Math.floor(Math.random() * choices.length)]);
}

function start({id, fen, moves, rating, kinds}) {
  const {root} = newGame(fen);
  // The other side makes the first move, so you have the color that waits.
  const side = fen.split(' ')[1] === 'w' ? 'b' : 'w';
  puzzle = {id, moves, rating, kinds, side, node: root, step: 0, clean: true, done: false};
  show(false);
  say(task(), 'Watch the last move…');
  showButtons();
  soon(600, otherSide);
}

// ------------------------------------------------------------------------- Playing

function show(yourTurn) {
  const {node, side} = puzzle;
  const {legal, check} = look(node.fen);
  board.show({
    fen: node.fen, legal: yourTurn ? legal : {}, last: node.san ? [node.from, node.to] : [], check, side,
  });
  get('hint').disabled = get('answer').disabled = !yourTurn;
}

function otherSide() {
  puzzle.node = addMove(puzzle.node, toMove(puzzle.moves[puzzle.step]));
  puzzle.step += 1;
  puzzle.start ??= puzzle.node;
  show(true);
  say(task(), puzzle.step === 1 ? 'Find the best move.' : 'Good! What comes next?');
}

function answer(move) {
  const before = puzzle.node;
  const node = addMove(before, move);
  const mate = look(node.fen).ending === 'checkmate';
  puzzle.node = node;
  show(false);
  // Any move that gives checkmate is right, even if the puzzle had another one in mind.
  if (mate || node.uci === puzzle.moves[puzzle.step]) {
    puzzle.step += 1;
    if (mate || puzzle.step >= puzzle.moves.length) finish();
    else soon(450, otherSide);
    return;
  }
  helpUsed();
  say(task(), `${node.san} is not the best move. Try again.`, 'wrong');
  soon(700, () => {
    puzzle.node = before;
    show(true);
  });
}

/** After a mistake or a hint the puzzle does not count, so it can come back another day. */
function helpUsed() {
  puzzle.clean = false;
  row = 0;
  remember('row', row);
  showNumbers();
}

function finish() {
  puzzle.done = true;
  if (puzzle.clean) {
    solved.add(puzzle.id);
    row += 1;
    remember('solved', [...solved]);
    remember('row', row);
  }
  const names = puzzle.kinds.map((kind) => get('kind').querySelector(`[value="${kind}"]`).text.toLowerCase());
  say(
    puzzle.clean ? 'Solved!' : 'Done',
    `${puzzle.clean ? 'Well done.' : 'You will see this one again.'} This was: ${names.join(', ')}. Rating: ${puzzle.rating}.`,
    'right',
  );
  showNumbers();
  showButtons();
  get('next').focus({preventScroll: true}); // So the Enter key goes to the next puzzle.
}

function showAnswer() {
  helpUsed();
  puzzle.done = true; // The Hint and Answer buttons go away.
  showButtons();
  const playOn = () => {
    puzzle.node = addMove(puzzle.node, toMove(puzzle.moves[puzzle.step]));
    puzzle.step += 1;
    show(false);
    if (puzzle.step < puzzle.moves.length) soon(900, playOn);
    else finish();
  };
  say('The answer', 'Watch the moves.');
  playOn();
}

// ------------------------------------------------------------------------- Words and buttons

function task() {
  return puzzle.side === 'w' ? 'You are White' : 'You are Black';
}

function say(title, text, mood = '') {
  get('title').textContent = title;
  get('text').textContent = text;
  get('says').className = `says ${mood}`;
}

function showNumbers() {
  get('solved').textContent = solved.size;
  get('row').textContent = row;
}

function showButtons() {
  const playing = Boolean(puzzle) && !puzzle.done;
  get('hint').hidden = get('answer').hidden = !playing;
  get('next').hidden = playing;
  get('look').hidden = !puzzle?.done;
  if (puzzle?.done) {
    const asked = new URLSearchParams({
      fen: puzzle.start.fen, moves: puzzle.moves.slice(1).join(','), side: puzzle.side,
    });
    get('look').href = `${get('look').dataset.page}?${asked}`;
  }
}

get('hint').addEventListener('click', () => {
  helpUsed();
  board.showHint(puzzle.moves[puzzle.step].slice(0, 2));
  get('text').textContent = 'Move the marked piece.';
});
get('answer').addEventListener('click', showAnswer);
get('next').addEventListener('click', nextPuzzle);
for (const id of ['kind', 'level']) {
  get(id).value = remembered(id, get(id).value);
  if (get(id).selectedIndex < 0) get(id).selectedIndex = 0;
  get(id).addEventListener('change', () => {
    remember(id, get(id).value);
    nextPuzzle();
  });
}

async function begin() {
  board.show({fen: '8/8/8/8/8/8/8/8'});
  showNumbers();
  try {
    const answerFromServer = await fetch(get('desk').dataset.puzzles);
    if (!answerFromServer.ok) throw new Error(answerFromServer.status);
    puzzles = (await answerFromServer.json()).map(([id, fen, moves, rating, kinds]) => ({
      id, fen, moves: moves.split(' '), rating, kinds,
    }));
  } catch {
    say('Something went wrong', 'The puzzles could not be loaded. Please open this page again.', 'wrong');
    return;
  }
  nextPuzzle();
}

begin();
