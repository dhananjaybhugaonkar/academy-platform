// The "Board editor": put any pieces on the board, and use it to teach. Pieces can be dragged from
// the rows above and below the board, or chosen with a click and then placed with more clicks.

import {Board, readPieces} from './board.js';
import {START, readFen} from './game.js';
import {remember, remembered} from './memory.js';
import {isLight, isPlacement, lineOf, reach, writePieces} from './moves.js';

const MOST_KEPT = 50;
const PENS = ['green', 'red', 'blue', 'yellow'];
const NAMES = {k: 'king', q: 'queen', r: 'rook', b: 'bishop', n: 'knight', p: 'pawn'};
const LESSONS = {
  r: 'The rook moves straight: along its file or its rank, as far as it likes.',
  b: 'The bishop moves on diagonals, as far as it likes. It always stays on one color.',
  q: 'The queen moves straight and on diagonals, as far as she likes. She is the strongest piece.',
  n: 'The knight jumps in the shape of an L: two squares straight, then one to the side. It can jump over other pieces.',
  k: 'The king moves one step in every direction. He may never step where he can be captured.',
  p: 'The pawn goes one step ahead, or two from its first square. It captures one step on a diagonal.',
};
const TIPS = {
  hand: 'Drag pieces to move them. Drag one off the board to remove it.',
  erase: 'Click a piece to remove it.',
  file: 'Click any square to see its file. A file goes up and down.',
  row: 'Click any square to see its rank. A rank goes from left to right.',
  diagonal: 'Click any square to see its diagonals.',
  color: 'Click any square. Is it light or dark?',
};

const get = (id) => document.getElementById(id);
const board = new Board(get('board'), move, {onPress: press, onLeave: (name) => change({[name]: null})});
board.free = board.keepDrawings = true;
get('board').classList.add('free');
let pieces = {}; // What is on the board: {e1: 'wk'}.
let past = []; // Earlier positions, for "Undo".
let tool = 'hand'; // "hand", "erase", a piece such as "wp", a pen such as "red", or a line.
let shown = null; // The square whose moves or lines are on the board now.
let tour = null;

// ------------------------------------------------------------------------- The position

function draw() {
  board.show({fen: writePieces(pieces)});
  get('fen').value = fenNow();
  get('undo').disabled = !past.length;
  mark();
}

/** Changes some squares: {e4: 'wp', e2: null}. */
function change(squares) {
  past = [...past.slice(-99), {...pieces}];
  for (const [name, piece] of Object.entries(squares)) {
    if (piece) pieces[name] = piece;
    else delete pieces[name];
  }
  if (shown && !pieces[shown]) shown = null;
  draw();
}

function setAll(next) {
  past = [...past.slice(-99), {...pieces}];
  pieces = next;
  shown = null;
  draw();
}

function move({from, to}) {
  if (shown === from) shown = to;
  change({[from]: null, [to]: pieces[from]});
}

/** The position as text. Castling is possible when the king and rook are at home. */
function fenNow() {
  const text = `${writePieces(pieces)} ${get('turn').value} KQkq - 0 1`;
  try {
    return readFen(text);
  } catch {
    return text.replace('KQkq', '-'); // A lesson with only a few pieces is fine here.
  }
}

// ------------------------------------------------------------------------- Tools

/** A click on a square. True means that the tool used it, so no piece starts to move. */
function press(name) {
  stopTour();
  if (tool === 'hand') {
    shown = pieces[name] ? name : null;
    mark();
    return false;
  }
  if (tool === 'erase') {
    if (pieces[name]) change({[name]: null});
  } else if (['file', 'row', 'diagonal', 'color'].includes(tool)) {
    shown = name;
    mark();
    say(lineWords(name));
  } else {
    change({[name]: pieces[name] === tool ? null : tool});
  }
  return true;
}

function choose(next) {
  stopTour();
  tool = next;
  shown = null;
  board.pen = PENS.includes(tool) ? tool : null;
  board.select(null);
  for (const button of document.querySelectorAll('[data-tool]')) {
    button.setAttribute('aria-pressed', String(button.dataset.tool === tool));
  }
  if (board.pen) say('Drag over the board to draw an arrow. Click a square to draw a circle.');
  else if (TIPS[tool]) say(TIPS[tool]);
  else say(`Click squares to put a ${tool[0] === 'w' ? 'white' : 'black'} ${NAMES[tool[1]]} on them.`);
  mark();
  board.comeIntoView();
}

