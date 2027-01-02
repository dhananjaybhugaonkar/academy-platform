// The lessons of the "Learn the pieces" page. In the first kind, one white piece collects stars.
// In the second kind, one move of a real position must reach a goal.

import {Chess} from './vendor/chess.js';
import {reach} from './moves.js';

export const LESSONS = [
  {
    id: 'rook', piece: 'r', title: 'The rook',
    text: 'The rook moves straight: up, down, left and right, as far as it likes. It cannot jump.',
    steps: [
      {from: 'e2', stars: ['e7']},
      {from: 'a1', stars: ['a6', 'f6']},
      {from: 'd4', stars: ['d8', 'h8', 'h1']},
      {from: 'a1', stars: ['a8', 'd5', 'h5'], walls: {a3: 'wp', d1: 'wp', f5: 'wp'}},
    ],
  },
  {
    id: 'bishop', piece: 'b', title: 'The bishop',
    text: 'The bishop moves on diagonals, as far as it likes. It always stays on squares of one color.',
    steps: [
      {from: 'c1', stars: ['g5']},
      {from: 'f1', stars: ['c4', 'e6']},
      {from: 'f1', stars: ['a6', 'c8', 'h3']},
      {from: 'c1', stars: ['d6', 'f8', 'h4'], walls: {d2: 'wp', e7: 'wp'}},
    ],
  },
  {
    id: 'queen', piece: 'q', title: 'The queen',
    text: 'The queen moves like a rook and like a bishop: straight and on diagonals. She is the strongest piece.',
    steps: [
      {from: 'd1', stars: ['h5']},
      {from: 'd1', stars: ['d5', 'g8']},
      {from: 'a1', stars: ['a7', 'g7', 'd4']},
      {from: 'd1', stars: ['b6', 'f6', 'h1', 'e4'], walls: {d2: 'wp', c2: 'wp', e2: 'wp'}},
    ],
  },
  {
    id: 'king', piece: 'k', title: 'The king',
    text: 'The king moves one step in every direction. He is slow, but he is the most important piece.',
    steps: [
      {from: 'e1', stars: ['e2']},
      {from: 'e1', stars: ['f2', 'g3']},
      {from: 'd4', stars: ['c5', 'd6', 'e5']},
      {from: 'g1', stars: ['e3', 'd4'], walls: {f2: 'wp', g2: 'wp', h2: 'wp'}},
    ],
  },
  {
    id: 'knight', piece: 'n', title: 'The knight',
    text: 'The knight jumps in the shape of an L: two squares straight, then one to the side. It jumps over other pieces.',
    steps: [
      {from: 'g1', stars: ['f3']},
      {from: 'b1', stars: ['c3', 'd5']},
      {from: 'f3', stars: ['e5', 'g6', 'f8']},
      {from: 'b1', stars: ['c3', 'e4', 'f2'], walls: {a2: 'wp', b2: 'wp', c2: 'wp', d2: 'wp', a1: 'wr', c1: 'wb'}},
      {from: 'a1', stars: ['b2']},
    ],
  },
  {
    id: 'pawn', piece: 'p', title: 'The pawn',
    text: 'The pawn moves one step ahead. From its first square it may take two steps. It captures one step on a diagonal.',
    steps: [
      {from: 'e2', stars: ['e4']},
      {from: 'd2', stars: ['e3', 'd4']},
      {from: 'b2', stars: ['b4', 'c5', 'd6', 'd7']},
      {
        from: 'c6', stars: ['c7', 'h8', 'h1'],
        text: 'A pawn that reaches the last row becomes a queen. Then it moves like a queen.',
      },
    ],
  },
  {
    id: 'capture', title: 'Free pieces',
    text: 'Before each move, look: is there a piece that nobody protects?',
    steps: [
      {fen: '4k3/pp3ppp/8/3n4/8/8/PP3PPP/3RK3 w - - 0 1', goal: 'free', text: 'One black piece has no protection. Take it.'},
      {fen: 'r5k1/pp3ppp/8/2b5/8/4B3/PP3PPP/4R1K1 w - - 0 1', goal: 'free', text: 'Look at the diagonals.'},
      {fen: '6k1/5pp1/4p2p/1n1n4/8/3Q4/PP3PPP/6K1 w - - 0 1', goal: 'free', text: 'Your queen can take two knights. A pawn protects one of them. Take the other one.'},
    ],
  },
  {
    id: 'check', title: 'Check',
    text: 'Check means: I attack your king. The other side must do something about it at once.',
    steps: [
      {fen: '4k3/8/8/8/8/8/5K2/R7 w - - 0 1', goal: 'check', text: 'Give check with your rook.'},
      {fen: '6k1/5ppp/2N5/8/8/8/5PPP/6K1 w - - 0 1', goal: 'check', text: 'Give check with your knight.'},
      {fen: '4r1k1/5ppp/8/8/8/5N2/5PPP/4K3 w - - 0 1', goal: 'king', text: 'You are in check. First way out: step away with your king.'},
      {fen: '4r1k1/5ppp/8/8/8/5N2/3Q1PPP/4K3 w - - 0 1', goal: 'block', text: 'Second way out: put a piece in between.'},
      {fen: '4r1k1/5ppp/8/1B6/8/8/3P1PPP/3RKR2 w - - 0 1', goal: 'capture', text: 'Third way out: capture the piece that gives check.'},
    ],
  },
  {
    id: 'mate', title: 'Checkmate',
    text: 'Checkmate is a check without any way out. It ends the game, and you win.',
    steps: [
      {fen: '6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1', goal: 'mate', text: 'The black king is stuck behind his own pawns.'},
      {fen: '7k/8/5KQ1/8/8/8/8/8 w - - 0 1', goal: 'mate', text: 'The queen and the king work together.'},
      {fen: '4k3/7R/8/8/8/8/8/R3K3 w - - 0 1', goal: 'mate', text: 'Two rooks push the king to the edge.'},
      {fen: 'r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4', goal: 'mate', text: 'The queen and the bishop look at the same pawn.'},
      {fen: '6rk/6pp/8/6N1/8/8/8/6K1 w - - 0 1', goal: 'mate', text: 'A knight can do it alone when the king has no space.'},
    ],
  },
  {
    id: 'castling', title: 'Castling',
    text: 'The king goes two steps to the side, and the rook jumps over him. It is the only move with two pieces. Move the king, not the rook.',
    steps: [
      {fen: 'r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5', goal: 'short', text: 'Castle on the king\'s side: two steps to the right.'},
      {fen: 'r3kbnr/pppqpppp/2n5/3p1b2/3P1B2/2N5/PPPQPPPP/R3KBNR w KQkq - 6 5', goal: 'long', text: 'Castle on the queen\'s side: two steps to the left.'},
    ],
  },
  {
    id: 'special', title: 'Special pawn moves',
    text: 'Pawns can do two surprising things.',
    steps: [
      {fen: '8/P6k/8/8/8/8/8/K7 w - - 0 1', goal: 'promote', text: 'A pawn on the last row becomes another piece. Almost always a queen is best.'},
      {fen: 'rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3', goal: 'passing', text: 'The black f-pawn just took two steps and stands next to yours. Capture it as if it had taken one step: this is called "en passant".'},
    ],
  },
];

