"""Fixed-stage, generated-reference diagnostics; no SDK or business data."""
from contextlib import contextmanager
from contextvars import ContextVar
import logging
import uuid

STAGES=frozenset({'OD00','OD01','OD02','OD03','OD04','OD05','OD06','OD07'})
_active=ContextVar('emerald_outbox_trace',default=None)


class OutboxTrace:
    def __init__(self):
        self.reference=str(uuid.uuid4())
        self.stage='OD00'
        self.reported=False

    def failure(self):
        if not self.reported:
            self.reported=True
            logging.getLogger('emerald.outbox').warning(
                'outbox_failure stage=%s reference=%s',self.stage,self.reference,
                exc_info=False,stack_info=False)


def outbox_stage(value):
    if value not in STAGES:raise ValueError('Invalid outbox diagnostic stage')
    trace=_active.get()
    if trace is not None:trace.stage=value


def outbox_failure():
    trace=_active.get()
    if trace is not None:trace.failure()


@contextmanager
def outbox_attempt():
    current=_active.get()
    if current is not None:
        yield current
        return
    trace=OutboxTrace()
    token=_active.set(trace)
    try:
        yield trace
    except Exception:
        trace.failure()
        raise
    finally:
        _active.reset(token)
