(() => {
  'use strict';
  const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  const id = 'cor-symphony-popover';
  let active = null, frame = 0, observer = null;
  const element = (tag, cls) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    return el;
  };
  function close(restoreFocus = false) {
    if (!active) return;
    if (frame) { cancelAnimationFrame(frame); frame = 0; }
    observer?.disconnect(); observer = null;
    const { trigger, panel, onClose } = active;
    active = null;
    trigger.setAttribute('aria-expanded', 'false');
    trigger.removeAttribute('aria-controls');
    panel.inert = true;
    panel.setAttribute('aria-hidden', 'true');
    panel.removeAttribute('id');
    panel.classList.remove('is-visible');
    if (restoreFocus && trigger.isConnected) trigger.focus({ preventScroll: true });
    onClose?.();
    if (reduced()) panel.remove();
    else setTimeout(() => panel.remove(), 180);
  }
  function position() {
    frame = 0;
    if (!active) return;
    const { trigger, panel } = active;
    if (!trigger.isConnected) return close();
    const anchor = trigger.getBoundingClientRect();
    const viewport = window.visualViewport;
    const leftEdge = viewport?.offsetLeft || 0, topEdge = viewport?.offsetTop || 0;
    const vw = viewport?.width || document.documentElement.clientWidth;
    const vh = viewport?.height || window.innerHeight;
    const margin = 12, gap = 8;
    const right = leftEdge + vw, bottom = topEdge + vh;
    if (anchor.bottom <= topEdge || anchor.top >= bottom || anchor.right <= leftEdge || anchor.left >= right) return close();
    panel.style.maxWidth = Math.max(0, vw - 2 * margin) + 'px';
    panel.style.maxHeight = Math.min(420, Math.max(0, vh - 2 * margin)) + 'px';
    const w = panel.offsetWidth, h = panel.offsetHeight;
    const below = bottom - anchor.bottom, above = anchor.top - topEdge;
    const preferred = below >= h + gap + margin || below >= above ? anchor.bottom + gap : anchor.top - h - gap;
    panel.style.left = Math.max(leftEdge + margin, Math.min(anchor.left, right - w - margin)) + 'px';
    panel.style.top = Math.max(topEdge + margin, Math.min(preferred, bottom - h - margin)) + 'px';
  }
  function refresh(event) {
    if (event?.target instanceof Node && active?.panel.contains(event.target)) return;
    if (active && !frame) frame = requestAnimationFrame(position);
  }
  function open(trigger, options) {
    if (active?.trigger === trigger) { close(true); return null; }
    close();
    const panel = element('section', 'cor-symphony-popover cor-symphony-refined' + (options.className ? ' ' + options.className : ''));
    panel.id = id;
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', options.label || 'Примечание');
    const header = element('div', 'cor-symphony-popover-header');
    const button = element('button', 'cor-symphony-close');
    button.type = 'button';
    button.setAttribute('aria-label', 'Закрыть примечание');
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 16 16');
    svg.setAttribute('aria-hidden', 'true');
    const path = document.createElementNS(svg.namespaceURI, 'path');
    path.setAttribute('d', 'M3 3l10 10M3 13L13 3');
    svg.append(path);
    button.append(svg);
    button.addEventListener('click', () => close(true));
    header.append(button);
    const body = element('div', 'cor-symphony-popover-body');
    body.tabIndex = 0;
    body.setAttribute('role', 'region');
    body.setAttribute('aria-label', 'Текст справки');
    const footer = element('div', 'cor-reference-article');
    options.render(body, footer);
    panel.append(header, body);
    if (footer.hasChildNodes()) { panel.classList.add('cor-note-has-footer'); panel.append(footer); }
    trigger.setAttribute('aria-expanded', 'true');
    trigger.setAttribute('aria-controls', id);
    active = { trigger, panel, onClose: options.onClose };
    document.body.append(panel);
    position();
    if (!active) return null;
    panel.getBoundingClientRect();
    panel.classList.add('is-visible');
    button.focus({ preventScroll: true });
    if (typeof ResizeObserver !== 'undefined') {
      observer = new ResizeObserver(() => refresh());
      observer.observe(panel);
    }
    return panel;
  }
  // One anchored, non-modal card for glossary and edition notes.
  window.corNotePopover = { open, close, refresh, isOpen: panel => !!active && active.panel === panel };
  document.addEventListener('pointerdown', event => {
    if (active && !active.panel.contains(event.target) && !active.trigger.contains(event.target)) close();
  });
  document.addEventListener('focusin', event => {
    if (active && !active.panel.contains(event.target) && !active.trigger.contains(event.target)) close();
  });
  document.addEventListener('keydown', event => {
    if (active && event.key === 'Escape') { event.preventDefault(); close(true); }
  });
  addEventListener('scroll', refresh, { capture: true, passive: true });
  addEventListener('resize', refresh, { passive: true });
  window.visualViewport?.addEventListener('resize', refresh, { passive: true });
  window.visualViewport?.addEventListener('scroll', refresh, { passive: true });
  document.addEventListener('click', event => {
    const trigger = event.target.closest?.('[data-note]');
    if (!trigger) return;
    const original = document.getElementById(trigger.dataset.note);
    if (!original?.matches('.ayl-note-dialog')) return;
    const label = original.getAttribute('aria-label') || 'Примечание';
    open(trigger, {
      label, className: 'cor-footnote-popover',
      render(body) {
        const heading = element('div', 'cor-note-caption');
        heading.textContent = label;
        body.append(heading);
        // Copy the sanitized edition markup, not the old modal controls.
        for (const node of original.childNodes) {
          if (node.nodeType === 1 && node.matches('.ayl-note-toolbar')) continue;
          const copy = node.cloneNode(true);
          if (copy.nodeType === 1) {
            // The source markup stays in the closed dialog; don't duplicate its IDs.
            const withId = [copy, ...copy.querySelectorAll('[id]')].filter(el => el.id);
            for (const el of withId) {
              const old = el.id; el.id = id + '-' + old;
              for (const a of copy.querySelectorAll('a[href^="#"]')) {
                if (a.getAttribute('href') === '#' + old) a.setAttribute('href', '#' + el.id);
              }
            }
          }
          body.append(copy);
        }
      }
    });
  });
})();
