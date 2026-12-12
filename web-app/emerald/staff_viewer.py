"""Entra-authenticated, request-scoped released attachment access. Closed by default."""
from dataclasses import dataclass
from datetime import timedelta, timezone
from functools import lru_cache
import hashlib
import logging
import re
import os
import uuid
from .errors import Denied, Unavailable
from .security import utcnow

TENANT=os.environ.get('EMERALD_STAFF_VIEWER_TENANT_ID','')
HOST=os.environ.get('EMERALD_STAFF_VIEWER_ORIGIN','').removeprefix('https://')
HELPDESK_GROUP=os.environ.get('EMERALD_STAFF_VIEWER_HELPDESK_GROUP_ID','')


class ViewTrace:
    def __init__(self):self.reference=str(uuid.uuid4());self.stage='SV01_CONFIG'
    def at(self,stage):self.stage=stage
    def fail(self,error):
        # Never pass exception messages/tracebacks, tokens, URLs or SQL parameters.
        name=type(error).__name__
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,79}',name):name='Exception'
        code=getattr(error,'error_code',None)
        codes={'BlobNotFound','ResourceNotFound','ConditionNotMet','AuthorizationPermissionMismatch',
               'AuthenticationFailed','ServerBusy','OperationTimedOut'}
        if not isinstance(code,str) or code not in codes:code='UNAVAILABLE'
        args=getattr(error,'args',())
        state=args[0] if args and isinstance(args[0],str) and re.fullmatch(r'[A-Z0-9]{5}',args[0]) else 'UNAVAILABLE'
        logging.getLogger('emerald.staff_viewer').warning(
            'staff_viewer_failed stage=%s reference=%s error_type=%s sdk_code=%s sqlstate=%s',
            self.stage,self.reference,name,code,state)

@dataclass(frozen=True)
class ViewerConfig:
    client_id: str
    tenant: str=TENANT
    origin: str='https://'+HOST

    @property
    def scope(self):return 'api://'+self.client_id+'/Attachment.Read'
    @property
    def redirect_uri(self):return self.origin+'/staff/attachment-callback'

def configuration():
    if os.environ.get('EMERALD_STAFF_VIEWER_ENABLED')!='true':raise Unavailable('Staff viewer unavailable')
    try:
        cid=str(uuid.UUID(os.environ['EMERALD_STAFF_VIEWER_CLIENT_ID']))
        if str(uuid.UUID(TENANT))!=TENANT or str(uuid.UUID(HELPDESK_GROUP))!=HELPDESK_GROUP:raise ValueError()
        from .deployment_profile import public_origin
        if public_origin('https://'+HOST)!='https://'+HOST:raise ValueError()
        if os.environ.get('EMERALD_STAFF_VIEWER_TENANT_ID')!=TENANT:raise ValueError()
        if os.environ.get('EMERALD_STAFF_VIEWER_ORIGIN')!='https://'+HOST:raise ValueError()
        if os.environ.get('EMERALD_STAFF_VIEWER_ACCESS_READY')!='true':raise ValueError()
        return ViewerConfig(cid)
    except Exception:raise Unavailable('Staff viewer unavailable') from None

@lru_cache(maxsize=1)
def keys(tenant):
    import jwt
    if tenant!=TENANT:raise Denied('Staff access denied')
    return jwt.PyJWKClient('https://login.microsoftonline.com/'+tenant+'/discovery/v2.0/keys',
                           cache_keys=True,max_cached_keys=16,timeout=10)

def authenticate(header,config,*,key_lookup=None):
    """Never trust X-MS headers, email/UPN, a browser session or a foreign API token."""
    import jwt
    try:
        if not isinstance(header,str) or not header.startswith('Bearer ') or len(header)>16384:raise ValueError()
        token=header[7:]
        info=jwt.get_unverified_header(token)
        if info.get('alg')!='RS256' or not isinstance(info.get('kid'),str) or len(info['kid'])>200:raise ValueError()
        key=key_lookup(token) if key_lookup else keys(config.tenant).get_signing_key_from_jwt(token).key
        claims=jwt.decode(token,key,algorithms=['RS256'],audience=config.client_id,
            issuer='https://login.microsoftonline.com/'+config.tenant+'/v2.0',
            options={'require':['exp','nbf','iat','iss','aud','tid','oid','azp','scp','groups','ver']})
        if (claims['tid']!=config.tenant or claims['aud']!=config.client_id or claims['ver']!='2.0' or claims['azp']!=config.client_id
            or 'Attachment.Read' not in claims['scp'].split()
            or not isinstance(claims['groups'],list)
            or HELPDESK_GROUP not in {str(uuid.UUID(x)) for x in claims['groups']}):raise ValueError()
        oid=str(uuid.UUID(claims['oid']))
        return {'oid':oid,'tid':config.tenant}
    except Exception:raise Denied('Staff access denied') from None

