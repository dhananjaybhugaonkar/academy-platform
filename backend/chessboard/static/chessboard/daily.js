// The puzzle of the day on the home page. The chess code loads only when somebody comes close
// to it, so the page itself opens fast.

const get = (id) => document.getElementById(id);

async function begin() {
  const say = (text) => {
    get('daily-says').textContent = text;
  };
  try {
    const {Solver, loadPuzzles, puzzleOfTheDay} = await import('./solver.js');
    const puzzles = await loadPuzzles(get('daily').dataset.puzzles);
    const solver = new Solver(get('daily-board'), (news, move) => {
      const {side, step, clean} = solver.puzzle;
      const you = `You are ${side === 'w' ? 'White' : 'Black'}.`;
      if (news === 'start') say(`${you} Watch the last move…`);
      if (news === 'turn') say(step === 1 ? `${you} Find the best move.` : 'Good! What comes next?');
      if (news === 'wrong') say(`${move} is not the best move. Try again.`);
      if (news === 'done') say(`${clean ? 'Solved! Well done.' : 'That was it.'} A new puzzle comes tomorrow.`);
      get('daily-hint').disabled = news === 'done' || !solver.yourTurn;
    });
    get('daily-hint').addEventListener('click', () => {
      solver.hint();
      say('Move the marked piece.');
    });
    solver.start(puzzleOfTheDay(puzzles, new Date()));
  } catch {
    say('The puzzle could not be loaded. Please try again later.');
  }
}

new IntersectionObserver((entries, watcher) => {
  if (!entries.some(({isIntersecting}) => isIntersecting)) return;
  watcher.disconnect();
  begin();
}, {rootMargin: '300px'}).observe(get('daily'));
