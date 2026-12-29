const $ = id => document.getElementById(id);
const scope = k => ['theme', 'size', 'sound'].includes(k) ? 'huni-' + k : `huni-${sessionStorage.getItem('huni-user') || 'guest'}-${k}`;
const store = {get: k => { try { return localStorage.getItem(scope(k)) || ''; } catch { return ''; } },
  set: (k, v) => { try { localStorage.setItem(scope(k), v); } catch {} }};
const ICONS = {talk: 'M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3',
  today: 'M4 4h7v7H4zM13 4h7v4h-7zM13 11h7v9h-7zM4 14h7v6H4z', tasks: 'M9 6h11M9 12h11M9 18h11M3 6l1 1 2-2M3 12l1 1 2-2',
  money: 'M3 7h16v13H3zM3 7l13-4v4M15 13h4', notes: 'M6 3h9l4 4v14H6zM9 12h7M9 16h7', settings: 'M4 7h10M18 7h2M4 17h4M12 17h8M16 4v6M10 14v6'};
const NAMES = {talk: 'Talk', today: 'Today', tasks: 'To-do', money: 'Spending', notes: 'Notes', settings: 'Settings'};
const COLORS = ['#6B46C1', '#FFA62B', '#4FA36B', '#FF8FAB', '#4A90D9'];
let filter = {q: '', type: 'all', from: '', to: ''}, month = new Date(), tab = 'General', code = sessionStorage.getItem('huni-token') || '', view = 'talk', state = 'idle', recorder, data = {}, chat = JSON.parse(store.get('chat') || '[]'), query = '';
// el('div', {class: 'x'}, child, 'text'): text is never parsed as HTML
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) key.startsWith('on') ? node[key] = value : node.setAttribute(key, value);
  node.append(...children.flat().filter(c => c !== null && c !== undefined));
  return node;
}
function icon(name) {
  const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg'), path = document.createElementNS(ns, 'path');
  svg.setAttribute('class', 'i'); svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('aria-hidden', 'true');
  path.setAttribute('d', ICONS[name]); svg.append(path);
  return svg;
}
function toast(text) { $('toast').textContent = text; clearTimeout(toast.timer); toast.timer = setTimeout(() => $('toast').textContent = '', 5000); }
function modal(title, fields, done, yes = 'Continue') {
  $('mtitle').textContent = title; $('mbody').replaceChildren(...fields); $('myes').textContent = yes;
  $('myes').className = yes === 'Delete' ? 'danger' : ''; $('modal').returnValue = 'no';
  $('modal').onclose = () => { if ($('modal').returnValue === 'yes') Promise.resolve(done()).catch(e => toast(e.message)); };
  $('modal').showModal();
}
function login() { sessionStorage.removeItem('huni-token'); location.reload(); }
async function api(path, options = {}) {
  const response = await fetch('/api/' + path, {...options, headers: {'X-Code': encodeURIComponent(code), ...options.headers}});
  if (response.status === 401) login();
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Something went wrong');
  return body;
}
const send = (method, path, body) => api(path, {method, headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body || {})});
async function refresh() { data = await api('items'); render(); }
const act = promise => promise.then(refresh).catch(e => toast(e.message));

const rows = kind => data[kind] || [];
const day = d => new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const peso = n => '₱' + Number(n).toLocaleString('en-PH', {maximumFractionDigits: 2});
const sum = list => list.reduce((total, r) => total + r.amount, 0);
const card = (cls, title, ...body) => el('section', {class: 'card ' + cls}, title ? el('h2', {}, title) : null, ...body);
const empty = text => el('p', {}, text);
const button = (label, onclick, cls = '') => el('button', {onclick, class: cls, type: 'button'}, label);
const meta = r => {
  const priority = (r.text.match(/^\[(\w+)\]/) || [])[1] || 'normal';
  return {priority, doing: r.text.includes('#doing '), title: r.text.replace(/^\[\w+\]\s*/, '').replace('#doing ', '')};
};
const dateOf = r => /^\d{4}/.test(r.due) ? r.due.slice(0, 10) : r.created;
const field = (label, props, value) => { const input = el(props.options ? 'select' : 'input', {'aria-label': label, ...(props.options ? {} : props)},
  (props.options || []).map(o => el('option', {}, o))); if (value !== undefined && value !== '') input.value = value; return el('label', {}, label, input); };
const val = label => label.querySelector('input,select').value;

