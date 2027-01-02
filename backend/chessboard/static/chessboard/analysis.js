// The "Board analysis" page: play through a game, try other moves and ask the computer.

import {Board} from './board.js';
import {Engine, scoreText, scoreWords, whiteShare} from './engine.js';
import {
  START, addMove, commentOf, inWords, isMainLine, look, makeMainLine, newGame, opinionsOf, readFen,
  readGame, removeMove, splitGames, writePgn,
} from './game.js';
import {remember, remembered} from './memory.js';
import {Opponent} from './opponent.js';
import {Review} from './review.js';

const BIGGEST_FILE = 3 * 1024 * 1024;
const MOST_GAMES = 500;

const get = (id) => document.getElementById(id);
const board = new Board(get('board'), play);
const moveButtons = new Map(); // Every move in the list, and its button.
let game = newGame();
let here = game.root; // The position on the board.
let engine = null; // Shows the best moves for the position on the board.
let checker = null; // Looks at a whole game, to find the mistakes.
let gamesInFile = [];
const review = new Review({
  ask(question) {
    checker ??= new Opponent({...get('desk').dataset, onProblem: engineProblem});
    return checker.ask(question);
  },
  forget: () => checker?.forget(),
  show(node, arrows) {
    go(node);
    board.setArrows(arrows);
    board.comeIntoView();
  },
  changed() {
    drawMoves();
    go(here);
  },
});

// ------------------------------------------------------------------------- The game

function open(newOne, side = 'w') {
  review.close();
  game = newOne;
  here = game.root;
  const {White, Black} = game.tags;
  get('names').textContent = White || Black ? `${White || '?'} – ${Black || '?'}` : '';
  drawMoves();
  go(here, side);
}

/** Shows one position of the game. */
function go(node, side = board.side) {
  here = node;
  const now = look(node.fen);
  board.show({
    fen: node.fen, legal: now.legal, last: node.san ? [node.from, node.to] : [], check: now.check, side,
  });
  get('status').textContent = statusOf(now);
  get('first').disabled = get('back').disabled = !node.parent;
  get('next').disabled = get('last').disabled = !node.next.length;
  get('main').disabled = isMainLine(node);
  get('remove').disabled = !node.parent;
  get('fen').value = node.fen;
  // Other pages can go on with this position.
  for (const id of ['play-here', 'edit-here']) {
    get(id).href = `${get(id).dataset.page}?${new URLSearchParams({fen: node.fen, side})}`;
  }
  get('play-here').hidden = Boolean(now.ending);
  review.follow(node);
  think(now); // This can make the list shorter, so it comes before scrolling the list.
  markMove();
}

function play(move) {
  const known = here.next.length;
  const node = addMove(here, move);
  if (!node) return;
  if (here.next.length > known) drawMoves();
  go(node);
}

function statusOf({turn, ending, check}) {
  const [mover, other] = turn === 'w' ? ['White', 'Black'] : ['Black', 'White'];
  if (ending === 'checkmate') return `Checkmate. ${other} wins.`;
  if (ending === 'stalemate') return `Stalemate: ${mover} has no move, so the game is a draw.`;
  if (ending) return 'Draw: there are too few pieces left to give checkmate.';
  return `${mover} to move${check ? ', and in check' : ''}`;
}

// ------------------------------------------------------------------------- The list of moves

function make(tag, className, ...inside) {
  const item = document.createElement(tag);
  item.className = className;
  item.append(...inside);
  return item;
}

function moveButton(node) {
  const button = make('button', '', node.san + opinionsOf(node));
  button.type = 'button';
  button.addEventListener('click', () => go(node));
  moveButtons.set(node, button);
  return button;
}

