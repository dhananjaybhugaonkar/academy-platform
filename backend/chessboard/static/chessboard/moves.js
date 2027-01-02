// How each piece moves, without any other rule of chess. For lessons with only a few pieces on
// the board, and even without kings. The pages with real games use game.js.

const FILES = 'abcdefgh';
const STRAIGHT = [[0, 1], [1, 0], [0, -1], [-1, 0]];
const DIAGONAL = [[1, 1], [1, -1], [-1, -1], [-1, 1]];
const KNIGHT = [[1, 2], [2, 1], [2, -1], [1, -2], [-1, -2], [-2, -1], [-2, 1], [-1, 2]];
const WAYS = {
  r: {steps: STRAIGHT, far: true},
  b: {steps: DIAGONAL, far: true},
  q: {steps: [...STRAIGHT, ...DIAGONAL], far: true},
  k: {steps: [...STRAIGHT, ...DIAGONAL]},
  n: {steps: KNIGHT},
};

/** The square that many steps to the right and up, or null beside the board. */
export function stepFrom(name, right, up) {
  const file = FILES.indexOf(name[0]) + right;
  const row = Number(name[1]) + up;
  return file >= 0 && file < 8 && row > 0 && row < 9 ? FILES[file] + row : null;
}

/** Every square that the piece on this square can go to. Pieces look like {e4: 'wr', e7: 'bp'}. */
export function reach(pieces, from) {
  const [color, kind] = pieces[from];
  const squares = [];
  /** Adds a square. False when the way ends there. */
  const add = (name) => {
    if (!name || pieces[name]?.[0] === color) return false;
    squares.push(name);
    return !pieces[name];
  };
  if (kind === 'p') {
    const up = color === 'w' ? 1 : -1;
    const ahead = stepFrom(from, 0, up);
    if (ahead && !pieces[ahead]) {
      squares.push(ahead);
      const second = stepFrom(from, 0, 2 * up);
      if (from[1] === (color === 'w' ? '2' : '7') && !pieces[second]) squares.push(second);
    }
    for (const right of [-1, 1]) {
      const beside = stepFrom(from, right, up);
      if (beside && pieces[beside] && pieces[beside][0] !== color) squares.push(beside);
    }
    return squares;
  }
  const {steps, far} = WAYS[kind];
  for (const [right, up] of steps) {
    for (let count = 1; add(stepFrom(from, right * count, up * count)) && far; count += 1);
  }
  return squares;
}

/** The squares of the file, row or both diagonals of a square. */
export function lineOf(kind, name) {
  const steps = {file: [[0, 1], [0, -1]], row: [[1, 0], [-1, 0]], diagonal: DIAGONAL}[kind];
  const squares = [name];
  for (const [right, up] of steps) {
    for (let count = 1, next; (next = stepFrom(name, right * count, up * count)); count += 1) squares.push(next);
  }
  return squares;
}

/** True for the light squares. The corner at the right of each player, such as h1, is light. */
export function isLight(name) {
  return (FILES.indexOf(name[0]) + Number(name[1])) % 2 === 0;
}

/** True when a text can be the first part of a FEN: 8 rows with 8 squares each. */
export function isPlacement(text) {
  const rows = text.split('/');
  const size = (row) => [...row].reduce((sum, letter) => sum + (Number(letter) || 1), 0);
  return rows.length === 8 && rows.every((row) => /^[1-8pnbrqkPNBRQK]+$/.test(row) && size(row) === 8);
}

/** The first part of a FEN for pieces such as {e1: 'wk'}. */
export function writePieces(pieces) {
  return [8, 7, 6, 5, 4, 3, 2, 1].map((row) => {
    let text = '';
    for (const file of FILES) {
      const piece = pieces[file + row];
      text += piece ? (piece[0] === 'w' ? piece[1].toUpperCase() : piece[1]) : '1';
    }
    return text.replace(/1+/g, (empty) => empty.length);
  }).join('/');
}
