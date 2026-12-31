function wireHomeSections(root){
 for(const range of root.querySelectorAll('.home-year-range')){
  if(range.dataset.motionWired)continue;range.dataset.motionWired='true';
  let animation=null,expanded=range.open;
  range.querySelector('summary').addEventListener('click',event=>{
   event.preventDefault();
   const from=range.getBoundingClientRect().height;
   expanded=!expanded;
   animation?.cancel();
   if(reducedMotion()){range.open=expanded;return}
   range.open=true;
   const to=expanded?range.getBoundingClientRect().height:range.querySelector('summary').getBoundingClientRect().height;
   animation=range.animate(
    [{height:from+'px',overflow:'hidden'},{height:to+'px',overflow:'hidden'}],
    {duration:280,easing:'cubic-bezier(.22,1,.36,1)'}
   );
   animation.onfinish=()=>{range.open=expanded;animation=null};
  });
 }
 }
const librarySectionFragments=new Map();
async function renderLibrarySectionPage(key,token){
 if(key==='shelf'){navigateLibrary('#');return}
 const titles={'grani':'Грани Агни Йоги','agni-yoga':'Агни Йога','shelf':'Полка Агни Йоги','mahatma':'Письма Махатм'};
 if(!titles[key]){renderError(404);return}
 app.className='home figma-pages section-page section-'+key;document.title=titles[key]+' — Библиотека Агни Йоги';
 if(!app.querySelector('[data-library-section="'+key+'"]')){
  app.innerHTML=loader();
  if(!librarySectionFragments.has(key))librarySectionFragments.set(key,fetch('sections/'+key+'.html?v=20261213-5').then(r=>{if(!r.ok)throw Error('section');return r.text()}).catch(error=>{librarySectionFragments.delete(key);throw error}));
  try{const markup=await librarySectionFragments.get(key);if(token!==request)return;app.innerHTML=markup}catch{if(token===request)app.innerHTML='<h1>'+esc(titles[key])+'</h1><p>Не удалось загрузить раздел. Обновите страницу.</p>';return}
 }
 if(token===request)wireHomeSections(app);
}

/* Reuse the generated home fragment instead of maintaining a second catalog. */
let homeMarkupPromise;
async function renderHomePage(token){
 document.title='Библиотека Агни Йоги — книги Учения, Грани и Письма Махатм';app.className='home figma-pages';
 if(!app.querySelector('[data-home-intro]')){
  app.innerHTML=loader();
  if(!homeMarkupPromise)homeMarkupPromise=fetch('home-content.html?v=20261213-5').then(response=>{if(!response.ok)throw Error('home');return response.text()}).catch(error=>{homeMarkupPromise=null;throw error});
  try{const markup=await homeMarkupPromise;if(token!==request)return;app.innerHTML=markup}
  catch{if(token===request)app.innerHTML='<h1>Библиотека Агни Йоги</h1><p>Не удалось загрузить каталог. Обновите страницу и попробуйте ещё раз.</p>';return}
 }
 if(token!==request)return;
 wireHomeSections(app);
 const searchRoot=app.querySelector('.home-search');
 if(searchRoot.dataset.wired)return;
 const initialForm=searchRoot.querySelector('form');if(initialForm)initialForm.replaceWith(...initialForm.childNodes);
 wireGlobalSearch(searchRoot);searchRoot.dataset.wired='true';
 const input=searchRoot.querySelector('input');
 input.placeholder='поиск по всей библиотеке';
 input.setAttribute('aria-label','Поиск по всей библиотеке');
}

