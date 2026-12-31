/* Local account UI and revision-aware synchronization. */
let accountUser=null,accountCSRF=null,accountMailMode='local',accountReady=false,accountApplying=false,accountDirty=0,accountSaved=0,accountRevision=0,accountBase=null,accountSyncTimer=null,accountSyncPromise=null,accountSyncError='',accountMenu=null,accountSheet=null,accountEpoch=0,accountSyncBlocked=false,accountReconnectPromise=null;
const emptyAccountState=()=>({favorites:[],library:{categories:[],removedCategories:[],items:{}}});
const accountClone=value=>JSON.parse(JSON.stringify(value));
function accountStableStringify(value){if(Array.isArray(value))return '['+value.map(accountStableStringify).join(',')+']';if(value&&typeof value==='object')return '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+accountStableStringify(value[key])).join(',')+'}';return JSON.stringify(value)}
function accountStatesEqual(a,b){return accountStableStringify(a)===accountStableStringify(b)}
function accountHasUnsyncedChanges(){return !!accountUser&&!!accountBase&&!accountStatesEqual(accountSnapshot(),accountBase)}
function accountSnapshot(){return accountClone({favorites,library:favoriteLibrary})}
function persistFavoriteSnapshot(){localStorage.setItem('favorites',JSON.stringify(favorites));queueAccountSync()}
function queueAccountSync(){
 if(!accountReady||!accountUser||accountApplying)return;
 accountDirty++;accountSyncError='';accountSyncBlocked=false;
 clearTimeout(accountSyncTimer);accountSyncTimer=setTimeout(syncAccountState,650);updateAccountHint();
}
async function accountRequest(path,data){
 const expectedUser=accountUser?.id;
 const endpoint=['localhost','127.0.0.1'].includes(location.hostname)?'api/account/'+path:'api/account.php?action='+encodeURIComponent(path);
 const response=await fetch(endpoint,{
  credentials:'same-origin',cache:'no-store',signal:AbortSignal.timeout(20000),
  headers:{...(expectedUser?{'X-Account-Id':expectedUser}:{}),...(data?{'Content-Type':'application/json','X-CSRF-Token':accountCSRF||''}:{})},
  ...(data?{method:'POST',body:JSON.stringify(data)}:{})
 });
 const value=await response.json();
 if(!response.ok){const error=Error(value.error||'Не удалось выполнить запрос');error.status=response.status;error.data=value;throw error;}
 return value;
}
function mergeAccountList(base,local,remote,key){const b=new Map((base||[]).map(v=>[v[key],v])),l=new Map((local||[]).map(v=>[v[key],v])),r=new Map((remote||[]).map(v=>[v[key],v]));for(const [id,value] of b){if(!l.has(id))r.delete(id);else if(JSON.stringify(l.get(id))!==JSON.stringify(value))r.set(id,l.get(id))}for(const [id,value] of l)if(!b.has(id))r.set(id,value);return [...r.values()]}
function mergeAccountStates(base,local,remote){base=base||emptyAccountState();const result={favorites:mergeAccountList(base.favorites,local.favorites,remote.favorites,'url'),library:{categories:mergeAccountList(base.library?.categories,local.library.categories,remote.library.categories,'id'),removedCategories:[],items:{...remote.library.items}}};const b=base.library?.items||{},l=local.library.items||{},r=remote.library.items||{};for(const key of new Set([...Object.keys(b),...Object.keys(l)])){if(!l[key]&&b[key]){delete result.library.items[key];continue}if(!l[key])continue;const entry={...(r[key]||{}),...l[key]};if(b[key]){entry.category=l[key].category!==b[key].category?l[key].category:r[key]?.category??l[key].category;entry.annotations=mergeAccountList(b[key].annotations,l[key].annotations,r[key]?.annotations,'id')}else entry.annotations=mergeAccountList([],l[key].annotations,r[key]?.annotations,'id');result.library.items[key]=entry}const categoryIds=new Set(result.library.categories.map(c=>c.id));for(const item of Object.values(result.library.items))if(item.category&&!categoryIds.has(item.category))item.category='';return result}
function applyAccountState(state,render=true){accountApplying=true;try{favorites=accountClone(state.favorites||[]);favoriteLibrary={categories:[],removedCategories:[],items:{},...accountClone(state.library||{}),removedCategories:[]};localStorage.setItem('favorites',JSON.stringify(favorites));localStorage.setItem(favoriteLibraryKey,JSON.stringify(favoriteLibrary));}finally{accountApplying=false;}if(render&&app.classList.contains('favorites-page')){const opened=[...app.querySelectorAll('.favorite-card.expanded')].map(el=>el.dataset.favoriteUrl);if(favoriteCategory&&!favoriteLibrary.categories.some(c=>c.id===favoriteCategory)&&favoriteCategory!=='uncategorized')favoriteCategory='';renderFavorites();app.querySelectorAll('.favorite-card').forEach(card=>{if(opened.includes(card.dataset.favoriteUrl)){card.classList.add('expanded');const body=card.querySelector('.favorite-text');body.setAttribute('aria-expanded','true');body.setAttribute('role','document');body.setAttribute('aria-label','Текст сохранённого отрывка')}})}}
function saveAccountBase(){localStorage.setItem('account-sync-base:'+accountUser.id,JSON.stringify({state:accountBase,revision:accountRevision}));localStorage.setItem('account-local-owner',accountUser.id);favoriteStateOwner=accountUser.id}
async function connectAccount(user,csrf){
 const epoch=++accountEpoch;clearTimeout(accountSyncTimer);accountSyncPromise=null;accountSyncBlocked=false;
 accountUser=user;accountCSRF=csrf;accountReady=false;
 const owner=favoriteStateOwner;
 if(!owner)localStorage.setItem('account-guest-state',JSON.stringify(accountSnapshot()));
 let local=accountSnapshot(),base=emptyAccountState();
 if(owner&&owner!==user.id){localStorage.setItem('account-offline:'+owner,JSON.stringify(local));applyAccountState(emptyAccountState());favoriteStateOwner=user.id;localStorage.setItem('account-local-owner',user.id);}
 if(owner===user.id){try{base=JSON.parse(localStorage.getItem('account-sync-base:'+user.id))?.state||base;}catch{}}
 const remote=await accountRequest('state');
 if(epoch!==accountEpoch||accountUser?.id!==user.id)return;
 const merged=mergeAccountStates(base,accountSnapshot(),remote.state);
 merged.favorites=await Promise.all(merged.favorites.map(refreshFormattedFavorite));
 if(epoch!==accountEpoch||accountUser?.id!==user.id)return;
 accountRevision=remote.revision;accountBase=accountClone(remote.state);
 applyAccountState(merged);saveAccountBase();accountReady=true;
 accountDirty=accountStatesEqual(merged,remote.state)?0:1;accountSaved=0;
 renderAccountHeader();if(accountDirty)await syncAccountState();updateAccountHint();
}
async function reconnectAccountState(){
 if(!accountUser)return;
 if(accountReconnectPromise)return accountReconnectPromise;
 const user=accountUser,csrf=accountCSRF;
 accountReconnectPromise=connectAccount(user,csrf).catch(()=>{if(accountUser?.id===user.id){accountSyncError='Не удалось подключиться к профилю. Повторим при восстановлении связи';updateAccountHint()}}).finally(()=>{accountReconnectPromise=null});
 return accountReconnectPromise;
}
async function syncAccountState(){
 if(!accountUser)return;
 if(!accountReady||!accountBase)return reconnectAccountState();
 if(accountSyncPromise)return accountSyncPromise;
 clearTimeout(accountSyncTimer);
 const epoch=accountEpoch,userId=accountUser.id;
 const current=()=>epoch===accountEpoch&&accountUser?.id===userId;
 const pending=(async()=>{
  for(let attempt=0;attempt<4&&current()&&accountHasUnsyncedChanges();attempt++){
   const generation=accountDirty,snapshot=accountSnapshot();
   try{
    const result=await accountRequest('state',{revision:accountRevision,state:snapshot});
    if(!current())return;
    accountRevision=result.revision;accountBase=snapshot;accountSaved=Math.max(accountSaved,generation);
    accountSyncError='';accountSyncBlocked=false;saveAccountBase();
   }catch(error){
    if(!current())return;
    if(error.status===403&&attempt===0){
     try{const session=await accountRequest('session');if(!current())return;if(session.user?.id===userId){accountCSRF=session.csrf;continue;}}catch{}
    }
    if(!current())return;
    if(error.status===409&&error.data?.state){
     const merged=mergeAccountStates(accountBase,accountSnapshot(),error.data.state);
     accountBase=accountClone(error.data.state);accountRevision=error.data.revision;
     applyAccountState(merged);accountDirty++;continue;
    }
    accountSyncBlocked=Boolean(error.status&&error.status<500&&error.status!==429);
    if(error.status===401||error.status===403||error.status===409)accountSyncError='Войдите снова, чтобы продолжить синхронизацию';
    else if(accountSyncBlocked)accountSyncError='Не удалось отправить изменения. Нажмите «Повторить»';
    else accountSyncError='Нет связи. Изменения сохранены в этом браузере';
    break;
   }
  }
 })().finally(()=>{
  if(!current()||accountSyncPromise!==pending)return;
  accountSyncPromise=null;
  if(!accountSyncError&&!accountHasUnsyncedChanges())accountSaved=accountDirty;
  updateAccountHint();
  if(!accountSyncBlocked&&accountHasUnsyncedChanges())accountSyncTimer=setTimeout(syncAccountState,accountSyncError?30000:650);
 });
 accountSyncPromise=pending;updateAccountHint();return pending;
}
async function pullAccountState(){
 if(!accountUser||document.hidden||accountSyncPromise)return;
 if(!accountReady||!accountBase)return reconnectAccountState();
 if(accountHasUnsyncedChanges()){if(!accountSyncBlocked)syncAccountState();return;}
 if(getSelection()?.toString()||document.querySelector('.favorite-dialog[open]'))return;
 const epoch=accountEpoch,userId=accountUser.id;
 try{
  const remote=await accountRequest('state');
  if(epoch!==accountEpoch||accountUser?.id!==userId||remote.revision<=accountRevision)return;
  // Local edits can arrive while the read is in flight: merge them before rendering.
  const merged=mergeAccountStates(accountBase,accountSnapshot(),remote.state);
  accountRevision=remote.revision;accountBase=accountClone(remote.state);
  applyAccountState(merged);saveAccountBase();accountSyncError='';
  if(accountHasUnsyncedChanges())queueAccountSync();else updateAccountHint();
 }catch{}
}
function favoriteAccountIntro(){return `<div class="favorite-account-intro"><p>Сохраняйте отрывки, выделяйте важное и оставляйте комментарии к выбранным фрагментам. <span data-account-hint>${accountUser?'Избранное, папки и комментарии сохраняются в вашем профиле.':'<button type="button" data-auth-intro>Зарегистрируйтесь или войдите</button>, чтобы избранное не потерялось и было одинаковым на всех ваших устройствах.'}</span></p></div>`}
function updateAccountHint(){const hint=app.querySelector('[data-account-hint]');if(!hint)return;if(!accountUser){hint.innerHTML='<button type="button" data-auth-intro>Зарегистрируйтесь или войдите</button>, чтобы избранное не потерялось и было одинаковым на всех ваших устройствах.'}else hint.textContent='Избранное, папки и комментарии сохраняются в вашем профиле.';const indicator=app.querySelector('[data-sync-status]');if(!indicator)return;const pending=!!accountUser&&(!!accountSyncError||accountHasUnsyncedChanges()),saving=!!accountSyncPromise;indicator.className='account-sync-status '+(saving?'is-saving':pending?'is-pending':'is-saved');indicator.innerHTML='<span class="sync-dot" aria-hidden="true"></span><span>'+(saving?'Сохраняем…':pending?(accountSyncError?esc(accountSyncError):'Ожидает синхронизации'):accountUser?'Сохранено в профиле':'На этом устройстве')+'</span>'+(pending&&!saving?'<button type="button" data-retry-sync>Повторить</button>':'');indicator.title=pending?(accountSyncError||'Изменения сохранены в этом браузере и будут отправлены при восстановлении связи'):''}
function closeAccountMenu(){accountMenu?.remove();accountMenu=null;document.querySelector('#account-toggle')?.setAttribute('aria-expanded','false')}
function renderAccountHeader(){closeAccountMenu();document.querySelector('#account-control')?.remove();if(typeof renderSiteMenuUser==='function')renderSiteMenuUser();if(app.classList.contains('profile-page'))renderProfilePage()}

