"""Isolated operator fixtures; no Azure CLI, live SQL, personal data or public records."""
from datetime import datetime,timezone,timedelta
import hashlib
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import Mock,patch
import unittest

from scripts.operator_common import validate_approval
from scripts.central_proof import private_process_flags,TokenParser,proof_preconditions,exercise
from scripts.early_cleanup import operator_settings,run_deletions
from scripts.export_inventory import collect,GROUPS
from emerald.errors import Denied

UID='00000000-0000-0000-0000-000000000001'
RID='00000000-0000-0000-0000-000000000002'
ENDPOINT='https://fixture.blob.core.windows.net'

class OperatorApprovalTests(unittest.TestCase):
    def test_only_fresh_explicit_abdela_scopes_are_accepted(self):
        now=datetime(2026,10,26,tzinfo=timezone.utc)
        record=dict(approved=True,operator='Abdela',operation='early-cleanup',subscriptionId=UID,operatorObjectId=RID,verifiedUtc=now.isoformat(),expiresUtc=(now+timedelta(minutes=30)).isoformat())
        self.assertEqual(validate_approval(record,'early-cleanup',now=now),record)
        for change in [dict(approved=False),dict(operator='other'),dict(operation='central-proof'),dict(subscriptionId='invalid'),dict(expiresUtc=now.isoformat()),dict(expiresUtc=(now+timedelta(hours=2)).isoformat())]:
            with self.assertRaises(ValueError): validate_approval({**record,**change},'early-cleanup',now=now)

    def test_private_flags_restore_without_opening_listener_or_worker(self):
        with patch.dict(os.environ,dict(EMERALD_SERVING_ENABLED='false',EMERALD_WORKERS_ENABLED='false',EMERALD_SUPPORT_ENABLED='false')):
            with self.assertRaises(RuntimeError):
                with private_process_flags():
                    self.assertEqual(os.environ['EMERALD_SERVING_ENABLED'],'true')
                    self.assertEqual(os.environ['EMERALD_WORKERS_ENABLED'],'false')
                    self.assertEqual(os.environ['EMERALD_SUPPORT_ENABLED'],'false')
                    raise RuntimeError('isolated failure')
            self.assertEqual(os.environ['EMERALD_SERVING_ENABLED'],'false')

    def test_real_form_token_is_parsed_not_invented(self):
        parser=TokenParser(); parser.feed('<input type="hidden" name="csrf_token" value="actual-form-token">')
        self.assertEqual(parser.token,'actual-form-token')
        blank=TokenParser(); blank.feed('<input name="unrelated">'); self.assertIsNone(blank.token)

    def test_proof_refuses_public_open_or_noncentral_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); (root/'app.py').write_text('isolated fixture',encoding='utf-8')
            now=datetime.now(timezone.utc)
            record=dict(region='canadacentral',webAppName='fixture-web',appSha256=hashlib.sha256((root/'app.py').read_bytes()).hexdigest(),proofStartedUtc=(now-timedelta(minutes=1)).isoformat(),proofEndsUtc=(now+timedelta(minutes=15)).isoformat(),**dict.fromkeys(['publicIngressDeniedVerified','operatorScmRestrictedVerified','normalWorkerScanPathVerified','consentedRealResume','earlyErasureApproved','budgetAndCreditVerified'],True))
            with patch.dict(os.environ,dict(EMERALD_REGION='canadacentral',WEBSITE_SITE_NAME='fixture-web',EMERALD_SERVING_ENABLED='true',EMERALD_WORKERS_ENABLED='false',EMERALD_SUPPORT_ENABLED='false')):
                with self.assertRaises(ValueError): proof_preconditions(record,root)
                os.environ['EMERALD_SERVING_ENABLED']='false'; os.environ['EMERALD_REGION']='canadaeast'
                with self.assertRaises(ValueError): proof_preconditions(record,root)

    def test_harness_uses_real_form_and_does_not_mistake_http200_unavailable_for_success(self):
        from emerald.errors import Unavailable
        # Fresh checkouts do not contain the ignored artifact directory.
        (Path.cwd()/'.artifacts').mkdir(exist_ok=True)
        for unavailable in (False,True):
            with self.subTest(unavailable=unavailable), tempfile.TemporaryDirectory(dir=Path.cwd()/'.artifacts') as folder:
                root=Path(folder); resume=root/'owner-fixture.pdf'; resume.write_bytes(b'%PDF-fixture\n%%EOF')
                backend=Mock()
                session={'session_hash':'opaque-owner','csrf':'actual-token'}
                def checked_session(cookie):
                    if cookie!='owned-cookie': raise Denied('No session')
                    return 'sid',session
                backend.session.side_effect=checked_session
                backend.new_session.return_value=('owned-cookie','actual-token')
                backend.status.side_effect=[{'id':UID,'session_hash':'opaque-owner','state':'waiting'}, {'id':UID,'state':'completed'}]
                saved={'id':UID,'state':'completed','result_state':'no-jobs'}
                backend.results.side_effect=[(saved,[]),Unavailable('isolated failure') if unavailable else (saved,[])]
                record={'resumeSha256':hashlib.sha256(resume.read_bytes()).hexdigest(),'proofEndsUtc':(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat()}
                report=root/'private.evidence.json'
                with patch('scripts.central_proof.proof_preconditions'),patch('app.get_backend',return_value=backend),patch('emerald.runtime.get_backend',return_value=backend),patch.dict(os.environ,{'EMERALD_SECRET':'isolated-operator-test-secret-'*3}):
                    if unavailable:
                        with self.assertRaises(ValueError): exercise(record,Path.cwd(),resume,report)
                    else:
                        self.assertEqual(exercise(record,Path.cwd(),resume,report)['resultsState'],'no-jobs')
                self.assertTrue(report.exists())
                self.assertEqual(Path(str(report)+'.completed.json').exists(),not unavailable)
                self.assertNotIn('owned-cookie',report.read_text())

class EarlyCleanupTests(unittest.TestCase):
    def record(self,scope='proof'):
        return dict(scope=scope,uploadId=UID,requestId=RID,sessionHash='opaque-owner',originalBlobEndpoints=[ENDPOINT],earlyErasureApproved=True,workersQuiescedVerified=True,orphanInventoryReviewed=True)

    def repository(self,scope='proof',claim=True):
        repo=Mock()
        task={'OutboxId':'task','Kind':'delete-blob' if scope=='proof' else 'delete-board','AggregateId':UID if scope=='proof' else RID}
        body={'blob_uri':ENDPOINT+'/quarantine/file.pdf','name':'file.pdf','etag':'"version"','container_role':'quarantine'} if scope=='proof' else {'board_id':7}
        answers=[[{'UploadId':UID}]] if scope=='proof' else [[{'RequestId':RID}],[]]
        answers += [[task],[{'token':'lease','payload':json.dumps(body)}] if claim else [], [{'OutboxId':'task'}]]
        repo.query.side_effect=answers
        return repo

    def test_only_genuine_blob_deletion_is_acknowledged(self):
        repo=self.repository(); blob=Mock()
        result=run_deletions(repo,self.record(),{ENDPOINT:blob},None)
        blob.require_local.assert_called_once_with(ENDPOINT+'/quarantine/file.pdf','file.pdf','quarantine')
        blob.delete.assert_called_once_with('file.pdf','"version"')
        repo.ack_outbox.assert_called_once_with('task','lease')
        self.assertTrue(result['sqlFinalizeStillRequired'])

    def test_permission_changed_file_or_generic_failure_never_acknowledges(self):
        for error in [Denied('permission'),RuntimeError('lost response')]:
            repo=self.repository(); blob=Mock(); blob.delete.side_effect=error
            with self.assertRaises(type(error)): run_deletions(repo,self.record(),{ENDPOINT:blob},None)
            repo.ack_outbox.assert_not_called(); repo.retry_outbox.assert_called_once()

    def test_completed_duplicate_uses_existing_real_receipt_without_new_ack(self):
        repo=self.repository(claim=False); blob=Mock()
        run_deletions(repo,self.record(),{ENDPOINT:blob},None)
        blob.delete.assert_not_called(); repo.ack_outbox.assert_not_called()

    def test_board_failure_and_missing_mail_evidence_preserve_sql(self):
        repo=self.repository('support'); boards=Mock(); boards.delete_case.side_effect=Denied('permissions')
        with self.assertRaises(Denied): run_deletions(repo,self.record('support'),{},boards)
        repo.ack_outbox.assert_not_called(); repo.confirm_mail_cleanup.assert_not_called()
        repo=self.repository('support'); boards=Mock()
        with self.assertRaises(ValueError): run_deletions(repo,self.record('support'),{},boards)
        boards.delete_case.assert_called_once_with(7,RID)
        repo.ack_outbox.assert_called_once(); repo.confirm_mail_cleanup.assert_not_called()

    def test_staff_mail_evidence_records_no_invented_date(self):
        repo=self.repository('support')
        run_deletions(repo,{**self.record('support'),'gmailAndTrashVerified':True,'mailEvidenceReference':'reviewed-incident'}, {},Mock())
        repo.confirm_mail_cleanup.assert_called_once_with(RID)

    def test_empty_sql_or_unreviewed_original_account_is_not_deletion_evidence(self):
        repo=Mock(); repo.query.return_value=[]
        with self.assertRaises(ValueError): run_deletions(repo,self.record(),{},None)
        repo.ack_outbox.assert_not_called()
        repo=self.repository()
        with self.assertRaises(ValueError): run_deletions(repo,{**self.record(),'originalBlobEndpoints':['https://different.blob.core.windows.net']},{},None)
        repo.ack_outbox.assert_not_called()

    def test_operator_configuration_needs_no_signing_secret_and_no_fallback_service(self):
        settings=operator_settings(dict(sqlServer='reviewed.database.windows.net',sqlDatabase='emerald',originalBlobEndpoints=[ENDPOINT]))
        self.assertFalse(hasattr(settings,'secret'))
        with self.assertRaises(ValueError): operator_settings(dict(sqlServer='localhost',sqlDatabase='emerald',originalBlobEndpoints=[ENDPOINT]))

    def test_sql_is_scoped_guarded_and_never_backdates_or_fakes_acknowledgments(self):
        sql=Path('sql/operator_early_cleanup.sql').read_text(encoding='utf-8')
        for text in ('@OperatorApprovedEarlyErasure bit=0','@WorkersQuiescedVerified bit=0',"@Phase varchar(10)='Inspect'",'IS_ROLEMEMBER','UPDLOCK,HOLDLOCK','o.CompletedAt IS NOT NULL','MailDeletionConfirmedAt IS NOT NULL','@closed IS NULL','COMMIT;'):
            self.assertIn(text,sql)
        self.assertNotIn('SET ExpiresAt',sql); self.assertNotIn('SET ClosedAt',sql)
        self.assertNotIn('SET CompletedAt',sql); self.assertNotIn('CREATE TABLE',sql)
        self.assertIn('DELETE FROM dbo.Sessions WHERE SessionHash=@owner',sql)
        self.assertIn("o.Kind NOT IN ('delete-blob','delete-board')",sql)

class InventoryTests(unittest.TestCase):
    def test_inventory_is_whitelisted_and_incomplete_until_owner_verification(self):
        def az(*args):
            if args[:2]==('group','exists'): return args[args.index('--name')+1]==GROUPS[0]
            if args[:2]==('group','show'): return 'canadacentral'
            if args[:2]==('resource','list'): return ['/subscriptions/'+UID+'/resourceGroups/'+GROUPS[0]+'/providers/Microsoft.Web/serverfarms/fixture-plan']
            if args[:3]==('deployment','group','list'): return []
            if args[:2]==('resource','show'): return dict(name='fixture-plan',type='Microsoft.Web/serverfarms',region='canadacentral',sku='B1',secret='must-not-export')
            raise AssertionError(args)
        result=collect({'subscriptionId':UID},az)
        self.assertFalse(result['completeArchitectureVerified'])
        self.assertEqual(result['unresolvedCount'],0)
        self.assertNotIn('must-not-export',json.dumps(result))
        self.assertTrue(any(r['sku']=='B1' for r in result['resources']))
        self.assertFalse(result['groups'][1]['created'])

    def test_approved_costs_schedule_and_no_automatic_teardown(self):
        policy=json.loads(Path('config/deployment-controls.json').read_text())
        self.assertEqual(policy['actualCostAlerts'],[100,175,225])
        self.assertEqual(policy['dailyReviewNotificationThreshold'],15)
        self.assertEqual(policy['inclusiveLifecycleCloseoutTrigger'],240)
        self.assertEqual(policy['plannedBudget'],283.31)
        self.assertFalse(policy['contingencyIncludedInPlan'])
        self.assertEqual(policy['formalSubmissionDeadline'],'2026-12-12')
        self.assertEqual(policy['targetSubmissionDate'],'2026-11-20')
        self.assertEqual(policy['targetCleanupDate'],'2026-11-22')
        self.assertFalse(policy['targetsAreAutomaticSchedules'])
        deploy=Path('scripts/deploy.ps1').read_text(encoding='utf-8')
        self.assertLess(deploy.index('Existing/unknown subscription budgets'),deploy.index("@('create')"))
        self.assertIn("$approval.budgetAction -eq 'Reuse'",deploy)

if __name__=='__main__': unittest.main()
