// Plays one puzzle on a board. The other side moves first, and then the visitor must find the
// best moves. The Tactics page and the puzzle of the day both use it.

import {Board} from './board.js';
import {addMove, look, newGame, toMove} from './game.js';

const LEVELS = [900, 1200, 1500, 1800, Infinity]; // Level 1 has puzzles rated below 900.

export function levelOf(rating) {
  return LEVELS.findIndex((end) => rating < end) + 1;
}

/** Reads puzzles.json. */
export async function loadPuzzles(address) {
  const answer = await fetch(address);
  if (!answer.ok) throw new Error(answer.status);
  return (await answer.json()).map(([id, fen, moves, rating, kinds]) => ({
    id, fen, moves: moves.split(' '), rating, kinds,
  }));
}

/** The same puzzle for everybody on one day, and another one on the next day. */
export function puzzleOfTheDay(puzzles, date) {
  const easy = puzzles.filter(({rating}) => levelOf(rating) < 3);
  const day = Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000;
  return easy[(day * 7919) % easy.length]; // The big step keeps neighbours in the list apart.
}

export class Solver {
  /**
   * hear(news, move) tells the page what happened: "start", "turn" (find a move), "wrong",
   * "ready" (try again), "answer" (the answer is being shown) or "done".
   */
  constructor(box, hear) {
    this.board = new Board(box, (move) => this.answer(move));
    this.hear = hear;
    this.puzzle = null;
    this.board.show({fen: '8/8/8/8/8/8/8/8'});
  }

  start({id, fen, moves, rating, kinds}) {
    // The other side makes the first move, so the visitor has the color that waits.
    const side = fen.split(' ')[1] === 'w' ? 'b' : 'w';
    this.puzzle = {
      id, moves, rating, kinds, side, node: newGame(fen).root, step: 0, clean: true, done: false,
    };
    this.show(false);
    this.hear('start');
    this.soon(600, () => this.otherSide());
  }

  stop() {
    this.puzzle = null;
    this.board.show({fen: '8/8/8/8/8/8/8/8'});
  }

  /** Does something a moment later, but only if the same puzzle is still on the board. */
  soon(wait, act) {
    const current = this.puzzle;
    setTimeout(() => {
      if (this.puzzle === current) act();
    }, wait);
  }

  show(yourTurn) {
    const {node, side} = this.puzzle;
    const {legal, check} = look(node.fen);
    this.board.show({
      fen: node.fen, legal: yourTurn ? legal : {}, last: node.san ? [node.from, node.to] : [], check, side,
    });
    this.yourTurn = yourTurn;
  }

  otherSide() {
    const {puzzle} = this;
    puzzle.node = addMove(puzzle.node, toMove(puzzle.moves[puzzle.step]));
    puzzle.step += 1;
    puzzle.start ??= puzzle.node;
    this.show(true);
    this.hear('turn');
  }

  answer(move) {
    const {puzzle} = this;
    const before = puzzle.node;
    const node = addMove(before, move);
    const mate = look(node.fen).ending === 'checkmate';
    puzzle.node = node;
    this.show(false);
    // Any move that gives checkmate is right, even if the puzzle had another one in mind.
    if (mate || node.uci === puzzle.moves[puzzle.step]) {
      puzzle.step += 1;
      if (mate || puzzle.step >= puzzle.moves.length) this.finish();
      else this.soon(450, () => this.otherSide());
      return;
    }
    puzzle.clean = false;
    this.hear('wrong', node.san);
    this.soon(700, () => {
      puzzle.node = before;
      this.show(true);
      this.hear('ready');
    });
  }

  hint() {
    if (!this.yourTurn) return;
    this.puzzle.clean = false;
    this.board.showHint(this.puzzle.moves[this.puzzle.step].slice(0, 2));
  }

  showAnswer() {
    const {puzzle} = this;
    if (!this.yourTurn) return;
    puzzle.clean = false;
    puzzle.done = true;
    this.hear('answer');
    const playOn = () => {
      puzzle.node = addMove(puzzle.node, toMove(puzzle.moves[puzzle.step]));
      puzzle.step += 1;
      this.show(false);
      if (puzzle.step < puzzle.moves.length) this.soon(900, playOn);
      else this.finish();
    };
    playOn();
  }

  finish() {
    this.puzzle.done = true;
    this.hear('done');
  }

  /** The address of the analysis board with this puzzle and its answer. */
  lookAt(page) {
    const {start, moves, side} = this.puzzle;
    return `${page}?${new URLSearchParams({fen: start.fen, moves: moves.slice(1).join(','), side})}`;
  }
}