function createAccountSheet(title){if(accountSheet)return accountSheet;const dialog=document.createElement('dialog');dialog.className='account-sheet';dialog.setAttribute('aria-labelledby','account-sheet-title');dialog.innerHTML=`<div class="account-sheet-heading"><h2 id="account-sheet-title">${esc(title)}</h2><button type="button" aria-label="Закрыть" data-sheet-close>${icon('close')}</button></div><div class="account-sheet-body"></div><nav class="account-sheet-footer" aria-label="Правовая информация"><a href="legal/privacy.html" target="_blank" rel="noopener">Политика конфиденциальности</a><a href="legal/personal-data.html" target="_blank" rel="noopener">Обработка персональных данных</a></nav>`;document.body.append(dialog);accountSheet=dialog;let closing=false;dialog.closeSheet=()=>{if(closing)return;closing=true;dialog.classList.add('closing');const finish=()=>{dialog.close();dialog.remove();accountSheet=null;document.querySelector('#menu')?.focus({preventScroll:true})};if(reducedMotion())finish();else dialog.animate([{opacity:1,transform:'translateX(0)'},{opacity:0,transform:'translateX(24px)'}],{duration:200,easing:'ease-in',fill:'forwards'}).finished.then(finish).catch(finish)};dialog.querySelector('[data-sheet-close]').onclick=dialog.closeSheet;dialog.addEventListener('cancel',e=>{e.preventDefault();e.stopPropagation();dialog.closeSheet()});dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left)dialog.closeSheet()}});dialog.showModal();if(!reducedMotion())dialog.animate([{opacity:0,transform:'translateX(32px)'},{opacity:1,transform:'translateX(0)'}],{duration:300,easing:'cubic-bezier(.22,1,.36,1)'});requestAnimationFrame(()=>{if(dialog.isConnected&&dialog.open&&!closing)animatePanelContent(dialog)});return dialog}
function openAccountSheet(){const sheet=createAccountSheet('Библиотека'),body=sheet.querySelector('.account-sheet-body');let mode='register',draft={name:'',email:''},challenge='',retryAt=0,busy=false;function form(){body.innerHTML=`<p class="account-lead">Сохраняйте избранное, папки и комментарии в профиле. Они будут доступны на всех ваших устройствах.</p><div class="account-tabs" role="tablist" aria-label="Вход в профиль"><button type="button" role="tab" aria-selected="${mode==='register'}" data-mode="register">Регистрация</button><button type="button" role="tab" aria-selected="${mode==='login'}" data-mode="login">Вход</button></div><form class="account-form" novalidate>${mode==='register'?`<label>Имя<input name="name" autocomplete="given-name" maxlength="60" required value="${esc(draft.name)}"></label>`:''}<label>Электронная почта<input name="email" type="email" autocomplete="email" required maxlength="254" value="${esc(draft.email)}"></label><p class="account-error" role="alert"></p><button class="account-primary" type="submit">Получить код</button></form><p class="account-caption">Пароль не нужен. Отправим на почту пятизначный код.</p>${accountMailMode==='local'?'<p class="account-dev-note">Локальная проверка: письма попадают в <a href="/__mail/" target="_blank" rel="noopener">тестовый почтовый ящик</a>, а не в интернет.</p>':''}`;body.querySelectorAll('[data-mode]').forEach(button=>button.onclick=()=>{draft.email=body.querySelector('[name=email]').value;draft.name=body.querySelector('[name=name]')?.value||draft.name;mode=button.dataset.mode;form()});body.querySelector('form').onsubmit=async e=>{e.preventDefault();if(busy||!validateAccountForm(e.currentTarget))return;draft.email=body.querySelector('[name=email]').value.trim();draft.name=body.querySelector('[name=name]')?.value.trim()||draft.name;await requestCode()}}async function requestCode(){busy=true;const button=body.querySelector('[type=submit]');button.disabled=true;const error=body.querySelector('[role=alert]');error.textContent='';try{const result=await accountRequest('request',{...draft,mode});if(!sheet.isConnected||sheet.classList.contains('closing'))return;challenge=result.challenge;retryAt=Date.now()+result.retryAfter*1000;codeForm()}catch(e){const field=body.querySelector(e.data?.field==='email'?'[name=email]':e.data?.field==='name'?'[name=name]':'[name=code]');error.textContent=field?'':e.message;accountFieldError(field,e.message)}finally{busy=false;if(button.isConnected)button.disabled=false}}function codeForm(){body.innerHTML=`<p class="account-code-intro">Проверьте почту. Отправили пятизначный код на <strong>${esc(draft.email)}</strong>.</p><form class="account-form" novalidate><label>Код из письма<input class="account-code" name="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{5}" maxlength="5" minlength="5" required aria-describedby="account-code-hint"></label><p id="account-code-hint" class="account-caption">Код действует 10 минут.</p><p class="account-caption">Если письма нет, <span class="account-accent">проверьте папку «Спам»</span>. Если оно оказалось там, отметьте «Не спам».</p><p class="account-error" role="alert"></p><button class="account-primary" type="submit">Войти</button></form><div class="account-code-actions"><button type="button" data-back>Изменить адрес</button><button type="button" data-resend>Отправить ещё раз</button></div>${accountMailMode==='local'?'<a class="account-dev-note" href="/__mail/" target="_blank" rel="noopener">Открыть тестовый почтовый ящик</a>':''}`;const input=body.querySelector('[name=code]');input.oninput=()=>input.value=input.value.replace(/\D/g,'').slice(0,5);input.focus();body.querySelector('[data-back]').onclick=form;const resend=body.querySelector('[data-resend]');const tick=()=>{const left=Math.max(0,Math.ceil((retryAt-Date.now())/1000));resend.disabled=left>0||busy;resend.textContent=left?'Отправить ещё раз · '+left+' с':'Отправить ещё раз';if(!resend.isConnected||!sheet.open)clearInterval(timer)};const timer=setInterval(tick,1000);tick();resend.onclick=requestCode;body.querySelector('form').onsubmit=async e=>{e.preventDefault();if(busy||!validateAccountForm(e.currentTarget))return;busy=true;const button=body.querySelector('[type=submit]'),error=body.querySelector('[role=alert]');button.disabled=true;error.textContent='';try{const result=await accountRequest('verify',{challenge,code:input.value});await connectAccount(result.user,result.csrf);sheet.closeSheet();status('Вы вошли в профиль')}catch(e){const field=body.querySelector(e.data?.field==='email'?'[name=email]':e.data?.field==='name'?'[name=name]':'[name=code]');error.textContent=field?'':e.message;accountFieldError(field,e.message)}finally{busy=false;if(button.isConnected)button.disabled=false}}}form()}
function profileMarkup(){return `<div class="profile-avatar account-avatar">${esc([...accountUser.name][0].toLocaleUpperCase('ru'))}</div><form class="account-form" novalidate><label>Имя<input name="name" required maxlength="60" autocomplete="given-name" value="${esc(accountUser.name)}"></label><label>Электронная почта<input type="email" readonly value="${esc(accountUser.email)}"></label><p class="account-caption">Почта подтверждена. Если у вас возникла необходимость изменить почту, <a href="mailto:box@corardens.ru">напишите нам</a>.</p><p class="account-error" role="alert"></p><button type="submit" class="account-primary">Сохранить</button></form><p class="account-caption">В избранном ${favorites.length} ${pluralForm(favorites.length,'запись','записи','записей')} и ${favoriteLibrary.categories.length} ${pluralForm(favoriteLibrary.categories.length,'папка','папки','папок')}</p>`}
function wireProfileForm(body,onSaved){const userId=accountUser.id;body.querySelector('form').onsubmit=async e=>{e.preventDefault();if(!validateAccountForm(e.currentTarget))return;const button=e.currentTarget.querySelector('[type=submit]');button.disabled=true;try{const result=await accountRequest('profile',{name:body.querySelector('[name=name]').value});if(accountUser?.id!==userId)return;accountUser=result.user;renderAccountHeader();onSaved();status('Профиль обновлён')}catch(error){if(error.data?.field==='name')accountFieldError(body.querySelector('[name=name]'),error.message);else body.querySelector('[role=alert]').textContent=error.message}finally{button.disabled=false}}}
function openProfileSheet(){if(!accountUser){openAccountSheet();return}const sheet=createAccountSheet('Профиль'),body=sheet.querySelector('.account-sheet-body');body.innerHTML=profileMarkup();wireProfileForm(body,()=>sheet.closeSheet())}
function renderProfilePage(){document.title='Профиль — Библиотека Агни Йоги';app.className='profile-page';app.innerHTML='<h1>Профиль</h1>'+(accountUser?profileMarkup():'<p>Войдите, чтобы открыть профиль.</p><button class="pill" data-auth-intro>Войти</button>');if(accountUser)wireProfileForm(app,()=>{})}

