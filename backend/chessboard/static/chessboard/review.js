// "Find the mistakes" on the analysis page: the computer looks at every position of the game. Then
// you see a graph of the game, and walk from one mistake to the next.

import {inWords, look, toMove} from './game.js';
import {LOOK, inNumbers, judge, mainLine, tally, viewOf} from './mistakes.js';

const MARKS = {mistake: 2, big: 4}; // The numbers of "?" and "??" in the PGN format.
const get = (id) => document.getElementById(id);

export class Review {
  /**
   * ask(question) gives the computer's answer, and forget() drops it. show(node, arrows) puts a
   * position on the board. changed() hears that the marks or "busy" are different now.
   */
  constructor({ask, forget, show, changed}) {
    Object.assign(this, {ask, forget, show, changed});
    this.nodes = null; // The positions of the game that we look at.
    this.views = [];
    this.mistakes = [];
    this.at = -1; // The mistake that is on the board.
    this.busy = false;
    get('next-mistake').addEventListener('click', () => this.next());
    get('graph').addEventListener('pointermove', (event) => this.point(event));
    get('graph').addEventListener('pointerleave', () => this.tell(null));
    get('graph').addEventListener('click', (event) => this.show(this.nodes[this.placeUnder(event)], []));
  }

  /** me is the color of the person who wants to see only their own mistakes, or null. */
  async start(root, me = null) {
    const nodes = mainLine(root);
    Object.assign(this, {nodes, me, views: [], mistakes: [], at: -1, busy: true});
    get('review').hidden = false;
    get('next-mistake').hidden = true;
    get('review-words').setAttribute('aria-busy', 'true'); // Screen readers wait for the result.
    this.changed();
    for (const node of nodes) {
      this.say(`Looking at position ${this.views.length + 1} of ${nodes.length}…`);
      const answer = look(node.fen).ending ? null : await this.ask({fen: node.fen, level: LOOK});
      if (this.nodes !== nodes) return; // Somebody stopped it, or opened another game.
      this.views.push(viewOf(node, answer));
      this.draw();
    }
    this.finish();
  }

  finish() {
    const {me} = this;
    const results = judge(this.nodes, this.views);
    this.mistakes = results.filter(({kind, node}) => kind && (!me || node.color === me));
    for (const {node, kind} of results) {
      // An opinion that is in the game already stays.
      if (kind && !node.opinions.some((opinion) => opinion <= 6)) node.opinions.push(MARKS[kind]);
    }
    if (me) {
      const mine = tally(results, me);
      this.say(`You made ${inNumbers(mine)}. In ${mine.best} of your ${mine.moves} moves you played the same as the computer.`);
    } else {
      this.say(`White: ${inNumbers(tally(results, 'w'))}. Black: ${inNumbers(tally(results, 'b'))}.`);
    }
    this.busy = false;
    get('review-words').removeAttribute('aria-busy');
    get('next-mistake').hidden = !this.mistakes.length;
    get('next-mistake').textContent = 'Show the first mistake';
    this.draw();
    this.changed();
  }

  close() {
    if (this.busy) this.forget();
    Object.assign(this, {nodes: null, busy: false});
    get('review').hidden = true;
  }

  /** The graph belongs to one game. When its moves change, it goes away. */
  keepFor(root) {
    const now = mainLine(root);
    if (this.nodes && this.nodes.some((node, place) => node !== now[place])) this.close();
  }

  /** The position before the next mistake, with an arrow for it and one for a better move. */
  next() {
    this.at = (this.at + 1) % this.mistakes.length;
    const {node, best, kind} = this.mistakes[this.at];
    this.show(node.parent, [{from: node.from, to: node.to, color: 'red'}, toMove(best)]);
    const number = `${node.number}${node.color === 'w' ? '.' : '…'}`;
    this.say(`${number} ${node.san} (red) was a ${kind === 'big' ? 'big ' : ''}mistake. ${inWords(node.parent.fen, [best])} (blue) is better.`);
    const last = this.at === this.mistakes.length - 1;
    get('next-mistake').textContent = last ? 'Back to the first mistake' : `Next mistake (${this.at + 2} of ${this.mistakes.length})`;
    get('next-mistake').hidden = this.mistakes.length === 1;
  }

  say(text) {
    get('review-words').textContent = text;
  }

  // ------------------------------------------------------------------------- The graph

  /** Where the position with this number is in the graph, from 0 to 100. */
  across(place) {
    return (place / Math.max(this.nodes.length - 1, 1)) * 100;
  }

  draw() {
    const points = this.views.map(({white}, place) => `${this.across(place).toFixed(2)},${(100 - white).toFixed(2)}`);
    const end = this.across(this.views.length - 1).toFixed(2);
    get('graph').querySelector('polyline').setAttribute('points', points.join(' '));
    get('graph').querySelector('polygon').setAttribute('points', ['0,50', ...points, `${end},50`].join(' '));
    get('dots').replaceChildren(...this.mistakes.map(({place, kind}) => {
      const dot = Object.assign(document.createElement('i'), {className: kind});
      Object.assign(dot.style, {left: `${this.across(place)}%`, top: `${100 - this.views[place].white}%`});
      return dot;
    }));
  }

  /** Marks the position that is on the board. */
  follow(node) {
    const place = this.nodes?.indexOf(node) ?? -1;
    get('graph-now').hidden = place < 0;
    if (place >= 0) get('graph-now').style.left = `${this.across(place)}%`;
  }

  placeUnder({clientX}) {
    const {left, width} = get('graph').getBoundingClientRect();
    const place = Math.round(((clientX - left) / width) * (this.nodes.length - 1));
    return Math.min(Math.max(place, 0), this.nodes.length - 1);
  }

  point(event) {
    const place = this.placeUnder(event);
    this.tell(this.views[place] ? place : null);
  }

  /** The small label next to the mouse: the score, and the move before it. */
  tell(place) {
    const label = get('graph-label');
    label.hidden = place === null;
    if (place === null) return;
    const {san, number, color} = this.nodes[place];
    const move = san ? `${number}${color === 'w' ? '.' : '…'} ${san}` : 'Start';
    label.replaceChildren(Object.assign(document.createElement('b'), {textContent: this.views[place].text}), ` ${move}`);
    label.style.left = `clamp(0px, ${this.across(place)}% - ${label.offsetWidth / 2}px, 100% - ${label.offsetWidth}px)`;
  }
}
