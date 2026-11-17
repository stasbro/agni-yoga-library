/* Bibliographic metadata is kept separate from the archival transcription. */
function archiveNotebookCard(book,reading=true){
 const a=book.archive;
 if(a.archiveNumber==='327')return archiveNotebook327Card(book,reading);
 const date=a.date.replace(' - ',' — ');
 return `<article class="archive-notebook-card" data-notebook="${esc(a.archiveNumber)}"><h3>Тетрадь № ${esc(a.archiveNumber)}</h3><p class="archive-date">${esc(date)}</p><div class="archive-tags"><span>Московский корпус</span><span>Рукопись</span><span>${a.spreads} ${pluralForm(a.spreads,'разворот','разворота','разворотов')}</span></div><p>${esc(a.description)}</p><p>Номер Урусвати: ${esc(a.forumNumber)} · Музейный PDF: ${esc(a.museumFile)}</p><p class="archive-credit">${esc(a.transcription)}. Редакция: ${esc(a.editor)}, ${esc(a.edition)}.</p>${a.editorial?`<div class="archive-editorial">${a.editorial.map(text=>`<p>${esc(text).replace('– А.В.','<em>– А.В.</em>')}</p>`).join('')}</div>`:''}<div class="archive-links">${reading?`<a href="#book/${book.id}">${icon('book')} Читать</a>`:''}<a href="${esc(a.docx)}" download>${icon('download')} DOCX</a><a href="${esc(a.pdf)}" target="_blank" rel="noopener noreferrer">${icon('link')} Оригинал PDF</a></div></article>`;
}

function archiveNotebook327Card(book,reading=true){
 const a=book.archive;
 const title=reading?`<a href="#book/${book.id}" aria-label="Читать тетрадь № 327">Тетрадь № 327</a>`:'Тетрадь № 327';
 const editorial=(a.editorial||[]).map(text=>`<p>${esc(text).replace('– А.В.','<em>– А.В.</em>')}</p>`).join('');
 return `<article class="archive-notebook-card" data-notebook="327"><h3>${title}</h3><p class="archive-date">1929–1930; 1934 · датировка по имени исходного файла</p><div class="archive-tags"><span>Московский корпус</span><span>Рукопись</span><span>${a.spreads} разворотов</span></div><p>${esc(a.description)}</p><hr class="archive-description-divider"><div class="archive-editorial">${editorial}</div><p class="archive-credit">${esc(a.transcription)}. Редакция: ${esc(a.editor)}, ${esc(a.edition)}.</p><div class="archive-links"><a href="${esc(a.pdf)}" target="_blank" rel="noopener noreferrer">Скан в музее Востока<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7M21 3l-10 10M10 4H4v17h17v-6"/></svg></a><a href="${esc(a.docx)}" download>Скачать документом<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/></svg></a><a href="${esc(a.forum)}" target="_blank" rel="noopener noreferrer">На форуме<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7M21 3l-10 10M10 4H4v17h17v-6"/></svg></a></div></article>`;
}
function archiveNotebookDetails(book){
 return `<details class="archive-reader-info archive-reader-info-327"><summary><span class="archive-info-toggle" aria-hidden="true"><svg class="archive-info-dots" viewBox="0 0 12 2"><circle cx="1" cy="1" r="1"/><circle cx="6" cy="1" r="1"/><circle cx="11" cy="1" r="1"/></svg><svg class="archive-info-cross" viewBox="0 0 24 24"><path d="m5 5 14 14M5 19 19 5"/></svg></span><span>О тетради</span></summary>${archiveNotebook327Card(book,false)}</details>`;
}
function wireArchiveNotebookDetails(root){
 const details=root.querySelector('.archive-reader-info-327');if(!details)return;
 const summary=details.querySelector('summary'),panel=details.querySelector('article');
 let expanded=details.open,motion=null,fade=null;
 summary.addEventListener('click',event=>{
  event.preventDefault();const from=details.getBoundingClientRect().height;
  expanded=!expanded;motion?.cancel();fade?.cancel();details.style.height='';details.open=true;
  if(matchMedia('(prefers-reduced-motion: reduce)').matches){details.open=expanded;return}
  const to=expanded?details.getBoundingClientRect().height:summary.getBoundingClientRect().height;
  details.style.height=from+'px';details.classList.add('archive-info-animating');
  const current=details.animate([{height:from+'px'},{height:to+'px'}],{duration:320,easing:'cubic-bezier(.22,1,.36,1)',fill:'forwards'});
  motion=current;
  fade=panel.animate([{opacity:expanded?0:1,transform:expanded?'translateY(-6px)':'translateY(0)'},{opacity:expanded?1:0,transform:expanded?'translateY(0)':'translateY(-6px)'}],{duration:expanded?260:160,easing:'ease-out',fill:'both'});
  current.finished.then(()=>{if(motion!==current)return;details.open=expanded;details.style.height='';details.classList.remove('archive-info-animating');current.cancel();fade?.cancel();motion=null;fade=null}).catch(()=>{});
 });
}
