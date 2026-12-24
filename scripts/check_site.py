"""Check the generated site. Run it after `bundle exec jekyll build`.

Usage: python scripts/check_site.py [site folder, default _site]

Errors (exit code 1): broken internal links and images, duplicated ids, icons
missing from the sprite, pages without translation, untranslated i18n keys and content without English text.
Warnings: images without optimized version and content without Spanish text (the
English one, which is the default, is shown instead).
Only needs the Python standard library.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / '_site'
LINK_ATTRIBUTES = ('href', 'src', 'data-image', 'data-bib')


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids = [], []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == 'id':
                self.ids.append(value)
            elif name in LINK_ATTRIBUTES and value:
                self.links.append(value)


def parse(path):
    parser = PageParser()
    parser.feed(path.read_text(encoding='utf-8'))
    return parser


def resolve(page, link):
    """Return the file an internal link points to (None if the link is external)."""
    url = urlsplit(link)
    if url.scheme or url.netloc:
        return None
    path = unquote(url.path)
    if not path:
        return page
    target = SITE / path.lstrip('/') if path.startswith('/') else page.parent / path
    return target / 'index.html' if target.is_dir() else target


def check_pages():
    pages = {path: parse(path) for path in SITE.rglob('*.html')}
    if not pages:
        yield f'No pages found in {SITE}. Run "bundle exec jekyll build" first'
        return
    icons = set(re.findall(r'<symbol id="([^"]+)"', (SITE / 'assets/img/icons.svg').read_text()))

    for path, page in pages.items():
        name = path.relative_to(SITE)
        for link in sorted(set(page.links)):
            target, fragment = resolve(path, link), unquote(urlsplit(link).fragment)
            if target is None:
                continue
            if not target.is_file():
                yield f'{name}: broken link {link}'
            elif target.name == 'icons.svg':
                if fragment not in icons:
                    yield f'{name}: unknown icon {fragment}'
            elif fragment and target in pages and fragment not in pages[target].ids:
                yield f'{name}: broken anchor {link}'
        for duplicated in sorted({i for i in page.ids if page.ids.count(i) > 1}):
            yield f'{name}: duplicated id {duplicated}'

        translation = Path(*name.parts[1:]) if name.parts[0] == 'es' else Path('es') / name
        if not (SITE / translation).is_file():
            yield f'{name}: missing translation {translation}'


def check_translations():
    text = (ROOT / '_data/i18n.yml').read_text(encoding='utf-8')
    for key, body in re.findall(r'^(\w+):\n((?:[ \t]+.*\n?)+)', text, re.M):
        for lang in ('en', 'es'):
            if not re.search(rf'^\s+{lang}:\s*\S', body, re.M):
                yield f'_data/i18n.yml: "{key}" has no "{lang}" text'


def check_content(missing):
    """Find texts written per language that lack the `missing` one."""
    for path in sorted((ROOT / 'collections').rglob('*.md')):
        text = path.read_text(encoding='utf-8')
        for key, body in re.findall(r'^(\w+):[ \t]*\n((?:[ \t]+.*\n?)+)', text, re.M):
            langs = re.findall(r'^\s+(en|es):[ \t]*\S', body, re.M)
            if langs and missing not in langs:
                yield f'{path.relative_to(ROOT)}: "{key}" has no "{missing}" text'

def check_images():
    images = ROOT / 'assets/img'
    for folder in ('awards', 'media', 'software'):
        for image in sorted((images / folder).iterdir()):
            relative = f'{folder}/{image.name}.webp'
            if not (images / 'generated/thumb' / relative).is_file():
                yield f'{folder}/{image.name}: not optimized, run scripts/optimize_images.sh'


errors = [*check_pages(), *check_translations(), *check_content('en')]
for warning in [*check_images(), *check_content('es')]:
    print('WARNING', warning)
for error in errors:
    print('ERROR', error)
print(f'{len(errors)} errors')
sys.exit(1 if errors else 0)