function form(kind, row, preset = '', name = '') {
  const m = row ? meta(row) : {priority: 'normal', title: ''};
  const title = field('Details', {maxlength: 480, required: ''}, m.title || row?.text || name), fields = [title];
  let extra, amount, category, start;
  if (kind === 'task') fields.push(category = field('Priority', {options: ['urgent', 'normal', 'low']}, m.priority), extra = field('Deadline', {type: 'date'}, row?.due.slice(0, 10) || preset), start = field('Start', {type: 'date'}, row?.created || preset || day(new Date())));
  if (kind === 'reminder') fields.push(extra = field('Date and time', {type: 'datetime-local'}, row?.due.split('|')[0] || (preset && preset + 'T09:00')));
  if (kind === 'expense') {
    const [cat, ...rest] = (row?.text || '').split(': ');
    if (row && rest.length) title.querySelector('input').value = rest.join(': ');
    fields.push(amount = field('Amount', {type: 'number', min: 0, step: '0.01', required: ''}, row?.amount),
      category = field('Category', {options: ['food', 'fare', 'school', 'other']}, rest.length ? cat : 'other'),
      extra = field('Date', {type: 'date'}, row?.due || day(new Date())));
  }
  modal((row ? 'Edit ' : 'Add ') + kind, fields, () => {
    let text = val(title).trim(), due = extra ? val(extra) : row?.due || (kind === 'note' ? day(new Date()) : '');
    if (!text) return toast('Details are required.');
    if (kind === 'task') text = `[${val(category)}] ${m.doing ? '#doing ' : ''}${text}`;
    if (kind === 'expense') text = `${val(category)}: ${text}`;
    if (kind === 'reminder' && due && row?.due.includes('|')) due += '|' + row.due.split('|')[1];
    const item = {kind, text, due, start: start ? val(start) : '', amount: amount ? Number(val(amount)) : row?.amount || 0};
    const save = () => act(send(row ? 'PUT' : 'POST', row ? 'items/' + row.id : 'items', item).then(() => toast('Saved.')));
    if (row) setTimeout(() => modal('Save these changes?', [empty(text)], save, 'Update')); else return save();
  }, row ? 'Next' : 'Add');
}
const remove = r => modal('Delete this?', [empty(meta(r).title)], () => act(api('items/' + r.id, {method: 'DELETE'}).then(offerUndo)), 'Delete');
const edits = (kind, r) => [button('Edit', () => form(kind, r), 'ghost'), button('Delete', () => remove(r), 'ghost')];
const list = (kind, items) => items.length ? items.map(r => el('div', {class: 'row'},
  el('span', {}, r.text, el('small', {}, [dateOf(r), r.amount ? peso(r.amount) : ''].join('  '))), el('div', {class: 'actions'}, edits(kind, r)))) : empty('Nothing here yet.');

function donut(entries, format = String, label = 'total') {
  const total = entries.reduce((s, e) => s + e[1], 0);
  let at = 0;
  const stops = entries.map((e, i) => `${COLORS[i % 5]} ${at}% ${at += total ? e[1] / total * 100 : 0}%`);
  return el('div', {class: 'chart'},
    el('div', {class: 'donut', style: `background:${total ? `conic-gradient(${stops})` : 'var(--line)'}`}, el('b', {}, format(total) + ' ' + label)),
    el('div', {class: 'legend'}, entries.map((e, i) => el('div', {}, el('i', {class: 'dot', style: 'background:' + COLORS[i % 5]}),
      el('span', {}, e[0]), el('b', {}, format(e[1]))))));
}
function week(expenses) {
  const days = [...Array(7)].map((_, i) => new Date(Date.now() - (6 - i) * 864e5));
  const totals = days.map(d => sum(expenses.filter(r => r.due === day(d)))), top = Math.max(...totals, 1);
  return [el('p', {}, `Total ${peso(totals.reduce((a, b) => a + b))}, daily average ${peso(totals.reduce((a, b) => a + b) / 7)}`),
    el('div', {class: 'bars'}, days.map((d, i) => el('div', {}, peso(totals[i]), el('i', {style: `height:${totals[i] / top * 140 + 4}px`}),
      d.toLocaleDateString('en', {weekday: 'short'}))))];
}
const byCategory = expenses => donut(['food', 'fare', 'school', 'other'].map(c => [c,
  sum(expenses.filter(r => (r.text.includes(':') ? r.text.split(':')[0] : 'other') === c))]), peso, 'spent');

