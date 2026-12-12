"""Azure SDK edges. Constructors/operations are called only by explicitly configured runtime."""
from datetime import datetime,timezone,timedelta
import hashlib
import json
import struct
import time
from contextvars import ContextVar
from contextlib import contextmanager
_BOARDS_CLEANUP_DEADLINE=ContextVar("boards_cleanup_deadline",default=None)
from urllib.parse import urlsplit
from .errors import Denied, Invalid, Unavailable
from .scan import canonical_etag,issue_lifecycle,read_lifecycle
from .storage_paths import container_for, classify_uri, validate_name
from .upload_diagnostics import upload_stage

class ManagedSql:
    def __init__(self,settings,credential): self.settings=settings; self.credential=credential
    def __call__(self):
        import pyodbc
        token=self.credential.get_token('https://database.windows.net/.default').token.encode('utf-16-le')
        attrs={1256:struct.pack('<I',len(token))+token}
        conn=pyodbc.connect('DRIVER={ODBC Driver 18 for SQL Server};SERVER=tcp:'+self.settings.sql_server+',1433;DATABASE='+self.settings.sql_database+';Encrypt=yes;TrustServerCertificate=no;Connection Timeout=10;',attrs_before=attrs,autocommit=False)
        return conn

class BlobAdapter:
    def __init__(self,settings,credential):
        from azure.storage.blob import BlobServiceClient
        self.settings=settings
        self.client=BlobServiceClient(settings.blob_endpoint,credential=credential,retry_total=2,logging_enable=False)
    def require_local(self,uri,name,role,*,kind='resume'):
        container=container_for(self.settings,kind,role)
        expected=self.settings.blob_endpoint.rstrip('/')+'/'+container+'/'+name
        if uri!=expected: raise Denied('Original-region storage requires operator reconciliation')
    def put(self,name,data,*,kind,owner_expires_at):
        upload_stage('B01')
        validate_name(name,kind)
        blob=self.client.get_blob_client(container_for(self.settings,kind),name)
        sha=hashlib.sha256(data).hexdigest()
        upload_stage('B02')
        token,_=issue_lifecycle(self.settings.secret,blob.url,kind,sha,owner_expires_at)
        upload_stage('B03')
        props=blob.upload_blob(data,overwrite=False,metadata={'emerald_scan_lifecycle':token},logging_enable=False)
        upload_stage('B04')
        lifecycle=read_lifecycle(self.settings.secret,token,blob.url)
        if lifecycle is None: raise Unavailable('Original scan window expired during upload')
        upload_stage('B05')
        return {'name':name,'uri':blob.url,'etag':canonical_etag(props['etag']),'sha256':sha,'size':len(data),
                **{k:lifecycle[k] for k in ('created_at','scan_deadline','expires_at')}}
    def scan_lifecycle(self,uri,etag):
        # A conditional properties request binds signed proof to the event's exact file version.
        from azure.core import MatchConditions
        from azure.core.exceptions import ResourceNotFoundError,ResourceModifiedError
        from urllib.parse import urlsplit
        kind,role,name=classify_uri(self.settings,uri)
        container=container_for(self.settings,kind,role)
        blob=self.client.get_blob_client(container,name)
        try: props=blob.get_blob_properties(etag=canonical_etag(etag),match_condition=MatchConditions.IfNotModified,logging_enable=False)
        except (ResourceNotFoundError,ResourceModifiedError): return None
        if canonical_etag(props.etag)!=canonical_etag(etag): return None
        value=read_lifecycle(self.settings.secret,(props.metadata or {}).get('emerald_scan_lifecycle'),uri)
        if value is not None and value['kind']!=kind: return None
        return value
    def read_clean(self,name,etag,*,kind='resume'):
        validate_name(name,kind)
        from azure.core import MatchConditions
        data=self.client.get_blob_client(container_for(self.settings,kind),name).download_blob(etag=etag,match_condition=MatchConditions.IfNotModified,max_concurrency=1).readall()
        if len(data)>5*1024*1024: raise Invalid('File too large')
        return data
    def delete(self,name,etag,*,kind='resume'):
        validate_name(name,kind)
        from azure.core import MatchConditions
        from azure.core.exceptions import ResourceNotFoundError
        try: self.client.get_blob_client(container_for(self.settings,kind),name).delete_blob(etag=etag,match_condition=MatchConditions.IfNotModified)
        except ResourceNotFoundError: pass
    def delete_cleanup(self,name,etag):
        # Conditional version deletion, followed by independent active-object
        # absence proof. No ACK for a changed version, unavailable read or a
        # successful delete response while an active object still exists.
        from azure.core.exceptions import ResourceModifiedError,ResourceNotFoundError
        blob=self.client.get_blob_client(container_for(self.settings,'resume'),name)
        try:self.delete(name,etag,kind='resume')
        except ResourceModifiedError:
            try:blob.get_blob_properties(logging_enable=False)
            except ResourceNotFoundError:return
            raise
        try:blob.get_blob_properties(logging_enable=False)
        except ResourceNotFoundError:return
        raise Unavailable('Resume file deletion not confirmed')

    def release(self,name,etag,*,owner_expires_at=None):
        validate_name(name,'support')
        # Only called from a SQL-confirmed Clean row. Download is conditional on immutable ETag.
        data=self.read_clean(name,etag,kind='support')
        blob=self.client.get_blob_client(container_for(self.settings,'support','released'),name)
        from azure.core.exceptions import ResourceExistsError
        token,_=issue_lifecycle(self.settings.secret,blob.url,'support',hashlib.sha256(data).hexdigest(),owner_expires_at)
        try: result=blob.upload_blob(data,overwrite=False,metadata={'emerald_scan_lifecycle':token},logging_enable=False); copied_etag=canonical_etag(result['etag'])
        except ResourceExistsError:
            from azure.core import MatchConditions
            existing_props=blob.get_blob_properties(logging_enable=False)
            copied_etag=canonical_etag(existing_props.etag)
            token=(existing_props.metadata or {}).get('emerald_scan_lifecycle')
            existing=blob.download_blob(etag=copied_etag,match_condition=MatchConditions.IfNotModified,max_concurrency=1).readall()
            if hashlib.sha256(existing).digest()!=hashlib.sha256(data).digest(): raise Denied('Released file identity conflict')
        lifecycle=read_lifecycle(self.settings.secret,token,blob.url)
        if lifecycle is None or lifecycle['sha256']!=hashlib.sha256(data).hexdigest(): raise Unavailable('Existing copy has no valid original scan lifecycle')
        return {'uri':blob.url,'etag':copied_etag,'name':name,'sha256':hashlib.sha256(data).hexdigest(),'size':len(data),
                **{k:lifecycle[k] for k in ('created_at','scan_deadline','expires_at')}}

    def support_orphans(self,cutoff,older_than,limit=10,*,deadline=None):
        from .scan import _signer,canonical_etag
        from azure.core import MatchConditions
        seen=0
        for role in ('quarantine','released'):
            container=container_for(self.settings,'support',role)
            for item in self.client.get_container_client(container).list_blobs(include=['metadata'],results_per_page=10,connection_timeout=10,read_timeout=10,retry_total=0):
                seen+=1
                if seen>100 or limit<=0 or deadline is not None and time.monotonic()>=deadline:return
                try:validate_name(item.name,'support')
                except Denied:continue
                if item.last_modified>=older_than:continue
                blob=self.client.get_blob_client(container,item.name)
                try:
                    uri=blob.url;token=(item.metadata or {}).get('emerald_scan_lifecycle','');proof=_signer(self.settings.secret).loads(token)
                    created=datetime.fromisoformat(proof['created_at']);scan_deadline=datetime.fromisoformat(proof['scan_deadline'])
                    if (proof.get('uri')!=uri or proof.get('kind')!='support' or proof.get('expires_at') is not None or created.tzinfo is None or scan_deadline.tzinfo is None
                        or not cutoff<=created<older_than or not created<scan_deadline<=created+timedelta(minutes=10)
                        or not __import__('re').fullmatch('[0-9a-f]{64}',proof.get('sha256',''))):continue
                except Exception:continue
                # Bind the candidate to the listed strong version before SQL absence/deletion.
                props=blob.get_blob_properties(etag=item.etag,match_condition=MatchConditions.IfNotModified,connection_timeout=10,read_timeout=10,retry_total=0)
                if (props.metadata or {}).get('emerald_scan_lifecycle')!=token:continue
                limit-=1
                yield {'uri':uri,'etag':canonical_etag(props.etag)}

    def delete_support_exact(self,uri,etag,*,deadline=None):
        from azure.core import MatchConditions
        from azure.core.exceptions import ResourceNotFoundError
        kind,role,name=classify_uri(self.settings,uri)
        if kind!='support':raise Denied('Support deletion scope required')
        self.require_local(uri,name,role,kind='support')
        blob=self.client.get_blob_client(container_for(self.settings,'support',role),name)
        def options():
            remaining=10 if deadline is None else min(10,deadline-time.monotonic())
            if remaining<=0:raise Unavailable('Support cleanup budget exhausted')
            return {'connection_timeout':remaining,'read_timeout':remaining,'retry_total':0}
        try:
            blob.get_blob_properties(etag=canonical_etag(etag),match_condition=MatchConditions.IfNotModified,**options())
            blob.delete_blob(etag=canonical_etag(etag),match_condition=MatchConditions.IfNotModified,delete_snapshots='include',**options())
        except ResourceNotFoundError:return
        # A successful call proves logical active-object absence, not hidden versions/backups.
        try:blob.get_blob_properties(**options())
        except ResourceNotFoundError:return
        raise Unavailable('Support file deletion not confirmed')

    def orphan_candidates(self,older_than,limit=500):
        import re
        remaining=limit
        for kind,role in [('resume','quarantine'),('support','quarantine'),('support','released')]:
            container=container_for(self.settings,kind,role)
            for item in self.client.get_container_client(container).list_blobs(results_per_page=100):
                if remaining<=0: return
                remaining-=1
                if item.last_modified<older_than and re.fullmatch(r'[0-9a-f-]{36}\.(pdf|docx|png|jpg|jpeg)',item.name):
                    blob=self.client.get_blob_client(container,item.name)
                    try: validate_name(item.name,kind)
                    except Denied: continue
                    yield {'name':item.name,'uri':blob.url,'etag':item.etag,'role':role,'kind':kind}

    def publish(self,name,etag):
        validate_name(name,'support')
        # Tags are access-control OUTPUT only. SQL-authenticated exact-file Clean
        # evidence is required by the caller; editable tags are never scan input.
        from azure.core import MatchConditions
        blob=self.client.get_blob_client(container_for(self.settings,'support','released'),name)
        # Tag APIs do not consistently enforce an ETag argument. Hold a short
        # Blob lease while verifying the version and changing access tags.
        lease=blob.acquire_lease(lease_duration=15)
        try:
            blob.get_blob_properties(etag=canonical_etag(etag),match_condition=MatchConditions.IfNotModified,lease=lease)
            blob.set_blob_tags({'EmeraldRelease':'Clean'},lease=lease)
        finally: lease.release()
        return blob.url

    def revoke_support(self,uri,etag):
        kind,role,name=classify_uri(self.settings,uri)
        if (kind,role)!=('support','released'): raise Denied('Released support copy required')
        from azure.core import MatchConditions
        blob=self.client.get_blob_client(container_for(self.settings,kind,role),name)
        lease=blob.acquire_lease(lease_duration=15)
        try:
            blob.get_blob_properties(etag=canonical_etag(etag),match_condition=MatchConditions.IfNotModified,lease=lease)
            blob.set_blob_tags({'EmeraldRelease':'Blocked'},lease=lease)
        finally: lease.release()

    def delete_released(self,name,etag):
        validate_name(name,'support')
        from azure.core import MatchConditions
        from azure.core.exceptions import ResourceNotFoundError
        try: self.client.get_blob_client(container_for(self.settings,'support','released'),name).delete_blob(etag=etag,match_condition=MatchConditions.IfNotModified)
        except ResourceNotFoundError: pass

