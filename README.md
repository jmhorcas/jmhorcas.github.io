# jmhorcas.github.io

Personal academic website of José Miguel Horcas. Bilingual (English at `/`, Spanish at `/es/`),
built with [Jekyll](https://jekyllrb.com/) and hosted on GitHub Pages.

## Local development

```bash
bundle install             # first time only
bundle exec jekyll serve   # http://127.0.0.1:4000
```

Check the result before pushing (GitHub Actions runs the same check):

```bash
bundle exec jekyll build && python3 scripts/check_site.py
```

Pushing to `main` publishes the site.

## Common tasks

| I want to... | Do this |
| --- | --- |
| Add an award, project, software, course... | Create a `.md` file in `collections/_<section>/`, copying an existing one as a template |
| Add a publication | Edit `assets/bib/publications.bib`; GitHub Actions regenerates `_data/publications.json` and `_data/publication_metrics.json` |
| Add an image | Save it in `assets/img/<section>/` and run `scripts/optimize_images.sh` (needs ImageMagick) |
| Change a text of the interface | `_data/i18n.yml` |
| Change the menu or the home cards | `_data/navigation.yml` |
| Change the filters of a section | `_data/filters.yml` |
| Change the fields shown when opening an item | `_data/details.yml` |
| Change profile links | `_data/social.yml` |
| Update citations and h-index | `scholar` in `_config.yml` |
| Change colours, fonts or sizes | `_sass/base/_tokens.scss` |
| Change the colour of a category | `_sass/components/_categories.scss` |

### Item fields

All fields are optional except `title` and `date` (`start_date` and `end_date` in projects). Any text may
be a plain value or have one version per language (English is shown if the Spanish one is missing):

```yaml
title:
  en: "Best Paper Award"
  es: "Premio al mejor artículo"
date: 2026-10-01
doi: 10.1007/978-3-032-40763-4_6      # bare DOI or full URL
document: /assets/docs/media/file.pdf # downloadable file
document_label:                       # optional, "Download document" by default
  en: Download poster
  es: Descargar póster
images:
  - "/assets/img/awards/example.png"  # the original; the optimized version is found automatically
```

The complete list of supported fields is in `_includes/timeline/item.html`.

### Community service

The `type` of each item in `collections/_community_service/` decides its subsection (the file prefix is only for order):

| `type` | Subsection | File name | Fields |
| --- | --- | --- | --- |
| (none) | Organization | `org_<event>_<role>.md` | `title` (the role), `date`, `venue`, `address`, `website` |
| `program_committee` | Program Committees | `pc_<event>.md` | `title` (acronym and year), `date`, `venue`, `role` (with the track), `website` |
| `reviewer` | Reviewer (conferences) | `reviewer_conf_<event>.md` | The same as `program_committee` |
| `reviewer` | Reviewer (journals) | `reviewer_journal_<name><year>.md`, one per year | `title`, `role`, `entity` (publisher), `date` (only the year is shown), `website` |

Organization and Program Committees also accept `proceedings`: a URL or, if there are several volumes, a list:

```yaml
proceedings:
  - { label: { en: Volume A, es: Volumen A }, url: "https://doi.org/10.1145/3744915" }
  - { label: { en: Volume B, es: Volumen B }, url: "https://doi.org/10.1145/3748269" }
```

### Add a new section

1. Declare the collection in `_config.yml` and create `collections/_<section>/`.
2. Create `<section>.md` and `es/<section>/index.md` with `layout: collection` and `section: <section>`.
3. Add its name to `_data/i18n.yml` and its entry to `_data/navigation.yml`.
4. Optionally, add its dialog to `_data/details.yml` (with its title, `<section>_details`, in `_data/i18n.yml`);
   without it, titles and images link to the `website` of each item. Also add filters to `_data/filters.yml` and its item type to `_includes/timeline/categories.html`.

### Regenerate the publications by hand

```bash
python3 -m venv env && env/bin/pip install -r scripts/requirements.txt
env/bin/python scripts/bib_to_json.py
env/bin/python scripts/update_metrics.py
```

### Rankings and citations

| Data | Source |
| --- | --- |
| JCR | `jcr` field of `assets/bib/publications.bib`, starting with the quartile: `{Q1 (9/131) Category}` |
| SJR and ICORE | Data files published by [BibTexViz](https://bibtexviz.github.io) (automatic) |
| Citations | [OpenAlex](https://openalex.org), by DOI (automatic) |

`scripts/update_metrics.py` writes them in `_data/publication_metrics.json`, which must not be edited by hand.
GitHub Actions runs it when the `.bib` file changes and every Monday; it can also be run from the *Actions* tab.
If a source fails, the previous values are kept. If OpenAlex reports that the daily limit has been reached, add a
free API key as the repository secret `OPENALEX_API_KEY`.

The total citations and h-index of the home page are those of Google Scholar (`scholar` in `_config.yml`).

## Structure

```text
_config.yml       Site settings and collections
_data/            Navigation, filters, translations and publications (generated)
_layouts/         default (page shell), home, collection (every timeline page)
_includes/        Reusable pieces: header, icons, dates, timeline/, publications/
_sass/            base/ (tokens, typography) and components/ (one file per component)
assets/js/        site.js (theme and menus), timeline.js (filters, galleries, dialogs)
assets/img/       Originals; generated/ holds the optimized versions, do not edit it
collections/      Content of each section
es/               Spanish pages
scripts/          Maintenance scripts (not published)
```

Icons come from [Lucide](https://lucide.dev) (ISC License) and are stored in `assets/img/icons.svg`,
together with the brand logos (`brand-*`) from [Simple Icons](https://simpleicons.org) and Font Awesome Free.
To add a logo, copy its path into a new `<symbol>` there and use its id as `icon` in `_data/social.yml`.
