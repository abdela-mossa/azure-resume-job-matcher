"""Final single-case acceptance: disposable SQL; simulated transient/Boards edges."""
import importlib.util
import json
import os
from pathlib import Path
import traceback
import unittest
import uuid
from unittest.mock import patch, Mock

import pyodbc
from tests.test_support_text_only_gate import TextOnlyDeliveryGate
from emerald.errors import Denied, Invalid, Unavailable

PRIVATE='FINAL_PRIVATE_SQL_TOKEN_FORM_MARKER'


@unittest.skipUnless(os.environ.get('EMERALD_M5_FINAL_LOCAL')=='1','Disposable final SQL opt-in required')
class FinalAcceptanceGate(TextOnlyDeliveryGate):
    @classmethod
    def setUpClass(cls):
        p=Path(__file__).resolve().parents[1]/'scripts/contact_activation_local/final/local_route.py'
        spec=importlib.util.spec_from_file_location('final_local_route',p)
        cls.route=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.route)
        assert cls.route.DATABASE=='EmeraldRSJM_M5_Final_Disposable_20261119'

    def pump(self): self.backend.pump(final_request_id=self.rid)

    def entry(self):
        import azure_functions.function_app as functions
        with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'support-final-only','EMERALD_SUPPORT_REQUEST_ID':self.rid}),patch.object(functions,'get_backend',return_value=self.backend):
            functions.deliver_outbox.build().get_user_function()(None)

    def fault_read(self,states,*,rollback_fails=False,close_fails=False):
        """Real ODBC connections; inject an exception at serving SELECT only."""
        route=self.route; events=[]; parent=self
        class Connection:
            def __init__(self): self.inner=route.connect();self.serving=False
            def cursor(self):
                cursor=self.inner.cursor();connection=self
                class Cursor:
                    def execute(self,sql,*args):
                        if sql.startswith('SELECT Id FROM dbo.RecoveryControl'):
                            connection.serving=True;events.append('select')
                            index=events.count('select')-1
                            if index<len(states) and states[index]:raise pyodbc.OperationalError(states[index],PRIVATE)
                        cursor.execute(sql,*args);return self
                    def __getattr__(self,n):return getattr(cursor,n)
                return Cursor()
            def rollback(self):
                if self.serving:
                    events.append('rollback')
                    if rollback_fails:raise pyodbc.OperationalError('08S01',PRIVATE)
                return self.inner.rollback()
            def close(self):
                self.inner.close()
                if self.serving:
                    events.append('close')
                    if close_fails:raise pyodbc.OperationalError('08S01',PRIVATE)
            def __getattr__(self,n):return getattr(self.inner,n)
        parent.repo.connect=Connection
        return events

    def test_exact_target_skips_older_text_and_every_other_intent(self):
        old=self.backend.contact(self.cookie,self.csrf,uuid.uuid4().hex,self.fields,[])
        self.sql('UPDATE dbo.Outbox SET CreatedAt=DATEADD(day,-1,SYSUTCDATETIME()) WHERE AggregateId=?',old)
        attached=self.retained_case();self.sql("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(NEWID(),'delete-board',NEWID(),'{}')")
        before=self.sql('SELECT * FROM dbo.Outbox WHERE AggregateId<>? ORDER BY OutboxId',self.rid)
        before_requests=self.sql('SELECT * FROM dbo.SupportRequests WHERE RequestId<>? ORDER BY RequestId',self.rid)
        before_uploads=self.sql('SELECT * FROM dbo.Uploads ORDER BY UploadId')
        self.entry();self.assert_ack()
        self.assertEqual(self.transport.creates,1)
        self.assertEqual(before,self.sql('SELECT * FROM dbo.Outbox WHERE AggregateId<>? ORDER BY OutboxId',self.rid))
        self.assertEqual(before_requests,self.sql('SELECT * FROM dbo.SupportRequests WHERE RequestId<>? ORDER BY RequestId',self.rid))
        self.assertEqual(before_uploads,self.sql('SELECT * FROM dbo.Uploads ORDER BY UploadId'))
        self.assertEqual(self.row()['Attempts'],1)
        self.assertEqual(self.transport.issues[0]['fields']['Custom.SupportReference'],self.rid)

    def test_final_entry_rejects_missing_or_invalid_selector_before_composition(self):
        import azure_functions.function_app as functions
        before=self.row()
        for value in ('','not-a-uuid',PRIVATE):
            with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'support-final-only','EMERALD_SUPPORT_REQUEST_ID':value}),patch.object(functions,'get_backend') as factory:
                with self.assertRaises(RuntimeError) as error:functions.deliver_outbox.build().get_user_function()(None)
                factory.assert_not_called()
                self.assertNotIn(PRIVATE,''.join(traceback.format_exception(error.exception)))
        self.assertEqual(before,self.row())

    def test_unknown_target_never_falls_back_to_pending_case(self):
        before=self.row();self.backend.pump(final_request_id=str(uuid.uuid4()))
        self.assertEqual(before,self.row());self.assertEqual(self.transport.creates,0)

    def test_transfer_rechecks_exact_target_before_read_or_write(self):
        item=self.repo.claim_outbox(include_support=True,final_request_id=self.rid)[0]
        before=self.row()
        with patch.object(self.repo,'serving_for_final') as serving:
            with self.assertRaises(Denied):self.backend.transfer(item,final_request_id=str(uuid.uuid4()))
            serving.assert_not_called()
        self.assertEqual(before,self.row());self.assertEqual(self.transport.creates,0)

    def test_target_with_attachment_is_never_claimed(self):
        self.attach(self.rid,'Clean',False);before=self.row();self.entry()
        self.assertEqual(before,self.row());self.assertEqual(self.transport.creates,0)
        self.assertEqual(self.blobs.mock_calls,[])

    def test_one_transient_read_recovers_after_cleanup_on_new_connection(self):
        events=self.fault_read(['08S01'])
        with patch('emerald.final_support.time.sleep') as delay:self.entry()
        delay.assert_called_once_with(5)
        self.assertEqual(events,['select','rollback','close']*3)
        self.assert_ack();self.assertEqual(self.transport.creates,1)

    def test_retry_budget_is_shared_across_od02_and_transfer(self):
        events=self.fault_read(['08S01',None,'HYT00'])
        with patch('emerald.final_support.time.sleep') as delay:
            with self.assertRaises(RuntimeError):self.entry()
        delay.assert_called_once_with(5);self.assertEqual(events.count('select'),3)
        self.assertEqual(self.transport.creates,0);self.assertIsNone(self.row()['BoardsCreateStartedAt'])

    def test_transfer_first_transient_can_use_remaining_single_budget(self):
        events=self.fault_read([None,'HYT01'])
        with patch('emerald.final_support.time.sleep') as delay:self.entry()
        delay.assert_called_once_with(5);self.assertEqual(events.count('select'),3);self.assert_ack()

    def test_exhausted_transient_stops_before_claim(self):
        before=self.row();events=self.fault_read(['40001','40001'])
        with patch('emerald.final_support.time.sleep') as delay:
            with self.assertRaises(RuntimeError):self.entry()
        delay.assert_called_once_with(5);self.assertEqual(events.count('select'),2)
        self.assertEqual(before,self.row());self.assertEqual(self.transport.creates,0)

    def test_nonallowlisted_sql_and_cleanup_uncertainty_are_not_retried(self):
        before=self.row()
        for state,rollback,close in [('42000',False,False),('28000',False,False),('08001',False,False),('08S01',True,False),('08S01',False,True)]:
            with self.subTest(state=state,rollback=rollback,close=close):
                events=self.fault_read([state],rollback_fails=rollback,close_fails=close)
                with patch('emerald.final_support.time.sleep') as delay:
                    with self.assertRaises(RuntimeError):self.entry()
                delay.assert_not_called();self.assertEqual(events.count('select'),1)
        self.repo.connect=self.route.connect;self.assertEqual(before,self.row())

    def test_false_serving_or_disabled_flag_never_retried(self):
        before=self.row();self.sql('UPDATE dbo.RecoveryControl SET ServingEnabled=0 WHERE Id=1')
        try:
            with patch('emerald.final_support.time.sleep') as delay:
                with self.assertRaises(RuntimeError):self.entry()
                delay.assert_not_called()
        finally:self.sql('UPDATE dbo.RecoveryControl SET ServingEnabled=1 WHERE Id=1')
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'false'}),patch('emerald.final_support.time.sleep') as delay:self.entry()
        delay.assert_not_called();self.assertEqual(before,self.row())

    def test_generic_error_is_not_retried_and_has_only_safe_stage_reference(self):
        before=self.row()
        with patch.object(self.repo,'serving_for_final',side_effect=Unavailable(PRIVATE)),patch('emerald.final_support.time.sleep') as delay,self.assertLogs('emerald.outbox',level='WARNING') as logs:
            with self.assertRaises(RuntimeError) as error:self.entry()
        delay.assert_not_called();self.assertEqual(before,self.row())
        self.assertRegex(logs.records[0].getMessage(),r'^outbox_failure stage=OD02 reference=[0-9a-f-]{36}$')
        self.assertNotIn(PRIVATE,str(logs.output)+''.join(traceback.format_exception(error.exception)))

    def test_ack_write_error_is_never_replayed_by_read_retry(self):
        with patch.object(self.repo,'ack_outbox',side_effect=pyodbc.OperationalError('08S01',PRIVATE)) as ack,patch('emerald.final_support.time.sleep') as delay:
            with self.assertRaises(RuntimeError):self.entry()
        ack.assert_called_once();delay.assert_not_called();self.assertEqual(self.transport.creates,1)
        self.assertIsNotNone(self.row()['BoardsCreateStartedAt']);self.assertIsNone(self.row()['CompletedAt'])


if __name__=='__main__':unittest.main()
