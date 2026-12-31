/* Existing installations update to this worker, then return to normal online reading. */
self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 for(const name of await caches.keys())if(/^ay-shell-|^ay-offline-books-v1$/.test(name))await caches.delete(name);
 await self.registration.unregister();
})()));
