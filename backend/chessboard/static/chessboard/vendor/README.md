# Files made by other people

Do not change these files. To update one, download the new version and replace it.

| File | What it does | Version and source | Licence |
| --- | --- | --- | --- |
| `chess.js` | Knows the rules of chess | 1.4.0, <https://github.com/jhlywa/chess.js> | BSD, 2 clauses: `chess.js-LICENSE.txt` |
| `stockfish-19-lite-single.js` and `.wasm` | The chess engine | 19.0.2, source code: <https://github.com/nmrugg/stockfish.js/tree/v19.0.2> | GPL 3: `stockfish-LICENSE.txt` |

- The last line of `chess.js` was removed, because it named a helper file that is not here.
- Stockfish runs as its own program in the background. Our pages only send it text messages,
  such as `go depth 22`. Keep it that way, and keep the link to its source code on the chess
  pages: its licence asks for both.
- Do not add `chessground`, the board code of Lichess. Its licence (GPL) would also cover our
  own code on the page. Our board in `board.js` was written for this website.
