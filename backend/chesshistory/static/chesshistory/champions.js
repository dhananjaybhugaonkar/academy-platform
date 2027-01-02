// "Who was the champion when you were born?" It reads the years from the two lists on the page.

const get = (id) => document.getElementById(id);
const people = [...document.querySelectorAll('[data-first]')].map((row) => ({
  row,
  list: row.dataset.list,
  first: Number(row.dataset.first),
  last: Number(row.dataset.last) || Infinity,
  name: row.querySelector('strong').textContent,
}));
const TITLES = {open: 'World champion', women: "Women's world champion"};

function show() {
  const year = Number(get('year').value);
  get('year-now').textContent = year;
  for (const person of people) person.row.classList.toggle('now', person.first <= year && year <= person.last);
  get('year-answers').replaceChildren(...Object.entries(TITLES).map(([list, title]) => {
    const all = people.filter((person) => person.list === list);
    const names = all.filter(({first, last}) => first <= year && year <= last).map(({name}) => name);
    const box = document.createElement('p');
    const label = Object.assign(document.createElement('span'), {textContent: title});
    const early = year < all[0].first ? 'There was no such title yet' : 'Nobody had the title this year';
    box.append(label, Object.assign(document.createElement('strong'), {textContent: names.join(', then ') || early}));
    return box;
  }));
}

get('year-form').hidden = false;
get('year-form').addEventListener('submit', (event) => event.preventDefault());
get('year').addEventListener('input', show);
show();