async function logoutAccount(){const epoch=accountEpoch;try{await syncAccountState();if(accountHasUnsyncedChanges()||accountSyncError){status('Не удалось синхронизировать изменения. Повторите выход, когда появится связь');return}await accountRequest('logout',{});if(epoch!==accountEpoch)return;accountEpoch++;localStorage.setItem('account-offline:'+accountUser.id,JSON.stringify(accountSnapshot()));accountUser=null;accountCSRF=null;accountReady=false;accountDirty=accountSaved=0;clearTimeout(accountSyncTimer);let guest=emptyAccountState();try{guest=JSON.parse(localStorage.getItem('account-guest-state'))||guest}catch{}localStorage.removeItem('account-local-owner');favoriteStateOwner=null;applyAccountState(guest);renderAccountHeader();updateAccountHint();status('Вы вышли из профиля')}catch(error){status(error.message)}}
async function initAccount(){renderAccountHeader();document.addEventListener('click',e=>{if(e.target.closest('[data-auth-intro]'))openAccountSheet();if(e.target.closest('[data-retry-sync]')){accountSyncError='';syncAccountState()};if(!e.target.closest('#account-control'))closeAccountMenu()});try{const result=await accountRequest('session');accountMailMode=result.mailMode;if(result.user)await connectAccount(result.user,result.csrf);}catch{accountSyncError='Сервис профиля недоступен'}accountReady=!accountUser||!!accountBase;renderAccountHeader();window.addEventListener('online',async()=>{if(accountUser)return syncAccountState();try{const session=await accountRequest('session');if(session.user)await connectAccount(session.user,session.csrf)}catch{}updateAccountHint()});window.addEventListener('focus',pullAccountState);document.addEventListener('visibilitychange',()=>{if(!document.hidden)pullAccountState()});setInterval(pullAccountState,30000)}

