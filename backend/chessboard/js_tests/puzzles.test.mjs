// Plays through every puzzle with the same code as the Tactics page.

import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

import {addMove, look, newGame, readFen} from '../static/chessboard/game.js';

const puzzles = JSON.parse(readFileSync(new URL('../static/chessboard/puzzles.json', import.meta.url)));

test('every puzzle can be solved', () => {
  for (const [id, fen, text, , kinds] of puzzles) {
    const moves = text.split(' ');
    // The other side starts and the visitor finishes, so the number of moves is even.
    assert.equal(moves.length % 2, 0, id);
    assert.equal(readFen(fen), newGame(fen).root.fen, id);
    let node = newGame(fen).root;
    for (const move of moves) {
      node = addMove(node, {from: move.slice(0, 2), to: move.slice(2, 4), promotion: move[4]});
      assert.ok(node, `${id}: ${move} is not possible`);
      assert.equal(node.uci, move, id);
    }
    const mate = kinds.some((kind) => /mate/i.test(kind));
    if (mate) assert.equal(look(node.fen).ending, 'checkmate', id);
  }
});

test('puzzles are listed once', () => {
  assert.equal(new Set(puzzles.map(([id]) => id)).size, puzzles.length);
});
