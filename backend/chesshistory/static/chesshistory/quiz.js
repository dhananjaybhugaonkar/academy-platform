// The history quiz: ten questions in another order each time.

import {remember, remembered} from '../chessboard/memory.js';

const LENGTH = 10;
const get = (id) => document.getElementById(id);
const all = JSON.parse(get('questions').textContent);
let round = []; // The questions of this round.
let at = 0;
let right = 0;

function shuffled(list) {
  const rest = [...list];
  return list.map(() => rest.splice(Math.floor(Math.random() * rest.length), 1)[0]);
}

function start() {
  round = shuffled(all).slice(0, LENGTH);
  at = right = 0;
  get('read').hidden = true;
  ask();
}

function ask() {
  const {question, right: answer, wrong} = round[at];
  get('count').textContent = `Question ${at + 1} of ${round.length}`;
  get('line').style.width = `${(at / round.length) * 100}%`;
  get('question').textContent = question;
  get('word').hidden = get('next').hidden = true;
  get('answers').replaceChildren(...shuffled([answer, ...wrong]).map((text) => {
    const button = Object.assign(document.createElement('button'), {type: 'button', textContent: text});
    button.addEventListener('click', () => choose(button));
    return button;
  }));
}

function choose(chosen) {
  const {right: answer, text} = round[at];
  const isRight = chosen.textContent === answer;
  for (const button of get('answers').children) {
    button.disabled = true;
    if (button.textContent === answer) button.classList.add('right');
  }
  if (isRight) right += 1;
  else chosen.classList.add('wrong');
  get('word').hidden = false;
  get('word').textContent = `${isRight ? 'Right!' : `No, the right answer is: ${answer}.`} ${text}`;
  get('next').querySelector('span').textContent = at < round.length - 1 ? 'Next question' : 'See my result';
  get('next').hidden = false;
  get('next').focus({preventScroll: true});
  at += 1;
}

function finish() {
  const best = Math.max(right, remembered('history-quiz', 0));
  remember('history-quiz', best);
  get('line').style.width = '100%';
  get('count').textContent = 'Your result';
  get('question').textContent = `${right} of ${round.length} right`;
  get('answers').replaceChildren();
  get('word').hidden = false;
  const words = right === round.length ? 'Perfect! You know the whole story.'
    : right >= 7 ? 'Very good!' : right >= 4 ? 'Not bad. Read the pages again, and you will know more.'
      : 'The pages before this one tell you everything. Have a look!';
  get('word').textContent = `${words} Your best result here: ${best}.`;
  get('next').querySelector('span').textContent = 'Play again';
  get('read').hidden = false;
  get('question').focus({preventScroll: true});
}

get('next').addEventListener('click', () => {
  if (at < round.length) ask();
  else if (get('count').textContent !== 'Your result') finish();
  else start();
});
start();
