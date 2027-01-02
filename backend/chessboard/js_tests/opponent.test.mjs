// Tests for the computer player and its levels, with a pretend engine.

import assert from 'node:assert/strict';
import test from 'node:test';

const said = [];
globalThis.Worker = class {
  postMessage(text) {
    said.push(text);
  }
};
const {
  BEST, LEVELS, Opponent, START_RATING, levelFor, newRating, orders, pickMove, readThought,
} = await import('../static/chessboard/opponent.js');

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
const WEAK = LEVELS[0];
const STRONG = LEVELS.find(({elo}) => elo);
const thought = (depth, place, score, move) => `info depth ${depth} seldepth 3 multipv ${place} score ${score} nodes 9 nps 9 time 9 pv ${move} e7e5`;

function make() {
  said.length = 0;
  const opponent = new Opponent({script: '/engine.js', program: '/engine.wasm', onProblem() {}});
  return {opponent, hear: (...lines) => lines.forEach((text) => opponent.worker.onmessage({data: text}))};
}

test('each level is stronger than the one before, and the engine accepts its numbers', () => {
  LEVELS.slice(1).forEach((level, place) => assert.ok(level.rating > LEVELS[place].rating, level.name));
  for (const {elo} of LEVELS) if (elo) assert.ok(elo >= 1320 && elo <= 3190, elo);
  assert.deepEqual([BEST.elo, BEST.loose], [undefined, undefined]);
  const weak = LEVELS.filter(({loose}) => loose);
  weak.slice(1).forEach(({loose, blind}, place) => assert.ok(loose <= weak[place].loose && blind <= weak[place].blind));
});

test('a low level sometimes takes a worse move, and a careful one almost never', () => {
  const list = [{move: 'best', score: 50}, {move: 'good', score: 20}, {move: 'bad', score: -900}];
  const share = (level, name) => {
    let number = 0;
    for (let count = 0; count < 1000; count += 1) if (pickMove(list, level, () => ((count * 0.618034) % 1)) === name) number += 1;
    return number / 1000;
  };
  assert.ok(share({loose: 10, blind: 0}, 'best') > 0.9);
  assert.equal(share({loose: 10, blind: 0}, 'bad'), 0);
  assert.ok(share({loose: 300, blind: 0}, 'good') > 0.35);
  assert.equal(pickMove(list, {loose: 1, blind: 1}, () => 0.99), 'bad'); // It did not look at all.
  assert.equal(pickMove([{move: 'only', score: -19999}], WEAK, () => 0.999), 'only');
});

test('what the engine hears', () => {
  assert.deepEqual(orders({fen: START, moves: ['e2e4'], level: WEAK}), [
    'setoption name MultiPV value 60', 'setoption name UCI_LimitStrength value false',
    `position fen ${START} moves e2e4`, 'go depth 1',
  ]);
  assert.deepEqual(orders({fen: START, level: STRONG}), [
    'setoption name MultiPV value 1', 'setoption name UCI_LimitStrength value true',
    `setoption name UCI_Elo value ${STRONG.elo}`, `position fen ${START}`, `go movetime ${STRONG.time}`,
  ]);
  assert.ok(orders({fen: START, level: BEST}).includes('setoption name UCI_LimitStrength value false'));
});

test('thoughts of the engine become numbers', () => {
  assert.deepEqual(readThought(thought(5, 2, 'cp -31', 'g1f3')), {depth: 5, place: 2, move: 'g1f3', score: -31});
  assert.equal(readThought(thought(5, 1, 'mate 3', 'g1f3')).score, 19997);
  assert.equal(readThought(thought(5, 1, 'mate -2', 'g1f3')).score, -19998);
  for (const text of ['readyok', 'info string hello', thought(5, 1, 'cp 3 lowerbound', 'g1f3')]) {
    assert.equal(readThought(text), null);
  }
});

test('the answer has the move and its score', async () => {
  const {opponent, hear} = make();
  const answer = opponent.ask({fen: START, level: STRONG});
  hear(thought(1, 1, 'cp 10', 'd2d4'), thought(2, 1, 'cp 25', 'e2e4'), 'bestmove e2e4 ponder e7e5');
  assert.deepEqual(await answer, {move: 'e2e4', score: 25});
  const none = opponent.ask({fen: START, level: STRONG});
  hear('bestmove (none)');
  assert.equal(await none, null);
});

test('a low level chooses only from the last look', async () => {
  const {opponent, hear} = make();
  const answer = opponent.ask({fen: START, level: {...WEAK, loose: 1, blind: 0}});
  hear(thought(1, 1, 'cp 900', 'a2a3'), thought(2, 1, 'cp 30', 'e2e4'), thought(2, 2, 'cp -500', 'g2g4'), 'bestmove a2a3');
  assert.equal((await answer).move, 'e2e4');
});

test('a new question drops the old one', async () => {
  const {opponent, hear} = make();
  let old = 'nothing';
  opponent.ask({fen: START, level: STRONG}).then((answer) => { old = answer; });
  const second = opponent.ask({fen: START, moves: ['e2e4'], level: STRONG});
  assert.equal(said.at(-1), 'stop');
  hear(thought(1, 1, 'cp 10', 'd2d4'), 'bestmove d2d4');
  assert.ok(said.includes(`position fen ${START} moves e2e4`));
  hear(thought(1, 1, 'cp -5', 'e7e5'), 'bestmove e7e5');
  assert.deepEqual(await second, {move: 'e7e5', score: -5});
  assert.equal(old, 'nothing');
  const before = said.length;
  opponent.forget();
  assert.equal(said.length, before); // Nothing to stop.
});

test('the rating moves towards the real strength', () => {
  const level = {rating: 600};
  assert.ok(newRating(600, 0, level, 1) > 600 && newRating(600, 0, level, 0) < 600);
  assert.equal(newRating(600, 0, level, 0.5), 600);
  const gain = (rating, games) => newRating(600, games, {rating}, 1) - 600;
  assert.ok(gain(1000, 0) > gain(600, 0) && gain(600, 0) > gain(600, 5) && gain(600, 5) > gain(600, 15));
  assert.equal(newRating(100, 0, level, 0), 100);
  assert.equal(newRating(3200, 0, BEST, 1), 3200);
  assert.deepEqual([START_RATING, 100, 3200, 1290].map((rating) => levelFor(rating).rating), [600, 250, 3000, 1200]);
});
