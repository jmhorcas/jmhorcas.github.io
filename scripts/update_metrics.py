"""Get the rankings and citations of the publications into _data/publication_metrics.json.

Usage (from any directory): python scripts/update_metrics.py

Run it after bib_to_json.py: it reads _data/publications.json. Sources:
- SJR (SCImago) and ICORE/CORE rankings: the data files published by BibTexViz, with its same criteria.
- Citations, and ISSN of the journals not found by name: OpenAlex.
JCR has no open API: it comes from the `jcr` field of the .bib file.

If a source is not available, the values obtained the last time are kept.
OPENALEX_API_KEY (environment variable) is optional, only needed if the free daily limit is reached.
Only needs the Python standard library.
"""
import csv
import io
import json
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
PUBLICATIONS_FILE = ROOT / '_data/publications.json'
METRICS_FILE = ROOT / '_data/publication_metrics.json'
BIBTEXVIZ = 'https://bibtexviz.github.io'
OPENALEX = 'https://api.openalex.org'


@lru_cache(maxsize=None)
def fetch(url):
    request = Request(url, headers={'User-Agent': 'publication-metrics-script'})
    with urlopen(request, timeout=60) as response:
        return response.read().decode('utf-8')


def openalex(**params):
    """Yield all the works that match a filter."""
    if os.environ.get('OPENALEX_API_KEY'):
        params['api_key'] = os.environ['OPENALEX_API_KEY']
    # Without key, OpenAlex only allows numbered pages (up to 10,000 results per query)
    page, pending = 1, True
    while pending:
        answer = json.loads(fetch(f'{OPENALEX}/works?{urlencode({**params, "per_page": 100, "page": page})}'))
        yield from answer['results']
        pending = page * 100 < answer['meta']['count']
        page += 1


def batches(items, size=50):
    return [items[i:i + size] for i in range(0, len(items), size)]


def clean(text):
    return re.sub(r'\s+', ' ', re.sub(r'[{}]', '', text or '')).strip()


def doi_of(text):
    match = re.search(r'10\.\d{4,9}/[^\s"<>]+', text or '')
    return match[0].lower() if match else None


# ---------- SJR ----------
def issns_of(text):
    return [issn.replace('-', '') for issn in re.findall(r'\d{4}-?\d{3}[\dX]', (text or '').upper())]


def title_key(title):
    text = ''.join(c for c in unicodedata.normalize('NFD', title) if not unicodedata.combining(c))
    text = re.sub(r'[{}\\]', '', text).lower().replace('&', ' and ')
    return re.sub(r'^the ', '', re.sub(r'[\W_]+', ' ', text).strip())


def sjr_data(name):
    """The files are scripts with the form: (window.sjrData ??= {})[2025] = <JSON value>;"""
    script = fetch(f'{BIBTEXVIZ}/resources/sjr_rankings/{name}.js')
    return json.loads(script.split(' = ', 1)[1].strip().rstrip(';'))


@lru_cache(maxsize=None)
def sjr_edition(year):
    by_issn, by_title = {}, {}
    for row in csv.DictReader(io.StringIO(sjr_data(f'SJR{year}'))):
        by_issn.update(dict.fromkeys(row['issn'].split(), row))
        key = title_key(row['title'])
        by_title[key] = None if key in by_title else row  # repeated titles are ambiguous
    return by_issn, by_title


def get_sjr(publications):
    journals = [pub for pub in publications if pub['ENTRYTYPE'] == 'article' and pub.get('journal')]
    years = sjr_data('index')
    # Edition of the publication year or, if there is none, the closest previous one
    editions = {pub['ID']: max((y for y in years if y <= int(pub['year'])), default=min(years)) for pub in journals}

    def find(pub, issns):
        by_issn, by_title = sjr_edition(editions[pub['ID']])
        found = next((by_issn[issn] for issn in issns if issn in by_issn), None)
        return found or by_title.get(title_key(pub['journal']))

    rows = {pub['ID']: find(pub, issns_of(pub.get('issn'))) for pub in journals}

    missing = {doi_of(pub.get('doi')): pub for pub in journals if not rows[pub['ID']] and doi_of(pub.get('doi'))}
    for batch in batches(list(missing)):
        for work in openalex(filter=f'doi:{"|".join(batch)}', select='doi,primary_location'):
            source = (work.get('primary_location') or {}).get('source') or {}
            pub = missing.get(doi_of(work['doi']))
            if pub:
                rows[pub['ID']] = find(pub, issns_of(' '.join(source.get('issn') or [])))

    return {
        key: {'quartile': row['quartile'], 'value': row['sjr'], 'categories': row['categories'], 'edition': editions[key]}
        for key, row in rows.items() if row and re.fullmatch(r'Q[1-4]', row['quartile'])
    }


