// Tests for how each piece moves on its own, used by the lessons and the board editor.

import assert from 'node:assert/strict';
import test from 'node:test';

import {isLight, isPlacement, lineOf, reach, stepFrom, writePieces} from '../static/chessboard/moves.js';

const count = (piece, from, others = {}) => reach({...others, [from]: piece}, from).length;

test('every piece reaches the right number of squares on an empty board', () => {
  const numbers = ['q', 'r', 'b', 'n', 'k'].map((kind) => [count(`w${kind}`, 'd4'), count(`b${kind}`, 'a1')]);
  assert.deepEqual(numbers, [[27, 21], [14, 14], [13, 7], [8, 2], [8, 3]]);
});

test('pieces stop before their own pieces and can capture the other ones', () => {
  const pieces = {a1: 'wr', a3: 'wp', c1: 'bn', d1: 'bq'};
  assert.deepEqual(reach(pieces, 'a1').sort(), ['a2', 'b1', 'c1']);
  assert.deepEqual(reach({b1: 'wn', a2: 'wp', b2: 'wp', c2: 'wp', d2: 'wp'}, 'b1').sort(), ['a3', 'c3']);
});

test('a pawn takes two steps only from its first row, and captures on the diagonal', () => {
  assert.deepEqual(reach({e2: 'wp'}, 'e2'), ['e3', 'e4']);
  assert.deepEqual(reach({e3: 'wp'}, 'e3'), ['e4']);
  assert.deepEqual(reach({e7: 'bp'}, 'e7'), ['e6', 'e5']);
  assert.deepEqual(reach({e2: 'wp', e3: 'bn', d3: 'bn', f3: 'wn'}, 'e2'), ['d3']);
  assert.deepEqual(reach({e2: 'wp', e4: 'bn'}, 'e2'), ['e3']);
  assert.deepEqual(reach({e8: 'wp'}, 'e8'), []);
});

test('files, rows, diagonals and the colors of squares', () => {
  assert.equal(stepFrom('h8', 1, 0), null);
  assert.deepEqual(lineOf('file', 'e4').sort(), ['e1', 'e2', 'e3', 'e4', 'e5', 'e6', 'e7', 'e8']);
  assert.equal(lineOf('row', 'a8').length, 8);
  assert.deepEqual(lineOf('diagonal', 'a1').sort(), ['a1', 'b2', 'c3', 'd4', 'e5', 'f6', 'g7', 'h8']);
  assert.deepEqual(['h1', 'a8', 'a1', 'e4', 'd4'].map(isLight), [true, true, false, true, false]);
});

test('positions as text', () => {
  const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR';
  assert.equal(writePieces({}), '8/8/8/8/8/8/8/8');
  assert.equal(writePieces({a8: 'br', h8: 'bk', e4: 'wq'}), 'r6k/8/8/8/4Q3/8/8/8');
  for (const good of [START, '8/8/8/8/8/8/8/8', '11111111/8/8/8/8/8/8/K7']) assert.ok(isPlacement(good), good);
  for (const bad of ['', '8/8', `${START}/8`, '9/8/8/8/8/8/8/8', 'x7/8/8/8/8/8/8/8', 'pppppppppp/8/8/8/8/8/8/8']) {
    assert.ok(!isPlacement(bad), bad);
  }
});
