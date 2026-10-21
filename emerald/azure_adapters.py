"""Azure SDK edges. Constructors/operations are called only by explicitly configured runtime."""
from datetime import timezone
import hashlib
import json
import struct
from urllib.parse import urlsplit
from .errors import Denied, Invalid, Unavailable
from .scan import canonical_etag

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
    def require_local(self,uri,name,role):
        container=self.settings.released_container if role=='released' else self.settings.quarantine
        expected=self.settings.blob_endpoint.rstrip('/')+'/'+container+'/'+name
        if uri!=expected: raise Denied('Original-region storage requires operator reconciliation')
    def put(self,name,data):
        blob=self.client.get_blob_client(self.settings.quarantine,name)
        props=blob.upload_blob(data,overwrite=False,logging_enable=False)
        return {'name':name,'uri':blob.url,'etag':canonical_etag(props['etag']),'sha256':hashlib.sha256(data).hexdigest(),'size':len(data)}
    def read_clean(self,name,etag):
        from azure.core import MatchConditions
        data=self.client.get_blob_client(self.settings.quarantine,name).download_blob(etag=etag,match_condition=MatchConditions.IfNotModified,max_concurrency=1).readall()
        if len(data)>5*1024*1024: raise Invalid('File too large')
        return data
    def delete(self,name,etag):
        from azure.core import MatchConditions
        from azure.core.exceptions import ResourceNotFoundError
        try: self.client.get_blob_client(self.settings.quarantine,name).delete_blob(etag=etag,match_condition=MatchConditions.IfNotModified)
        except ResourceNotFoundError: pass
    def release(self,name,etag):
        # Only called from a SQL-confirmed Clean row. Download is conditional on immutable ETag.
        data=self.read_clean(name,etag)
        blob=self.client.get_blob_client(self.settings.released_container,name)
        from azure.core.exceptions import ResourceExistsError
        try: result=blob.upload_blob(data,overwrite=False); copied_etag=canonical_etag(result['etag'])
        except ResourceExistsError:
            from azure.core import MatchConditions
            copied_etag=canonical_etag(blob.get_blob_properties().etag)
            existing=blob.download_blob(etag=copied_etag,match_condition=MatchConditions.IfNotModified,max_concurrency=1).readall()
            if hashlib.sha256(existing).digest()!=hashlib.sha256(data).digest(): raise Denied('Released file identity conflict')
        return {'uri':blob.url,'etag':copied_etag,'name':name,'sha256':hashlib.sha256(data).hexdigest(),'size':len(data)}

    def orphan_candidates(self,older_than,limit=500):
        import re
        remaining=limit
        for role,container in [('quarantine',self.settings.quarantine),('released',self.settings.released_container)]:
            for item in self.client.get_container_client(container).list_blobs(results_per_page=100):
                if remaining<=0: return
                remaining-=1
                if item.last_modified<older_than and re.fullmatch(r'[0-9a-f-]{36}\.(pdf|docx|png|jpg|jpeg)',item.name):
                    blob=self.client.get_blob_client(container,item.name)
                    yield {'name':item.name,'uri':blob.url,'etag':item.etag,'role':role}

    def publish(self,name,etag):
        # Tags are access-control OUTPUT only. SQL-authenticated exact-file Clean
        # evidence is required by the caller; editable tags are never scan input.
        from azure.core import MatchConditions
        blob=self.client.get_blob_client(self.settings.released_container,name)
        blob.set_blob_tags({'EmeraldRelease':'Clean'},etag=etag,match_condition=MatchConditions.IfNotModified)
        return blob.url

    def delete_released(self,name,etag):
        from azure.core import MatchConditions
        from azure.core.exceptions import ResourceNotFoundError
        try: self.client.get_blob_client(self.settings.released_container,name).delete_blob(etag=etag,match_condition=MatchConditions.IfNotModified)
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
    def __init__(self,settings,credential):
        from azure.ai.documentintelligence import DocumentIntelligenceClient
        self.client=DocumentIntelligenceClient(settings.read_endpoint,credential,retry_total=0,logging_enable=False)
    def extract(self,data):
        import io
        from .documents import bound_extracted_text
        poller=self.client.begin_analyze_document('prebuilt-read',body=io.BytesIO(data),content_type='application/octet-stream')
        return bound_extracted_text(poller.result(timeout=120).content)

