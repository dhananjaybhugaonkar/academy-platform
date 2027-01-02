// Keeps small things in the visitor's own browser, such as how many puzzles they solved.
// Nothing is sent to our server.

const NAME = 'chess-board:';

export function remember(key, value) {
  try {
    localStorage.setItem(NAME + key, JSON.stringify(value));
  } catch {
    // Some browsers do not allow this, for example in a private window. That is fine.
  }
}

export function remembered(key, usual) {
  try {
    return JSON.parse(localStorage.getItem(NAME + key)) ?? usual;
  } catch {
    return usual;
  }
}
