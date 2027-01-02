// The "Play" page: a game against the computer, or against a friend on the same screen.

import {Board} from './board.js';
import {START, addMove, endingOf, look, newGame, readFen, removeMove, toMove} from './game.js';
import {remember, remembered} from './memory.js';
import {BEST, LEVELS, Opponent, START_RATING, levelFor, newRating} from './opponent.js';

const HINT = {...BEST, time: 700};
const ENDINGS = {
  checkmate: 'Checkmate.',
  stalemate: 'Stalemate: there is no move left, so it is a draw.',
  'too few pieces': 'Draw: there are too few pieces left to give checkmate.',
  'fifty moves': 'Draw: 50 moves without a capture or a pawn move.',
  'three times': 'Draw: the same position came three times.',
};

const get = (id) => document.getElementById(id);
const board = new Board(get('board'), (move) => play(move));
const you = {rating: remembered('rating', START_RATING), games: remembered('games', 0)};
let opponent = null;
let game = null; // {root, end, side, against, level, find, clean, over}
let here = null; // The position on the board. It can be an earlier one.

const other = (side) => (side === 'w' ? 'b' : 'w');
const wait = (time) => new Promise((done) => setTimeout(done, time));
const turnOf = (node) => node.fen.split(' ')[1];
const isComputer = () => game.against === 'computer';

/** The moves from the start to this position. */
function movesTo(node) {
  const moves = [];
  for (let item = node; item.parent; item = item.parent) moves.unshift(item);
  return moves;
}

// ------------------------------------------------------------------------- Before the game

function readSetup() {
  const form = new FormData(get('setup'));
  const fen = form.get('start') || START;
  const ending = Boolean(get('start').selectedOptions[0].dataset.ending);
  const find = get('find').checked && fen === START;
  const pieces = form.get('pieces');
  return {
    fen,
    against: form.get('against'),
    // Someone who practises an ending always gets the winning side, and the best defence.
    side: ending ? turnOf({fen}) : pieces === 'any' ? 'wb'[Math.floor(Math.random() * 2)] : pieces,
    level: ending ? BEST : find ? levelFor(you.rating) : LEVELS[Number(get('level').value)],
    find,
  };
}

function showSetup() {
  const {fen, against, find} = readSetup();
  const ending = Boolean(get('start').selectedOptions[0].dataset.ending);
  const level = find ? levelFor(you.rating) : LEVELS[Number(get('level').value)];
  get('for-computer').hidden = against === 'friend';
  get('for-start').hidden = ending;
  get('ending-text').hidden = !ending;
  // A game from a chosen position says little about somebody's level, so it has no search for it.
  get('find').parentElement.hidden = fen !== START;
  get('level').disabled = find;
  if (find) get('level').value = LEVELS.indexOf(level);
  get('level-name').textContent = `about ${level.rating}`;
  get('level-words').textContent = level.name;
  let words = 'You choose how strong the computer is.';
  if (find) {
    words = you.games
      ? `Your level here is about ${you.rating}. It changes after each game.`
      : `The first game starts at about ${START_RATING}. After each game the computer gets stronger or weaker.`;
  }
  get('find-text').textContent = words;
  const pieces = new FormData(get('setup')).get('pieces');
  board.show({fen, side: ending ? turnOf({fen}) : pieces === 'b' && against === 'computer' ? 'b' : 'w'});
}

function openSetup() {
  opponent?.forget();
  game = here = null;
  remember('game', null);
  get('setup').hidden = false;
  get('game').hidden = true;
  board.setArrows([]);
  say('');
  showPlayers();
  showSetup();
}

function begin({fen, side, against, level, find, clean = true}, moves = []) {
  const {root} = newGame(fen);
  game = {root, end: root, side, against, level, find, clean, over: false};
  for (const move of moves) game.end = addMove(game.end, toMove(move)) ?? game.end;
  get('setup').hidden = true;
  get('game').hidden = false;
  get('after').hidden = true;
  get('new-level').textContent = '';
  say('');
  here = null; // So the board turns to the right side.
  go(game.end);
  board.comeIntoView();
  next();
}

// ------------------------------------------------------------------------- The game

/** Shows a position of the game. Only the last one can be played on. */
function go(node, side = here ? board.side : game.side) {
  here = node;
  const {legal, check} = look(node.fen);
  const canMove = node === game.end && !game.over && (!isComputer() || turnOf(node) === game.side);
  board.setArrows([]);
  board.show({
    fen: node.fen, legal: canMove ? legal : {}, last: node.san ? [node.from, node.to] : [], check, side,
  });
  get('first').disabled = get('back').disabled = !node.parent;
  get('next').disabled = get('last').disabled = node === game.end;
  get('undo').disabled = game.over || movesTo(game.end).length < (isComputer() && game.side === 'b' ? 2 : 1);
  get('hint').disabled = !canMove;
  get('resign').disabled = game.over || !isComputer();
  drawMoves();
  showPlayers();
}

