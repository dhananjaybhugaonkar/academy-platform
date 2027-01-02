// Tests for the moves of the old game.

import assert from 'node:assert/strict';
import test from 'node:test';

import './shared.mjs';

const {oldReach} = await import('../static/chesshistory/oldmoves.js');
const {reach} = await import('../../chessboard/static/chessboard/moves.js');

test('the adviser, the elephant and the foot soldier moved in another way', () => {
  assert.deepEqual(oldReach('q', 'd4').sort(), ['c3', 'c5', 'e3', 'e5']);
  assert.deepEqual(oldReach('b', 'd4').sort(), ['b2', 'b6', 'f2', 'f6']);
  assert.deepEqual(oldReach('p', 'e2'), ['e3']);
  assert.deepEqual([oldReach('q', 'a1'), oldReach('b', 'h8'), oldReach('p', 'e8')], [['b2'], ['f6'], []]);
});

test('the rook, the knight and the king have not changed', () => {
  for (const kind of 'rnk') assert.deepEqual(oldReach(kind, 'e5'), reach({e5: `w${kind}`}, 'e5'));
});

test('an elephant reaches only eight squares of the whole board, as the page says', () => {
  const seen = new Set(['c1']);
  for (const from of seen) for (const to of oldReach('b', from)) seen.add(to); // The set grows while we walk.
  assert.equal(seen.size, 8);
});
