// Draws the small boards on the "Chess board" start page.

import {Board} from './board.js';

for (const box of document.querySelectorAll('[data-fen]')) {
  const {fen, last = ''} = box.dataset;
  new Board(box).show({fen, last: last.split(' ')});
}
