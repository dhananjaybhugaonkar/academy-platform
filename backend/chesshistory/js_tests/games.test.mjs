// Plays through the famous games. Django gives their text to this test: see tests.py.

import assert from 'node:assert/strict';
import test from 'node:test';

const {commentOf, look, readGame, splitGames} = await import('../../chessboard/static/chessboard/game.js');
const games = JSON.parse(process.env.FAMOUS_GAMES ?? '[]');

function positions({moves}) {
  const {game: {root}} = readGame(splitGames(moves)[0]);
  const line = [root];
  while (line.at(-1).next.length) line.push(line.at(-1).next[0]);
  return line;
}

for (const game of games) {
  test(`${game.name}: every move is possible, and the end is right`, () => {
    const line = positions(game);
    const written = game.moves.replace(/\{[^}]*\}|\d+\.+/g, ' ').trim().split(/\s+/);
    const result = written.pop();
    assert.deepEqual(line.slice(1).map(({san}) => san), written);
    const {ending, turn} = look(line.at(-1).fen);
    if (written.at(-1).endsWith('#')) assert.deepEqual([ending, turn], ['checkmate', result === '1-0' ? 'b' : 'w']);
    else assert.deepEqual([ending, result], ['', '1-0']); // The loser gave up.
    assert.ok(line.filter(commentOf).length >= 2);
  });
}

test('the Game of the Century: a rook and two bishops for the queen', {skip: !games.length}, () => {
  const line = positions(games.find(({name}) => name === 'The Game of the Century'));
  const {fen} = line.find((node) => commentOf(node).includes('a rook and two bishops for his queen'));
  const more = (piece) => fen.split(' ')[0].split(piece).length - fen.split(' ')[0].split(piece.toUpperCase()).length;
  assert.deepEqual(['q', 'r', 'b', 'n'].map(more), [-1, 1, 2, 0]);
});
