"""Purpose-bound private Blob routes; no legacy/test-container fallback."""
import re
import uuid
from .errors import Denied, Unavailable

ATTRS={('resume','quarantine'):'resume_quarantine',('support','quarantine'):'support_quarantine',('support','released'):'released_container'}

def container_for(settings,kind,role='quarantine'):
    if (kind,role) not in ATTRS: raise Denied('Invalid storage purpose')
    values=[getattr(settings,attr,'') for attr in ATTRS.values()]
    configured=[v for v in values if v]
    if (any(not isinstance(v,str) or not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])',v) or '--' in v or v=='rsjm-scan-test' for v in configured)
        or len(set(configured))!=len(configured)):
        raise Unavailable('Distinct production storage containers required')
    container=getattr(settings,ATTRS[kind,role],'')
    if not container: raise Unavailable('Storage container configuration missing')
    return container

def validate_name(name,kind):
    extensions='pdf|docx' if kind=='resume' else 'pdf|png|jpg|jpeg'
    if not isinstance(name,str) or not re.fullmatch(r'[0-9a-f-]{36}\.('+extensions+')',name): raise Denied('Invalid file identity')
    try:
        if str(uuid.UUID(name.rsplit('.',1)[0]))!=name.rsplit('.',1)[0]: raise ValueError()
    except ValueError: raise Denied('Invalid file identity') from None

def classify_uri(settings,uri):
    if not isinstance(uri,str): raise Denied('Invalid file identity')
    endpoint=settings.blob_endpoint.rstrip('/')
    for (kind,role),attr in ATTRS.items():
        if not getattr(settings,attr,''):continue
        prefix=endpoint+'/'+container_for(settings,kind,role)+'/'
        if uri.startswith(prefix):
            name=uri[len(prefix):]; validate_name(name,kind)
            return kind,role,name
    raise Denied('Unexpected file container')