/** The main line goes in two columns, like a score sheet. Side lines go under the move. */
function drawMoves() {
  review.keepFor(game.root);
  get('check').disabled = !game.root.next.length;
  get('check').lastChild.textContent = review.busy ? 'Stop' : 'Find mistakes';
  const list = get('moves');
  const cells = [];
  let waiting = false; // True while white's move waits for black's move next to it.
  moveButtons.clear();
  if (commentOf(game.root)) cells.push(make('p', 'aside', commentOf(game.root)));
  for (let node = game.root; node.next.length; [node] = node.next) {
    const [main, ...others] = node.next;
    if (!waiting) cells.push(make('span', 'number', String(main.number)));
    if (!waiting && main.color === 'b') cells.push(make('span', 'empty', '…'));
    cells.push(moveButton(main));
    waiting = main.color === 'w';
    const comment = commentOf(main);
    if (comment || others.length) {
      if (waiting) cells.push(make('span', 'empty', '…'));
      waiting = false;
      if (comment) cells.push(make('p', 'aside', comment));
      for (const other of others) cells.push(make('div', 'aside', ...sideLine(other)));
    }
  }
  if (!cells.length) cells.push(make('p', 'aside', 'Move a piece on the board, or open a game below.'));
  list.replaceChildren(...cells);
  get('pgn').value = game.root.next.length || game.root.fen !== START ? writePgn(game) : '';
}

function sideLine(first) {
  const parts = [];
  let showNumber = true;
  const write = (node) => {
    if (parts.length) parts.push(' ');
    if (node.color === 'w' || showNumber) parts.push(`${node.number}${node.color === 'w' ? '.' : '…'}`);
    parts.push(moveButton(node));
    const comment = commentOf(node);
    if (comment) parts.push(' ', make('em', '', comment));
    showNumber = Boolean(comment);
  };
  write(first);
  for (let node = first; node.next.length; [node] = node.next) {
    const [main, ...others] = node.next;
    write(main);
    for (const other of others) parts.push(' (', ...sideLine(other), ')');
    showNumber ||= others.length > 0;
  }
  return parts;
}

function markMove() {
  const list = get('moves');
  list.querySelector('[aria-current]')?.removeAttribute('aria-current');
  const button = moveButtons.get(here);
  if (!button) {
    list.scrollTop = 0;
    return;
  }
  button.setAttribute('aria-current', 'true');
  // Scrolls only the list, never the whole page.
  const [inside, around] = [button.getBoundingClientRect(), list.getBoundingClientRect()];
  if (inside.top < around.top || inside.bottom > around.bottom) {
    list.scrollTop += inside.top - around.top - around.height / 2;
  }
}

// ------------------------------------------------------------------------- The computer

function think({turn, ending}) {
  const on = get('engine').checked && !review.busy; // One job at a time.
  get('gauge').hidden = get('thoughts').hidden = !on;
  board.setArrows([]);
  get('lines').replaceChildren();
  get('score').textContent = '';
  if (!on || ending) {
    engine?.rest();
    get('depth').textContent = ending ? 'The game is over.' : '';
    if (ending) showGauge(ending === 'checkmate' ? {mate: turn === 'w' ? -1 : 1} : {cp: 0});
    return;
  }
  get('depth').textContent = 'Thinking…';
  engine ??= new Engine({...get('desk').dataset, onThought: showThought, onProblem: engineProblem});
  engine.think(here.fen);
}

function showThought({fen, depth, lines}) {
  if (fen !== here.fen) return;
  const [best] = lines;
  get('score').textContent = scoreText(best);
  get('depth').textContent = `${scoreWords(best)} (looked ${depth} moves deep)`;
  showGauge(best);
  board.setArrows([{from: best.moves[0].slice(0, 2), to: best.moves[0].slice(2, 4)}]);
  get('lines').replaceChildren(
    ...lines.map((line) => {
      const button = make('button', '', make('b', '', scoreText(line)), ` ${inWords(fen, line.moves.slice(0, 10))}`);
      const [move] = line.moves;
      button.type = 'button';
      button.title = 'Play the first move of this line';
      button.addEventListener('click', () => {
        play({from: move.slice(0, 2), to: move.slice(2, 4), promotion: move[4]});
      });
      return button;
    }),
  );
}

function showGauge(score) {
  get('gauge').style.setProperty('--white', `${whiteShare(score)}%`);
  get('gauge').classList.toggle('turned', board.side === 'b');
}

function engineProblem() {
  engine = checker = null;
  review.close();
  get('engine').checked = false;
  think({});
  say('The computer analysis could not start in this browser. Everything else still works.');
}

// ------------------------------------------------------------------------- Opening and copying

function say(text) {
  get('message').textContent = text;
  get('message').hidden = !text;
}

