// Passkeys and push notifications
const safely = task => () => task().catch(e => toast(e.name === 'NotAllowedError' ? 'Cancelled.' : e.message));
const addPasskey = safely(async () => {
  const start = await send('POST', 'passkey/new');
  const made = await navigator.credentials.create({publicKey: PublicKeyCredential.parseCreationOptionsFromJSON(start.options)});
  await send('POST', 'passkey/save', {ticket: start.ticket, credential: made.toJSON()});
  toast('Passkey added. You can use it next time you sign in.');
});
const usePasskey = safely(async () => {
  const start = await send('POST', 'passkey/start');
  const found = await navigator.credentials.get({publicKey: PublicKeyCredential.parseRequestOptionsFromJSON(start.options)});
  const session = await send('POST', 'passkey/finish', {ticket: start.ticket, credential: found.toJSON()});
  sessionStorage.setItem('huni-token', session.token); sessionStorage.setItem('huni-user', session.user);
  location.reload();
});
const enablePush = safely(async () => {
  if (!('serviceWorker' in navigator) || !window.PushManager) throw new Error('This browser has no push support.');
  if (await Notification.requestPermission() !== 'granted') throw new Error('Notifications are blocked.');
  await navigator.serviceWorker.register('sw.js');
  const worker = await navigator.serviceWorker.ready, {key} = await api('push/key');
  const bytes = Uint8Array.from(atob(key.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
  const subscription = await worker.pushManager.getSubscription() || await worker.pushManager.subscribe({userVisibleOnly: true, applicationServerKey: bytes});
  await send('POST', 'push/subscribe', subscription.toJSON());
  toast('Push notifications are on.');
});
const settingsV17 = VIEWS.settings;
VIEWS.settings = () => [...settingsV17(), card('', 'Security and alerts', sessionStorage.getItem('huni-user') === 'guest' ? empty('Create an account to use these.')
  : el('div', {class: 'actions'}, button('Add a passkey', addPasskey), button('Turn on push notifications', enablePush, 'ghost')))];
const gateV17 = gate;
gate = function (page) {
  gateV17(page);
  const form = page === 'login' && document.querySelector('#gate .pane.login .form');
  if (form && !form.querySelector('.passkey') && window.PublicKeyCredential) form.querySelector('h1').after(button('Sign in with passkey', usePasskey, 'passkey'));
};
render();
