// Extra features layered on app.js
const player = new Audio();
const VOICES = ['huni', 'huni-english', 'fil-PH-Blessica', 'fil-PH-Angelo', 'en-US-Ana', 'en-US-Aria', 'en-US-Jenny', 'en-US-Guy', 'en-US-EmmaMultilingual',
  'en-US-AvaMultilingual', 'en-US-AndrewMultilingual', 'en-US-BrianMultilingual', 'en-GB-Sonia', 'en-GB-Ryan', 'en-GB-Maisie', 'en-AU-Natasha', 'en-PH-Rosa', 'en-PH-James'];
const blobOf = async (path, options = {}) => {
  const r = await fetch('/api/' + path, {...options, headers: {'X-Code': encodeURIComponent(code), ...options.headers}});
  if (!r.ok) throw new Error('Request failed');
  return r.blob();
};
async function speak(text) {
  if (store.get('speak') === 'off') return;
  try {
    const audio = await blobOf('speak', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text: text.slice(0, 1500), voice: store.get('voice') || 'huni'})});
    URL.revokeObjectURL(player.src); player.src = URL.createObjectURL(audio); await player.play();
  } catch { window.speechSynthesis?.speak(new SpeechSynthesisUtterance(text)); }
}

let notes = JSON.parse(store.get('notes') || '[]');
const saveNotes = () => { store.set('notes', JSON.stringify(notes.slice(0, 30))); bell.dataset.count = notes.filter(n => !n.read).length || ''; };
function notify(text) {
  notes.unshift({text, at: new Date().toLocaleString(), read: false}); saveNotes(); toast(text);
  if (window.Notification?.permission === 'granted') { try { new Notification('Huni', {body: text, icon: 'icon-192.png'}); } catch {} }
}
function deadlines() {
  const tomorrow = day(new Date(Date.now() + 864e5));
  if (store.get('checked') === day(new Date()) || !data.task) return;
  store.set('checked', day(new Date()));
  rows('task').filter(r => r.due.startsWith(tomorrow)).forEach(r => notify('Due tomorrow: ' + meta(r).title));
}
const round = (label, path, onclick) => { const b = el('button', {type: 'button', 'aria-label': label, title: label, onclick}); ICONS[label] = path; b.append(icon(label)); return b; };
const bell = round('Notifications', 'M6 16V10a6 6 0 0 1 12 0v6l2 2H4zM10 21h4', () => {
  modal('Notifications', notes.length ? notes.map(n => el('div', {class: 'row'}, el('span', {}, n.text, el('small', {}, n.at)))) : [empty('No notifications yet.')],
    () => { notes = []; saveNotes(); }, 'Clear all');
  window.Notification?.requestPermission?.();
});
const moon = round('Dark mode', 'M20 14A8 8 0 0 1 10 4a8 8 0 1 0 10 10z', () => { store.set('theme', store.get('theme') === 'dark' ? 'light' : 'dark'); look(); });
document.body.append(el('div', {id: 'top'}, moon, bell)); saveNotes();

function pick(accept, use) {
  const input = el('input', {type: 'file', accept});
  input.onchange = () => input.files[0] && use(input.files[0]).catch(e => toast(e.message));
  input.click();
}
function download(blob, name) { const a = el('a', {href: URL.createObjectURL(blob), download: name}); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); }
function csv() {
  const cell = v => `"${String(v).replace(/^[=+\-@]/, "'$&").replace(/"/g, '""')}"`;
  const lines = [['type', 'details', 'date', 'amount'], ...['task', 'reminder', 'expense', 'note'].flatMap(k => rows(k).map(r => [k, r.text, dateOf(r), r.amount]))];
  download(new Blob(['\ufeff' + lines.map(l => l.map(cell).join(',')).join('\n')], {type: 'text/csv'}), 'huni.csv');
}
const fromShot = () => pick('image/*', async file => {
  toast('Reading the image...');
  const found = await api('screenshot', {method: 'POST', body: file});
  form('task', null, found.due, found.title);
});

