// File upload, focus timer, insights and page-by-page lists
const PER_PAGE = 5;
function paginate() {
  const groups = new Set([...$('view').querySelectorAll('.row:has(.actions), .task')].map(item => item.parentElement));
  groups.forEach(group => {
    const items = [...group.children].filter(c => c.matches('.row, .task'));
    let pager = group.querySelector(':scope > .pager');
    if (!pager && items.length <= PER_PAGE) return;
    if (!pager) {
      pager = el('div', {class: 'pager'});
      group.append(pager); group.classList.add('scroll');
    }
    const found = items.filter(i => !i.hidden), pages = Math.max(1, Math.ceil(found.length / PER_PAGE));
    const page = Math.min(Number(group.dataset.page || 0), pages - 1);
    items.forEach(i => i.classList.toggle('off', Math.floor(found.indexOf(i) / PER_PAGE) !== page));
    const move = n => () => { group.dataset.page = page + n; paginate(); group.scrollTop = 0; };
    const back = button('Previous', move(-1), 'ghost'), next = button('Next', move(1), 'ghost');
    back.disabled = page === 0; next.disabled = page >= pages - 1;
    pager.replaceChildren(back, el('span', {}, `Page ${page + 1} of ${pages}`), next);
  });
}
new MutationObserver(records => { if (records.some(r => !r.target.closest?.('.pager'))) paginate(); }).observe($('view'), {childList: true, subtree: true});
['input', 'click'].forEach(type => $('view').addEventListener(type, e => { if (e.target.closest('.toolbar')) setTimeout(paginate); }));

const clock = () => left ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}` : 'Ready';
function focusCard() {
  const today_ = sum(rows('focus').filter(r => r.due === today())), recent = [...rows('focus')].reverse().slice(0, 4);
  return card('s4 focus', 'Focus timer', el('div', {class: 'clock', role: 'timer'}, clock()), el('p', {}, `${today_} focused minutes today`),
    el('div', {class: 'actions'}, button('Start', focus), button('Stop', () => { clearInterval(timer); left = 0; document.title = 'Huni'; render(); }, 'ghost')),
    recent.map(r => el('div', {class: 'row'}, el('span', {}, r.text, el('small', {}, `${r.amount} min, ${r.due}`)))));
}
setInterval(() => { const face = document.querySelector('.clock'); if (face) face.textContent = clock(); }, 500);
const plainPlan = VIEWS.plan;
VIEWS.plan = () => {
  const out = plainPlan();
  out.forEach(node => node.querySelectorAll?.('.card').forEach(c => { if (c.querySelector('h2')?.textContent === 'Focus minutes') c.replaceWith(focusCard()); }));
  return out;
};

function insights() {
  const now = new Date(), month = day(now).slice(0, 7), spent = rows('expense').filter(r => r.due.startsWith(month));
  const total = sum(spent), forecast = total / now.getDate() * new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate();
  const biggest = [...spent].sort((a, b) => b.amount - a.amount)[0];
  const done = rows('done').length, all = done + rows('task').length;
  const late = [...rows('task'), ...rows('reminder')].filter(r => r.due && r.due.slice(0, 10) < day(now)).length;
  return [['Month-end forecast', peso(Math.round(forecast))], ['Tasks finished', all ? Math.round(done / all * 100) + '%' : 'No tasks'],
    ['Overdue', String(late)], ['Biggest expense', biggest ? peso(biggest.amount) : 'None']];
}
const plainToday = VIEWS.today;
VIEWS.today = () => {
  const out = plainToday(), found = insights();
  out.splice(1, 0, card('due', 'Smart insights',
    el('div', {class: 'insights'}, found.map(([label, value]) => el('div', {}, el('span', {class: 'big'}, value), label))),
    el('small', {}, 'The forecast assumes you keep spending at this month’s daily rate.'),
    el('p', {}, button('Ask Huni for advice', () => { go('talk'); say('Give me 3 short tips based on these numbers: ' + found.map(f => f.join(' ')).join(', ')); }))));
  return out;
};

function attach(question) {
  pick('.pdf,.txt,.md,.csv,image/*', async file => {
    if (state !== 'idle') return;
    setState('thinking');
    try {
      const {reply} = await api(`upload?name=${encodeURIComponent(file.name)}&question=${encodeURIComponent(question)}`, {method: 'POST', body: file});
      chat.push(['you', `${file.name} ${question}`], ['huni', reply]); store.set('chat', JSON.stringify(chat.slice(-100)));
    } finally { setState('idle'); }
  });
}
const plainTalk = VIEWS.talk;
VIEWS.talk = () => {
  const screen = plainTalk(), bar = screen.querySelector('.bar'), input = bar.querySelector('input');
  bar.prepend(button('Attach file', () => attach(input.value.trim()), 'ghost'));
  return screen;
};
render();
