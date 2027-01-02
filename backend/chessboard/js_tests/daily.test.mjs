// Tests for the puzzle of the day and the levels of puzzles.

import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {levelOf, puzzleOfTheDay} from '../static/chessboard/solver.js';

const puzzles = JSON.parse(readFileSync(new URL('../static/chessboard/puzzles.json', import.meta.url)))
  .map(([id, fen, moves, rating, kinds]) => ({id, fen, moves: moves.split(' '), rating, kinds}));

test('ratings become levels from 1 to 5', () => {
  assert.deepEqual([400, 899, 900, 1199, 1200, 1500, 1800, 2900].map(levelOf), [1, 1, 2, 2, 3, 4, 5, 5]);
});

test('each day has its own easy puzzle, the same in the morning and in the evening', () => {
  const day = (number, hour = 12) => puzzleOfTheDay(puzzles, new Date(2027, 0, number, hour));
  assert.equal(day(5, 0), day(5, 23));
  const year = Array.from({length: 365}, (_, number) => day(number + 1));
  year.forEach((puzzle, number) => {
    assert.ok(levelOf(puzzle.rating) < 3);
    if (number) assert.notEqual(puzzle, year[number - 1]);
  });
  assert.ok(new Set(year).size > 200);
});
