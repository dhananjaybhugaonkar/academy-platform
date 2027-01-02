// Tests for reading and writing chess games. Django runs them too, when Node is installed.

import assert from 'node:assert/strict';
import test from 'node:test';

import {
  START, addMove, commentOf, inWords, isMainLine, look, makeMainLine, newGame, opinionsOf,
  readFen, readGame, removeMove, splitGames, writePgn,
} from '../static/chessboard/game.js';

const open = (text) => readGame(splitGames(text)[0]);
const again = (text) => writePgn(open(text).game);

/** The main line as text. */
function main(game) {
  const moves = [];
  for (let [node] = game.root.next; node; [node] = node.next) moves.push(node.san);
  return moves.join(' ');
}

test('moves are added once, and moves that are not allowed are refused', () => {
  const {root} = newGame();
  const first = addMove(root, {from: 'e2', to: 'e4'});
  assert.equal(addMove(root, 'e4'), first);
  assert.equal(addMove(root, {from: 'e2', to: 'e5'}), null);
  assert.equal(addMove(root, 'nonsense'), null);
  assert.deepEqual([root.next.length, first.san, first.uci, first.number, first.color], [1, 'e4', 'e2e4', 1, 'w']);
  const reply = addMove(first, 'e5');
  assert.deepEqual([reply.number, reply.color, reply.parent], [1, 'b', first]);
});

test('side lines can become the main line or be removed', () => {
  const game = newGame();
  const e4 = addMove(game.root, 'e4');
  const d4 = addMove(game.root, 'd4');
  const d5 = addMove(d4, 'd5');
  assert.deepEqual([isMainLine(e4), isMainLine(d5)], [true, false]);
  makeMainLine(d5);
  assert.equal(writePgn(game), '1. d4 (1. e4) 1... d5 *');
  removeMove(d4);
  assert.equal(writePgn(game), '1. e4 *');
});

test('the board hears about turns, checks and endings', () => {
  const start = look(START);
  assert.deepEqual([start.turn, start.ending, start.check, start.legal.e2], ['w', '', null, ['e3', 'e4']]);
  assert.equal(look('rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3').ending, 'checkmate');
  assert.equal(look('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1').ending, 'stalemate');
  assert.equal(look('7k/8/6K1/8/8/8/8/8 b - - 0 1').ending, 'too few pieces');
  assert.equal(look('4k3/8/8/8/8/8/4q3/4K3 w - - 0 1').check, 'e1');
  assert.deepEqual(look('8/P6k/8/8/8/8/8/K7 w - - 0 1').legal.a7, ['a8']);
});

test('engine moves become words, and stop at a strange move', () => {
  assert.equal(inWords(START, ['e2e4', 'e7e5', 'g1f3']), '1. e4 e5 2. Nf3');
  assert.equal(inWords(addMove(newGame().root, 'e4').fen, ['e7e5', 'g1f3']), '1… e5 2. Nf3');
  assert.equal(inWords('8/P6k/8/8/8/8/8/K7 w - - 0 1', ['a7a8q', 'zz']), '1. a8=Q');
});

test('positions are tidied up', () => {
  assert.equal(readFen(`  ${START}\n`), START);
  assert.equal(readFen('4k3/8/8/8/8/8/8/4K3'), '4k3/8/8/8/8/8/8/4K3 w - - 0 1');
  // Castling without a rook at home, and "in passing" without a pawn.
  assert.equal(readFen('4k3/8/8/8/8/8/8/R3K3 w KQkq e6 0 1'), '4k3/8/8/8/8/8/8/R3K3 w Q - 0 1');
  const passing = 'rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3';
  assert.equal(readFen(passing), passing);
});

test('impossible positions are refused before they reach the engine', () => {
  for (const [fen, words] of [
    ['', /not a chess position/],
    ['hello', /not a chess position/],
    ['8/8/8/8/8/8/8/8 w - - 0 1', /not a chess position/],
    ['4k3/8/8/8/8/8/8/4K2P w - - 0 1', /not a chess position/],
    ['4k3/8/8/8/8/8/4Q3/4K3 w - - 0 1', /king could be captured/],
    ['4k3/8/8/8/8/PPPPPPPP/P7/4K3 w - - 0 1', /too many pieces/],
    ['qqqqkqqq/qqqqqqqq/q7/8/8/8/8/K7 w - - 0 1', /too many pieces|king could be captured/],
  ]) {
    assert.throws(() => readFen(fen), words, fen);
  }
});

test('a game with names, comments, opinions and side lines survives a round trip', () => {
  const pgn = `[Event "Club night"]
[White "Anna \\"Ace\\" Example"]
[Black "Ben Example"]
[Result "1-0"]

{Before the game} 1. e4 $1 {Best by test} 1... e5 (1... c5 2. Nf3 (2. c3 d5) 2... d6 {Solid}) 2. Nf3 Nc6 $6 3. Bb5 1-0`;
  const {game, problem} = open(pgn);
  assert.equal(problem, '');
  assert.equal(main(game), 'e4 e5 Nf3 Nc6 Bb5');
  assert.equal(game.tags.White, 'Anna "Ace" Example');
  assert.equal(opinionsOf(game.root.next[0]), '!');
  assert.equal(writePgn(game), pgn);
  assert.equal(again(writePgn(game)), pgn);
});

