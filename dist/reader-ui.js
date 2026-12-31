/* Imported book markup is content, never executable code. */
function safeReadingHTML(html){
 const template=document.createElement('template');template.innerHTML=String(html||'');
 const allowed=new Set(['P','BR','HR','STRONG','B','EM','I','U','BLOCKQUOTE','SECTION','SPAN','A','UL','OL','LI','H2','H3','H4','DIV','TABLE','TBODY','TR','TD','TH','IMG']);
 const classes=new Set(['verse','notebook-rule','excerpt-omission','favorite-excerpt-part','favorite-excerpt-source','source-reference','source-editorial-heading','source-editorial-comment','source-note-label','source-original','source-bracket','source-editorial-inline','source-subscript','source-superscript','source-image','docx-note-inline','docx-strike','docx-cyan','docx-navy','docx-gray','docx-deep-blue','docx-ink','docx-red','docx-blue','docx-indigo','source-spread','docx-note-ref','docx-note-number','source-table']);
 for(const node of [...template.content.querySelectorAll('*')]){
  if(['SCRIPT','STYLE','IFRAME','OBJECT','SVG','MATH','TEMPLATE'].includes(node.tagName)){node.remove();continue;}
  if(!allowed.has(node.tagName)){node.replaceWith(...node.childNodes);continue;}
  const src=node.getAttribute('src'),alt=node.getAttribute('alt'),href=node.getAttribute('href'),names=[...node.classList].filter(name=>classes.has(name)||/^(?:docx-note-\d+|docx-color-[0-9a-f]{6})$/.test(name));
  for(const attribute of [...node.attributes])node.removeAttribute(attribute.name);
  if(names.length)node.className=names.join(' ');
  if(node.tagName==='IMG'){
   if(!/^assets\/notebooks\/images\/[0-9а-я.]+\/[0-9a-f]{20}\.(?:png|jpe?g|gif|webp)$/.test(src||'')){node.remove();continue}
   node.setAttribute('src',src);node.setAttribute('alt',alt||'');node.setAttribute('loading','lazy');
  }
  if(node.tagName==='A'&&href&&!/[\\\x00-\x20\x7f]/.test(href)){
   try{const url=new URL(href,location.href);if(['http:','https:'].includes(url.protocol)&&!href.startsWith('//')){node.setAttribute('href',href);node.rel='noopener noreferrer';}}catch{}
  }
 }
 return template.innerHTML;
}
/* Shared reading UI: content placeholders and click/tap editorial annotations. */
function skeletonMarkup(kind='reader'){
 const lines=kind==='catalog'?8:kind==='results'?3:6;
 return `<div class="skeleton-layout skeleton-${kind}" role="status" aria-label="Загрузка"><span class="sr-only">Загрузка</span><div aria-hidden="true"><div class="skeleton skeleton-caption"></div>${Array.from({length:lines},(_,i)=>`<div class="skeleton skeleton-line${i===lines-1?' skeleton-short':''}"></div>`).join('')}</div></div>`;
}
function annotatedHTML(html,notes=[],seen=new Set()){
 html=safeReadingHTML(html);
 if(!notes?.length)return html;
 const template=document.createElement('template');template.innerHTML=html;
 for(const marker of template.content.querySelectorAll('.docx-note-ref')){
  const id=[...marker.classList].find(name=>/^docx-note-\d+$/.test(name));
  const note=notes.find(note=>note.id==='docx-'+id?.split('-').pop());if(!note)continue;
  const trigger=document.createElement('button');trigger.type='button';trigger.className=note.numbered?'note-trigger note-number':'note-trigger';trigger.append(...marker.childNodes);trigger.dataset.annotation=JSON.stringify(note);trigger.setAttribute('aria-label',note.numbered?'Открыть примечание '+note.number:trigger.textContent+' — открыть примечание');trigger.setAttribute('aria-haspopup','dialog');trigger.setAttribute('aria-expanded','false');marker.replaceWith(trigger);seen.add(note.id);
 }
 const walker=document.createTreeWalker(template.content,NodeFilter.SHOW_TEXT);const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);
 for(const node of nodes){if(node.parentElement?.closest('button,a,script,style'))continue;let remaining=node.textContent;const fragment=document.createDocumentFragment();let changed=false;
  while(remaining){
   let best=null;
   for(const note of notes){if(seen.has(note.id))continue;let pattern;try{pattern=new RegExp(note.pattern||note.label.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'iu')}catch{continue}const match=remaining.match(pattern);if(match&&(!best||match.index<best.match.index))best={note,match}}
   if(!best){fragment.append(document.createTextNode(remaining));break}
   const {note,match}=best;fragment.append(document.createTextNode(remaining.slice(0,match.index)));const trigger=document.createElement('button');trigger.type='button';trigger.className='note-trigger';trigger.textContent=match[0];trigger.dataset.annotation=JSON.stringify(note);trigger.setAttribute('aria-label',match[0]+' — открыть примечание');trigger.setAttribute('aria-haspopup','dialog');trigger.setAttribute('aria-expanded','false');fragment.append(trigger);seen.add(note.id);for(const other of notes){let sameTerm=false;try{sameTerm=new RegExp(other.pattern||other.label.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'iu').test(match[0])}catch{}const clean=t=>t.toLocaleLowerCase('ru').replace(/[^а-яёa-z0-9]/g,'');if(sameTerm||clean(other.text)===clean(note.text))seen.add(other.id)}remaining=remaining.slice(match.index+match[0].length).replace(/^\*+/,'');changed=true;
  }
  if(changed)node.replaceWith(fragment);
 }
 return template.innerHTML;
}
let openAnnotation=null;
function closeAnnotation(restore=false){if(!openAnnotation)return;const {trigger,panel,controller}=openAnnotation;openAnnotation=null;controller.abort();trigger.setAttribute('aria-expanded','false');trigger.removeAttribute('aria-controls');panel.remove();if(restore&&trigger.isConnected)trigger.focus({preventScroll:true})}
function showAnnotation(trigger){
 if(openAnnotation?.trigger===trigger){closeAnnotation(true);return}closeAnnotation();let note;try{note=JSON.parse(trigger.dataset.annotation)}catch{return}
 const panel=document.createElement('div');panel.className='annotation-card';panel.id='reader-annotation';panel.role='dialog';panel.tabIndex=-1;panel.setAttribute('aria-labelledby','reader-annotation-title');panel.setAttribute('aria-describedby','reader-annotation-body');
 const close=document.createElement('button');close.type='button';close.className='annotation-close';close.setAttribute('aria-label','Закрыть примечание');close.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 5 14 14M5 19 19 5"/></svg>';close.onclick=()=>closeAnnotation(true);panel.append(close);
 const caption=document.createElement('span');caption.className='annotation-caption';caption.textContent=note.caption||'Примечание редактора';panel.append(caption);
 if(note.numbered){panel.removeAttribute('aria-labelledby');panel.setAttribute('aria-label',note.caption||'Примечание редактора')}else{const heading=document.createElement('h3');heading.id='reader-annotation-title';heading.textContent=note.label;panel.append(heading)}
 const body=document.createElement('div');body.id='reader-annotation-body';if(typeof note.html==='string')body.innerHTML=safeReadingHTML(note.html);else body.textContent=note.text;panel.append(body);

 if(note.verbatim)panel.setAttribute('data-verbatim','');
 document.body.append(panel);trigger.setAttribute('aria-expanded','true');trigger.setAttribute('aria-controls',panel.id);const controller=new AbortController();openAnnotation={trigger,panel,controller};
 const position=()=>{if(!trigger.isConnected){closeAnnotation();return}const r=trigger.getBoundingClientRect(),p=panel.getBoundingClientRect(),width=document.documentElement.clientWidth,height=window.innerHeight;panel.style.left=Math.max(12,Math.min(r.left,width-p.width-12))+'px';panel.style.top=Math.max(12,Math.min(r.bottom+8,height-p.height-12))+'px';if(r.bottom+8+p.height>height-12&&r.top-p.height-8>=12)panel.style.top=(r.top-p.height-8)+'px'};
 position();panel.focus({preventScroll:true});window.addEventListener('resize',position,{signal:controller.signal});window.addEventListener('scroll',position,{capture:true,passive:true,signal:controller.signal});
}
document.addEventListener('click',event=>{const trigger=event.target.closest('.note-trigger');if(trigger){showAnnotation(trigger);return}if(openAnnotation&&!openAnnotation.panel.contains(event.target))closeAnnotation()});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&openAnnotation){event.preventDefault();event.stopImmediatePropagation();closeAnnotation(true)}});
window.addEventListener('hashchange',()=>closeAnnotation());