function play(move) {
  const node = addMove(game.end, move);
  if (!node) return;
  game.end = node;
  go(node);
  next();
}

/** What happens after a move: the end of the game, or the next turn. */
function next() {
  const ending = endingOf(game.end);
  if (ending) {
    const mated = turnOf(game.end);
    const result = ending !== 'checkmate' ? 0.5 : mated === game.side ? 0 : 1;
    const winner = mated === 'w' ? 'Black' : 'White';
    const words = ending !== 'checkmate' ? '' : isComputer() ? (result ? 'You win! ' : 'The computer wins. ') : `${winner} wins! `;
    finish(result, words + ENDINGS[ending]);
    return;
  }
  save();
  const turn = turnOf(game.end);
  const check = look(game.end.fen).check ? ' Check!' : '';
  if (!isComputer()) {
    status(`${turn === 'w' ? 'White' : 'Black'} to move.${check}`);
  } else if (turn === game.side) {
    status(`Your move.${check}`);
  } else {
    computerMoves();
  }
}

async function computerMoves() {
  const {end, root, level} = game;
  status('The computer is thinking…');
  const question = {fen: root.fen, moves: movesTo(end).map(({uci}) => uci), level};
  // It waits a moment, so you can see your own move first.
  const [answer] = await Promise.all([ask(question), wait(600)]);
  if (answer && game?.end === end && !game.over) play(toMove(answer.move));
}

function ask(question) {
  opponent ??= new Opponent({
    ...get('desk').dataset,
    onProblem: () => say('The computer player could not start in this browser. You can still play against a friend on this screen.'),
  });
  return opponent.ask(question);
}

function finish(result, words) {
  game.over = true;
  remember('game', null);
  go(game.end);
  status(words);
  get('after').hidden = false;
  const moves = movesTo(game.end).map(({uci}) => uci).join(',');
  const check = isComputer() ? 'me' : 'both';
  get('look').href = `${get('look').dataset.page}?${new URLSearchParams({fen: game.root.fen, moves, side: game.side, check})}`;
  if (!isComputer() || !game.find) return;
  if (!game.clean) {
    get('new-level').textContent = 'You used a hint or took a move back, so your level stays the same.';
    return;
  }
  const before = you.rating;
  you.rating = newRating(before, you.games, game.level, result);
  you.games += 1;
  remember('rating', you.rating);
  remember('games', you.games);
  const change = you.rating - before;
  get('new-level').textContent = `Your level here is about ${you.rating} now (${change < 0 ? '−' : '+'}${Math.abs(change)}). `
    + `The next game is against about ${levelFor(you.rating).rating}.`;
}

/** The game goes on after a reload, for example when somebody closes the page by accident. */
function save() {
  const {root, end, side, against, level, find, clean} = game;
  remember('game', {
    fen: root.fen, moves: movesTo(end).map(({uci}) => uci), side, against, find, clean, rating: level.rating,
  });
}

// ------------------------------------------------------------------------- Words and lists

function say(text) {
  get('message').textContent = text;
  get('message').hidden = !text;
}

function status(text) {
  get('status').textContent = text;
}

function drawMoves() {
  const cells = [];
  const moves = movesTo(game.end);
  for (const [place, node] of moves.entries()) {
    if (place === 0 || node.color === 'w') {
      cells.push(Object.assign(document.createElement('span'), {className: 'number', textContent: node.number}));
      if (node.color === 'b') cells.push(Object.assign(document.createElement('span'), {className: 'empty', textContent: '…'}));
    }
    const button = Object.assign(document.createElement('button'), {type: 'button', textContent: node.san});
    if (node === here) button.setAttribute('aria-current', 'true');
    button.addEventListener('click', () => go(node));
    cells.push(button);
  }
  get('moves').replaceChildren(...cells);
  const now = get('moves').querySelector('[aria-current]');
  if (now) get('moves').scrollTop = now.offsetTop - get('moves').clientHeight / 2;
}

const WORTH = {p: 1, n: 3, b: 3, r: 5, q: 9};