const TYPES = ['task', 'reminder', 'expense', 'note'];
function everything() {
  return TYPES.flatMap(kind => rows(kind).map(r => ({...r, kind}))).filter(r => {
    const d = dateOf(r);
    return (filter.type === 'all' || r.kind === filter.type) && r.text.toLowerCase().includes(filter.q.toLowerCase())
      && (!filter.from || d >= filter.from) && (!filter.to || d <= filter.to);
  });
}
function calendar(items) {
  const year = month.getFullYear(), m = month.getMonth(), move = n => () => { month = new Date(year, m + n, 1); render(); };
  const cells = [...Array(new Date(year, m, 1).getDay())].map(() => el('div'));
  for (let n = 1; n <= new Date(year, m + 1, 0).getDate(); n++) {
    const date = new Date(year, m, n), key = day(date), name = date.toLocaleDateString('en', {weekday: 'short'});
    const found = items.flatMap(r => [
      r.kind === 'task' && r.due && key >= r.created && r.created && key < r.due.slice(0, 10) ? {kind: 'note', text: (key === r.created ? 'Start: ' : '') + meta(r).title} : null,
      dateOf(r) === key ? {kind: r.kind, text: (r.kind === 'task' && r.due ? 'Due: ' : '') + meta(r).title} : null]).filter(Boolean)
      .concat(rows('class').filter(c => c.due.startsWith(name)).map(c => ({kind: 'task', text: c.text})));
    cells.push(el('div', {class: 'day' + (key === day(new Date()) ? ' today' : ''), tabindex: 0,
      onclick: () => (modal(date.toDateString(), found.length ? found.map(f => empty(`${f.kind}: ${f.text}`)) : [empty('Nothing on this day.')], () => {}, 'Close'), $('mbody').append(el('div', {class: 'actions'}, ['task', 'reminder'].map(k => button('Add ' + k, () => { $('modal').close?.(); form(k, null, key); })))))},
      n, found.slice(0, 3).map(f => el('span', {class: 'tag ' + f.kind}, f.text))));
  }
  return [el('div', {class: 'head'}, el('h2', {}, month.toLocaleDateString('en', {month: 'long', year: 'numeric'})),
    button('Previous', move(-1), 'ghost'), button('Next', move(1), 'ghost')),
    el('div', {class: 'cal'}, ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map(d => el('b', {}, d)), cells)];
}
const head = (title, ...tools) => el('div', {class: 'head'}, el('h1', {}, title), ...tools);
const undo = () => button('Undo', () => act(send('POST', 'undo')), 'ghost');

