// The boards that views.py shows must be real positions, and its endings must be won for White.

import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {look, readFen} from '../static/chessboard/game.js';
import {isPlacement} from '../static/chessboard/moves.js';

const text = readFileSync(new URL('../views.py', import.meta.url), 'utf-8');

test('the small boards on the start page', () => {
  const boards = [...text.matchAll(/'fen': '([^']+)'/g)].map(([, fen]) => fen);
  assert.ok(boards.length >= 6);
  for (const board of boards) assert.ok(isPlacement(board), board);
});

test('the endings to practise', () => {
  const endings = [...text.matchAll(/\('([^']+ w - - 0 1)'/g)].map(([, fen]) => fen);
  assert.equal(endings.length, 5);
  for (const fen of endings) {
    assert.equal(readFen(fen), fen);
    const {ending, turn} = look(fen);
    assert.deepEqual([ending, turn], ['', 'w'], fen);
    const white = fen.split(' ')[0].replace(/[^A-Z]/g, '');
    assert.ok(['QK', 'RKR', 'RK', 'BKB', 'KP'].includes(white), white);
  }
});