/** A click on a tool. The tool that is in use already gives way to the hand. */
function pick(next) {
  choose(next === tool ? 'hand' : next);
}

/** Colors the squares that belong to what is shown now. */
function mark() {
  const marks = {};
  if (shown && ['file', 'row', 'diagonal'].includes(tool)) {
    for (const name of lineOf(tool, shown)) marks[name] = 'line';
  } else if (tool === 'color') {
    for (const name of board.squares.map((square) => square.dataset.name)) {
      if (shown && isLight(name) === isLight(shown)) marks[name] = 'line';
    }
  } else if (shown && tool === 'hand' && get('reach').checked && pieces[shown]) {
    for (const name of reach(pieces, shown)) marks[name] = pieces[name] ? 'reach taken' : 'reach';
  }
  board.setMarks(marks);
}

function lineWords(name) {
  const end = {1: 'st', 2: 'nd', 3: 'rd'}[name[1]] ?? 'th';
  if (tool === 'file') return `This is the ${name[0]}-file.`;
  if (tool === 'row') return `This is the ${name[1]}${end} rank.`;
  if (tool === 'color') return `${name} is a ${isLight(name) ? 'light' : 'dark'} square. There are 32 of each color.`;
  const ends = (up) => {
    const line = lineOf('diagonal', name).filter((square) => {
      const right = square.charCodeAt(0) - name.charCodeAt(0);
      return Number(square[1]) - Number(name[1]) === right * up;
    }).sort();
    return line.length > 1 ? `${line[0]} to ${line.at(-1)}` : null;
  };
  return `Diagonals: ${[ends(1), ends(-1)].filter(Boolean).join(', and ')}.`;
}

/** Shows all files, ranks or long diagonals one after another. */
function startTour() {
  const kind = ['row', 'diagonal', 'color'].includes(tool) ? tool : 'file';
  choose(kind);
  const stops = {
    file: [...'abcdefgh'].map((file) => `${file}1`),
    row: [1, 2, 3, 4, 5, 6, 7, 8].map((row) => `a${row}`),
    diagonal: ['a1', 'h1', 'd4', 'e4'],
    color: ['h1', 'a1'],
  }[kind];
  let place = 0;
  const step = () => {
    if (place >= stops.length) return stopTour();
    shown = stops[place];
    place += 1;
    mark();
    say(lineWords(shown));
  };
  step();
  tour = setInterval(step, 1500);
  get('tour').setAttribute('aria-pressed', 'true');
}

function stopTour() {
  clearInterval(tour);
  tour = null;
  get('tour').setAttribute('aria-pressed', 'false');
}

/** A lesson about one piece: it stands alone on the board, with its moves. */
function teach(kind) {
  const start = kind === 'p' ? 'e2' : 'd4';
  choose('hand');
  get('reach').checked = true;
  setAll({[start]: `w${kind}`});
  shown = start;
  mark();
  say(`${LESSONS[kind]} Drag it to another square.`);
}

// ------------------------------------------------------------------------- Dragging from the rows

let carried = null; // The piece under the finger: {piece, ghost, x, y}.

function carry(event) {
  if (!carried) return;
  const far = Math.hypot(event.clientX - carried.x, event.clientY - carried.y) > 6;
  if (!carried.ghost && far) {
    carried.ghost = Object.assign(document.createElement('i'), {className: `piece ghost ${carried.piece}`});
    const size = get('board').clientWidth / 8;
    Object.assign(carried.ghost.style, {width: `${size}px`, height: `${size}px`});
    // In the big board view only what is inside the desk is on the screen.
    (document.fullscreenElement ?? document.body).append(carried.ghost);
  }
  if (carried.ghost) Object.assign(carried.ghost.style, {left: `${event.clientX}px`, top: `${event.clientY}px`});
}

function drop(event) {
  if (!carried) return;
  const {ghost, piece} = carried;
  const isUp = event.type === 'pointerup'; // Otherwise the browser stopped it.
  carried = null;
  ghost?.remove();
  const name = ghost && isUp && board.squareUnder(event);
  if (name) change({[name]: piece});
  else if (!ghost && isUp) pick(piece); // It did not move, so this was a click.
}

for (const button of document.querySelectorAll('.palette [data-tool]')) {
  const piece = button.dataset.tool;
  button.setAttribute('aria-label', `${piece[0] === 'w' ? 'White' : 'Black'} ${NAMES[piece[1]]}`);
  button.addEventListener('pointerdown', (event) => {
    if (event.button !== 0) return;
    carried = {piece, ghost: null, x: event.clientX, y: event.clientY};
    button.setPointerCapture(event.pointerId);
  });
  button.addEventListener('pointermove', carry);
  button.addEventListener('pointerup', drop);
  button.addEventListener('pointercancel', drop);
}

