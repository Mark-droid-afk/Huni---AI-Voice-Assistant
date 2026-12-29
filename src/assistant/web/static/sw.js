self.addEventListener('push', e => e.waitUntil(self.registration.showNotification('Huni', {body: e.data?.text() || 'Reminder', icon: 'icon-192.png', badge: 'icon-192.png', vibrate: [150, 80, 150]})));
self.addEventListener('notificationclick', e => { e.notification.close(); e.waitUntil(clients.matchAll({type: 'window'}).then(open => open[0] ? open[0].focus() : clients.openWindow('/'))); });