function accountFieldError(input,message){if(!input)return;const form=input.closest('form');form?.querySelectorAll('.account-field-bubble').forEach(el=>el.remove());form?.querySelectorAll('[aria-invalid]').forEach(el=>{el.removeAttribute('aria-invalid');el.removeAttribute('aria-errormessage')});const bubble=document.createElement('span');bubble.className='account-field-bubble';bubble.id='account-field-error';bubble.role='alert';bubble.textContent=message;input.parentElement.append(bubble);input.setAttribute('aria-invalid','true');input.setAttribute('aria-errormessage',bubble.id);input.focus({preventScroll:true});if(!reducedMotion())input.animate([{transform:'translateX(0)'},{transform:'translateX(-5px)'},{transform:'translateX(5px)'},{transform:'translateX(-3px)'},{transform:'translateX(0)'}],{duration:280});input.addEventListener('input',()=>{bubble.remove();input.removeAttribute('aria-invalid');input.removeAttribute('aria-errormessage')},{once:true})}
function validateAccountForm(form){for(const input of form.querySelectorAll('input:not([readonly])')){let message='';if(!input.value.trim())message=input.name==='email'?'Укажите электронную почту':input.name==='code'?'Введите код из письма':'Укажите имя';else if(input.type==='email'&&!input.validity.valid)message='Проверьте правильность ввода электронной почты';else if(input.name==='code'&&!/^[0-9]{5}$/.test(input.value))message='Введите пятизначный код';if(message){accountFieldError(input,message);return false}}return true}
