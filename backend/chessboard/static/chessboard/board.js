// The chess board. It draws the pieces, and people move them by clicking, dragging, touching
// or with the keyboard. It does not know the rules: each page tells it which moves are
// allowed, and the board tells the page which move was made.

const FILES = 'abcdefgh';
const COLORS = {w: 'white', b: 'black'};
const PIECES = {p: 'pawn', n: 'knight', b: 'bishop', r: 'rook', q: 'queen', k: 'king'};
const ARROW_KEYS = {ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1]};
const SVG = 'http://www.w3.org/2000/svg';

/** Turns the first part of a FEN into {e1: 'wk', e8: 'bk', ...}. */
export function readPieces(fen) {
  const pieces = {};
  fen.split(' ')[0].split('/').forEach((row, down) => {
    let right = 0;
    for (const letter of row) {
      if (/\d/.test(letter)) {
        right += Number(letter); // A number means that many empty squares.
      } else {
        const piece = letter.toLowerCase();
        pieces[FILES[right] + (8 - down)] = (letter === piece ? 'b' : 'w') + piece;
        right += 1;
      }
    }
  });
  return pieces;
}

export class Board {
  /**
   * Without onMove the board is only a picture. onPress(square) hears every click first, and
   * can keep it by returning true. onLeave(square) hears that a piece was dragged off the board.
   */
  constructor(box, onMove = null, {onPress = null, onLeave = null} = {}) {
    Object.assign(this, {box, onMove, onPress, onLeave});
    this.free = false; // True when every piece may go to every square, to set up a position.
    this.pen = null; // The color to draw with, or null to move pieces.
    this.keepDrawings = false; // Usually a click on the board removes the arrows.
    this.marks = {}; // Extra colors and signs from the page, such as {e4: 'green'}.
    this.side = 'w'; // Who sits at the bottom of the board.
    this.pieces = {};
    this.legal = {}; // The allowed moves, such as {e2: ['e3', 'e4']}.
    this.last = []; // The two squares of the last move.
    this.check = null; // The square of a king in check.
    this.hint = null; // A square to look at.
    this.selected = null;
    this.drag = null;
    this.drawn = []; // Arrows and circles that people draw with the right mouse button.
    this.arrows = []; // Arrows from the page, such as the engine's best move.
    this.squares = Array.from({length: 64}, () => {
      const square = document.createElement(onMove ? 'button' : 'span');
      if (onMove) Object.assign(square, {type: 'button', tabIndex: -1});
      square.append(document.createElement('span')); // The piece.
      return square;
    });
    this.drawing = document.createElementNS(SVG, 'svg');
    this.drawing.setAttribute('viewBox', '0 0 8 8');
    box.classList.add('chessboard');
    box.replaceChildren(...this.squares, this.drawing);
    if (onMove) {
      this.squares[52].tabIndex = 0; // The Tab key enters the board at e2.
      this.listen();
    }
  }

  /** Shows a position. A piece that moved slides to its new square. */
  show({fen, legal = {}, last = [], check = null, side = this.side}) {
    const before = this.pieces;
    const turned = side !== this.side;
    this.stopDrag();
    this.closeChoice();
    Object.assign(this, {legal, last, check, side, pieces: readPieces(fen), selected: null, hint: null});
    this.draw();
    if (!turned) this.slide(before);
    this.dropped = null;
  }

  showHint(square) {
    this.hint = square;
    this.draw();
  }

  setArrows(arrows) {
    this.arrows = arrows;
    this.drawArrows();
  }

  setMarks(marks) {
    this.marks = marks;
    this.draw();
  }

  /** On a phone many buttons are below the board. This goes back up to it. */
  comeIntoView() {
    const bar = document.querySelector('.top')?.offsetHeight ?? 0; // It covers the top of the page.
    if (this.box.getBoundingClientRect().top < bar) this.box.parentElement.scrollIntoView();
  }

  // ------------------------------------------------------------------------- Drawing

  /** The name of the square at a place, counted from the top left corner. */
  nameAt(place) {
    const index = this.side === 'w' ? place : 63 - place;
    return FILES[index % 8] + (8 - Math.floor(index / 8));
  }

  placeOf(name) {
    const index = FILES.indexOf(name[0]) + (8 - Number(name[1])) * 8;
    return this.side === 'w' ? index : 63 - index;
  }

  draw() {
    this.squares.forEach((square, place) => {
      const name = this.nameAt(place);
      const piece = this.pieces[name];
      const row = Math.floor(place / 8);
      const column = place % 8;
      const states = {
        dark: (row + column) % 2 === 1,
        last: this.last.includes(name),
        check: this.check === name,
        hint: this.hint === name,
        selected: this.selected === name,
        target: !this.free && this.allows(this.selected, name),
        taken: Boolean(piece),
        movable: this.canMove(name),
      };
      square.className = ['square', this.marks[name] ?? '', ...Object.keys(states).filter((state) => states[state])].join(' ');
      square.firstChild.className = piece ? `piece ${piece}` : '';
      square.dataset.name = name;
      // The letters and numbers at the edge of the board.
      square.dataset.file = row === 7 ? name[0] : '';
      square.dataset.row = column === 7 ? name[1] : '';
      if (this.onMove) {
        const words = piece ? `${COLORS[piece[0]]} ${PIECES[piece[1]]}` : 'empty';
        const extra = states.selected ? ', selected' : states.target ? ', you can move here' : '';
        square.setAttribute('aria-label', `${name}, ${words}${extra}`);
      }
    });
    this.drawArrows();
  }