// ------------------------------------------------------------------------- Keeping and sharing

function say(text) {
  get('word').textContent = text;
}

function tell(text) {
  get('message').textContent = text;
  get('message').hidden = !text;
}

function showKept() {
  const kept = remembered('positions', []);
  get('kept').replaceChildren(...kept.map(({name, fen}, place) => {
    const row = document.createElement('li');
    const open = Object.assign(document.createElement('button'), {type: 'button', className: 'link', textContent: name});
    const remove = Object.assign(document.createElement('button'), {type: 'button', className: 'link', textContent: 'Delete'});
    remove.setAttribute('aria-label', `Delete ${name}`);
    open.addEventListener('click', () => openFen(fen));
    remove.addEventListener('click', () => {
      if (!window.confirm(`Delete "${name}"?`)) return;
      remember('positions', kept.filter((_, other) => other !== place));
      showKept();
    });
    row.append(open, remove);
    return row;
  }));
}

function openFen(text) {
  const [placement, turn] = text.trim().split(/\s+/);
  if (!isPlacement(placement ?? '')) {
    tell('This is not a chess position. Copy the whole FEN text and try again.');
    return;
  }
  get('turn').value = turn === 'b' ? 'b' : 'w';
  tell('');
  setAll(readPieces(placement));
}

const when = (id, name, act) => get(id).addEventListener(name, act);

for (const button of document.querySelectorAll('[data-tool]')) {
  const isPiece = button.closest('.palette'); // These follow the finger, so only the keyboard "clicks" them.
  button.addEventListener('click', (event) => {
    if (!isPiece || !event.detail) pick(button.dataset.tool);
  });
}
for (const button of document.querySelectorAll('[data-lesson]')) {
  button.setAttribute('aria-label', `Teach the ${NAMES[button.dataset.lesson]}`);
  button.addEventListener('click', () => teach(button.dataset.lesson));
}
for (const button of document.querySelectorAll('[data-open]')) {
  button.addEventListener('click', () => {
    try {
      const fen = readFen(fenNow());
      window.location.href = `${button.dataset.open}?${new URLSearchParams({fen, side: board.side})}`;
    } catch {
      tell('A real game needs one white king and one black king, and no king that can be captured right now.');
    }
  });
}
when('tour', 'click', () => (tour ? stopTour() : startTour()));
when('names', 'change', () => get('board').classList.toggle('named', get('names').checked));
when('reach', 'change', mark);
when('turn', 'change', draw);
when('undo', 'click', () => {
  pieces = past.pop();
  shown = null;
  draw();
});
when('clean', 'click', () => {
  board.drawn = [];
  board.drawArrows();
  shown = null;
  mark();
});
when('flip', 'click', () => {
  board.side = board.side === 'w' ? 'b' : 'w';
  draw();
});
when('big', 'click', () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else get('desk').requestFullscreen?.().catch(() => tell('Your browser did not allow the big board.'));
});
document.addEventListener('fullscreenchange', () => {
  get('big').textContent = document.fullscreenElement ? 'Normal size' : 'Big board';
});
when('usual', 'click', () => setAll(readPieces(START)));
when('empty', 'click', () => setAll({}));
when('fen', 'change', () => openFen(get('fen').value));
when('keep', 'submit', (event) => {
  event.preventDefault();
  const name = get('keep-name').value.trim();
  if (!name) return get('keep-name').focus();
  const others = remembered('positions', []).filter((item) => item.name !== name);
  remember('positions', [{name, fen: fenNow()}, ...others].slice(0, MOST_KEPT));
  get('keep-name').value = '';
  showKept();
});
when('link', 'click', async () => {
  const address = `${window.location.origin}${window.location.pathname}?${new URLSearchParams({fen: fenNow()})}`;
  try {
    await navigator.clipboard.writeText(address);
    tell('Copied. Anyone who opens this link sees the same position.');
  } catch {
    tell(address);
  }
});

const asked = new URLSearchParams(window.location.search);
if (asked.get('side') === 'b') board.side = 'b';
pieces = readPieces(START);
if (asked.has('fen')) openFen(asked.get('fen'));
past = [];
draw();
showKept();
choose('hand');
