(() => {
    const header = document.querySelector('.site-header');
    const toggle = header?.querySelector('.mobile-menu-toggle');
    const panel = header?.querySelector('#site-header-panel');
    const more = panel?.querySelector('.site-menu');
    const mobileViewport = window.matchMedia('(max-width: 66rem)');

    if (!toggle || !panel) return;

    const setOpen = (open) => {
        panel.classList.toggle('is-open', open);
        toggle.setAttribute('aria-expanded', String(open));
        if (!open && more) more.open = false;
    };

    header.dataset.menuReady = '';
    toggle.addEventListener('click', () => setOpen(!panel.classList.contains('is-open')));
    mobileViewport.addEventListener('change', () => setOpen(false));

    document.addEventListener('click', (event) => {
        if (!header.contains(event.target)) {
            setOpen(false);
        } else if (more?.open && !more.contains(event.target)) {
            more.open = false;
        }
    });

    header.addEventListener('keydown', (event) => {
        if (event.key !== 'Escape') return;
        if (more?.open && more.contains(event.target)) {
            more.open = false;
            more.querySelector('summary').focus();
        } else if (mobileViewport.matches && panel.classList.contains('is-open')) {
            setOpen(false);
            toggle.focus();
        } else {
            return;
        }
        event.preventDefault();
    });
})();
