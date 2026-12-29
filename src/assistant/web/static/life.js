// Daily-life features
const add = (kind, text, due = '', amount = 0) => send('POST', 'items', {kind, text, due, amount});
const local = (k, fallback) => JSON.parse(store.get(k) || fallback);
const today = () => day(new Date());
const later = (date, n) => { const d = new Date(date + 'T12:00'); d.setDate(d.getDate() + n); return day(d); };
function ask(title, specs, save) {
  const inputs = specs.map(([label, props]) => field(label, {required: '', ...props}));
  modal(title, inputs, () => { const v = inputs.map(val); if (v.some(x => !x.trim())) return toast('Fill in every field.'); return act(save(...v)); }, 'Add');
}
const T = ['Name', {maxlength: 200}], D = ['Date', {type: 'date'}], N = ['Amount', {type: 'number', min: 1}], H = ['Time', {type: 'time'}];
const line = (r, info, ...actions) => el('div', {class: 'row'}, el('span', {}, r.text, el('small', {}, info)),
  el('div', {class: 'actions'}, actions, button('Delete', () => remove(r), 'ghost')));
const check = r => button('Done', () => act(send('POST', `items/${r.id}/done`)));
const yearly = d => { const next = today().slice(0, 4) + d.slice(4); return Math.round((new Date(next < today() ? (+next.slice(0, 4) + 1) + next.slice(4) : next) - new Date(today())) / 864e5); };
const streak = name => { const days = new Set(rows('check').filter(c => c.text === name).map(c => c.due)); let d = today(), n = 0; if (!days.has(d)) d = later(d, -1); while (days.has(d)) { n++; d = later(d, -1); } return n; };
const nextAt = time => `${new Date().toTimeString().slice(0, 5) < time ? today() : later(today(), 1)}T${time}`;

// title: [kind, form fields, save(values), info(row), actions(row)]
const LISTS = {
  Groceries: ['grocery', [T], n => add('grocery', n), () => '', r => [check(r)]],
  Bills: ['bill', [T, N, D], (n, a, d) => add('bill', n, d, +a).then(() => add('reminder', 'Pay ' + n, d + 'T09:00|monthly')), r => `${peso(r.amount)}, due ${r.due}`],
  Medicine: ['medicine', [T, H], (n, t) => add('medicine', n).then(() => add('reminder', 'Take ' + n, nextAt(t) + '|daily')), () => 'Daily reminder', r =>
    [button(rows('check').some(c => c.text === 'med:' + r.text && c.due === today()) ? 'Taken today' : 'Mark taken', () => act(add('check', 'med:' + r.text, today())), 'ghost')]],
  Habits: ['habit', [T], n => add('habit', n), r => `${streak(r.text)} day streak`, r => [button('Did it today', () => rows('check').some(c => c.text === r.text && c.due === today()) ? toast('Already counted.') : act(add('check', r.text, today())))]],
  Chores: ['chore', [T, D, ['Every how many days', {type: 'number', min: 1}]], (n, d, e) => add('chore', n, d, +e), r => `Next ${r.due}, every ${r.amount} days`,
    r => [button('Done', () => act(send('PUT', 'items/' + r.id, {kind: 'chore', text: r.text, due: later(today(), r.amount || 7), amount: r.amount})))]],
  Dates: ['date', [T, D], (n, d) => add('date', n, d), r => `${r.due}, in ${yearly(r.due)} days`],
  'Where is it': ['place', [['Item', {}], ['Where', {}]], (i, w) => add('place', `${i}: ${w}`), r => r.created],
  'Owed to me': ['owed', [T, N], (n, a) => add('owed', n, '', +a), r => peso(r.amount), r => [check(r)]],
  'I owe': ['owe', [T, N], (n, a) => add('owe', n, '', +a), r => peso(r.amount), r => [check(r)]],
  Packing: ['packing', [['List, e.g. School', {}], ['Item', {}]], (l, i) => add('packing', `${l}: ${i}`), () => '', r => {
    const box = el('input', {type: 'checkbox', 'aria-label': 'Packed ' + r.text}); box.checked = local('packed', '[]').includes(r.id);
    box.onchange = () => store.set('packed', JSON.stringify(box.checked ? [...local('packed', '[]'), r.id] : local('packed', '[]').filter(i => i !== r.id))); return [box]; }],
  Journal: ['journal', [['How was your day?', {maxlength: 480}]], n => add('journal', n, today()), r => r.due]
};
let section = 'Groceries';
const tabs = (names, current, pickTab) => el('div', {class: 'tabs'}, names.map(n => button(n, () => { pickTab(n); render(); }, n === current ? '' : 'ghost')));
VIEWS.life = () => {
  const [kind, specs, save, info, actions] = LISTS[section];
  const extra = section === 'Groceries' ? button('Suggest meals', () => ask('Meals on a budget', [N], b => { go('talk'); say(`Suggest meals for today within ₱${b}, with a short grocery list.`); return Promise.resolve(); }), 'ghost') : null;
  return [head('Daily life', extra, button('Add', () => ask('Add to ' + section, specs, save))), tabs(Object.keys(LISTS), section, n => section = n),
    card('', section, rows(kind).length ? rows(kind).map(r => line(r, info(r), actions?.(r))) : empty('Nothing here yet.'))];
};

