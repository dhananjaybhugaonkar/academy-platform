// Tests for the engine connection, with a pretend engine.

import assert from 'node:assert/strict';
import test from 'node:test';

const said = [];
globalThis.Worker = class {
  postMessage(text) {
    said.push(text);
  }
};
const {Engine, scoreText, scoreWords, whiteShare} = await import('../static/chessboard/engine.js');

const WHITE = '4k3/8/8/8/8/8/4P3/4K3 w - - 0 1';
const BLACK = '4k3/8/8/8/4P3/8/8/4K3 b - - 0 1';
const info = (line, score, depth = 9) =>
  `info depth ${depth} seldepth 12 multipv ${line} score ${score} nodes 9 nps 9 time 9 pv e2e4 e8e7`;

function make() {
  said.length = 0;
  const thoughts = [];
  const engine = new Engine({
    script: '/engine.js', program: '/engine.wasm', onThought: (thought) => thoughts.push(thought), onProblem() {},
  });
  return {engine, thoughts, hear: (text) => engine.worker.onmessage({data: text})};
}

test('thoughts are counted from the side of white', () => {
  const {engine, thoughts, hear} = make();
  engine.think(WHITE);
  assert.deepEqual(said.slice(-2)[0], `position fen ${WHITE}`);
  hear(info(1, 'cp 35'));
  assert.deepEqual(thoughts[0].lines, [{cp: 35, moves: ['e2e4', 'e8e7']}]);
  hear('bestmove e2e4');
  engine.think(BLACK);
  hear(info(1, 'cp 35'));
  hear(info(2, 'mate -2'));
  assert.deepEqual(thoughts.at(-1).lines.map(({cp, mate}) => cp ?? mate), [-35, 2]);
});

test('thoughts about an old position are ignored, and only the newest position is next', () => {
  const {engine, thoughts, hear} = make();
  engine.think(WHITE);
  engine.think(BLACK);
  engine.think(START);
  hear(info(1, 'cp 35'));
  assert.equal(thoughts.length, 0);
  assert.equal(said.filter((text) => text === 'stop').length, 1);
  hear('bestmove e2e4');
  assert.equal(said.at(-2), `position fen ${START}`);
  hear(info(1, 'cp 20'));
  assert.equal(thoughts[0].fen, START);
});
const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

test('a new round is shown only when all its lines are there', () => {
  const {engine, thoughts, hear} = make();
  engine.think(WHITE);
  for (const line of [1, 2, 3]) hear(info(line, `cp ${line}`, 1));
  const before = thoughts.length;
  hear(info(1, 'cp 9', 2));
  hear(info(2, 'cp 8', 2));
  assert.equal(thoughts.length, before);
  hear(info(3, 'cp 7', 2));
  assert.deepEqual(thoughts.at(-1).lines.map(({cp}) => cp), [9, 8, 7]);
  assert.equal(thoughts.at(-1).depth, 2);
});

test('the engine rests when the switch is turned off', () => {
  const {engine, thoughts, hear} = make();
  engine.rest();
  assert.ok(!said.includes('stop'));
  engine.think(WHITE);
  engine.rest();
  assert.equal(said.at(-1), 'stop');
  const before = said.length;
  hear('bestmove e2e4');
  hear(info(1, 'cp 35'));
  assert.deepEqual([said.length, thoughts.length], [before, 0]);
  engine.think(WHITE);
  assert.equal(said.at(-2), `position fen ${WHITE}`);
});

test('unfinished or strange lines are ignored', () => {
  const {engine, thoughts, hear} = make();
  engine.think(WHITE);
  for (const text of [
    'info string hello', 'info depth 0 score mate 0', 'readyok',
    info(1, 'cp 35 lowerbound'), info(1, 'cp 35 upperbound'),
  ]) hear(text);
  assert.equal(thoughts.length, 0);
});

test('scores in numbers, words and as a bar', () => {
  assert.deepEqual([{cp: 64}, {cp: -120}, {cp: 2}, {cp: -4}, {mate: 3}, {mate: -2}].map(scoreText), ['+0.6', '-1.2', '0.0', '0.0', '#3', '#-2']);
  assert.equal(scoreWords({cp: 20}), 'The position is about equal');
  assert.equal(scoreWords({cp: -100}), 'Black is a little better');
  assert.equal(scoreWords({cp: 900}), 'White is winning');
  assert.equal(scoreWords({mate: -2}), 'Black can give checkmate in 2');
  assert.deepEqual([{cp: 0}, {mate: 1}, {mate: -1}].map(whiteShare), [50, 100, 0]);
  assert.ok(whiteShare({cp: 400}) > 90 && whiteShare({cp: -400}) < 10);
});
