window.corCopied = control => {
 if(!control.dataset.originalIcon)control.dataset.originalIcon=control.innerHTML;
 clearTimeout(control.restoreIcon);
 control.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path stroke="#000" stroke-width="2" fill="none" d="m4 12 5 5L20 6"/></svg>';
 control.restoreIcon=setTimeout(()=>{control.innerHTML=control.dataset.originalIcon;},1500);
};
// Preserve keyboard focus without decorative rings on mouse/touch clicks.
document.addEventListener('pointerdown',()=>document.documentElement.classList.add('cor-pointer'),true);
document.addEventListener('keydown',event=>{
 if(event.key==='Tab'||event.key.startsWith('Arrow')&&!event.target.matches?.('input,textarea,[contenteditable]'))document.documentElement.classList.remove('cor-pointer');
},true);
(() => {
const $=(s,r=document)=>r.querySelector(s);const $$=(s,r=document)=>Array.from(r.querySelectorAll(s));
const reduced=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;const read=(k,d='')=>{try{return localStorage.getItem(k)||d}catch{return d}};const write=(k,v)=>{try{localStorage.setItem(k,v)}catch{}};
{
 const wrapper=document.createElement('template');
 wrapper.innerHTML='<button class="back-to-top" type="button" data-back-to-top aria-label="Вернуться наверх" title="Наверх" hidden><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5m-6 6 6-6 6 6"/></svg></button>';
 const backToTop=wrapper.content.firstElementChild;
 document.body.append(backToTop);
 const updateBackToTop=()=>{
  const top=window.scrollY;
  const available=document.documentElement.scrollHeight-window.innerHeight;
  backToTop.hidden=available<window.innerHeight*.65||top<Math.min(420,window.innerHeight*.55);
 };
 addEventListener('scroll',updateBackToTop,{passive:true});
 addEventListener('resize',updateBackToTop);
 addEventListener('pageshow',updateBackToTop);
 backToTop.addEventListener('click',()=>{
  const target=$('.site-header .brand')||$('header a.brand')||$('header a');
  target?.focus({preventScroll:true});
  window.scrollTo({top:0,behavior:reduced()?'instant':'smooth'});
 });
 updateBackToTop();
}
if(read('ayl-theme')==='dark')document.body.classList.add('dark');
$$('[data-theme-toggle]').forEach(b=>b.onclick=()=>write('ayl-theme',document.body.classList.toggle('dark')?'dark':'light'));
const animateContent=panel=>{if(reduced())return;const elements=$$('.drawer-stage',panel);elements.forEach((e,i)=>e.animate([{opacity:0,transform:'translateY(-8px)'},{opacity:1,transform:'translateY(0)'}],{delay:70+i*45,duration:230,fill:'both',easing:'ease-out'}));};
function skeleton(){
 const box=document.createElement('div');
 box.className='cor-skeleton';
 box.setAttribute('role','status');
 box.setAttribute('aria-label','Загрузка');
 for(let i=0;i<5;i++)box.append(document.createElement('i'));
 return box;
}
// An indeterminate loading signal, independent from scroll/reading progress.
const longPage=()=>document.querySelector('main#app')?.offsetHeight>window.innerHeight*1.5;
let navigationDelay,navigationTimeout,initialDelay,loadingStrip,navigating=false;
function setPageLoading(active){
 if(!active){
  loadingStrip?.remove();
  loadingStrip=null;
  return;
 }
 if(loadingStrip)return;
 loadingStrip=document.createElement('div');
 loadingStrip.className='cor-page-loading';
 loadingStrip.setAttribute('role','progressbar');
 loadingStrip.setAttribute('aria-label','Загрузка страницы');
 (document.querySelector('dialog[open]')||document.body).prepend(loadingStrip);
}
function cancelPageLoading(){
 clearTimeout(navigationDelay);
 clearTimeout(navigationTimeout);
 clearTimeout(initialDelay);
 navigating=false;
 setPageLoading(false);
}
addEventListener('pageshow',cancelPageLoading);
addEventListener('pagehide',cancelPageLoading);
addEventListener('keydown',e=>{if(e.key==='Escape')cancelPageLoading()});
if(document.readyState!=='complete'){
 initialDelay=setTimeout(()=>{
  if(!navigating&&document.readyState!=='complete'&&longPage())setPageLoading(true);
 },300);
 addEventListener('load',()=>{
  clearTimeout(initialDelay);
  if(!navigating)setPageLoading(false);
 },{once:true});
}
addEventListener('click',e=>{
 const a=e.target.closest('a[href]');
 if(!a||e.defaultPrevented||e.button||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||a.download||a.hasAttribute('download')||a.target&&a.target!=='_self')return;
 const url=new URL(a.href,location.href);
 if(url.origin!==location.origin||url.pathname+url.search===location.pathname+location.search||/\.[a-z0-9]+$/i.test(url.pathname)||url.pathname.includes('/wp-admin/'))return;
 if(!longPage()&&!url.pathname.includes('/books/'))return;
 cancelPageLoading();
 navigating=true;
 navigationDelay=setTimeout(()=>{if(!e.defaultPrevented)setPageLoading(true)},220);
 navigationTimeout=setTimeout(cancelPageLoading,30000);
});
async function loadPanel(d){const lazy=$('[data-panel-url]',d);if(!lazy||lazy.dataset.loaded==='true'||lazy.dataset.loading==='true')return;lazy.dataset.loading='true';lazy.replaceChildren(skeleton());try{const response=await fetch(lazy.dataset.panelUrl);if(!response.ok)throw Error();const value=await response.json();if(d.id==='reader-contents'){const parsed=new DOMParser().parseFromString(value.html,'text/html');d.innerHTML=$('dialog',parsed).innerHTML;}else{lazy.innerHTML=value.html;lazy.dataset.loaded='true';markCurrent(lazy);}if(d.open)animateContent(d);const active=d.open?$('[aria-current=page],[aria-current=location],.is-current',d):null;if(active){active.closest('details')?.setAttribute('open','');active.scrollIntoView({block:'nearest'});}}catch{lazy.textContent='Не удалось загрузить. Закройте окно и попробуйте снова.';}finally{delete lazy.dataset.loading;}}
const openPanel=id=>{const d=document.getElementById(id);if(!d||d.open)return;d.showModal();if(!reduced())d.animate([{opacity:0,transform:'translateX(32px)'},{opacity:1,transform:'translateX(0)'}],{duration:440,easing:'cubic-bezier(.16,1,.3,1)'});animateContent(d);loadPanel(d);if(!$('[data-panel-url]',d))$('[aria-current=page]',d)?.scrollIntoView({block:"nearest"});};
const closePanel=d=>{if(!d?.open)return;if(reduced()){d.close();return;}d.classList.add('is-closing');d.animate([{opacity:1,transform:'translateX(0)'},{opacity:0,transform:'translateX(20px)'}],{duration:280,easing:'cubic-bezier(.4,0,1,1)'}).finished.then(()=>{d.close();d.classList.remove('is-closing')});};
document.addEventListener('click',e=>{const open=e.target.closest('[data-open-drawer]');if(open)openPanel(open.dataset.openDrawer);const close=e.target.closest('[data-close-drawer]');if(close)closePanel(close.closest('dialog'));});
// A link within the current book page jumps in place, after dismissing the drawer.
document.addEventListener('click',e=>{
 const link=e.target.closest('a[data-doctrine-section]');
 if(!link||e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.altKey||e.shiftKey)return;
 const target=new URL(link.href), dialog=link.closest('dialog');
 if(!dialog?.open||target.origin!==location.origin||target.pathname!==location.pathname||target.search!==location.search)return;
 if(target.hash){
  const anchor=document.getElementById(target.hash.slice(1));
  if(!anchor)return;
  e.preventDefault();
  dialog.close();
  if(location.hash!==target.hash)history.pushState(null,'',target.hash);
  $$('[data-doctrine-section][aria-current]',dialog).forEach(a=>a.removeAttribute('aria-current'));
  link.setAttribute('aria-current','location');
  anchor.scrollIntoView();
 }
});
$$('dialog.side-drawer,.notebook-about-dialog').forEach(d=>{d.addEventListener('cancel',e=>{e.preventDefault();closePanel(d)});d.addEventListener('click',e=>{if(e.target===d&&e.clientX<d.getBoundingClientRect().left)closePanel(d)});});
$('#menu').onclick=()=>openPanel('site-menu');
const library=$('#library-menu'),libraryToggle=$('#library-menu-toggle');
let libraryMotion;
function setLibrary(open, restoreFocus = false) {
 if (open === (libraryToggle.getAttribute('aria-expanded') === 'true')) return;
 libraryMotion?.cancel();
 libraryToggle.setAttribute('aria-expanded', String(open));
 library.inert = !open;
 if (restoreFocus) libraryToggle.focus();
 if (open) library.hidden = false;
 if (reduced()) {
  library.hidden = !open;
  return;
 }
 const motion = library.animate(open
  ? [{opacity:0, transform:'translateY(-4px)'}, {opacity:1, transform:'none'}]
  : [{opacity:1}, {opacity:0}], {duration:150});
 libraryMotion = motion;
 motion.finished.then(() => {
  if (libraryMotion === motion) library.hidden = !open;
 }).catch(() => {});
}
libraryToggle.onclick = () => setLibrary(libraryToggle.getAttribute('aria-expanded') !== 'true');
document.addEventListener('click', event => {
 if (!event.target.closest('.library-navigation')) setLibrary(false);
});
document.addEventListener('keydown', event => {
 if (event.key !== 'Escape' || event.defaultPrevented || document.querySelector('dialog[open]')) return;
 if (libraryToggle.getAttribute('aria-expanded') !== 'true') return;
 event.preventDefault();
 setLibrary(false, true);
});
function dismissSearchOutside(open,close,contains){
 document.addEventListener('click',event=>{
  if(open()&&!contains(event.target))close(false);
 });
 document.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&!event.defaultPrevented&&open()&&!document.querySelector('dialog[open]')){
   event.preventDefault();
   close(true);
  }
 });
}
const headerSearchRoot=$('.header-search'), headerSearchForm=$('#header-search-form');
const headerSearchToggle=$('#header-search-toggle'), headerSearchClose=$('#header-search-close');
if(headerSearchRoot&&headerSearchForm&&headerSearchToggle&&headerSearchClose){
 const isOpen=()=>headerSearchRoot.classList.contains('is-open');
 const setSearch=(open,restoreFocus=false)=>{
  headerSearchRoot.classList.toggle('is-open',open);
  headerSearchForm.inert=!open;
  headerSearchForm.setAttribute('aria-hidden',String(!open));
  headerSearchToggle.setAttribute('aria-expanded',String(open));
  if(open){setLibrary(false);$('input',headerSearchForm).focus();}
  else{
   headerSearchForm.dispatchEvent(new Event('cor-search-dismiss'));
   if(restoreFocus)headerSearchToggle.focus({preventScroll:true});
  }
 };
 headerSearchToggle.onclick=()=>setSearch(!isOpen());
 headerSearchClose.onclick=()=>setSearch(false,true);
 dismissSearchOutside(isOpen,focus=>setSearch(false,focus),target=>
  headerSearchForm.contains(target)||headerSearchToggle.contains(target)||$('.global-suggestions',headerSearchRoot)?.contains(target));
}
const bookOptions=$('#book-options'),bookTrigger=$('#book-trigger');if(bookOptions){bookTrigger.onclick=()=>{bookOptions.hidden=!bookOptions.hidden;if(!bookOptions.hidden)$('[aria-selected=true]',bookOptions)?.scrollIntoView({block:'nearest'});bookTrigger.setAttribute('aria-expanded',String(!bookOptions.hidden));};document.addEventListener('click',e=>{if(!e.target.closest('.book-picker')){bookOptions.hidden=true;bookTrigger.setAttribute('aria-expanded','false')}});}
const readerControls=$('main.reader > .reader-controls');
if(readerControls&&document.body.classList.contains('reader-sticky-controls-eligible')){
 const readingBlocks=$$('#content .reading-copy');
 if(readingBlocks.length){
  const updateStickyReader=()=>{
   const first=readingBlocks[0].getBoundingClientRect();
   const last=readingBlocks[readingBlocks.length-1].getBoundingClientRect();
   const screen=document.documentElement.clientHeight||window.innerHeight;
   document.body.classList.toggle('reader-sticky-controls-active',last.bottom-first.top>=screen*1.2);
  };
  updateStickyReader();
  addEventListener('pageshow',updateStickyReader);
  addEventListener('resize',updateStickyReader,{passive:true});
  if(typeof ResizeObserver==='function'){
   const observer=new ResizeObserver(updateStickyReader);
   readingBlocks.forEach(block=>observer.observe(block));
  }
 }
}
if(readerControls){
 const form=$('.reader-search-form',readerControls), tools=$('.tools',readerControls);
 const toggle=$('#reader-search-toggle',readerControls), close=$('#reader-search-close',readerControls);
 const results=$('#reader-search-results',readerControls);
 const isOpen=()=>readerControls.classList.contains('search-open');
 const setSearch=(open,restoreFocus=false)=>{
  readerControls.classList.toggle('search-open',open);
  form.inert=!open;
  tools.inert=open;
  toggle.setAttribute('aria-expanded',String(open));
  if(open)$('input',form).focus({preventScroll:document.body.classList.contains('reader-sticky-controls-active')});
  else{
   form.dispatchEvent(new Event('cor-search-dismiss'));
   if(restoreFocus)toggle.focus({preventScroll:true});
  }
 };
 toggle.setAttribute('aria-expanded','false');
 toggle.onclick=()=>setSearch(true);
 close.onclick=()=>setSearch(false,true);
 dismissSearchOutside(isOpen,focus=>setSearch(false,focus),target=>
  form.contains(target)||toggle.contains(target)||results?.contains(target));
}
document.addEventListener('submit',e=>{const form=e.target;if(!form.matches('.page-jump'))return;e.preventDefault();const label=$('input',form).value.trim().toLowerCase();const link=$$('[data-page-label]',form.closest('dialog')).find(a=>a.dataset.pageLabel.toLowerCase()===label);if(link)location.assign(link.href);else $('[role=status]',form).textContent='Страница с таким номером не найдена.';});
const status=$('[data-action-status]');const message=text=>{if(status){status.textContent=text;setTimeout(()=>status.textContent='',2500)}};
$('[data-copy-text]')?.addEventListener('click',async()=>{try{await navigator.clipboard.writeText([$('#content [data-copy-opening]')?.dataset.copyOpening,...$$('#content .reading-copy').map(e=>{const generated=[...e.querySelectorAll('[data-sprav-generated]')];const hidden=generated.map(n=>n.hidden);generated.forEach(n=>n.hidden=true);try{return e.innerText}finally{generated.forEach((n,i)=>n.hidden=hidden[i])}})].filter(Boolean).join('\n\n'));window.corCopied($('[data-copy-text]'));message('Текст скопирован')}catch{message('Не удалось скопировать текст')}});
$('[data-copy-link]')?.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(location.href);window.corCopied($('[data-copy-link]'));message('Ссылка скопирована')}catch{message('Не удалось скопировать ссылку')}});
function wireSearch(form, root, standalone = false) {
 if (!form || !root) return;
 const input = $('input[type=search]', form);
 if (!input) return;
 let panel = $('#reader-search-results', root) || $('.global-suggestions', root);
 if (!panel) {
  panel = document.createElement('div');
  panel.className = 'global-suggestions';
  root.append(panel);
 }
 panel.hidden = true;
 let timer = null;
 let request = null;

 function dismiss(restoreFocus = false) {
  clearTimeout(timer);
  timer = null;
  request?.abort();
  request = null;
  panel.hidden = true;
  if (restoreFocus) input.focus({preventScroll:true});
 }
 form.addEventListener('cor-search-dismiss', () => dismiss());

 const closePreview = document.createElement('button');
 closePreview.type = 'button';
 closePreview.className = 'search-preview-close';
 closePreview.textContent = 'Закрыть';
 closePreview.setAttribute('aria-label', 'Закрыть подсказки поиска');
 closePreview.addEventListener('click', () => dismiss(true));
 if (standalone) {
  dismissSearchOutside(() => !panel.hidden || timer !== null, dismiss, target => root.contains(target));
 }

 input.addEventListener('input', () => {
  dismiss();
  if (input.value.trim().length < 2) return;
  timer = setTimeout(async () => {
   timer = null;
   const pending = request = new AbortController();
   const params = new URLSearchParams(new FormData(form));
   panel.replaceChildren(...(standalone ? [closePreview] : []), skeleton());
   panel.hidden = false;
   try {
    const response = await fetch(aylPublic.search + '?' + params, {signal:pending.signal});
    if (!response.ok) throw Error('Search request failed');
    const data = await response.json();
    if (pending.signal.aborted) return;
    // Keep the close button in place if the reader has focused it while loading.
    for (const child of [...panel.children]) if (child !== closePreview) child.remove();
    for (const row of data.results.slice(0, 5)) {
     const link = document.createElement('a');
     link.className = 'search-preview-link';
     link.href = row.url;
     const title = document.createElement('span');
     title.className = 'search-result-source';
     title.textContent = row.book + ' · ' + row.title;
     const snippet = document.createElement('span');
     if (row.snippetHTML) snippet.innerHTML = row.snippetHTML;
     else snippet.textContent = row.snippet;
     link.append(title, snippet);
     panel.append(link);
    }
    const all = document.createElement('a');
    all.href = aylPublic.searchPage + '?' + params;
    all.textContent = `Все результаты (${data.total}) →`;
    panel.append(all);
   } catch {
    if (!pending.signal.aborted) dismiss(panel.contains(document.activeElement));
   } finally {
    if (request === pending) request = null;
   }
  }, 220);
 });
}
if (readerControls) wireSearch($('.reader-search-form', readerControls), readerControls);
wireSearch($('#header-search-form'), $('.header-search'));
$$('.home-search form').forEach(form => wireSearch(form, form.parentElement, true));
const reader=$('main[data-current-book]');if(reader?.dataset.readerKind==='urusvati')write('ayl-wp-current-book',JSON.stringify({id:reader.dataset.currentBook,url:location.href}));
function markCurrent(root){let last={};try{last=JSON.parse(read('ayl-wp-current-book','{}'))}catch{}const current=Number(root.dataset.currentBook)>0?root.dataset.currentBook:last.id;$$('[data-notebook-row]',root).forEach(row=>{const active=row.dataset.notebookRow===current;row.classList.toggle('is-current',active);if(active){const number=$('.notebook-result-number',row);if(!number.querySelector('small')){const small=document.createElement('small');small.textContent='Сейчас читаете';number.append(small);}if(last.id===current&&last.url)$('a',row).href=last.url;}});}
$$('.notebook-browser').forEach(markCurrent);
const catalogUpdates=new WeakMap();
function catalogState(root){
 if(!catalogUpdates.has(root))catalogUpdates.set(root,{timer:null,request:null});
 return catalogUpdates.get(root);
}
async function updateCatalog(root,form){
 if(!root?.isConnected||!form)return;
 const state=catalogState(root);clearTimeout(state.timer);state.request?.abort();
 const params=new URLSearchParams(new FormData(form));
 if(Number(root.dataset.currentBook))params.set('context_book',root.dataset.currentBook);
 if(Number(root.dataset.currentCollection))params.set('context_collection',root.dataset.currentCollection);
 const pending=state.request=new AbortController();
 const results=$('.notebook-browser-results',root);
 results?.setAttribute('aria-busy','true');
 try{
  const response=await fetch(aylPublic.catalog+'?'+params,{signal:pending.signal});
  if(!response.ok)throw Error();
  const doc=new DOMParser().parseFromString(await response.text(),'text/html');
  const replacement=$('.notebook-browser',doc);
  if(!replacement||pending.signal.aborted||state.request!==pending||!root.isConnected)return;
  // Keep the original form and input alive: typing, focus and caret stay intact.
  for(const selector of ['.notebook-browser-tabs','.notebook-browser-filters','.notebook-browser-status','.notebook-browser-results']){
   const current=$(selector,root),next=$(selector,replacement);
   if(current&&next)current.innerHTML=next.innerHTML;
  }
  form.elements.tab.value=$('form',replacement).elements.tab.value;
  markCurrent(root);
  if(!root.closest('dialog'))history.replaceState({},'',aylPublic.catalog+'?'+params);
 }catch(error){if(error.name!=='AbortError'&&state.request===pending)message('Не удалось обновить каталог');}
 finally{if(state.request===pending)results?.removeAttribute('aria-busy');}
}
document.addEventListener('submit',e=>{
 if(e.target.matches('.notebook-metadata-search')){e.preventDefault();updateCatalog(e.target.closest('.notebook-browser'),e.target);}
});
document.addEventListener('input',e=>{
 if(e.target.name!=='catalog_q')return;
 const root=e.target.closest('.notebook-browser'),form=e.target.form;
 if(!root||!form)return;
 const state=catalogState(root);clearTimeout(state.timer);state.request?.abort();
 state.timer=setTimeout(()=>updateCatalog(root,form),250);
});
document.addEventListener('change',e=>{if(e.target.closest('.notebook-browser')&&e.target.matches('select'))updateCatalog(e.target.closest('.notebook-browser'),e.target.form)});
document.addEventListener('click',e=>{if(!e.target.closest('.wp-filter'))$$('.wp-filter [data-filter-toggle][aria-expanded=true]').forEach(toggle=>{toggle.setAttribute('aria-expanded','false');const menu=toggle.nextElementSibling;if(reduced())menu.hidden=true;else menu.animate([{opacity:1},{opacity:0}],{duration:150}).finished.then(()=>menu.hidden=true)});const tab=e.target.closest('[data-catalog-tab]');if(tab){const root=tab.closest('.notebook-browser'),form=$('form',root);form.elements.tab.value=tab.dataset.catalogTab;updateCatalog(root,form)}const filter=e.target.closest('[data-filter-toggle]');if(filter){const panel=filter.nextElementSibling;filter.setAttribute('aria-expanded',String(panel.hidden));panel.hidden=!panel.hidden;if(!panel.hidden&&!reduced())panel.animate([{opacity:0,transform:'translateY(-4px)'},{opacity:1,transform:'none'}],{duration:150});}const option=e.target.closest('[data-filter-value]');if(option){const form=$('form',option.closest('.notebook-browser')),wrapper=option.closest('.wp-filter');$('select',wrapper).value=option.dataset.filterValue;updateCatalog(option.closest('.notebook-browser'),form)}const info=e.target.closest('[data-book-info]');if(info){const content=$('[data-book-information]');content.textContent='Загрузка…';openPanel('book-information');fetch(aylPublic.bookInfo+info.dataset.bookInfo).then(r=>{if(!r.ok)throw Error();return r.json()}).then(r=>{content.innerHTML=r.html}).catch(()=>content.textContent='Не удалось открыть сведения о тетради.');}});
$('.cookie-settings')?.addEventListener('click',()=>$('#cookie-dialog').showModal());$('[data-cookie-close]')?.addEventListener('click',()=>$('#cookie-dialog').close());
$$('[data-home-reveal],.home-reveal,.home-journal-reveal').forEach(e=>{e.style.opacity='1';e.style.transform='none';});
})();
if(/^#(?:read|book|notebook|worlds|collection)\//.test(location.hash))fetch('/wp-json/agni/v1/legacy-route?hash='+encodeURIComponent(location.hash)).then(r=>r.json()).then(r=>{if(r.url)location.replace(r.url)}).catch(()=>{});
const sourceArticle=document.querySelector('[data-source-ranges]');
if(sourceArticle){let ranges=[];try{ranges=JSON.parse(sourceArticle.dataset.sourceRanges);}catch{}
  for(const segment of ranges.slice().sort((a,b)=>(b.start||0)-(a.start||0))){
    const paragraph=document.getElementById(segment.block_id);if(!paragraph)continue;
    if(segment.whole){paragraph.classList.add('collection-source-highlight');continue;}
    const walker=document.createTreeWalker(paragraph,NodeFilter.SHOW_TEXT|NodeFilter.SHOW_ELEMENT,{acceptNode(node){if(node.nodeType===1)return node.closest('.ayl-note,dialog')?NodeFilter.FILTER_REJECT:(node.tagName==='BR'?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_SKIP);return node.parentElement.closest('.ayl-note,dialog')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT;}});
    let current,offset=0,startNode,endNode,startOffset,endOffset;
    while(current=walker.nextNode()){const text=current.nodeType===3?current.textContent:' ';const chars=Array.from(text);if(!startNode&&segment.start>=offset&&segment.start<offset+chars.length){startNode=current;startOffset=chars.slice(0,segment.start-offset).join('').length;}if(segment.end>offset&&segment.end<=offset+chars.length){endNode=current;endOffset=chars.slice(0,segment.end-offset).join('').length;}offset+=chars.length;}
    if(startNode?.nodeType===3&&endNode?.nodeType===3){try{const range=document.createRange();range.setStart(startNode,startOffset);range.setEnd(endNode,endOffset);const mark=document.createElement('mark');mark.className='collection-source-highlight';mark.append(range.extractContents());range.insertNode(mark);}catch{}}
  }
  if(ranges.length&&!location.hash)document.getElementById(ranges[0].block_id)?.scrollIntoView({block:'center'});
}
document.querySelectorAll('[data-newsletter-open]').forEach(button=>button.addEventListener('click',()=>{const dialog=document.getElementById('newsletter-dialog');dialog.showModal();if(!matchMedia('(prefers-reduced-motion:reduce)').matches)dialog.animate([{opacity:0,transform:'translateY(8px)'},{opacity:1,transform:'none'}],{duration:220})}));
function closeNewsletter(){const d=document.getElementById('newsletter-dialog');if(!d?.open)return;if(matchMedia('(prefers-reduced-motion:reduce)').matches){d.close();return;}d.animate([{opacity:1,transform:'translateY(0)'},{opacity:0,transform:'translateY(8px)'}],{duration:180}).finished.then(()=>d.close());}
document.querySelector('[data-newsletter-close]')?.addEventListener('click',closeNewsletter);document.getElementById('newsletter-dialog')?.addEventListener('cancel',e=>{e.preventDefault();closeNewsletter()});
document.querySelector('.home-newsletter-form')?.addEventListener('submit',async event=>{event.preventDefault();const form=event.currentTarget,button=form.querySelector('button'),status=form.querySelector('[role=status]');button.disabled=true;try{const token=await fetch(aylPublic.subscribe+'-token',{method:'POST',cache:'no-store'});
if(!token.ok)throw Error('Не удалось начать подписку. Попробуйте ещё раз.');
const {nonce}=await token.json();
const response=await fetch(aylPublic.subscribe,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:form.elements.email.value,nonce})});const data=await response.json();if(!response.ok)throw Error(data.message||'Не удалось сохранить адрес');status.textContent='Спасибо за подписку!';form.elements.email.hidden=true;button.hidden=true;}catch(error){status.textContent=error.message;}finally{button.disabled=false;}});

