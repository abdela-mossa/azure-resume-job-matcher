"""Reviewed Basic workflow, independent of resume matching policy."""
from types import MappingProxyType
from datetime import datetime, timezone
from .errors import Invalid
from .final_support import activation_utc

BASIC_STATE_MAP=MappingProxyType({
    'To Do':'New', 'Doing':'In progress', 'Done':'Closed',
    'Resolved':'In progress',
})


def sync_boundary(value):
    cutoff=activation_utc(value)
    if cutoff>datetime.now(timezone.utc).replace(tzinfo=None):
        raise Invalid('Support activation boundary cannot be future')
    return cutoff


def sql_boundary(value):
    if not isinstance(value,datetime) or value.tzinfo is not None:
        raise Invalid('Explicit UTC datetime2 support boundary required')
    return sync_boundary(value.strftime('%Y-%m-%dT%H:%M:%SZ'))
