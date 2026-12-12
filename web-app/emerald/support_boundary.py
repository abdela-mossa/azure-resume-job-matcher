"""Strict support cutover validation, shared without worker dependencies."""
import re
from datetime import datetime, timezone
from .errors import Invalid


def sync_boundary(value):
    """Return UTC datetime2; preserve the accepted syntax and non-future rule."""
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', value):
        raise Invalid('A UTC support activation boundary is required')
    try:
        cutoff = datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        raise Invalid('A UTC support activation boundary is required') from None
    if cutoff > datetime.now(timezone.utc).replace(tzinfo=None):
        raise Invalid('Support activation boundary cannot be future')
    return cutoff
