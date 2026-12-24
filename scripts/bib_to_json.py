"""Convert assets/bib/publications.bib into _data/publications.json.

Usage (from any directory): python scripts/bib_to_json.py
"""
import json
from pathlib import Path

import bibtexparser

ROOT = Path(__file__).resolve().parent.parent
BIB_FILE = ROOT / 'assets/bib/publications.bib'
JSON_FILE = ROOT / '_data/publications.json'


# Mapping dictionary for month names and abbreviations to standard 2-digit numbers
MONTH_MAP = {
    'january': '01', 'jan': '01',
    'february': '02', 'feb': '02',
    'march': '03', 'mar': '03',
    'april': '04', 'apr': '04',
    'may': '05',
    'june': '06', 'jun': '06',
    'july': '07', 'jul': '07',
    'august': '08', 'aug': '08',
    'september': '09', 'sep': '09',
    'october': '10', 'oct': '10',
    'november': '11', 'nov': '11',
    'december': '12', 'dec': '12'
}


def convert_bib_to_json(bib_file, output_file):
    library = bibtexparser.parse_file(str(bib_file))
    if library.failed_blocks:
        raise SystemExit(f'Invalid BibTeX entries: {library.failed_blocks}')
    
    formatted_entries = []
    
    for entry in library.entries:
        # Extract fields as key-value pairs (strings)
        entry_dict = {field.key: field.value for field in entry.fields}
        
        # Add metadata like entry_type and key if needed
        entry_dict['ENTRYTYPE'] = entry.entry_type
        entry_dict['ID'] = entry.key

        year = entry_dict.get('year', '0000')
        raw_month = entry_dict.get('month', '').strip().lower()
        
        # Entries without month sort first within their year ("01" keeps the date valid)
        month_num = MONTH_MAP.get(raw_month, '01')

        # Combine into YYYY-MM-DD format
        entry_dict['date'] = f"{year}-{month_num}-01"

        # The site calls 'handle' to the BibTeX 'url' field
        if 'url' in entry_dict:
            entry_dict['handle'] = entry_dict.pop('url')
            
        formatted_entries.append(entry_dict)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(formatted_entries, f, indent=4, ensure_ascii=False)


if __name__ == '__main__':
    convert_bib_to_json(BIB_FILE, JSON_FILE)
    print(f'{JSON_FILE.relative_to(ROOT)} updated.')