# ---------- ICORE ----------
def acronym_of(name):
    """Same criteria as BibTexViz: the last text in parentheses or, if there is none, the initials."""
    if len(name) <= 50:
        return name
    explicit = re.findall(r'[({]([0-9a-zA-Z\- @\s]+)[})]', name)
    if explicit:
        return explicit[-1]
    return ''.join(word[:1] for word in re.sub(r'[^a-zA-Z\s]', '', name).split(' ')).upper()[-8:]


@lru_cache(maxsize=None)
def icore_edition(year):
    text = fetch(f'{BIBTEXVIZ}/resources/core_rankings/CORE{year}.csv')
    return [row for row in csv.reader(io.StringIO(text)) if len(row) > 4]


def get_icore(publications):
    script = fetch(f'{BIBTEXVIZ}/static/js/icore.js')
    years = sorted(map(int, re.findall(r'\d{4}', re.search(r'editions = \[(.*?)\]', script)[1])), reverse=True)
    result = {}
    for pub in publications:
        name = clean(pub.get('booktitle')).lower()
        if not name or pub.get('scope') == 'national':
            continue
        acronym = acronym_of(clean(pub['booktitle'])).lower()
        for year in (y for y in years if y <= int(pub['year'])):
            row = next((row for row in icore_edition(year)
                        if name in row[1].lower() or row[1].lower() in name or row[2].lower() == acronym), None)
            if row:
                if row[4] in ('A*', 'A', 'B', 'C'):
                    result[pub['ID']] = {'rank': row[4], 'edition': row[3]}
                break
        if pub['ID'] not in result and pub.get('ranking'):
            result[pub['ID']] = {'rank': pub['ranking']}
    return result


# ---------- Citations ----------
def authors_of(work):
    return {a['author']['id'] for a in work['authorships'] if (a.get('author') or {}).get('id')}


def get_citations(publications):
    """Total citations, and citations from works that do not share any author with the cited one."""
    ids = {doi_of(pub.get('doi')): pub['ID'] for pub in publications if doi_of(pub.get('doi'))}
    works = {}
    for batch in batches(list(ids)):
        for work in openalex(filter=f'doi:{"|".join(batch)}', select='id,doi,cited_by_count,authorships'):
            works[work['id']] = {'pub': ids[doi_of(work['doi'])], 'total': work['cited_by_count'],
                                 'authors': authors_of(work), 'self': set()}

    for batch in batches([key for key, work in works.items() if work['total']]):
        cites = '|'.join(key.rsplit('/', 1)[1] for key in batch)
        for citing in openalex(filter=f'cites:{cites}', select='id,authorships,referenced_works'):
            for key in set(citing['referenced_works']) & set(batch):
                if works[key]['authors'] & authors_of(citing):
                    works[key]['self'].add(citing['id'])

    result = {}
    for work in works.values():
        total = max(work['total'], len(work['self']))
        result[work['pub']] = {'total': total, 'external': total - len(work['self'])}
    return result


def main():
    publications = json.loads(PUBLICATIONS_FILE.read_text(encoding='utf-8'))
    previous = json.loads(METRICS_FILE.read_text(encoding='utf-8')) if METRICS_FILE.exists() else {}
    metrics = {pub['ID']: {} for pub in publications}

    for name, get in (('sjr', get_sjr), ('icore', get_icore), ('citations', get_citations)):
        try:
            values = get(publications)
            print(f'{name}: {len(values)} publications')
        except Exception as error:  # any problem in an external source must not lose the data we already have
            values = {key: old[name] for key, old in previous.items() if name in old}
            print(f'WARNING {name} not updated, keeping the previous values: {error!r}')
        for key, value in values.items():
            if key in metrics:
                metrics[key][name] = value

    metrics = {key: value for key, value in sorted(metrics.items()) if value}
    METRICS_FILE.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{METRICS_FILE.relative_to(ROOT)} updated.')


if __name__ == '__main__':
    main()
