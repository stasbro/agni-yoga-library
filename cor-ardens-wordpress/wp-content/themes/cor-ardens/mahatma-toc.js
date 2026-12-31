(() => {
 const toc = document.querySelector('.cor-mahatma-toc');
 const headings = [...document.querySelectorAll('#mahatma-materials > h2[id], #mahatma-materials > h3[id], #mahatma-materials > .mahatma-excerpt > h3[id]')];
 if (!toc || !headings.length) return;
 const trigger = toc.querySelector('button');
 const title = toc.querySelector('.cor-mahatma-toc-title');
 const number = toc.querySelector('.cor-mahatma-toc-number');
 const panel = toc.querySelector('.cor-mahatma-toc-panel');
 const list = panel.querySelector('ol');
 const links = headings.map((heading, i) => {
  const item = document.createElement('li');
  const link = document.createElement('a');
  const index = document.createElement('span');
  const label = document.createElement('span');
  index.className = 'cor-mahatma-toc-number';
  index.setAttribute('aria-hidden', 'true');
  index.textContent = String(i + 1).padStart(2, '0');
  label.textContent = heading.textContent.trim();
  link.href = '#' + heading.id;
  if (heading.tagName === 'H3') link.dataset.subsection = '';
  link.append(index, label);
  item.append(link);
  list.append(item);
  return link;
 });
 const setOpen = (open) => {
  trigger.setAttribute('aria-expanded', String(open));
  panel.inert = !open;
 };
 const isOpen = () => trigger.getAttribute('aria-expanded') === 'true';
 trigger.addEventListener('click', () => setOpen(!isOpen()));
 document.addEventListener('click', (event) => {
  if (isOpen() && !toc.contains(event.target)) setOpen(false);
 });
 document.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape' || !isOpen()) return;
  setOpen(false);
  if (toc.contains(document.activeElement)) trigger.focus();
 });
 list.addEventListener('click', (event) => {
  const link = event.target.closest('a');
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const heading = headings[links.indexOf(link)];
  heading.focus({ preventScroll:true });
  setOpen(false);
 });
 toc.hidden = false;
 let active = -2;
 let frame = 0;
 function update() {
  frame = 0;
  const edge = toc.getBoundingClientRect().bottom + 18;
  let next = -1;
  for (let i = 0; i < headings.length; i++) {
   if (headings[i].getBoundingClientRect().top > edge) break;
   next = i;
  }
  if (next === active) return;
  links[active]?.removeAttribute('aria-current');
  links[next]?.setAttribute('aria-current', 'location');
  number.hidden = next < 0;
  number.textContent = next < 0 ? '' : links[next].firstElementChild.textContent;
  title.textContent = next < 0 ? 'Оглавление' : links[next].lastElementChild.textContent;
  active = next;
 }
 const queue = () => { if (!frame) frame = requestAnimationFrame(update); };
 const header = document.querySelector('.site-header');
 if (header) {
  const logo = header.querySelector('.brand');
  const menu = header.querySelector('#menu');
  const measure = () => {
   document.documentElement.style.setProperty('--cor-toc-header', header.getBoundingClientRect().height + 'px');
   const bar = toc.getBoundingClientRect();
   if (logo) toc.style.setProperty('--cor-toc-logo-left', (logo.getBoundingClientRect().left - bar.left) + 'px');
   if (menu) {
    const button = menu.getBoundingClientRect();
    const arrowWidth = trigger.querySelector('svg').getBoundingClientRect().width;
    toc.style.setProperty('--cor-toc-menu-right', (bar.right - button.left - (button.width + arrowWidth) / 2) + 'px');
   }
   queue();
  };
  const observer = new ResizeObserver(measure);
  observer.observe(header);
  if (logo) observer.observe(logo);
  if (menu) observer.observe(menu);
  window.addEventListener('resize', measure);
  measure();
 }
 window.addEventListener('scroll', queue, { passive:true });
 queue();
})();