class QueueAdapter:
    def __init__(self,settings,credential):
        from azure.storage.queue import QueueClient
        self.client=QueueClient(settings.queue_endpoint,settings.queue,credential=credential,retry_total=2)
    def get_properties(self):
        return self.client.get_queue_properties()
    def send(self,reference):
        # Function host default queue encoding is none (host.json).
        self.client.send_message(json.dumps({'id':reference}))

class ReadAdapter:
    """Cleanup receipts live outside SQL so a SQL restore cannot erase them.

    Journal contains opaque IDs/deadlines only, never submitted or extracted text.
    Uncertain submission is retained for operator reconciliation, never called deleted.
    """
    def __init__(self,settings,credential):
        from azure.ai.documentintelligence import DocumentIntelligenceClient
        from azure.storage.blob import ContainerClient
        self.endpoint=settings.read_endpoint.rstrip('/')
        self.client=DocumentIntelligenceClient(self.endpoint,credential,api_version='2024-11-30',retry_total=0,logging_enable=False)
        self.journal=ContainerClient(settings.blob_endpoint,'ops-locks',credential=credential,retry_total=2,logging_enable=False)
    def extract(self,data,*,upload_id,expires_at):
        import io
        import uuid
        from .documents import bound_extracted_text
        from .security import utcnow
        from .upload_diagnostics import upload_stage,current_upload_stage
        upload_stage('F04_JOURNAL_READ')
        if expires_at.tzinfo is None: expires_at=expires_at.replace(tzinfo=timezone.utc)
        if expires_at<=utcnow(): raise Unavailable('Extraction deadline expired')
        upload_id=str(uuid.UUID(str(upload_id)))
        for item in self.journal.list_blobs(name_starts_with='extraction/'):
            from .regional_custody import CLOSED_RECEIPTS,skip_closed_receipt
            if item.name in CLOSED_RECEIPTS:
                skip_closed_receipt([upload_id])
                continue
            prior=json.loads(self.journal.get_blob_client(item.name).download_blob().readall())
            if prior.get('upload_id')==upload_id and prior.get('state')!='confirmed':
                raise Unavailable('Prior extraction cleanup pending; no new submission')
        receipt={'upload_id':str(uuid.UUID(str(upload_id))),'endpoint':self.endpoint,
                 'expires_at':expires_at.isoformat(),'submitted_at':utcnow().isoformat(),
                 'result_id':None,'state':'uncertain'}
        blob=self.journal.get_blob_client('extraction/'+str(uuid.uuid4())+'.json')
        upload_stage('F04_JOURNAL_CREATE')
        blob.upload_blob(json.dumps(receipt),overwrite=False)  # Must commit before paid submission.
        if expires_at<=utcnow(): raise Unavailable('Extraction deadline expired')
        upload_stage('F04_SUBMIT')
        poller=self.client.begin_analyze_document('prebuilt-read',body=io.BytesIO(data),content_type='application/octet-stream')
        upload_stage('F04_OPERATION_ID')
        receipt['result_id']=str(uuid.UUID(poller.details['operation_id']))
        receipt['state']='pending'
        upload_stage('F04_JOURNAL_PENDING')
        blob.upload_blob(json.dumps(receipt),overwrite=True)
        failed_stage=None
        try:
            upload_stage('F04_POLL')
            read_result=poller.result(timeout=120)
            upload_stage('F04_TEXT')
            from .read_layout import extracted_text
            text=extracted_text(read_result)
        except Exception:
            failed_stage=current_upload_stage()
            raise
        finally:
            # A failure propagates, preserves the receipt and prevents completion.
            self._delete_result(blob,receipt)
            if failed_stage:upload_stage(failed_stage)
        # Polling and confirmed provider cleanup may outlive the original upload.
        # Never release expired text into parsing or restart its retention clock.
        upload_stage('F04_EXPIRY')
        if expires_at<=utcnow(): raise Unavailable('Extraction deadline expired')
        return text
    def _delete_result(self,blob,receipt):
        from .security import utcnow
        from .upload_diagnostics import upload_stage
        if receipt['endpoint']!=self.endpoint or not receipt.get('result_id'):
            raise Unavailable('Extraction cleanup requires endpoint reconciliation')
        # A 404/timeout is not silently accepted as a successful deletion.
        upload_stage('F04_PROVIDER_DELETE')
        self.client.delete_analyze_result('prebuilt-read',str(__import__('uuid').UUID(receipt['result_id'])))
        receipt['state']='confirmed'; receipt['confirmed_at']=utcnow().isoformat()
        upload_stage('F04_JOURNAL_CONFIRM')
        blob.upload_blob(json.dumps(receipt),overwrite=True)
    def cleanup(self,*,upload_ids=None,upload_deadlines=None):
        from .receipt_cleanup import run
        return run(self,upload_ids=upload_ids,upload_deadlines=upload_deadlines)


