"""Release boundary for the approved SQL migrations 001 through 013.

This is a source policy, not a configurable gate or a live schema probe.
Support intake/delivery and least-privilege staff retrieval need a separately
approved database/security design before they can be enabled in this release.
"""
from .errors import Unavailable


def require_support_schema():
    raise Unavailable('Support is unavailable with the approved database release')
