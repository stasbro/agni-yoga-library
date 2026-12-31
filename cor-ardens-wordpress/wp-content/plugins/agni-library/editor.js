(() => {
  let added = 0;
  document.getElementById('ayl-add-block')?.addEventListener('click', () => {
    const area = document.createElement('textarea');
    area.id = `aylnew${++added}`;
    area.name = 'ayl_new[]';
    area.rows = 5;
    area.setAttribute('aria-label', `Новый абзац ${added}`);
    const block = document.createElement('div');
    block.className = 'ayl-editor-block';
    const heading = document.createElement('h3');
    heading.textContent = `Новый абзац ${added}`;
    block.append(heading, area);
    document.getElementById('ayl-new-blocks').append(block);
    if (window.wp?.editor) wp.editor.initialize(area.id, {tinymce: {wpautop:false, toolbar1:'bold italic underline undo redo', toolbar2:''}, quicktags:true, mediaButtons:false});
    area.focus();
  });
  const list = document.getElementById('ayl-ref-list');
  function appendRef(page, block) {
    const item = document.createElement('li');
    item.className = 'ayl-ref-item';
    const key = crypto.randomUUID().replaceAll('-', '');
    for (const [name, value] of Object.entries({page_id:page.page_id, block_id:block.id})) {
      const field = document.createElement('input');
      field.type = 'hidden'; field.name = `ayl_refs[${key}][${name}]`; field.value = value;
      item.append(field);
    }
    const text = document.createElement('p');
    text.textContent = `${page.title} · ${block.text}`;
    item.append(text);
    for (const [action, label] of [['up','Выше'],['down','Ниже'],['remove','Убрать']]) {
      const button = document.createElement('button'); button.type='button'; button.className='button';
      button.dataset[`ref${action[0].toUpperCase()}${action.slice(1)}`]=''; button.textContent=label;
      item.append(button, document.createTextNode(' '));
    }
    list.append(item);
  }
  document.getElementById('ayl-source-book')?.addEventListener('change',async event=>{
    const select=document.getElementById('ayl-source-page');select.replaceChildren();document.getElementById('ayl-source-blocks').replaceChildren();
    const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Выберите страницу';select.append(placeholder);
    if(!event.target.value)return;
    try{const response=await fetch(`${aylEditor.root}source-pages/${event.target.value}`,{headers:{'X-WP-Nonce':aylEditor.nonce}});if(!response.ok)throw Error();const pages=await response.json();for(const page of pages){const option=document.createElement('option');option.value=page.id;option.textContent=page.title;select.append(option);}}
    catch{placeholder.textContent='Не удалось загрузить страницы';}
  });
  let request;
  document.getElementById('ayl-source-page')?.addEventListener('change', async (event) => {
    request?.abort(); request = new AbortController();
    const output = document.getElementById('ayl-source-blocks'); output.replaceChildren();
    if (!event.target.value) return;
    output.textContent = 'Загрузка абзацев…';
    try {
      const response = await fetch(`${aylEditor.root}blocks/${event.target.value}`, {headers:{'X-WP-Nonce':aylEditor.nonce}, signal:request.signal});
      if (!response.ok) throw Error('Не удалось загрузить страницу. Обновите редактор и повторите.');
      const page = await response.json(); output.replaceChildren();
      for (const block of page.blocks) {
        const row = document.createElement('div'); row.className='ayl-source-block';
        const text = document.createElement('p'); text.textContent=block.text;
        const add = document.createElement('button'); add.type='button'; add.className='button'; add.textContent='Добавить в подборку';
        add.addEventListener('click',()=>appendRef(page,block)); row.append(text,add); output.append(row);
      }
    } catch (error) { if (error.name !== 'AbortError') output.textContent=error.message; }
  });
  list?.addEventListener('click', (event) => {
    const button=event.target.closest('button'); if (!button) return;
    const item=button.closest('.ayl-ref-item');
    if (button.hasAttribute('data-ref-remove')) item.remove();
    if (button.hasAttribute('data-ref-up') && item.previousElementSibling) list.insertBefore(item,item.previousElementSibling);
    if (button.hasAttribute('data-ref-down') && item.nextElementSibling) list.insertBefore(item.nextElementSibling,item);
  });
})();
