// One chess game, kept as a tree. Every position knows the move before it and the moves after
// it. The first move after a position is the main line, and any others are side lines.
//
// Two text formats are used all over the chess world, and this file reads and writes both:
//   FEN is one position, for example "8/8/8/8/8/5k2/6q1/7K w - - 0 1".
//   PGN is a whole game, for example "1. e4 e5 2. Nf3 Nc6".

import {Chess, DEFAULT_POSITION} from './vendor/chess.js';

export const START = DEFAULT_POSITION;

// PGN writes short opinions about a move as numbers.
const OPINIONS = {
  1: '!', 2: '?', 3: '!!', 4: '??', 5: '!?', 6: '?!', 10: '=', 13: '∞',
  14: '⩲', 15: '⩱', 16: '±', 17: '∓', 18: '+−', 19: '−+',
};

/** Turns a computer move such as "e7e8q" into {from: 'e7', to: 'e8', promotion: 'q'}. */
export function toMove(uci) {
  return {from: uci.slice(0, 2), to: uci.slice(2, 4), promotion: uci[4]};
}

/** A new game. It can start from any position. */
export function newGame(fen = START, tags = {}) {
  return {tags, result: '*', root: {fen, parent: null, next: [], comment: '', opinions: []}};
}

/** Adds a move after this position, or finds it if it is already there. Null if not allowed. */
export function addMove(node, move) {
  let made;
  try {
    made = new Chess(node.fen).move(move);
  } catch {
    return null;
  }
  const known = node.next.find((item) => item.uci === made.lan);
  if (known) return known;
  const added = {
    parent: node,
    next: [],
    comment: '',
    opinions: [],
    fen: made.after,
    color: made.color,
    number: Number(made.before.split(' ')[5]),
    san: made.san, // How people write the move: "Nf3".
    uci: made.lan, // How computers write it: "g1f3".
    from: made.from,
    to: made.to,
  };
  node.next.push(added);
  return added;
}

export function removeMove(node) {
  node.parent.next = node.parent.next.filter((item) => item !== node);
}

/** Makes the line that leads to this move the main line. */
export function makeMainLine(node) {
  for (let item = node; item.parent; item = item.parent) {
    const {next} = item.parent;
    next.splice(next.indexOf(item), 1);
    next.unshift(item);
  }
}

export function isMainLine(node) {
  for (let item = node; item.parent; item = item.parent) {
    if (item.parent.next[0] !== item) return false;
  }
  return true;
}

/** What the board needs to know: whose turn it is, which moves are allowed, and any ending. */
export function look(fen) {
  const chess = new Chess(fen);
  const turn = chess.turn();
  const legal = {};
  for (const {from, to} of chess.moves({verbose: true})) {
    legal[from] ??= [];
    if (!legal[from].includes(to)) legal[from].push(to); // A promotion is listed four times.
  }
  let ending = '';
  if (chess.isCheckmate()) ending = 'checkmate';
  else if (chess.isStalemate()) ending = 'stalemate';
  else if (chess.isInsufficientMaterial()) ending = 'too few pieces';
  const check = chess.isCheck() ? chess.findPiece({type: 'k', color: turn})[0] : null;
  return {turn, legal, ending, check};
}

/** How the game ended, with the two rules that look at the moves before this one as well. */
export function endingOf(node) {
  const {ending} = look(node.fen);
  if (ending) return ending;
  if (Number(node.fen.split(' ')[4]) >= 100) return 'fifty moves';
  const place = ({fen}) => fen.split(' ').slice(0, 4).join(' ');
  let times = 0;
  for (let item = node; item; item = item.parent) times += place(item) === place(node) ? 1 : 0;
  return times >= 3 ? 'three times' : '';
}

/** Turns computer moves such as "g1f3" into the way people write them, with move numbers. */
export function inWords(fen, moves) {
  const chess = new Chess(fen);
  const words = [];
  for (const uci of moves) {
    const number = chess.moveNumber();
    const white = chess.turn() === 'w';
    try {
      const {san} = chess.move(toMove(uci));
      if (white) words.push(`${number}. ${san}`);
      else words.push(words.length ? san : `${number}… ${san}`);
    } catch {
      break;
    }
  }
  return words.join(' ');
}

// ---------------------------------------------------------------- Reading a position (FEN)

const CASTLING = {K: ['wk', 'e1', 'h1'], Q: ['wk', 'e1', 'a1'], k: ['bk', 'e8', 'h8'], q: ['bk', 'e8', 'a8']};

