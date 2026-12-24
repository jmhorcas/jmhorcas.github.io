// Behaviour shared by all pages: theme switch and navigation menus.

// ---------- Theme ----------
document.getElementById('theme-toggle').addEventListener('click', () => {
    const root = document.documentElement;
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    try {
        localStorage.setItem('theme', root.dataset.theme);
    } catch {
        // Storage may be blocked: the theme still changes for this page
    }
});

// ---------- Menus ----------
/**
 * Connect a button with the elements that get the "is-open" class.
 * The menu closes with Escape, when clicking outside `container` or when the focus leaves it.
 */
function createMenu(button, container, targets) {
    const isOpen = () => button.getAttribute('aria-expanded') === 'true';
    const setOpen = (open) => {
        button.setAttribute('aria-expanded', String(open));
        targets.forEach((target) => target.classList.toggle('is-open', open));
    };

    button.addEventListener('click', () => setOpen(!isOpen()));
    document.addEventListener('click', (event) => {
        // The dimmed backdrop is a pseudo-element, so its clicks target the container itself
        const isOutside = event.target === container || !container.contains(event.target);
        if (isOpen() && isOutside) setOpen(false);
    });
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && isOpen()) {
            setOpen(false);
            button.focus();
        }
    });
    container.addEventListener('focusout', (event) => {
        if (event.relatedTarget && !container.contains(event.relatedTarget)) setOpen(false);
    });
}

const header = document.querySelector('.site-header');
createMenu(document.getElementById('menu-toggle'), header, [header, document.getElementById('site-nav')]);

const more = document.querySelector('.nav-more');
createMenu(more.querySelector('button'), more, [more]);

// ---------- Footer year ----------
// Jekyll writes the year of the last build; this keeps it right if the site is not rebuilt in January
document.getElementById('current-year').textContent = new Date().getFullYear();