function planForm(kind) {
  const name = kind === 'budget' ? field('Category', {options: ['food', 'fare', 'school', 'other']}) : field(kind === 'class' ? 'Subject' : 'Goal', {maxlength: 80});
  const other = kind === 'class' ? field('Day', {options: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']}) : field('Amount', {type: 'number', min: 1});
  const time = kind === 'class' ? field('Time', {type: 'time'}, '09:00') : null;
  modal('Add ' + kind, [name, other, time].filter(Boolean), () => act(send('POST', 'items',
    {kind, text: val(name), due: time ? `${val(other)} ${val(time)}` : '', amount: time ? 0 : Number(val(other))})), 'Add');
}
const meter = (label, value, max) => el('div', {}, el('small', {}, `${label}: ${peso(value)} of ${peso(max)}`),
  el('div', {class: 'meter'}, el('i', {style: `width:${Math.min(value / (max || 1) * 100, 100)}%`})));
VIEWS.plan = () => {
  const month = day(new Date()).slice(0, 7), week = day(new Date(Date.now() - 6 * 864e5)), today = day(new Date());
  const spent = c => sum(rows('expense').filter(r => r.due.startsWith(month) && r.text.startsWith(c + ':')));
  const missed = [...rows('task'), ...rows('reminder')].filter(r => r.due && r.due.slice(0, 10) < today).length;
  const item = (r, extra) => el('div', {class: 'row'}, el('span', {}, extra), el('div', {class: 'actions'}, button('Delete', () => remove(r), 'ghost')));
  const save = g => { const amount = field('Amount', {type: 'number', min: 1});
    modal('Add to ' + g.text, [amount], () => act(send('POST', 'items', {kind: 'saving', text: g.text, due: today, amount: Number(val(amount))})), 'Add'); };
  return [head('Planner', button('Add budget', () => planForm('budget')), button('Add goal', () => planForm('goal')), button('Add class', () => planForm('class'))),
    el('div', {class: 'grid'},
      card('s4', 'Weekly summary', empty(`Finished tasks so far: ${rows('done').length}`), empty(`Overdue: ${missed}`), empty(`Spent in 7 days: ${peso(sum(rows('expense').filter(r => r.due >= week)))}`)),
      card('s4', 'Monthly budgets', rows('budget').map(b => item(b, meter(b.text, spent(b.text), b.amount)))),
      card('s4', 'Savings goals', rows('goal').map(g => { const row = item(g, meter(g.text, sum(rows('saving').filter(s => s.text === g.text)), g.amount));
        row.append(button('Add money', () => save(g))); return row; }))),
    card('', 'Class schedule', list('class', rows('class')).length ? rows('class').map(c => item(c, `${c.due}  ${c.text}`)) : empty('No classes yet.'))];
};
const tasksView = VIEWS.tasks, settingsView = VIEWS.settings;
VIEWS.tasks = () => { const out = tasksView(); out[0].append(button('From screenshot', fromShot, 'ghost')); return out; };
VIEWS.settings = () => {
  const voice = el('select', {'aria-label': 'Voice', onchange: () => { store.set('voice', voice.value); speak('Hello! Ako si Huni.'); }},
    VOICES.map(v => el('option', {value: v}, v === 'huni' ? 'Huni birdy (Filipino)' : v === 'huni-english' ? 'Huni birdy (English)' : v)));
  voice.value = store.get('voice') || 'huni';
  return [...settingsView(), el('div', {class: 'grid'},
    card('s7', 'Voice', voice, el('p', {}, button('Test voice', () => speak('Hello! Ako si Huni, ang iyong munting katulong.')))),
    card('s5', 'Data', el('div', {class: 'actions'},
      button('Back up', () => blobOf('backup').then(b => download(b, 'huni-backup.db')).catch(e => toast(e.message))),
      button('Restore', () => pick('.db', async file => modal('Replace all data with this backup?', [empty(file.name)], () => act(api('restore', {method: 'POST', body: file})), 'Restore'))),
      button('Export Excel (CSV)', csv, 'ghost'), button('Save as PDF', () => window.print(), 'ghost'),
      button('Clear chat', () => modal('Clear chat history?', [], () => { chat = []; store.set('chat', '[]'); }, 'Delete'), 'ghost'))))];
};
let dragged;
document.addEventListener('dragstart', e => { dragged = Number(e.target.dataset?.id); e.dataTransfer?.setData('text', String(dragged)); });
document.addEventListener('dragover', e => { if (e.target.closest?.('.col')) e.preventDefault(); });
document.addEventListener('drop', e => {
  const column = e.target.closest?.('.col')?.dataset.col, done = rows('done').find(r => r.id === dragged), r = done || rows('task').find(r => r.id === dragged);
  if (!column || !r) return;
  e.preventDefault();
  if (column === 'Done') return done ? null : act(send('POST', `items/${r.id}/done`));
  const m = meta(r), update = () => send('PUT', 'items/' + r.id, {kind: 'task', text: `[${m.priority}] ${column === 'In progress' ? '#doing ' : ''}${m.title}`, due: r.due, amount: r.amount});
  act(done ? send('POST', `items/${r.id}/reopen`).then(update) : update());
});
NAMES.plan = 'Plan'; ICONS.plan = 'M5 4h14v17H5zM9 2v4M15 2v4M8 11h8M8 15h5';
document.querySelector('nav').insertBefore(el('button', {'data-view': 'plan', onclick: () => go('plan')}, icon('plan'), 'Plan'), document.querySelector('[data-view=settings]'));
setInterval(deadlines, 60000);
render();
