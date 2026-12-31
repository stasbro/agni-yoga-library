(() => {
    'use strict';

    const form = document.querySelector('.cor-catalog-search');
    if (!form) return;

    const input = form.elements.book_q;
    const clear = form.querySelector('.cor-catalog-search-clear');
    const content = document.querySelector('.cor-catalog-content');
    const chips = document.querySelector('.cor-bc-chips');
    const status = document.querySelector('.cor-catalog-status');
    let pending, timer, moreRequest;
    let lastUrl = location.href;

    async function fetchPage(url, signal) {
        const response = await fetch(url, { signal });
        if (!response.ok) throw new Error('Catalog request failed');
        return new DOMParser().parseFromString(await response.text(), 'text/html');
    }

    async function update(url) {
        if (url.href === lastUrl) return;
        const controller = new AbortController();
        pending = controller;
        content.setAttribute('aria-busy', 'true');
        try {
            const page = await fetchPage(url, controller.signal);
            if (controller.signal.aborted) return;
            const results = page.querySelector('.cor-catalog-content');
            const filters = page.querySelector('.cor-bc-chips');
            if (!results || !filters) throw new Error('Catalog response incomplete');

            content.replaceChildren(...results.childNodes);
            chips.replaceChildren(...filters.childNodes);
            document.dispatchEvent(new Event('cor:catalog-updated'));
            history.replaceState(history.state, '', url.href);
            lastUrl = url.href;
            status.textContent = input.value.trim()
                ? content.querySelector('.cor-catalog-empty, .cor-catalog-result-count')?.textContent || ''
                : '';
        } catch (error) {
            if (!controller.signal.aborted) status.textContent = 'Не удалось обновить результаты. Нажмите Enter, чтобы повторить поиск.';
        } finally {
            if (pending === controller) {
                content.removeAttribute('aria-busy');
                pending = null;
            }
        }
    }

    function schedule(immediate = false) {
        clearTimeout(timer);
        pending?.abort();
        moreRequest?.abort();
        const data = new FormData(form);
        const query = input.value.trim();
        if (query) data.set('book_q', query);
        else data.delete('book_q');
        clear.hidden = !query && !data.has('book_author') && !data.has('book_sort');
        const url = new URL(form.action);
        url.search = new URLSearchParams(data).toString();
        if (immediate) update(url);
        else timer = setTimeout(() => update(url), 180);
    }

    content.addEventListener('click', async event => {
        const link = event.target.closest('.cor-bc-load-more a[rel="next"]');
        if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (pending || moreRequest) return;

        const keyboard = event.detail === 0;
        const grid = content.querySelector('.cor-bc-grid');
        const controls = link.parentElement;
        const message = controls.querySelector('.cor-bc-load-error');
        const controller = new AbortController();
        moreRequest = controller;
        link.setAttribute('aria-disabled', 'true');
        grid.setAttribute('aria-busy', 'true');
        message.hidden = true;
        try {
            const page = await fetchPage(link.href, controller.signal);
            if (controller.signal.aborted || !link.isConnected) return;
            const nextGrid = page.querySelector('.cor-catalog-content .cor-bc-grid');
            if (!nextGrid?.children.length) throw new Error('No next batch');
            const next = page.querySelector('.cor-bc-load-more a[rel="next"]');
            const batch = [...nextGrid.children];

            grid.append(...batch);
            status.textContent = 'Загружено ещё ' + batch.length + '. Всего показано: ' + grid.children.length + '.';
            if ((keyboard || !next) && document.activeElement === link) {
                batch[0].querySelector('a')?.focus({ preventScroll: !keyboard });
            }
            if (next) link.href = next.href;
            else controls.remove();
        } catch (error) {
            if (!controller.signal.aborted) {
                message.textContent = 'Не удалось загрузить книги. Попробуйте ещё раз.';
                message.hidden = false;
            }
        } finally {
            if (moreRequest === controller) moreRequest = null;
            grid.removeAttribute('aria-busy');
            link.removeAttribute('aria-disabled');
        }
    });

    input.addEventListener('input', event => {
        if (!event.isComposing) schedule();
    });
    input.addEventListener('compositionend', () => schedule());
    clear.addEventListener('click', event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        input.value = '';
        form.querySelectorAll('[name="book_author"],[name="book_sort"]').forEach(field => field.remove());
        input.focus();
        schedule(true);
    });
})();
