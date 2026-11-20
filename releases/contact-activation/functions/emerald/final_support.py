"""Bounded final text-only acceptance; no general business-operation retries."""
import os
import time
import uuid
from .errors import Invalid, Unavailable

TRANSIENT_READ_STATES=frozenset({'08S01','HYT00','HYT01','40001'})


def request_id(value):
    try:
        if not isinstance(value,str) or not value: raise ValueError()
        return str(uuid.UUID(value))
    except (ValueError,AttributeError,TypeError):
        raise Invalid('A final support request reference is required') from None


class ServingReadFailure(Unavailable):
    """Only raised after a read failed and connection cleanup was confirmed."""
    def __init__(self,state):
        super().__init__('Serving read unavailable')
        self.state=state


class ServingReadBudget:
    def __init__(self): self.remaining=1

    def require_worker(self,repo,region):
        if os.environ.get('EMERALD_WORKERS_ENABLED')!='true':
            raise Unavailable('Worker is inactive')
        while True:
            try:
                allowed=repo.serving_for_final(region)
            except ServingReadFailure as exc:
                if self.remaining and exc.state in TRANSIENT_READ_STATES:
                    self.remaining-=1
                    time.sleep(5)
                    continue
                raise Unavailable('Worker is inactive') from None
            if not allowed: raise Unavailable('Worker is inactive')
            return


def activation_utc(value):
    """Strict immutable cutover value, bound as UTC datetime2 (no local timezone)."""
    import re
    from datetime import datetime
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',value):
        raise Invalid('A UTC support activation boundary is required')
    try: return datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ')
    except ValueError: raise Invalid('A UTC support activation boundary is required') from None
