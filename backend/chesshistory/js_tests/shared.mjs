// On the website, the files of all apps are next to each other under /static/. In this project each
// app has its own folder, so Node needs to hear where the files of the chess board are.

import {register} from 'node:module';

const board = new URL('../../chessboard/static/chessboard/', import.meta.url).href;
register(`data:text/javascript,${encodeURIComponent(`
  export const resolve = (name, context, next) => next(name.replace(/^\\.\\.\\/chessboard\\//, '${board}'), context);
`)}`);
