// Tests for "Find mistakes" on the analysis board.

import assert from 'node:assert/strict';
import test from 'node:test';

import {addMove, newGame} from '../static/chessboard/game.js';
import {inNumbers, judge, mainLine, tally, viewOf} from '../static/chessboard/mistakes.js';

function play(text, fen) {
  const game = newGame(fen);
  text.split(' ').reduce((node, move) => addMove(node, move), game.root);
  return game;
}

test('only the main line counts', () => {
  const {root} = play('e4 e5 Nf3');
  addMove(root, 'd4');
  assert.deepEqual(mainLine(root).map(({san}) => san ?? ''), ['', 'e4', 'e5', 'Nf3']);
});

test('a score counts for the side that moves, and a view always for White', () => {
  const [start, e4] = mainLine(play('e4').root);
  const white = viewOf(start, {move: 'e2e4', score: 300});
  const black = viewOf(e4, {move: 'e7e5', score: 300});
  assert.deepEqual([white.best, white.text, black.text], ['e2e4', '+3.0', '-3.0']);
  assert.ok(white.white > 70 && black.white < 30 && Math.abs(white.white + black.white - 100) < 0.01);
  assert.deepEqual([viewOf(start, {move: 'e2e4', score: 19997}), viewOf(e4, {move: 'e7e5', score: 19997})].map(({white: share, text}) => [share, text]), [[100, '#3'], [0, '#-3']]);
  assert.deepEqual([viewOf(start, {move: 'e2e4', score: -19998}).white, viewOf(start, {move: 'e2e4', score: -19998}).text], [0, '#-2']);
});

test('the end of a game needs no computer', () => {
  const mate = mainLine(play('f3 e5 g4 Qh4#').root).at(-1);
  assert.deepEqual(viewOf(mate), {best: null, white: 0, text: 'Checkmate'});
  const draw = mainLine(play('Kh1', '7k/8/8/8/8/8/8/6K1 w - - 0 1').root).at(-1);
  assert.deepEqual(viewOf(draw, null), {best: null, white: 50, text: 'Draw'});
});

test('a move that gives chances away is a mistake, but never the best move', () => {
  const nodes = mainLine(play('e4 e5 Qh5 Nf6 Qxe5+').root);
  const view = (white, best) => ({white, best, text: ''});
  const views = [view(52, 'e2e4'), view(52, 'c7c5'), view(53, 'g1f3'), view(40, 'b8c6'), view(75, 'h5e5'), view(40, 'f8e7')];
  const results = judge(nodes, views);
  assert.deepEqual(results.map(({kind}) => kind), ['', '', 'mistake', 'big', '']);
  assert.deepEqual(results.map(({isBest}) => isBest), [true, false, false, false, true]);
  assert.deepEqual(results.map(({place, best}) => [place, best])[2], [3, 'g1f3']);
  assert.deepEqual(tally(results, 'w'), {moves: 3, best: 2, mistakes: 1, big: 0});
  assert.deepEqual(tally(results, 'b'), {moves: 2, best: 0, mistakes: 0, big: 1});
});

test('numbers in words', () => {
  assert.deepEqual(
    [[0, 0], [1, 0], [2, 1], [0, 3]].map(([mistakes, big]) => inNumbers({mistakes, big})),
    ['no mistakes', '1 mistake', '2 mistakes and 1 big mistake', '3 big mistakes'],
  );
});
