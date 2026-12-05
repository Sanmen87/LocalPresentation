"""Authored catalog metadata is independent of mutable library categories."""
import json
from functools import lru_cache

from app.core import ROOT

CATALOG_FILES = ('template_catalog_curated.json', 'template_catalog_expansion.json', 'template_catalog.json')


@lru_cache(maxsize=1)
def catalog_rows():
    folder = ROOT / 'backend/app/migrations/data'
    return [row for filename in CATALOG_FILES for row in json.loads((folder / filename).read_text(encoding='utf-8'))]


@lru_cache(maxsize=1)
def catalog_metadata():
    result = {}
    for filename, collection, base in zip(CATALOG_FILES, ('curated', 'recent', 'classic'), (0, 100, 300)):
        rows = json.loads((ROOT / 'backend/app/migrations/data' / filename).read_text(encoding='utf-8'))
        for index, row in enumerate(rows):
            result[row['builtin_key']] = {'category': row['category'], 'catalog_collection': collection, 'catalog_order': base + index}
    return result


def order_summaries(rows):
    # Input already has newest saved styles first. A stable sort retains that
    # order, while authored positions are explicit and survive category edits.
    return sorted(rows, key=lambda row: row['catalog_order'])