def _utc(value):
    return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value

def available(case,files,now):
    """An explicit retention hold restricts this viewer; it never grants longer access."""
    if (type(case['BoardItemId']) is not int or case['BoardItemId']<=0 or case['DeletionStartedAt'] is not None
        or any(case[x] not in (False,0) for x in ('RetentionHold','ReconciliationRequired','HistoryIssue','PrematureClosure'))):
        raise Denied('Attachment unavailable')
    # Release-file deletion begins at day 27 after the original closure anchor.
    if case['ClosedAt'] is not None and _utc(case['ClosedAt'])+timedelta(days=27)<=now:
        raise Denied('Attachment unavailable')
    if len(files)!=2:raise Denied('Attachment unavailable')
    originals=[x for x in files if not x['IsReleaseCopy']]
    copies=[x for x in files if x['IsReleaseCopy']]
    if len(originals)!=1 or len(copies)!=1:raise Denied('Attachment unavailable')
    source,copy=originals[0],copies[0]
    if (source['SessionHash']!=case['SessionHash']
        or str(copy['SourceUploadId']).lower()!=str(source['UploadId']).lower()
        or source['ContainerRole']!='quarantine' or copy['ContainerRole']!='released'
        or any(source[k]!=copy[k] for k in ('SessionHash','ContentHash','ContentBytes','Extension'))
        or source['SourceUploadId'] is not None):raise Denied('Attachment unavailable')
    for item in files:
        if (item['Kind']!='support' or item['State']!='completed' or item['ScanState']!='Clean'
            or not item['TimelyClean'] or item['Extension'] not in ('.pdf','.png','.jpg','.jpeg')
            or not 0<item['ContentBytes']<=5*1024*1024
            or item['ExpiresAt'] is not None and _utc(item['ExpiresAt'])<=now):
            raise Denied('Attachment unavailable')
    return source,copy

def attachment(backend,request_id,principal,*,trace=None):
    """Hold shared case/file/scan locks through the conditional exact-object read.

    Verified Entra membership delegates Helpdesk access to this project's live cases,
    not arbitrary storage. Only this case's acknowledged, matching released copy
    is resolved. A request UUID alone never authorizes this operation.
    """
    trace=trace or ViewTrace()
    from .repository import rows
    from .storage_paths import classify_uri
    from azure.core import MatchConditions
    rid=str(uuid.UUID(request_id))
    if principal.get('tid')!=TENANT or not principal.get('oid'):raise Denied('Staff access denied')
    trace.at('SV04_SERVING')
    backend.require_serving()
    trace.at('SV05_BOUNDARY')
    from .support_boundary import sync_boundary
    cut=sync_boundary(os.environ.get('EMERALD_SUPPORT_ACCEPT_FROM_UTC'))
    trace.at('SV06_SQL_CASE')
    with backend.repo.transaction() as c:
        c.execute('SELECT RequestId,SessionHash,BoardItemId,ClosedAt,DeletionStartedAt,RetentionHold,ReconciliationRequired,HistoryIssue,PrematureClosure FROM dbo.SupportRequests WITH(HOLDLOCK) WHERE RequestId=? AND CreatedAt>=?',rid,cut)
        cases=rows(c)
        if len(cases)!=1:raise Denied('Attachment unavailable')
        trace.at('SV07_SQL_FILES')
        c.execute("SELECT u.*,CAST(CASE WHEN (SELECT MIN(CAST(i.Clean AS int)) FROM dbo.ScanInbox i WITH(HOLDLOCK) WHERE i.BlobUri=u.BlobUri COLLATE Latin1_General_100_BIN2 AND i.ETag=u.ETag COLLATE Latin1_General_100_BIN2 AND i.ReceivedAt<u.ScanDeadline AND i.ExpiresAt=u.ScanDeadline)=1 THEN 1 ELSE 0 END AS bit) AS TimelyClean FROM dbo.Uploads u WITH(HOLDLOCK) WHERE u.SupportId=?",rid)
        files=rows(c)
        trace.at('SV08_AVAILABILITY')
        source,copy=available(cases[0],files,utcnow())
        trace.at('SV09_ORIGIN')
        from .regional_custody import viewer_origin
        from azure.storage.blob import BlobServiceClient
        scoped=viewer_origin(backend.settings,source,copy)
        expected=str(source['UploadId']).lower()+source['Extension']
        # Read-only client, fixed two-origin allowlist; business adapter stays local.
        client=BlobServiceClient(scoped.blob_endpoint,credential=backend.repo.connect.credential,
                               retry_total=0,logging_enable=False)
        # Only the released copy is read. Conditional no-list Clean-only Reader
        # access on the Web identity remains a required activation prerequisite.
        try:
            blob=client.get_blob_client(scoped.released_container,expected)
            options={'etag':copy['ETag'],'match_condition':MatchConditions.IfNotModified,'retry_total':0,'connection_timeout':10,'read_timeout':10,'logging_enable':False}
            trace.at('SV10_BLOB_HEAD')
            props=blob.get_blob_properties(**options)
            if props.size!=copy['ContentBytes']:raise Denied('Attachment unavailable')
            trace.at('SV11_BLOB_GET')
            data=blob.download_blob(max_concurrency=1,**options).readall()
            trace.at('SV12_INTEGRITY')
            if len(data)!=copy['ContentBytes'] or hashlib.sha256(data).hexdigest()!=copy['ContentHash']:
                raise Denied('Attachment unavailable')
            available(cases[0],files,utcnow())
        finally:
            client.close()
        trace.at('SV13_SQL_COMMIT')
    available(cases[0],files,utcnow())
    mime={'.pdf':'application/pdf','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg'}[copy['Extension']]
    return data,mime,'attachment'+copy['Extension']

