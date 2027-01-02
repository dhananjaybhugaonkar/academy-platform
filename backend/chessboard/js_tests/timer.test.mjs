// Tests for the chess clock.

import assert from 'node:assert/strict';
import test from 'node:test';

import {Timer, timeText} from '../static/chessboard/timer.js';

test('the player who pressed rests, and gets the extra seconds', () => {
  const clock = new Timer(3, 2);
  assert.deepEqual([clock.leftOf(0, 0), clock.leftOf(1, 99999)], [180000, 180000]); // It did not start yet.
  assert.ok(clock.press(1, 1000)); // The black player starts the time of the white one.
  assert.deepEqual([clock.leftOf(0, 11000), clock.leftOf(1, 11000)], [170000, 180000]);
  assert.ok(!clock.press(1, 11000)); // Not your turn.
  assert.ok(clock.press(0, 11000));
  assert.deepEqual([clock.leftOf(0, 12000), clock.leftOf(1, 12000)], [172000, 179000]);
  assert.deepEqual(clock.moves, [1, 0]);
});

test('a break stops the time', () => {
  const clock = new Timer(1, 0);
  clock.pause(0); // Nothing runs yet, so nothing happens.
  assert.equal(clock.paused, false);
  clock.press(1, 0);
  clock.pause(10000);
  clock.pause(20000);
  assert.equal(clock.leftOf(0, 500000), 50000);
  assert.ok(!clock.press(0, 500000));
  clock.goOn(500000);
  assert.equal(clock.leftOf(0, 501000), 49000);
});

test('without time the game is over', () => {
  const clock = new Timer(1, 5);
  clock.press(1, 0);
  assert.deepEqual([clock.lost(59999), clock.lost(60000), clock.leftOf(0, 90000)], [null, 0, 0]);
  assert.ok(!clock.press(0, 60000)); // Too late, also for the extra seconds.
});

test('times as words', () => {
  const texts = [3909000, 600000, 599001, 59000, 10000, 9999, 50, 0].map(timeText);
  assert.deepEqual(texts, ['1:05:09', '10:00', '10:00', '0:59', '0:10', '9.9', '0.0', '0.0']);
});
