"""Exact regional resume ownership. No legacy-account fallback or SQL migration."""
import re
from .errors import Denied,Unavailable
from .storage_paths import validate_name

class ResumeOrigin:
    def __init__(self,endpoint,container):
        # Restrict the SQL literal alphabet as well as the runtime URL contract.
        if (not isinstance(endpoint,str) or not re.fullmatch(r'https://[a-z0-9]{3,24}\.blob\.core\.windows\.net/?',endpoint)
            or not isinstance(container,str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,61}[a-z0-9]',container)
            or '--' in container):
            raise Unavailable('Regional resume origin required')
        self.prefix=endpoint.rstrip('/')+'/'+container+'/'

    def require(self,uri,uid=None):
        if not isinstance(uri,str) or not uri.startswith(self.prefix):
            raise Denied('Resume belongs to another storage origin')
        validate_name(uri[len(self.prefix):],'resume')
        if uid is not None and uri[len(self.prefix):].rsplit('.',1)[0]!=str(uid).lower():
            raise Denied('Resume file identity does not match registration')

    def sql(self,alias=''):
        if alias and not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',alias):raise ValueError('Invalid internal alias')
        col=(alias+'.' if alias else '')+'BlobUri'
        # Endpoint/container above cannot contain a quote or SQL metacharacter.
        # Binary collation prevents a case-folded origin from acquiring ownership.
        pre=alias+'.' if alias else ''
        return (f"({pre}Extension COLLATE Latin1_General_100_BIN2 IN ('.pdf','.docx') AND "
                f"{col} COLLATE Latin1_General_100_BIN2=('{self.prefix}'+LOWER(CONVERT(varchar(36),{pre}UploadId))+{pre}Extension) COLLATE Latin1_General_100_BIN2)")

def required(origin):
    if not isinstance(origin,ResumeOrigin):raise Unavailable('Regional resume origin required')
    return origin

def require_queue_binding(settings,environ):
    """Worker trigger and application sender must name the same regional queue."""
    from urllib.parse import urlsplit
    expected='https://'+urlsplit(settings.blob_endpoint).hostname.replace('.blob.','.queue.')
    if (settings.queue_endpoint.rstrip('/')!=expected
        or environ.get('ProcessingQueue__queueServiceUri','').rstrip('/')!=expected
        or environ.get('EMERALD_QUEUE')!=settings.queue):
        raise Unavailable('Regional processing queue binding mismatch')