function conflicts() {
  return rows('reminder').filter(r => r.due.includes('T')).flatMap(r => {
    const when = new Date(r.due.split('|')[0]), name = when.toLocaleDateString('en', {weekday: 'short'}), mins = when.getHours() * 60 + when.getMinutes();
    return rows('class').filter(c => { const [d, t] = c.due.split(' '), [h, m] = t.split(':'); return d === name && Math.abs(h * 60 + +m - mins) < 60; })
      .map(c => `${r.text} is close to your ${c.text} class (${c.due})`);
  });
}
let timer, left = 0;
function focus() {
  const task = field('Task', {options: rows('task').length ? rows('task').map(r => meta(r).title) : ['Focus']}), minutes = field('Minutes', {type: 'number', min: 1, max: 180}, 25);
  modal('Focus timer', [task, minutes], () => {
    clearInterval(timer); const total = +val(minutes) || 25, name = val(task), end = Date.now() + total * 60000;
    timer = setInterval(() => { left = Math.max(0, Math.round((end - Date.now()) / 1000)); document.title = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')} Huni`;
      if (!left) { clearInterval(timer); document.title = 'Huni'; notify('Focus done: ' + name); act(add('focus', name, today(), total)); } }, 1000);
    toast('Timer started. Time shows in the window title.');
  }, 'Start');
}
let cardAt = 0, flipped = false;
function flashcards() {
  const cards = rows('card'), c = cards[cardAt % (cards.length || 1)], score = local('score', '[0,0]');
  const next = ok => () => { store.set('score', JSON.stringify([score[0] + ok, score[1] + 1])); cardAt++; flipped = false; render(); };
  return card('', `Flashcards (score ${score[0]}/${score[1]})`, c ? [el('button', {class: 'flash', onclick: () => { flipped = !flipped; render(); }}, c.text.split('|')[flipped ? 1 : 0] || ''),
    el('div', {class: 'actions'}, button('I knew it', next(1)), button('Not yet', next(0), 'ghost'), button('Delete', () => remove(c), 'ghost'))] : empty('No cards yet.'),
    button('Add card', () => ask('New card', [['Question', {}], ['Answer', {}]], (q, a) => add('card', `${q}|${a}`)), 'ghost'));
}
function task(title) { return rows('task').find(r => meta(r).title === title); }
const planView = VIEWS.plan;
VIEWS.plan = () => {
  const titles = rows('task').map(r => meta(r).title);
  const subtask = () => ask('Add subtask', [['Task', {options: titles}], ['Step', {}]], (t, s) => add('sub', s, '', task(t).id));
  const studyPlan = () => ask('Study plan', [['Subject', {}], ['Exam date', {type: 'date'}]], (s, d) => Promise.all([7, 4, 2, 1].map(n => later(d, -n)).filter(x => x >= today()).map(x => add('reminder', 'Review ' + s, x + 'T19:00'))));
  const photo = () => pick('image/*', async f => { toast('Reading the schedule...'); const r = await api('schedule', {method: 'POST', body: f}); toast(`Added ${r.saved} classes. Please check them.`); await refresh(); });
  const repeating = () => ask('Recurring task', [T, ['Repeat', {options: ['daily', 'weekly', 'monthly']}], D], (n, r, d) => add('task', `[normal] #${r} ${n}`, d));
  const focused = {}; rows('focus').forEach(f => focused[f.text] = (focused[f.text] || 0) + f.amount);
  return [...planView(), el('div', {class: 'actions'}, button('Focus timer', focus), button('Recurring task', repeating, 'ghost'), button('Add subtask', () => titles.length ? subtask() : toast('Add a task first.'), 'ghost'),
      button('Study plan', studyPlan, 'ghost'), button('Schedule from photo', photo, 'ghost')), el('p'),
    el('div', {class: 'grid'},
      card('s4', 'Subtasks', rows('task').filter(t => rows('sub').some(s => s.amount === t.id)).map(t => [el('b', {}, meta(t).title), rows('sub').filter(s => s.amount === t.id).map(s => line(s, '', check(s)))])),
      card('s4', 'Conflicts', conflicts().length ? conflicts().map(empty) : empty('No clashes found.')),
      card('s4', 'Focus minutes', donut(Object.entries(focused).slice(-5), String, 'min'))), flashcards()];
};

