// Easier daily-life features, menu, and the welcome / sign-in flow
const week7 = () => [...Array(7)].map((_, i) => later(today(), i - 6));
const dots = key => el('div', {class: 'dots'}, week7().map(d => el('i', {class: rows('check').some(c => c.text === key && c.due === d) ? 'on' : '', title: d})));
const put = (r, kind, change) => send('PUT', 'items/' + r.id, {kind, text: r.text, due: r.due, amount: r.amount, ...change});

LISTS.Groceries = ['grocery', [T, ['Quantity', {type: 'number', min: 1, value: 1}], ['Price each', {type: 'number', min: 0, value: 0}]],
  (n, q, p) => add('grocery', `${n} x${q}`, '', q * p), r => peso(r.amount),
  r => [button('Bought', () => act(add('expense', 'food: ' + r.text, today(), r.amount).then(() => send('POST', `items/${r.id}/done`))))]];
LISTS.Bills[4] = r => [button('Paid', () => modal('Mark as paid?', [empty(`${r.text} ${peso(r.amount)}`)], () => {
  const next = new Date(r.due + 'T12:00'); next.setMonth(next.getMonth() + 1);
  return act(add('expense', 'other: ' + r.text, today(), r.amount).then(() => put(r, 'bill', {due: day(next)})));
}, 'Paid'))];
LISTS.Medicine = ['medicine', [T, ['Dose', {}], H], (n, d, t) => add('medicine', `${n} (${d})`).then(() => add('reminder', `Take ${n} (${d})`, nextAt(t) + '|daily')),
  () => 'Last 7 days', r => [dots('med:' + r.text), button('Taken', () => rows('check').some(c => c.text === 'med:' + r.text && c.due === today()) ? toast('Already marked.') : act(add('check', 'med:' + r.text, today())))]];
const habitActions = LISTS.Habits[4];
LISTS.Habits[4] = r => [dots(r.text), ...habitActions(r)];
for (const name of ['Owed to me', 'I owe']) {
  const kind = LISTS[name][0];
  LISTS[name][4] = r => [button('Pay part', () => ask('Part payment', [N], paid => +paid >= r.amount ? send('POST', `items/${r.id}/done`) : put(r, kind, {amount: r.amount - paid}))), check(r)];
}
LISTS.Chores[3] = r => (r.due < today() ? 'Overdue' : r.due === today() ? 'Due today' : 'Next ' + r.due) + `, every ${r.amount} days`;
LISTS.Dates = ['date', [T, D, ['Gift or plan', {}]], (n, d, g) => add('date', `${n}: ${g}`, d), r => `${r.due}, in ${yearly(r.due)} days`];
LISTS.Journal = ['journal', [['Mood', {options: ['happy', 'okay', 'tired', 'sad']}], ['How was your day?', {maxlength: 400}]], (m, n) => add('journal', `[${m}] ${n}`, today()), r => r.due];

const PHRASES = {Groceries: 'add rice to my grocery list', Bills: 'add my internet bill', 'Where is it': 'nasa drawer ang susi', 'I owe': 'I owe Ana 100'};
const lifeView = VIEWS.life;
VIEWS.life = () => {
  const out = lifeView(), panel = out[2];
  if (section === 'Groceries') panel.append(el('h2', {}, 'Estimated total: ' + peso(sum(rows('grocery')))));
  if (section === 'Packing') panel.append(button('Uncheck all', () => { store.set('packed', '[]'); render(); }, 'ghost'));
  if (section === 'Where is it') panel.querySelector('h2').after(el('input', {type: 'search', placeholder: 'Search your things', 'aria-label': 'Search your things',
    oninput: e => panel.querySelectorAll('.row').forEach(row => row.hidden = !row.textContent.toLowerCase().includes(e.target.value.toLowerCase()))}));
  if (!rows(LISTS[section][0]).length && PHRASES[section]) panel.append(empty(`Try saying: "${PHRASES[section]}"`));
  return out;
};
const todayView = VIEWS.today;
VIEWS.today = () => {
  const due = [...rows('bill').filter(b => b.due <= today()).map(b => `Bill: ${b.text}`), ...rows('chore').filter(c => c.due && c.due <= today()).map(c => `Chore: ${c.text}`),
    ...rows('medicine').filter(m => !rows('check').some(c => c.text === 'med:' + m.text && c.due === today())).map(m => `Medicine: ${m.text}`)];
  const out = todayView();
  out.splice(1, 0, card('due', 'Due today', due.length ? due.map(empty) : empty('All clear.')));
  return out;
};
function offerUndo() {
  toast('Deleted. ');
  $('toast').append(button('Undo', () => { $('toast').textContent = ''; act(send('POST', 'undo')); }, 'ghost'));
}

NAMES.more = 'More'; ICONS.more = 'M5 12h.01M12 12h.01M19 12h.01'; ICONS.add = 'M12 5v14M5 12h14';
VIEWS.more = () => [head('More'), el('div', {class: 'grid'}, ['notes', 'life', 'plan', 'settings'].map(v =>
  el('button', {class: 'card tile s3', onclick: () => go(v)}, icon(v), NAMES[v])))];
document.querySelector('nav').append(el('button', {'data-view': 'more', onclick: () => go('more')}, icon('more'), 'More'));
const quick = el('button', {id: 'quick', 'aria-label': 'Quick add', onclick: () => {
  const pickType = field('What to add', {options: ['task', 'expense', 'grocery', 'reminder', 'note']});
  modal('Quick add', [pickType], () => { const kind = val(pickType); setTimeout(() => kind === 'grocery' ? ask('Add grocery', LISTS.Groceries[1], LISTS.Groceries[2]) : form(kind)); }, 'Next');
}}, icon('add'));

