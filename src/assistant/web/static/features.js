// Online rules and switches to hide features you don't use
fetch('/api/config').then(r => r.json()).then(config => {
  document.body.classList.toggle('no-guest', config.guest === false);
  document.body.classList.toggle('needs-invite', config.invite === true);
}).catch(() => {});

const ALL_TABS = [...MORE];
const OPTIONAL = [['life', 'Life', 'Groceries, bills, habits and more'], ['plan', 'Plan', 'Budgets, classes, timer and flashcards'],
  ['smart', 'Smart', 'Saved files, forecast and planner'], ['extras', 'Talk shortcuts', 'Suggestion, briefing and commute buttons'], ['quick', 'Quick add', 'The round + button']];
const shown = key => store.get('hide-' + key) !== '1';
function applyFeatures() {
  MORE.splice(0, MORE.length, ...ALL_TABS.filter(shown));
  if (!MORE.includes(moreTab)) moreTab = 'notes';
  document.body.classList.toggle('hide-extras', !shown('extras'));
  document.body.classList.toggle('hide-quick', !shown('quick'));
}
const settingsFeatures = VIEWS.settings;
VIEWS.settings = () => [...settingsFeatures(), card('', 'Features', OPTIONAL.map(([key, label, hint]) => el('div', {class: 'row'},
  el('span', {}, label, el('small', {}, hint)),
  button(shown(key) ? 'Shown' : 'Hidden', () => { store.set('hide-' + key, shown(key) ? '1' : '0'); applyFeatures(); render(); }, shown(key) ? '' : 'ghost'))))];
applyFeatures(); render();

if (sessionStorage.getItem('huni-user') === 'guest') {
  document.body.classList.add('view-only');
  document.body.append(el('div', {id: 'guestbar'}, 'Guest mode: view only, with sample data.', button('Create account', () => signOut())));
}
