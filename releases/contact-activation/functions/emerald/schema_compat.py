"""Fail closed until the caller verifies the additive support capabilities.

No environment flag substitutes for a database capability check. No probe is run
on import and a missing, failed or ambiguous probe never authorizes support.
"""
from .errors import Unavailable


def require_support_schema(check=None):
    try:
        ready = check is not None and check() is True
    except Exception:
        ready = False
    if not ready:
        raise Unavailable('Support database capabilities unavailable') from None
