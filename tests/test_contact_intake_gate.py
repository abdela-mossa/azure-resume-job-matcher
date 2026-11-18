"""M5.2 Web intake against the explicitly enabled disposable LocalDB only."""
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
import hashlib
import importlib.util
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import re
from threading import Barrier
import unittest
import uuid
from unittest.mock import Mock, patch

from app import app
from emerald.config import Settings
from emerald.matching import Policy
from emerald.repository import SqlRepository
from emerald.service import Backend

ROOT=Path(__file__).resolve().parents[4]
SUCCESS=b'Your request has been received'
PRIVATE='SYNTHETIC_PRIVATE_M52'


class FaultConnection:
    """Real ODBC connection; change only acknowledgement of receipt commit."""
    def __init__(self, connection, outcome):
        self.inner=connection; self.outcome=outcome; self.receipt=False
    def cursor(self):
        parent=self; cursor=self.inner.cursor()
        class Cursor:
            def execute(self,sql,*args):
                if sql.startswith('INSERT dbo.SupportRequests'): parent.receipt=True
                cursor.execute(sql,*args); return self
            def __getattr__(self,name): return getattr(cursor,name)
        return Cursor()
    def commit(self):
        if self.receipt:
            if self.outcome=='after': self.inner.commit()
            raise TimeoutError(PRIVATE+' commit acknowledgement unavailable')
        return self.inner.commit()
    def __getattr__(self,name): return getattr(self.inner,name)


@unittest.skipUnless(os.environ.get('EMERALD_M52_LOCAL_TESTS')=='1',
                     'Explicit disposable M5.2 SQL route required')
class ContactIntakeSqlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('m52_route',ROOT/'.artifacts/module5-m52-local/local_route.py')
        cls.route=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.route)
        assert cls.route.DATABASE=='EmeraldRSJM_M52_Disposable_20261117'

    def sql(self,statement,*args):
        c=self.route.connect(autocommit=True)
        try:
            cur=c.cursor();cur.execute(statement,*args)
            if cur.description: return [tuple(r) for r in cur.fetchall()]
            return []
        finally: c.close()

    def setUp(self):
        self.reset()
        self.settings=Settings(region='westus2',sql_server='synthetic.database.windows.net',
            sql_database='synthetic',blob_endpoint='https://synthetic.blob.core.windows.net',
            queue_endpoint='https://synthetic.queue.core.windows.net',
            read_endpoint='https://synthetic.cognitiveservices.azure.com',quarantine='',
            queue='synthetic',scan_topic='/synthetic',secret='M52_LOCAL_ONLY_'*4,policy_file='',
            boards_org='synthetic',boards_project='Synthetic',boards_type='Issue',
            boards_marker='Custom.SupportReference',boards_area_path='Synthetic\\Helpdesk',
            released_container='support-released',release_access_ready='true',
            resume_quarantine='resume-quarantine',support_quarantine='support-quarantine')
        self.repo=SqlRepository(self.route.connect)
        self.blobs=Mock();self.blobs.put.side_effect=self.put
        self.backend=Backend(self.settings,self.repo,self.blobs,Mock(),Mock(),Mock(),Policy(),{})
        self.env=patch.dict(os.environ,{'EMERALD_SECRET':self.settings.secret,
            'EMERALD_CONTACT_MODE':'live','EMERALD_BACKEND_ENABLED':'true','EMERALD_SERVING_ENABLED':'true','EMERALD_SUPPORT_ENABLED':'true'})
        self.env.start();self.backend_patch=patch('app.get_backend',return_value=self.backend);self.backend_patch.start()
        self.client=app.test_client()
        page=self.client.get('/contact',base_url='https://localhost')
        self.assertEqual(page.status_code,200)
        self.fields={'csrf_token':re.search(rb'name="csrf_token" value="([^"]+)"',page.data).group(1).decode(),
            'idempotency_key':re.search(rb'name="idempotency_key" value="([^"]+)"',page.data).group(1).decode(),
            'email':'reply@example.invalid','category':'technical','subject':PRIVATE+' subject',
            'message':PRIVATE+' message','name':PRIVATE+' name','error_reference':PRIVATE+' reference'}

    def tearDown(self):
        self.backend_patch.stop();self.env.stop();self.reset()

    def reset(self):
        self.sql("IF OBJECT_ID('dbo.M52FailIntent','TR') IS NOT NULL DROP TRIGGER dbo.M52FailIntent;")
        self.sql('ENABLE TRIGGER dbo.PreserveBoardsCreateStart ON dbo.Outbox;')
        self.sql('DELETE dbo.Outbox; DELETE dbo.Uploads; DELETE dbo.SupportStateEvents; DELETE dbo.SupportRequests; DELETE dbo.Sessions; DELETE dbo.UsageCounters;')

    def put(self,name,data,**kwargs):
        now=datetime.now(timezone.utc)
        return dict(name=name,uri=self.settings.blob_endpoint+'/support-quarantine/'+name,
                    etag='"m52"',sha256=hashlib.sha256(data).hexdigest(),size=len(data),
                    created_at=now,scan_deadline=now+timedelta(minutes=10),expires_at=None)

    def post(self,**changes):
        return self.client.post('/contact',base_url='https://localhost',data={**self.fields,**changes})

    def counts(self):
        return self.sql('SELECT (SELECT COUNT(*) FROM dbo.SupportRequests),(SELECT COUNT(*) FROM dbo.Outbox),(SELECT COUNT(*) FROM dbo.Uploads)')[0]

    def accepted(self,response):
        self.assertEqual(response.status_code,200);self.assertIn(SUCCESS,response.data)

    def refused(self,response,status=None):
        self.assertGreaterEqual(response.status_code,400);self.assertNotIn(SUCCESS,response.data)
        if status: self.assertEqual(response.status_code,status)

    def test_valid_receipt_and_reference_only_intent(self):
        self.accepted(self.post());self.assertEqual(self.counts(),(1,1,0))
        rid,payload=self.sql("SELECT CONVERT(varchar(36),s.RequestId),o.Payload FROM dbo.SupportRequests s JOIN dbo.Outbox o ON o.AggregateId=s.RequestId WHERE o.Kind='support'")[0]
        body=json.loads(payload);self.assertEqual(set(body),{'id'})
        self.assertEqual(uuid.UUID(body['id']),uuid.UUID(rid));self.assertNotIn(PRIVATE,payload)

    def test_identical_retry_at_exhausted_quota_reuses_receipt(self):
        self.accepted(self.post())
        self.sql("UPDATE dbo.UsageCounters SET Used=100 WHERE Meter='support-requests'")
        self.accepted(self.post());self.assertEqual(self.counts(),(1,1,0))
        self.assertEqual(self.sql("SELECT Used FROM dbo.UsageCounters WHERE Meter='support-requests'")[0][0],100)

    def test_changed_content_retry_refused(self):
        self.accepted(self.post());self.refused(self.post(message='different synthetic content'),400)
        self.assertEqual(self.counts(),(1,1,0))

    def test_concurrent_identical_submissions_have_one_receipt_and_intent(self):
        barrier=Barrier(2);real=self.repo.support_receipt
        def coordinated(*args): barrier.wait(timeout=20);return real(*args)
        cookies={n:self.client.get_cookie(n).value for n in ('__Host-emerald-session','__Host-emerald-csrf')}
        def submit():
            client=app.test_client()
            for n,v in cookies.items(): client.set_cookie(n,v,domain='localhost',secure=True)
            return client.post('/contact',base_url='https://localhost',data=dict(self.fields))
        with patch.object(self.repo,'support_receipt',side_effect=coordinated):
            with ThreadPoolExecutor(max_workers=2) as pool: responses=list(pool.map(lambda _:submit(),range(2)))
        for response in responses: self.accepted(response)
        self.assertEqual(self.counts(),(1,1,0))

    def test_invalid_fields_make_no_receipt_or_quota_write(self):
        bad=[{'email':'bad'},{'email':'a\x7f@example.invalid'},{'email':'\U0001f600'*125+'@x.invalid'},
             {'subject':' '},{'subject':'x'*161},{'subject':'\U0001f600'*81},
             {'message':' '},{'message':'x'*2001},{'name':'x'*121},
             {'error_reference':'x'*121},{'category':'unapproved'}, {'idempotency_key':'bad'}]
        for change in bad:
            with self.subTest(field=next(iter(change))): self.refused(self.post(**change),400)
        self.assertEqual(self.counts(),(0,0,0))
        self.assertEqual(self.sql('SELECT COUNT(*) FROM dbo.UsageCounters')[0][0],0)

    def test_csrf_mismatch_refused(self):
        self.refused(self.post(csrf_token='wrong'),400);self.assertEqual(self.counts(),(0,0,0))

    def test_invalid_session_refused(self):
        self.client.set_cookie('__Host-emerald-session','invalid',domain='localhost',secure=True)
        self.refused(self.post());self.assertEqual(self.counts(),(0,0,0))

    def test_expired_session_refused(self):
        self.sql("UPDATE dbo.Sessions SET CreatedAt=DATEADD(day,-2,SYSUTCDATETIME()),ExpiresAt=DATEADD(day,-1,SYSUTCDATETIME())")
        self.refused(self.post());self.assertEqual(self.counts(),(0,0,0))

    def test_disabled_support_refused_before_write(self):
        with patch.dict(os.environ,{'EMERALD_SUPPORT_ENABLED':'false'}): self.refused(self.post(),503)
        self.assertEqual(self.counts(),(0,0,0))

    def test_missing_capability_refused_before_write(self):
        self.sql('DISABLE TRIGGER dbo.PreserveBoardsCreateStart ON dbo.Outbox;')
        self.refused(self.post(),503);self.assertEqual(self.counts(),(0,0,0))

    def test_unavailable_capability_probe_refused(self):
        with patch.object(self.repo,'support_schema_ready',side_effect=RuntimeError(PRIVATE)):
            self.refused(self.post(),503)
        self.assertEqual(self.counts(),(0,0,0))

    def test_quota_boundary_accepts_last_and_refuses_new(self):
        self.sql("INSERT dbo.UsageCounters(CounterDate,Meter,Used) VALUES('20000101','support-requests',99)")
        self.accepted(self.post());self.refused(self.post(idempotency_key='new_synthetic_key_123456'),503)
        self.assertEqual(self.counts(),(1,1,0))
        self.assertEqual(self.sql("SELECT Used FROM dbo.UsageCounters WHERE Meter='support-requests'")[0][0],100)

    def test_outbox_insert_fault_rolls_back_request_and_intent(self):
        self.sql("CREATE TRIGGER dbo.M52FailIntent ON dbo.Outbox AFTER INSERT AS THROW 51000,'SYNTHETIC_PRIVATE_M52',1;")
        self.refused(self.post(),503);self.assertEqual(self.counts(),(0,0,0))

    def test_unknown_commit_before_persistence_never_confirms(self):
        self.repo.connect=lambda:FaultConnection(self.route.connect(),'before')
        self.refused(self.post(),503);self.assertEqual(self.counts(),(0,0,0))

    def test_unknown_commit_after_persistence_never_confirms_then_reconciles(self):
        self.repo.connect=lambda:FaultConnection(self.route.connect(),'after')
        self.refused(self.post(),503);self.assertEqual(self.counts(),(1,1,0))
        self.repo.connect=self.route.connect
        self.accepted(self.post());self.assertEqual(self.counts(),(1,1,0))

    def test_attachment_unknown_commit_keeps_accepted_file_and_original_deadline(self):
        self.repo.connect=lambda:FaultConnection(self.route.connect(),'after')
        self.refused(self.post(attachments=(BytesIO(b'\x89PNG\r\n\x1a\nsynthetic'),'private.png')),503)
        self.assertEqual(self.counts(),(1,1,1));self.blobs.delete.assert_not_called()
        self.assertIsNone(self.blobs.put.call_args.kwargs['owner_expires_at'])
        before=self.sql('SELECT CreatedAt,ScanDeadline,ExpiresAt FROM dbo.Uploads')
        self.repo.connect=self.route.connect
        self.accepted(self.post(attachments=(BytesIO(b'\x89PNG\r\n\x1a\nsynthetic'),'renamed.png')))
        self.assertEqual(self.counts(),(1,1,1));self.blobs.put.assert_called_once()
        self.assertEqual(before,self.sql('SELECT CreatedAt,ScanDeadline,ExpiresAt FROM dbo.Uploads'))

    def test_file_contract_rejects_multiple_and_unknown_fields(self):
        png=b'\x89PNG\r\n\x1a\nsynthetic'
        self.refused(self.post(attachments=[(BytesIO(png),'a.png'),(BytesIO(png),'b.png')]),400)
        self.refused(self.post(unknown=(BytesIO(png),'a.png')),400)
        self.assertEqual(self.counts(),(0,0,0));self.blobs.put.assert_not_called()

    def test_file_contract_rejects_mixed_aliases_empty_unsupported_and_oversize(self):
        png=b'\x89PNG\r\n\x1a\nsynthetic'
        self.refused(self.post(attachment=(BytesIO(png),'a.png'),attachments=(BytesIO(png),'b.png')),400)
        for data,name in ((b'','a.png'),(b'PK\x03\x04','a.docx'),(b'x'*(5*1024*1024+1),'a.png')):
            self.refused(self.post(attachments=(BytesIO(data),name)))
        self.assertEqual(self.counts(),(0,0,0));self.blobs.put.assert_not_called()

    def test_text_only_does_not_require_attachment_access(self):
        from dataclasses import replace
        self.backend.settings=replace(self.settings,support_quarantine='',release_access_ready='false')
        self.accepted(self.post())
        self.refused(self.post(idempotency_key='attachment_new_key_123',
                              attachments=(BytesIO(b'\x89PNG\r\n\x1a\nsynthetic'),'a.png')),503)
        self.assertEqual(self.counts(),(1,1,0));self.blobs.put.assert_not_called()

    def test_direct_backend_cannot_bypass_disabled_support(self):
        from emerald.errors import Unavailable
        with patch.dict(os.environ,{'EMERALD_SUPPORT_ENABLED':'false'}):
            with self.assertRaises(Unavailable):
                self.backend.contact(self.client.get_cookie('__Host-emerald-session').value,
                    self.fields['csrf_token'],self.fields['idempotency_key'],self.fields,[])
        self.assertEqual(self.counts(),(0,0,0))

    def test_private_form_and_exception_contents_not_logged_or_enqueued(self):
        self.sql("CREATE TRIGGER dbo.M52FailIntent ON dbo.Outbox AFTER INSERT AS THROW 51000,'SYNTHETIC_EXCEPTION_ONLY_M52',1;")
        with self.assertLogs('emerald.upload',level='WARNING') as captured:
            response=self.post()
        self.refused(response,503)
        self.assertNotIn(PRIVATE,'\n'.join(captured.output))
        self.assertNotIn('SYNTHETIC_EXCEPTION_ONLY_M52','\n'.join(captured.output))
        self.assertNotIn('SYNTHETIC_EXCEPTION_ONLY_M52',str(response.data))
        for record in captured.records:
            event=json.loads(record.getMessage())
            self.assertEqual(set(event),{'correlation_id','stage'})
        self.assertEqual(self.counts(),(0,0,0))


if __name__=='__main__': unittest.main()