const journalFragments=new Map();
async function renderJournalPage(slug,token){
 const journalTitles={'blavatskaya-o-vstreche-s-uchitelem':'Блаватская о встрече с Учителем','blavatskaya-ob-uchenichestve':'Блаватская об ученичестве','zhivoy-usopshiy-o-voyne-i-lyubvi':'«Живой Усопший» о войне и любви'};
 const article=Object.hasOwn(journalTitles,slug||'');
 if(slug&&!article){renderError(404);return}
 app.className='figma-pages '+(article?'journal-article-page':'journal-page');
 document.title=(article?journalTitles[slug]:'Журнал')+' — Библиотека Агни Йоги';
 const key=article?slug:'index',marker=article?'[data-journal-article]':'.journal-heading';
 if(app.querySelector(marker))return;
 app.innerHTML=loader();
 if(!journalFragments.has(key))journalFragments.set(key,fetch('journal-content/'+key+'.html?v=20261213-5').then(r=>{if(!r.ok)throw Error('journal');return r.text()}).catch(e=>{journalFragments.delete(key);throw e}));
 try{const markup=await journalFragments.get(key);if(token===request)app.innerHTML=markup}catch{if(token===request)app.innerHTML='<h1>Журнал</h1><p>Не удалось загрузить страницу. Попробуйте обновить её.</p>'}
}

function wireNewsletterForm(form){
 if(form.dataset.wired)return;form.dataset.wired='true';
 form.addEventListener('submit',async event=>{
  event.preventDefault();
  const button=form.querySelector('button');
  const message=form.querySelector('.newsletter-status');
  if(button.disabled)return;
  button.disabled=true;
  message.textContent='Сохраняем адрес…';
  try{
   const response=await fetch(form.action,{method:'POST',body:new URLSearchParams(new FormData(form))});
   const result=await response.json();
   if(!response.ok){
    message.textContent=result.error||'Не удалось сохранить адрес. Попробуйте ещё раз.';
    return;
   }
   const badge=document.createElement('span');badge.className='newsletter-success-icon';badge.textContent='💌';badge.setAttribute('aria-hidden','true');message.replaceChildren(badge,document.createTextNode('Спасибо за подписку! Вы будете получать новости библиотеки.'));
   for(const control of form.querySelectorAll('input,button'))control.remove();
  }catch{
   message.textContent='Не удалось сохранить адрес. Попробуйте ещё раз.';
  }finally{
   button.disabled=false;
  }
 });
}

let newsletterDialog,newsletterReturnFocus;
function openNewsletter(button){
 if(!newsletterDialog){
  newsletterDialog=document.createElement('dialog');newsletterDialog.className='newsletter-dialog';newsletterDialog.setAttribute('aria-labelledby','newsletter-title');
  newsletterDialog.innerHTML='<div class="newsletter-dialog-heading"><h2 id="newsletter-title">Рассылка</h2><button type="button" class="site-header-button" data-newsletter-close aria-label="Закрыть рассылку">'+icon('close')+'</button></div><p>Рассказываем о новых поступлениях и важных событиях библиотеки</p><form class="home-newsletter-form" action="api/newsletter.php" method="post"><input type="email" name="email" autocomplete="email" maxlength="254" aria-label="Ваш электронный адрес" placeholder="Ваш электронный адрес" required><button class="information-button" type="submit">Подписаться</button><p class="newsletter-status" role="status" aria-live="polite"></p></form>';
  document.body.append(newsletterDialog);wireNewsletterForm(newsletterDialog.querySelector('form'));
  newsletterDialog.querySelector('[data-newsletter-close]').onclick=()=>newsletterDialog.close();
  newsletterDialog.addEventListener('click',e=>{if(e.target!==newsletterDialog)return;const box=newsletterDialog.getBoundingClientRect();if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)newsletterDialog.close()});
  newsletterDialog.addEventListener('close',()=>{document.body.classList.remove('newsletter-open');newsletterReturnFocus?.focus({preventScroll:true})});
 }
 if(newsletterDialog.open)return;
 newsletterReturnFocus=button;newsletterDialog.showModal();document.body.classList.add('newsletter-open');
 if(!reducedMotion())newsletterDialog.animate([{opacity:0,transform:'translateY(-8px)'},{opacity:1,transform:'translateY(0)'}],{duration:220,easing:'ease-out'});
 newsletterDialog.querySelector('input')?.focus({preventScroll:true});
}
document.addEventListener('click',event=>{const button=event.target.closest('[data-newsletter-open]');if(button)openNewsletter(button)});
