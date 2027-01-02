// Talks to Stockfish, a free chess engine. It runs inside the visitor's own browser, so it
// costs our server nothing, and no game is ever sent anywhere.
// Engines speak a simple text language called UCI: we write "go", it answers "bestmove e2e4".

export const LINES = 3; // How many of the best moves to show.
const LIMIT = 'go depth 22 movetime 12000'; // Then it rests, which saves the battery.

export class Engine {
  /** onThought gets {fen, depth, lines} each time the engine has looked one step deeper. */
  constructor({script, program, onThought, onProblem}) {
    this.onThought = onThought;
    this.thinking = null; // The position it is thinking about.
    this.waiting = null; // The position that comes next.
    this.worker = new Worker(`${script}#${encodeURIComponent(program)}`);
    this.worker.onmessage = ({data}) => this.hear(String(data));
    this.worker.onerror = () => onProblem();
    this.say('uci');
    this.say(`setoption name MultiPV value ${LINES}`);
  }

  say(text) {
    this.worker.postMessage(text);
  }

  /** Starts to think about a position. This replaces the position before it. */
  think(fen) {
    if (this.thinking) {
      if (!this.waiting) this.say('stop');
      this.waiting = {fen};
    } else {
      this.start(fen);
    }
  }

  rest() {
    if (this.thinking && !this.waiting) this.say('stop');
    if (this.thinking) this.waiting = {fen: null};
  }

  start(fen) {
    this.thinking = fen;
    this.lines = [];
    this.most = 0;
    this.say(`position fen ${fen}`);
    this.say(LIMIT);
  }

  hear(text) {
    if (text.startsWith('bestmove')) {
      const next = this.waiting?.fen;
      this.thinking = null;
      this.waiting = null;
      if (next) this.start(next);
    } else if (this.thinking && !this.waiting && text.startsWith('info ')) {
      this.hearThought(text);
    }
  }

  hearThought(text) {
    const found = text.match(/ depth (\d+) .*?multipv (\d+) score (cp|mate) (-?\d+) (?!.*bound).* pv (.+)$/);
    if (!found) return;
    const [, depth, line, kind, amount, moves] = found;
    // The engine counts for the side that moves next. People count for white.
    const sign = this.thinking.split(' ')[1] === 'w' ? 1 : -1;
    if (line === '1') this.lines = [];
    this.lines.push({[kind]: sign * Number(amount), moves: moves.split(' ')});
    // Wait for the last line of each round, so the list does not jump up and down.
    this.most = Math.max(this.most, this.lines.length);
    if (this.lines.length < this.most) return;
    this.onThought({fen: this.thinking, depth: Number(depth), lines: this.lines});
  }
}

/** "+0.6" is good for white and "-0.6" is good for black. "#3" is checkmate in 3 moves. */
export function scoreText({cp, mate}) {
  if (mate !== undefined) return `#${mate}`;
  return `${cp > 0 ? '+' : ''}${(cp / 100).toFixed(1)}`.replace(/^[+-]?0\.0$/, '0.0');
}

/** The same in words. */
export function scoreWords({cp, mate}) {
  const side = (mate ?? cp) > 0 ? 'White' : 'Black';
  if (mate !== undefined) return `${side} can give checkmate in ${Math.abs(mate)}`;
  const size = Math.abs(cp);
  if (size < 50) return 'The position is about equal';
  return `${side} is ${size < 150 ? 'a little better' : size < 400 ? 'better' : 'winning'}`;
}

/** White's part of the bar next to the board, from 0 to 100. */
export function whiteShare({cp, mate}) {
  if (mate !== undefined) return mate > 0 ? 100 : 0;
  return 100 / (1 + 10 ** (-cp / 400));
}
