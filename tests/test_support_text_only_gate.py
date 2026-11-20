"""Text-only dispatch isolation; disposable SQL and controlled Boards only."""
import importlib.util
import json
import os
from pathlib import Path
import unittest
import uuid
from unittest.mock import patch, Mock

from tests import test_support_delivery_gate as existing
from emerald.errors import Denied, Unavailable, Invalid


@unittest.skipUnless(os.environ.get('EMERALD_M57_TEXT_LOCAL')=='1',
                     'Explicit fresh disposable SQL opt-in required')
class TextOnlyDeliveryGate(existing.SupportDeliveryGate):
    @classmethod
    def setUpClass(cls):
        path=Path(__file__).resolve().parents[1]/'scripts/contact_activation_local/text/local_route.py'
        spec=importlib.util.spec_from_file_location('m57_text_route',path)
        cls.route=importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.route)
        assert cls.route.DATABASE=='EmeraldRSJM_M57_TextOnly_Disposable_20261118'

    def pump(self):
        self.backend.pump(support_text_only=True)

    def attach(self,rid,state='Pending',expired=True):
        uid=str(uuid.uuid4())
        self.sql("INSERT dbo.Uploads(UploadId,SessionHash,SupportId,Kind,ContentHash,ContentBytes,Extension,BlobUri,ETag,CreatedAt,ScanDeadline,ScanState,State) SELECT ?,SessionHash,RequestId,'support',REPLICATE('a',64),75,'.png',?,'synthetic-etag',DATEADD(minute,-20,SYSUTCDATETIME()),DATEADD(minute,?,SYSUTCDATETIME()),?,? FROM dbo.SupportRequests WHERE RequestId=?",
                 uid,'https://synthetic.blob.core.windows.net/support-quarantine/'+uid+'.png',
                 -1 if expired else 5,state,'completed' if state=='Clean' else 'waiting',rid)
        return uid

    def retained_case(self,state='Pending',expired=True):
        rid=self.backend.contact(self.cookie,self.csrf,uuid.uuid4().hex,self.fields,[])
        self.attach(rid,state,expired)
        return rid

    def test_attachment_and_unrelated_work_are_byte_for_byte_unchanged(self):
        retained=[self.retained_case(state,state!='Clean') for state in ('Pending','Clean','Blocked','TimedOut')]
        for kind in ('process','delete-blob','delete-board'):
            self.sql('INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(?,?,?,?)',str(uuid.uuid4()),kind,str(uuid.uuid4()),'{}')
        # Snapshot all old request/upload/outbox fields, including attempts/latches/leases.
        uploads=self.sql('SELECT * FROM dbo.Uploads ORDER BY UploadId')
        intents=self.sql('SELECT * FROM dbo.Outbox WHERE AggregateId<>? ORDER BY OutboxId',self.rid)
        requests=self.sql('SELECT * FROM dbo.SupportRequests WHERE RequestId<>? ORDER BY RequestId',self.rid)
        with patch.object(self.repo,'reconcile_scans',side_effect=AssertionError('must not reconcile scans')):
            self.pump()
        self.assert_ack()
        self.assertEqual(uploads,self.sql('SELECT * FROM dbo.Uploads ORDER BY UploadId'))
        self.assertEqual(intents,self.sql('SELECT * FROM dbo.Outbox WHERE AggregateId<>? ORDER BY OutboxId',self.rid))
        self.assertEqual(requests,self.sql('SELECT * FROM dbo.SupportRequests WHERE RequestId<>? ORDER BY RequestId',self.rid))
        self.assertEqual(self.transport.creates,1)
        self.assertEqual(self.transport.issues[0]['fields']['Custom.SupportReference'],self.rid)
        self.assertEqual(self.sql('SELECT COUNT(*) FROM dbo.Uploads WHERE SupportId=?',self.rid)[0][0],0)
        self.assertEqual(self.blobs.mock_calls,[])
        self.assertEqual(self.queue.mock_calls,[])
        self.assertEqual(len(retained),4)

    def test_attachment_appearing_after_claim_stops_before_lease_renewal(self):
        item=self.repo.claim_outbox(include_support=True,support_text_only=True)[0]
        self.attach(self.rid)
        before=self.row()
        with self.assertRaises(Denied):self.backend.transfer(item,support_text_only=True)
        self.assertEqual(self.row(),before)
        self.assertEqual(self.transport.creates,0)
        self.assertEqual(self.blobs.mock_calls,[])

    def test_atomic_create_latch_refuses_any_attachment(self):
        item=self.repo.claim_outbox(include_support=True,support_text_only=True)[0]
        self.attach(self.rid,'Clean',False)
        self.assertFalse(self.repo.begin_board_create(str(item['id']),str(item['lease_token']),self.rid,text_only=True))
        self.assertIsNone(self.row()['BoardsCreateStartedAt'])

    def test_late_attachment_check_stops_before_http_create(self):
        # First guard is clear; the next pre-HTTP lease callback sees attached work.
        with patch.object(self.repo,'has_support_attachments',side_effect=[False,True]):
            with self.assertRaises(Unavailable):self.pump()
        self.assertEqual(self.transport.creates,0)
        self.assertIsNone(self.row()['CompletedAt'])

    def test_text_mode_requires_schema_and_refuses_conflicting_scopes(self):
        before=self.row()
        with patch.object(self.repo,'support_schema_ready',return_value=False):
            self.assertEqual(self.repo.claim_outbox(include_support=True,support_text_only=True),[])
        self.assertEqual(self.row(),before)
        for scope in ('resume_only','support_only'):
            with self.assertRaises(Invalid):self.backend.pump(support_text_only=True,**{scope:True})
            with self.assertRaises(Invalid):self.repo.claim_outbox(support_text_only=True,**{scope:True})
            with self.assertRaises(Invalid):self.backend.transfer({'kind':'support'},support_text_only=True,**{scope:True})
        with self.assertRaises(Denied):self.backend.transfer({'kind':'delete-board'},support_text_only=True)

    def test_entrypoint_routes_only_explicit_text_mode(self):
        import azure_functions.function_app as functions
        backend=Mock()
        with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'support-text-only'}),patch.object(functions,'get_backend',return_value=backend):
            functions.deliver_outbox.build().get_user_function()(None)
        backend.pump.assert_called_once_with(support_text_only=True)

    def test_uncertain_latch_commit_sends_no_post_and_cannot_reset(self):
        # Preserve the inherited check, forwarding the new text-only keyword.
        original=self.repo.begin_board_create
        def unknown(*args,**kwargs):
            original(*args,**kwargs)
            raise RuntimeError('synthetic lost commit acknowledgement')
        with patch.object(self.repo,'begin_board_create',side_effect=unknown):
            with self.assertRaises(Unavailable):self.pump()
        self.assertIsNotNone(self.row()['BoardsCreateStartedAt']); self.due()
        with self.assertRaises(Unavailable):self.pump()
        self.assertEqual(self.transport.creates,0)
        with self.assertRaises(Exception):
            self.sql('UPDATE dbo.Outbox SET BoardsCreateStartedAt=NULL WHERE AggregateId=?',self.rid)
        self.assertIsNotNone(self.row()['BoardsCreateStartedAt'])


if __name__=='__main__':unittest.main()