def register(app,get_backend):
    from flask import request,render_template,jsonify,Response
    def private(response):
        response.headers.update({'Cache-Control':'no-store, private','Pragma':'no-cache','Referrer-Policy':'no-referrer',
                                 'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY'})
        return response
    def page(request_id=None):
        trace=ViewTrace()
        try:
            config=configuration()
            if request_id is not None:request_id=str(uuid.UUID(request_id))
            response=app.make_response(render_template('staff_attachment.html',viewer={
                'clientId':config.client_id,'tenant':config.tenant,'scope':config.scope,
                'redirectUri':config.redirect_uri,'origin':config.origin,'requestId':request_id}))
            response.headers['Content-Security-Policy']="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self' https://login.microsoftonline.com; img-src blob:; frame-src blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
            return private(response)
        except Exception as error:
            trace.fail(error)
            response=private(Response('Staff attachment viewer is unavailable. Reference: '+trace.reference,status=503,mimetype='text/plain'))
            response.headers['X-Emerald-Reference']=trace.reference
            return response
    app.add_url_rule('/staff/attachments/<request_id>','staff_attachment',page,methods=['GET'])
    app.add_url_rule('/staff/attachment-callback','staff_attachment_callback',page,methods=['GET'])
    def content(request_id):
        trace=ViewTrace()
        try:
            config=configuration()
            trace.at('SV02_AUTH')
            principal=authenticate(request.headers.get('Authorization'),config)
            trace.at('SV03_BACKEND')
            backend=get_backend()
            data,mime,name=attachment(backend,request_id,principal,trace=trace)
            trace.at('SV14_RESPONSE')
            response=Response(data,mimetype=mime)
            response.headers['Content-Disposition']='inline; filename="'+name+'"'
            response.headers['Content-Security-Policy']="sandbox; default-src 'none'; frame-ancestors 'self'"
            # The content is framed only by its own viewer, never another site.
            response=private(response);response.headers['X-Frame-Options']='SAMEORIGIN'
            return response
        except Exception as error:
            trace.fail(error)
            denied=isinstance(error,Denied)
            message='Attachment unavailable or access denied.' if denied else 'Attachment temporarily unavailable.'
            response=private(Response(message+' Reference: '+trace.reference,status=403 if denied else 503,mimetype='text/plain'))
            response.headers['X-Emerald-Reference']=trace.reference
            return response
    app.add_url_rule('/api/staff/attachments/<request_id>','staff_attachment_content',content,methods=['GET'])