// Animate native FAQ disclosures without removing keyboard or reduced-motion support.
document.addEventListener('click',event=>{const summary=event.target.closest('.faq-list details>summary');if(!summary)return;const details=summary.parentElement,body=[...details.children].find(n=>n!==summary);if(!body||matchMedia('(prefers-reduced-motion:reduce)').matches)return;event.preventDefault();if(details.dataset.animating)return;details.dataset.animating='true';const opening=!details.open;if(opening)details.open=true;body.style.overflow='hidden';body.animate([{height:opening?'0px':body.offsetHeight+'px',opacity:opening?0:1},{height:opening?body.scrollHeight+'px':'0px',opacity:opening?1:0}],{duration:240,easing:'cubic-bezier(.25,1,.5,1)'}).finished.then(()=>{details.open=opening;body.style.overflow='';delete details.dataset.animating;});});

document.querySelector('[data-copy-article]')?.addEventListener('click',async event=>{const button=event.currentTarget,status=document.querySelector('[data-share-status]');try{await navigator.clipboard.writeText(button.dataset.copyArticle);window.corCopied(button);status.textContent='Ссылка статьи скопирована';button.setAttribute('aria-label','Ссылка скопирована');}catch{status.textContent='Не удалось скопировать ссылку. Скопируйте адрес страницы из браузера.';}});

