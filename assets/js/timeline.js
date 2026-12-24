// Behaviour of the timeline pages: filters, galleries, dialogs and copy buttons.

const entries = [...document.querySelectorAll('.entry')];
const categoriesOf = (entry) => entry.dataset.category.split(' ');

// ---------- Numbers ----------
const numberFormat = new Intl.NumberFormat(document.documentElement.lang, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
    useGrouping: 'always',
});
document.querySelectorAll('[data-number]').forEach((element) => {
    element.textContent = numberFormat.format(element.dataset.number);
});

// ---------- Filters (defined in _data/filters.yml) ----------
const filterGroups = [...document.querySelectorAll('.filter-group')];
const countMatches = (category) =>
    category === 'all' ? entries.length : entries.filter((entry) => categoriesOf(entry).includes(category)).length;

function applyFilters() {
    let selected = 'all';
    // Groups go from general to specific: each one is visible only while its parent is selected
    filterGroups.forEach((group) => {
        const { parent } = group.dataset;
        group.hidden = Boolean(parent) && parent !== selected;
        if (group.hidden) {
            group.querySelector('input').checked = true; // back to "All"
        } else {
            selected = group.querySelector('input:checked').value;
        }
    });

    entries.forEach((entry) => {
        entry.hidden = selected !== 'all' && !categoriesOf(entry).includes(selected);
    });
    document.querySelectorAll('.timeline__year').forEach((year) => {
        year.hidden = !year.querySelector('.entry:not([hidden])');
    });
}

if (filterGroups.length > 0) {
    document.querySelectorAll('.filter').forEach((filter) => {
        const count = countMatches(filter.querySelector('input').value);
        filter.querySelector('.filter__count').textContent = count;
        filter.hidden = count === 0;
    });
    document.getElementById('filters').addEventListener('change', applyFilters);
    applyFilters(); // the browser may restore a previous selection
}

// ---------- Toast ----------
const toast = document.getElementById('toast');
let toastTimer;

function showToast(message) {
    toast.textContent = message;
    toast.classList.add('is-visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('is-visible'), 1800);
}

// ---------- Copy reference / BibTeX ----------
let bibliography;

async function getBibtex(key) {
    if (!bibliography) {
        const response = await fetch(toast.dataset.bib);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        bibliography = await response.text();
    }
    const start = bibliography.search(new RegExp(`@\\w+\\s*\\{\\s*${key.replace(/\W/g, '\\$&')}\\s*,`));
    if (start === -1) throw new Error(`BibTeX entry not found: ${key}`);
    const end = bibliography.indexOf('\n}', start);
    return bibliography.slice(start, end + 2);
}

async function copy(button) {
    const type = button.dataset.copy;
    try {
        const text = type === 'bibtex'
            ? await getBibtex(button.dataset.key)
            : button.closest('dialog').querySelector('[data-reference]').textContent.trim();
        await navigator.clipboard.writeText(text);
        showToast(toast.dataset[type]);
    } catch (error) {
        console.error(error);
        showToast(toast.dataset.error);
    }
}

// ---------- Clicks ----------
const imageDialog = document.getElementById('image-dialog');

document.addEventListener('click', (event) => {
    // Click on the backdrop
    if (event.target.matches('dialog')) {
        event.target.close();
        return;
    }

    const button = event.target.closest('button');
    if (!button) return;

    if ('openDialog' in button.dataset) {
        document.getElementById(button.dataset.openDialog).showModal();
    } else if ('closeDialog' in button.dataset) {
        button.closest('dialog').close();
    } else if ('image' in button.dataset) {
        const image = imageDialog.querySelector('img');
        image.src = button.dataset.image;
        image.alt = button.querySelector('img').alt;
        imageDialog.showModal();
    } else if ('slide' in button.dataset) {
        const track = button.closest('.gallery').querySelector('.gallery__track');
        const slides = track.children.length;
        const current = Math.round(track.scrollLeft / track.clientWidth);
        const next = (current + Number(button.dataset.slide) + slides) % slides;
        track.scrollTo({ left: next * track.clientWidth });
    } else if ('copy' in button.dataset) {
        copy(button);
    }
});