/** Checks a position and returns it tidied up. Throws an error that says what is wrong. */
export function readFen(text) {
  const typed = text.trim().split(/\s+/);
  // People often copy only the first part, so the other parts get their usual values.
  const parts = ['', 'w', '-', '-', '0', '1'].map((usual, place) => typed[place] || usual);
  let chess;
  try {
    chess = new Chess(parts.join(' '));
  } catch {
    throw new Error('This is not a chess position. Copy the whole FEN text and try again.');
  }
  const pieces = chess.board().flat().filter(Boolean);
  for (const color of 'wb') {
    const mine = pieces.filter((piece) => piece.color === color);
    if (mine.length > 16 || mine.filter((piece) => piece.type === 'p').length > 8) {
      throw new Error('This position has too many pieces.');
    }
  }
  const waiting = chess.turn() === 'w' ? 'b' : 'w';
  const [king] = chess.findPiece({type: 'k', color: waiting});
  if (chess.isAttacked(king, chess.turn())) {
    throw new Error('This position is not possible: the king could be captured.');
  }
  const has = (square, name) => {
    const piece = chess.get(square);
    return piece ? piece.color + piece.type === name : false;
  };
  // Castling needs the king and that rook on their first squares.
  parts[2] = [...'KQkq'].filter((letter) => {
    const [name, home, corner] = CASTLING[letter];
    return parts[2].includes(letter) && has(home, name) && has(corner, `${name[0]}r`);
  }).join('') || '-';
  // Capturing "in passing" needs the pawn that just moved two squares.
  if (parts[3] !== '-') {
    const file = parts[3][0];
    const [pawn, ...empty] = waiting === 'b' ? [5, 6, 7] : [4, 3, 2];
    const possible = has(file + pawn, `${waiting}p`) && empty.every((row) => !chess.get(file + row));
    if (!possible) parts[3] = '-';
  }
  return new Chess(parts.join(' ')).fen();
}

// ---------------------------------------------------------------- Reading a game (PGN)