class EventGridAdapter:
    """Entry only from the authenticated Functions Event Grid trigger, not a public HTTP body.

    The host must validate its system key and restrict Event Grid delivery. Topic,
    event type and exact blob/ETag are additional checks, not substitutes for auth.
    """
    def __init__(self,topic,repository,settings,blobs):
        self.topic=topic; self.repository=repository; self.settings=settings; self.blobs=blobs
    def handle_authenticated_trigger(self,event):
        if event.topic!=self.topic or event.event_type!='Microsoft.Security.MalwareScanningResult': raise Denied('Unexpected scan origin')
        data=event.get_json()
        if not all(isinstance(data.get(k),str) and data[k] for k in ('blobUri','eTag','scanResultType')): raise Invalid('Invalid scan event')
        if not isinstance(event.id,str) or not 1<=len(event.id)<=200: raise Invalid('Invalid event identity')
        if not self.settings: raise Denied('Storage origin configuration required')
        kind,role,name=classify_uri(self.settings,data['blobUri'])
        lifecycle=self.blobs.scan_lifecycle(data['blobUri'],canonical_etag(data['eTag']))
        if lifecycle is None: return False  # Ignore stale/unknown metadata; never recreate SQL ownership.
        if lifecycle.get('kind')!=kind: raise Denied('Scan lifecycle purpose mismatch')
        if kind=='support':
            return self.repository.scan_result(event.id,data['blobUri'],canonical_etag(data['eTag']),data['scanResultType']=='No threats found',lifecycle['scan_deadline'],revoke_support=self.blobs.revoke_support)
        return self.repository.scan_result(event.id,data['blobUri'],canonical_etag(data['eTag']),data['scanResultType']=='No threats found',lifecycle['scan_deadline'])

