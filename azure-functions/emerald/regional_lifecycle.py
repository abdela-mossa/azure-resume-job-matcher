"""Single active worker, bounded original-origin retention. Never processes queues."""
import logging,os,time,uuid
from contextlib import contextmanager
from dataclasses import replace
from .errors import Unavailable
from .regional_custody import ORIGINS,read_endpoints,preserved_uploads
from .repository import SqlRepository
from .origin import ResumeOrigin

class OwnedRepository(SqlRepository):
    def __init__(self,connect,region,*,resume_origin):
        super().__init__(connect,resume_origin=resume_origin);self.active_region=region
    def resume_scope(self,alias=''):
        base=super().resume_scope(alias)
        col=(alias+'.' if alias else '')+'UploadId'
        return '('+base+' AND '+col+' NOT IN ('+','.join("'"+x+"'" for x in preserved_uploads())+'))'
    @contextmanager
    def transaction(self):
        with super().transaction() as c:
            c.execute("SELECT Id FROM dbo.RecoveryControl WITH(HOLDLOCK) WHERE Id=1 AND ServingRegion=? AND ServingEnabled=1 AND DATABASEPROPERTYEX(DB_NAME(),'Updateability')='READ_WRITE'",self.active_region)
            if not c.fetchone():raise Unavailable('Lifecycle ownership changed')
            yield c

def run(backend,*,clock=time.monotonic,factory=None):
    if os.environ.get('EMERALD_REGIONAL_LIFECYCLE_READY')!='true':
        raise Unavailable('Regional lifecycle readiness not established')
    backend.require_worker()
    endpoints=read_endpoints(backend.settings)
    preserved_uploads()  # Before SQL/provider composition or any historical enumeration.
    logging.getLogger('emerald.cleanup').warning('cleanup_historical_custody_pending stage=REGIONAL_EXCEPTION reference=%s',str(uuid.uuid4()))
    if backend.settings.blob_endpoint.rstrip('/')!=ORIGINS.get(backend.settings.region):
        raise Unavailable('Active regional origin differs')
    # Cooperative shared budget before another bounded origin/support batch.
    # Existing SDK and host timeouts still bound an already-started operation.
    end=clock()+180;failed=False
    for region in (backend.settings.region,*[r for r in ORIGINS if r!=backend.settings.region]):
        if clock()>=end:failed=True;break
        settings=replace(backend.settings,blob_endpoint=ORIGINS[region],read_endpoint=endpoints[region])
        try:child=(factory or scoped_backend)(backend,settings,region)
        except Exception:
            failed=True;continue
        try:
            try:child.cleanup_resumes()
            except Exception:failed=True
            if os.environ.get('EMERALD_SUPPORT_CLEANUP_ENABLED')=='true':
                try:
                    backend.require_worker()
                    if os.environ.get('EMERALD_SUPPORT_STORAGE_ERASURE_READY')!='true' or clock()>=end:
                        raise Unavailable('Support lifecycle unavailable')
                    from .support_cleanup import run as support
                    support(child,os.environ.get('EMERALD_SUPPORT_RETENTION_FROM_UTC'),deadline=end)
                except Exception:failed=True
        finally:
            if factory is None:
                for client in (child.blobs.client,child.read.journal,child.read.client):
                    try:client.close()
                    except Exception:failed=True
    if failed:
        logging.getLogger('emerald.cleanup').warning('regional_cleanup_pending reference=%s',str(uuid.uuid4()))
        raise Unavailable('Cleanup requires reconciliation')

def scoped_backend(parent,settings,custody_region):
    from .service import Backend
    from .azure_adapters import BlobAdapter,ReadAdapter
    credential=parent.repo.connect.credential
    repo=OwnedRepository(parent.repo.connect,parent.settings.region,
          resume_origin=ResumeOrigin(settings.blob_endpoint,settings.resume_quarantine))
    repo.custody_region=custody_region
    # No QueueAdapter and no extraction submission: ReadAdapter is used for cleanup only.
    blobs=BlobAdapter(settings,credential)
    try:read=ReadAdapter(settings,credential)
    except Exception:
        blobs.client.close();raise
    return Backend(settings,repo,blobs,None,read,parent.boards,parent.policy,parent.rules)
