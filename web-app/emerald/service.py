"""Application orchestration; only real Azure-backed repositories/adapters in runtime."""
from datetime import timedelta
import hashlib
import json
import re
import secrets
import uuid
import time
import logging
import os
from .telemetry import measurement
from .upload_diagnostics import upload_attempt, upload_stage, upload_failure
from .schema_compat import require_support_schema
from .documents import validate_document,validate_upload
from .errors import Denied, Invalid, Unavailable, LeaseLost
from .security import SessionTokens, digest, owns, check_csrf, utcnow
from .matching import match_jobs
from .parsing import parse_profile
from .support import validate_support

class AwaitingScan(Unavailable): pass

class Backend:
    def __init__(self,settings,repo,blobs,queue,read,boards,policy,rules):
        self.settings=settings; self.repo=repo; self.blobs=blobs; self.queue=queue
        self.read=read; self.boards=boards; self.policy=policy; self.rules=rules
        self.tokens=SessionTokens(settings.secret)
    def require_serving(self):
        import os
        if os.environ.get('EMERALD_SERVING_ENABLED')!='true' or not self.repo.serving(self.settings.region):
            raise Unavailable('Service is unavailable')
    def require_worker(self):
        import os
        if os.environ.get('EMERALD_WORKERS_ENABLED')!='true' or not self.repo.serving(self.settings.region):
            raise Unavailable('Worker is inactive')
    def job_analytics(self):
        self.require_serving()
        return self.repo.job_analytics()
    def require_component(self,kind):
        if kind=='support': self.settings.validate(kind,schema_check=self.repo.support_schema_ready)
        else: self.settings.validate(kind)
    def session(self,cookie):
        sid=self.tokens.read(cookie)
        row=self.repo.session(digest(sid))
        owns(row,sid)
        return sid,row
    def new_session(self):
        # The database gate is checked by the INSERT itself, not a second
        # standalone serving read. Keep the independent environment gate.
        if os.environ.get('EMERALD_SERVING_ENABLED')!='true':
            raise Unavailable('Service is unavailable')
        sid,cookie=self.tokens.issue(); csrf=secrets.token_urlsafe(32)
        self.repo.create_session(digest(sid),csrf,self.settings.region)
        return cookie,csrf
    def upload(self,cookie,csrf,data,filename):
        with upload_attempt():
            return self._upload(cookie,csrf,data,filename)

    def _upload(self,cookie,csrf,data,filename):
        upload_stage('U01')
        self.require_serving()
        upload_stage('U02')
        sid,session=self.session(cookie)
        upload_stage('U03')
        check_csrf(session['csrf'],csrf)
        upload_stage('U04')
        self.require_component('resume')
        upload_stage('U05')
        validate_upload(data,filename)
        upload_stage('U06')
        self.repo.reserve_quota('resumes',400)
        upload_stage('U07')
        self.repo.reserve_bytes('scanned-bytes',len(data),5_000_000_000)
        extension='.'+filename.rsplit('.',1)[-1].lower()
        upload_stage('U08')
        uid=str(uuid.uuid4()); record=self.blobs.put(uid+extension,data,kind='resume',owner_expires_at=session['expires_at'])
        upload_stage('U09')
        record.update(id=uid,session_hash=digest(sid),kind='resume',extension=extension)
        try: self.repo.create_upload(record)
        except Exception:
            try: self.blobs.delete(record['name'],record['etag'])
            except Exception:
                upload_failure('U10')  # independent lifecycle cleanup still owns orphans
            raise
        return uid
    def status(self,cookie):
        sid,_=self.session(cookie)
        row=self.repo.latest(digest(sid))
        if row:
            owns(row,sid)
            if row['state'] in {'waiting','queued','processing'}:
                from .origin import ResumeOrigin
                try:ResumeOrigin(self.settings.blob_endpoint,self.settings.resume_quarantine).require(row.get('blob_uri'),row['id'])
                except Denied:row=dict(row,state='regional-unavailable',error_reference=None)
        return row
    def results(self,cookie):
        row=self.status(cookie)
        if not row or row['state']!='completed': return row,[]
        sid=self.tokens.read(cookie)
        return row,self.repo.results(str(row['id']),digest(sid))
    def contact(self,cookie,csrf,key,fields,files):
        upload_stage('C01')
        if os.environ.get('EMERALD_SUPPORT_ENABLED')!='true': raise Unavailable('Support delivery is disabled')
        upload_stage('C02'); require_support_schema(self.repo.support_schema_ready)
        self.require_serving()
        sid,session=self.session(cookie); check_csrf(session['csrf'],csrf)
        if not re.fullmatch(r'[A-Za-z0-9_-]{16,100}',key or ''): raise Invalid('Invalid request reference.')
        self.require_component('support')
        upload_stage('C04'); fields=validate_support(fields,files)
        if files and os.environ.get('EMERALD_CONTACT_ATTACHMENTS_ENABLED')!='true':
            raise Invalid('Attachments are currently unavailable.')
        if files:
            upload_stage('C05'); self.require_component('support_attachment')
        fields['_request_hash']=hashlib.sha256(json.dumps({'fields':fields,'files':[{'hash':hashlib.sha256(data).hexdigest(),'extension':name.rsplit('.',1)[-1].lower()} for data,name in files]},sort_keys=True).encode()).hexdigest()
        existing=self.repo.existing_receipt(digest(sid),key,fields['_request_hash'])
        if existing: return existing
        upload_stage('C07'); self.repo.reserve_quota('support-requests',100)
        staged=[]
        for data,name in files:
            self.repo.reserve_bytes('scanned-bytes',len(data),5_000_000_000)
            upload_stage('C08')
            uid=str(uuid.uuid4()); extension='.'+name.rsplit('.',1)[-1].lower()
            record=self.blobs.put(uid+extension,data,kind='support',owner_expires_at=None)
            record.update(id=uid,session_hash=digest(sid),kind='support',extension=extension)
            staged.append(record)
        # An unknown commit can have durably accepted the file. Never delete it
        # here; existing orphan/retention reconciliation owns uncertain custody.
        upload_stage('C09')
        return self.repo.support_receipt(digest(sid),key,fields,staged)
    def process(self,uid):
        self.require_worker()
        self.require_component('resume')
        started=time.monotonic()
        row=self.repo.claim_processing(uid)
        if not row: return False
        if row.get('queued_at'):
            measurement('queue_delay_ms',max(0,int((utcnow()-row['queued_at']).total_seconds()*1000)))
        token=str(row['lease_token'])
        try:
            if row.get('blob_uri'): self.blobs.require_local(row['blob_uri'],row['name'],'quarantine')
            data=self.blobs.read_clean(row['name'],row['etag'])
            if hashlib.sha256(data).hexdigest()!=row['sha256']: raise Denied('File changed')
            info=validate_document(data,'resume'+row['extension'])
            self.repo.reserve_bytes('read-pages',info.get('pages',5),1000)
            text=self.read.extract(data,upload_id=uid,expires_at=row['expires_at'])
            # Job-required terms are exact spellings, not semantic inferences.
            jobs=self.repo.jobs()
            rules=dict(self.rules)
            rules['skill_terms']=dict(rules.get('skill_terms',{}))
            for job in jobs:
                for skill in job.get('required_skills') or []: rules['skill_terms'].setdefault(skill,[])
            profile=parse_profile(text,self.policy,rules,jobs=jobs)
            del text; del data
            matches=match_jobs(profile,jobs,self.policy)
            self.repo.complete(uid,token,profile,matches,no_jobs=not jobs)
            measurement('processing_completed',1)
            measurement('processing_duration_ms',int((time.monotonic()-started)*1000))
            try: self.blobs.delete(row['name'],row['etag'])
            except Exception: measurement('cleanup_failed',1)  # completed record survives; cleanup retries
            return True
        except Exception:
            measurement('processing_failed',1)
            self.repo.fail_processing(uid,token,str(uuid.uuid4()))
            raise
    def transfer(self,item):
        if item['kind']=='support': require_support_schema()
        self.require_worker()
        self.repo.renew_outbox(str(item['id']),str(item['lease_token']))
        reference=str(item['aggregate_id']); body=json.loads(item['payload'])
        if item['kind']=='process': self.queue.send(reference)
        elif item['kind']=='support':
            self.require_component('support')
            record=self.repo.support(reference)
            if not record: return
            if self.repo.pending_attachments(reference): raise AwaitingScan('Security checks pending')
            links=[]; staged=False
            for r in self.repo.released_attachments(reference):
                self.repo.renew_outbox(str(item['id']),str(item['lease_token']))
                self.blobs.require_local(r['BlobUri'],r['BlobName'],'released' if r['IsReleaseCopy'] else 'quarantine')
                if r['IsReleaseCopy']:
                    links.append(self.blobs.publish(r['BlobName'],r['ETag']))  # SQL-confirmed clean copy; ABAC denies untagged copies
                elif not r['HasReleaseCopy']:
                    # Only a SQL-confirmed clean original reaches deep format validation.
                    content=self.blobs.read_clean(r['BlobName'],r['ETag'])
                    validate_document(content,'attachment'+r['Extension'],resume=False)
                    del content
                    self.repo.reserve_bytes('scanned-bytes',r['ContentBytes'],5_000_000_000)
                    copy=self.blobs.release(r['BlobName'],r['ETag'],owner_expires_at=record['ClosedAt']+timedelta(days=30) if record.get('ClosedAt') else None)
                    copy.update(id=str(uuid.uuid4()),session_hash=r['SessionHash'],kind='support',extension=r['Extension'],container_role='released',released_copy=True)
                    self.repo.add_release_copy(r,copy,str(item['id']),str(item['lease_token']))
                    staged=True
            if staged: raise AwaitingScan('Released copies require their own clean scan result')
            if not record['BoardItemId']:
                self.repo.renew_outbox(str(item['id']),str(item['lease_token']))
                bid=self.boards.ensure_case(reference,record,links,allow_create=item['attempt']==1)
                self.repo.set_board_id(reference,bid,str(item['id']),str(item['lease_token']))
        elif item['kind']=='delete-blob':
            if not body.get('blob_uri'): raise Unavailable('Deletion provenance needs reconciliation')
            self.blobs.require_local(body['blob_uri'],body['name'],body.get('container_role','quarantine'))
            if body.get('container_role')=='released': self.blobs.delete_released(body['name'],body['etag'])
            else: self.blobs.delete(body['name'],body['etag'])
        elif item['kind']=='delete-board': self.boards.delete_case(body['board_id'],reference)
        else: raise Invalid('Unknown outbox operation')
    def pump(self):
        self.require_worker()
        self.repo.reconcile_scans()
        failures=0
        for _ in range(10):
            batch=self.repo.claim_outbox(include_support=False)
            if not batch: break
            item=batch[0]; oid=str(item['id']); token=str(item['lease_token'])
            try:
                self.transfer(item); self.repo.ack_outbox(oid,token)
            except AwaitingScan:
                self.repo.defer_outbox(oid,token)
            except LeaseLost:
                # A superseded worker must not acknowledge, reschedule or mutate a new lease.
                measurement('outbox_lease_lost',1); failures+=1
            except Exception:
                try: self.repo.retry_outbox(oid,token)
                except LeaseLost: measurement('outbox_lease_lost',1)
                failures+=1
        if failures: raise Unavailable('Outbox operations require retry or reconciliation')
    def sync_support(self):
        self.require_worker(); self.require_component('boards')
        from .support_states import state_updates
        failures=0
        for case in self.repo.cases_to_sync():
            rid=str(case['RequestId'])
            try:
                changes,last=self.boards.state_changes(case['BoardItemId'],case['BoardRevision'],rid)
                history_failed=False
                for raw in sorted(changes,key=lambda event:event.get('revision')
                                  if isinstance(event,dict) and type(event.get('revision')) is int else 0):
                    try:
                        change=state_updates([raw],self.rules.get('boards_state_map',{}))[0]
                        if self.repo.support_state(rid,**change)=='reconciliation': failures+=1
                    except Exception:
                        # Preserve other known closures/deadlines even if one state is unmapped.
                        history_failed=True
                        failures+=1
                        self.repo.flag_support_reconciliation(rid)
                if not history_failed: self.repo.synced_revision(rid,last)
                else: self.repo.note_sync_attempt(rid)
            except Exception:
                # One unmapped workflow must not block unrelated cases or discard its history.
                failures+=1
                try:
                    self.repo.flag_support_reconciliation(rid)
                    self.repo.note_sync_attempt(rid)
                except Exception: pass
        if failures: raise Unavailable('Some support states require reconciliation')
    def observe(self):
        self.require_worker()
        for name,value in self.repo.operational_counts().items(): measurement(name,int(value))
    def cleanup(self):
        self.require_worker(); self.repo.prepare_cleanup(); self.pump()
        self.read.cleanup()
        # Recover failed staging/SQL writes without deleting accepted records. A
        # database failure aborts reconciliation; there is no deletion on lookup error.
        for record in self.blobs.orphan_candidates(utcnow()-timedelta(hours=24)):
            if not self.repo.has_blob(record['uri'],record['etag']):
                if record['role']=='released': self.blobs.delete_released(record['name'],record['etag'])
                else: self.blobs.delete(record['name'],record['etag'])