function openPgn(text) {
  gamesInFile = splitGames(text);
  const many = gamesInFile.length > 1;
  get('games-box').hidden = !many;
  get('games').replaceChildren(
    ...gamesInFile.slice(0, MOST_GAMES).map(({title}, number) => new Option(`${number + 1}. ${title}`, number)),
  );
  if (gamesInFile.length) openFromFile(0);
  else say('There is no chess game in this text. Copy the whole PGN and try again.');
}

function openFromFile(number) {
  try {
    const {game: found, problem} = readGame(gamesInFile[number]);
    open(found);
    say(problem);
    if (!problem) get('desk').scrollIntoView({behavior: 'smooth', block: 'start'});
  } catch (error) {
    say(error.message);
  }
}

/** Older files do not use UTF-8, and then names such as "Müller" need the older alphabet. */
function decode(bytes) {
  try {
    return new TextDecoder('utf-8', {fatal: true}).decode(bytes);
  } catch {
    return new TextDecoder('windows-1252').decode(bytes);
  }
}

async function copy(box) {
  box.select();
  try {
    await navigator.clipboard.writeText(box.value);
    say('Copied.');
  } catch {
    say('Your browser did not allow copying. The text is selected, so press Ctrl+C.');
  }
}

const when = (id, name, act) => get(id).addEventListener(name, act);

when('first', 'click', () => go(game.root));
when('back', 'click', () => go(here.parent));
when('next', 'click', () => go(here.next[0]));
when('last', 'click', () => {
  let node = here;
  while (node.next.length) [node] = node.next;
  go(node);
});
when('flip', 'click', () => go(here, board.side === 'w' ? 'b' : 'w'));
when('main', 'click', () => {
  makeMainLine(here);
  drawMoves();
  go(here);
});
when('remove', 'click', () => {
  const {parent} = here;
  removeMove(here);
  drawMoves();
  go(parent);
});
when('new', 'click', () => {
  if (game.root.next.length && !window.confirm('Remove all moves and start with a new board?')) return;
  get('games-box').hidden = true;
  say('');
  open(newGame());
});
when('check', 'click', () => {
  if (!review.busy) return review.start(game.root);
  review.close();
  drawMoves();
  go(here);
});
when('engine', 'change', () => {
  remember('engine', get('engine').checked);
  go(here);
});
when('pgn-form', 'submit', (event) => {
  event.preventDefault();
  openPgn(get('pgn').value);
});
when('file', 'change', async () => {
  const [file] = get('file').files;
  get('file').value = ''; // So the same file can be chosen again.
  if (!file) return;
  if (file.size > BIGGEST_FILE) say('This file is too big. Choose one smaller than 3 MB.');
  else openPgn(decode(await file.arrayBuffer()));
});
when('games', 'change', () => openFromFile(Number(get('games').value)));
when('fen-form', 'submit', (event) => {
  event.preventDefault();
  try {
    open(newGame(readFen(get('fen').value)));
    say('');
    get('desk').scrollIntoView({behavior: 'smooth', block: 'start'});
  } catch (error) {
    say(error.message);
  }
});
when('copy-pgn', 'click', () => copy(get('pgn')));
when('copy-fen', 'click', () => copy(get('fen')));
document.addEventListener('keydown', (event) => {
  if (event.ctrlKey || event.altKey || event.metaKey || event.target.closest('input, textarea, select')) return;
  const node = {ArrowLeft: here.parent, ArrowRight: here.next[0]}[event.key];
  if (!node) return;
  event.preventDefault();
  go(node);
});

// Other pages link here with a position and its moves, for example the answer of a puzzle. After a
// game against the computer, "check" asks for the mistakes at once.
function begin() {
  const asked = new URLSearchParams(window.location.search);
  get('engine').checked = remembered('engine', false) === true;
  try {
    const first = newGame(asked.has('fen') ? readFen(asked.get('fen')) : START);
    let node = first.root;
    for (const move of (asked.get('moves') ?? '').split(',')) {
      node = (move && addMove(node, {from: move.slice(0, 2), to: move.slice(2, 4), promotion: move[4]})) || node;
    }
    open(first, asked.get('side') === 'b' ? 'b' : 'w');
    if (asked.has('check') && first.root.next.length) review.start(first.root, asked.get('check') === 'me' ? board.side : null);
  } catch (error) {
    open(newGame());
    say(error.message);
  }
}

begin();
