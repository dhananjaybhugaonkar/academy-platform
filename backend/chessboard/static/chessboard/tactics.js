// The "Tactics" page: puzzles from real games. Choose a level, and solve one after another.

import {remember, remembered} from './memory.js';
import {Solver, levelOf, loadPuzzles} from './solver.js';

const get = (id) => document.getElementById(id);
const solver = new Solver(get('board'), hear);
const solved = new Set([remembered('solved', [])].flat());
let row = Number(remembered('row', 0)) || 0; // Solved one after another, without help.
let puzzles = [];

function nextPuzzle() {
  const [kind, level] = [get('kind').value, Number(get('level').value)];
  const fitting = puzzles.filter(
    ({id, rating, kinds}) => levelOf(rating) === level && (!kind || kinds.includes(kind)) && id !== solver.puzzle?.id,
  );
  const fresh = fitting.filter(({id}) => !solved.has(id));
  const choices = fresh.length ? fresh : fitting;
  if (!choices.length) {
    solver.stop();
    say('No puzzles here', 'There are no puzzles of this kind at this level. Please choose another level.');
    showButtons();
    return;
  }
  solver.start(choices[Math.floor(Math.random() * choices.length)]);
}

// ------------------------------------------------------------------------- What happened

function hear(news, move) {
  const {puzzle} = solver;
  const task = puzzle.side === 'w' ? 'You are White' : 'You are Black';
  if (news === 'start') say(task, 'Watch the last move…');
  if (news === 'turn') say(task, puzzle.step === 1 ? 'Find the best move.' : 'Good! What comes next?');
  if (news === 'wrong') {
    say(task, `${move} is not the best move. Try again.`, 'wrong');
    helpUsed();
  }
  if (news === 'answer') {
    say('The answer', 'Watch the moves.');
    helpUsed();
  }
  if (news === 'done') finish();
  else showButtons();
}

/** After a mistake or a hint the puzzle does not count, so it can come back another day. */
function helpUsed() {
  row = 0;
  remember('row', row);
  showNumbers();
}

function finish() {
  const {id, clean, kinds, rating} = solver.puzzle;
  if (clean) {
    solved.add(id);
    row += 1;
    remember('solved', [...solved]);
    remember('row', row);
  }
  const names = kinds.map((kind) => get('kind').querySelector(`[value="${kind}"]`).text.toLowerCase());
  say(
    clean ? 'Solved!' : 'Done',
    `${clean ? 'Well done.' : 'You will see this one again.'} This was: ${names.join(', ')}. Rating: ${rating}.`,
    'right',
  );
  showNumbers();
  showButtons();
  get('next').focus({preventScroll: true}); // So the Enter key goes to the next puzzle.
}

// ------------------------------------------------------------------------- Words and buttons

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
  const {puzzle} = solver;
  const playing = Boolean(puzzle) && !puzzle.done;
  get('hint').hidden = get('answer').hidden = !playing;
  get('hint').disabled = get('answer').disabled = !solver.yourTurn;
  get('next').hidden = playing;
  get('look').hidden = !puzzle?.done;
  if (puzzle?.done) get('look').href = solver.lookAt(get('look').dataset.page);
}

get('hint').addEventListener('click', () => {
  helpUsed();
  solver.hint();
  get('text').textContent = 'Move the marked piece.';
});
get('answer').addEventListener('click', () => solver.showAnswer());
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
  showNumbers();
  try {
    puzzles = await loadPuzzles(get('desk').dataset.puzzles);
  } catch {
    say('Something went wrong', 'The puzzles could not be loaded. Please open this page again.', 'wrong');
    return;
  }
  nextPuzzle();
}

begin();
