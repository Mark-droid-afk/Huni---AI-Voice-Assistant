// Designed dropdowns, one tabbed "More" page and colorful dialogs
function dropdown(options, current, pickOption, label) {
  const menu = el('div', {class: 'menu', role: 'listbox'});
  const toggle = el('button', {type: 'button', class: 'toggle', 'aria-haspopup': 'listbox', 'aria-label': label, onclick: () => box.classList.toggle('open')}, el('span', {}, current));
  const box = el('div', {class: 'drop', onkeydown: e => { if (e.key === 'Escape' && box.classList.contains('open')) { e.preventDefault(); box.classList.remove('open'); } }}, toggle, menu);
  menu.append(...options.map((name, i) => el('button', {type: 'button', role: 'option', 'aria-selected': String(name === current), onclick: () => {
    box.classList.remove('open'); toggle.firstChild.textContent = name;
    [...menu.children].forEach(c => c.setAttribute('aria-selected', String(c.lastChild.textContent === name)));
    pickOption(i);
  }}, el('i', {class: 'dot', style: 'background:' + COLORS[i % 5]}), el('span', {}, name))));
  return box;
}
document.addEventListener('click', e => document.querySelectorAll('.drop.open').forEach(d => { if (!d.contains(e.target)) d.classList.remove('open'); }));

// turn every <select> and every row of filter buttons into the same dropdown
function enhance() {
  document.querySelectorAll('select:not([data-done])').forEach(select => {
    select.dataset.done = '1';
    const names = [...select.options].map(o => o.textContent);
    select.after(dropdown(names, names[select.selectedIndex] || '', i => {
      select.selectedIndex = i;
      ['input', 'change'].forEach(type => select.dispatchEvent(new Event(type, {bubbles: true})));
    }, select.getAttribute('aria-label')));
  });
  document.querySelectorAll('main .tabs:not(.moretabs):not([data-done])').forEach(tabsRow => {
    tabsRow.dataset.done = '1';
    const buttons = [...tabsRow.children], chosen = buttons.find(b => !b.classList.contains('ghost')) || buttons[0];
    tabsRow.after(dropdown(buttons.map(b => b.textContent), chosen.textContent, i => buttons[i].click(), 'Section'));
  });
  document.querySelectorAll('.card > h2').forEach(h => { if (h.textContent === 'What you have') h.parentElement.classList.add('have'); });
}
new MutationObserver(enhance).observe(document.body, {childList: true, subtree: true});

let moreTab = 'notes';
const MORE = ['notes', 'life', 'plan', 'settings'];
VIEWS.more = () => [el('div', {class: 'tabs moretabs', role: 'tablist'}, MORE.map(v =>
  el('button', {type: 'button', role: 'tab', 'aria-selected': String(v === moreTab), onclick: () => { moreTab = v; go('more'); }}, icon(v), NAMES[v]))),
  ...[VIEWS[moreTab]()].flat()];

const plainModal = modal;
const LOOKS = {Delete: ['danger', 'M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13'], Update: ['warm', 'M4 20l4-1L19 8l-3-3L5 16z'], Restore: ['warm', 'M4 12a8 8 0 1 0 3-6M4 4v5h5'],
  Add: ['violet', 'M12 5v14M5 12h14'], 'Clear all': ['green', 'M6 16V10a6 6 0 0 1 12 0v6l2 2H4zM10 21h4']};
modal = function (title, fields, done, yes = 'Continue') {
  plainModal(title, fields, done, yes);
  const [tone, path] = LOOKS[yes] || ['violet', 'M12 3l2.5 6L21 11l-6.5 2L12 21l-2.5-8L3 11l6.5-2z'];
  const dialog = $('modal');
  dialog.dataset.tone = tone; ICONS.dialog = path;
  dialog.querySelector('.visual')?.remove();
  dialog.querySelector('form').prepend(el('div', {class: 'visual'}, el('span', {}, icon('dialog')),
    el('button', {type: 'button', 'aria-label': 'Close', onclick: () => { dialog.returnValue = 'no'; dialog.close(); }}, '×')));
};
enhance(); render();
