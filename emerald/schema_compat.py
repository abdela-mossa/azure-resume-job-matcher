"""Fail closed unless the caller verifies approved support capabilities.

No environment switch alone proves database readiness. Existing no-argument
delivery/retrieval callers remain unavailable; this Web gate enables intake only.
"""
from .errors import Unavailable


def require_support_schema(check=None):
    try:
        ready = check is not None and check() is True
    except Exception:
        ready = False
    if not ready:
        raise Unavailable('Support database capabilities unavailable')
