(() => {
    'use strict';

    const observers = [];
    const initialize = () => {
        observers.splice(0).forEach(observer => observer.disconnect());
        document.querySelectorAll('.cor-bc-carousel').forEach(setup);
    };
    function setup(shelf) {
        const track = shelf.querySelector('.cor-bc-strip');
        const controls = shelf.querySelector('.cor-bc-carousel-controls');
        const [previous, next] = controls.querySelectorAll('button');
        const limit = () => Math.max(0, track.scrollWidth - track.clientWidth);
        const sync = () => {
            const last = limit();
            controls.hidden = last <= 1;
            if (controls.hidden) track.removeAttribute('tabindex');
            else track.tabIndex = 0;
            previous.setAttribute('aria-disabled', track.scrollLeft <= 1 ? 'true' : 'false');
            next.setAttribute('aria-disabled', track.scrollLeft >= last - 1 ? 'true' : 'false');
        };

        const scrollTo = (left) => track.scrollTo({
            left: Math.max(0, Math.min(left, limit())),
            behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
        });

        const turn = (direction, byPage) => {
            const first = track.children[0];
            const second = track.children[1];
            if (!second) return;
            const step = second.getBoundingClientRect().left - first.getBoundingClientRect().left;
            if (step <= 0) return;
            const count = byPage ? Math.max(1, Math.floor(track.clientWidth / step)) : 1;
            // Step to card boundaries, but keep the last card flush at the end.
            const position = track.scrollLeft / step;
            const current = direction > 0 ? Math.floor(position + 0.01) : Math.ceil(position - 0.01);
            scrollTo((current + direction * count) * step);
        };

        for (const button of [previous, next]) {
            button.addEventListener('click', () => {
                if (button.getAttribute('aria-disabled') === 'false') turn(Number(button.dataset.direction), true);
            });
        }
        track.addEventListener('keydown', (event) => {
            if (event.target !== track || event.altKey || event.ctrlKey || event.metaKey) return;
            switch (event.key) {
                case 'ArrowLeft': turn(-1, false); break;
                case 'ArrowRight': turn(1, false); break;
                case 'Home': scrollTo(0); break;
                case 'End': scrollTo(limit()); break;
                default: return;
            }
            event.preventDefault();
        });
        track.addEventListener('scroll', sync, { passive: true });
        const observer = new ResizeObserver(sync);
        observer.observe(track);
        observers.push(observer);
        sync();
    }
    initialize();
    document.addEventListener('cor:catalog-updated', initialize);
})();
