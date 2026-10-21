"""Exact-file identifiers shared by authenticated scan ingestion and SQL writes."""
import re
from .errors import Invalid


def canonical_etag(value):
    if not isinstance(value, str):
        raise Invalid('Invalid file version')
    value = value.strip()
    if value.startswith('W/'):
        raise Invalid('A strong file version is required')
    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
    if not re.fullmatch(r'[A-Za-z0-9._:-]{1,190}', value):
        raise Invalid('Invalid file version')
    return '"' + value + '"'
