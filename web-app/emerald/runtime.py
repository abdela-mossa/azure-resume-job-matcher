"""Lazy composition for Azure only. Importing modules never contacts a live service."""
import os
import logging
from functools import lru_cache
from .config import Settings
from .errors import Unavailable

@lru_cache(maxsize=1)
def get_backend():
    logging.getLogger('azure').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    settings=Settings.load()
    if os.environ.get('EMERALD_BACKEND_ENABLED')!='true': raise Unavailable('Service unavailable')
    from azure.identity import ManagedIdentityCredential
    from .azure_adapters import ManagedSql,BlobAdapter,QueueAdapter,ReadAdapter,BoardsAdapter
    from .repository import SqlRepository
    from .origin import ResumeOrigin
    from .service import Backend
    credential=ManagedIdentityCredential(client_id=settings.client_id or None)
    class Component:
        def __init__(self,kind,factory): self.kind=kind; self.factory=factory; self.instance=None
        def __getattr__(self,name):
            settings.validate(self.kind)
            if self.instance is None: self.instance=self.factory(settings,credential)
            return getattr(self.instance,name)
    policy,rules=settings.policy()
    return Backend(settings,SqlRepository(ManagedSql(settings,credential),resume_origin=ResumeOrigin(settings.blob_endpoint,settings.resume_quarantine)),Component('resume',BlobAdapter),
                   Component('queue',QueueAdapter),Component('resume',ReadAdapter),Component('boards',BoardsAdapter),policy,rules)


@lru_cache(maxsize=1)
def get_staff_backend():
    """Read-only staff viewer: SQL and exact support Blob, never queue/OCR/Boards.

    Reuse web/serving/security gates. Resume Component validation and matching
    policy loading belong to their existing callers, not protected file reads.
    """
    logging.getLogger('azure').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    settings=Settings.load()
    if os.environ.get('EMERALD_BACKEND_ENABLED')!='true':raise Unavailable('Service unavailable')
    settings.validate('staff_attachment')
    from azure.identity import ManagedIdentityCredential
    from .azure_adapters import ManagedSql,BlobAdapter
    from .repository import SqlRepository
    from .service import Backend
    credential=ManagedIdentityCredential(client_id=settings.client_id or None)
    return Backend(settings,SqlRepository(ManagedSql(settings,credential)),BlobAdapter(settings,credential),
                   None,None,None,None,{})