  slide(before) {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const changed = Object.keys(this.pieces).filter((name) => this.pieces[name] !== before[name]);
    if (changed.length > 2) return; // This is a jump to another position, not one move.
    for (const name of changed) {
      const from = Object.keys(before).find(
        (old) => before[old] === this.pieces[name] && this.pieces[old] !== before[old],
      );
      if (!from || name === this.dropped) continue;
      const [start, end] = [this.placeOf(from), this.placeOf(name)];
      const across = ((start % 8) - (end % 8)) * 100;
      const down = (Math.floor(start / 8) - Math.floor(end / 8)) * 100;
      this.squares[end].firstChild.animate(
        [{transform: `translate(${across}%, ${down}%)`, zIndex: 2}, {transform: 'none', zIndex: 2}],
        {duration: 180, easing: 'ease-out'},
      );
    }
  }

  drawArrows() {
    const middle = (name) => [(this.placeOf(name) % 8) + 0.5, Math.floor(this.placeOf(name) / 8) + 0.5];
    this.drawing.replaceChildren(
      ...[...this.arrows, ...this.drawn].map(({from, to, color = 'engine'}) => {
        const shape = document.createElementNS(SVG, from === to ? 'circle' : 'polygon');
        const [x, y] = middle(from);
        if (from === to) {
          for (const [key, value] of Object.entries({cx: x, cy: y, r: 0.45})) shape.setAttribute(key, value);
        } else {
          shape.setAttribute('points', arrowPoints(x, y, ...middle(to)));
        }
        shape.setAttribute('class', color);
        return shape;
      }),
    );
  }

  // ------------------------------------------------------------------------- Moving pieces

  allows(from, to) {
    if (this.free) return Boolean(to && from !== to && this.pieces[from]);
    return Boolean(from && this.legal[from]?.includes(to));
  }

  canMove(name) {
    return name in (this.free ? this.pieces : this.legal);
  }

  select(name) {
    this.selected = name;
    this.draw();
  }

  /** One click or key press on a square. */
  choose(name) {
    if (this.allows(this.selected, name)) this.play(this.selected, name);
    else this.select(name !== this.selected && this.canMove(name) ? name : null);
  }

  play(from, to) {
    if (!this.free && this.pieces[from][1] === 'p' && '18'.includes(to[1])) {
      this.askPiece(from, to);
    } else {
      this.select(null);
      this.onMove({from, to});
    }
  }

  /** A pawn reached the last row. Which piece should it become? */
  askPiece(from, to) {
    const color = this.pieces[from][0];
    const place = this.placeOf(to);
    this.select(null);
    this.choice = Object.assign(document.createElement('div'), {place, pressed: false});
    this.choice.className = place < 8 ? 'choice' : 'choice below';
    const column = document.createElement('div');
    column.style.left = `${(place % 8) * 12.5}%`;
    for (const piece of 'qnrb') {
      const button = document.createElement('button');
      const picture = document.createElement('span');
      button.type = 'button';
      button.setAttribute('aria-label', `Change the pawn into a ${PIECES[piece]}`);
      picture.className = `piece ${color}${piece}`;
      button.append(picture);
      button.addEventListener('click', (event) => {
        // On a phone, the tap that moved the pawn also "clicks" what appears below the finger.
        if (event.detail && !this.choice.pressed) return;
        this.closeChoice();
        this.onMove({from, to, promotion: piece});
        if (!event.detail) this.focusOn(this.placeOf(to)); // The keyboard was used.
      });
      column.append(button);
    }
    this.choice.append(column);
    this.box.append(this.choice);
    column.firstChild.focus();
  }

  closeChoice() {
    this.choice?.remove();
    this.choice = null;
  }

  // ------------------------------------------------------------------------- Mouse, touch, keys

  listen() {
    const on = (name, act) => this.box.addEventListener(name, (event) => act.call(this, event));
    on('pointerdown', this.press);
    on('pointermove', this.pull);
    on('pointerup', this.letGo);
    on('pointercancel', this.stopDrag);
    on('keydown', this.pressKey);
    // The Enter key and screen readers "click" without a mouse. Then the click count is 0.
    on('click', (event) => {
      const {name} = event.target.closest('button')?.dataset ?? {};
      if (event.detail || !name) return;
      if (this.pen) this.toggleDrawing(name, name);
      else if (!this.onPress?.(name)) this.choose(name);
    });
    // A mouse click does not move the keyboard to a square, so the arrow keys keep
    // stepping through the moves of the game.
    on('mousedown', (event) => event.preventDefault());
    on('contextmenu', (event) => event.preventDefault());
  }

