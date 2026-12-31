/* Authenticated personal data. Legacy records remain intact; rendering uses sanitized HTML. */
(()=>{'use strict';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],clone=x=>JSON.parse(JSON.stringify(x));
const empty=()=>({favorites:[],library:{categories:[],removedCategories:[],items:{}},bookmarks:[]});let user=null,csrf='',state=empty(),revision=0,html={},bridgeOwners=[],busy=false,ready=false;
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
async function api(path,data){const response=await fetch(aylAccounts.api+path,{credentials:'same-origin',cache:'no-store',headers:{...(data?{'Content-Type':'application/json'}:{}),'X-Account-Id':user?.id||'','X-CSRF-Token':csrf},...(data?{method:'POST',body:JSON.stringify(data)}:{})});const v=await response.json();if(!response.ok){const error=Error(v.message||'Не удалось выполнить запрос');error.status=response.status;error.data=v.data;throw error;}return v;}
function notice(text,error=false){$$('[data-personal-status]').forEach(n=>{n.textContent=text;n.classList.toggle('reader-account-error',error)});}
function favoriteKey(url) {
 let address;
 try { address = new URL(url, location.origin); }
 catch { return url; }
 address.searchParams.delete('q');
 address.searchParams.sort();
 return address.origin + address.pathname.replace(/\/$/, '') + address.search + address.hash;
}
function favoriteFolders(entry) {
 const other = Array.isArray(entry?.otherCategories) ? entry.otherCategories : [];
 return [entry?.category, ...other].filter(Boolean);
}
function setFavoriteFolders(entry, folders) {
 const [category = '', ...otherCategories] = [...new Set(folders.filter(Boolean))];
 entry.category = category;
 entry.otherCategories = otherCategories;
}
function mergeFavoriteDuplicates(draft) {
 const groups = new Map();
 const items = draft.library.items;
 draft.favorites = draft.favorites.filter(row => {
  const key = favoriteKey(row.url);
  const known = groups.get(key) || [];
  groups.set(key, known);
  const entry = items[row.url];
  const match = known.find(previous => {
   if (previous.url === row.url) return true;
   // Offsets from a different version of the text need manual review.
   return previous.text === row.text || !entry?.annotations?.length;
  });
  if (!match) {
   known.push(row);
   return true;
  }
  if (match.url !== row.url && entry) {
   const target = items[match.url] ??= {category:'', annotations:[]};
   const annotations = [...(target.annotations || [])];
   for (const note of entry.annotations || []) {
    const previous = annotations.find(other => other.id === note.id);
    if (!previous) annotations.push(note);
    else if (JSON.stringify(previous) !== JSON.stringify(note)) annotations.push({...note,id:favoriteId()});
   }
   if (annotations.length > 1000) {
    known.push(row);
    return true;
   }
   target.annotations = annotations;
   setFavoriteFolders(target, [...favoriteFolders(target), ...favoriteFolders(entry)]);
   delete items[row.url];
  }
  return false;
 });
 return draft;
}
async function refresh(){const v=await api('session');user=v.user;bridgeOwners=v.bridgeOwners||[];csrf=v.csrf||'';state=mergeFavoriteDuplicates(v.state||empty());state.bookmarks??=[];revision=v.revision||0;html=v.favoriteHTML||{};ready=true;renderHeader();renderSaved();renderProfile();renderActions();}
async function change(mutation){if(!user){login();return false;}if(busy){notice('Подождите завершения сохранения.');return false;}busy=true;notice('Сохраняем…');try{for(let attempt=0;attempt<3;attempt++){const draft=clone(state);mutation(draft);mergeFavoriteDuplicates(draft);try{const v=await api('state',{revision,state:draft});state=draft;revision=v.revision;notice('Сохранено в профиле');await refresh();return true;}catch(error){if(error.status!==409)throw error;const v=await api('state');state=mergeFavoriteDuplicates(v.state);revision=v.revision;}}throw Error('Данные изменились. Повторите сохранение.');}catch(error){notice(error.message,true);return false;}finally{busy=false;}}
let sheet=null;function close(){if(!sheet)return;const d=sheet;sheet=null;const finish=()=>{d.close();d.remove()};if(matchMedia('(prefers-reduced-motion:reduce)').matches)finish();else d.animate([{opacity:1,transform:'translateX(0)'},{opacity:0,transform:'translateX(20px)'}],{duration:220}).finished.then(finish);}
function open(title, centered=false){close();const menu=$('#site-menu');if(menu?.open)menu.close();const d=el('dialog',undefined,'reader-account-sheet'+(centered?' favorite-dialog':''));const heading=el('div',undefined,'reader-account-heading'),h=el('h2',title),x=el('button','×');const icon=$('.site-menu-close svg');if(icon)x.replaceChildren(icon.cloneNode(true));x.setAttribute('aria-label','Закрыть профиль');x.onclick=close;heading.append(h,x);const body=el('div');d.append(heading,body);document.body.append(d);sheet=d;d.addEventListener('cancel',e=>{e.preventDefault();close()});d.showModal();if(!matchMedia('(prefers-reduced-motion:reduce)').matches){d.animate([{opacity:0,transform:'translateX(32px)'},{opacity:1,transform:'none'}],{duration:350,easing:'cubic-bezier(.16,1,.3,1)'});[heading,body].forEach((n,i)=>n.animate([{opacity:0,transform:'translateY(-8px)'},{opacity:1,transform:'none'}],{delay:65+i*40,duration:230,fill:'both'}));}return body;}
function field(form,label,name,type='text',value=''){const l=el('label',label),i=el('input');i.name=name;i.type=type;i.required=true;i.value=value;l.append(i);form.append(l);return i;}
function button(text,fn,cls='pill'){const b=el('button',text,cls);b.type='button';b.onclick=fn;return b;}
function statusNode(root){const n=el('p',undefined,'reader-account-status');n.dataset.personalStatus='';n.setAttribute('role','status');root.append(n);return n;}
function login(){const body=open('Библиотека');let mode='login',email='',name='';function form(){body.replaceChildren();body.append(el('p','Сохраняйте избранное, папки, пометки и закладки в профиле.'));const tabs=el('div',undefined,'account-tabs');for(const [value,text] of [['login','Вход'],['register','Регистрация']]){const b=button(text,()=>{email=$('[name=email]',body)?.value||email;name=$('[name=name]',body)?.value||name;mode=value;form()},'account-tab');b.setAttribute('aria-selected',String(mode===value));tabs.append(b);}body.append(tabs);const f=el('form',undefined,'account-form');if(mode==='register')field(f,'Имя','name','text',name).maxLength=60;field(f,'Электронная почта','email','email',email);const s=el('button','Получить код','account-primary');s.type='submit';f.append(s);body.append(f);const error=statusNode(body);body.append(el('p','Пароль не нужен. Отправим на почту пятизначный код.','account-caption'));if(aylAccounts.local)body.append(el('p','Локальная проверка: письма остаются в тестовом почтовом ящике и не отправляются в интернет.','account-dev-note'));f.onsubmit=async e=>{e.preventDefault();s.disabled=true;email=f.elements.email.value;name=f.elements.name?.value||name;try{const v=await api('request',{email,name,mode});code(v.challenge);}catch(err){error.textContent=err.message;}finally{s.disabled=false}};}
function code(challenge){body.replaceChildren(el('p','Проверьте почту. Введите пятизначный код.'));const f=el('form',undefined,'account-form'),input=field(f,'Код из письма','code');input.inputMode='numeric';input.maxLength=5;input.pattern='[0-9]{5}';const submit=el('button','Войти','account-primary');submit.type='submit';f.append(submit);body.append(f);const error=statusNode(body);if(aylAccounts.local)body.append(button('Открыть тестовое письмо',async()=>{try{const v=await api('local-mail/'+challenge);const p=el('p',v.code,'account-code');p.setAttribute('aria-label','Код тестового письма');body.append(p);}catch(err){error.textContent=err.message;}}));body.append(button('Изменить адрес',form));f.onsubmit=async e=>{e.preventDefault();submit.disabled=true;try{await api('verify',{challenge,code:input.value});await refresh();close();}catch(err){error.textContent=err.message;}finally{submit.disabled=false}};input.focus();}form();}
function renderHeader(){const root=$('#site-menu-user');if(!root)return;root.replaceChildren();const link=el('a',user?user.name:'Вход','site-profile-name');link.href=aylAccounts.home+'profile/'+(user?'':'?login=1');link.dataset.readerAccountEntry='';root.append(link);if(user){root.append(el('span',user.email,'site-profile-email'));if(user.journal){const desk=el('a',user.journal,'journal-access');desk.href=aylAccounts.home+'redaction/';root.append(desk);}if(user.adminUrl){const admin=el('a','Админка','journal-access');admin.href=user.adminUrl;root.append(admin);}}
const exit=$('#site-menu [data-reader-account-logout]'),social=$('#site-menu .site-menu-social');
if(exit)exit.hidden=!user;
if(social)social.hidden=!!user;
}
async function logout(){if(busy)return;try{if(!ready)await refresh();await api('logout',{});await refresh();close();const menu=$('#site-menu');if(menu?.open)menu.close();}catch(error){const root=$('#site-menu-user');if(root){const status=$('[data-personal-status]',root)||statusNode(root);status.textContent=error.message;}}}
function profile(){const root=open('Профиль');profileBody(root);}
function profileBody(root){root.replaceChildren();if(!user){root.append(el('p','Войдите, чтобы открыть профиль.'),button('Войти',login));return;}const f=el('form',undefined,'account-form');field(f,'Имя','name','text',user.name).maxLength=60;const mail=field(f,'Электронная почта','email','email',user.email);mail.readOnly=true;const save=el('button','Сохранить','account-primary');save.type='submit';f.append(save);root.append(f);statusNode(root);f.onsubmit=async e=>{e.preventDefault();try{await api('profile',{name:f.elements.name.value});await refresh();notice('Профиль обновлён');}catch(error){notice(error.message,true)}};root.append(el('p',`${state.favorites.length} записей избранного · ${state.bookmarks.length} закладок · ${state.library.categories.length} папок`));if(aylAccounts.local&&(user.legacyId||user.canMigrate)){if(aylAccounts.bridgeReady)root.append(button('Перенести закладки из прежней версии',()=>bridge(root)));else root.append(el('p','Перенос закладок прежнего браузера подготовлен. Осталось подключить временную страницу переноса.','account-caption'));}root.append(button('Выход',logout));}
function renderProfile(){$$('[data-reader-profile]').forEach(profileBody);}
async function href(item,a){if(item.href){const u=new URL(item.href,aylAccounts.home);if(u.origin===location.origin){a.href=u.href;return;}}if(item.hash?.startsWith('#wp/')){a.href=aylAccounts.home+'?p='+item.hash.slice(4).split('/')[0]+(item.hash.split('/')[2]?'&item='+item.hash.split('/')[2]:'');return;}try{const v=await fetch(aylAccounts.home+'wp-json/agni/v1/legacy-route?hash='+encodeURIComponent(item.hash)).then(r=>r.json());if(v.url)a.href=v.url;else{a.removeAttribute('href');a.title='Источник требует проверки';}}catch{a.removeAttribute('href');}}
function highlight(root, notes) {
 const text = root.textContent;
 const ranges = notes.flatMap(note => {
  let start = note.start;
  if (text.slice(start,note.end) !== note.quote) {
   start = text.indexOf(note.quote);
   if (start < 0 || start !== text.lastIndexOf(note.quote)) return [];
  }
  return [{...note,start,end:start+note.quote.length}];
 });
 if (!ranges.length) return;
 const walker = document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
 const nodes = [];
 while (walker.nextNode()) nodes.push(walker.currentNode);
 let start = 0;
 for (const node of nodes) {
  const end = start + node.length;
  const hits = ranges.filter(range=>range.start<end&&range.end>start);
  if (hits.length) {
   const edges = [...new Set([start,end,...hits.flatMap(range=>[Math.max(start,range.start),Math.min(end,range.end)])])].sort((a,b)=>a-b);
   const fragment = document.createDocumentFragment();
   for (let index=0;index<edges.length-1;index++) {
    const from = edges[index], to = edges[index+1];
    const chunk = text.slice(from,to);
    const covered=hits.filter(range=>range.start<to&&range.end>from);
    if(!covered.length){fragment.append(chunk);continue;}
    const mark=el('mark',chunk,'favorite-mark');
    mark.classList.toggle('has-comment',covered.some(note=>note.comment));
    mark.classList.toggle('comment-only',covered.every(note=>note.highlight===false));
    mark.dataset.annotationIds=covered.map(note=>note.id).join(' ');
    mark.tabIndex=0;
    mark.setAttribute('role','button');
    mark.setAttribute('aria-label','Действия с отмеченным фрагментом');
    fragment.append(mark);
   }
   node.replaceWith(fragment);
  }
  start = end;
 }
}
let favoriteFolder = '', favoriteQuery = '', favoriteSearchOpen = false;
const expandedFavorites = new Set();

function savedIcon(name) {
 const shapes = {
  copy:'<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
  book:'<path d="M12 6c-3-3-7-3-10-2v15c3-1 7-1 10 2 3-3 7-3 10-2V4c-3-1-7-1-10 2v15"/>',
  link:'<path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  bookmark:'<path fill="currentColor" d="M6 3h12v18l-6-4-6 4Z"/>',
  star:'<path d="m12 2 3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z"/>',
  plus:'<path d="M5 12h14M12 5v14"/>',minus:'<path d="M5 12h14"/>',
  search:'<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/>',
  close:'<path d="M6 6l12 12M18 6 6 18"/>'
 };
 return '<svg viewBox="0 0 24 24" aria-hidden="true">'+shapes[name]+'</svg>';
}
function iconButton(name, label, action) {
 const control = button('', action, 'favorite-icon');
 control.setAttribute('aria-label', label);
 control.title = label;
 control.innerHTML = savedIcon(name);
 return control;
}
function wireFavoritePicker(root,onSelect){const trigger=root.querySelector('.site-picker-trigger'),list=root.querySelector('.site-picker-options');let transition=0;const close=()=>{const token=++transition;trigger.setAttribute('aria-expanded','false');if(list.hidden)return;list.getAnimations().forEach(a=>a.cancel());if(matchMedia('(prefers-reduced-motion:reduce)').matches){list.hidden=true;return}list.animate([{opacity:1,transform:'translateY(0)'},{opacity:0,transform:'translateY(-3px)'}],{duration:200,easing:'ease-in',fill:'forwards'}).finished.then(()=>{if(token===transition)list.hidden=true}).catch(()=>{})};const open=()=>{++transition;list.getAnimations().forEach(a=>a.cancel());list.hidden=false;trigger.setAttribute('aria-expanded','true');if(!matchMedia('(prefers-reduced-motion:reduce)').matches)list.animate([{opacity:0,transform:'translateY(-4px)'},{opacity:1,transform:'translateY(0)'}],{duration:280,easing:'cubic-bezier(.22,1,.36,1)'});(list.querySelector('[aria-selected=true]')||list.querySelector('[role=option]'))?.focus({preventScroll:true})};trigger.onclick=()=>trigger.getAttribute('aria-expanded')==='true'?close():open();trigger.onkeydown=e=>{if(e.key==='ArrowDown'){e.preventDefault();open()}};list.querySelectorAll('[role=option]').forEach(button=>button.onclick=()=>{list.querySelectorAll('[role=option]').forEach(el=>el.setAttribute('aria-selected',el===button));trigger.querySelector('span').textContent=button.textContent;close();onSelect(button.dataset.categoryValue);trigger.focus({preventScroll:true})});list.onkeydown=e=>{const items=[...list.querySelectorAll('button')],i=items.indexOf(document.activeElement);if(e.key==='Escape'){e.stopPropagation();close();trigger.focus()}else if(['ArrowDown','ArrowUp','Home','End'].includes(e.key)){e.preventDefault();items[e.key==='Home'?0:e.key==='End'?items.length-1:(i+(e.key==='ArrowDown'?1:-1)+items.length)%items.length].focus()}};root.addEventListener('focusout',e=>{if(!root.contains(e.relatedTarget)&&e.relatedTarget)close()});root.closePicker=close;return close}
document.addEventListener('click',event=>{
 for(const root of $$('.favorite-category-picker:has([aria-expanded=true])')){
  if(!root.contains(event.target))root.closePicker();
 }
});
function favoritePicker(label, first, value, update, item) {
 const root=el('div',undefined,'book-picker favorite-category-picker');
 const trigger=button('',null,'pill site-picker-trigger');
 trigger.setAttribute('aria-label',label);
 trigger.setAttribute('aria-haspopup','listbox');
 trigger.setAttribute('aria-expanded','false');
 trigger.innerHTML='<span class="picker-label"></span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
 const menu=el('div',undefined,'site-picker-options');
 menu.hidden=true;
 menu.setAttribute('role','listbox');
 menu.setAttribute('aria-label',label);
 for(const category of [{id:'',name:first},...state.library.categories]){
  const option=button(category.name,null,'');
  option.dataset.categoryValue=category.id;
  option.setAttribute('role','option');
  option.setAttribute('aria-selected',category.id===(value||''));
  if(category.id===(value||''))trigger.firstChild.textContent=category.name;
  menu.append(option);
 }
 if(item)menu.append(el('hr',undefined,'folder-menu-divider'),button('+ Создать папку',()=>{root.closePicker();folder(item)},'folder-menu-create'));
 root.append(trigger,menu);
 wireFavoritePicker(root,update);
 return root;
}
function removeFavoriteFolder() {
 const category = state.library.categories.find(entry => entry.id === favoriteFolder);
 if(!category)return;
 confirmFavoriteAction('Удалить папку «'+category.name+'»?','Отрывки останутся в избранном.',async()=>await change(draft=>{
  draft.library.categories = draft.library.categories.filter(entry => entry.id !== category.id);
  draft.library.removedCategories ??= [];
  if (!draft.library.removedCategories.some(entry => entry.id === category.id)) draft.library.removedCategories.push(category);
  for (const entry of Object.values(draft.library.items)) setFavoriteFolders(entry,favoriteFolders(entry).filter(id=>id!==category.id));
 })?'':'Не удалось удалить папку');
}
function favoriteCard(item,bookmark=false) {
 const card = el('article', undefined, 'card favorite-card');
 const header = el('div', undefined, 'favorite-heading');
 const title = el('button', [item.book, item.title].filter(Boolean).join(' · ') || 'Сохранённый отрывок', 'favorite-label');
 title.type = 'button';
 const actions = el('div', undefined, 'actions');
 const body = el('div', undefined, 'favorite-text');
 const detail = el('div', undefined, 'favorite-details');
 const personal = state.library.items[item.url] || {category:'',annotations:[]};

 const key = bookmark ? item.hash : item.url;
 if(bookmark)card.classList.add('bookmark-card');
 body.dataset.verbatim = '';
 if(bookmark)body.textContent=item.text||'';
 else if (Object.hasOwn(html, item.url) && html[item.url]) body.innerHTML = html[item.url];
 else body.textContent = item.text || '';
 const openBook = el('a', undefined, 'favorite-icon favorite-open-icon');
 openBook.innerHTML = savedIcon('book');
 openBook.setAttribute('aria-label', 'Открыть в книге');
 openBook.title = 'Открыть в книге';
 href(item, openBook).then(()=>{
  if(bookmark && openBook.href && (!item.readerTitle||!item.text))loadBookmark(card,title,body,openBook.href,item);
 }).catch(()=>{});
 if(item.readerTitle)title.textContent=readerPath(item.book,item.readerTitle,item.title);
 async function copy(value,control) {
  try { await navigator.clipboard.writeText(value); window.corCopied(control); notice('Скопировано'); }
  catch { notice('Не удалось скопировать', true); }
 }
 if(bookmark){
  actions.append(openBook,iconButton('bookmark','Удалить закладку',()=>change(draft=>{
   draft.bookmarks=draft.bookmarks.filter(entry=>entry.hash!==item.hash);
  })));
 }else actions.append(
  iconButton('copy','Копировать текст',event=>copy(body.innerText,event.currentTarget)),
  openBook,
  iconButton('link','Копировать ссылку',event=>{ if(openBook.hasAttribute('href')) copy(openBook.href,event.currentTarget); }),
  iconButton('star','Убрать из избранного',()=>{
   confirmFavoriteAction('Удалить из избранного?','Запись будет удалена из избранного.',async()=>{
    return await change(draft=>{draft.favorites=draft.favorites.filter(entry=>entry.url!==item.url)})?'':'Не удалось удалить отрывок';
   });
  })
 );
 header.append(title,actions);
 if(!bookmark){
  const tools=el('div',undefined,'favorite-card-tools');
  tools.append(state.library.categories.length ? favoritePicker('Папка отрывка','Без папки',personal.category,value=>change(draft=>{
    draft.library.items[item.url]??={category:'',annotations:[]};
    setFavoriteFolders(draft.library.items[item.url],[value]);
  }),item) : button('+ Создать папку',()=>folder(item),'pill favorite-create-folder'));
  detail.append(tools,el('div',undefined,'favorite-comments'));
  highlight(body,personal.annotations||[]);
 }
 function setExpanded(open) {
  card.classList.toggle('expanded',open);
  title.setAttribute('aria-expanded',String(open));
  if(open) expandedFavorites.add(key); else expandedFavorites.delete(key);
 }
 title.onclick = () => setExpanded(!card.classList.contains('expanded'));
 body.onclick = event => {
  if(getSelection()?.toString())return;
  if(!bookmark && event.target.closest('.favorite-mark'))openFavoriteTextMenu(card,item,event);
  else if(!event.target.closest('a,button'))setExpanded(bookmark?!card.classList.contains('expanded'):true);
 };
 card.append(header,body,detail);
 if(!bookmark){
  renderFavoriteComments(card,item);
  selectionItems.set(card,item);
  body.oncontextmenu=event=>{
   if(!favoriteSelection(card)&&!event.target.closest('.favorite-mark'))return;
   if(!favoriteTouchMenu())event.preventDefault();
   setExpanded(true);
   openFavoriteTextMenu(card,item,event);
  };
  body.onkeydown=event=>{
   if(event.target.closest('.favorite-mark')&&['Enter',' '].includes(event.key)){
    event.preventDefault();openFavoriteTextMenu(card,item,event);
   }
  };
 }
 setExpanded(expandedFavorites.has(key));
 return card;
}
function renderFavorites(root) {
 root.classList.add('favorite-library');
 if (favoriteFolder && !state.library.categories.some(entry=>entry.id===favoriteFolder)) favoriteFolder = '';
 const intro = el('div',undefined,'favorite-account-intro');
 const explanation = el('p','Сохраняйте отрывки, выделяйте важное и оставляйте комментарии к выбранным фрагментам. ');
 if (user) explanation.append('Избранное, папки и комментарии сохраняются в вашем профиле.');
 else explanation.append(button('Зарегистрируйтесь или войдите',login,'favorite-login'),', чтобы избранное не потерялось и было одинаковым на всех ваших устройствах.');
 intro.append(explanation);
 root.append(intro);
 statusNode(root);
 const controls = el('div',undefined,'favorite-controls');
 const toolbar = el('div',undefined,'favorite-toolbar');
 const search = el('form',undefined,'favorite-search');
 search.setAttribute('role','search');
 const input = el('input');
 input.type = 'search';
 input.placeholder = 'Поиск в избранном';
 input.setAttribute('aria-label','Поиск в избранном');
 input.value = favoriteQuery;
 const cards = el('div',undefined,'cards');
 const summary = el('p',undefined,'search-summary');
 summary.setAttribute('role','status');
 function renderCards() {
  const query = favoriteQuery.trim().toLocaleLowerCase('ru');
  const list = [...state.favorites].reverse().sort((a,b)=>(Number(b.savedAt)||0)-(Number(a.savedAt)||0))
   .filter(item => (!favoriteFolder || favoriteFolders(state.library.items[item.url]).includes(favoriteFolder))
      && [item.book,item.title,item.text].join(' ').toLocaleLowerCase('ru').includes(query));
  cards.replaceChildren(...(list.length ? list.map(item=>favoriteCard(item)) : [el('p',state.favorites.length?'В этой папке пока нет отрывков, соответствующих поиску.':'Здесь появятся сохранённые отрывки.')]));
  summary.hidden = !query;
  summary.textContent = 'Найдено: '+list.length;
 }
 const remove = iconButton('minus','Удалить выбранную папку',removeFavoriteFolder);
 const toggle = iconButton('search','Поиск в избранном',()=>showSearch(true,true));
 toggle.classList.add('favorite-search-toggle');
 function showSearch(open, focus, reset = focus) {
  favoriteSearchOpen = open;
  search.hidden = !open;
  toolbar.hidden = open;
  toggle.setAttribute('aria-expanded',String(open));
  if (focus) (open ? input : toggle).focus();
  if (!open && reset) { input.value = favoriteQuery = ''; renderCards(); }
 }
 toolbar.append(favoritePicker('Папки избранного','Все папки',favoriteFolder,value=>{
  favoriteFolder=value;
  remove.hidden=!value;
  renderCards();
 }),iconButton('plus','Добавить папку',()=>user?folder():login()),remove,toggle);
 remove.hidden = !favoriteFolder;
 search.append(input,iconButton('close','Закрыть поиск',()=>showSearch(false,true)));
 search.addEventListener('cor-search-dismiss',()=>showSearch(false,false,true));
 search.onsubmit = event => event.preventDefault();
 search.onkeydown = event => { if(event.key==='Escape') showSearch(false,true); };
 input.oninput = () => { favoriteQuery=input.value; renderCards(); };
 controls.append(toolbar,search);
 root.append(controls,summary,cards);
 showSearch(favoriteSearchOpen,false);
 renderCards();
}
document.addEventListener('click',event=>{
 const search=$('.favorite-search:not([hidden])');
 if(search&&!search.contains(event.target)&&!event.target.closest('.favorite-search-toggle')){
  search.dispatchEvent(new Event('cor-search-dismiss'));
 }
});
function renderSaved() {
 for (const root of $$('[data-saved-list]')) {
  if(root.dataset.savedList==='bookmarks')bookObserver.disconnect();
  root.replaceChildren();
  if (root.dataset.savedList === 'favorites') { renderFavorites(root); continue; }
  statusNode(root);
  if (!user) {
   root.append(el('p','Войдите, чтобы открыть закладки своего профиля.'),button('Войти',login));
   continue;
  }
  if (!state.bookmarks.length) root.append(el('p','Здесь пока нет сохранённых записей.'));

  root.classList.add('favorite-library','bookmark-library');
  const cards=el('div',undefined,'cards');
  for(const item of state.bookmarks)cards.append(favoriteCard(item,true));
  root.append(cards);
 }
}
function readerPath(section,book,label){
 const clean=value=>String(value||'').replace(/\s+/g,' ').trim();
 const parts=[clean(section),clean(book),clean(label)].filter(Boolean);
 if(parts.length>1 && /^\d+$/.test(parts.at(-1)))parts[parts.length-1]='§ '+parts.at(-1);
 if(parts.length>1 && parts[1].toLowerCase().startsWith(parts[0].toLowerCase()))parts.shift();
 return [...new Set(parts)].join(' · ');
}
// Older bookmarks can lack the book title or even the saved text. Read only visible cards.
const pendingBooks=new WeakMap();
const bookObserver=new IntersectionObserver(entries=>{
 for(const entry of entries){
  if(!entry.isIntersecting)continue;
  bookObserver.unobserve(entry.target);
  pendingBooks.get(entry.target)?.();
 }
},{rootMargin:'180px'});
function loadBookmark(card,title,body,url,item){
 if(new URL(url).origin!==location.origin)return;
 pendingBooks.set(card,async()=>{
  try{
   const response=await fetch(url);
   if(!response.ok||!card.isConnected)return;
   const doc=new DOMParser().parseFromString(await response.text(),'text/html');
   const main=doc.querySelector('main[data-reader-title]');
   if(!main)return;
   title.textContent=readerPath($('h1',main)?.textContent,main.dataset.readerTitle,$('.paragraph-meta-label',main)?.textContent||item.title);
   if(!item.text){
    $$('dialog',main).forEach(n=>n.remove());
    body.textContent=$$('#content .reading-copy',main).map(n=>n.textContent).join('\n\n');
   }
  }catch{ /* Keep the saved snapshot available offline. */ }
 });
 bookObserver.observe(card);
}
const selectionItems=new WeakMap();
let favoriteMenu=null,selectionTimer;
const reducedMotion=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;
const favoriteId=()=>crypto.randomUUID();
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function favoriteAnnotations(item){
 return clone(state.library.items[item.url]?.annotations||[]).map(a=>({...a,highlight:a.highlight!==false}));
}
function updateFavoritePersonal(item,patch){
 getSelection()?.removeAllRanges();
 closeFavoriteMenu();
 return change(draft=>{
  draft.library.items[item.url]={category:'',...draft.library.items[item.url],...patch};
 });
}
function folder(item){
 const dialog=favoriteDialog('Новая папка','<label>Название<input name="name" maxlength="100" required autocomplete="off" placeholder="Например, Грани"></label>',async data=>{
  const name=data.get('name').trim();
  if(!name)return 'Введите название папки';
  if(state.library.categories.some(c=>c.name.toLowerCase()===name.toLowerCase()))return 'Такая папка уже есть';
  const id=favoriteId();
  return await change(draft=>{
   draft.library.categories.push({id,name});
   if(item){
    draft.library.items[item.url]??={annotations:[]};
    setFavoriteFolders(draft.library.items[item.url],[id]);
   }
  })?'':'Не удалось создать папку';
 });
 dialog.querySelector('[type=submit]').textContent='Добавить';
 dialog.querySelector('input').focus();
}
document.addEventListener('pointerdown',event=>{
 if(favoriteMenu&&!favoriteMenu.contains(event.target))closeFavoriteMenu();
});
document.addEventListener('keydown',event=>{if(event.key==='Escape')closeFavoriteMenu()});
document.addEventListener('selectionchange',()=>{
 clearTimeout(selectionTimer);
 const selection=getSelection();
 if(!selection?.rangeCount||selection.isCollapsed)return;
 const card=selection.anchorNode?.parentElement?.closest('.favorite-card.expanded');
 if(!card||!selectionItems.has(card))return;
 selectionTimer=setTimeout(()=>{
  if(!favoriteSelection(card)||document.querySelector('dialog[open]'))return;
  closeFavoriteMenu();
  openFavoriteTextMenu(card,selectionItems.get(card));
 },220);
});

function favoriteDialog(title,body,submit){closeFavoriteMenu();const dialog=document.createElement('dialog');dialog.className='favorite-dialog';dialog.innerHTML=`<form><div class="favorite-dialog-heading"><h2>${esc(title)}</h2><button type="button" data-close aria-label="Закрыть">${savedIcon('close')}</button></div>${body}<p class="favorite-form-error" role="alert"></p><div class="favorite-dialog-actions"><button type="button" data-close>Отмена</button><button class="favorite-primary" type="submit">Сохранить</button></div></form>`;document.body.append(dialog);let closing=false;const close=()=>{if(closing)return;closing=true;dialog.classList.add('closing');dialog.getAnimations().forEach(a=>a.cancel());if(reducedMotion()){dialog.close();return}dialog.animate([{opacity:1,transform:'translateY(0) scale(1)'},{opacity:0,transform:'translateY(6px) scale(.985)'}],{duration:180,easing:'ease-in',fill:'forwards'}).finished.then(()=>dialog.close()).catch(()=>dialog.close())};dialog.querySelectorAll('[data-close]').forEach(b=>b.onclick=close);dialog.addEventListener('cancel',e=>{e.preventDefault();e.stopPropagation();close()});dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close()}});dialog.addEventListener('close',()=>dialog.remove());dialog.querySelector('form').onsubmit=async e=>{e.preventDefault();if(closing)return;const save=e.currentTarget.querySelector('[type=submit]');if(save.disabled)return;save.disabled=true;const error=await submit(new FormData(e.currentTarget));save.disabled=false;if(error)dialog.querySelector('[role=alert]').textContent=error;else close()};dialog.showModal();if(!reducedMotion())dialog.animate([{opacity:0,transform:'translateY(8px) scale(.985)'},{opacity:1,transform:'translateY(0) scale(1)'}],{duration:260,easing:'cubic-bezier(.22,1,.36,1)'});return dialog}
function confirmFavoriteAction(title,text,run){const dialog=favoriteDialog(title,`<p>${esc(text)}</p>`,()=>run());dialog.querySelector('[type=submit]').textContent='Удалить';return dialog}
function closeFavoriteMenu(){const menu=favoriteMenu;favoriteMenu=null;document.body.classList.remove('favorite-selection-tools');if(!menu)return;menu.style.pointerEvents='none';menu.inert=true;menu.setAttribute('aria-hidden','true');menu.getAnimations().forEach(a=>a.cancel());if(reducedMotion()){menu.remove();return}if(menu.classList.contains('favorite-touch-toolbar')){const rows=[...menu.querySelectorAll('.favorite-touch-row')].reverse();Promise.allSettled(rows.map((row,i)=>{const opacity=getComputedStyle(row).opacity;row.getAnimations().forEach(a=>a.cancel());return row.animate([{opacity,transform:'translateY(0)'},{opacity:0,transform:'translateY(5px)'}],{duration:170,delay:i*55,easing:'ease-in',fill:'forwards'}).finished})).then(()=>menu.remove());return}menu.animate([{opacity:1,transform:'translateY(0)'},{opacity:0,transform:'translateY(3px)'}],{duration:140,easing:'ease-in',fill:'forwards'}).finished.then(()=>menu.remove()).catch(()=>menu.remove())}
function favoriteTouchMenu(){return matchMedia('(pointer:coarse)').matches||matchMedia('(max-width:799px)').matches}
function showFavoriteMenu(entries,x,y,selection=false,beforeAction=()=>{}){closeFavoriteMenu();const menu=document.createElement('div');const touch=favoriteTouchMenu();menu.className='favorite-context'+(touch?' favorite-touch-toolbar':'');menu.dataset.selection=String(selection);menu.role=touch?'toolbar':'menu';menu.setAttribute('aria-label','Действия с фрагментом');for(const entry of entries){const button=document.createElement('button');button.type='button';button.role=touch?'button':'menuitem';button.innerHTML=favoriteToolIcon(entry.icon)+`<span>${esc(entry.label)}</span>`;button.onclick=()=>{beforeAction();closeFavoriteMenu();entry.run()};if(touch){const row=document.createElement('div');row.className='favorite-touch-row';row.append(button);const close=document.createElement('button');close.type='button';close.className='favorite-touch-dismiss';close.setAttribute('aria-label','Закрыть действия с текстом');close.innerHTML=savedIcon('close');close.onclick=()=>{getSelection()?.removeAllRanges();closeFavoriteMenu()};row.append(close);menu.append(row)}else menu.append(button)}document.body.append(menu);favoriteMenu=menu;if(touch){document.body.classList.add('favorite-selection-tools');if(!reducedMotion())menu.querySelectorAll('.favorite-touch-row').forEach((row,i)=>row.animate([{opacity:0,transform:'translateY(7px)'},{opacity:1,transform:'translateY(0)'}],{duration:250,delay:i*70,easing:'cubic-bezier(.22,1,.36,1)',fill:'both'}))}const r=menu.getBoundingClientRect();if(!touch){menu.style.left=Math.max(8,Math.min(x,innerWidth-r.width-8))+'px';menu.style.top=Math.max(8,Math.min(y,innerHeight-r.height-8))+'px'}menu.addEventListener('pointerdown',e=>{e.preventDefault();beforeAction();if(touch)getSelection()?.removeAllRanges()});menu.addEventListener('keydown',e=>{const buttons=[...menu.querySelectorAll('button')];let i=buttons.indexOf(document.activeElement);if(['ArrowDown','ArrowUp','Home','End'].includes(e.key)){e.preventDefault();i=e.key==='Home'?0:e.key==='End'?buttons.length-1:(i+(e.key==='ArrowUp'?-1:1)+buttons.length)%buttons.length;buttons[i].focus()}if(e.key==='Escape'){closeFavoriteMenu();e.stopPropagation()}})}
function favoriteToolIcon(name){const symbols={minus:'<path d="M5 12h14"/>',plus:'<path d="M12 5v14M5 12h14"/>',highlight:'<path d="M7 13l8-8a2.12 2.12 0 0 1 3 0l1 1a2.12 2.12 0 0 1 0 3l-8 8H7v-4ZM4 21h16"/>',comment:'<path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z"/>',edit:'<path d="m16 4 4 4M4 20l4-1L20 7a2.83 2.83 0 0 0-4-4L4 15v5Z"/>',erase:'<path d="m14 3 7 7-10 10H7l-5-5L14 3ZM7 10l7 7M11 20h10"/>',trash:'<path d="M3 6h18M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M5 6l1 14a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1l1-14M10 10v7m4-7v7"/>',folder:'<path d="M20 20H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2Z"/>'};return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${symbols[name]||symbols.edit}</svg>`}
function favoriteSelection(card){const selection=getSelection(),body=card.querySelector('.favorite-text');if(!selection?.rangeCount||selection.isCollapsed)return null;const range=selection.getRangeAt(0);if(!body.contains(range.startContainer)||!body.contains(range.endContainer))return null;const before=document.createRange();before.selectNodeContents(body);before.setEnd(range.startContainer,range.startOffset);const start=before.toString().length,quote=range.toString();if(!quote.trim())return null;return {start,end:start+quote.length,quote,rect:range.getBoundingClientRect()}}
function openFavoriteTextMenu(card,item,event){clearTimeout(selectionTimer);closeFavoriteMenu();let selected=favoriteSelection(card);const hit=event?.target?.closest('[data-annotation-ids]'),notes=favoriteAnnotations(item);let matched=hit?notes.filter(a=>hit.dataset.annotationIds.split(' ').includes(a.id)):selected?notes.filter(a=>a.start<selected.end&&a.end>selected.start):[];const entries=[];if(selected){entries.push({icon:'highlight',label:'Выделить цветом',run:()=>{const existing=notes.find(a=>a.start===selected.start&&a.end===selected.end);if(existing)existing.highlight=true;else notes.push({id:favoriteId(),start:selected.start,end:selected.end,quote:selected.quote,highlight:true});updateFavoritePersonal(item,{annotations:notes})}},{icon:'comment',label:'Комментировать',run:()=>{const existing=notes.find(a=>a.start===selected.start&&a.end===selected.end);editFavoriteComment(item,existing||{start:selected.start,end:selected.end,quote:selected.quote})}})}if(!selected&&matched.length&&!matched.some(a=>a.comment))entries.push({icon:'comment',label:'Комментировать',run:()=>editFavoriteComment(item,matched[0])});if(matched.some(a=>a.highlight))entries.push({icon:'erase',label:'Убрать выделение',run:()=>{const ids=new Set(matched.map(a=>a.id));const next=notes.map(a=>ids.has(a.id)?{...a,highlight:false}:a).filter(a=>a.highlight||a.comment);updateFavoritePersonal(item,{annotations:next})}});for(const note of matched.filter(a=>a.comment))entries.push({icon:'edit',label:'Редактировать комментарий',run:()=>editFavoriteComment(item,note)},{icon:'trash',label:'Удалить комментарий',run:()=>removeFavoriteComment(item,note)});if(!entries.length){notice('Сначала выделите нужный фрагмент текста');return}const r=selected?.rect||event?.target?.getBoundingClientRect()||card.getBoundingClientRect();showFavoriteMenu(entries,event?.clientX||r.left,event?.clientY||r.bottom+8,!!selected,()=>{const latest=favoriteSelection(card);if(latest)selected=latest})}
function editFavoriteComment(item,annotation){favoriteDialog(annotation.id?'Комментарий':'Новый комментарий',`<blockquote>${esc(annotation.quote)}</blockquote><label><span class="sr-only">Комментарий</span><textarea name="comment" rows="4" maxlength="4000" required placeholder="Ваши мысли об этом фрагменте">${esc(annotation.comment||'')}</textarea></label>`,async data=>{const comment=data.get('comment').trim();if(!comment)return 'Введите комментарий';const notes=favoriteAnnotations(item),existing=notes.find(a=>a.id===annotation.id);if(existing)existing.comment=comment;else notes.push({...annotation,id:favoriteId(),comment,highlight:false});if(!await updateFavoritePersonal(item,{annotations:notes}))return 'Не удалось сохранить комментарий';return ''})}
function removeFavoriteComment(item,note){confirmFavoriteAction('Удалить комментарий?','Комментарий будет удалён. Сохранённый отрывок и выделение останутся.',async()=>{const next=favoriteAnnotations(item).map(a=>a.id===note.id?{...a,comment:''}:a).filter(a=>a.highlight||a.comment);if(!await updateFavoritePersonal(item,{annotations:next}))return 'Не удалось удалить комментарий';return ''})}
function renderFavoriteComments(card,item){const target=card.querySelector('.favorite-comments');const comments=favoriteAnnotations(item).filter(a=>a.comment);target.innerHTML=(comments.length?'<h3 class="favorite-comments-heading">Комментарии</h3>':'')+comments.map(a=>`<div class="favorite-comment" data-comment="${esc(a.id)}"><blockquote>${esc(a.quote)}</blockquote><div class="favorite-comment-row"><p>${esc(a.comment)}</p><div class="favorite-comment-actions"><button data-edit-comment data-tip="Редактировать комментарий" aria-label="Редактировать комментарий">${favoriteToolIcon('edit')}</button><button data-delete-comment data-tip="Удалить комментарий" aria-label="Удалить комментарий">${favoriteToolIcon('trash')}</button></div></div></div>`).join('');target.querySelectorAll('[data-comment]').forEach(el=>{const note=favoriteAnnotations(item).find(a=>a.id===el.dataset.comment);el.querySelector('[data-edit-comment]').onclick=()=>editFavoriteComment(item,note);el.querySelector('[data-delete-comment]').onclick=()=>removeFavoriteComment(item,note)})}
function current(){
 const article=$('#content'),main=$('main[data-current-book]');if(!article||!main)return null;
 // Each dictionary article has an independent identity even when several share a WP page.
 const entry=article.dataset.spravEntryId;
 if(entry&&/^\d+$/.test(entry)){
  const section=$('.sprav-entry',article),copy=$('.reading-copy',article);
  if(!section||!copy)return null;
  const heading=$('h3',section),headword=$('.sprav-headword',heading||section);
  const titleNode=(headword||heading)?.cloneNode(true);
  titleNode?.querySelectorAll('[data-sprav-generated]').forEach(n=>n.remove());
  const title=titleNode?.textContent.trim().replace(/\s*[–—]\s*$/,'')||'Статья справочника';
  const clean=copy.cloneNode(true);clean.querySelectorAll('[data-sprav-generated],dialog').forEach(n=>n.remove());
  const generated=$$('[data-sprav-generated]',copy),wasHidden=generated.map(n=>n.hidden);
  generated.forEach(n=>n.hidden=true);let text;
  try{text=copy.innerText;}finally{generated.forEach((n,i)=>n.hidden=wasHidden[i]);}
  const url=new URL(location.pathname,location.origin);url.searchParams.set('entry',entry);
  return {url:url.pathname+url.search,href:url.href,hash:'#wp/'+main.dataset.currentPage+'/'+entry,text,formattedHTML:clean.innerHTML,readerTitle:main.dataset.readerTitle||'',book:$('h1',main)?.innerText||'',title,savedAt:Date.now()};
 }
 return {url:location.pathname+location.search,href:location.href,hash:'#wp/'+(main.dataset.currentPage||'')+(Number(main.dataset.currentItem)?'/'+main.dataset.currentItem:''),text:$$('.reading-copy',article).map(n=>n.innerText).join('\n\n'),formattedHTML:$$('.reading-copy',article).map(n=>{const c=n.cloneNode(true);$$('dialog',c).forEach(d=>d.remove());return c.innerHTML;}).join(''),readerTitle:main.dataset.readerTitle||'',book:$('h1',main)?.innerText||'',title:$('h2',article)?.innerText||'',savedAt:Date.now()}; 
}
function materialItem(card) {
 const source=$('.sprav-material-title',card),body=$('.sprav-material-text',card),id=card.dataset.spravMaterialPage;
 if(!source||!body||!/^\d+$/.test(id))return null;
 const url=new URL(source.href,location.origin);
 if(url.origin!==location.origin)return null;
 const details=body.closest('details'),wasOpen=details?.open;
 let text;
 if(details)details.open=true;
 try{text=body.innerText;}finally{if(details)details.open=wasOpen;}
 const clean=body.cloneNode(true);clean.querySelectorAll('dialog').forEach(n=>n.remove());
 return {url:url.pathname,href:url.href,hash:'#wp/'+id,text,formattedHTML:clean.innerHTML,
 readerTitle:card.dataset.spravMaterialBook,book:card.dataset.spravMaterialBook,title:card.dataset.spravMaterialTitle,savedAt:Date.now()};
}
function renderMaterialActions(){
 for(const button of $$('[data-sprav-favorite]')){
  const card=button.closest('[data-sprav-material-page]'),source=$('.sprav-material-title',card);
  if(!source)continue;
  const saved=state.favorites.some(row=>favoriteKey(row.url)===favoriteKey(source.href));
  button.disabled=!ready;button.classList.toggle('is-active',saved);button.setAttribute('aria-pressed',String(saved));
  button.title=saved?'Убрать из избранного':'В избранное';button.setAttribute('aria-label',button.title);
 }
}
document.addEventListener('click',async e=>{
 const button=e.target.closest?.('[data-sprav-copy-text],[data-sprav-copy-link],[data-sprav-favorite]');
 if(!button)return;
 const card=button.closest('[data-sprav-material-page]'),item=card&&materialItem(card);if(!item)return;
 if(button.hasAttribute('data-sprav-favorite')){
  if(!user)return login();
  const matches=row=>favoriteKey(row.url)===favoriteKey(item.url);
  const saved=button.getAttribute('aria-pressed')==='true';
  await change(draft=>{
   const existing=draft.favorites.find(matches);
   if(!saved&&!existing)draft.favorites.push(item);
   if(saved&&existing)draft.favorites=draft.favorites.filter(row=>row.url!==existing.url);
  });
  return;
 }
 const isLink=button.hasAttribute('data-sprav-copy-link');
 try{await navigator.clipboard.writeText(isLink?item.href:item.text);window.corCopied?.(button);notice(isLink?'Ссылка скопирована':'Текст скопирован');}
 catch{notice('Не удалось скопировать',true);}
});
document.addEventListener('cor-sprav-materials-added',renderMaterialActions);
function renderActions() {
 renderMaterialActions();
 const item = current();
 if (!item || !/^#wp\/\d+(?:\/\d+)?$/.test(item.hash)) return;
 for (const [selector, key] of [['[data-favorite]', 'favorites'], ['[data-bookmark]', 'bookmarks']]) {
  const control = $(selector);
  if (!control) continue;
  control.disabled = !ready;
  if (!ready) continue;
  const matches = key === 'favorites'
   ? row => favoriteKey(row.url) === favoriteKey(item.url)
   : row => row.hash === item.hash;
  const saved = state[key].some(matches);
  control.classList.toggle('is-active', saved);
  control.setAttribute('aria-pressed', String(saved));
  control.onclick = () => {
   if (!user) return login();
   change(draft => {
    if (!saved && !draft[key].some(matches)) draft[key].push(current() || item);
    if (saved && key === 'bookmarks') draft[key] = draft[key].filter(row => !matches(row));
    if (saved && key === 'favorites') {
     // Leave historical versions with independent annotations available in Favorites.
     const first = draft[key].find(matches);
     if (first) draft[key] = draft[key].filter(row => row.url !== first.url);
    }
   });
  };
 }
}
function guestHash(url){let n=2166136261;for(const c of url)n=Math.imul(n^c.charCodeAt(0),16777619);return '#wp/'+(n>>>0);}
async function importGuest(){const favorites=JSON.parse(localStorage.getItem('ayl-wp-favorites')||'{}'),bookmarks=JSON.parse(localStorage.getItem('ayl-wp-bookmarks')||'{}');await change(d=>{for(const [url,row] of Object.entries(favorites)){if(!d.favorites.some(v=>v.url===url))d.favorites.push({...row,url,href:row.url,hash:guestHash(url),text:row.text||''});}for(const [url,row] of Object.entries(bookmarks)){const id=guestHash(url);if(!d.bookmarks.some(v=>v.href===row.url))d.bookmarks.push({...row,href:row.url,hash:id,text:row.text||''});}});}
function bridge(root){const frame=el('iframe',undefined,'reader-import-frame');frame.title='Перенос закладок прежней версии';frame.src=aylAccounts.legacyOrigin+'/wp-account-transfer.html';root.append(frame);const owner=user.id;const listener=async event=>{if(event.origin!==aylAccounts.legacyOrigin||event.source!==frame.contentWindow||user?.id!==owner)return;if(event.data?.type==='ayl-transfer-ready'){frame.contentWindow.postMessage({type:'ayl-transfer-owner',owner:user.legacyId,owners:user.canMigrate?bridgeOwners:undefined},aylAccounts.legacyOrigin);}if(event.data?.type==='ayl-transfer-data'){try{const v=await api(user.canMigrate?'browser-transfer-all':'browser-transfer',user.canMigrate?{payloads:event.data.payloads}:{payload:event.data.payload});frame.remove();window.removeEventListener('message',listener);await refresh();notice('Перенесено закладок: '+v.bookmarks_added);}catch(error){notice(error.message,true)}}};window.addEventListener('message',listener);}
document.addEventListener('click',e=>{if(e.target.closest?.('[data-reader-account-logout]')){e.preventDefault();logout();return;}const entry=e.target.closest?.('[data-reader-account-entry]');if(!entry)return;e.preventDefault();if(user)profile();else login();});
window.addEventListener('focus',()=>{if(!busy&&ready&&!sheet&&!document.activeElement?.matches('input,textarea,select')&&!getSelection()?.toString())refresh().catch(()=>{});});renderActions();refresh().then(()=>{if(!user&&new URL(location.href).searchParams.get('login')==='1')login();}).catch(()=>{notice('Не удалось подключиться к профилю. Обновите страницу.',true)});
})();
