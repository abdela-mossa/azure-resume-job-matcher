"""Exact-file identifiers shared by authenticated scan ingestion and SQL writes."""
import re
import hashlib
from .errors import Invalid


def canonical_etag(value):
    if not isinstance(value, str):
        raise Invalid('Invalid file version')
    value = value.strip()
    if value.startswith('W/'):
        raise Invalid('A strong file version is required')
    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
    if not re.fullmatch(r'[A-Za-z0-9._:-]{1,190}', value):
        raise Invalid('Invalid file version')
    return '"' + value + '"'


# Existing application signing secret, separate purpose/salt; not a new credential.
# Proof travels with the immutable file version, never in URLs, logs or SQL payloads.
from datetime import datetime,timezone,timedelta
from itsdangerous import URLSafeSerializer,BadSignature
from .errors import Denied,Unavailable


def _signer(secret):
    if not isinstance(secret,str) or len(secret)<32: raise Unavailable('Lifecycle signing configuration required')
    return URLSafeSerializer(secret,salt='emerald-scan-lifecycle-v1',signer_kwargs={'digest_method':hashlib.sha256})


def issue_lifecycle(secret,uri,kind,sha256,owner_expires_at=None):
    now=datetime.now(timezone.utc)
    if kind not in {'resume','support'} or kind=='resume' and owner_expires_at is None:
        raise Invalid('Trusted upload lifecycle required')
    if owner_expires_at is not None and (owner_expires_at.tzinfo is None or owner_expires_at<=now):
        raise Denied('Original lifecycle has expired')
    deadline=min(now+timedelta(minutes=10),owner_expires_at) if owner_expires_at else now+timedelta(minutes=10)
    value={'uri':uri,'kind':kind,'sha256':sha256,'created_at':now.isoformat(),
           'scan_deadline':deadline.isoformat(),
           'expires_at':owner_expires_at.isoformat() if kind=='resume' else None}
    return _signer(secret).dumps(value),value


def read_lifecycle(secret,token,uri,*,now=None):
    """Unknown, expired or untrusted lifecycle never becomes a new retention clock."""
    now=now or datetime.now(timezone.utc)
    if not isinstance(token,str) or not token or len(token)>4096: return None
    try:
        value=_signer(secret).loads(token)
        if not isinstance(value,dict) or value.get('uri')!=uri or value.get('kind') not in {'resume','support'}:
            return None
        if not re.fullmatch('[0-9a-f]{64}',value.get('sha256','')): return None
        created=datetime.fromisoformat(value['created_at']); deadline=datetime.fromisoformat(value['scan_deadline'])
        expiry=datetime.fromisoformat(value['expires_at']) if value.get('expires_at') else None
        if created.tzinfo is None or deadline.tzinfo is None or created>now or not created<deadline<=created+timedelta(minutes=10): return None
        if value['kind']=='resume' and (expiry is None or expiry.tzinfo is None or deadline>expiry or expiry>created+timedelta(hours=24)): return None
        if value['kind']=='support' and expiry is not None: return None
        if deadline<=now: return None
        return {**value,'created_at':created,'scan_deadline':deadline,'expires_at':expiry}
    except (BadSignature,ValueError,TypeError,KeyError): return None