/** The names above and below the board, with the pieces that each side has taken. */
function showPlayers() {
  for (const [id, side] of [['above', other(board.side)], ['below', board.side]]) {
    const line = get(id);
    line.replaceChildren();
    if (!game) continue;
    const mine = isComputer() && side === game.side;
    const name = !isComputer() ? (side === 'w' ? 'White' : 'Black') : mine ? 'You' : `Computer, about ${game.level.rating}`;
    line.append(Object.assign(document.createElement('strong'), {textContent: name}));
    const count = (fen, piece) => fen.split(' ')[0].split(piece).length - 1;
    const taken = document.createElement('span');
    let points = 0;
    for (const piece of 'pnbrq') {
      const [theirs, own] = side === 'w' ? [piece, piece.toUpperCase()] : [piece.toUpperCase(), piece];
      points += WORTH[piece] * (count(here.fen, own) - count(here.fen, theirs));
      for (let left = count(game.root.fen, theirs) - count(here.fen, theirs); left > 0; left -= 1) {
        taken.append(Object.assign(document.createElement('i'), {className: `piece ${other(side)}${piece}`}));
      }
    }
    line.append(taken);
    if (points > 0) line.append(Object.assign(document.createElement('b'), {textContent: `+${points}`}));
  }
}

// ------------------------------------------------------------------------- Buttons

const when = (id, name, act) => get(id).addEventListener(name, act);

when('setup', 'submit', (event) => {
  event.preventDefault();
  const data = new FormData(get('setup'));
  remember('play', {
    against: data.get('against'), pieces: data.get('pieces'), find: get('find').checked, level: get('level').value,
  });
  begin(readSetup());
});
when('setup', 'input', showSetup);
when('first', 'click', () => go(game.root));
when('back', 'click', () => go(here.parent));
when('next', 'click', () => go(here.next[0]));
when('last', 'click', () => go(game.end));
when('flip', 'click', () => go(here, other(board.side)));
when('undo', 'click', () => {
  opponent?.forget();
  game.clean = false;
  // Against the computer, its answer goes back too, so it is your turn again.
  do {
    const {parent} = game.end;
    removeMove(game.end);
    game.end = parent;
  } while (isComputer() && turnOf(game.end) !== game.side && game.end.parent);
  go(game.end);
  next();
});
when('hint', 'click', async () => {
  const {end} = game;
  get('hint').disabled = true;
  game.clean = false;
  const answer = await ask({fen: end.fen, level: HINT});
  if (answer && game?.end === end && here === end) board.setArrows([toMove(answer.move)]);
});
when('resign', 'click', () => {
  if (!window.confirm('Do you want to give up this game?')) return;
  opponent?.forget();
  finish(0, 'You gave up. The computer wins.');
});
when('new', 'click', () => {
  if (game.over || !game.end.parent || window.confirm('Stop this game and start a new one?')) openSetup();
});
when('again', 'click', () => {
  if (isComputer() && game.root.fen === START) {
    begin({fen: START, against: 'computer', find: game.find, side: other(game.side), level: game.find ? levelFor(you.rating) : game.level});
  } else {
    begin({...game, fen: game.root.fen, clean: true});
  }
});
document.addEventListener('keydown', (event) => {
  if (!game || event.ctrlKey || event.altKey || event.metaKey || event.target.closest('input, select')) return;
  const node = {ArrowLeft: here.parent, ArrowRight: here === game.end ? null : here.next[0]}[event.key];
  if (!node) return;
  event.preventDefault();
  go(node);
});

// ------------------------------------------------------------------------- Opening the page

function open() {
  const usual = remembered('play', {});
  for (const name of ['against', 'pieces']) {
    const choice = get('setup').querySelector(`[name=${name}][value="${usual[name]}"]`);
    if (choice) choice.checked = true;
  }
  get('find').checked = usual.find !== false;
  get('level').value = usual.level ?? 2;

  // Other pages link here with a position, such as the board editor.
  const asked = new URLSearchParams(window.location.search);
  if (asked.has('fen')) {
    try {
      const fen = readFen(asked.get('fen'));
      get('start').prepend(new Option('The position you chose', fen, true, true));
      const side = asked.get('side') === 'b' ? 'b' : 'w';
      get('setup').querySelector(`[name=pieces][value=${side}]`).checked = true;
      if (look(fen).ending) throw new Error('This game is over already. Choose another position.');
    } catch (error) {
      if (get('start').options[0].text === 'The position you chose') get('start').remove(0);
      showSetup();
      say(error.message);
      return;
    }
  } else {
    const saved = remembered('game', null);
    if (saved?.moves?.length) {
      const level = LEVELS.find(({rating}) => rating === saved.rating) ?? LEVELS[2];
      begin({...saved, level}, saved.moves);
      say('Welcome back. Your last game goes on.');
      return;
    }
  }
  showSetup();
}

open();