/** The moves of a piece that collects stars: {piece, at, left} says what is on the board. */
export function ways({walls = {}}, {piece, at, left}) {
  const me = {[at]: `w${piece}`};
  const stars = Object.fromEntries(left.map((name) => [name, 'b*']));
  const moves = reach({...walls, ...stars, ...me}, at);
  // A pawn captures a star on the diagonal, but it can also step on one that is straight ahead.
  return piece === 'p' ? [...new Set([...moves, ...reach({...walls, ...me}, at)])] : moves;
}

/** The position after one move. A pawn on the last row becomes another piece. */
export function collect({piece, left}, to, promotion = 'q') {
  return {piece: piece === 'p' && to[1] === '8' ? promotion : piece, at: to, left: left.filter((name) => name !== to)};
}

/** The smallest number of moves that collects all stars, or null when it is not possible. */
export function shortest(step, piece) {
  let states = [{piece, at: step.from, left: step.stars}];
  const seen = new Set();
  for (let count = 0; states.length; count += 1) {
    if (states.some(({left}) => !left.length)) return count;
    states = states.flatMap((state) => ways(step, state).map((to) => collect(state, to))).filter((state) => {
      const key = `${state.piece}${state.at}${state.left}`;
      return !seen.has(key) && seen.add(key);
    });
  }
  return null;
}

const GOALS = {
  check: (made, after) => after.isCheck(),
  mate: (made, after) => after.isCheckmate(),
  king: (made) => made.piece === 'k' && !made.captured,
  block: (made) => made.piece !== 'k' && !made.captured,
  capture: (made) => Boolean(made.captured),
  free: (made, after) => Boolean(made.captured) && !after.isAttacked(made.to, after.turn()),
  short: (made) => made.san.startsWith('O-O') && !made.san.startsWith('O-O-O'),
  long: (made) => made.san.startsWith('O-O-O'),
  promote: (made) => Boolean(made.promotion),
  passing: (made) => made.isEnPassant(),
};

/** True when this move reaches the goal of the step. */
export function reachesGoal({fen, goal}, move) {
  const chess = new Chess(fen);
  return GOALS[goal](chess.move(move), chess);
}
