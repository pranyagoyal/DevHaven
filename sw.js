self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(windows=>{
    for(const w of windows) if(new URL(w.url).origin===self.location.origin) return w.focus();
    return clients.openWindow('/');
  }));
});