// Voice and personality
function watch(stream, rec) {
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!Context) return;
  const audio = new Context(), meter = audio.createAnalyser(), samples = new Uint8Array(meter.fftSize), start = Date.now();
  audio.createMediaStreamSource(stream).connect(meter);
  let heard = false, quietSince = Date.now();
  const tick = setInterval(() => {
    if (rec.state !== 'recording') { clearInterval(tick); return audio.close(); }
    meter.getByteTimeDomainData(samples);
    if (samples.some(v => Math.abs(v - 128) > 8)) { heard = true; quietSince = Date.now(); }
    if ((heard && Date.now() - quietSince > 1500) || Date.now() - start > (heard ? 20000 : 8000)) { rec.silent = !heard; rec.stop(); }
  }, 100);
}
player.onplay = () => document.body.classList.add('singing');
player.onpause = () => document.body.classList.remove('singing');
player.onended = () => { document.body.classList.remove('singing'); if (store.get('handsfree') === 'on' && view === 'talk') mic(); };
let wake;
function listenForWake() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  wake?.abort(); wake = null;
  if (!Recognition || store.get('wake') !== 'on') return;
  wake = new Recognition(); wake.continuous = true; wake.lang = 'en-PH';
  wake.onresult = e => { const heard = e.results[e.results.length - 1][0].transcript; if (/(hey|hi) (huni|hooney|honey|uni)/i.test(heard) && state === 'idle' && player.paused !== false) { go('talk'); mic(); } };
  const current = wake;
  wake.onerror = e => { if (e.error === 'not-allowed') current.blocked = true; };
  wake.onend = () => setTimeout(() => { if (wake === current && !current.blocked) current.start(); }, 1000);
  wake.start();
}
function briefing() {
  const night = new Date().getHours() >= 17, date = night ? later(today(), 1) : today();
  const name = new Date(date + 'T12:00').toLocaleDateString('en', {weekday: 'short'});
  const list = (label, items) => items.length ? `${label}: ${items.join(', ')}. ` : '';
  const text = (night ? 'Good evening. Here is tomorrow. ' : 'Good morning. Here is today. ')
    + list('Classes', rows('class').filter(c => c.due.startsWith(name)).map(c => c.text))
    + list('Deadlines', [...rows('task'), ...rows('reminder')].filter(r => r.due.startsWith(date)).map(r => meta(r).title))
    + list('Bills', rows('bill').filter(b => b.due.slice(8) === date.slice(8)).map(b => b.text))
    + list('Chores', rows('chore').filter(c => c.due && c.due <= date).map(c => c.text))
    + list('Coming up', rows('date').filter(d => yearly(d.due) <= 7).map(d => `${d.text} in ${yearly(d.due)} days`));
  chat.push(['huni', text]); render(); speak(text);
}
const talkView = VIEWS.talk;
VIEWS.talk = () => {
  const view_ = talkView(), hour = new Date().getHours();
  if (hour >= 22 || hour < 5) view_.classList.add('sleepy');
  view_.append(el('div', {class: 'actions'}, button('Briefing', briefing, 'ghost'),
    button('Commute check', () => say('Check the weather now and tell me if I should bring an umbrella for my commute.'), 'ghost')));
  return view_;
};
const settingsBase = VIEWS.settings;
VIEWS.settings = () => [...settingsBase(), card('', 'Hands-free', [['handsfree', 'Keep listening after replies'], ['wake', 'Wake phrase "Hey Huni"']].map(([key, label]) =>
  el('div', {class: 'row'}, el('span', {}, label), button(store.get(key) === 'on' ? 'On' : 'Off', () => { store.set(key, store.get(key) === 'on' ? 'off' : 'on'); listenForWake(); render(); }, 'ghost'))))];
NAMES.life = 'Life'; ICONS.life = 'M12 21s-8-5-8-11a4 4 0 0 1 8-1 4 4 0 0 1 8 1c0 6-8 11-8 11z';
document.querySelector('nav').insertBefore(el('button', {'data-view': 'life', onclick: () => go('life')}, icon('life'), 'Life'), document.querySelector('[data-view=plan]'));
listenForWake(); render();