const VIEWS = {
  talk() {
    const hour = new Date().getHours(), greet = hour < 12 ? 'Magandang umaga' : hour < 18 ? 'Magandang hapon' : 'Magandang gabi';
    const input = el('input', {placeholder: 'Type a message', maxlength: 2000, 'aria-label': 'Message', onkeydown: e => { if (e.key === 'Enter') say(input.value); }});
    return el('div', {class: 'talk' + (chat.length ? ' chatting' : '')}, el('h1', {}, greet),
      el('p', {}, {idle: 'Tap the bird and speak.', listening: 'Listening... tap again to stop.', thinking: 'Thinking...'}[state]),
      el('div', {class: 'orb'}, el('canvas', {id: 'ring', width: 400, height: 400}), el('button', {onclick: mic, 'aria-label': 'Talk to Huni'}, el('img', {src: 'logo.png', alt: ''}))),
      el('div', {class: 'log'}, chat.map(([who, text]) => el('div', {class: 'msg ' + who}, text))),
      chat.length ? null : el('div', {class: 'actions'}, ['What is due this week?', 'Remind me tomorrow at 9 to review', 'I spent 50 on fare', 'Quiz me', 'Start a mock defense for my capstone, one question at a time'].map(t => button(t, () => say(t), 'ghost'))),
      el('div', {class: 'bar'}, input, button('Send', () => say(input.value))));
  },
  today() {
    const body = el('div');
    const fill = () => {
      const items = everything(), of = k => items.filter(r => r.kind === k);
      body.replaceChildren(
        el('div', {class: 'grid'}, [['open tasks', of('task').length], ['reminders', of('reminder').length], ['spent', peso(sum(of('expense')))], ['notes', of('note').length]]
          .map(([label, n]) => card('s3', '', el('span', {class: 'big'}, String(n)), label))),
        el('div', {class: 'grid'}, card('s8', '', calendar(items)), card('s4', 'What you have', donut(TYPES.map(k => [k, of(k).length]), String, 'items'))),
        el('div', {class: 'grid'}, card('s7', 'Spending this week', week(of('expense'))), card('s5', 'By category', byCategory(of('expense')))),
        card('', `Results (${items.length})`, items.length ? items.slice(0, 30).map(r => el('div', {class: 'row'}, el('span', {}, meta(r).title, el('small', {}, `${r.kind}  ${dateOf(r)}`)))) : empty('No matches.')));
    };
    const control = (key, props) => { const f = field(key, props, filter[key]); f.firstChild.textContent = key === 'q' ? '' : key + ' ';
      f.querySelector('input,select').oninput = e => { filter[key] = e.target.value; fill(); }; return f; };
    const search = el('input', {type: 'search', placeholder: 'Search everything', 'aria-label': 'Search everything', value: filter.q,
      oninput: e => { filter.q = e.target.value; fill(); }});
    fill();
    return [head('Overview', search, control('type', {options: ['all', ...TYPES]}), control('from', {type: 'date'}), control('to', {type: 'date'}),
      button('Clear', () => { filter = {q: '', type: 'all', from: '', to: ''}; render(); }, 'ghost')), body];
  },
  tasks() {
    const open = rows('task'), done = rows('done');
    const move = (r, doing) => { const m = meta(r); return act(send('PUT', 'items/' + r.id, {kind: 'task', text: `[${m.priority}] ${doing ? '#doing ' : ''}${m.title}`, due: r.due, amount: r.amount})); };
    const item = (r, column) => { const m = meta(r); return el('div', {class: 'task', draggable: 'true', 'data-id': r.id}, el('span', {class: 'tag ' + m.priority}, m.priority), el('p', {}, m.title),
      el('small', {}, r.due ? 'Due ' + r.due.slice(0, 10) : 'No deadline'), el('div', {class: 'actions'},
        column === 'To do' ? button('Start', () => move(r, true)) : null,
        column === 'Done' ? button('Reopen', () => act(send('POST', `items/${r.id}/reopen`)), 'ghost') : button('Done', () => act(send('POST', `items/${r.id}/done`))),
        edits('task', r))); };
    const columns = [['To do', open.filter(r => !meta(r).doing)], ['In progress', open.filter(r => meta(r).doing)], ['Done', done]];
    return [head('Tasks', undo(), button('Add reminder', () => form('reminder'), 'ghost'), button('Add task', () => form('task'))),
      el('div', {class: 'grid'}, card('s8', '', el('div', {class: 'board'}, columns.map(([name, items]) =>
        el('div', {class: 'col', 'data-col': name}, el('h2', {}, `${name} (${items.length})`), items.map(r => item(r, name)))))),
        el('div', {class: 's4'}, card('', 'Task progress', donut(columns.map(([n, i]) => [n, i.length]), String, 'tasks')),
          el('p'), card('', 'Priority', donut(['urgent', 'normal', 'low'].map(p => [p, open.filter(r => meta(r).priority === p).length]), String, 'open')))),
      card('', 'Reminders', list('reminder', rows('reminder')))];
  },
  money() {
    const all = rows('expense'), now = all.filter(r => r.due.startsWith(day(new Date()).slice(0, 7)));
    return [head('Spending', undo(), button('Add expense', () => form('expense'))),
      el('div', {class: 'grid'}, card('s8', 'Daily spending', week(all)), card('s4', 'Category breakdown', byCategory(now))),
      card('', 'Latest transactions', list('expense', [...all].sort((a, b) => b.due.localeCompare(a.due))))];
  },
  notes() {
    const notes = rows('note'), recent = notes.filter(r => dateOf(r) >= day(new Date(Date.now() - 6 * 864e5))).length;
    return [head('Notes', undo(), button('Add note', () => form('note'))), el('div', {class: 'grid'}, card('s8', 'All notes', list('note', notes)),
      card('s4', 'Activity', donut([['this week', recent], ['older', notes.length - recent]], String, 'notes')))];
  },
  settings() {
    const choose = (label, hint, key, options) => {
      const select = el('select', {'aria-label': label, onchange: () => { store.set(key, select.value); look(); }}, options.map(o => el('option', {}, o)));
      select.value = store.get(key) || options[0];
      return el('div', {class: 'row'}, el('span', {}, label, el('small', {}, hint)), select);
    };
    const action = (label, hint, text, run) => el('div', {class: 'row'}, el('span', {}, label, el('small', {}, hint)), button(text, run, 'ghost'));
    const panels = {
      General: () => [choose('Theme', 'Colors of the app', 'theme', ['light', 'dark']), choose('Text size', 'Bigger is easier to read', 'size', ['15px', '18px', '21px'])],
      Voice: () => [choose('Spoken replies', 'Huni reads answers aloud', 'speak', ['on', 'off'])],
      Account: () => [action('Notifications', 'Reminder alerts', 'Allow', () => window.Notification?.requestPermission()), action('Account', sessionStorage.getItem('huni-user'), 'Sign out', () => signOut())]
    };
    return [head('Settings'), el('div', {class: 'tabs'}, Object.keys(panels).map(n => button(n, () => { tab = n; render(); }, n === tab ? '' : 'ghost'))),
      el('div', {class: 'grid'}, card('s7', tab, panels[tab]()), card('s5', 'Your data', donut([...TYPES, 'class'].map(k => [k, rows(k).length]), String, 'saved')))];
  }
};
function look() {
  document.documentElement.dataset.theme = store.get('theme') || 'light';
  document.body.style.fontSize = store.get('size') || '15px';
}
function render() {
  $('view').replaceChildren(...[VIEWS[view]()].flat());
  document.querySelectorAll('nav button').forEach(b => b.dataset.view === view ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
}
function go(next) { view = next; $('view').style.animation = 'none'; void $('view').offsetWidth; $('view').style.animation = ''; render(); }
function setState(next) { state = next; if (view === 'talk') render(); }
async function talk(request) {
  setState('thinking');
  try {
    const {you, reply} = await request();
    chat.push(['you', you], ['huni', reply]); store.set('chat', JSON.stringify(chat.slice(-100)));
    state = 'idle';
    await refresh();
    window.scrollTo({top: document.body.scrollHeight, behavior: 'smooth'});
    speak(reply);
  } catch (error) { setState('idle'); toast(error.message); }
}
function say(text) { if (text.trim() && state === 'idle') talk(() => send('POST', 'chat', {text: text.trim()})); }
async function mic() {
  if (state === 'listening') return recorder.stop();
  if (state !== 'idle') return;
  player.pause();
  try {
    const stream = await navigator.mediaDevices.getUserMedia({audio: true}), chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = e => chunks.push(e.data);
    recorder.onstop = () => {
      stream.getTracks().forEach(t => t.stop());
      if (recorder.silent) return setState('idle');
      const audio = new Blob(chunks, {type: recorder.mimeType});
      talk(() => api('voice', {method: 'POST', headers: {'Content-Type': audio.type}, body: audio}));
    };
    recorder.start(); watch(stream, recorder);
    setState('listening');
  } catch { toast('Microphone is blocked. It needs HTTPS or localhost.'); }
}
const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
function draw(time) {
  const ctx = $('ring')?.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, 400, 400);
    const power = {idle: 7, listening: 28, thinking: 16}[state], t = still ? 0 : time / (state === 'idle' ? 900 : 220);
    COLORS.slice(0, 3).forEach((color, k) => {
      ctx.beginPath(); ctx.strokeStyle = color; ctx.lineWidth = 3;
      for (let i = 0; i <= 120; i++) {
        const a = i / 120 * Math.PI * 2, r = 135 + k * 12 + Math.sin(a * (5 + k) + t * (k % 2 ? -1 : 1)) * power;
        ctx.lineTo(200 + r * Math.cos(a), 200 + r * Math.sin(a));
      }
      ctx.stroke();
    });
  }
  window.requestAnimationFrame?.(draw);
}
async function ring() {
  if (!code) return;
  const due = await send('POST', 'due').catch(() => []);
  for (const text of due) {
    notify('Reminder: ' + text);
  }
  if (due.length) refresh().catch(() => {});
}
for (const name of Object.keys(NAMES))
  document.querySelector('nav').append(el('button', {'data-view': name, onclick: () => go(name)}, icon(name), NAMES[name]));
look(); render(); draw(0);
if (code) refresh().catch(e => toast(e.message));
setInterval(ring, 30000);