// The pieces a PGN text is made of, in the order we look for them.
const TOKEN = new RegExp(
  [
    String.raw`\[\s*(?<tag>\w+)\s+"(?<value>(?:[^"\\]|\\.)*)"\s*\]`, // [White "Anna"]
    String.raw`\{(?<comment>[^}]*)\}?`, // {A comment}
    String.raw`;(?<rest>[^\n]*)`, // ;A comment until the end of the line
    String.raw`(?<open>\()`, // A side line starts
    String.raw`(?<close>\))`, // and ends.
    String.raw`\$(?<opinion>\d+)`, // $1
    String.raw`(?<result>1-0|0-1|1/2-1/2|\*)`, // Who won
    String.raw`(?<number>\d+(?:\.+|(?=\s)))`, // 12.
    String.raw`(?<word>[^\s(){};$[\]]+)`, // Nf3
  ].join('|'),
  'gy',
);
const MOVE = /^(?:[PNBRQK]?[a-h]?[1-8]?[x-]?[a-h][1-8](?:=?[NBRQnbrq])?|[O0]-[O0](?:-[O0])?)[+#]*$/;

function* tokens(text) {
  TOKEN.lastIndex = 0;
  while (TOKEN.lastIndex < text.length) {
    const at = TOKEN.lastIndex;
    const found = TOKEN.exec(text);
    if (found) yield {...found.groups, at};
    else TOKEN.lastIndex = at + 1; // A space, or a letter that means nothing here.
  }
}

/** Finds the games in a PGN text, which can hold many. The moves are read later, by readGame. */
export function splitGames(text) {
  const games = [];
  let game = null;
  for (const token of tokens(text.replace(/^%.*$/gm, ''))) {
    // A name tag after the moves, or anything after the result, belongs to the next game.
    if (!game || (game.moves && token.tag) || game.ended) {
      game = {tags: {}, tokens: [], moves: false, depth: 0, ended: ''};
      games.push(game);
    }
    if (token.tag) {
      game.tags[token.tag] = token.value.replace(/\\(.)/g, '$1');
      continue;
    }
    game.tokens.push(token);
    game.moves ||= MOVE.test(cleanWord(token.word));
    game.depth += token.open ? 1 : token.close ? -1 : 0;
    if (token.result && game.depth <= 0) game.ended = token.result;
  }
  return games
    .filter((item) => item.moves || item.tags.FEN)
    .map((item) => ({title: titleOf(item), tags: item.tags, tokens: item.tokens}));
}

function cleanWord(word = '') {
  return word.replace(/[!?]+$/, '');
}

function titleOf({tags: {White = '?', Black = '?', Event = '?', Result}, ended}) {
  const known = (name) => name && name !== '?';
  const names = known(White) || known(Black) ? `${White} – ${Black}` : known(Event) ? Event : 'Game';
  const result = Result || ended || '*';
  return result === '*' ? names : `${names}, ${result}`;
}

/** Reads one game. `problem` says where reading stopped, when something was not understood. */
export function readGame({tags, tokens: found}) {
  const game = newGame(tags.FEN ? readFen(tags.FEN) : START, {...tags});
  game.result = tags.Result || '*';
  const back = []; // Where to continue after a side line ends.
  let node = game.root;
  let early = ''; // A comment before the first move of a side line.
  let skipping = 0; // Above zero while we skip a side line that we cannot read.
  for (const token of found) {
    const comment = (token.comment ?? token.rest)?.trim();
    if (skipping) {
      skipping += token.open ? 1 : token.close ? -1 : 0;
      if (!skipping) node = back.pop();
    } else if (comment) {
      if (back.length && node === back.at(-1).parent) early = comment;
      else node.comment = [node.comment, comment].filter(Boolean).join(' ');
    } else if (token.open && node.parent) {
      back.push(node);
      node = node.parent; // A side line shows another choice for the last move.
    } else if (token.close && back.length) {
      node = back.pop();
    } else if (token.opinion && node.parent) {
      node.opinions.push(Number(token.opinion));
    } else if (token.result && !back.length) {
      game.result = token.result;
      break;
    } else if (token.word) {
      const word = cleanWord(token.word);
      const isMove = MOVE.test(word);
      if (!isMove && (!/[a-z]/i.test(word) || word === 'e.p.')) continue; // A sign such as "+=".
      const added = isMove ? addMove(node, word) : null;
      if (added) {
        node = added;
        if (early) node.comment = early;
        const mark = Object.keys(OPINIONS).find((key) => OPINIONS[key] === token.word.slice(word.length));
        if (mark) node.opinions.push(Number(mark));
      } else if (back.length) {
        skipping = 1;
      } else {
        const place = node.parent ? `after ${node.number}${node.color === 'w' ? '.' : '…'} ${node.san}` : 'at the first move';
        return {game, problem: `Reading stopped ${place}, because "${token.word}" is not a possible move.`};
      }
      early = '';
    }
  }
  return {game, problem: ''};
}

/** The opinions about a move as people write them: "!?". */
export function opinionsOf(node) {
  return node.opinions.map((number) => OPINIONS[number] ?? '').join('');
}

/** A comment without the codes that websites put in it, such as [%clk 0:03:00]. */
export function commentOf(node) {
  return node.comment.replace(/\[%[^\]]*\]/g, '').replace(/\s+/g, ' ').trim();
}

// ---------------------------------------------------------------- Writing a game (PGN)

export function writePgn({tags, result, root}) {
  const all = {...tags};
  delete all.FEN;
  delete all.SetUp;
  if (all.Result) all.Result = result;
  if (root.fen !== START) Object.assign(all, {SetUp: '1', FEN: root.fen});
  const names = Object.entries(all).map(
    ([tag, value]) => `[${tag} "${value.replace(/["\\]/g, '\\$&')}"]\n`,
  );
  const moves = [...writeComment(root), ...writeLine(root, true), result].join(' ');
  return `${names.join('')}${names.length ? '\n' : ''}${moves}`;
}

function writeComment({comment}) {
  return comment ? [`{${comment.replaceAll('}', ')')}}`] : [];
}

function writeMove(node, showNumber) {
  const number = node.color === 'w' ? `${node.number}.` : `${node.number}...`;
  return [
    ...(node.color === 'w' || showNumber ? [number] : []),
    node.san,
    ...node.opinions.map((opinion) => `$${opinion}`),
    ...writeComment(node),
  ];
}

function writeLine(node, showNumber) {
  const words = [];
  while (node.next.length) {
    const [main, ...others] = node.next;
    words.push(...writeMove(main, showNumber));
    for (const other of others) {
      const line = [...writeMove(other, true), ...writeLine(other, other.comment !== '')];
      words.push(`(${line.join(' ')})`);
    }
    showNumber = others.length > 0 || main.comment !== '';
    node = main;
  }
  return words;
}
