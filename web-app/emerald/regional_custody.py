"""Two immutable storage origins; active processing ownership is a separate control."""
from dataclasses import replace
from urllib.parse import urlsplit
import json,os,re
from .errors import Denied,Unavailable

from .deployment_profile import regional_origins, closed_receipt_mapping
ORIGINS=regional_origins()
CLOSED_RECEIPTS=frozenset('extraction/'+x+'.json' for x in closed_receipt_mapping(required=False))

def origin_for_uri(uri):
    if not isinstance(uri,str):raise Denied('Unapproved attachment origin')
    matches=[r for r,e in ORIGINS.items() if uri.startswith(e+'/')]
    if len(matches)!=1:raise Denied('Unapproved attachment origin')
    return matches[0]

def viewer_origin(settings,source,copy):
    """Only origin selection changes; existing case/scan/integrity checks remain."""
    from .storage_paths import classify_uri
    r=origin_for_uri(source['BlobUri'])
    if origin_for_uri(copy['BlobUri'])!=r:raise Denied('Mixed attachment origins')
    scoped=replace(settings,blob_endpoint=ORIGINS[r])
    for file,role in ((source,'quarantine'),(copy,'released')):
        expected=str(source['UploadId']).lower()+source['Extension']
        if classify_uri(scoped,file['BlobUri'])!=('support',role,expected):
            raise Denied('Attachment provenance differs')
    return scoped

def read_endpoints(settings):
    """Frozen once from both observed regional profiles, never inferred from a name."""
    try:
        v=json.loads(os.environ['EMERALD_REGIONAL_READ_ENDPOINTS'])
        if set(v)!=set(ORIGINS):raise ValueError()
        for endpoint in v.values():
            if not isinstance(endpoint,str) or not re.fullmatch(r'https://[a-z0-9-]+\.cognitiveservices\.azure\.com/?',endpoint):raise ValueError()
        if v[settings.region].rstrip('/')!=settings.read_endpoint.rstrip('/'):raise ValueError()
        return v
    except Exception:raise Unavailable('Verified regional extraction endpoints required') from None

def preserved_uploads():
    """Require the retained diagnostic mapping, never guess it or re-read receipts.

    This records the already accepted exception; it is not a new retention hold,
    deadline change or provider-deletion confirmation.
    """
    return tuple(sorted(set(closed_receipt_mapping(required=True).values())))


def skip_closed_receipt(upload_ids):
    protected=set(preserved_uploads())
    if protected.intersection(str(x).lower() for x in upload_ids):
        raise Unavailable('Owner-preserved provider custody remains unresolved')
    if os.environ.get('EMERALD_REGIONAL_LIFECYCLE_READY')!='true':
        raise Unavailable('Regional exception preservation not ready')
    return True
