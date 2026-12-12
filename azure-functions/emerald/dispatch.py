"""Compose only the two existing bounded business scopes; never general outbox work."""
from .errors import Unavailable
from .final_support import activation_utc
from .outbox_diagnostics import outbox_failure


def resume_and_active_text(backend,boundary):
    activation_utc(boundary)
    failed=False
    # Contact first preserves the working service even when resume delivery fails.
    # Each pump retains its own existing ten-claim limit, leases and eligibility.
    for scope in ({'accept_from_utc':boundary},{'resume_only':True}):
        try:
            backend.pump(**scope)
        except Exception:
            outbox_failure()  # Capture the fixed failing stage before the next scope.
            failed=True
    if failed:
        raise Unavailable('Scoped outbox operations require reconciliation') from None


def resume_and_active_support(backend,boundary):
    """Explicit attachment-capable scope; closed gate falls back to live text delivery."""
    import os
    activation_utc(boundary)
    if os.environ.get('EMERALD_CONTACT_ATTACHMENTS_ENABLED')!='true' or backend.settings.release_access_ready!='true':
        return resume_and_active_text(backend,boundary)
    failed=False
    for scope in ({'accept_from_utc':boundary,'support_attachments':True},{'resume_only':True}):
        try: backend.pump(**scope)
        except Exception:
            outbox_failure(); failed=True
    if failed: raise Unavailable('Scoped outbox operations require reconciliation') from None
