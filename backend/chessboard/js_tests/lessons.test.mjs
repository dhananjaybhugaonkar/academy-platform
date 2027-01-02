// Every lesson of "Learn the pieces" must be possible, and also possible to get wrong.

import assert from 'node:assert/strict';
import test from 'node:test';

import {look, readFen} from '../static/chessboard/game.js';
import {LESSONS, collect, reachesGoal, shortest, ways} from '../static/chessboard/lessons.js';

const steps = LESSONS.flatMap(({id, piece, steps: list}) => list.map((step, place) => ({name: `${id} ${place + 1}`, piece, step})));

test('all stars can be collected', () => {
  for (const {name, piece, step} of steps.filter(({step: {stars}}) => stars)) {
    assert.ok(shortest(step, piece) >= 1, name);
    for (const star of step.stars) assert.ok(star !== step.from && !step.walls?.[star], `${name}: ${star}`);
    assert.equal(new Set(step.stars).size, step.stars.length, name);
  }
});

test('every position has right and wrong moves, and a task in words', () => {
  for (const {name, step} of steps.filter(({step: {fen}}) => fen)) {
    readFen(step.fen);
    const moves = Object.entries(look(step.fen).legal).flatMap(([from, list]) => list.map((to) => ({from, to, promotion: 'q'})));
    const right = moves.filter((move) => reachesGoal(step, move));
    assert.ok(right.length >= 1 && right.length < moves.length, `${name}: ${right.length} of ${moves.length}`);
    assert.ok(step.text, name);
  }
});

test('the computer finds the shortest way, and sees when there is none', () => {
  assert.equal(shortest({from: 'a1', stars: ['a6', 'f6']}, 'r'), 2);
  assert.equal(shortest({from: 'g1', stars: ['f3', 'g1']}, 'n'), 2);
  assert.equal(shortest({from: 'c1', stars: ['c2']}, 'b'), null); // A bishop never changes its color.
  assert.equal(shortest({from: 'a1', stars: ['a3'], walls: {a2: 'wp', b1: 'wp'}}, 'r'), null);
});

test('a pawn may step on a star, and becomes another piece on the last row', () => {
  const pawn = {piece: 'p', at: 'd2', left: ['d3', 'e3']};
  assert.deepEqual(ways({}, pawn).sort(), ['d3', 'd4', 'e3']);
  assert.deepEqual(collect({piece: 'p', at: 'a7', left: ['a8', 'h1']}, 'a8'), {piece: 'q', at: 'a8', left: ['h1']});
  assert.equal(collect({piece: 'p', at: 'a7', left: []}, 'a8', 'n').piece, 'n');
  assert.equal(collect({piece: 'r', at: 'a7', left: []}, 'a8').piece, 'r');
});
