// A quiet, continuous bird song made in the browser (no audio files)
let birdAudio, master, step = 0, nextAt_ = 0;
const muted = () => store.get('sound') === 'off';
const SONG = [523, 659, 784, 659, 880, 784, 659, 0, 587, 659, 784, 880, 1047, 880, 784, 0, 659, 784, 880, 784, 659, 587, 523, 0, 587, 659, 587, 523, 440, 523, 523, 0];
const BASS = [131, 147, 175, 196, 165, 175, 196, 131];
function tone(at, from, to, length, volume) {
  const osc = birdAudio.createOscillator(), gain = birdAudio.createGain();
  osc.frequency.setValueAtTime(from, at); osc.frequency.exponentialRampToValueAtTime(to, at + length);
  gain.gain.setValueAtTime(0.0001, at); gain.gain.exponentialRampToValueAtTime(volume, at + Math.min(length * 0.25, 0.2)); gain.gain.exponentialRampToValueAtTime(0.0001, at + length);
  osc.connect(gain).connect(master); osc.start(at); osc.stop(at + length);
}
function play() {
  // silent while the mic is open, Huni is talking or the window is hidden
  const quiet = muted() || document.hidden || state !== 'idle' || document.body.classList.contains('singing');
  master.gain.setTargetAtTime(quiet ? 0 : 1, birdAudio.currentTime, 0.1);
  nextAt_ = Math.max(nextAt_, birdAudio.currentTime);
  while (nextAt_ < birdAudio.currentTime + 1.2) {
    const note = SONG[step % SONG.length];
    if (note) tone(nextAt_, note, note * 1.005, 0.55, 0.014);
    if (step % 4 === 0) tone(nextAt_, BASS[(step / 4) % BASS.length], BASS[(step / 4) % BASS.length], 1.7, 0.012);
    if (step % 8 === 7) for (let i = 0; i < 3; i++) tone(nextAt_ + i * 0.11, 2200 + i * 150, 3100 + i * 120, 0.09, 0.01);
    step++; nextAt_ += 0.4;
  }
}
function wakeAudio() {
  const Context = window.AudioContext || window.webkitAudioContext;
  if (birdAudio || muted() || !Context) return;
  birdAudio = new Context(); master = birdAudio.createGain(); master.connect(birdAudio.destination);
  play(); setInterval(play, 200);
}
['pointerdown', 'keydown'].forEach(type => document.addEventListener(type, wakeAudio));
const speaker = el('button', {id: 'sound', type: 'button', onclick: () => { store.set('sound', muted() ? 'on' : 'off'); label(); wakeAudio(); }});
const label = () => { speaker.textContent = muted() ? 'Sound off' : 'Sound on'; };
label(); document.body.append(speaker);
