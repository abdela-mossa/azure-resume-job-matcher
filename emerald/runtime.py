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
    from .service import Backend
    credential=ManagedIdentityCredential(client_id=settings.client_id or None)
    policy,rules=settings.policy()
    return Backend(settings,SqlRepository(ManagedSql(settings,credential)),BlobAdapter(settings,credential),
                   QueueAdapter(settings,credential),ReadAdapter(settings,credential),BoardsAdapter(settings,credential),policy,rules)
