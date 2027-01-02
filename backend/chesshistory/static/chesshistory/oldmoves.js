// How the pieces moved in the old game, on an empty board. Rook, knight and king are the same today.

import {reach, stepFrom} from '../chessboard/moves.js';

const CORNERS = [[1, 1], [1, -1], [-1, -1], [-1, 1]];
const OLD = {
  q: (from) => CORNERS.map(([right, up]) => stepFrom(from, right, up)), // The adviser: one step.
  b: (from) => CORNERS.map(([right, up]) => stepFrom(from, 2 * right, 2 * up)), // The elephant: a jump.
  p: (from) => [stepFrom(from, 0, 1)], // Never two steps.
};

export function oldReach(kind, from) {
  return OLD[kind] ? OLD[kind](from).filter(Boolean) : reach({[from]: `w${kind}`}, from);
}
