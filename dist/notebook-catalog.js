/* One metadata index and one browser component for archive pages and the reader. */
const notebookSections={conversations:'Беседы с Учителем',additional:'Дополнительные записи',urusvati:'Записи Урусвати',working:'Рабочие и дополнительные материалы'};
const notebookNumberSort=new Intl.Collator('ru',{numeric:true,sensitivity:'base'});
function notebookNormalize(value){return String(value||'').replace(/№/g,'').normalize('NFKC').toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/\s+/g,' ').trim()}
function notebookQuery(value){return notebookNormalize(value).replace(/^тетрад[ьи]\s*/,'').replace(/^№\s*/,'').replace(/^(\d+),(\d+)/,'$1.$2').replace(/(\d)a$/,'$1а').replace(/(\d)b$/,'$1б')}
function notebookState(value={}){return {view:value.view==='books'||(!value.view&&(value.year||value.section||value.sort==='date'))?'books':'topics',year:/^(19[2-5]\d|uncertain)$/.test(value.year||'')?String(value.year):'',section:Object.hasOwn(notebookSections,value.section||'')?value.section:'',sort:value.sort==='date'?'date':'number',group:/^\d+$/.test(value.group||'')?String(value.group):'',q:String(value.q||'').slice(0,150)}}
function notebookMatches(entry,query){
 const q=notebookQuery(query);if(!q)return true;
 if(/^19\d{2}$/.test(q))return entry.years.includes(Number(q));
 if(/^\d+(?:\.\d+)?[а-я]?$/.test(q))return notebookQuery(entry.number).startsWith(q);
 const haystack=notebookNormalize([entry.number,entry.title,entry.description,entry.subtitle,entry.date,entry.displayDate].join(' '));
 return q.split(' ').every(word=>haystack.includes(word));
}
function notebookResults(entries,value){
 const state=notebookState(value),query=notebookQuery(state.q);
 return entries.filter(e=>(!state.year||(state.year==='uncertain'?e.uncertain:e.years.includes(Number(state.year))))&&(!state.section||e.section===state.section)&&notebookMatches(e,query)).sort((a,b)=>{
  const exactA=notebookQuery(a.number)===query,exactB=notebookQuery(b.number)===query;
  const dateOrder=state.sort==='date'?((a.years.length?a.order?.[0]??a.years[0]:9999)-(b.years.length?b.order?.[0]??b.years[0]:9999)||((a.order?.[1]||1)-(b.order?.[1]||1))||((a.order?.[2]||1)-(b.order?.[2]||1))):0;return Number(exactB)-Number(exactA)||dateOrder||notebookNumberSort.compare(a.number,b.number);
 });
}
function notebookParams(value){const state=notebookState(value),params=new URLSearchParams();for(const key of ['view','year','section','sort','group','q'])if(state[key]&&(key!=='view'||state[key]!=='topics')&&(key!=='sort'||state[key]!=='number'))params.set(key,state[key]);return params.toString()}
function notebookRoute(value){const query=notebookParams(value);return '#notebooks-catalog'+(query?'/'+encodeURIComponent(query):'')}
function notebookStateFromURL(){const q=new URLSearchParams(location.search);return notebookState(Object.fromEntries(['view','year','section','sort','group','q'].map(key=>[key,q.get(key)||''])))}
let notebookMemory={};try{notebookMemory=JSON.parse(sessionStorage.getItem('ay-notebook-navigation')||'{}')||{}}catch{}
function rememberNotebook(state,extra={}){notebookMemory={...notebookMemory,state:notebookState(state),...extra};try{sessionStorage.setItem('ay-notebook-navigation',JSON.stringify(notebookMemory))}catch{}}
let notebookIndexPromise;
async function notebookIndex(){
 const inline=document.querySelector('#notebook-catalog-data');if(inline){const entries=JSON.parse(inline.textContent);notebookIndexPromise=Promise.resolve(entries)}
 if(!notebookIndexPromise)notebookIndexPromise=fetch('notebook-index.json?v=20261212-1').then(r=>{if(!r.ok)throw Error('index');return r.json()}).catch(error=>{notebookIndexPromise=null;throw error});
 return notebookIndexPromise;
}
const notebookBrowsers=new WeakMap();
function notebookRow(entry,currentId,query=''){
 const current=Number(entry.id)===Number(currentId),subtitle=String(entry.subtitle||entry.description||'');
 return `<div class="notebook-result-row${current?' is-current':''}" data-notebook-row="${entry.id}"><a href="${esc(entry.url)}" data-catalog-book="${entry.id}"${current?' data-notebook-current aria-current="page"':''}><span class="notebook-result-number">Тетрадь № ${query?highlightSearch(entry.number,query):esc(entry.number)}${current?'<small>Сейчас читаете</small>':''}</span><span class="notebook-result-title">${query?highlightSearch(subtitle,query):esc(subtitle)}</span><span class="notebook-result-date">${esc(entry.displayDate||formatDisplayDate(entry.date))}${entry.uncertain?' · датировка уточняется':''}</span><span class="notebook-result-pages">${entry.pages} стр.</span></a><button type="button" data-book-info="${entry.id}" aria-label="О тетради № ${esc(entry.number)}" aria-haspopup="dialog">${'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="5" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="19" cy="12" r="1.5"/></svg>'}</button></div>`;
}
const notebookSectionDescriptions={
 conversations:['1920–1944 гг.','Ранние записи, диалоги, вопросы Елены Рерих и ответы Учителя. Материалы, часть которых вошла в книги Живой Этики.'],
 additional:['Преимущественно до 1949 г.','Материалы, ранее не публиковавшиеся и не вошедшие в основной корпус бесед или сокровенных записей.'],
 urusvati:['Преимущественно 1949–1955 гг.','Поздние записи, материалы новой ступени Учения, а также сокровенные тексты разных лет, в том числе «Огненный опыт» и космогонические материалы.'],
 working:['Разные годы','']
};
function notebookFiltersMarkup(state,expanded=false,entries=[],yearExpanded=false,sortExpanded=false){
 const yearOptions=[['','Год'],...Array.from({length:36},(_,i)=>[String(1920+i),(1920+i)+' г.']),['uncertain','Неточная датировка']];
 const arrow='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
 const selectedYear=yearOptions.find(([value])=>value===state.year)?.[1]||'Год';
 return `<div class="notebook-filter-bar"><div class="notebook-year-control"><label class="notebook-native-select${state.year?' is-selected':''}"><span class="sr-only">Год записей</span><select aria-label="Год записей" data-filter-year>${yearOptions.map(([value,label])=>`<option value="${value}"${state.year===value?' selected':''}>${label}</option>`).join('')}</select>${arrow}</label><button type="button" data-toggle-years aria-haspopup="listbox" aria-expanded="${yearExpanded}" aria-label="Год записей: ${esc(selectedYear)}" class="notebook-section-trigger notebook-year-trigger${yearExpanded||state.year?' is-selected':''}"><span class="picker-label">${esc(selectedYear)}</span>${arrow}</button>${yearExpanded?`<div class="notebook-section-menu notebook-year-menu" role="listbox" aria-label="Годы записей">${yearOptions.map(([value,label])=>`<button type="button" role="option" aria-selected="${state.year===value}" data-year="${value}">${value?esc(label):'Все годы'}</button>`).join('')}</div>`:''}</div><button type="button" data-toggle-sections aria-expanded="${expanded}" aria-label="Раздел${state.section?': '+esc(notebookSections[state.section]):''}" class="notebook-section-trigger${expanded||state.section?' is-selected':''}"><span class="picker-label">${esc(state.section?notebookSections[state.section]:'Раздел')}</span>${arrow}</button>${expanded?`<div class="notebook-section-menu" role="group" aria-label="Разделы тетрадей"><button type="button" data-section="" aria-pressed="${!state.section}" class="notebook-section-all">Все разделы</button>${Object.entries(notebookSections).map(([key,label])=>`<button type="button" data-section="${key}" aria-pressed="${state.section===key}"><span class="notebook-section-name"><span>${esc(label)}</span><b>${entries.filter(entry=>entry.section===key).length}</b></span><small>${notebookSectionDescriptions[key].map(esc).filter(Boolean).join('<br>')}</small></button>`).join('')}</div>`:''}<div class="notebook-sort-control"><button type="button" data-toggle-sort aria-haspopup="listbox" aria-expanded="${sortExpanded}" class="notebook-section-trigger notebook-sort-trigger${sortExpanded?' is-selected':''}"><span class="picker-label">${state.sort==='date'?'по дате':'по номеру'}</span>${arrow}</button>${sortExpanded?`<div class="notebook-section-menu notebook-sort-menu" role="listbox" aria-label="Порядок тетрадей"><button type="button" role="option" aria-selected="${state.sort==='number'}" data-sort="number">По номеру тетради</button><button type="button" role="option" aria-selected="${state.sort==='date'}" data-sort="date">По дате записи</button></div>`:''}</div></div>`;
}