test('different ways of writing a game are understood', () => {
  assert.equal(main(open('1.e4 e5 2.Nf3 Nc6').game), 'e4 e5 Nf3 Nc6');
  assert.equal(main(open('1 e4 e5 2 Nf3').game), 'e4 e5 Nf3');
  assert.equal(main(open('e4 e5 Nf3').game), 'e4 e5 Nf3');
  assert.equal(main(open('1. e4! e5?! 2. Nf3 ; a comment\n Nc6 3. Bc4 Nf6 4. 0-0').game), 'e4 e5 Nf3 Nc6 Bc4 Nf6 O-O');
  assert.equal(main(open('1. e4 d5 2. e5 f5 3. exf6 e.p. Nxf6').game), 'e4 d5 e5 f5 exf6 Nxf6');
  assert.equal(main(open('1. e2-e4 e7e5 2. Ng1f3 *').game), 'e4 e5 Nf3');
  assert.equal(main(open('% a line to skip\n1. e4 += e5 = 2. Nf3').game), 'e4 e5 Nf3');
  assert.equal(opinionsOf(open('1. e4?! e5').game.root.next[0]), '?!');
});

test('codes from other websites are kept but not shown', () => {
  const {game} = open('1. e4 {[%clk 0:03:00] [%eval 0.2] Good} e5');
  assert.equal(commentOf(game.root.next[0]), 'Good');
  assert.match(writePgn(game), /%clk 0:03:00/);
});

test('a game can start from another position', () => {
  const fen = '4k3/8/8/8/8/8/4P3/4K3 w - - 0 1';
  const {game} = open(`[SetUp "1"]\n[FEN "${fen}"]\n\n1. e4 Ke7 *`);
  assert.equal(game.root.fen, fen);
  assert.equal(writePgn(game), `[SetUp "1"]\n[FEN "${fen}"]\n\n1. e4 Ke7 *`);
  assert.equal(splitGames(`[FEN "${fen}"]`).length, 1);
  assert.throws(() => open('[FEN "bad"]\n1. e4'), /not a chess position/);
});

test('a move that is not possible stops the main line but only skips a side line', () => {
  const stopped = open('1. e4 e5 2. Ke3 Nc6');
  assert.equal(main(stopped.game), 'e4 e5');
  assert.match(stopped.problem, /after 1… e5, because "Ke3"/);
  assert.match(open('1. e5').problem, /at the first move/);
  const skipped = open('1. e4 e5 (1... -- 2. d4 (2. c4) 2... d5) 2. Nf3 (2. Ke3 (2. d4) Nc6) Nc6');
  assert.equal(skipped.problem, '');
  assert.equal(writePgn(skipped.game), '1. e4 e5 2. Nf3 Nc6 *');
});

test('files with many games are split', () => {
  const games = splitGames(`[White "A"]\n[Black "B"]\n\n1. e4 {[White "trick"]} e5 1-0\n
[White "?"]\n[Event "Study: Chapter 2"]\n\n1. d4 (1. c4 *) d5 *\n\n1. Nf3`);
  assert.deepEqual(games.map((game) => game.title), ['A – B, 1-0', 'Study: Chapter 2', 'Game']);
  assert.deepEqual(games.map((game) => main(readGame(game).game)), ['e4 e5', 'd4 d5', 'Nf3']);
});

test('text that is not a game gives no games and never crashes', () => {
  for (const text of ['', 'hello', '{', '[', ')', '(((', '[White "A"]', '1-0', '<script>alert(1)</script>', '$$$ }']) {
    assert.deepEqual(splitGames(text), [], text);
  }
  for (const text of ['1. e4 )', '( 1. e4', '1. e4 ( 1. d4', '1. e4 {never closed', '1. e4 ]["']) {
    assert.equal(main(open(text).game), 'e4', text);
  }
});

test('comments cannot break the PGN that we write', () => {
  const {game} = open('1. e4 ;smile }:-) done\n e5');
  assert.equal(main(open(writePgn(game)).game), 'e4 e5');
});

test('a big file is read quickly', () => {
  const moves = [];
  const shuffle = ['Nf3', 'Nf6', 'Ng1', 'Ng8'];
  for (let ply = 0; ply < 400; ply += 1) moves.push(shuffle[ply % 4]);
  const one = `[White "A"]\n\n${moves.join(' ')} *\n\n`;
  const start = performance.now();
  const games = splitGames(one.repeat(300));
  const split = performance.now() - start;
  assert.equal(games.length, 300);
  const {game} = readGame(games[299]);
  const total = performance.now() - start;
  assert.equal(main(game).split(' ').length, 400);
  assert.ok(total < 5000, `took ${Math.round(split)} + ${Math.round(total - split)} ms`);
});
