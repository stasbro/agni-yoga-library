(() => {
 'use strict';
 const picker=document.querySelector('[data-dictionary-picker]');
 const toggle=picker?.querySelector('[data-dictionary-trigger]');
 const menu=picker?.querySelector('#cor-dictionary-menu');
 const switches=Array.from(picker?.querySelectorAll('input[data-dictionary-source]')||[]);
 const payload=document.querySelector('script#cor-symphony-data[type="application/json"]');
 const reading=document.querySelector('#content .reading-copy');
 const popup=window.corNotePopover;
 if(!toggle||!menu||!payload||!reading||!popup)return;

 let data;
 try {data=JSON.parse(payload.textContent);} catch {return;}
 if(!Array.isArray(data?.entries))return;
 const refined=data.refined===true;
 const preference='cor-ardens-dictionary';
 const oldPreference='cor-ardens-symphony-enabled';
 const status=document.querySelector('#cor-symphony-status');
 const choices=['off','symphony','reference','both'];
 const labels={off:'Словари: выкл.',symphony:'С. Ключникова',reference:'А. Рыженко',both:'Оба словаря'};
 const sourceEntries={symphony:data.entries,reference:data.referenceEntries||[]};
 const readChoice=()=>{
  for(const storage of [localStorage,sessionStorage]){
   try{const saved=storage.getItem(preference);if(choices.includes(saved))return saved;
    if(storage.getItem(oldPreference)==='1')return 'symphony';}catch{}
  }
  return 'off';
 };
 const saveChoice=choice=>{
  try{localStorage.setItem(preference,choice);return;}catch{}
  try{sessionStorage.setItem(preference,choice);}catch{}
 };
 const activeSources=choice=>choice==='both'?['symphony','reference']:choice==='off'?[]:[choice];
 const capitalize=s=>s.trimStart().replace(/\p{L}/u,letter=>letter.toLocaleUpperCase('ru'));
 const tidy=s=>typeof s==='string'?s.trim().replace(/\s+/gu,' '):'';
 const key=s=>tidy(s).toLocaleLowerCase('ru');
 const escapeRegex=s=>s.replace(/[.*+?^{}()|[\]\\$]/g,'\\$&');
 const word='\\p{L}\\p{N}\\p{M}\\p{Pc}';
 const ignore='a,button,input,textarea,select,option,code,pre,kbd,samp,script,style,svg,math,dialog,sup,.ayl-note-ref,.docx-note-ref,[data-open-note],[role="button"],[contenteditable],[hidden],[aria-hidden="true"]';
 const maxMatches=1200;
 let selected=null, matchers=[], groups=[], panel=null;

 function configure(choice){
  matchers=activeSources(choice).flatMap(source=>{
   const terms=new Map();
   for(const entry of sourceEntries[source]){
    if(!entry||!tidy(entry.title)||!tidy(entry.text))continue;
    for(const form of [entry.title,...(Array.isArray(entry.forms)?entry.forms:[])]){
     const name=key(form);
     if(name&&name.length<=180&&!terms.has(name))terms.set(name,entry);
    }
   }
   const alternatives=Array.from(terms.keys()).sort((a,b)=>b.length-a.length)
    .map(s=>s.split(' ').map(escapeRegex).join('\\s+')).join('|');
   return terms.size?[{source,terms,pattern:new RegExp('(^|[^'+word+'])('+alternatives+')(?!['+word+'])','giu')}]:[];
  });
 }
 const paragraph=(container,text,className='')=>{
  const p=document.createElement('p');p.className=className;p.textContent=text;container.append(p);return p;
 };
 const sourceLink=entry=>{
  if(!tidy(entry.sourceLabel)||typeof entry.url!=='string'||!entry.url.trim())return null;
  try{
   const url=new URL(entry.url,location.href);
   if(url.protocol!=='http:'&&url.protocol!=='https:')return null;
   const a=document.createElement('a');a.className='cor-symphony-source';a.href=url.href;a.textContent=entry.sourceLabel;return a;
  }catch{return null;}
 };
 function renderEntry(container,entry,source){
  const add=text=>paragraph(container,refined?capitalize(text):text);
  if(source==='reference'&&Array.isArray(entry.notes)){
   for(const note of entry.notes){
    if(note.related||entry.notes.length>1){
     const heading=document.createElement('div');heading.className='cor-reference-note-heading';
     if(note.related){
      const link=document.createElement('a');link.href=note.url;link.textContent=note.title;heading.append(link);
     }else heading.textContent=note.title;
     container.append(heading);
    }
    add(note.text);
   }
   if(!entry.notes.length)add(entry.text);
   if(entry.more)paragraph(container,'Другие значения и полный текст — в статье справочника.','cor-reference-note-warning');
   if(entry.incomplete)paragraph(container,entry.notes.length?'Не все отсылки удалось однозначно раскрыть.':'В справочнике нет однозначного толкования по этой отсылке.','cor-reference-note-warning');
  }else add(entry.text);
 }
 function showTerm(mark,items){
  const sources=['symphony','reference'].filter(source=>items.some(item=>item.source===source));
  const both=sources.length>1;
  panel=popup.open(mark,{
   label:both?'Примечания из двух словарей':sources[0]==='reference'?'Примечание из словаря А. Рыженко':'Примечание из словаря С. Ключникова',
   className:(sources.includes('reference')?'cor-reference-popover':'')+(both?' cor-dual-dictionary-popover':''),
   render(body,footer){
    const jumps=both?document.createElement('nav'):null;
    if(jumps){
     footer.classList.add('cor-dual-dictionary-links');
     jumps.className='cor-dual-dictionary-jumps';jumps.setAttribute('aria-label','Перейти к толкованию');
     body.append(jumps);
    }
    for(const source of sources){
     const matches=items.filter(item=>item.source===source);
     const section=document.createElement('section');section.className='cor-dictionary-answer';
     if(both){
      const heading=document.createElement('div');heading.className='cor-dictionary-answer-label';
      const swatch=document.createElement('span');swatch.className='cor-dictionary-swatch';swatch.dataset.source=source;swatch.setAttribute('aria-hidden','true');
      heading.append(swatch,labels[source]);section.append(heading);
     }
     for(const {entry} of matches){
      if(matches.length>1){
       const title=document.createElement('div');title.className='cor-reference-note-heading';title.textContent=entry.title;section.append(title);
      }
      renderEntry(section,entry,source);
      const link=sourceLink(entry);
      if(link)(both||source==='reference'?footer:section).append(link);
     }
     body.append(section);
     if(jumps){
      const button=document.createElement('button');button.type='button';
      const color=document.createElement('span');color.className='cor-dictionary-swatch';color.dataset.source=source;color.setAttribute('aria-hidden','true');
      button.append(color,labels[source]);
      button.setAttribute('aria-label','Перейти к толкованию: '+labels[source]);
      button.addEventListener('click',()=>{
       const top=body.scrollTop+section.getBoundingClientRect().top-body.getBoundingClientRect().top-jumps.offsetHeight-8;
       body.scrollTo({top:Math.max(0,top),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
      });
      jumps.append(button);
     }
    }
   }
  });
 }

 // Match each dictionary independently, then merge overlapping spans. A shared
 // term has one click target, one dual-color mark, and all its source entries.
 function spansFor(text){
  const matches=[];
  for(const {source,terms,pattern} of matchers){
   pattern.lastIndex=0;
   for(let match=pattern.exec(text);match;match=pattern.exec(text)){
    const entry=terms.get(key(match[2]));if(!entry)continue;
    const start=match.index+match[1].length;
    matches.push({start,end:start+match[2].length,source,entry});
   }
  }
  matches.sort((a,b)=>a.start-b.start||b.end-a.end);
  const spans=[];
  for(const match of matches){
   const prev=spans.at(-1);
   if(prev&&match.start<prev.end){
    prev.end=Math.max(prev.end,match.end);prev.items.push(match);
   }else spans.push({start:match.start,end:match.end,items:[match]});
  }
  return spans;
 }
 function itemKey(item){return item.source+'\u0000'+key(item.entry.title);}
 function markMatches(){
  if(!matchers.length)return 0;
  const walk=document.createTreeWalker(reading,NodeFilter.SHOW_TEXT,{
   acceptNode(node){return node.parentElement&&!node.parentElement.closest(ignore)&&node.data.trim()?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT;}
  });
  const nodes=[];
  for(let node=walk.nextNode();node;node=walk.nextNode())nodes.push(node);
  let count=0;const shown=new Set();
  for(const node of nodes){
   const text=node.data,frag=document.createDocumentFragment();
   let end=0;
   for(const span of spansFor(text)){
    if(count>=maxMatches)break;
    const items=Array.from(new Map(span.items.map(item=>[itemKey(item),item])).values());
    if(refined&&items.every(item=>shown.has(itemKey(item))))continue;
    const sources=new Set(items.map(item=>item.source));
    const mark=document.createElement('span');
    mark.className='cor-symphony-term';mark.dataset.dictionarySource=sources.size>1?'both':items[0].source;
    mark.setAttribute('role','button');mark.setAttribute('aria-haspopup','dialog');mark.setAttribute('aria-expanded','false');
    mark.tabIndex=0;mark.textContent=text.slice(span.start,span.end);
    mark.addEventListener('click',()=>{if(!String(getSelection()))showTerm(mark,items);});
    mark.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();showTerm(mark,items);}});
    frag.append(text.slice(end,span.start),mark);end=span.end;count++;
    if(refined)items.forEach(item=>shown.add(itemKey(item)));
   }
   if(end){frag.append(text.slice(end));groups.push({node,parent:node.parentNode,inserted:Array.from(frag.childNodes)});node.replaceWith(frag);}
   if(count>=maxMatches)break;
  }
  return count;
 }
 function resetMarks(){
  for(const {node,parent,inserted} of groups){
   if(inserted.every((part,i)=>part.parentNode===parent&&(!i||inserted[i-1].nextSibling===part))){
    inserted[0].replaceWith(node);inserted.slice(1).forEach(part=>part.remove());
   }else{
    inserted.filter(part=>part.isConnected&&part.nodeType===1&&part.classList.contains('cor-symphony-term'))
     .forEach(mark=>mark.replaceWith(document.createTextNode(mark.textContent)));
   }
  }
  groups=[];
 }
 function setChoice(choice,announce=false){
  if(!choices.includes(choice))choice='off';
  const sources=activeSources(choice);
  switches.forEach(input=>{input.checked=sources.includes(input.dataset.dictionarySource);});
  toggle.querySelector('.picker-label').textContent=labels[choice];
  if(selected===choice)return;
  if(popup.isOpen(panel))popup.close();
  resetMarks();selected=choice;configure(choice);
  const count=markMatches();
  if(status)status.textContent=announce&&choice!=='off'&&!count?'На этой странице нет словарных примечаний.':'';
 }
 function setMenu(open,focus=false){
  menu.hidden=!open;toggle.setAttribute('aria-expanded',String(open));
  if(focus)toggle.focus({preventScroll:true});
 }
 toggle.addEventListener('click',()=>setMenu(menu.hidden));
 switches.forEach(input=>input.addEventListener('change',()=>{
  const active=switches.filter(input=>input.checked).map(input=>input.dataset.dictionarySource);
  const choice=active.length===2?'both':active[0]||'off';
  saveChoice(choice);setChoice(choice,true);
 }));
 document.addEventListener('pointerdown',event=>{if(!menu.hidden&&!picker.contains(event.target))setMenu(false);});
 document.addEventListener('focusin',event=>{if(!menu.hidden&&!picker.contains(event.target))setMenu(false);});
 picker.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&!menu.hidden){event.preventDefault();event.stopPropagation();setMenu(false,true);}
  else if(event.key==='ArrowDown'&&event.target===toggle){event.preventDefault();setMenu(true);switches[0]?.focus();}
 });
 setChoice(readChoice());
 addEventListener('pageshow',()=>setChoice(readChoice()));
 addEventListener('storage',event=>{if(event.key===preference||event.key===null)setChoice(readChoice());});
})();
