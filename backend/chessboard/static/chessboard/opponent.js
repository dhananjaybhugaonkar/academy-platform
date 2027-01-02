// A computer player with many levels, made with Stockfish in the visitor's own browser.
//
// Stockfish can play weaker than it is, but its lowest level is still about 1320, which is too
// strong for children who start. So below that we let it look only a little ahead, ask for a list
// of moves with a score for each, and then choose one ourselves. A low level often takes a worse
// move from the list ("loose"), and sometimes it does not look at all ("blind").
//
// The ratings are estimates. We let the levels play hundreds of games against each other and
// against Stockfish's own level of 1320, and chose the numbers below to fit the results.

export const LEVELS = [
  {rating: 250, name: 'Just learned the rules', depth: 1, loose: 300, blind: 0.35},
  {rating: 400, name: 'First games', depth: 1, loose: 230, blind: 0.21},
  {rating: 600, name: 'Sees some threats', depth: 1, loose: 160, blind: 0.13},
  {rating: 800, name: 'Beginner', depth: 1, loose: 120, blind: 0.1},
  {rating: 1000, name: 'Strong beginner', depth: 1, loose: 110, blind: 0.03},
  {rating: 1200, name: 'Plays regularly', depth: 1, loose: 70, blind: 0},
  {rating: 1400, name: 'Club player', elo: 1400, time: 400},
  {rating: 1600, name: 'Good club player', elo: 1600, time: 400},
  {rating: 1800, name: 'Strong club player', elo: 1800, time: 500},
  {rating: 2000, name: 'Expert', elo: 2000, time: 600},
  {rating: 2200, name: 'Master', elo: 2200, time: 700},
  {rating: 2500, name: 'Grandmaster', elo: 2500, time: 900},
  {rating: 3000, name: 'Full power', time: 1500},
];
export const BEST = LEVELS.at(-1);
const ALL_MOVES = 60; // More than almost every position has.

/** Chooses a move from a list such as [{move: 'e2e4', score: 30}], with the best one first. */
export function pickMove(list, {loose, blind}, random = Math.random) {
  if (random() < blind) return list[Math.floor(random() * list.length)].move;
  // The further a move is behind the best one, the smaller its chance.
  const best = list[0].score;
  const chances = list.map(({score}) => Math.exp((Math.max(score, best - 3000) - best) / loose));
  let left = random() * chances.reduce((sum, chance) => sum + chance, 0);
  for (const [place, chance] of chances.entries()) {
    left -= chance;
    if (left <= 0) return list[place].move;
  }
  return list[0].move;
}

/** What we say to the engine before and with each question. */
export function orders({fen, moves = [], level}) {
  const weak = level.loose !== undefined;
  return [
    `setoption name MultiPV value ${weak ? ALL_MOVES : 1}`,
    `setoption name UCI_LimitStrength value ${Boolean(level.elo)}`,
    ...(level.elo ? [`setoption name UCI_Elo value ${level.elo}`] : []),
    `position fen ${fen}${moves.length ? ` moves ${moves.join(' ')}` : ''}`,
    level.depth ? `go depth ${level.depth}` : `go movetime ${level.time}`,
  ];
}

/** Reads one line of the engine's thoughts: {depth, place, move, score}, or null. */
export function readThought(text) {
  const found = text.match(/^info depth (\d+) .*?multipv (\d+) score (cp|mate) (-?\d+) (?!.*bound).* pv (\S+)/);
  if (!found) return null;
  const [, depth, place, kind, amount, move] = found;
  const number = Number(amount);
  // Checkmate counts more than any other score, and a quick checkmate the most.
  const score = kind === 'cp' ? number : number > 0 ? 20000 - number : -20000 - number;
  return {depth: Number(depth), place: Number(place), move, score};
}

export class Opponent {
  constructor({script, program, onProblem}) {
    this.job = null; // The question it is thinking about.
    this.next = null;
    this.worker = new Worker(`${script}#${encodeURIComponent(program)}`);
    this.worker.onmessage = ({data}) => this.hear(String(data));
    this.worker.onerror = () => onProblem();
    this.worker.postMessage('uci');
  }

  /**
   * Asks for a move, and gets {move: 'e2e4', score: 30}. The score counts for the side that moves.
   * A new question or forget() drops the one before it.
   */
  ask(question) {
    return new Promise((answer) => {
      const job = {question, answer, lines: new Map(), depth: 0};
      if (this.job) {
        this.forget();
        this.next = job;
      } else {
        this.begin(job);
      }
    });
  }

  /** The answer that is still coming is not wanted any more. */
  forget() {
    this.next = null;
    if (this.job && !this.job.dropped) {
      this.job.dropped = true;
      this.worker.postMessage('stop');
    }
  }

  begin(job) {
    this.job = job;
    for (const text of orders(job.question)) this.worker.postMessage(text);
  }

  hear(text) {
    const {job} = this;
    if (!job) return;
    const thought = readThought(text);
    if (thought) {
      if (thought.depth > job.depth) {
        job.depth = thought.depth;
        job.lines.clear();
      }
      job.lines.set(thought.place, thought);
    } else if (text.startsWith('bestmove')) {
      const [, best] = text.split(' ');
      const {level} = job.question;
      const list = [...job.lines.values()].sort((one, other) => one.place - other.place);
      const weak = level.loose !== undefined && list.length > 0;
      const move = weak ? pickMove(list, level) : best;
      const {next} = this;
      this.job = this.next = null;
      if (!job.dropped) job.answer(best === '(none)' ? null : {move, score: list[0]?.score ?? 0});
      if (next) this.begin(next);
    }
  }
}

// ---------------------------------------------------------------- Finding the right level

export const START_RATING = 600;

/** The visitor's new rating after a game. result is 1 for a win, 0.5 for a draw and 0 for a loss. */
export function newRating(rating, games, level, result) {
  const expected = 1 / (1 + 10 ** ((level.rating - rating) / 400));
  const step = games < 5 ? 160 : games < 15 ? 80 : 40; // The first games tell us the most.
  return Math.min(Math.max(Math.round(rating + step * (result - expected)), 100), 3200);
}

/** The level that is closest to this rating. */
export function levelFor(rating) {
  const far = (level) => Math.abs(level.rating - rating);
  return LEVELS.reduce((best, level) => (far(level) < far(best) ? level : best));
}