  squareUnder({clientX, clientY}) {
    const box = this.box.getBoundingClientRect();
    const column = Math.floor(((clientX - box.left) / box.width) * 8);
    const row = Math.floor(((clientY - box.top) / box.height) * 8);
    const inside = column >= 0 && column < 8 && row >= 0 && row < 8;
    return inside ? this.nameAt(row * 8 + column) : null;
  }

  press(event) {
    if (!event.isPrimary) return; // A second finger.
    if (this.choice) {
      if (event.target.closest('.choice button')) this.choice.pressed = true;
      else this.closeChoice();
      return;
    }
    const name = this.squareUnder(event);
    if (!name) return;
    if (!this.box.contains(document.activeElement)) document.activeElement?.blur();
    if (event.button === 2 || (event.button === 0 && this.pen)) {
      this.line = name;
      this.box.setPointerCapture(event.pointerId);
      return;
    }
    if (event.button !== 0 || this.onPress?.(name)) return;
    if (!this.keepDrawings) this.drawn = [];
    if (this.allows(this.selected, name)) {
      this.play(this.selected, name);
      return;
    }
    const again = this.selected === name;
    this.select(this.canMove(name) ? name : null);
    if (this.selected) {
      this.drag = {name, again, x: event.clientX, y: event.clientY, moving: false};
      this.box.setPointerCapture(event.pointerId);
    }
  }

  pull(event) {
    const {drag} = this;
    if (!drag) return;
    const far = Math.hypot(event.clientX - drag.x, event.clientY - drag.y) > 5;
    if (!drag.moving && !far) return;
    drag.moving = true;
    const square = this.squares[this.placeOf(drag.name)];
    const box = square.getBoundingClientRect();
    const x = event.clientX - box.left - box.width / 2;
    const y = event.clientY - box.top - box.height / 2;
    square.classList.add('dragged');
    square.firstChild.style.transform = `translate(${x}px, ${y}px)`;
    const over = this.squareUnder(event);
    for (const item of this.squares) {
      item.classList.toggle('over', item.dataset.name === over && this.allows(drag.name, over));
    }
  }

  letGo(event) {
    const name = this.squareUnder(event);
    const {drag, line} = this;
    this.stopDrag();
    if (line) {
      this.toggleDrawing(line, name ?? line);
    } else if (drag?.moving && this.allows(drag.name, name)) {
      this.dropped = name; // It is already there, so it does not need to slide.
      this.play(drag.name, name);
    } else if (drag?.moving && !name) {
      this.onLeave?.(drag.name);
    } else if (drag?.again && !drag.moving) {
      this.select(null);
    }
  }

  stopDrag() {
    if (this.drag) {
      this.squares[this.placeOf(this.drag.name)].firstChild.style.transform = '';
      for (const square of this.squares) square.classList.remove('dragged', 'over');
    }
    this.drag = null;
    this.line = null;
  }

  toggleDrawing(from, to) {
    const color = this.pen ?? 'green';
    const known = this.drawn.find((item) => item.from === from && item.to === to);
    this.drawn = this.drawn.filter((item) => item !== known);
    if (known?.color !== color) this.drawn.push({from, to, color}); // Another color replaces it.
    this.drawArrows();
  }

  pressKey(event) {
    if (event.key === 'Escape') {
      const {choice} = this;
      this.closeChoice();
      this.select(null);
      if (choice) this.focusOn(choice.place);
      return;
    }
    const place = this.squares.indexOf(document.activeElement);
    const step = ARROW_KEYS[event.key];
    if (place < 0 || !step) return;
    event.preventDefault();
    event.stopPropagation();
    const row = Math.floor(place / 8) + step[0];
    const column = (place % 8) + step[1];
    if (row >= 0 && row < 8 && column >= 0 && column < 8) this.focusOn(row * 8 + column);
  }

  focusOn(place) {
    for (const square of this.squares) square.tabIndex = -1;
    this.squares[place].tabIndex = 0;
    this.squares[place].focus();
  }
}

/** The corners of an arrow between the middles of two squares. */
function arrowPoints(x1, y1, x2, y2) {
  const length = Math.hypot(x2 - x1, y2 - y1);
  const [right, down] = [(x2 - x1) / length, (y2 - y1) / length];
  // Each corner is this far along the arrow, and this far to its side.
  const corners = [
    [0, 0.08], [length - 0.4, 0.08], [length - 0.4, 0.24], [length, 0],
    [length - 0.4, -0.24], [length - 0.4, -0.08], [0, -0.08],
  ];
  return corners
    .map(([along, aside]) => [x1 + right * along - down * aside, y1 + down * along + right * aside])
    .map((point) => point.map((number) => number.toFixed(3)).join(','))
    .join(' ');
}
