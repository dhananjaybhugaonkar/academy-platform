// Draws the small boards on the "Chess board" start page. data-marks colors some squares,
// for example "e4:last e5:star".

import {Board} from './board.js';

for (const box of document.querySelectorAll('[data-fen]')) {
  const {fen, marks = ''} = box.dataset;
  const board = new Board(box);
  board.show({fen});
  board.setMarks(Object.fromEntries(marks.split(' ').map((mark) => mark.split(':'))));
}
