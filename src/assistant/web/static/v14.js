// Hub + separate Settings, page titles with a toolbar below, and "Read all"
MORE.splice(MORE.indexOf('settings'), 1);
NAMES.more = 'Hub';
ICONS.more = 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z';
const hubButton = document.querySelector('nav [data-view=more]');
hubButton.replaceChildren(icon('more'), 'Hub');
document.querySelector('nav').append(document.querySelector('nav [data-view=settings]'));

const ABOUT = {today: 'Your day at a glance: deadlines, spending and what is coming up.', tasks: 'Plan your work and move each task until it is done.',
  money: 'See where your pesos go, by day and by category.', notes: 'Quick thoughts you want to keep.', life: 'Groceries, bills, habits and other everyday things.',
  plan: 'Budgets, goals, classes and study tools.', settings: 'Make Huni look, sound and behave the way you like.'};
const PICKS = {tasks: ['All priorities', 'urgent', 'normal', 'low'], money: ['All categories', 'food', 'fare', 'school', 'other']};

function arrange() {
  const main = $('view'), bar = main.querySelector('.head:not([data-done]) > h1')?.parentElement;
  if (!bar) return;
  bar.dataset.done = '1';
  const page = view === 'more' ? moreTab : view, title = bar.querySelector('h1');
  const tools = el('div', {class: 'toolbar'});
  const rest = [...bar.children].filter(c => c !== title);
  bar.replaceChildren(el('div', {class: 'title'}, title, el('p', {}, ABOUT[page] || '')), tools);
  if (page !== 'today') {
    let query = '', picked = 0;
    const cards = [...main.querySelectorAll('.card')].filter(c => c.querySelector(':scope > h2'));
    const options = PICKS[page] || ['All sections', ...cards.map(c => c.querySelector(':scope > h2').textContent)];
    const apply = () => {
      main.querySelectorAll('.row, .task').forEach(item => {
        const text = item.textContent.toLowerCase();
        const fits = !picked || !PICKS[page] || (page === 'tasks' ? item.querySelector('.tag')?.textContent === options[picked] : text.startsWith(options[picked] + ':'));
        item.hidden = !(text.includes(query) && fits);
      });
      if (!PICKS[page]) cards.forEach((c, i) => { c.hidden = picked > 0 && i !== picked - 1; c.classList.toggle('only', picked > 0 && i === picked - 1); });
    };
    tools.append(el('input', {type: 'search', placeholder: 'Search this page', 'aria-label': 'Search this page', maxlength: 80, oninput: e => { query = e.target.value.toLowerCase(); apply(); }}),
      dropdown(options, options[0], i => { picked = i; apply(); }, 'Filter'));
  }
  tools.append(...rest);
  const sections = main.querySelector(':scope > .drop');
  if (sections) tools.append(sections);
  main.querySelectorAll('.card > h2').forEach(h => { if (h.textContent === 'Data') h.parentElement.classList.add('datacard'); });
}
new MutationObserver(arrange).observe($('view'), {childList: true});

const coloredModal = modal;
modal = function (title, fields, done, yes) {
  coloredModal(title, fields, done, yes);
  if (title !== 'Notifications' || !notes.length) return;
  const list = [...$('mbody').querySelectorAll('.row')];
  list.forEach((row, i) => row.classList.toggle('unread', !notes[i]?.read));
  $('mbody').prepend(button('Read all', () => { notes.forEach(n => n.read = true); saveNotes(); list.forEach(row => row.classList.remove('unread')); }, 'ghost'));
};
render();