class EventGridAdapter:
    """Entry only from the authenticated Functions Event Grid trigger, not a public HTTP body.

    The host must validate its system key and restrict Event Grid delivery. Topic,
    event type and exact blob/ETag are additional checks, not substitutes for auth.
    """
    def __init__(self,topic,repository,settings=None): self.topic=topic; self.repository=repository; self.settings=settings
    def handle_authenticated_trigger(self,event):
        if event.topic!=self.topic or event.event_type!='Microsoft.Security.MalwareScanningResult': raise Denied('Unexpected scan origin')
        data=event.get_json()
        if not all(isinstance(data.get(k),str) and data[k] for k in ('blobUri','eTag','scanResultType')): raise Invalid('Invalid scan event')
        if not isinstance(event.id,str) or not 1<=len(event.id)<=200: raise Invalid('Invalid event identity')
        if self.settings:
            import re
            allowed=[self.settings.blob_endpoint.rstrip('/')+'/'+c+'/' for c in (self.settings.quarantine,self.settings.released_container) if c]
            prefix=next((p for p in allowed if data['blobUri'].startswith(p)),None)
            if not prefix or not re.fullmatch(r'[0-9a-f-]{36}\.(pdf|docx|png|jpg|jpeg)',data['blobUri'][len(prefix):]): raise Denied('Unexpected scanned file')
        return self.repository.scan_result(event.id,data['blobUri'],canonical_etag(data['eTag']),data['scanResultType']=='No threats found')

class BoardsAdapter:
    def __init__(self,settings,credential,transport=None):
        import requests
        self.settings=settings; self.credential=credential; self.http=transport or requests.Session()
    def _request(self,method,path,**kwargs):
        from urllib.parse import quote
        token=self.credential.get_token('499b84ac-1321-427f-aa17-267ca6975798/.default').token
        url='https://dev.azure.com/'+quote(self.settings.boards_org,safe='')+'/'+quote(self.settings.boards_project,safe='')+'/_apis/'+path
        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json-patch+json' if method=='POST' and 'workitems/$' in path else 'application/json'}
        response=self.http.request(method,url,headers=headers,timeout=20,**kwargs)
        response.raise_for_status()
        return response.json() if response.content else None
    def ensure_case(self,rid,record,links,*,allow_create=False):
        # A project custom string field is required and must be searchable. No PAT.
        field=self.settings.boards_marker
        import re,html
        if not re.fullmatch(r'Custom\.[A-Za-z0-9]+',field): raise Unavailable('Boards idempotency field required')
        marker=str(rid)
        if not re.fullmatch(r'[0-9a-fA-F-]{36}',marker): raise Invalid('Invalid support reference')
        wiql={"query": "SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project AND ["+field+"] = '"+marker+"'"}
        found=self._request('POST','wit/wiql?api-version=7.1',json=wiql)['workItems']
        if found: return found[0]['id']
        if not allow_create: raise Unavailable('Delivery outcome requires reconciliation; no duplicate create')
        description='<p>'+html.escape(record['Message'])+'</p>'
        description+='<p>Reply to: '+html.escape(record['Email'])+'</p>'
        description+='<p>Category: '+html.escape(record['Category'])+'</p>'
        if record.get('ErrorReference'): description+='<p>Error reference: '+html.escape(record['ErrorReference'])+'</p>'
        for link in links: description+='<p>Released attachment: '+html.escape(link)+'</p>'
        patch=[{'op':'add','path':'/fields/System.Title','value':record['Subject']},
               {'op':'add','path':'/fields/System.Description','value':description},
               {'op':'add','path':'/fields/'+field,'value':marker}]
        from urllib.parse import quote
        return self._request('POST','wit/workitems/$'+quote(self.settings.boards_type,safe='')+'?api-version=7.1',json=patch)['id']
    def delete_case(self,bid):
        self._request('DELETE','wit/workitems/'+str(int(bid))+'?destroy=true&api-version=7.1')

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
