"""Failure-only upload diagnostics: generated UUID and allowlisted stage, nothing else."""
from contextlib import contextmanager
from contextvars import ContextVar
import json
import logging
import uuid


STAGES=frozenset({'R03','R04',*(f'C{i:02}' for i in range(1,12)),*(f'F{i:02}' for i in range(10)),
                  'F04_JOURNAL_READ','F04_JOURNAL_CREATE','F04_SUBMIT','F04_OPERATION_ID','F04_JOURNAL_PENDING','F04_POLL','F04_TEXT','F04_PROVIDER_DELETE','F04_JOURNAL_CONFIRM','F04_EXPIRY','F03_VALIDATE','F03_QUOTA','F03_PDF_TIMEOUT','F03_PDF_START','F03_PDF_EXIT','F03_PDF_RESULT','P01','P02','P03','P04','P05','R01','R02',
                  'U01','U02','U03','U04','U05','U06','U07','U08','U09','U10',
                  'B01','B02','B03','B04','B05','S01','S02','S03'})
_active=ContextVar('emerald_upload_trace',default=None)


class UploadTrace:
    def __init__(self):
        self.reference=str(uuid.uuid4())
        self.stage='U01'

    def failure(self,stage=None):
        code=self.stage if stage is None else stage
        if code not in STAGES: raise ValueError('Invalid upload diagnostic stage')
        logging.getLogger('emerald.upload').warning('%s',json.dumps({
            'correlation_id':self.reference,'stage':code},separators=(',',':')),
            exc_info=False,stack_info=False)


def upload_stage(stage):
    if stage not in STAGES: raise ValueError('Invalid upload diagnostic stage')
    trace=_active.get()
    if trace is not None: trace.stage=stage


def current_upload_stage():
    trace=_active.get()
    return trace.stage if trace is not None else 'F04'


def upload_failure(stage):
    trace=_active.get()
    if trace is not None: trace.failure(stage)


@contextmanager
def upload_attempt():
    """HTTP and backend calls share one trace; direct backend callers also work.

    No exception object, filename, body, cookie, Azure ID or request header enters
    the diagnostic payload. ContextVar prevents overlapping requests mixing stages.
    """
    current=_active.get()
    if current is not None:
        yield current
        return
    trace=UploadTrace()
    token=_active.set(trace)
    try:
        yield trace
    except Exception:
        trace.failure()
        raise
    finally:
        _active.reset(token)
