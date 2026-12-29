// Fuller General settings, sign-out button, password eye and a themed dark-mode icon
const motion = () => document.body.classList.toggle('no-motion', store.get('motion') === 'off');
const settings19 = VIEWS.settings;
VIEWS.settings = () => {
  const out = settings19(), holder = el('div', {}, out);
  const cards = [...holder.querySelectorAll('.card')], titled = name => cards.find(c => c.querySelector(':scope > h2')?.textContent === name);
  const features = titled('Features'), general = tab === 'General' && titled('General');
  if (general) {
    const row = (label, hint, value, run) => el('div', {class: 'row'}, el('span', {}, label, el('small', {}, hint)), button(value, () => { run(); render(); }, 'ghost'));
    general.append(
      row('Start page', 'First page after opening Huni', store.get('start') === 'today' ? 'Today' : 'Talk', () => store.set('start', store.get('start') === 'today' ? 'talk' : 'today')),
      row('Animations', 'Turn off for a calmer screen', store.get('motion') === 'off' ? 'Off' : 'On', () => { store.set('motion', store.get('motion') === 'off' ? 'on' : 'off'); motion(); }),
      row('Bird song', 'Background music', muted() ? 'Off' : 'On', () => { store.set('sound', muted() ? 'on' : 'off'); label(); wakeAudio(); }),
      ...(features ? features.querySelectorAll('.row') : []));
  }
  features?.remove();
  return [...holder.childNodes];
};

const exit = el('button', {type: 'button', id: 'logout', onclick: () => modal('Sign out of Huni?', [], () => signOut(), 'Sign out')});
ICONS.logout = 'M9 4H5v16h4M14 8l4 4-4 4M18 12H9';
exit.append(icon('logout'), 'Sign out');
document.querySelector('nav').append(exit);

const shape = (tag, attrs) => { const node = document.createElementNS('http://www.w3.org/2000/svg', tag); Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v)); return node; };
function themeIcon() {
  const toggle = document.querySelector('#top button[aria-label="Dark mode"], #top button[aria-label="Light mode"]');
  if (!toggle) return;
  const dark = document.documentElement.dataset.theme === 'dark', svg = shape('svg', {viewBox: '0 0 24 24', width: 22, height: 22, 'aria-hidden': 'true'});
  if (dark) svg.append(shape('circle', {cx: 12, cy: 12, r: 5, fill: '#FFA62B'}), shape('path', {d: 'M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2', stroke: '#FFA62B', 'stroke-width': 2, 'stroke-linecap': 'round'}));
  else svg.append(shape('path', {d: 'M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z', fill: '#6B46C1'}), shape('path', {d: 'M17 3l1.2 2.8L21 7l-2.8 1.2L17 11l-1.2-2.8L13 7l2.8-1.2z', fill: '#FFA62B'}));
  toggle.replaceChildren(svg);
  toggle.setAttribute('aria-label', dark ? 'Light mode' : 'Dark mode'); toggle.title = toggle.getAttribute('aria-label');
}
const look19 = look;
look = function () { look19(); themeIcon(); };

function eyes() {
  document.querySelectorAll('#gate .show').forEach(n => n.remove());
  document.querySelectorAll('#gate input[type=password]:not([data-eye])').forEach(input => {
    input.dataset.eye = '1';
    const svg = shape('svg', {viewBox: '0 0 24 24', class: 'i', 'aria-hidden': 'true'}), slash = shape('path', {d: 'M4 4l16 16'});
    svg.append(shape('path', {d: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7z'}), shape('circle', {cx: 12, cy: 12, r: 3}), slash);
    slash.style.display = 'none';
    const eye = el('button', {type: 'button', class: 'eye', 'aria-label': 'Show password', onclick: () => {
      const hidden = input.type === 'password';
      input.type = hidden ? 'text' : 'password'; slash.style.display = hidden ? '' : 'none';
      eye.setAttribute('aria-label', hidden ? 'Hide password' : 'Show password');
    }});
    eye.append(svg);
    const wrap = el('span', {class: 'pw'});
    input.replaceWith(wrap); wrap.append(input, eye);
  });
}
const gate19 = gate;
gate = function (page) { gate19(page); eyes(); };

motion(); themeIcon();
if (code && store.get('start') === 'today') go('today'); else render();
