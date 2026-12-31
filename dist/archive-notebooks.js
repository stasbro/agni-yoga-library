const NOTEBOOK_EDITORIAL=[
 'Вставки в тексте курсивом, в том числе взятые в круглые скобки, являются комментариями или дополнением Е.\u00a0И.\u00a0Рерих; некоторые из таких дополнений или пометок Е.\u00a0И.\u00a0Рерих в оригинале выполнены чернилами красного цвета.',
 'Примечания и дополнения, выражающие нашу точку зрения, отмечены – А.В. Дополнения или вставки, с очевидностью и бесспорностью следующие из контекста, взяты в квадратные скобки, а выражающие наше мнение, взяты в наклонные скобки.'
];
/* Bibliographic metadata is kept separate from the archival transcription. */
function archiveNotebookCard(book,reading=true){return archiveNotebook327Card(book,reading)}

function archiveNotebook327Card(book,reading=true){
 const a=book.archive,number=esc(a.archiveNumber),date=formatDisplayDate(a.archiveNumber==='327'?'1929–1930; 1934 · датировка по имени исходного файла':a.date);
 const title=reading?`<a href="#book/${book.id}" aria-label="Читать тетрадь № ${number}">Тетрадь № ${number}</a>`:`Тетрадь № ${number}`;
 const editorial=NOTEBOOK_EDITORIAL.map(text=>`<p>${esc(text).replace('– А.В.','<em>– А.В.</em>')}</p>`).join('');
 return `<article class="archive-notebook-card archive-spread-card" data-notebook="${number}"><div class="archive-card-content"><h3>${title}</h3><div class="archive-variable"><p class="archive-date">${esc(date)}</p><p class="archive-description">${esc(a.description)}</p>${a.sourceNotice?`<p class="archive-source-notice">${esc(a.sourceNotice)}</p>`:''}</div><div class="archive-tags"><span>Московский корпус</span><span>${esc(a.sourceType||'Автограф')}</span><span>${esc(a.extent||`${a.spreads} разворотов`)}</span></div><div class="archive-links"><a href="${esc(a.pdf)}" target="_blank" rel="noopener noreferrer">Скан-копия в музее Востока<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7M21 3l-10 10M10 4H4v17h17v-6"/></svg></a><a href="${esc(a.docx)}" download>Скачать документ .docx<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-4-4 4 4 4-4M4 16v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/></svg></a><a href="${esc(a.forum||'urusvati/')}" target="_blank" rel="noopener noreferrer">${a.forum?'На форуме':'Каталог тетрадей'}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7M21 3l-10 10M10 4H4v17h17v-6"/></svg></a></div><div class="archive-editorial">${editorial}</div><p class="archive-credit">${esc(a.transcription)}. Редакция: ${esc(a.editor)}, ${esc(formatDisplayDate(a.edition).replace(/\.$/,''))}.</p></div></article>`;
}
function archiveNotebookDetails(book){
 return `<details class="archive-reader-info archive-reader-info-327" data-expanded="false"><summary><span class="archive-info-toggle" aria-hidden="true"><span class="archive-info-dots"><i></i><i></i><i></i></span><svg class="archive-info-cross" viewBox="0 0 24 24"><path d="m5 5 14 14M5 19 19 5"/></svg></span><span>О тетради</span></summary>${archiveNotebook327Card(book,false)}</details>`;
}
function wireArchiveNotebookDetails(root){
 for(const details of root.querySelectorAll('.archive-reader-info-327')){
  if(details.dataset.infoWired)continue;details.dataset.infoWired='true';
  const summary=details.querySelector('summary'),article=details.querySelector('article'),content=article.querySelector('.archive-card-content');let expanded=details.open,motion=null,fade=null;
  summary.addEventListener('click',event=>{
   event.preventDefault();const from=details.getBoundingClientRect().height;
   expanded=!expanded;motion?.cancel();fade?.cancel();details.style.height='';details.dataset.expanded=String(expanded);
   if(reducedMotion()){details.open=expanded;return}
   details.open=true;
   const to=expanded?details.getBoundingClientRect().height:summary.getBoundingClientRect().height;
   details.style.height=from+'px';details.classList.add('archive-info-animating');
   const current=details.animate([{height:from+'px'},{height:to+'px'}],{duration:320,easing:'cubic-bezier(.22,1,.36,1)',fill:'forwards'});motion=current;
   fade=content.animate([{opacity:expanded?0:1,transform:expanded?'translateY(-6px)':'translateY(0)'},{opacity:expanded?1:0,transform:expanded?'translateY(0)':'translateY(-6px)'}],{duration:expanded?220:140,delay:expanded?80:0,easing:'ease-out',fill:'both'});
   current.finished.then(()=>{if(motion!==current)return;details.open=expanded;details.style.height='';details.classList.remove('archive-info-animating');current.cancel();fade?.cancel();motion=null;fade=null}).catch(()=>{});
  });
 }
}
let notebookInfoDialog=null;
function closeNotebookInfo(immediate=false,restoreFocus=true){
 const state=notebookInfoDialog;if(!state||state.closing)return;state.closing=true;
 const {dialog,trigger}=state;const content=dialog.querySelector('.archive-card-content'),contentOpacity=getComputedStyle(content).opacity;const opacity=getComputedStyle(dialog).opacity,transform=getComputedStyle(dialog).transform;
 state.motion?.cancel();state.fade?.cancel();
 const finish=()=>{if(notebookInfoDialog!==state)return;notebookInfoDialog=null;dialog.close();dialog.remove();if(restoreFocus&&trigger?.isConnected)trigger.focus({preventScroll:true})};
 if(immediate||reducedMotion()){finish();return}
 dialog.classList.add('is-closing');
 content.animate([{opacity:contentOpacity},{opacity:0}],{duration:130,fill:'forwards'});
 state.motion=dialog.animate([{opacity,transform},{opacity:0,transform:'translateY(12px) scale(.985)'}],{duration:220,easing:'ease-in',fill:'forwards'});
 state.motion.finished.then(finish).catch(finish);
}
function openNotebookInfo(book,trigger){
 if(notebookInfoDialog){const old=notebookInfoDialog;notebookInfoDialog=null;old.motion?.cancel();old.fade?.cancel();old.dialog.close();old.dialog.remove()}
 const dialog=document.createElement('dialog');dialog.className='notebook-info-dialog';dialog.setAttribute('aria-label','О тетради № '+book.archive.archiveNumber);
 dialog.innerHTML=`<button class="notebook-info-close" type="button" aria-label="Закрыть информацию о тетради">${icon('close')}</button>${archiveNotebook327Card(book,false)}`;
 document.body.append(dialog);const state={dialog,trigger,closing:false};notebookInfoDialog=state;
 dialog.querySelector('.notebook-info-close').onclick=()=>closeNotebookInfo();
 dialog.addEventListener('cancel',event=>{event.preventDefault();closeNotebookInfo()});
 dialog.addEventListener('click',event=>{if(event.target===dialog){const r=dialog.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)closeNotebookInfo()}});
 dialog.showModal();dialog.querySelector('.notebook-info-close').focus();
 if(!reducedMotion()){
  state.motion=dialog.animate([{opacity:0,transform:'translateY(16px) scale(.985)'},{opacity:1,transform:'translateY(0) scale(1)'}],{duration:280,easing:'cubic-bezier(.22,1,.36,1)'});
  state.fade=dialog.querySelector('.archive-card-content').animate([{opacity:0,transform:'translateY(6px)'},{opacity:1,transform:'translateY(0)'}],{duration:220,delay:90,easing:'ease-out',fill:'both'});
 }
}
document.addEventListener('click',event=>{const trigger=event.target.closest('[data-book-info]');if(!trigger)return;const book=catalog.find(book=>book.id===Number(trigger.dataset.bookInfo));if(book?.archive){event.preventDefault();openNotebookInfo(book,trigger)}});
window.addEventListener('library:navigate',()=>closeNotebookInfo(true,false));
window.addEventListener('hashchange',()=>closeNotebookInfo(true,false));