// Determinate reading progress for long content, separate from loading.
(()=>{
 const article=document.querySelector('.journal-article-page article');
 const main=document.querySelector('main#app,main');
 const content=article||main;
 if(!content)return;

 const bar=document.createElement('div');
 const fill=document.createElement('span');
 bar.className='reading-progress cor-page-reading-progress';
 bar.hidden=true;
 bar.setAttribute('role','progressbar');
 bar.setAttribute('aria-label','Прогресс чтения');
 bar.setAttribute('aria-valuemin','0');
 bar.setAttribute('aria-valuemax','100');
 bar.append(fill);
 document.body.append(bar);

 const top=article?document.createElement('button'):null;
 if(top){
  top.type='button';
  top.className='article-back-top';
  top.hidden=true;
  top.setAttribute('aria-label','Вернуться наверх');
  top.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 7-7 7 7M12 5v14"/></svg>';
  top.addEventListener('click',()=>window.scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'}));
  document.body.append(top);
 }

 let pending=false;
 const update=()=>{
  pending=false;
  const vh=document.documentElement.clientHeight||window.innerHeight;
  const rect=content.getBoundingClientRect();
  const distance=rect.height-vh;
  const visible=rect.height>vh*1.5;
  bar.hidden=!visible;
  if(visible){
   const value=Math.max(0,Math.min(1,-rect.top/distance));
   fill.style.transform='scaleX('+value+')';
   bar.setAttribute('aria-valuenow',String(Math.round(value*100)));
  }
  if(top)top.hidden=rect.height<=vh*2||window.scrollY<vh;
 };
 const schedule=()=>{if(!pending){pending=true;requestAnimationFrame(update)}};
 window.addEventListener('scroll',schedule,{passive:true});
 window.addEventListener('resize',schedule,{passive:true});
 window.addEventListener('load',schedule);
 window.addEventListener('pageshow',schedule);
 if(typeof ResizeObserver==='function')new ResizeObserver(schedule).observe(content);
 document.fonts?.ready.then(schedule);
 update();
})();

// The original image link remains usable without dialog support.
document.querySelectorAll('.journal-observation > a').forEach(link => {
 const image = link.querySelector('img');
 if (!image || !window.HTMLDialogElement) return;
 link.setAttribute('aria-haspopup','dialog');
 link.addEventListener('click', event => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  const viewer = document.createElement('dialog');
  viewer.className = 'journal-zoom';
  viewer.setAttribute('aria-label',image.alt);
  const close = document.createElement('button');
  close.type = 'button';
  close.textContent = '×';
  close.setAttribute('aria-label','Закрыть изображение');
  const full = new Image();
  full.alt = image.alt;
  full.src = link.href;
  viewer.append(full,close);
  viewer.addEventListener('click', () => viewer.close());
  viewer.addEventListener('close', () => viewer.remove(), {once:true});
  document.body.append(viewer);
  viewer.showModal();
 });
});
