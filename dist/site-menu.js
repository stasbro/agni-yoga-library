/* Shared site navigation; the contents drawer remains a separate reader control. */
let libraryMenuMotion=0,siteMenuClosing=false;
/* Native details semantics, with the same reversible motion at every level. */
function wireDisclosureMotion(root){
 for(const details of root.querySelectorAll('.notebook-section,.notebook-period,.notebook-year,.notebook-month,.faq-card,.editorial-change-list,.editorial-all-notes')){
  if(details.dataset.motionWired)continue;
  details.dataset.motionWired='true';
  const summary=details.querySelector(':scope > summary');
  let expanded=details.open,motion=null;
  summary.addEventListener('click',event=>{
   event.preventDefault();
   const from=details.getBoundingClientRect().height;
   expanded=!expanded;motion?.cancel();details.style.height='';
   if(reducedMotion()){details.open=expanded;return}
   details.open=true;
   const summaryHeight=summary.getBoundingClientRect().bottom-details.getBoundingClientRect().top;
   const style=getComputedStyle(details);
   const closedHeight=summaryHeight+parseFloat(style.paddingBottom)+parseFloat(style.borderBottomWidth);
   const to=expanded?details.getBoundingClientRect().height:closedHeight;
   const current=details.animate([{height:from+'px',overflow:'hidden'},{height:to+'px',overflow:'hidden'}],{duration:300,easing:'cubic-bezier(.22,1,.36,1)'});
   motion=current;
   current.onfinish=()=>{if(motion!==current)return;details.open=expanded;motion=null};
  });
 }
}
function setLibraryMenu(open,focus=false){
 const trigger=document.querySelector('#library-menu-toggle'),panel=document.querySelector('#library-menu');
 if(!panel)return;
 const token=++libraryMenuMotion;
 panel.getAnimations().forEach(animation=>animation.cancel());trigger.setAttribute('aria-expanded',String(open));
 if(open){panel.hidden=false;if(focus)panel.querySelector('a')?.focus();if(!reducedMotion())panel.animate([{opacity:0,transform:'translateY(-4px)'},{opacity:1,transform:'translateY(0)'}],{duration:150,easing:'ease-out'})}
 else if(!panel.hidden){const finish=()=>{if(token===libraryMenuMotion)panel.hidden=true};if(reducedMotion())finish();else panel.animate([{opacity:1,transform:'translateY(0)'},{opacity:0,transform:'translateY(-4px)'}],{duration:150,easing:'ease-in',fill:'forwards'}).finished.then(finish).catch(()=>{})}
}
function setHeaderSearch(open,restoreFocus=false){
 const root=document.querySelector('.header-search'),form=document.querySelector('#header-search-form'),trigger=document.querySelector('#header-search-toggle');
 if(!root)return;
 root.classList.toggle('is-open',open);for(const element of document.querySelectorAll('.site-header-actions>.library-navigation,.site-header-actions>.site-journal-link,.site-header-actions>#theme,.site-header-actions>#menu'))element.inert=open;if(!open)root.dismissSearchPreview?.();form.inert=!open;form.setAttribute('aria-hidden',String(!open));trigger.setAttribute('aria-expanded',String(open));trigger.setAttribute('aria-label',open?'Закрыть поиск':'Открыть поиск');
 if(open){setLibraryMenu(false);form.querySelector('input').focus()}else if(restoreFocus){trigger.focus();requestAnimationFrame(()=>trigger.focus())}
}
function renderSiteMenuUser(){
 const root=document.querySelector('#site-menu-user');if(!root)return;
 root.innerHTML=accountUser?`<a class="site-profile-name" href="#profile">${esc(accountUser.name)}</a><span class="site-profile-email">${esc(accountUser.email)}</span><button type="button" data-site-logout>Выход</button>`:'<button type="button" class="site-profile-name" data-site-login>Вход</button>';
}
function closeSiteMenu(restoreFocus=true){
 const dialog=document.querySelector('#site-menu');if(!dialog?.open||siteMenuClosing)return;
 siteMenuClosing=true;
 const finish=()=>{dialog.close();document.body.classList.remove('site-menu-open');document.querySelector('#menu').setAttribute('aria-expanded','false');siteMenuClosing=false;if(restoreFocus)document.querySelector('#menu').focus({preventScroll:true})};
 if(reducedMotion())finish();else dialog.animate([{opacity:1,transform:'translateX(0)'},{opacity:0,transform:'translateX(16px)'}],{duration:280,easing:'cubic-bezier(.4,0,1,1)'}).finished.then(finish).catch(finish);
}
function openSiteMenu(){
 const dialog=document.querySelector('#site-menu');if(dialog.open)return;
 setHeaderSearch(false);setLibraryMenu(false);if(!drawer.hidden)setMenu(false);renderSiteMenuUser();dialog.showModal();document.body.classList.add('site-menu-open');document.querySelector('#menu').setAttribute('aria-expanded','true');
 dialog.querySelector('[data-site-menu-close]').focus({preventScroll:true});
 if(!reducedMotion())dialog.animate([{opacity:0,transform:'translateX(32px)'},{opacity:1,transform:'translateX(0)'}],{duration:440,easing:'cubic-bezier(.16,1,.3,1)'});animatePanelContent(dialog);
}
function initSiteMenu(){
 const trigger=document.querySelector('#library-menu-toggle'),wrapper=document.querySelector('.library-navigation'),panel=document.querySelector('#library-menu'),dialog=document.querySelector('#site-menu');
 trigger.onclick=()=>{setHeaderSearch(false);setLibraryMenu(trigger.getAttribute('aria-expanded')!=='true')};
 const searchRoot=document.querySelector('.header-search'),searchForm=document.querySelector('#header-search-form'),searchToggle=document.querySelector('#header-search-toggle');
 searchToggle.onclick=()=>setHeaderSearch(searchToggle.getAttribute('aria-expanded')!=='true');
 wireGlobalSearch(searchRoot);searchForm.querySelector('input').placeholder='Поиск по библиотеке';searchForm.querySelector('input').setAttribute('aria-label','Поиск по библиотеке');
 searchForm.addEventListener('submit',()=>setHeaderSearch(false));
 document.querySelector('#header-search-close').onclick=()=>setHeaderSearch(false,true);
 searchRoot.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();event.stopPropagation();setHeaderSearch(false,true)}});
 document.addEventListener('pointerdown',event=>{if(!searchRoot.contains(event.target))setHeaderSearch(false)});
 searchRoot.addEventListener('focusout',event=>{if(event.relatedTarget&&!searchRoot.contains(event.relatedTarget))setHeaderSearch(false)});
 // Touch taps may leave activeElement on body; only a real focus transfer closes the disclosure.
 wrapper.addEventListener('focusout',event=>{if(event.relatedTarget&&!wrapper.contains(event.relatedTarget))setLibraryMenu(false)});
 wrapper.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();event.stopPropagation();setLibraryMenu(false);trigger.focus()}else if(['ArrowDown','ArrowUp'].includes(event.key)){event.preventDefault();if(panel.hidden)setLibraryMenu(true);const items=[...panel.querySelectorAll('a')],index=items.indexOf(document.activeElement);items[index<0?(event.key==='ArrowUp'?items.length-1:0):(index+(event.key==='ArrowUp'?-1:1)+items.length)%items.length].focus()}});
 panel.addEventListener('click',event=>{if(event.target.closest('a'))setLibraryMenu(false)});
 document.addEventListener('pointerdown',event=>{if(!wrapper.contains(event.target))setLibraryMenu(false)});
 document.querySelector('#menu').onclick=openSiteMenu;
 dialog.querySelector('[data-site-menu-close]').onclick=()=>closeSiteMenu();
 dialog.addEventListener('cancel',event=>{event.preventDefault();event.stopPropagation();closeSiteMenu()});
 dialog.addEventListener('click',event=>{
  if(event.target===dialog){const rect=dialog.getBoundingClientRect();if(event.clientX<rect.left||event.clientX>rect.right){closeSiteMenu();return}}
  if(event.target.closest('[data-site-login]')){closeSiteMenu(false);openAccountSheet()}
  else if(event.target.closest('[data-site-logout]')){closeSiteMenu();logoutAccount()}
  else if(event.target.closest('a[href]'))closeSiteMenu(false);
 });
 renderSiteMenuUser();
}
