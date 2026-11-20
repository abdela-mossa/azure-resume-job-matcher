"""Local-only outbox stages; real disposable SQL, controlled Boards, no Azure."""
import importlib.util
import os
from pathlib import Path
import re
import traceback
import unittest
from unittest.mock import patch

from tests import test_support_text_only_gate as existing
import azure_functions.function_app as functions
from emerald.errors import Unavailable
from emerald.outbox_diagnostics import outbox_attempt,outbox_stage,outbox_failure,_active

PRIVATE='OD_PRIVATE_EXCEPTION_token_signature_form_contents'


@unittest.skipUnless(os.environ.get('EMERALD_M57_OD_LOCAL')=='1',
                     'Explicit fresh disposable diagnostics SQL opt-in required')
class OutboxStageDiagnostics(existing.TextOnlyDeliveryGate):
    @classmethod
    def setUpClass(cls):
        path=Path(__file__).resolve().parents[1]/'scripts/contact_activation_local/diagnostics/local_route.py'
        spec=importlib.util.spec_from_file_location('outbox_diag_route',path)
        cls.route=importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.route)
        assert cls.route.DATABASE=='EmeraldRSJM_M57_OutboxDiag_Disposable_20261119'

    def entry(self):
        with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'support-text-only'}),patch.object(functions,'get_backend',return_value=self.backend):
            functions.deliver_outbox.build().get_user_function()(None)

    def assert_safe_failure(self,stage,invoke=None):
        invoke=invoke or self.entry
        with self.assertLogs('emerald.outbox',level='WARNING') as logs:
            try:invoke()
            except RuntimeError as exc:
                self.assertEqual(str(exc),'Outbox delivery needs retry or reconciliation')
                self.assertTrue(exc.__suppress_context__)
                complete=''.join(traceback.format_exception(exc))
            else:self.fail('Expected existing failed invocation contract')
        self.assertEqual(len(logs.records),1)
        record=logs.records[0]
        self.assertRegex(record.getMessage(),r'^outbox_failure stage='+stage+r' reference=[0-9a-f-]{36}$')
        self.assertFalse(record.exc_info);self.assertIsNone(record.stack_info)
        for value in (PRIVATE,self.fields['message'],self.fields['email'],self.rid):
            self.assertNotIn(value,complete+str(logs.output))
        self.assertEqual(self.queue.mock_calls,[]);self.assertEqual(self.blobs.mock_calls,[])
        self.assertIsNone(_active.get())
        return record.getMessage()

    def assert_unclaimed(self,before):
        self.assertEqual(self.row(),before)
        self.assertEqual(self.transport.creates,0)
        self.assertIsNone(self.sql('SELECT BoardItemId FROM dbo.SupportRequests WHERE RequestId=?',self.rid)[0][0])

    def test_stage_od01_composition_failure_has_no_claim(self):
        before=self.row()
        def invoke():
            with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'support-text-only'}),patch.object(functions,'get_backend',side_effect=Unavailable(PRIVATE)):
                functions.deliver_outbox.build().get_user_function()(None)
        self.assert_safe_failure('OD01',invoke)
        self.assert_unclaimed(before)

    def test_stage_od02_real_serving_refusal_has_no_claim(self):
        before=self.row()
        self.sql('UPDATE dbo.RecoveryControl SET ServingEnabled=0 WHERE Id=1')
        try:self.assert_safe_failure('OD02')
        finally:self.sql('UPDATE dbo.RecoveryControl SET ServingEnabled=1 WHERE Id=1')
        self.assert_unclaimed(before)

    def test_stage_od03_capability_failure_still_refuses_without_false_acceptance(self):
        before=self.row()
        with patch.object(self.repo,'support_schema_ready',side_effect=Unavailable(PRIVATE)):
            with self.assertLogs('emerald.outbox',level='WARNING') as logs:
                self.entry()  # Existing schema refusal returns no claim; no new exception.
        self.assertEqual(len(logs.records),1)
        self.assertIn('stage=OD03',logs.output[0]);self.assertNotIn(PRIVATE,str(logs.output))
        self.assert_unclaimed(before)

    def test_stage_od02_sql_read_error_has_no_claim(self):
        before=self.row();original=self.repo.query
        def query(sql,*args):
            if sql.startswith('SELECT Id FROM dbo.RecoveryControl'):
                sql="THROW 51098,'"+PRIVATE+"',1; "+sql
            return original(sql,*args)
        with patch.object(self.repo,'query',side_effect=query):self.assert_safe_failure('OD02')
        self.assert_unclaimed(before)

    def test_stage_od03_real_metadata_sql_error_preserves_refusal_behavior(self):
        before=self.row();original=self.repo.query
        def query(sql,*args):
            if "COL_LENGTH('dbo.Outbox','BoardsCreateStartedAt')" in sql:
                sql="THROW 51097,'"+PRIVATE+"',1; "+sql
            return original(sql,*args)
        with patch.object(self.repo,'query',side_effect=query):
            with self.assertLogs('emerald.outbox',level='WARNING') as logs:self.entry()
        self.assertEqual(len(logs.records),1)
        self.assertIn('stage=OD03',logs.output[0]);self.assertNotIn(PRIVATE,str(logs.output))
        self.assert_unclaimed(before)

    def test_stage_od04_real_sql_failure_rolls_back_claim(self):
        before=self.row();original=self.repo.query
        def query(sql,*args):
            if sql.startswith('DECLARE @claimed TABLE'):
                marker='; SELECT * FROM @claimed'
                self.assertIn(marker,sql)
                sql=sql.replace(marker,"; THROW 51099,'"+PRIVATE+"',1"+marker)
            return original(sql,*args)
        with patch.object(self.repo,'query',side_effect=query):self.assert_safe_failure('OD04')
        self.assert_unclaimed(before)

    def test_stage_od05_preserves_first_delivery_error_and_one_way_latch(self):
        self.transport.mode='timeout-before'
        self.assert_safe_failure('OD05')
        row=self.row();self.assertEqual(row['Attempts'],1)
        self.assertIsNotNone(row['BoardsCreateStartedAt']);self.assertIsNone(row['CompletedAt'])
        self.assertEqual(self.transport.creates,1)

    def test_stage_od06_ack_failure_does_not_claim_success(self):
        with patch.object(self.repo,'ack_outbox',side_effect=Unavailable(PRIVATE)):
            self.assert_safe_failure('OD06')
        self.assertIsNone(self.row()['CompletedAt']);self.assertEqual(self.transport.creates,1)
        self.assertEqual(self.sql('SELECT BoardItemId FROM dbo.SupportRequests WHERE RequestId=?',self.rid)[0][0],101)

    def test_stage_od00_invalid_mode_is_safe_without_backend(self):
        def invoke():
            with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':PRIVATE}),patch.object(functions,'get_backend') as factory:
                try:functions.deliver_outbox.build().get_user_function()(None)
                finally:factory.assert_not_called()
        self.assert_safe_failure('OD00',invoke)

    def test_other_modes_reconciliation_has_its_own_stage(self):
        before=self.row()
        def invoke():
            with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'resume-process-only'}),patch.object(functions,'get_backend',return_value=self.backend):
                functions.deliver_outbox.build().get_user_function()(None)
        with patch.object(self.repo,'reconcile_scans',side_effect=Unavailable(PRIVATE)):
            self.assert_safe_failure('OD07',invoke)
        self.assert_unclaimed(before)

    def test_success_and_disabled_paths_emit_no_failure_diagnostic(self):
        with self.assertNoLogs('emerald.outbox',level='WARNING'):self.entry()
        self.assert_ack();self.assertEqual(self.transport.creates,1)
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'false'}),self.assertNoLogs('emerald.outbox',level='WARNING'):
            self.entry()
        self.assertIsNone(_active.get())

    def test_references_are_independent_and_stages_are_allowlisted(self):
        first=[]
        for _ in range(2):
            with self.assertLogs('emerald.outbox',level='WARNING') as logs:
                with outbox_attempt():
                    outbox_stage('OD04');outbox_failure();outbox_stage('OD03');outbox_failure()
            self.assertEqual(len(logs.records),1)
            self.assertIn('stage=OD04',logs.output[0])
            first.append(re.search(r'reference=([0-9a-f-]{36})',logs.output[0]).group(1))
        self.assertNotEqual(*first)
        with self.assertRaises(ValueError):outbox_stage(PRIVATE)
        self.assertIsNone(_active.get())


if __name__=='__main__':unittest.main()