function mountNotebookBrowser(root,entries,initial,{panel=false,currentId=null}={}){
 let state=notebookState(initial),showSections=false,showYears=false,showSort=false,menuRevision=0;notebookBrowsers.set(root,{getState:()=>state});root.dataset.wired='true';root.classList.add('notebook-browser');
 root.innerHTML=`<div class="notebook-browser-controls"><form class="notebook-metadata-search" role="search"><label class="search">${icon('search')}<input type="search" maxlength="150" placeholder="номер, название, год или тема тетради" aria-label="Поиск по каталогу тетрадей и подборок"><button type="button" data-clear-query aria-label="Очистить поиск">${icon('close')}</button></label></form><nav class="notebook-browser-tabs" aria-label="Материалы каталога"><button type="button" data-notebook-view="topics">Подборки</button><button type="button" data-notebook-view="books">Тетради</button></nav><div class="notebook-browser-filters"></div><div class="notebook-browser-status"><span role="status" aria-live="polite"></span></div></div><div class="notebook-browser-results"></div>`;
 const input=root.querySelector('input'),filters=root.querySelector('.notebook-browser-filters'),results=root.querySelector('.notebook-browser-results'),statusText=root.querySelector('[role=status]');input.value=state.q;
 function update(save=true){
  root.classList.toggle('is-searching',Boolean(state.q));
  root.querySelectorAll('[data-notebook-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.notebookView===state.view)));
  root.querySelector('[data-clear-query]').hidden=!state.q;
  filters.innerHTML='';let html='';
  if(state.q){
   const rows=notebookResults(entries,{...state,year:'',section:''}),groups=collectionManifest.groups.map(g=>({...g,topics:g.topics.filter(t=>collectionTopicMatches(t,state.q))})).filter(g=>g.topics.length),topics=groups.flatMap(g=>g.topics);
   statusText.textContent=`По всему каталогу: ${collectionCount(rows.length,'тетрадь','тетради','тетрадей')} · ${collectionCount(topics.length,'подборка','подборки','подборок')}`;
   html=`<section class="notebook-search-group"><h2>Подборки</h2>${groups.length?collectionGroupsHTML(groups,state.q):'<p>Совпадений в названиях тем нет.</p>'}</section><section class="notebook-search-group"><h2>Тетради</h2>${rows.length?rows.map(e=>notebookRow(e,currentId||notebookMemory.selectedId,state.q)).join(''):'<p>Совпадений в названиях и номерах нет.</p>'}</section>`;
  }else if(state.view==='topics'){
   statusText.textContent=collectionCount(collectionManifest.stats.topics,'тематическая подборка','тематические подборки','тематических подборок');html=collectionGroupsHTML(collectionManifest.groups,'',state.group);
  }else{
   filters.innerHTML=notebookFiltersMarkup(state,showSections,entries,showYears,showSort);
   const rows=notebookResults(entries,state),current=entries.find(e=>e.id===Number(currentId));statusText.textContent=collectionCount(rows.length,'тетрадь','тетради','тетрадей')+(state.year?' · '+(state.year==='uncertain'?'неточная датировка':state.year+' г.'):'');
   const pinned=panel&&current&&!rows.some(e=>e.id===current.id);html=(pinned?'<div class="notebook-pinned-current">'+notebookRow(current,currentId)+'</div>':'')+(rows.length?rows.map(e=>notebookRow(e,currentId||notebookMemory.selectedId)).join(''):'<p>Тетради не найдены. Измените или сбросьте фильтры.</p>');
  }
  results.innerHTML=html;wireCollectionDetails(results);
  results.querySelectorAll('.collection-group').forEach(detail=>detail.addEventListener('toggle',()=>{if(detail.open){state.group=detail.dataset.collectionGroup;rememberNotebook(state)}}));
  if(panel){const pageLink=root.closest('dialog')?.querySelector('.notebook-panel-page');if(pageLink)pageLink.href=libraryURL(notebookRoute(state))}
  if(save){rememberNotebook(state);if(!panel){history.replaceState({...history.state,ayRoute:notebookRoute(state),notebookCatalogState:state},'',libraryURL(notebookRoute(state)));libraryNavigationKey=location.href}}
 }
 async function changeMenu(change,focusSelector=''){
  const revision=++menuRevision,menu=filters.querySelector('.notebook-section-menu');
  if(menu&&!reducedMotion()){menu.getAnimations().forEach(a=>a.cancel());await menu.animate([{opacity:1,transform:'translateY(0)'},{opacity:0,transform:'translateY(-4px)'}],{duration:150,easing:'ease-in'}).finished.catch(()=>{})}
  if(revision!==menuRevision||!root.isConnected)return;change();update();
  const next=filters.querySelector('.notebook-section-menu');if(next&&!reducedMotion())next.animate([{opacity:0,transform:'translateY(-4px)'},{opacity:1,transform:'translateY(0)'}],{duration:190,easing:'ease-out'});
  if(focusSelector)root.querySelector(focusSelector)?.focus({preventScroll:true});
 }
 const dismissMenu=()=>{if(showSections||showYears||showSort)changeMenu(()=>{showSections=false;showYears=false;showSort=false})};
 input.addEventListener('input',()=>{++menuRevision;showSections=false;showYears=false;showSort=false;state.q=input.value;update()});root.querySelector('form').onsubmit=e=>{e.preventDefault();results.querySelector('a')?.focus()};
 root.addEventListener('change',e=>{if(e.target.matches('[data-filter-year]')){state.year=e.target.value;update();root.querySelector('[data-filter-year]')?.focus({preventScroll:true})}});
 root.addEventListener('pointerdown',event=>{const select=event.target.closest('[data-filter-year]');if(select)select.closest('label').dataset.open='true'});
 root.addEventListener('focusout',event=>{if(event.target.matches('[data-filter-year]'))event.target.closest('label').dataset.open='false';if((showSections||showYears||showSort)&&event.relatedTarget&&!filters.contains(event.relatedTarget))dismissMenu()});
 root.addEventListener('click',event=>{const b=event.target.closest('button');if(!b)return;
  if(b.hasAttribute('data-toggle-sections')){const opening=!showSections;changeMenu(()=>{showSections=opening;showYears=false;showSort=false});return}
  if(b.hasAttribute('data-toggle-years')){const opening=!showYears;changeMenu(()=>{showYears=opening;showSections=false;showSort=false});return}
  if(b.hasAttribute('data-toggle-sort')){const opening=!showSort;changeMenu(()=>{showSort=opening;showSections=false;showYears=false});return}
  if(b.hasAttribute('data-sort')){changeMenu(()=>{state.sort=b.dataset.sort;showSort=false},'[data-toggle-sort]');return}
  if(b.hasAttribute('data-section')){changeMenu(()=>{state.section=b.dataset.section;showSections=false},'[data-toggle-sections]');return}
  if(b.hasAttribute('data-year')){changeMenu(()=>{state.year=b.dataset.year;showYears=false},'[data-toggle-years]');return}
  if(b.hasAttribute('data-notebook-view')){state.view=b.dataset.notebookView;state.q='';input.value='';showSections=false;showYears=false;showSort=false}
  else if(b.hasAttribute('data-clear-query')){state.q='';input.value='';input.focus()}
  else return;++menuRevision;update();
 });
 root.addEventListener('keydown',event=>{
  if(event.target.matches('[data-filter-year]')&&event.key==='Escape')event.target.closest('label').dataset.open='false';
  if(event.key==='Escape'&&(showSections||showYears||showSort)){event.preventDefault();event.stopPropagation();const focus=showYears?'[data-toggle-years]':showSort?'[data-toggle-sort]':'[data-toggle-sections]';changeMenu(()=>{showSections=false;showYears=false;showSort=false},focus)}
  else if(event.target.closest('[data-toggle-years]')&&event.key==='ArrowDown'){event.preventDefault();changeMenu(()=>{showYears=true;showSections=false;showSort=false},'[data-year][aria-selected=true]')}
  else if(event.target.closest('.notebook-section-menu')&&['ArrowDown','ArrowUp','Home','End'].includes(event.key)){event.preventDefault();const buttons=[...event.target.closest('.notebook-section-menu').querySelectorAll('button')],index=buttons.indexOf(event.target);buttons[event.key==='Home'?0:event.key==='End'?buttons.length-1:(index+(event.key==='ArrowDown'?1:-1)+buttons.length)%buttons.length].focus()}
 });
 const outside=event=>{if(!root.isConnected){document.removeEventListener('pointerdown',outside);return}if(!filters.contains(event.target))dismissMenu()};document.addEventListener('pointerdown',outside);
 update(false);return {getState:()=>state};
}

let notebookCatalogMarkup;
async function renderNotebookCatalog(token){
 document.title='Тетради Урусвати — каталог по разделам и годам';app.className='notebook-catalog-page';
 if(!app.querySelector('#notebook-catalog-data')){
  app.innerHTML=loader();if(!notebookCatalogMarkup)notebookCatalogMarkup=fetch('notebook-catalog-content.html?v=20261212-1').then(r=>{if(!r.ok)throw Error('catalog');return r.text()}).catch(error=>{notebookCatalogMarkup=null;throw error});
  try{const markup=await notebookCatalogMarkup;if(token!==request)return;app.innerHTML=markup}catch{if(token===request)app.innerHTML='<h1>Тетради Урусвати</h1><p>Не удалось загрузить каталог. Обновите страницу.</p>';return}
 }
 if(token!==request)return;
 const [entries]=await Promise.all([notebookIndex(),collectionIndex()]);if(token!==request)return;
 const root=app.querySelector('.notebook-catalog-browser');mountNotebookBrowser(root,entries,notebookStateFromURL());
 const restore=history.state?.notebookCatalogScroll;if(Number.isFinite(restore))requestAnimationFrame(()=>window.scrollTo(0,restore));
}
let notebookPanel=null,notebookPanelRequest=0;
function closeNotebookPanel(immediate=false){
 ++notebookPanelRequest;const state=notebookPanel;if(!state||state.closing)return;state.closing=true;state.trigger?.setAttribute('aria-expanded','false');
 const finish=()=>{state.dialog.close();state.dialog.remove();if(notebookPanel===state)notebookPanel=null;state.trigger?.isConnected&&state.trigger.focus({preventScroll:true})};
 if(immediate||reducedMotion())finish();else state.dialog.animate([{opacity:1,transform:'translateX(0)'},{opacity:0,transform:'translateX(24px)'}],{duration:180,easing:'ease-in'}).finished.then(finish).catch(finish);
}
async function openNotebookPanel(trigger,initial){
 if(notebookPanel)return;const token=++notebookPanelRequest;trigger?.setAttribute('aria-busy','true');let entries;
 try{[entries]=await Promise.all([notebookIndex(),collectionIndex()])}catch{status('Не удалось загрузить каталог. Попробуйте ещё раз.');return}finally{trigger?.removeAttribute('aria-busy')}
 if(token!==notebookPanelRequest)return;
 if(!drawer.hidden)setMenu(false);closeReaderSearch();
 const dialog=document.createElement('dialog');dialog.className='notebook-catalog-dialog';dialog.setAttribute('aria-label','Каталог тетрадей Урусвати');
 dialog.innerHTML=`<div class="notebook-panel-heading"><h2>Тетради Урусвати</h2><button type="button" class="notebook-panel-close" aria-label="Закрыть каталог">${icon('close')}</button></div><div class="notebook-panel-browser"></div><a class="notebook-panel-page information-button" href="${libraryURL(notebookRoute(notebookMemory.state||{}))}">Поиск по тетрадям Урусвати</a>`;
 document.body.append(dialog);notebookPanel={dialog,trigger};trigger?.setAttribute('aria-expanded','true');
 mountNotebookBrowser(dialog.querySelector('.notebook-panel-browser'),entries,initial||notebookMemory.state||{view:'topics'},{panel:true,currentId:currentBook?.id});
 dialog.querySelector('.notebook-panel-close').onclick=()=>closeNotebookPanel();dialog.addEventListener('cancel',event=>{event.preventDefault();event.stopPropagation();closeNotebookPanel()});
 dialog.addEventListener('click',event=>{if(event.target===dialog){const r=dialog.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right)closeNotebookPanel()}});
 dialog.showModal();dialog.querySelector('input').focus({preventScroll:true});dialog.querySelector('[aria-current=page]')?.scrollIntoView({block:'center'});
 if(!reducedMotion())dialog.animate([{opacity:0,transform:'translateX(24px)'},{opacity:1,transform:'translateX(0)'}],{duration:240,easing:'ease-out'});animatePanelContent(dialog);
}
function wireNotebookReader(){
 if(currentBook?.kind!=='archive-notebook')return;
 const controls=document.querySelector('.reader-controls');controls.classList.add('notebook-reader-controls');
 const trigger=document.querySelector('#book-trigger');trigger.querySelector('svg')?.remove();trigger.insertAdjacentHTML('beforeend',icon('menu'));trigger.setAttribute('aria-haspopup','dialog');trigger.onclick=()=>openNotebookPanel(trigger);trigger.onkeydown=e=>{if(e.key==='ArrowDown'){e.preventDefault();openNotebookPanel(trigger)}};
 const list=document.querySelector('#book-options');if(list)list.remove();
 const link=document.querySelector('.book-heading h1 a');if(link)link.href=libraryURL(notebookRoute(notebookMemory.state||{}));
 controls.querySelector('.notebook-reader-context')?.remove();
}
function notebookSpreadLabel(row,index){return String(row.navLabel||row.spread||row.coordinate||index+1)}
function notebookSpreadIndex(rows,value){const query=notebookQuery(value).replace(/\s/g,'').replace(/[–—]/g,'-');return readingOrder(rows).find(i=>notebookQuery(notebookSpreadLabel(rows[i],i)).replace(/\s/g,'').replace(/[–—]/g,'-')===query)}
function wireNotebookJump(){
 if(currentBook?.kind!=='archive-notebook')return;
 const form=document.createElement('form');form.className='notebook-spread-jump';form.innerHTML='<label><span class="sr-only">Номер страницы</span><input name="spread" aria-label="Номер страницы" placeholder="Перейти к странице…" autocomplete="off" required></label><button type="submit">Перейти</button><span role="status"></span>';
 const search=drawer.querySelector('.search');search.before(form);search.remove();
 form.onsubmit=event=>{event.preventDefault();const index=notebookSpreadIndex(currentRows,form.elements.spread.value);if(index===undefined){form.querySelector('[role=status]').textContent='Такого номера нет в этой тетради.';return}setMenu(false);navigateLibrary('#read/'+currentBook.id+'/'+index)};
}

document.addEventListener('click',event=>{
 const link=event.target.closest('a[data-catalog-book]');if(!link)return;
 const root=link.closest('.notebook-browser');if(!root)return;const browser=notebookBrowsers.get(root);if(!browser)return;
 if(root.closest('.notebook-catalog-dialog')&&link.hasAttribute('data-notebook-current')&&!event.ctrlKey&&!event.metaKey){event.preventDefault();closeNotebookPanel();return}
 const state=browser.getState();rememberNotebook(state,{selectedId:Number(link.dataset.catalogBook)});
 if(root.closest('main'))history.replaceState({...history.state,notebookCatalogState:state,notebookCatalogScroll:window.scrollY},'',location.href);
},true);
window.addEventListener('library:navigate',()=>closeNotebookPanel(true));
