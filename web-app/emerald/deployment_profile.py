"""Deployment-specific allowlists. Explicit configuration, never inferred from a file."""
import json,os,re,uuid
from urllib.parse import urlsplit
from .errors import Unavailable
REGIONS=frozenset({'westcentralus','westus2'})
def regional_origins():
    raw=os.environ.get('EMERALD_REGIONAL_BLOB_ENDPOINTS')
    if raw is None:return {}  # Backend stays closed until explicitly configured.
    try:
        value=json.loads(raw)
        if not isinstance(value,dict) or set(value)!=REGIONS:raise ValueError()
        for url in value.values():
            if not isinstance(url,str) or not re.fullmatch(r'https://[a-z0-9]{3,24}\.blob\.core\.windows\.net',url):raise ValueError()
        if len(set(value.values()))!=2:raise ValueError()
        return value
    except Exception:raise Unavailable('Explicit distinct regional storage origins required') from None

def closed_receipt_mapping(*,required):
    raw=os.environ.get('EMERALD_CLOSED_RECEIPT_UPLOADS')
    if raw is None:
        if required:raise Unavailable('Explicit preserved-custody mapping required')
        return {}
    try:
        value=json.loads(raw)
        if not isinstance(value,dict) or len(value)>100:raise ValueError()
        result={str(uuid.UUID(k)):str(uuid.UUID(v)) for k,v in value.items()}
        if len(set(result.values()))!=len(result):raise ValueError()
        return result
    except Exception:raise Unavailable('Valid preserved-custody mapping required') from None

def public_origin(value):
    try:
        u=urlsplit(value)
        if u.scheme!='https' or not u.hostname or '.' not in u.hostname or u.username or u.password or u.port or u.path not in ('','/') or u.query or u.fragment:raise ValueError()
        return 'https://'+u.hostname
    except Exception:raise Unavailable('Explicit HTTPS public origin required') from None
