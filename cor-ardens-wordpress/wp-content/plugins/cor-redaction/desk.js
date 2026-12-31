'use strict';
const $ = id => document.getElementById(id);
const {account, nonce, chief} = document.body.dataset;
const admin = chief === '1';
function theme(value) {
  document.documentElement.dataset.theme = value;
  $('theme').replaceChildren(icon(value==='light'?'moon':'sun'));
  $('theme').setAttribute('aria-pressed',value==='dark');
}
async function send(url, body, json = false) {
  const response = await fetch(url, {method:'POST', credentials:'same-origin', cache:'no-store',
    headers:json ? {'Content-Type':'application/json'} : {},body:json ? JSON.stringify(body) : body});
  const result = await response.json().catch(() => null);
  if (!result || !response.ok || result.success === false)
    throw new Error(result?.message || result?.data || 'Не удалось выполнить запрос. Проверьте подключение и размер файла.');
  return json ? result : result.data;
}
function login() {
  let challenge;
  const auth=$('auth'), verify=$('verify');
  $('again').onclick=()=>{auth.hidden=false;verify.hidden=true;$('notice').textContent='';auth.elements.email.focus();};
  for (const form of [auth,verify]) form.onsubmit = async event => {
    event.preventDefault();
    const button = event.submitter;
    button.disabled = true;
    try {
      if (form === auth) {
        const data = await send(account+'request',{...Object.fromEntries(new FormData(auth)),mode:'login'},true);
        challenge = data.challenge;
        auth.hidden = true;
        verify.hidden = false;
        verify.reset();
        verify.elements.code.focus();
        $('notice').textContent = 'Введите пять цифр из письма. Код действует 10 минут.';
      } else {
        await send(account+'verify',{challenge,code:verify.elements.code.value},true);
        location.reload();
      }
    } catch (error) { $('notice').textContent = error.message; }
    finally {button.disabled = false;}
  };
}
function node(tag,cls='',text='') {
  const n = document.createElement(tag);
  n.className = cls;
  n.textContent = text;
  return n;
}
const paths = {
 book:'M12 6c-3-3-7-3-10-2v15c3-1 7-1 10 2 3-3 7-3 10-2V4c-3-1-7-1-10 2v15',
 sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 1v2M12 21v2M1 12h2M21 12h2M4 4l1.6 1.6M18.4 18.4 20 20M4 20l1.6-1.6M18.4 5.6 20 4',
 moon:'M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z',
 star:'m12 2.8 2.8 5.7 6.3.9-4.5 4.4 1.1 6.2-5.7-3-5.7 3 1.1-6.2-4.5-4.4 6.3-.9z',
 check:'m4.5 12.5 5 5 10-11', remove:'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6',
 down:'m6 9 6 6 6-6', restore:'M4 11a8 8 0 1 1 2.2 6M4 5v6h6',
 copy:'M9 8h10q1 0 1 1v10q0 1-1 1H9q-1 0-1-1V9q0-1 1-1M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8',
 edit:'M4 20l4-1L20 7l-3-3L5 16l-1 4Zm11-14 3 3'
};
function icon(name,fill=false) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns,'svg'), path = document.createElementNS(ns,'path');
  svg.setAttribute('viewBox','0 0 24 24');
  svg.setAttribute('aria-hidden','true');
  svg.setAttribute('stroke','currentColor');
  svg.setAttribute('fill',fill?'currentColor':'none');
  path.setAttribute('d',paths[name]);
  svg.append(path);
  return svg;
}
function button(text,cls,fn) {
  const b = node('button',cls,text);
  b.onclick = fn;
  return b;
}
function request(action,r={},data=new FormData()) {
  for (const [k,v] of Object.entries({action,nonce,id:r.id || 0,revision:r.revision || 0})) data.set(k,v);
  return send(location.pathname,data);
}
let items=[], stars=[], filter='Все', current, objectURL;
const opened = new Set();
const monthName = key => new Date(key+'-01T12:00:00').toLocaleString('ru',{month:'long',year:'numeric'});
async function load() {
  const result = await request('list');
  items = result.items.sort((a,b)=>b.date.localeCompare(a.date));
  stars = result.stars;
  const authors=$('sort-author'),previous=authors.value;
  authors.replaceChildren(new Option('Все авторы',''));
  for(const name of [...new Set(items.map(r=>r.author))].sort((a,b)=>a.localeCompare(b,'ru'))) authors.add(new Option(name,name));
  authors.value=previous;
  if(authors.selectedIndex<0)authors.selectedIndex=0;
  refreshAuthor();
  const month = $('month'), last=month.value;
  month.replaceChildren(new Option('Все месяцы',''));
  for (const key of new Set(items.map(r=>r.date.slice(0,7)))) month.add(new Option(monthName(key),key));
  month.value = last;
  if (month.selectedIndex < 0) month.selectedIndex=0;
  refreshMonth();
  $('cards').setAttribute('aria-busy','false');
  render();
}
function showError(e) { $('notice').textContent = e.message; }
async function change(action,r) {
  if (action==='remove' && !await ask('Переместить в удалённые?'+(r.published?' Статья останется на сайте.':''),'Удалить')) return;
  try { await request(action,r); await load(); } catch(e) { showError(e); }
}
function renderCard(r) {
  const starred = stars.includes(r.id);
  const article = node('article','card'+(starred?' favorite':'')+(r.published?' published':'')+(r.archived?' deleted':''));
  article.id='card-'+r.id;
  const head = node('div','cardhead'), summary=node('div','cardSummary'), tools=node('div','cardtools');
  summary.tabIndex=0;
  summary.setAttribute('role','button');
  const date = new Date(r.date.slice(0,10)+'T12:00:00').toLocaleDateString('ru',{day:'numeric',month:'long',year:'numeric'});
  const meta = node('div','cardmeta');
  const status=r.archived?'removed':r.published?'published':r.reviewed?'review':'pending';
  meta.append(node('span','',date),node('span','status '+status,({removed:'Удалено',published:'Опубликовано',review:'В редактуре',pending:'На рассмотрении'})[status]));
  if(admin && r.authorEmail){
    const contact=node('a','contact',r.authorEmail);
    contact.href='mailto:'+r.authorEmail;
    meta.append(contact);
  }
  summary.append(node('div','kicker',r.author),node('h2','',r.data.title),meta);
  const body = node('div','body');
  const canEdit = !r.archived && !r.locked;
  function toggle(force) {
    const open = force ?? !opened.has(r.id);
    if (open) opened.add(r.id); else opened.delete(r.id);
    article.classList.toggle('open',open);
    if (open && !body.childNodes.length) {
      const prose=node('div','prose');
      prose.append(articleFragment(r));
      body.append(prose);
      if (r.link) {
        const link=node('a','source-link','Читать в Журнале');
        link.prepend(icon('book'));link.href=r.link;link.target='_blank';link.rel='noopener';body.append(link);
      }
    }
    summary.setAttribute('aria-expanded',open);
    tools.lastChild.setAttribute('aria-expanded',open);
  }
  article.onclick=e=>{
    if(e.target.closest('button,a') || !window.getSelection().isCollapsed)return;
    toggle();
  };
  summary.onkeydown=e=>{if(e.target===summary && ['Enter',' '].includes(e.key)){e.preventDefault();toggle();}};
  function tool(name,label,fn,on=false) {
    const b=button('',name+(on?' on':''),fn);
    b.title=label;b.setAttribute('aria-label',label);
    if(name==='star') b.setAttribute('aria-pressed',on);
    b.append(icon(name,name==='star' && on));
    tools.append(b);
  }
  if (r.archived) tool('restore','Восстановить',()=>change('restore',r));
  else {
    if(canEdit) tool('edit','Редактировать',()=>edit(r));
    tool('star','Избранное',()=>change('star',r),starred);
    if(admin && !r.published) tool('check','Проверить и опубликовать',()=>edit(r));
    if(canEdit) tool('remove','Удалить из списка',()=>change('remove',r));
  }
  tool('copy','Копировать текст',async e=>{
    const b=e.currentTarget;
    try {
      const copy=node('div');copy.append(articleFragment(r));copy.querySelectorAll('br,p,h2,h3,blockquote,div').forEach(el=>el.after('\n'));
      await navigator.clipboard.writeText(r.data.title+'\n\n'+copy.textContent.trim());
      b.replaceChildren(icon('check'));b.classList.add('on');
      setTimeout(()=>{b.replaceChildren(icon('copy'));b.classList.remove('on');},1400);
    } catch {showError(new Error('Браузер не разрешил копирование.'));}
  });
  tool('down','Раскрыть или свернуть',()=>toggle());
  tools.lastChild.classList.add('toggle');
  head.append(summary,tools);
  article.append(head,body);
  toggle(opened.has(r.id));
  return article;
}
function render(){
  $('clear-search').hidden=!$('search').value;
  const query=$('search').value.toLowerCase().trim();
  const source=items.filter(r=>(!$('sort-author').value||r.author===$('sort-author').value)&&r.date.startsWith($('month').value) &&
    [r.data.title,r.data.body,r.author].some(s=>s.toLowerCase().includes(query)));
  const filters=['Все','Опубликовано','На рассмотрении','Удалённые'];
  const by=f=>source.filter(r=>f==='Удалённые'?r.archived:!r.archived && (f==='Все'||(f==='Опубликовано'?r.published:!r.published)));
  const rows=by(filter);

  $('rubrics').replaceChildren();
  for(const f of filters){
    const count=by(f).length;

    const pill=button(f+' ','pill'+(f===filter?' active':''),()=>{filter=f;render();});
    pill.append(node('span','pillcount',count)); $('rubrics').append(pill);
  }
  $('count').textContent='Статей — '+rows.length;
  $('cards').replaceChildren(...rows.map(renderCard));
  if(!rows.length) $('cards').append(node('p','muted',items.length?'Нет статей с такими условиями.':'Пока статей нет. Добавьте первую статью.'));
}
function preview(src,file){
  const wrap=$('attachment'),img=$('preview');
  wrap.hidden=!src;
  wrap.classList.toggle('loading',!!src);
  img.hidden=true;
  if(!src){img.removeAttribute('src');return;}
  $('file-label').textContent=file?file.name+' · '+Math.ceil(file.size/1024)+' КБ':'Обложка статьи';
  img.onload=()=>{wrap.classList.remove('loading');img.hidden=false;};
  img.onerror=()=>{wrap.classList.remove('loading');$('file-label').textContent='Не удалось открыть изображение';};
  img.src=src;
}
const deskRoot = location.pathname.replace(/\/(users|new|edit\/-?\d+)\/?$/,'/').replace(/\/?$/,'/');
function edit(r){location.assign(deskRoot+(r?'edit/'+r.id:'new')+'/');}
function tagNames(row){return row.data.category.split(',').map(s=>s.trim());}
function setupTags(f,initial){
  const tags=$('tags'), badges=$('badges'), values=new Set(initial);
  function draw(){
    badges.querySelectorAll('button').forEach(b=>b.remove());
    for(const tag of values){
      const b=button('#'+tag+' ×','badge',()=>{values.delete(tag);draw();tags.focus();});
      b.type='button';
      b.setAttribute('aria-label','Убрать '+tag);
      badges.insertBefore(b,tags);
    }
    f.elements.category.value=[...values].join(', ');
    tags.placeholder=values.size?'Ещё…':'#Теософия';
  }
  function commit(){
    const names=tags.value.split(/[\s,#]+/u).filter(Boolean);
    const next=new Set(values);
    for(const name of names){
      if(!/^[\p{L}\p{N}_][\p{L}\p{N}_-]{0,59}$/u.test(name)){tags.setCustomValidity('Используйте буквы, цифры, дефис и подчёркивание.');return false;}
      if(![...next].some(v=>v.toLowerCase()===name.toLowerCase()))next.add(name);
    }
    if(next.size>12){tags.setCustomValidity('Максимум 12 категорий.');return false;}
    next.forEach(n=>values.add(n));
    tags.value='';draw();return true;
  }
  tags.oninput=()=>{tags.setCustomValidity('');if(/[\s,]$|.+#$/u.test(tags.value))commit();};
  tags.onkeydown=e=>{
    if(e.key==='Enter'){e.preventDefault();if(!commit())tags.reportValidity();}
    if(e.key==='Backspace'&&!tags.value){values.delete([...values].pop());draw();}
  };
  tags.onblur=commit;
  draw();
  return ()=>{if(!commit()||!values.size){if(!values.size&&!tags.value)tags.setCustomValidity('Добавьте категорию.');tags.reportValidity();return false;}return true;};
}
// Parse pasted markup in an inert template. Rebuild the supported elements only.
function cleanFragment(html, native=false) {
  const template=document.createElement('template');
  template.innerHTML=html;
  const allowed=new Set('p div br strong b i em a blockquote h2 h3 ol ul li'.split(' '));
  if(native)for(const tag of 'figure figcaption img section h1 h4 h5 h6 span sup sub hr pre code table thead tbody tr th td small cite'.split(' '))allowed.add(tag);
  function walk(source,target){
    for(const child of source.childNodes){
      if(child.nodeType===3){target.append(document.createTextNode(child.data));continue;}
      if(child.nodeType!==1)continue;
      let tag=child.localName;
      if(['script','style','link','meta','iframe','object','embed','svg','xml','noscript','template'].includes(tag))continue;
      if(!native && /^h[1-6]$/.test(tag))tag='h2';
      if(!native && child.classList.contains('MsoQuote'))tag='blockquote';
      let dest=target;
      if(allowed.has(tag)){
        dest=node(tag);
        dest.removeAttribute('class');
        if(native)for(const attr of ['class','id','alt','title','width','height','lang','colspan','rowspan']){
          if(child.hasAttribute(attr))dest.setAttribute(attr,child.getAttribute(attr));
        }
        if(native && tag==='img' && /^(https?:\/\/|\/)/i.test(child.getAttribute('src')))dest.src=child.getAttribute('src');
        if(tag==='a'){
          const href=child.getAttribute('href')||'';
          if(/^(https?:\/\/|mailto:|#|\/(?!\/))/i.test(href))dest.setAttribute('href',href);
        }
        target.append(dest);
      }
      if(!native){
        const style=child.getAttribute('style')||'';
        for(const [test,kind] of [[/(?:^|;)\s*font-weight:\s*(?:bold|[6-9]00)\b/i.test(style),'strong'],[/(?:^|;)\s*font-style:\s*italic\b/i.test(style),'em']]){
          if(test && tag!==kind){const wrap=document.createElement(kind);dest.append(wrap);dest=wrap;}
        }
      }
      walk(child,dest);
    }
  }
  const fragment=document.createDocumentFragment();
  walk(template.content,fragment);
  return fragment;
}
function articleFragment(r,forEdit=false){
  if(r.native||r.data.rich)return cleanFragment(r.data.body,forEdit&&r.native);
  const raw=node('div','',r.data.body).innerHTML;
  return cleanFragment(raw.replace(/\*\*([^*\n]+)\*\*/g,'<strong>$1</strong>')
    .replace(/\[([^\]\n]+)\]\((https?:\/\/[^\s"()]+)\)/g,'<a href="$2">$1</a>')
    .split(/\n\s*\n/).map(p=>'<p>'+p.replaceAll('\n','<br>')+'</p>').join(''));
}
function setupText(area){
  if(current)area.replaceChildren(articleFragment(current,true));
  const initial=area.innerHTML;
  const box=$('link-box'),form=box.querySelector('form');
  const selection=()=>window.getSelection();
  const range=()=>{
    const s=selection();
    if(s.rangeCount&&area.contains(s.getRangeAt(0).commonAncestorContainer))return s.getRangeAt(0).cloneRange();
    const r=document.createRange();r.selectNodeContents(area);r.collapse(false);return r;
  };
  const restore=r=>{area.focus({preventScroll:true});selection().removeAllRanges();selection().addRange(r);};
  const commands={bold:'bold',italic:'italic',heading:'h2',quote:'blockquote'};
  const active=cmd=>['bold','italic'].includes(cmd)?document.queryCommandState(cmd):document.queryCommandValue('formatBlock').toLowerCase()===cmd;
  function state(){
    if(!area.contains(selection().anchorNode))return;
    for(const [id,cmd] of Object.entries(commands))$(id).setAttribute('aria-pressed',active(cmd));
  }
  document.addEventListener('selectionchange',state);
  for(const b of document.querySelectorAll('.editor-tools button'))b.onmousedown=e=>e.preventDefault();
  for(const [id,cmd] of Object.entries(commands))$(id).onclick=()=>{
    restore(range());
    if(id==='bold'||id==='italic')document.execCommand(cmd);
    else document.execCommand('formatBlock',false,active(cmd)?'p':cmd);
    state();
  };
  $('link').onclick=()=>{
    const saved=range(), anchor=saved.startContainer.parentElement?.closest('a');
    const old=anchor&&area.contains(anchor)&&anchor.contains(saved.endContainer)?anchor:null;
    if(old)saved.selectNodeContents(old);
    form.reset();
    form.elements.caption.value=saved.toString();
    form.elements.url.value=old?.href||'';
    box.showModal();
    if(!saved.collapsed)form.elements.url.focus();
    form.onsubmit=async e=>{
      e.preventDefault();
      const url=new URL(form.elements.url.value);
      const caption=form.elements.caption.value.trim();
      if(!['http:','https:'].includes(url.protocol)||!caption)return;
      await dismiss(box);restore(saved);
      if(old){old.href=url.href;if(old.textContent!==caption)old.textContent=caption;}
      else if(!saved.collapsed&&saved.toString()===caption)document.execCommand('createLink',false,url.href);
      else{const a=node('a','',caption);a.href=url.href;document.execCommand('insertHTML',false,a.outerHTML);}
      selection().collapseToEnd();
      const end=selection().anchorNode;
      const link=old||end?.parentElement?.closest('a');
      if(link && area.contains(link)){
        const after=document.createRange();after.setStartAfter(link);after.collapse(true);restore(after);
      }
    };
  };
  box.querySelector('.close').onclick=()=>dismiss(box);
  box.oncancel=e=>{e.preventDefault();dismiss(box);};
  area.onkeydown=e=>{
    if((e.ctrlKey||e.metaKey)&&['KeyB','KeyI','KeyK'].includes(e.code)){
      e.preventDefault();$(({KeyB:'bold',KeyI:'italic',KeyK:'link'})[e.code]).click();
    }
  };
  area.onpaste=e=>{
    e.preventDefault();
    const raw=e.clipboardData.getData('text/html');
    const holder=node('div');
    if(raw)holder.append(cleanFragment(raw));
    if(!holder.textContent.trim()){
      document.execCommand('insertText',false,e.clipboardData.getData('text/plain'));return;
    }
    const r=range();
    r.deleteContents();
    const block=r.startContainer.nodeType===1?r.startContainer:r.startContainer.parentElement;
    const parent=block.closest('p,div,h2,h3,blockquote');
    if(parent && parent!==area && parent.lastChild && holder.querySelector('p,div,h2,h3,blockquote,ul,ol')){
      const tail=r.cloneRange();tail.setEndAfter(parent.lastChild);
      const remainder=tail.extractContents();
      r.setStartAfter(parent);r.collapse(true);
      if(remainder.textContent.trim()){
        const next=document.createElement('p');next.append(remainder);parent.after(next);
      }
      if(!parent.textContent.trim())parent.remove();
    }
    const fragment=document.createDocumentFragment();
    fragment.append(...holder.childNodes);
    const last=fragment.lastChild;
    r.insertNode(fragment);
    r.setStartAfter(last);r.collapse(true);restore(r);
  };
  area.ondrop=e=>e.preventDefault();
  area.onfocus=()=>document.execCommand('defaultParagraphSeparator',false,'p');
  return ()=>current?.native&&area.innerHTML===initial?current.data.body:area.innerHTML;
}
function setupMenu(){
  const panel=$('desk-menu'),trigger=$('menu-open');
  trigger.onclick=()=>{panel.showModal();trigger.setAttribute('aria-expanded','true');};
  panel.onclose=()=>trigger.setAttribute('aria-expanded','false');
  $('menu-close').onclick=()=>dismiss(panel);
  panel.oncancel=e=>{e.preventDefault();dismiss(panel);};
  panel.onclick=e=>{if(e.target===panel && e.clientX<panel.getBoundingClientRect().left)dismiss(panel);};
}
function peoplePanel(){
  const list=$('people-list'),note=$('people-status'),filter=$('person-filter');
  const modal=$('person-edit'),form=$('person-form'),csv=$('csv');
  let entity='users',records=[],seq=0,editing;
  function fields(row){
    const data=new FormData();
    data.set('entity',entity);
    if(row){data.set('originalEmail',row.email);data.set('originalName',row.name);}
    return data;
  }
  async function grant(row,toggle){
    const allow=!row.allowed;
    if(!await ask((allow?'Сделать автором ':'Снять статус автора у ')+row.email+'?',allow?'Сделать автором':'Снять'))return;
    toggle.disabled=true;
    const data=fields(row);data.set('allow',allow?'1':'0');
    try{
      row.allowed=(await request('grant',row,data)).allowed;
      draw();note.textContent=allow?'Доступ к Авторской открыт.':'Доступ к Авторской закрыт.';
    }catch(err){note.textContent=err.message;toggle.disabled=false;}
  }
  function editPerson(row){
    editing=row;
    form.elements.name.value=row.name;
    form.elements.email.value=row.email;
    form.elements.name.required=entity==='users';
    $('edit-hint').hidden=entity!=='users';
    $('person-error').textContent='';
    modal.showModal();
  }
  function draw(){
    const q=filter.value.trim().toLowerCase();
    const rows=records.filter(r=>(r.name+' '+r.email).toLowerCase().includes(q));
    note.textContent='Показано '+rows.length+' из '+records.length;
    list.replaceChildren();
    for(const row of rows){
      const tr=node('tr'),tools=node('td');
      tr.append(node('td','',row.name||'—'),node('td','',row.email),node('td','',row.date),tools);
      tools.append(button('Редактировать','smallbtn',()=>editPerson(row)));
      if(entity==='users'){
        const toggle=button(row.allowed?'Снять статус автора':'Сделать автором','smallbtn',()=>grant(row,toggle));
        toggle.setAttribute('aria-pressed',row.allowed);
        tools.append(toggle);
      }
      list.append(tr);
    }
  }
  async function reload(){
    const n=++seq;
    records=[];list.replaceChildren();csv.disabled=filter.disabled=true;note.textContent='Загрузка…';
    $('date-heading').textContent=entity==='users'?'Дата регистрации':'Дата подписки';
    try{
      const result=await request('directory',{},fields());
      if(n!==seq)return;
      for(const tab of $('lists').children){
        const count=result.counts[tab.dataset.entity];
        tab.querySelector('.pillcount').textContent=count;
      }
      records=result.rows;draw();csv.disabled=!records.length;filter.disabled=false;
    }catch(err){if(n===seq)note.textContent=err.message;}
  }
  for(const tab of $('lists').children)tab.onclick=()=>{
    entity=tab.dataset.entity;filter.value='';
    for(const el of $('lists').children){el.classList.toggle('active',el===tab);el.setAttribute('aria-pressed',el===tab);}
    reload();
  };
  filter.oninput=draw;
  $('reload').onclick=reload;
  $('cancel-person').onclick=()=>dismiss(modal);
  form.onsubmit=async e=>{
    e.preventDefault();
    const data=fields(editing);
    for(const [key,value] of new FormData(form))data.set(key,value);
    const save=form.querySelector('.primary');save.disabled=true;
    try{
      await request('update-person',editing,data);
      await dismiss(modal);await reload();
      note.textContent='Изменения сохранены. '+note.textContent;
    }catch(err){$('person-error').textContent=err.message;}
    finally{save.disabled=false;}
  };
  csv.onclick=()=>{
    const rows=[['Имя','Электронная почта',$('date-heading').textContent],...records.map(r=>[r.name,r.email,r.date])];
    const quote=v=>'"'+String(v).replace(/^\s*[=+@\-\t\r]/,"'$&").replaceAll('"','""')+'"';
    const blob=new Blob(['\ufeff',rows.map(row=>row.map(quote).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'});
    const link=node('a');link.href=URL.createObjectURL(blob);link.download=entity+'-'+new Date().toISOString().slice(0,10)+'.csv';
    link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
  return reload();
}
function feedback(button,busy){
  button.classList.toggle('busy',busy);
  button.setAttribute('aria-busy',String(busy));
}
function success(form,button,result,action){
  button.replaceChildren(icon('check'),'Готово!');
  const done=$('done');
  done.querySelector('p').hidden=!!result?.url;
  done.querySelector('p').textContent=!admin&&!current?'Статья отправлена в редакцию.':'Изменения сохранены.';
  if(result?.url){
    const link=$('published-link');link.prepend(icon('book'));link.href=result.url;link.hidden=false;
  }
  done.hidden=false;
  form.querySelectorAll('input,button').forEach(el=>el.disabled=true);
  $('body').contentEditable='false';
  done.scrollIntoView({block:'nearest'});
}

async function start(){
  const top=$('to-top');
  top.onclick=()=>window.scrollTo({top:0,behavior:lessMotion.matches?'instant':'smooth'});
  const track=()=>top.hidden=scrollY<Math.max(350,innerHeight*.65);
  window.addEventListener('scroll',track,{passive:true});track();
  setupMenu();

  if($('people-list'))return peoplePanel();
  if(!$('editor').hidden){
    const id=location.pathname.match(/\/edit\/(-?\d+)\/?$/)?.[1];
    if(id){
      current=(await request('list')).items.find(x=>x.id===Number(id));
      if(!current||current.locked||current.archived){$('loading-edit').hidden=true;$('modal-title').classList.remove('skeleton');$('modal-title').textContent='Статья недоступна';return;}
    }
    $('modal-title').classList.remove('skeleton');
    $('loading-edit').hidden=true;
    const f=$('edit');
    $('modal-title').textContent=current?'Редактирование статьи':'Новая статья';
    document.title=$('modal-title').textContent+' · Cor Ardens';
    if(current){
      f.elements.title.value=current.data.title;

      preview(current.editedImage||current.image);

    }
    $('save').hidden=!!(current?.native&&current.published);
    $('save').textContent=!admin&&!current?'Отправить в редакцию':'Сохранить';
    if(admin)$('publish').textContent=current?.published?'Обновить в журнале':'Опубликовать в журнале';
    f.hidden=false;
    const checkTags=setupTags(f,current?tagNames(current):[]);
    const serialize=setupText($('body'));
    const bar=f.querySelector('.editor-tools');
    const sticky=()=>bar.classList.toggle('stuck',bar.getBoundingClientRect().top<=0);
    window.addEventListener('scroll',sticky,{passive:true});sticky();
    for(const field of [f.elements.title]){
      field.addEventListener('input',e=>{
        if(e.isComposing||e.inputType?.startsWith('history'))return;
        typesetField(field,e.inputType!=='insertText'||e.data?.length!==1);
      });
      field.addEventListener('compositionend',()=>typesetField(field));
    }
    const title=f.elements.title, initial=title.value;
    function countTitle(){
      const length=Array.from(title.value).length;
      $('title-count').textContent=length;
      $('title-limit').hidden=length<35;
      title.setCustomValidity(length>35 && title.value!==initial?'Сократите заголовок до 35 символов.':'');
    }
    title.addEventListener('input',countTitle);
    countTitle();
    $('remove-cover').onclick=()=>{
      if(objectURL)URL.revokeObjectURL(objectURL);
      objectURL=null;f.elements.image.value='';f.elements.remove_cover.value='1';preview('');
    };
    f.elements.image.onchange=()=>{
      if(objectURL)URL.revokeObjectURL(objectURL);
      const file=f.elements.image.files[0];
      if(file)preview(objectURL=URL.createObjectURL(file),file);
    };
    let saving=false;
    f.onsubmit=async e=>{
      e.preventDefault();
      if(saving)return;
      if(!$('body').textContent.trim()){$('error').textContent='Введите текст статьи.';$('body').focus();return;}
      if(!checkTags())return;
      f.elements.body.value=serialize();
      const action=e.submitter?.value||'save';

      saving=true;
      const submit=e.submitter||$('save'),data=new FormData(f);
      $('error').textContent='';
      f.inert=true;feedback(submit,true);
      const attachment=$('attachment');
      if(f.elements.image.files.length)attachment.classList.add('uploading');
      try{
        const result=await request(action,current||{},data);
        success(f,submit,result,action);
      }catch(error){$('error').textContent=error.message;saving=false;}
      finally{feedback(submit,false);f.inert=false;attachment.classList.remove('uploading');}
    };
    return;
  }
  refreshMonth=picker($('month'),'Месяц');
  $('clear-search').onclick=()=>{$('search').value='';$('search').focus();render();};
  refreshAuthor=picker($('sort-author'),'Автор');
  $('sort-author').onchange=render;

  $('search').oninput=$('month').onchange=render;
  $('collapse').onclick=()=>{opened.clear();render();};
  $('expand').onclick=()=>document.querySelectorAll('.card:not(.open) .toggle').forEach(b=>b.click());
  await load();
}
// Keep the original selects as the source for form submission and filters.
function picker(select, name) {
  const box=node('div','picker'), label=node('span'), list=node('div','picker-list');
  const trigger=button('','picker-toggle',()=>opened() ? close() : open());
  trigger.type='button';
  trigger.id=select.id+'-trigger';
  trigger.append(label,icon('down'));
  trigger.setAttribute('role','combobox');
  trigger.setAttribute('aria-expanded','false');
  trigger.setAttribute('aria-label',name);
  trigger.setAttribute('aria-controls',select.id+'-choices');
  list.id=select.id+'-choices';
  list.setAttribute('role','listbox');
  list.setAttribute('aria-label',name);
  select.after(box);
  select.hidden=true;
  box.append(trigger,list);
  const linked=select.labels[0];
  if(linked) linked.htmlFor=trigger.id;
  let index=0, keys='', timer;
  const opened=()=>trigger.getAttribute('aria-expanded')==='true';
  function refresh() {
    label.textContent=select.selectedOptions[0]?.textContent || name;
    list.replaceChildren(...Array.from(select.options,(option,i)=>{
      const item=node('div','',option.textContent);
      item.id=list.id+'-'+i;
      item.setAttribute('role','option');
      item.setAttribute('aria-selected',String(option.selected));
      item.onclick=()=>choose(i);
      return item;
    }));
  }
  function focusOption(i) {
    index=Math.max(0,Math.min(i,list.children.length-1));
    const item=list.children[index];
    list.querySelector('.active')?.classList.remove('active');
    item.classList.add('active');
    trigger.setAttribute('aria-activedescendant',item.id);
    if(item.offsetTop<list.scrollTop)list.scrollTop=item.offsetTop;
    if(item.offsetTop+item.offsetHeight>list.scrollTop+list.clientHeight)
      {
        const rows=Math.max(1,Math.floor((list.clientHeight-12)/item.offsetHeight));
        list.scrollTop=Math.max(0,list.children[Math.max(0,index-rows+1)].offsetTop-6);
      }
  }
  function place(){
    const bounds=box.getBoundingClientRect(), dialog=box.closest('dialog');
    const top=dialog ? dialog.querySelector('header').getBoundingClientRect().bottom : 0;
    const bottom=dialog ? dialog.getBoundingClientRect().bottom : innerHeight;
    const below=bottom-bounds.bottom-12, above=bounds.top-top-12;
    const up=below<Math.min(list.scrollHeight,260) && above>below;
    list.classList.toggle('above',up);
    list.style.maxHeight=Math.max(80,Math.min(320,up?above:below))+'px';
  }
  function open(){
    refresh();
    trigger.setAttribute('aria-expanded','true');
    place();
    list.scrollTop=0;
    focusOption(select.selectedIndex);
  }
  function close(){
    trigger.setAttribute('aria-expanded','false');
    trigger.removeAttribute('aria-activedescendant');
    keys='';
  }
  function choose(i){
    select.selectedIndex=i;
    close();
    select.dispatchEvent(new Event('change',{bubbles:true}));
    trigger.focus({preventScroll:true});
  }
  select.addEventListener('change',refresh);
  document.addEventListener('pointerdown',e=>{if(opened()&&!box.contains(e.target))close();});
  document.addEventListener('focusin',e=>{if(opened()&&!box.contains(e.target))close();});
  window.addEventListener('resize',()=>{if(opened())place();});
  box.closest('dialog')?.addEventListener('close',close);
  trigger.onkeydown=e=>{
    if(e.key==='Tab'){close();return;}
    if(e.key==='Escape' && opened()){
      e.preventDefault();e.stopPropagation();close();return;
    }
    if(e.key==='Enter'||e.key===' '){
      e.preventDefault();if(opened())choose(index);else open();return;
    }
    if(e.ctrlKey||e.metaKey||e.altKey)return;
    if(['ArrowDown','ArrowUp','Home','End'].includes(e.key)){
      e.preventDefault();
      if(!opened())open();
      focusOption(({ArrowDown:index+1,ArrowUp:index-1,Home:0,End:list.children.length-1})[e.key]);
    }else if(e.key.length===1){
      e.preventDefault();if(!opened())open();
      keys+=e.key.toLowerCase();
      clearTimeout(timer);timer=setTimeout(()=>{keys='';},650);
      const i=Array.from(select.options).findIndex(o=>o.text.toLowerCase().startsWith(keys));
      if(i>=0)focusOption(i);
    }
  };
  refresh();
  return refresh;
}

const lessMotion=matchMedia('(prefers-reduced-motion: reduce)');
async function dismiss(dialog) {
  if(!dialog.open || dialog.classList.contains('closing'))return;
  dialog.classList.add('closing');
  if(!lessMotion.matches)await Promise.allSettled(dialog.getAnimations().map(a=>a.finished));
  dialog.close();
  dialog.classList.remove('closing');
}
function ask(question,action) {
  const d=$('confirmation');
  $('question').textContent=question;
  $('accept').textContent=action;
  return new Promise(resolve=>{
    const finish=async result=>{await dismiss(d);resolve(result);};
    d.oncancel=e=>{e.preventDefault();finish(false);};
    d.querySelector('.cancel').onclick=()=>finish(false);
    $('accept').onclick=()=>finish(true);
    d.showModal();
  });
}

// Format prose while editing, without altering links, code or literal measurements.
function typesetProse(text) {
  return text.replace(/(https?:\/\/[^\s"«»]+|`[^`\n]*`|<[^>\n]+>)|[^<`\n]+?(?=https?:\/\/|[<`\n]|$)/gi,(chunk,literal)=>{
    if(literal)return literal;
    return chunk
      .replace(/(^|[\s(«])"([^"\n]+)"/gu,'$1«$2»')
      .replace(/(?<!\.)\.{3}(?!\.)/g,'…')
      .replace(/(^|[ \u00a0])(?:--?|–|—) (?=\S|$)/g,(_,lead)=>lead?'\u00a0— ':'— ')
      .replace(/(?<![^\s(«„])((?:а|и|но|да|не|ни|в|во|на|к|ко|с|со|у|о|об|обо|от|ото|до|по|из|изо|за|под|подо|над|надо|при|про|для|без|безо|через|между|или|либо|что|как|чтобы|если|то|же|ли|бы|ведь|№|§|[А-ЯЁ]\.)) (?=\S)/giu,
        (_,word)=>word+'\u00a0')
      .replace(/(\d) (гг?\.|вв?\.|%)(?=\s|$)/gu,'$1\u00a0$2');
  });
}
function typesetField(field,whole=false){
  if(current?.native && field.name==='body')return;
  const {value,selectionStart:start,selectionEnd:end,selectionDirection,scrollTop}=field;
  const left=whole||!start?0:value.lastIndexOf('\n',start-1)+1;
  const next=value.indexOf('\n',end);
  const right=whole||next===-1?value.length:next;
  const part=value.slice(left,right);
  const formatted=typesetProse(part);
  if(part===formatted)return;
  const map=pos=>pos===right?left+formatted.length:left+typesetProse(value.slice(left,pos)).length;
  field.setRangeText(formatted,left,right);
  field.setSelectionRange(map(start),map(end),selectionDirection);
  field.scrollTop=scrollTop;
}
let refreshMonth,refreshAuthor;
theme(localStorage.getItem('corRedTheme') || 'light');
$('theme').onclick = () => {
  const next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
  localStorage.setItem('corRedTheme', next);
  theme(next);
};
if(nonce) start().catch(e=>{$('loading-edit').hidden=true;$('modal-title').classList.remove('skeleton');$('cards').replaceChildren();$('cards').setAttribute('aria-busy','false');($('editor').hidden?$('notice'):$('modal-title')).textContent=e.message;});else login();
