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
from .outbox_diagnostics import outbox_stage,outbox_failure
from .schema_compat import require_support_schema
from .documents import validate_document,validate_upload
from .errors import Denied, Invalid, Unavailable, LeaseLost
from .security import SessionTokens, digest, owns, check_csrf, utcnow
from .matching import match_jobs
from .parsing import parse_profile
from .support import validate_support, CaseDelivery, PrivateAttachment

class AwaitingScan(Unavailable): pass
class SupportDeliveryDisabled(Unavailable): pass

def require_support_delivery():
    if os.environ.get('EMERALD_SUPPORT_ENABLED')!='true':
        raise SupportDeliveryDisabled('Support delivery is disabled')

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
        if kind=='support':
            self.settings.validate(kind,schema_check=self.repo.support_schema_ready)
        else:
            self.settings.validate(kind)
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
        if row: owns(row,sid)
        return row
    def results(self,cookie):
        row=self.status(cookie)
        if not row or row['state']!='completed': return row,[]
        sid=self.tokens.read(cookie)
        return row,self.repo.results(str(row['id']),digest(sid))
    def contact(self,cookie,csrf,key,fields,files):
        upload_stage('C01'); require_support_delivery()
        upload_stage('C02'); require_support_schema(self.repo.support_schema_ready)
        self.require_serving()
        upload_stage('C03')
        sid,session=self.session(cookie); check_csrf(session['csrf'],csrf)
        if not re.fullmatch(r'[A-Za-z0-9_-]{16,100}',key or ''): raise Invalid('Invalid request reference.')
        self.require_component('support')
        upload_stage('C04'); fields=validate_support(fields,files)
        if files:
            upload_stage('C05'); self.require_component('support_attachment')
        fields['_request_hash']=hashlib.sha256(json.dumps({'fields':fields,'files':[{'hash':hashlib.sha256(data).hexdigest(),'extension':name.rsplit('.',1)[-1].lower()} for data,name in files]},sort_keys=True).encode()).hexdigest()
        upload_stage('C06')
        existing=self.repo.existing_receipt(digest(sid),key,fields['_request_hash'])
        if existing: return existing
        upload_stage('C07'); self.repo.reserve_quota('support-requests',100)
        attachments=[]
        for data,name in files:
            self.repo.reserve_bytes('scanned-bytes',len(data),5_000_000_000)
            upload_stage('C08')
            uid=str(uuid.uuid4()); extension='.'+name.rsplit('.',1)[-1].lower()
            record=self.blobs.put(uid+extension,data,kind='support',owner_expires_at=None)
            record.update(id=uid,session_hash=digest(sid),kind='support',extension=extension)
            attachments.append(record)
        # Unknown SQL commit outcomes must not cause deletion of accepted files.
        # Existing orphan reconciliation removes unregistered blobs after 24 hours.
        upload_stage('C09')
        return self.repo.support_receipt(digest(sid),key,fields,attachments)

    def support_attachment(self,reference,record,item):
        if not self.repo.has_support_attachments(reference): return None
        self.require_component('support_attachment')
        created=record.get('CreatedAt')
        if not record.get('BoardItemId') and created is not None and created<=utcnow()-timedelta(days=30):
            raise Unavailable('Undelivered attachment retention deadline reached')
        if self.repo.pending_attachments(reference): raise AwaitingScan('Attachment scan pending')
        rows=self.repo.released_attachments(reference)
        originals=[r for r in rows if not r['IsReleaseCopy']]
        if len(originals)!=1: raise Unavailable('Attachment requires reconciliation')
        source=originals[0]
        self.blobs.require_local(source['BlobUri'],source['BlobName'],'quarantine',kind='support')
        if not source['HasReleaseCopy']:
            self.repo.renew_outbox(str(item['id']),str(item['lease_token']))
            data=self.blobs.read_clean(source['BlobName'],source['ETag'],kind='support')
            if hashlib.sha256(data).hexdigest()!=source['ContentHash']:
                raise Denied('Source attachment hash mismatch')
            try: validate_document(data,source['BlobName'],resume=False)
            except Invalid:
                # Mark invalid originals for the existing immediate failed-file cleanup.
                self.repo.reject_support_attachment(str(source['UploadId']),reference,str(item['id']),str(item['lease_token']))
                raise
            self.repo.reserve_bytes('scanned-bytes',len(data),5_000_000_000)
            copied=self.blobs.release(source['BlobName'],source['ETag'],owner_expires_at=(record['ClosedAt']+timedelta(days=30)) if record.get('ClosedAt') else None)
            copied.update(id=str(uuid.uuid4()),session_hash=source['SessionHash'],kind='support',extension=source['Extension'],container_role='released',released_copy=True)
            self.repo.add_release_copy(source,copied,str(item['id']),str(item['lease_token']))
            raise AwaitingScan('Independent released copy scan pending')
        copies=[r for r in rows if r['IsReleaseCopy'] and str(r.get('SourceUploadId'))==str(source['UploadId'])]
        if len(copies)!=1: raise Unavailable('Released attachment requires reconciliation')
        copy=copies[0]
        self.repo.renew_outbox(str(item['id']),str(item['lease_token']))
        if not self.repo.support(reference): raise Unavailable('Support case no longer available')
        self.blobs.require_local(copy['BlobUri'],copy['BlobName'],'released',kind='support')
        self.repo.publish_support_attachment(reference,str(source['UploadId']),str(copy['UploadId']),
            str(item['id']),str(item['lease_token']),
            lambda:self.blobs.publish(copy['BlobName'],copy['ETag']))
        from urllib.parse import urlsplit
        account=urlsplit(self.settings.blob_endpoint).hostname.split('.')[0]
        return PrivateAttachment(account,self.settings.released_container,copy['BlobName'])

    def process(self,uid):
        with upload_attempt() as trace:
            return self._process(uid,trace)

    def _process(self,uid,trace):
        upload_stage('F01')
        self.require_worker()
        self.require_component('resume')
        started=time.monotonic()
        row=self.repo.claim_processing(uid)
        if not row: return False
        if row.get('queued_at'):
            measurement('queue_delay_ms',max(0,int((utcnow()-row['queued_at']).total_seconds()*1000)))
        token=str(row['lease_token'])
        try:
            upload_stage('F02')
            self.blobs.require_local(row.get('blob_uri',''),row['name'],'quarantine')
            data=self.blobs.read_clean(row['name'],row['etag'])
            if hashlib.sha256(data).hexdigest()!=row['sha256']: raise Denied('File changed')
            upload_stage('F03')
            info=validate_document(data,'resume'+row['extension'])
            self.repo.reserve_bytes('read-pages',info.get('pages',5),1000)
            upload_stage('F04')
            text=self.read.extract(data,upload_id=uid,expires_at=row['expires_at'])
            # Job-required terms are exact spellings, not semantic inferences.
            upload_stage('F05')
            jobs=self.repo.jobs()
            rules=dict(self.rules)
            rules['skill_terms']=dict(rules.get('skill_terms',{}))
            for job in jobs:
                for skill in job.get('required_skills') or []: rules['skill_terms'].setdefault(skill,[])
            profile=parse_profile(text,self.policy,rules,jobs=jobs)
            del text; del data
            matches=match_jobs(profile,jobs,self.policy)
            upload_stage('F06')
            self.repo.complete(uid,token,profile,matches,no_jobs=not jobs)
            measurement('processing_completed',1)
            measurement('processing_duration_ms',int((time.monotonic()-started)*1000))
            try: self.blobs.delete(row['name'],row['etag'])
            except Exception: measurement('cleanup_failed',1)  # completed record survives; cleanup retries
            return True
        except Exception:
            measurement('processing_failed',1)
            self.repo.fail_processing(uid,token,trace.reference)
            raise
    def transfer(self,item,*,resume_only=False,support_only=False,support_text_only=False,final_request_id=None,_serving_budget=None,accept_from_utc=None):
        if accept_from_utc is not None:
            from .final_support import activation_utc,ServingReadBudget
            activation_utc(accept_from_utc)
            if final_request_id is not None or resume_only or support_only: raise Invalid('Conflicting outbox scope')
            support_text_only=True
            _serving_budget=_serving_budget or ServingReadBudget()
        if final_request_id is not None:
            from .final_support import request_id,ServingReadBudget
            final_request_id=request_id(final_request_id)
            if resume_only or support_only: raise Invalid('Conflicting outbox scope')
            support_text_only=True
            if str(uuid.UUID(str(item['aggregate_id'])))!=final_request_id: raise Denied('Final request mismatch')
            _serving_budget=_serving_budget or ServingReadBudget()
        if sum((resume_only,support_only,support_text_only))>1: raise Invalid('Conflicting outbox scope')
        if (support_only or support_text_only) and item['kind']!='support':
            raise Denied('Support scope required')
        if resume_only and item['kind']!='process':
            raise Denied('Resume process scope required')
        if item['kind']=='support': require_support_delivery()
        if _serving_budget is not None: _serving_budget.require_worker(self.repo,self.settings.region)
        else: self.require_worker()
        if item['kind']=='support': require_support_delivery()
        if support_text_only and self.repo.has_support_attachments(str(item['aggregate_id'])):
            raise Denied('Text-only support scope required')
        if accept_from_utc is not None and not self.repo.active_support_handoff(str(item['id']),str(item['lease_token']),str(item['aggregate_id']),accept_from_utc):
            raise Denied('Support work is outside activation scope')
        self.repo.renew_outbox(str(item['id']),str(item['lease_token']))
        reference=str(item['aggregate_id']); body=json.loads(item['payload'])
        if item['kind']=='process':
            if resume_only:
                reference=str(uuid.UUID(reference))
                if not isinstance(body,dict) or set(body)!={'id'} or str(uuid.UUID(body['id']))!=reference:
                    raise Denied('Process reference mismatch')
                record=self.repo.process_handoff(str(item['id']),str(item['lease_token']),reference)
                if not record: raise Denied('Process work is no longer eligible')
                self.blobs.require_local(record['blob_uri'],record['name'],'quarantine')
                data=self.blobs.read_clean(record['name'],record['etag'])
                if hashlib.sha256(data).hexdigest()!=record['sha256']: raise Denied('File changed')
                del data
                # The file read may take time: recheck eligibility and the same
                # registered version immediately before the at-least-once send.
                current=self.repo.process_handoff(str(item['id']),str(item['lease_token']),reference)
                if not current or any(current[k]!=record[k] for k in ('blob_uri','name','etag','sha256')):
                    raise Denied('Process work changed before dispatch')
            self.queue.send(reference)
        elif item['kind']=='support':
            reference=str(uuid.UUID(reference))
            if not isinstance(body,dict) or set(body)!={'id'} or str(uuid.UUID(body['id']))!=reference:
                raise Denied('Support reference mismatch')
            self.require_component('support')
            record=self.repo.support(reference)
            if not record: return
            attachment=None if support_text_only else self.support_attachment(reference,record,item)
            if not record['BoardItemId']:
                delivery=CaseDelivery(reference,record['Category'],record['Email'],
                                      record['Subject'],record['Message'],attachment)
                def begin_create():
                    require_support_delivery()
                    if accept_from_utc is not None:
                        return self.repo.begin_board_create(str(item['id']),str(item['lease_token']),reference,text_only=True,accept_from_utc=accept_from_utc)
                    if support_text_only:
                        return self.repo.begin_board_create(str(item['id']),str(item['lease_token']),reference,text_only=True)
                    return self.repo.begin_board_create(str(item['id']),str(item['lease_token']),reference)
                def check_lease():
                    require_support_delivery()
                    if support_text_only and self.repo.has_support_attachments(reference):
                        raise Denied('Text-only support scope required')
                    if accept_from_utc is not None and not self.repo.active_support_handoff(str(item['id']),str(item['lease_token']),reference,accept_from_utc):
                        raise Denied('Support work is outside activation scope')
                    self.repo.renew_outbox(str(item['id']),str(item['lease_token']))
                bid=self.boards.ensure_case(delivery,begin_create=begin_create,check_lease=check_lease)
                require_support_delivery()
                self.repo.set_board_id(reference,bid,str(item['id']),str(item['lease_token']))
        elif item['kind']=='delete-blob':
            if not body.get('blob_uri'): raise Unavailable('Deletion provenance needs reconciliation')
            from .storage_paths import classify_uri
            kind,role,name=classify_uri(self.settings,body['blob_uri'])
            if role!=body.get('container_role','quarantine') or name!=body['name'] or body.get('kind',kind)!=kind: raise Denied('Deletion purpose mismatch')
            self.blobs.require_local(body['blob_uri'],body['name'],role,kind=kind)
            if body.get('container_role')=='released': self.blobs.delete_released(body['name'],body['etag'])
            else: self.blobs.delete(body['name'],body['etag'],kind=kind)
        elif item['kind']=='delete-board': self.boards.delete_case(body['board_id'],reference)
        else: raise Invalid('Unknown outbox operation')
    def pump(self,*,resume_only=False,support_only=False,support_text_only=False,final_request_id=None,accept_from_utc=None):
        serving_budget=None
        if accept_from_utc is not None:
            from .final_support import activation_utc,ServingReadBudget
            activation_utc(accept_from_utc)
            if final_request_id is not None or resume_only or support_only: raise Invalid('Conflicting outbox scope')
            support_text_only=True
            serving_budget=ServingReadBudget()
        if final_request_id is not None:
            from .final_support import request_id,ServingReadBudget
            final_request_id=request_id(final_request_id)
            if resume_only or support_only: raise Invalid('Conflicting outbox scope')
            support_text_only=True
            serving_budget=ServingReadBudget()
        if sum((resume_only,support_only,support_text_only))>1: raise Invalid('Conflicting outbox scope')
        outbox_stage('OD02')
        if serving_budget is not None: serving_budget.require_worker(self.repo,self.settings.region)
        else: self.require_worker()
        if (support_only or support_text_only) and os.environ.get('EMERALD_SUPPORT_ENABLED')!='true': return
        if not support_text_only: outbox_stage('OD07')
        if support_text_only: pass  # Do not reconcile or mutate retained attachment work.
        elif support_only: self.repo.reconcile_scans(support_only=True)
        elif resume_only: self.repo.reconcile_scans(resume_only=True)
        else: self.repo.reconcile_scans()
        failures=0
        for _ in range(1 if final_request_id is not None else 10):
            # Do not claim disabled support: preserve its attempts/latch and let cleanup run.
            outbox_stage('OD03')
            batch=(self.repo.claim_outbox(include_support=True,support_text_only=True,accept_from_utc=accept_from_utc) if accept_from_utc is not None else
                   self.repo.claim_outbox(include_support=True,support_text_only=True,final_request_id=final_request_id) if final_request_id is not None else
                   self.repo.claim_outbox(include_support=True,support_text_only=True) if support_text_only else
                   self.repo.claim_outbox(include_support=True,support_only=True) if support_only else
                   self.repo.claim_outbox(resume_only=True) if resume_only else
                   self.repo.claim_outbox(include_support=os.environ.get('EMERALD_SUPPORT_ENABLED')=='true'))
            if not batch: break
            item=batch[0]; oid=str(item['id']); token=str(item['lease_token'])
            try:
                outbox_stage('OD05')
                if accept_from_utc is not None: self.transfer(item,support_text_only=True,accept_from_utc=accept_from_utc,_serving_budget=serving_budget)
                elif final_request_id is not None: self.transfer(item,support_text_only=True,final_request_id=final_request_id,_serving_budget=serving_budget)
                elif support_text_only: self.transfer(item,support_text_only=True)
                elif support_only: self.transfer(item,support_only=True)
                elif resume_only: self.transfer(item,resume_only=True)
                else: self.transfer(item)
                outbox_stage('OD06')
                if item['kind']=='support': require_support_delivery()
                self.repo.ack_outbox(oid,token)
                if item['kind']=='support':
                    # Correlate durable acknowledgement without logging form contents.
                    logging.getLogger('emerald.support').warning('support_delivery_acknowledged reference=%s outbox=%s',
                        str(uuid.UUID(str(item['aggregate_id']))),str(uuid.UUID(oid)))
            except SupportDeliveryDisabled:
                # Gate may close after claim. Release only our lease, never acknowledge
                # delivery, reset its create latch, or consume the delivery retry budget.
                try: self.repo.defer_outbox(oid,token)
                except LeaseLost: measurement('outbox_lease_lost',1)
            except AwaitingScan:
                self.repo.defer_outbox(oid,token)
            except LeaseLost:
                outbox_failure()
                # A superseded worker must not acknowledge, reschedule or mutate a new lease.
                measurement('outbox_lease_lost',1); failures+=1
            except Exception:
                outbox_failure()
                try: self.repo.retry_outbox(oid,token)
                except LeaseLost: measurement('outbox_lease_lost',1)
                failures+=1
        if failures: raise Unavailable('Outbox operations require retry or reconciliation')
    def sync_support(self):
        self.require_worker(); self.require_component('boards')
        from .support_states import state_updates
        failures=0
        for case in self.repo.cases_to_sync():
            rid=str(uuid.UUID(str(case['RequestId'])))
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
                else: self.blobs.delete(record['name'],record['etag'],kind=record['kind'])
