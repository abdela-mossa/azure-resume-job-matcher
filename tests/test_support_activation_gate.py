"""Activation-boundary gate: real disposable SQL, controlled Boards only."""
from datetime import datetime,timedelta
import importlib.util
import os
from pathlib import Path
import unittest
import uuid
from unittest.mock import patch,Mock
from tests.test_support_text_only_gate import TextOnlyDeliveryGate
from emerald.errors import Invalid,Denied,Unavailable
from emerald.final_support import activation_utc


@unittest.skipUnless(os.environ.get('EMERALD_M5_ACTIVATION_LOCAL')=='1','Disposable activation SQL opt-in required')
class ActivationGate(TextOnlyDeliveryGate):
    @classmethod
    def setUpClass(cls):
        p=Path(__file__).resolve().parents[1]/'scripts/contact_activation_local/activation/local_route.py'
        spec=importlib.util.spec_from_file_location('activation_route',p)
        cls.route=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.route)
        assert cls.route.DATABASE=='EmeraldRSJM_M5_Activation_Disposable_20261119'

    def setUp(self):
        super().setUp()
        self.boundary=(datetime.utcnow()-timedelta(seconds=2)).strftime('%Y-%m-%dT%H:%M:%SZ')

    def pump(self):self.backend.pump(accept_from_utc=self.boundary)

    def entry(self):
        import azure_functions.function_app as functions
        with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'support-active-text-only','EMERALD_SUPPORT_ACCEPT_FROM_UTC':self.boundary}),patch.object(functions,'get_backend',return_value=self.backend):
            functions.deliver_outbox.build().get_user_function()(None)

    def test_old_text_uncertain_and_attachments_untouched(self):
        old=[]
        for attached in (False,False,True):
            rid=self.backend.contact(self.cookie,self.csrf,uuid.uuid4().hex,self.fields,[]);old.append(rid)
            if attached:self.attach(rid)
            self.sql('UPDATE dbo.SupportRequests SET CreatedAt=DATEADD(day,-1,SYSUTCDATETIME()) WHERE RequestId=?',rid)
            self.sql('UPDATE dbo.Outbox SET CreatedAt=DATEADD(day,-1,SYSUTCDATETIME()) WHERE AggregateId=?',rid)
        self.sql('UPDATE dbo.Outbox SET BoardsCreateStartedAt=SYSUTCDATETIME(),Attempts=1 WHERE AggregateId=?',old[1])
        before=self.sql('SELECT * FROM dbo.Outbox WHERE AggregateId<>? ORDER BY OutboxId',self.rid)
        requests=self.sql('SELECT * FROM dbo.SupportRequests WHERE RequestId<>? ORDER BY RequestId',self.rid)
        uploads=self.sql('SELECT * FROM dbo.Uploads ORDER BY UploadId')
        self.entry();self.assert_ack()
        self.assertEqual(self.transport.creates,1)
        self.assertEqual(before,self.sql('SELECT * FROM dbo.Outbox WHERE AggregateId<>? ORDER BY OutboxId',self.rid))
        self.assertEqual(requests,self.sql('SELECT * FROM dbo.SupportRequests WHERE RequestId<>? ORDER BY RequestId',self.rid))
        self.assertEqual(uploads,self.sql('SELECT * FROM dbo.Uploads ORDER BY UploadId'))

    def test_each_timestamp_must_meet_boundary(self):
        for table,key in [('dbo.SupportRequests','RequestId'),('dbo.Outbox','AggregateId')]:
            with self.subTest(table=table):
                self.sql('UPDATE '+table+' SET CreatedAt=DATEADD(day,-1,SYSUTCDATETIME()) WHERE '+key+'=?',self.rid)
                before=self.row();self.pump();self.assertEqual(self.row(),before)
                self.sql('UPDATE '+table+' SET CreatedAt=SYSUTCDATETIME() WHERE '+key+'=?',self.rid)
        self.assertEqual(self.transport.creates,0)

    def test_equal_boundary_eligible_and_future_boundary_claims_nothing(self):
        before=self.row()
        self.backend.pump(accept_from_utc='2099-01-01T00:00:00Z');self.assertEqual(before,self.row())
        for table,key in [('dbo.SupportRequests','RequestId'),('dbo.Outbox','AggregateId')]:
            self.sql('UPDATE '+table+' SET CreatedAt=? WHERE '+key+'=?',activation_utc(self.boundary),self.rid)
        self.pump();self.assert_ack()

    def test_missing_or_malformed_boundary_cannot_compose_or_claim(self):
        import azure_functions.function_app as functions
        for value in ('','invalid','2026-11-19T12:00:00','2026-11-19T12:00:00+00:00','2026-99-19T12:00:00Z'):
            with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'support-active-text-only','EMERALD_SUPPORT_ACCEPT_FROM_UTC':value}),patch.object(functions,'get_backend') as factory:
                with self.assertRaises(RuntimeError):functions.deliver_outbox.build().get_user_function()(None)
                factory.assert_not_called()
            with self.assertRaises(Invalid):self.repo.claim_outbox(include_support=True,accept_from_utc=value)
        self.assertEqual(self.row()['Attempts'],0)

    def test_activation_rejects_conflicting_scopes(self):
        for kw in ({'final_request_id':self.rid},{'resume_only':True},{'support_only':True}):
            with self.assertRaises(Invalid):self.backend.pump(accept_from_utc=self.boundary,**kw)
            with self.assertRaises(Invalid):self.repo.claim_outbox(include_support=True,accept_from_utc=self.boundary,**kw)

    def test_date_rechecked_before_transfer_and_at_atomic_latch(self):
        item=self.repo.claim_outbox(include_support=True,accept_from_utc=self.boundary)[0]
        self.sql('UPDATE dbo.SupportRequests SET CreatedAt=DATEADD(day,-1,SYSUTCDATETIME()) WHERE RequestId=?',self.rid)
        with self.assertRaises(Denied):self.backend.transfer(item,accept_from_utc=self.boundary)
        self.assertFalse(self.repo.begin_board_create(str(item['id']),str(item['lease_token']),self.rid,accept_from_utc=self.boundary))
        self.assertIsNone(self.row()['BoardsCreateStartedAt']);self.assertEqual(self.transport.creates,0)

    def test_late_scope_change_before_http_create_stops_safely(self):
        with patch.object(self.repo,'active_support_handoff',side_effect=[True,False]):
            with self.assertRaises(Unavailable):self.pump()
        self.assertEqual(self.transport.creates,0);self.assertIsNone(self.row()['CompletedAt'])

    def test_multiple_new_requests_are_delivered_not_only_selected_uuid(self):
        p=Path(__file__).resolve().parents[1]/'scripts/contact_activation_local/fake_boards.py'
        spec=importlib.util.spec_from_file_location('activation_boards_double',p)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        transport=module.BoardsTransport(lambda *a,**kw:None);self.boards.http=transport
        second=self.backend.contact(self.cookie,self.csrf,uuid.uuid4().hex,self.fields,[])
        with patch.dict(os.environ,{'EMERALD_SUPPORT_REQUEST_ID':'unrelated-old-value'}):self.entry()
        self.assertEqual(len(transport.issues),2)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM dbo.Outbox WHERE Kind='support' AND CompletedAt IS NOT NULL")[0][0],2)
        self.pump();self.assertEqual(len(transport.issues),2)
        self.assertEqual({x['fields']['Custom.SupportReference'] for x in transport.issues},{self.rid,second})

    def test_cutover_does_not_advance_with_wall_clock_or_new_invocation(self):
        self.sql('UPDATE dbo.Outbox SET CreatedAt=DATEADD(day,-1,SYSUTCDATETIME()) WHERE AggregateId=?',self.rid)
        self.pump();self.pump();self.assertEqual(self.row()['Attempts'],0)
        self.assertEqual(self.transport.creates,0)


if __name__=='__main__':unittest.main()