async function signOut() {
  await send('POST', 'logout').catch(() => {});
  if (sessionStorage.getItem('huni-user') === 'guest') Object.keys(localStorage).filter(k => k.startsWith('huni-guest-')).forEach(k => localStorage.removeItem(k));
  login();
}
const CAPTIONS = [['Just say it', 'Huni turns your voice into reminders and lists.'], ['Your day in one place', 'Tasks, bills and spending together.'], ['A friend that chirps', 'Gentle reminders, in English or Filipino.']];
let slide = 0, slider;
async function enter(path, body) {
  try {
    const session = await send('POST', path, body);
    sessionStorage.setItem('huni-token', session.token); sessionStorage.setItem('huni-user', session.user);
    location.reload();
  } catch (e) { toast(e.message); }
}
const guestButton = () => button('Continue as guest', () => enter('guest'), 'ghost guest');
function authForm(page) {
  const input = (label, type, auto) => field(label, {type, required: '', maxlength: 100, autocomplete: auto});
  const signup = page === 'signup', user = input('Username', 'text', 'username'), pass = input('Password', 'password', signup ? 'new-password' : 'current-password');
  const again = signup ? input('Repeat password', 'password', 'new-password') : null;
  const invite = signup ? input('Invite code', 'password', 'off') : null;
  if (invite) { invite.classList.add('invite'); invite.querySelector('input').required = false; }
  const show = el('input', {type: 'checkbox', onchange: () => [pass, again].forEach(f => f && (f.querySelector('input').type = show.checked ? 'text' : 'password'))});
  const submit = () => {
    if (again && val(pass) !== val(again)) return toast('Passwords do not match.');
    enter(page, {username: val(user).trim().toLowerCase(), password: val(pass), invite: invite ? val(invite).trim() : ''});
  };
  return el('div', {class: 'pane ' + page, onkeydown: e => { if (e.key === 'Enter' && e.target.tagName === 'INPUT') submit(); }},
    el('div', {class: 'form'}, el('img', {src: 'logo.png', alt: 'Huni'}), el('h1', {}, signup ? 'Create account' : 'Welcome back!'),
      empty(signup ? 'No email needed.' : 'Please enter your details.'), user, pass, again, invite, el('label', {class: 'show'}, show, ' Show password'),
      button(signup ? 'Sign up' : 'Sign in', submit), guestButton(),
      el('p', {}, signup ? 'Already have an account? ' : "Don't have an account? ", el('button', {class: 'link', onclick: () => gate(signup ? 'login' : 'signup')}, signup ? 'Sign in' : 'Sign up')),
      el('button', {class: 'link', onclick: () => gate('welcome')}, 'Back to welcome')));
}
function artPanel() {
  const title = el('h2'), text = el('p'), dotsRow = el('div', {class: 'pages'});
  const paint = n => {
    slide = n; title.textContent = CAPTIONS[n][0]; text.textContent = CAPTIONS[n][1];
    dotsRow.replaceChildren(...CAPTIONS.map((c, i) => el('button', {class: i === n ? 'on' : '', 'aria-label': 'Slide ' + (i + 1), onclick: () => paint(i)})));
  };
  paint(0);
  clearInterval(slider); slider = setInterval(() => paint((slide + 1) % CAPTIONS.length), 5000);
  return el('div', {class: 'art'}, el('div', {class: 'glass'}, el('div', {class: 'perch'}, el('img', {src: 'logo.png', alt: ''}), [1, 2, 3].map(n => el('i', {class: 'note n' + n}))),
    el('div', {class: 'eq'}, [...Array(15)].map((_, i) => el('i', {style: `animation-delay:${i * .11}s`}))), title, text, dotsRow));
}
function gate(page) {
  const box = $('gate') || document.body.appendChild(el('div', {id: 'gate'}));
  if (page === 'welcome') {
    clearInterval(slider);
    return box.replaceChildren(el('div', {class: 'welcome'}, el('img', {class: 'leaves', src: 'leaves.svg', alt: ''}),
      el('div', {class: 'wtext'}, el('img', {src: 'logo.png', alt: ''}), el('h1', {}, 'WELCOME'), el('h2', {}, 'to Huni'),
        empty('Your little voice helper for every day. Say it, and Huni keeps track of it.'),
        button('Get started', () => gate('signup')), button('Sign in', () => gate('login'), 'ghost'), guestButton())));
  }
  let auth = box.querySelector('.auth');
  if (!auth) { auth = el('div', {class: 'auth'}, authForm('login'), authForm('signup'), artPanel()); box.replaceChildren(auth); void auth.offsetWidth; }
  auth.classList.toggle('signup-mode', page === 'signup');
  auth.querySelector('.pane.login').inert = page !== 'login';
  auth.querySelector('.pane.signup').inert = page !== 'signup';
}
if (!code) gate('welcome');
else {
  document.body.append(quick);
  let active = Date.now(), pinged = Date.now();
  ['pointerdown', 'keydown', 'pointermove', 'touchstart'].forEach(type => document.addEventListener(type, () => {
    active = Date.now();
    if (active - pinged > 60000) { pinged = active; send('POST', 'ping').catch(() => {}); }
  }, {passive: true}));
  setInterval(() => { if (Date.now() - active > 20 * 60000) signOut(); }, 15000);
  if (!store.get('tips')) { store.set('tips', '1'); modal('Welcome to Huni', ['Tap the bird and say "remind me tomorrow at 9".', 'Use the + button to add things quickly.', 'Find Notes, Life, Plan and Settings under More.'].map(empty), () => {}, 'Got it'); }
}
render();
