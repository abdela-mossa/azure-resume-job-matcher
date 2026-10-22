"""Isolated reconciliation fixtures; SQL assertions are not live SQL verification."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import Mock,patch
import os
import unittest
from emerald.support_states import reconcile,state_updates
from emerald.repository import SqlRepository
from emerald.errors import Unavailable

T=datetime(2026,1,1,tzinfo=timezone.utc)
COLUMNS=('State','BoardRevision','ClosedAt','ValidClosedAt','BoardStateChangedAt',
 'GmailReplyConfirmedAt','HandlingCompletedAt','ReplyEvidenceRecordedAt',
 'ReconciliationRequired','PrematureClosure','HistoryIssue','RetentionHold','DeletionStartedAt')

def case(**overrides):
    result=dict.fromkeys(COLUMNS)
    result.update(State='New',BoardRevision=0,ReconciliationRequired=False,PrematureClosure=False,
                  HistoryIssue=False,RetentionHold=False)
    result.update(overrides)
    return result

class ReconciliationTests(unittest.TestCase):
    def test_premature_closure_then_evidence_cannot_validate_old_event(self):
        first,eligible=reconcile(case(),'Closed',1,T)
        self.assertFalse(eligible)
        self.assertEqual(first['ClosedAt'],T)
        self.assertEqual(first['State'],'In progress')
        self.assertTrue(first['ReconciliationRequired'])
        first.update(GmailReplyConfirmedAt=T-timedelta(hours=2),HandlingCompletedAt=T-timedelta(hours=1),
                     ReplyEvidenceRecordedAt=T+timedelta(hours=1))
        old,eligible=reconcile(first,'Closed',1,T)
        self.assertFalse(eligible)
        self.assertEqual(old['State'],'In progress')
        valid,eligible=reconcile(first,'Closed',2,T+timedelta(hours=2))
        self.assertTrue(eligible)
        self.assertEqual(valid['State'],'Closed')
        self.assertEqual(valid['ClosedAt'],T)
        self.assertEqual(valid['ValidClosedAt'],T+timedelta(hours=2))
        self.assertFalse(valid['ReconciliationRequired'])

    def test_late_arriving_old_closure_cannot_use_later_recording(self):
        current=case(GmailReplyConfirmedAt=T,HandlingCompletedAt=T,ReplyEvidenceRecordedAt=T+timedelta(days=1))
        result,eligible=reconcile(current,'Closed',2,T+timedelta(hours=1))
        self.assertFalse(eligible)
        self.assertTrue(result['PrematureClosure'])

    def test_each_evidence_component_required_and_cannot_be_future_to_event(self):
        complete=case(GmailReplyConfirmedAt=T,HandlingCompletedAt=T,ReplyEvidenceRecordedAt=T)
        for name in ('GmailReplyConfirmedAt','HandlingCompletedAt','ReplyEvidenceRecordedAt'):
            for value in (None,T+timedelta(seconds=1)):
                result,eligible=reconcile({**complete,name:value},'Closed',2,T)
                self.assertFalse(eligible)
                self.assertEqual(result['State'],'In progress')

    def test_reopen_keeps_deadline_and_requires_new_linked_case(self):
        current=case(State='Closed',BoardRevision=2,ClosedAt=T,ValidClosedAt=T,BoardStateChangedAt=T)
        result,_=reconcile(current,'In progress',3,T+timedelta(days=1))
        self.assertEqual(result['ClosedAt'],T)
        self.assertTrue(result['RetentionHold'])
        self.assertTrue(result['ReconciliationRequired'])

    def test_unseen_older_and_conflicting_closures_preserve_earliest_deadline(self):
        current=case(State='Waiting for requester',BoardRevision=5,ClosedAt=T+timedelta(days=2),BoardStateChangedAt=T+timedelta(days=3))
        for revision,conflict in ((2,False),(5,True),(6,True)):
            result,eligible=reconcile(current,'Closed',revision,T,conflict=conflict)
            self.assertFalse(eligible)
            self.assertEqual(result['State'],'Waiting for requester')
            self.assertEqual(result['ClosedAt'],T)
            self.assertTrue(result['HistoryIssue'])
            self.assertEqual(result['BoardRevision'],max(5,revision))

    def test_conflicting_closed_revision_requires_review_without_resetting_retention(self):
        current=case(State='Closed',BoardRevision=4,ClosedAt=T,ValidClosedAt=T,
                     BoardStateChangedAt=T)
        result,eligible=reconcile(current,'In progress',4,T,conflict=True)
        self.assertFalse(eligible)
        self.assertEqual(result['State'],'In progress')
        self.assertEqual(result['ClosedAt'],T)
        self.assertTrue(result['ReconciliationRequired'])

    def test_late_older_closure_shortens_deadline_in_either_serial_order(self):
        for events in (((2,T+timedelta(days=1)),(1,T)),((1,T),(2,T+timedelta(days=1)))):
            current=case()
            for revision,when in events:
                current,_=reconcile(current,'Closed',revision,when)
            self.assertEqual(current['ClosedAt'],T)
            self.assertEqual(current['BoardRevision'],2)
            self.assertTrue(current['ReconciliationRequired'])

    def test_backwards_time_does_not_overwrite_stage(self):
        result,_=reconcile(case(State='In progress',BoardRevision=2,BoardStateChangedAt=T+timedelta(days=1)), 'Closed',3,T)
        self.assertEqual(result['ClosedAt'],T)
        self.assertEqual(result['State'],'In progress')
        self.assertTrue(result['HistoryIssue'])

    def test_deleting_case_never_resurrected(self):
        current=case(State='Closed',BoardRevision=2,ClosedAt=T,DeletionStartedAt=T+timedelta(days=27))
        result,eligible=reconcile(current,'In progress',3,T+timedelta(days=28))
        self.assertEqual(result,current)
        self.assertFalse(eligible)

    def test_delivery_sort_duplicates_and_source_policy(self):
        raw={'revision':2,'state':'Resolved','changed_at':T.isoformat()}
        found=state_updates([raw,{**raw,'revision':1},raw],{})
        self.assertEqual([x['revision'] for x in found],[1,2,2])
        self.assertTrue(all(x['state']=='In progress' for x in found))

class SqlContractTests(unittest.TestCase):
    def repository(self,current=None,hashes=()):
        connection=Mock(); cursor=connection.cursor.return_value
        cursor.fetchone.return_value=tuple((current or case())[name] for name in COLUMNS)
        cursor.fetchall.return_value=[(value,) for value in hashes]
        return SqlRepository(lambda:connection),connection,cursor

    def test_premature_event_commits_receipt_and_flag_under_parent_lock(self):
        repo,connection,cursor=self.repository()
        self.assertEqual(repo.support_state('case','Closed',1,T),'reconciliation')
        commands=str(cursor.execute.call_args_list)
        self.assertIn('WITH(UPDLOCK,HOLDLOCK)',commands)
        self.assertIn('INSERT dbo.SupportStateEvents',commands)
        update=cursor.execute.call_args.args
        self.assertEqual(update[1][0],'In progress')
        self.assertEqual(update[1][2],T)
        self.assertTrue(update[1][5])
        connection.commit.assert_called_once()

    def test_duplicate_does_not_recompute_or_rewrite_evidence(self):
        import hashlib
        from emerald.repository import payload
        digest=hashlib.sha256(payload(['Closed','Closed',T.isoformat()]).encode()).hexdigest()
        repo,connection,cursor=self.repository(hashes=[digest])
        self.assertEqual(repo.support_state('case','Closed',1,T),'duplicate')
        self.assertNotIn('INSERT',str(cursor.execute.call_args_list))
        self.assertNotIn('UPDATE',str(cursor.execute.call_args_list))
        connection.commit.assert_called_once()

    def test_conflicting_duplicate_is_retained_and_flagged(self):
        repo,connection,cursor=self.repository(
            case(State='Closed',BoardRevision=1,ClosedAt=T,BoardStateChangedAt=T),hashes=['other-event'])
        self.assertEqual(repo.support_state('case','In progress',1,T),'reconciliation')
        self.assertIn('INSERT dbo.SupportStateEvents',str(cursor.execute.call_args_list))
        self.assertEqual(cursor.execute.call_args.args[1][0],'In progress')
        self.assertEqual(cursor.execute.call_args.args[1][2],T)

    def test_failed_commit_rolls_back_event_and_state_together(self):
        repo,connection,cursor=self.repository()
        connection.commit.side_effect=RuntimeError('isolated SQL failure')
        with self.assertRaises(RuntimeError): repo.support_state('case','Closed',1,T)
        connection.rollback.assert_called_once()
        connection.close.assert_called_once()

    def test_deleted_case_is_not_recreated(self):
        repo,connection,cursor=self.repository(); cursor.fetchone.return_value=None
        self.assertEqual(repo.support_state('case','Closed',1,T),'missing')
        self.assertNotIn('INSERT',str(cursor.execute.call_args_list))

    def test_poll_watermark_is_separate_from_latest_applied_state(self):
        repo,connection,cursor=self.repository()
        cursor.description=[]; cursor.fetchall.return_value=[]
        repo.cases_to_sync(); repo.synced_revision('case',4)
        commands=str(cursor.execute.call_args_list)
        self.assertIn('BoardHistoryRevision AS BoardRevision',commands)
        self.assertIn('SET BoardHistoryRevision=?',commands)
        self.assertNotIn('SET BoardRevision=?',commands)

    def test_migration_procedure_and_cleanup_contract(self):
        sql=Path('sql/008_support_reconciliation.sql').read_text(encoding='utf-8')
        for required in ('ON DELETE CASCADE','PRIMARY KEY(RequestId,BoardRevision,EventHash)',
                         'CREATE OR ALTER PROCEDURE dbo.RecordSupportReplyEvidence',
                         'WITH(UPDLOCK,HOLDLOCK)','COALESCE(@recorded,SYSUTCDATETIME())',
                         'DENY EXECUTE','@OperatorVerifiedEvidence bit=0','DeletionStartedAt IS NULL'):
            self.assertIn(required,sql)
        procedure=sql.split('CREATE OR ALTER PROCEDURE')[1]
        self.assertNotIn('ClosedAt=',procedure)
        self.assertNotIn('State=',procedure)
        repo,connection,cursor=self.repository(); repo.prepare_cleanup()
        cleanup=str(cursor.execute.call_args_list)
        self.assertIn('DATEADD(day,-27',cleanup)
        self.assertNotIn('ReconciliationRequired',cleanup)
        self.assertNotIn('ValidClosedAt',cleanup)

class WorkerTests(unittest.TestCase):
    def test_unmapped_event_cannot_hide_later_known_closure_or_block_other_cases(self):
        from test_backend import WorkflowTests
        helper=WorkflowTests(); backend=helper.backend()
        backend.rules={'boards_state_map':{'Closed':'Closed'}}
        helper.repo.cases_to_sync.return_value=[{'RequestId':'a','BoardItemId':1,'BoardRevision':0},
                                               {'RequestId':'b','BoardItemId':2,'BoardRevision':0}]
        helper.boards.state_changes.side_effect=[([
            {'revision':1,'state':'Unconfirmed','changed_at':T.isoformat()},
            {'revision':2,'state':'Closed','changed_at':T.isoformat()}],2),
            ([{'revision':1,'state':'Closed','changed_at':T.isoformat()}],1)]
        helper.repo.support_state.return_value='reconciliation'
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'true'}):
            with self.assertRaises(Unavailable): backend.sync_support()
        self.assertEqual(helper.repo.support_state.call_count,2)
        helper.repo.synced_revision.assert_called_once_with('b',1)
        helper.repo.flag_support_reconciliation.assert_called_with('a')

    def test_write_failure_does_not_ack_history_or_block_next_case(self):
        from test_backend import WorkflowTests
        helper=WorkflowTests(); backend=helper.backend()
        backend.rules={'boards_state_map':{'Closed':'Closed'}}
        helper.repo.cases_to_sync.return_value=[{'RequestId':'a','BoardItemId':1,'BoardRevision':0},
                                               {'RequestId':'b','BoardItemId':2,'BoardRevision':0}]
        helper.boards.state_changes.return_value=([{'revision':1,'state':'Closed','changed_at':T.isoformat()}],1)
        helper.repo.support_state.side_effect=[RuntimeError('isolated SQL failure'),'applied']
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'true'}):
            with self.assertRaises(Unavailable): backend.sync_support()
        helper.repo.synced_revision.assert_called_once_with('b',1)
        helper.repo.flag_support_reconciliation.assert_called_with('a')

if __name__=='__main__': unittest.main()
