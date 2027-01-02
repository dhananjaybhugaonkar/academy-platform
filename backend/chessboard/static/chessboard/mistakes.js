// Finds the mistakes in a game. A good move keeps the chance to win, and a mistake gives a part
// of it away. So we look at every position, and compare the chance before and after each move.

import {scoreText, whiteShare} from './engine.js';
import {look} from './game.js';

export const LOOK = {time: 250}; // How long the computer looks at each position, in milliseconds.
const MISTAKE = 12; // A chance goes from 0 to 100. One lost pawn costs about 14 in an equal game.
const BIG = 30;

/** The positions of the main line, beginning with the first one. */
export function mainLine(root) {
  const nodes = [root];
  while (nodes.at(-1).next.length) nodes.push(nodes.at(-1).next[0]);
  return nodes;
}

/**
 * What a position means: the best move, White's chance to win, and the score in words. "answer" is
 * the computer's {move, score}, where the score counts for the side that moves next.
 */
export function viewOf({fen}, answer) {
  const {turn, ending} = look(fen);
  if (ending === 'checkmate') return {best: null, white: turn === 'w' ? 0 : 100, text: 'Checkmate'};
  if (ending || !answer) return {best: null, white: 50, text: 'Draw'};
  const sign = turn === 'w' ? 1 : -1;
  const size = Math.abs(answer.score);
  // Checkmate in 3 moves comes as 19997.
  const score = size > 19000 ? {mate: sign * Math.sign(answer.score) * (20000 - size)} : {cp: sign * answer.score};
  return {best: answer.move, white: whiteShare(score), text: scoreText(score)};
}

/** Looks at each move of the game: {node, best, isBest, kind}, where kind is "", "mistake" or "big". */
export function judge(nodes, views) {
  return nodes.slice(1).map((node, place) => {
    const [before, after] = [views[place], views[place + 1]];
    const lost = (before.white - after.white) * (node.color === 'w' ? 1 : -1);
    const isBest = node.uci === before.best;
    const kind = isBest || lost < MISTAKE ? '' : lost < BIG ? 'mistake' : 'big';
    return {node, place: place + 1, best: before.best, isBest, kind};
  });
}

/** How one side played: {moves, best, mistakes, big}. */
export function tally(results, color) {
  const mine = results.filter(({node}) => node.color === color);
  const count = (test) => mine.filter(test).length;
  return {
    moves: mine.length,
    best: count(({isBest}) => isBest),
    mistakes: count(({kind}) => kind === 'mistake'),
    big: count(({kind}) => kind === 'big'),
  };
}

/** "2 mistakes and 1 big mistake" */
export function inNumbers({mistakes, big}) {
  const words = (number, name) => (number ? [`${number} ${name}${number === 1 ? '' : 's'}`] : []);
  return [...words(mistakes, 'mistake'), ...words(big, 'big mistake')].join(' and ') || 'no mistakes';
}