class BoardsAdapter:
    def __init__(self,settings,credential,transport=None):
        import requests
        self.settings=settings; self.credential=credential; self.http=transport or requests.Session()
        if transport is None:
            self.http.mount('https://',requests.adapters.HTTPAdapter(max_retries=0))
    def _request(self,method,path,*,organization_scope=False,**kwargs):
        from urllib.parse import quote
        deadline=_BOARDS_CLEANUP_DEADLINE.get()
        if deadline is not None and time.monotonic()>=deadline:raise Unavailable('Support cleanup budget exhausted')
        token=self.credential.get_token('499b84ac-1321-427f-aa17-267ca6975798/.default').token
        base='https://dev.azure.com/'+quote(self.settings.boards_org,safe='')+'/'
        url=base+('' if organization_scope else quote(self.settings.boards_project,safe='')+'/')+'_apis/'+path
        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json-patch+json' if method=='POST' and 'workitems/$' in path else 'application/json'}
        timeout=20 if deadline is None else min(20,deadline-time.monotonic())
        if timeout<=0:raise Unavailable('Support cleanup budget exhausted')
        response=self.http.request(method,url,headers=headers,timeout=timeout,allow_redirects=False,**kwargs)
        response.raise_for_status()
        if not 200<=response.status_code<300: raise Unavailable('Boards response unavailable')
        return response.json() if response.content else None
    def verify_helpdesk(self):
        from .config import validate_boards_route
        from urllib.parse import quote
        validate_boards_route(self.settings)
        project=self._request('GET','projects/'+quote(self.settings.boards_project,safe='')+'?api-version=7.1',organization_scope=True)
        if project.get('name')!=self.settings.boards_project or project.get('visibility')!='private':
            raise Denied('Private support project required')
        relative=self.settings.boards_area_path.split('\\')[1:]
        area=self._request('GET','wit/classificationnodes/areas/'+ '/'.join(quote(p,safe='') for p in relative)+'?api-version=7.1')
        expected='\\'+self.settings.boards_project+'\\Area\\'+'\\'.join(relative)
        if area.get('path')!=expected or area.get('structureType')!='area':
            raise Denied('Exact Helpdesk area required')
        kind=self._request('GET','wit/workitemtypes/Issue?api-version=7.1')
        if kind.get('name')!='Issue': raise Unavailable('Issue type required')
        fields=self._request('GET','wit/workitemtypes/Issue/fields?api-version=7.1')
        if not any(f.get('referenceName')==self.settings.boards_marker for f in self._values(fields)):
            raise Unavailable('Issue marker field required')
        marker=self._request('GET','wit/fields/'+quote(self.settings.boards_marker,safe='')+'?api-version=7.1')
        if (marker.get('referenceName')!=self.settings.boards_marker or marker.get('type')!='string'
            or marker.get('readOnly') is not False
            or not any(op.get('referenceName')=='SupportedOperations.Equals' for op in marker.get('supportedOperations',[]))):
            raise Unavailable('Writable searchable string marker required')

    def verify_case(self,bid,marker):
        if type(bid) is not int or bid<=0: raise Unavailable('Invalid Boards ID')
        from urllib.parse import quote
        projection='System.TeamProject,System.WorkItemType,System.AreaPath,'+self.settings.boards_marker
        item=self._request('GET','wit/workitems/'+str(bid)+'?fields='+quote(projection,safe=',.')+'&api-version=7.1')
        fields=item.get('fields',{})
        expected={'System.TeamProject':self.settings.boards_project,'System.WorkItemType':'Issue',
                  'System.AreaPath':self.settings.boards_area_path,self.settings.boards_marker:marker}
        if any(fields.get(k)!=v for k,v in expected.items()): raise Denied('Case scope mismatch')
        return bid

    def ensure_case(self,delivery,*,begin_create=None,check_lease=None):
        from .support import CaseDelivery
        if type(delivery) is not CaseDelivery: raise Invalid('Safe case delivery required')
        self.verify_helpdesk()
        field=self.settings.boards_marker
        wiql={'query': "SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project AND ["+field+"] = '"+delivery.marker+"'"}
        response=self._request('POST','wit/wiql?api-version=7.1',json=wiql)
        found=response.get('workItems')
        if not isinstance(found,list) or len(found)>1: raise Unavailable('Marker reconciliation required')
        if found: return self.verify_case(found[0].get('id'),delivery.marker)
        # A persisted one-way latch, not a delivery-attempt counter, authorizes one send.
        if begin_create is None or check_lease is None or not begin_create():
            raise Unavailable('Delivery outcome requires reconciliation; no duplicate create')
        check_lease()
        patch=delivery.patch(self.settings.boards_area_path,field)
        bid=self._request('POST','wit/workitems/$Issue?api-version=7.1',json=patch)['id']
        if type(bid) is not int or bid<=0: raise Unavailable('Invalid create receipt; reconcile marker')
        return bid

    @staticmethod
    def _values(value):
        if isinstance(value,list): return value
        if isinstance(value,dict) and isinstance(value.get('value'),list):
            if value.get('count',len(value['value']))!=len(value['value']): raise Unavailable('Incomplete Boards response')
            return value['value']
        raise Unavailable('Unrecognized Boards response')

    def _permission(self,namespace,bits,tokens):
        from urllib.parse import quote
        if not tokens or len(','.join(tokens))>6000: raise Unavailable('Permission proof exceeds bounded verification')
        result=self._request('GET','permissions/'+namespace+'/'+str(bits)+'?tokens='+quote(','.join(tokens),safe='')+'&alwaysAllowAdministrators=false&api-version=7.1',organization_scope=True)
        values=self._values(result)
        if len(values)!=len(tokens) or any(value is not True for value in values):
            raise Denied('Effective deletion/read permissions not verified')

    def _deletion_scope(self):
        # Resolve actual private project; no unconfirmed process/type/relationship choice.
        from urllib.parse import quote
        import uuid
        project=self._request('GET','projects/'+quote(self.settings.boards_project,safe='')+'?api-version=7.1',organization_scope=True)
        if project.get('visibility')!='private' or not isinstance(project.get('name'),str): raise Denied('Private support project required')
        pid=str(uuid.UUID(project['id']))
        namespaces={}
        for name,nid in [('Project','52d39943-cb85-4d7f-8fa8-c6baac873819'),('CSS','83e28ad4-2d72-4ceb-97b0-c7726d5502c3')]:
            descriptions=self._values(self._request('GET','securitynamespaces/'+nid+'?api-version=7.1',organization_scope=True))
            matches=[n for n in descriptions if n.get('namespaceId','').lower()==nid and n.get('name')==name]
            if len(matches)!=1: raise Unavailable('Security namespace not verified')
            actions={a['name']:a['bit'] for a in matches[0]['actions']}
            if any(type(v) is not int or v<1 for v in actions.values()): raise Unavailable('Invalid permission metadata')
            namespaces[name]=(nid,actions)
        nid,actions=namespaces['Project']
        try: bits=actions['GENERIC_READ']|actions['WORK_ITEM_DELETE']|actions['WORK_ITEM_PERMANENTLY_DELETE']
        except KeyError: raise Unavailable('Permanent-delete permission metadata required') from None
        self._permission(nid,bits,['$PROJECT:vstfs:///Classification/TeamProject/'+pid])
        # A missing item must not mean an item hidden by an Area Path denial.
        tree=self._request('GET','wit/classificationnodes/areas?$depth=20&api-version=7.1')
        tokens=[]
        def visit(node,ancestors):
            if not isinstance(node,dict) or type(node.get('hasChildren')) is not bool: raise Unavailable('Incomplete area visibility proof')
            token='vstfs:///Classification/Node/'+str(uuid.UUID(node['identifier']))
            chain=ancestors+[token]; tokens.append(':'.join(chain))
            if len(tokens)>64: raise Unavailable('Area visibility proof exceeds bound')
            children=node.get('children',[])
            if not isinstance(children,list) or bool(children)!=node['hasChildren']: raise Unavailable('Truncated area tree')
            for child in children: visit(child,chain)
        visit(tree,[])
        nid,actions=namespaces['CSS']
        try: bits=actions['WORK_ITEM_READ']|actions['GENERIC_READ']
        except KeyError: raise Unavailable('Area read permission metadata required') from None
        self._permission(nid,bits,tokens)
        return project['name']

    @contextmanager
    def cleanup_budget(self,seconds):
        if seconds<=0:raise Unavailable('Support cleanup budget exhausted')
        token=_BOARDS_CLEANUP_DEADLINE.set(time.monotonic()+seconds)
        try:yield
        finally:_BOARDS_CLEANUP_DEADLINE.reset(token)

    def _case_presence(self,bid,confirmed_destroy=False):
        import requests
        from urllib.parse import quote
        fields=quote('System.TeamProject,'+self.settings.boards_marker,safe=',.')
        try:
            live=self._request('GET','wit/workitems/'+str(bid)+'?fields='+fields+'&api-version=7.1')
            if live is None: raise Unavailable('Empty live item response')
        except requests.HTTPError as error:
            # A generic/proxy 404 is not proof. Even typed missing needs positive
            # effective-permission proof AND successful recycle-bin verification.
            if error.response is None or error.response.status_code!=404: raise
            try:
                body=error.response.json(); kind=body.get('typeKey')
            except (ValueError,AttributeError): raise Unavailable('Unverified missing-item response') from None
            if kind!='WorkItemNotFoundException': raise Unavailable('Unverified missing-item response') from None
            message=str(body.get('message','')).casefold()
            if not confirmed_destroy and any(word in message for word in ('permission','authoriz','access')):
                raise Unavailable('Missing or hidden item requires operator reconciliation') from None
            live=None
        if live is not None and (not isinstance(live,dict) or str(live.get('id'))!=str(bid) or not isinstance(live.get('fields'),dict)):
            raise Unavailable('Live item response not verified')
        references=self._values(self._request('GET','wit/recyclebin?ids='+str(bid)+'&api-version=7.1'))
        recycled=False
        for row in references:
            if not isinstance(row,dict) or str(row.get('id'))!=str(bid): raise Unavailable('Mismatched recycle-bin response')
            code=row.get('code')
            if type(code) is not int or code not in (200,404): raise Unavailable('Recycle-bin outcome not verified')
            recycled=code==200
        if len(references)>1: raise Unavailable('Ambiguous recycle-bin response')
        return live,recycled

    def delete_case(self,bid,reference):
        import requests
        import uuid
        try:
            if not isinstance(reference,str): raise ValueError()
            uuid.UUID(reference)
        except ValueError: raise Invalid('Exact support deletion reference required') from None
        if isinstance(bid,bool) or not isinstance(bid,(int,str)): raise Invalid('Invalid Boards deletion target')
        bid=int(bid)
        confirmed_destroy=False
        if bid<1 or bid>2147483647: raise Invalid('Invalid Boards deletion target')
        for attempt in range(4):
            project=self._deletion_scope()  # Recheck on retries; never assume old permissions still hold.
            live,recycled=self._case_presence(bid,confirmed_destroy)
            if live is None and not recycled: return  # Independently verified absent from both stores.
            if attempt==3: break
            target=live if live is not None else self._request('GET','wit/recyclebin/'+str(bid)+'?api-version=7.1').get('resource')
            if not isinstance(target,dict) or str(target.get('id'))!=str(bid): raise Denied('Deletion identity not verified')
            fields=target.get('fields',{})
            if fields.get(self.settings.boards_marker)!=reference or fields.get('System.TeamProject')!=project:
                raise Denied('Support deletion reference/project mismatch')
            path=('wit/workitems/' if live is not None else 'wit/recyclebin/')+str(bid)
            path+=('?destroy=true&api-version=7.1' if live is not None else '?api-version=7.1')
            try:
                self._request('DELETE',path)
                confirmed_destroy=True  # Positive supported permanent-delete response, not an inferred 404.
            except requests.RequestException as error:
                if error.response is not None and error.response.status_code in (401,403): raise
                # Timeout/transport/error is NOT success. Next iteration must independently
                # prove visibility, active absence AND permanent recycle-bin absence.
        raise Unavailable('Permanent Boards deletion requires retry or reconciliation')

    def state_changes(self,bid,after_revision,reference):
        bid=int(bid)
        from urllib.parse import quote
        fields='System.State,System.Rev,'+self.settings.boards_marker
        current=self._request('GET','wit/workitems/'+str(bid)+'?fields='+quote(fields,safe=',.')+'&api-version=7.1')
        if current['fields'].get(self.settings.boards_marker)!=reference: raise Denied('Case reference mismatch')
        target=int(current['rev']); changes=[]
        if target<=after_revision: return [],after_revision
        skip=after_revision
        for _ in range(10):
            page=self._request('GET','wit/workitems/'+str(bid)+'/updates?$top=100&$skip='+str(skip)+'&api-version=7.1')['value']
            if not page: break
            for update in page:
                rev=int(update['rev'])
                if not after_revision<rev<=target: continue
                changed=update.get('fields',{})
                if 'System.State' in changed:
                    changes.append({'revision':rev,'state':changed['System.State']['newValue'],'changed_at':changed['System.ChangedDate']['newValue']})
            skip+=len(page)
            if skip>=target: return changes,target
        raise Unavailable('Case history requires operator reconciliation')
