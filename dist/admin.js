'use strict';
const $=selector=>document.querySelector(selector);
let adminSession=null,records={users:[],subscribers:[]},selectedList='subscribers',editing=null,busy=false;
const adminLocal=['localhost','127.0.0.1'].includes(location.hostname);
const adminEndpoint=(path)=>adminLocal?'/api/admin/'+path:new URL('api/admin.php?action='+path,new URL('../',location.href)).href;
function notice(text){$('#admin-status').textContent=text}
async function api(path,data){
 const options={credentials:'same-origin',headers:{'X-Admin-Request':'1'}};
 if(data){options.method='POST';options.headers['Content-Type']='application/json';options.headers['X-CSRF-Token']=adminSession?.csrf||'';options.body=JSON.stringify(data)}
 const response=await fetch(adminEndpoint(path),options);
 const result=await response.json();
 if(!response.ok){if(response.status===401&&path!=='login'){records={users:[],subscribers:[]};$('#admin-rows').replaceChildren();await start()}throw Error(result.error||'Не удалось выполнить запрос.')}
 return result;
}
async function start(){
 try{
  adminSession=await api('session');const signed=adminSession.authenticated;
  $('#admin-auth').hidden=signed;$('#admin-records').hidden=!signed;$('#admin-logout').hidden=!signed;
  const accountLogin=adminSession.loginMode==='account';$('#admin-login').hidden=accountLogin;$('#admin-account-login').hidden=!accountLogin;
  $('#admin-auth-title').textContent=adminSession.needsSetup?'Первый вход':'Вход';
  $('#admin-auth-hint').textContent=adminSession.needsSetup?'Создайте пароль администратора: не менее 12 символов. Панель доступна только на этом компьютере.':'Введите пароль администратора. Панель доступна только на этом компьютере.';
  if(accountLogin)$('#admin-auth-hint').textContent=adminSession.forbidden?'У текущего профиля нет доступа к панели. Войдите с почтой администратора.':'Войдите на сайте с почтой администратора, затем нажмите «Проверить вход».';
  $('#admin-confirm-label').hidden=!adminSession.needsSetup;
  $('#admin-login [name=confirm]').required=adminSession.needsSetup;
  $('#admin-login [name=password]').autocomplete=adminSession.needsSetup?'new-password':'current-password';
  $('#admin-login button').textContent=adminSession.needsSetup?'Создать пароль':'Войти';
  notice('');if(signed)await loadRecords();
 }catch(error){notice(error.message)}
}
async function loadRecords(){records=await api('records');render();notice('Списки обновлены.')}
function render(){
 document.querySelectorAll('[data-list]').forEach(button=>{button.setAttribute('aria-selected',String(button.dataset.list===selectedList));button.querySelector('span').textContent=records[button.dataset.list].length});
 $('#admin-list-note').textContent=selectedList==='subscribers'?'Адреса, оставленные в форме рассылки. CSV содержит весь список подписчиков, включая записи вне результатов поиска.':'Учётные записи сайта. Регистрация сама по себе не означает подписку на рассылку. CSV содержит весь список пользователей.';
 $('#admin-date-heading').textContent=selectedList==='subscribers'?'Дата подписки':'Дата регистрации';
 const query=$('#admin-search').value.trim().toLocaleLowerCase('ru');
 const visible=records[selectedList].filter(row=>(row.email+' '+row.name).toLocaleLowerCase('ru').includes(query));
 $('#admin-count').textContent='Показано: '+visible.length+' из '+records[selectedList].length;
 const fragment=document.createDocumentFragment();
 for(const row of visible){
  const tr=document.createElement('tr');
  let date=typeof row.created==='number'?new Date(row.created*1000):new Date(row.created.replace(' ','T')+'Z');
  for(const text of [row.name||'—',row.email,Number.isNaN(date.getTime())?row.created:date.toLocaleString('ru-RU')]){const td=document.createElement('td');td.textContent=text;tr.append(td)}
  const cell=document.createElement('td'),button=document.createElement('button');button.className='pill';button.textContent='Редактировать';button.type='button';button.addEventListener('click',()=>edit(row));cell.append(button);tr.append(cell);fragment.append(tr);
 }
 if(!visible.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=4;td.textContent=query?'Ничего не найдено.':'Записей пока нет.';tr.append(td);fragment.append(tr)}
 $('#admin-rows').replaceChildren(fragment);
}
function edit(row){
 editing={...row,entity:selectedList};const form=$('#admin-edit-form');form.elements.name.value=row.name;form.elements.name.maxLength=selectedList==='users'?60:120;form.elements.name.required=selectedList==='users';form.elements.email.value=row.email;$('#admin-edit-error').textContent='';$('.admin-edit-hint').hidden=selectedList!=='users';$('#admin-edit').showModal();form.elements.name.focus();
}
$('#admin-login').addEventListener('submit',async event=>{event.preventDefault();if(busy)return;const form=event.currentTarget,password=form.elements.password.value;if(adminSession.needsSetup&&password!==form.elements.confirm.value){notice('Пароли не совпадают.');return}busy=true;form.querySelector('button').disabled=true;try{await api(adminSession.needsSetup?'setup':'login',{password});form.reset();await start()}catch(error){notice(error.message)}finally{busy=false;form.querySelector('button').disabled=false}});
document.querySelectorAll('[data-list]').forEach(button=>button.addEventListener('click',()=>{selectedList=button.dataset.list;$('#admin-search').value='';render()}));
$('#admin-search').addEventListener('input',render);
$('#admin-refresh').addEventListener('click',()=>loadRecords().catch(error=>notice(error.message)));
$('#admin-cancel').addEventListener('click',()=>$('#admin-edit').close());
$('#admin-edit-form').addEventListener('submit',async event=>{event.preventDefault();if(busy)return;busy=true;const form=event.currentTarget,button=form.querySelector('[type=submit]');button.disabled=true;try{await api('update',{entity:editing.entity,id:editing.id,name:form.elements.name.value,email:form.elements.email.value,originalEmail:editing.email,originalName:editing.name});$('#admin-edit').close();await loadRecords();notice('Изменения сохранены.')}catch(error){$('#admin-edit-error').textContent=error.message}finally{busy=false;button.disabled=false}});
$('#admin-logout').addEventListener('click',async()=>{try{await api('logout',{});records={users:[],subscribers:[]};$('#admin-rows').replaceChildren();await start()}catch(error){notice(error.message)}});
$('#admin-export').addEventListener('click',async()=>{const button=$('#admin-export');button.disabled=true;try{const response=await fetch(adminLocal?'/api/admin/export?list='+selectedList:adminEndpoint('export')+'&list='+selectedList,{credentials:'same-origin',headers:{'X-Admin-Request':'1'}});if(!response.ok)throw Error('Не удалось экспортировать список. Обновите страницу и войдите снова.');const blob=await response.blob(),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=selectedList+'-'+new Date().toISOString().slice(0,10)+'.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);notice('CSV подготовлен для скачивания.')}catch(error){notice(error.message)}finally{button.disabled=false}});
$('#admin-check-session').addEventListener('click',start);
start();
