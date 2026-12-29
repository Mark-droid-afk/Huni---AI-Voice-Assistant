// Smart tab: documents, forecast, unusual spending, suggestions, planner, voice interrupt
MORE.push('smart'); NAMES.smart = 'Smart'; ICONS.smart = 'M12 3l2.5 6L21 11l-6.5 2L12 21l-2.5-8L3 11l6.5-2z';
ABOUT.smart = 'Ask your files, see forecasts and let Huni plan a goal for you.';

function forecast() {
  const all = rows('expense').filter(r => r.due);
  if (!all.length) return null;
  const first = all.map(r => r.due).sort()[0], span = Math.min(56, Math.max(1, Math.round((new Date(today()) - new Date(first)) / 864e5) + 1));
  return [1, 2, 3, 4, 5, 6, 7].map(n => {
    const date = later(today(), n), weekday = new Date(date + 'T12:00').getDay(), seen = [];
    for (let i = 0; i < span; i++) { const d = later(today(), -i); if (new Date(d + 'T12:00').getDay() === weekday) seen.push(sum(all.filter(r => r.due === d))); }
    return [new Date(date + 'T12:00').toLocaleDateString('en', {weekday: 'short'}), seen.length ? Math.round(seen.reduce((a, b) => a + b) / seen.length) : 0];
  });
}
function unusual() {
  const all = rows('expense');
  if (all.length < 5) return [];
  const mean = sum(all) / all.length, sd = Math.sqrt(all.reduce((s, r) => s + (r.amount - mean) ** 2, 0) / all.length);
  return all.filter(r => r.amount > mean + 2 * sd);
}
function suggestions() {
  const count = {};
  rows('expense').filter(r => r.text.startsWith('food: ')).forEach(r => { const name = r.text.slice(6).replace(/ x\d+$/, ''); count[name] = (count[name] || 0) + 1; });
  return Object.keys(count).filter(n => count[n] > 1 && !rows('grocery').some(g => g.text.startsWith(n + ' x'))).sort((a, b) => count[b] - count[a]).slice(0, 5);
}
const saveDoc = () => pick('.pdf,.txt,.md,.csv', async file => {
  toast('Reading the file...');
  const result = await api('docs?name=' + encodeURIComponent(file.name), {method: 'POST', body: file});
  toast(`Saved in ${result.parts} parts.`); await refresh();
});
function planGoal() {
  const goal = field('Your goal', {maxlength: 300, required: ''});
  modal('Plan a goal', [goal], async () => {
    toast('Planning...');
    const steps = await send('POST', 'plan', {text: val(goal)});
    modal('Add these tasks?', steps.map(s => el('div', {class: 'row'}, el('span', {}, s.text, el('small', {}, s.due)))), async () => {
      for (const s of steps) await add('task', '[normal] ' + s.text, /^\d{4}-\d\d-\d\d$/.test(s.due) ? s.due : '');
      await refresh(); toast('Tasks added.');
    }, 'Add');
  }, 'Plan');
}
function removeDoc(name) {
  modal('Delete this file?', [empty(name)], async () => {
    for (const part of rows('doc').filter(r => r.text.startsWith(name + '|'))) await api('items/' + part.id, {method: 'DELETE'});
    await refresh();
  }, 'Delete');
}
VIEWS.smart = () => {
  const files = [...new Set(rows('doc').map(r => r.text.split('|')[0]))], next = forecast(), odd = unusual(), ideas = suggestions();
  return [head('Smart', button('Save a file', saveDoc), button('Plan a goal', planGoal, 'ghost')), el('div', {class: 'grid'},
    card('s7', 'Next 7 days forecast', next ? [empty('Expected: ' + peso(next.reduce((s, d) => s + d[1], 0))), donut(next, peso, ''), el('small', {}, 'Based on your average for each weekday. It improves with more records.')] : empty('Add some expenses first.')),
    card('s5', 'Ask your files', files.length ? files.map(name => el('div', {class: 'row'}, el('span', {}, name), el('div', {class: 'actions'},
      button('Ask', () => { const q = field('Question', {maxlength: 300}); modal('Ask about ' + name, [q], () => { go('talk'); say(`Search my saved documents (${name}) and answer: ${val(q)}`); }, 'Ask'); }),
      button('Delete', () => removeDoc(name), 'ghost')))) : empty('Save a PDF or text file, then ask about it.')),
    card('s7', 'Unusual spending', odd.length ? odd.map(r => el('div', {class: 'row'}, el('span', {}, r.text, el('small', {}, `${peso(r.amount)}, ${r.due}`)))) : empty('Nothing unusual. Needs at least 5 expenses.')),
    card('s5', 'Suggested groceries', ideas.length ? ideas.map(n => el('div', {class: 'row'}, el('span', {}, n), button('Add', () => act(add('grocery', n + ' x1'))))) : empty('Appears after you buy an item more than once.')))];
};

// experimental: talk over Huni to interrupt it
let listener;
player.addEventListener('play', async () => {
  if (store.get('handsfree') !== 'on' || listener) return;
  try {
    listener = true;
    const stream = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true}});
    const context = new AudioContext(), meter = context.createAnalyser(), samples = new Uint8Array(meter.fftSize);
    context.createMediaStreamSource(stream).connect(meter);
    let loud = 0;
    const tick = setInterval(() => {
      meter.getByteTimeDomainData(samples);
      loud = samples.some(v => Math.abs(v - 128) > 30) ? loud + 1 : 0;
      if (loud < 3 && !player.paused) return;
      clearInterval(tick); stream.getTracks().forEach(t => t.stop()); context.close(); listener = null;
      if (loud >= 3) { player.pause(); mic(); }
    }, 100);
  } catch { listener = null; }
});
render();
