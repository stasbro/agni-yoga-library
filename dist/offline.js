/* Retire only this library's offline worker and disposable caches. */
async function initOffline(){
 if(!('serviceWorker' in navigator))return;
 try{const scope=new URL(libraryBaseURL).href;const registrations=await navigator.serviceWorker.getRegistrations();for(const registration of registrations)if(registration.scope===scope)await registration.unregister();}catch{}
 try{if('caches' in globalThis)for(const name of await caches.keys())if(/^ay-shell-|^ay-offline-books-v1$/.test(name))await caches.delete(name)}catch{}
}
