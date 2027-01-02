// The "Chess clock" page: two big buttons for two players at a real board.

import {remember, remembered} from './memory.js';
import {Timer, timeText} from './timer.js';

const get = (id) => document.getElementById(id);
const sides = [0, 1].map((side) => document.querySelector(`[data-side="${side}"]`));
let timer = null;
let awake = null; // While this lock is there, the phone does not turn its screen off.

function reset() {
  const fits = get('setup').reportValidity();
  const [minutes, extra] = fits ? [Number(get('minutes').value), Number(get('extra').value)] : [10, 0];
  timer = new Timer(minutes, extra);
  if (fits) remember('clock', {minutes, extra});
  for (const button of document.querySelectorAll('[data-minutes]')) {
    const same = Number(button.dataset.minutes) === minutes && Number(button.dataset.extra) === extra;
    button.setAttribute('aria-pressed', String(same));
  }
  say('Ready. Who plays Black presses first.');
  letSleep();
  show();
}

function show() {
  const now = performance.now();
  const lost = timer.lost(now);
  sides.forEach((button, side) => {
    const left = timer.leftOf(side, now);
    button.querySelector('.clock-time').textContent = timeText(left);
    const words = lost === side ? 'Time is over' : timer.moves[side] ? `Move ${timer.moves[side]}` : `Player ${side + 1}`;
    button.querySelector('.clock-words').textContent = words;
    button.classList.toggle('runs', timer.running === side && lost === null);
    button.classList.toggle('low', left < 10000);
    button.classList.toggle('lost', lost === side);
  });
  get('pause').disabled = timer.running === null || lost !== null;
  get('pause').setAttribute('aria-label', timer.paused ? 'Go on' : 'Pause');
  get('pause').classList.toggle('on', timer.paused);
  get('clock').classList.toggle('paused', timer.paused);
  if (lost !== null && awake !== null) {
    say(`Time is over for player ${lost + 1}.`);
    letSleep();
  }
}

function press(side) {
  if (!timer.press(side, performance.now())) return;
  say('');
  stayAwake();
  show();
}

function say(text) {
  get('status').textContent = text;
}

async function stayAwake() {
  if (awake) return;
  awake = {release: () => {}}; // So a second press does not ask again while we wait.
  try {
    awake = await navigator.wakeLock.request('screen');
  } catch {
    // Some browsers cannot do this. The clock still works.
  }
}

function letSleep() {
  awake?.release();
  awake = null;
}

sides.forEach((button, side) => {
  // The time changes when the finger touches, not when it leaves the screen.
  button.addEventListener('pointerdown', (event) => {
    if (event.button === 0) press(side);
  });
  button.addEventListener('click', (event) => {
    if (!event.detail) press(side); // The keyboard was used.
  });
});
document.addEventListener('keydown', (event) => {
  if (event.key !== ' ' || event.repeat || event.target.closest('input, button, a')) return;
  event.preventDefault();
  if (timer.running !== null) press(timer.running);
});
get('pause').addEventListener('click', () => {
  if (timer.paused) timer.goOn(performance.now());
  else timer.pause(performance.now());
  say(timer.paused ? 'The clock waits.' : '');
  show();
});
get('reset').addEventListener('click', () => {
  const playing = timer.moves[0] + timer.moves[1] > 0 && timer.lost(performance.now()) === null;
  if (!playing || window.confirm('Start again with new times?')) reset();
});
get('big').addEventListener('click', () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else get('clock').requestFullscreen?.().catch(() => say('Your browser did not allow the full screen.'));
});
for (const button of document.querySelectorAll('[data-minutes]')) {
  button.addEventListener('click', () => {
    get('minutes').value = button.dataset.minutes;
    get('extra').value = button.dataset.extra;
    reset();
  });
}
get('setup').addEventListener('change', reset);
get('setup').addEventListener('submit', (event) => event.preventDefault());
document.addEventListener('visibilitychange', () => {
  // Browsers give the lock back when somebody looks at another page for a moment.
  if (!document.hidden && awake) {
    awake = null;
    stayAwake();
  }
});

const usual = remembered('clock', {minutes: 10, extra: 0});
get('minutes').value = usual.minutes;
get('extra').value = usual.extra;
reset();
setInterval(() => {
  if (timer.running !== null && !timer.paused) show();
}, 50);
