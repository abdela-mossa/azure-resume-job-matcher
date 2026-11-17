"""Isolated fixtures, static ARM checks and SQL test doubles. No cloud or database."""
from datetime import datetime,timezone,timedelta,date
from dataclasses import replace
from io import BytesIO
import hashlib
import json
import logging
import os
from pathlib import Path
import unittest
from unittest.mock import Mock,patch
from zipfile import ZipFile

from emerald.config import Settings
from emerald.errors import Denied,Invalid,Unavailable,PolicyRequired,LeaseLost
from emerald.repository import SqlRepository
from emerald.scan import canonical_etag
from emerald.support_states import state_updates
from emerald.parsing import parse_profile
from emerald.matching import Policy,initial_education
from emerald.documents import validate_document
from emerald.service import Backend
from emerald.azure_adapters import BoardsAdapter,EventGridAdapter
from emerald.telemetry import measurement
from infra.build_templates import templates
from scripts.recovery import validate_evidence

ROOT=Path(__file__).resolve().parents[1]


class ScanTests(unittest.TestCase):
    def repo(self,answers):
        connection=Mock(); cursor=connection.cursor.return_value
        cursor.fetchone.side_effect=answers
        return SqlRepository(lambda:connection),connection,cursor
    def test_strong_etag_is_canonical_and_distinct(self):
        self.assertEqual(canonical_etag('0x0123'),canonical_etag('"0x0123"'))
        self.assertNotEqual(canonical_etag('0x0123'),canonical_etag('0x0124'))
        for value in ['W/"old"','bad\r\nheader','',None]:
            with self.assertRaises(Invalid): canonical_etag(value)
    def test_early_event_is_committed_without_upload(self):
        repo,connection,cursor=self.repo([None,('event',),None])
        self.assertTrue(repo.scan_result('event','uri','0x1',True,datetime.now(timezone.utc)+timedelta(minutes=5)))
        connection.commit.assert_called_once()
        self.assertIn('INSERT dbo.ScanInbox',str(cursor.execute.call_args_list))
        self.assertNotIn('UPDATE dbo.Uploads',str(cursor.execute.call_args_list))
    def test_duplicate_event_does_not_insert_or_release_again(self):
        deadline=datetime.now(timezone.utc)+timedelta(minutes=5)
        fingerprint=hashlib.sha256(json.dumps(['uri','"0x1"',True,deadline.isoformat()],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        repo,connection,cursor=self.repo([(fingerprint,),None])
        self.assertTrue(repo.scan_result('event','uri','"0x1"',True,deadline))
        self.assertNotIn('INSERT dbo.ScanInbox',str(cursor.execute.call_args_list))
    def test_reused_event_id_with_changed_file_rolls_back(self):
        repo,connection,cursor=self.repo([('different-fingerprint',)])
        with self.assertRaises(Denied): repo.scan_result('event','uri','0x2',True,datetime.now(timezone.utc)+timedelta(minutes=5))
        connection.rollback.assert_called_once(); connection.commit.assert_not_called()
    def test_registration_reconciles_early_clean_for_original_and_copy(self):
        for role,kind in [('quarantine','resume'),('released','support')]:
            repo,connection,c=self.repo([('id',kind),(1,)])
            record={'id':'id','session_hash':'owner','kind':kind,'uri':'https://fixture.invalid/quarantine/name','name':'name','etag':'0x1','sha256':'hash','size':1,'extension':'.pdf','container_role':role,'released_copy':role=='released'}
            now=datetime.now(timezone.utc)
            record.update(created_at=now,scan_deadline=now+timedelta(minutes=10),expires_at=now+timedelta(hours=1) if kind=='resume' else None)
            with repo.transaction() as cursor: repo.add_upload(cursor,record,'case' if kind=='support' else None)
            c.fetchall.return_value=[('id',)]
            repo.reconcile_scans()
            commands=str(c.execute.call_args_list)
            self.assertIn('INSERT dbo.Uploads',commands); self.assertIn('FROM dbo.ScanInbox',commands)
            self.assertIn("'Clean'",commands)
            self.assertEqual('INSERT dbo.Outbox' in commands,kind=='resume')
    def test_timeout_cannot_be_reopened_and_negative_evidence_blocks(self):
        repo,_,c=self.repo([None]); self.assertFalse(repo._apply_scan(c,'id'))
        self.assertIn('ScanDeadline>SYSUTCDATETIME()',c.execute.call_args[0][0])
        view=SqlRepository(lambda:None); view.query=Mock(return_value=[])
        view.latest('owner')
        self.assertIn("ScanDeadline<=SYSUTCDATETIME() THEN 'timed-out'",view.query.call_args[0][0])
        repo,_,c=self.repo([('id','resume'),(0,)])
        self.assertTrue(repo._apply_scan(c,'id'))
        commands=str(c.execute.call_args_list)
        self.assertIn("'Blocked'",commands); self.assertNotIn('INSERT dbo.Outbox',commands)
    def test_scan_database_failure_is_not_acknowledged(self):
        repo=Mock(); repo.scan_result.side_effect=Unavailable('isolated failure')
        event=Mock(topic='topic',event_type='Microsoft.Security.MalwareScanningResult',id='event')
        event.get_json.return_value={'blobUri':'uri','eTag':'0x1','scanResultType':'No threats found'}
        blobs=Mock(); blobs.scan_lifecycle.return_value={'scan_deadline':datetime.now(timezone.utc)+timedelta(minutes=5)}
        with self.assertRaises(Unavailable): EventGridAdapter('topic',repo,None,blobs).handle_authenticated_trigger(event)


class SqlAndLeaseTests(unittest.TestCase):
    def test_all_upload_output_statements_capture_into_table_variables(self):
        repo=SqlRepository(lambda:None); repo.query=Mock(return_value=[])
        repo.claim_processing('id')
        self.assertIn('INTO @claimed',repo.query.call_args[0][0])
        c=Mock(); c.cursor.return_value.fetchone.return_value=None
        with self.assertRaises(Denied): SqlRepository(lambda:c).complete('id','lease',{},[])
        self.assertIn('INTO @done',str(c.cursor.return_value.execute.call_args_list))
        self.assertIn('AFTER INSERT,UPDATE',(ROOT/'sql/004_attachment_constraints.sql').read_text())
    def test_ack_retry_defer_renew_reject_expired_or_superseded_owner(self):
        for name in ['ack_outbox','retry_outbox','defer_outbox','renew_outbox']:
            connection=Mock(); c=connection.cursor.return_value; c.fetchone.return_value=None
            with self.assertRaises(Denied): getattr(SqlRepository(lambda:connection),name)('id','stale-token')
            query,values=c.execute.call_args[0]
            self.assertIn('LeaseToken=?',query); self.assertIn('LeaseUntil>SYSUTCDATETIME()',query)
            self.assertEqual(values[-2:],('id','stale-token'))
            connection.rollback.assert_called_once(); connection.commit.assert_not_called()
    def test_current_lease_can_ack_and_claim_is_bounded(self):
        connection=Mock(); c=connection.cursor.return_value; c.fetchone.return_value=('id',)
        SqlRepository(lambda:connection).ack_outbox('id','current')
        connection.commit.assert_called_once()
        repo=SqlRepository(lambda:None); repo.query=Mock(return_value=[]); repo.claim_outbox()
        sql=repo.query.call_args[0][0]
        for part in ('TOP(1)','READCOMMITTEDLOCK','LeaseToken=NEWID()'): self.assertIn(part,sql)
    def test_cleanup_has_retry_margin_and_preserves_first_closure(self):
        connection=Mock(); repo=SqlRepository(lambda:connection)
        repo.prepare_cleanup(); commands=str(connection.cursor.return_value.execute.call_args_list)
        self.assertIn('DATEADD(day,-27',commands); self.assertIn('MailDeletionConfirmedAt IS NOT NULL',commands)
        # Reopening flags staff follow-up but cannot postpone the original deadline.
        self.assertNotIn("s.State='Closed'",commands); self.assertNotIn('s.RetentionHold=0',commands)
        self.assertNotIn('ReconciliationRequired=0',commands)
        self.assertNotIn('ValidClosedAt',commands)



class ClosureAndConfigTests(unittest.TestCase):
    def test_history_uses_recorded_closure_time_and_unknown_states_fail(self):
        changes=[{'revision':1,'state':'New','changed_at':'2026-01-01T00:00:00Z'},
                 {'revision':2,'state':'Closed','changed_at':'2026-01-02T00:00:00Z'},
                 {'revision':3,'state':'In Progress','changed_at':'2026-01-03T00:00:00Z'}]
        found=state_updates(changes,{'New':'New','Closed':'Closed','In Progress':'In progress'})
        self.assertEqual(found[1]['changed_at'],datetime(2026,1,2,tzinfo=timezone.utc))
        with self.assertRaises(PolicyRequired): state_updates([{**changes[0],'state':'Done'}],{})
        self.assertEqual(state_updates([{**changes[0],'state':'Done'}],{'Done':'Closed'})[0]['state'],'Closed')
        unordered=state_updates([changes[1],changes[0]],{'New':'New','Closed':'Closed'})
        self.assertEqual([event['revision'] for event in unordered],[1,2])
        backwards=state_updates([changes[0],{**changes[1],'changed_at':'2025-12-31T23:59:59Z'}],{'New':'New','Closed':'Closed'})
        self.assertLess(backwards[1]['changed_at'],backwards[0]['changed_at'])  # Repository records and flags it.
        # Equal timestamps are valid: revision order still establishes sequence.
        same_time=state_updates([changes[0],{**changes[1],'changed_at':changes[0]['changed_at']}],{'New':'New','Closed':'Closed'})
        self.assertEqual([item['revision'] for item in same_time],[1,2])
    def test_state_adapter_checks_case_identity_and_paginates_history(self):
        settings=Mock(boards_marker='Custom.Reference')
        b=BoardsAdapter(settings,Mock()); b._request=Mock(side_effect=[{'rev':2,'fields':{'Custom.Reference':'case'}},{'value':[{'rev':1,'fields':{'System.State':{'newValue':'New'},'System.ChangedDate':{'newValue':'2026-01-01T00:00:00Z'}}},{'rev':2,'fields':{'System.State':{'newValue':'Closed'},'System.ChangedDate':{'newValue':'2026-01-02T00:00:00Z'}}}]}])
        changes,last=b.state_changes(1,0,'case')
        self.assertEqual(last,2); self.assertEqual(changes[1]['state'],'Closed')
    def settings(self):
        values={k:'' for k in Settings.__dataclass_fields__}
        values.update(region='westus2',sql_server='listener.database.windows.net',sql_database='emerald',secret='isolated-test-secret-'*3)
        return Settings(**values)
    def test_web_and_resume_do_not_require_support_config(self):
        s=self.settings(); s.validate('web')
        s=replace(s,blob_endpoint='https://example.blob.core.windows.net',resume_quarantine='resume-quarantine',scan_topic='topic',queue_endpoint='https://example.queue.core.windows.net',queue='resumes',read_endpoint='https://example.cognitiveservices.azure.com')
        s.validate('resume')
        with self.assertRaises(Unavailable): s.validate('support')
        with self.assertRaises(Unavailable): replace(s,read_endpoint='').validate('resume')
    def test_telemetry_drops_unapproved_fields_by_contract(self):
        with self.assertLogs('emerald.metrics',logging.WARNING) as logs: measurement('queue_delay_ms',123)
        self.assertIn('123',logs.output[0])
        for name,value in [('email',1),('processing_completed','personal'),('queue_delay_ms',-1)]:
            with self.assertRaises(ValueError): measurement(name,value)


class ParsingRegressionTests(unittest.TestCase):
    def parse(self,text):
        self.job={'job_id':'isolated-reviewed','required_months':24,'experience_rule':{'reviewed':True,'accepted_title_phrases':['data analyst'],'duty_rules':[]}}
        return parse_profile(text,Policy(),{'skill_terms':{'Python':[],'C++':[],'C#':[],'Azure SQL':[]},'completed_qualification_codes':list(initial_education())},date(2026,10,21),jobs=[self.job])
    def test_punctuation_versions_negative_claims_and_longest_terms(self):
        p=self.parse('Skills: C++, C#, Azure SQL\nNo experience with Python')
        self.assertEqual(p['skills'],['azure sql','c#','c++'])
    def test_present_overlap_same_month_and_source_dates(self):
        p=self.parse('Data analyst Jan 2020 - Jan 2022\n\nData analyst Jan 2021 - Present')
        from emerald.experience_rules import job_experience_key
        key=job_experience_key(self.job)
        self.assertEqual(p['experience_months'][key],81)
        self.assertTrue(p['experience_sources'][key][0]['derived'])
        self.assertEqual(self.parse('Data analyst Jan 2020 - Jan 2020')['experience_months'][key],0)
    def test_invalid_ambiguous_and_future_dates_stay_unknown(self):
        for dates in ['Janitor 2020 - Jan 2022','Jan 2022 - Jan 2020','2020 - 2022','Jan 2027 - Present','13/2020 - 14/2021']:
            self.assertIsNone(self.parse('Data analyst '+dates)['experience_months'])
    def test_completed_and_in_progress_education_are_distinct(self):
        self.assertIsNone(self.parse('Education: Master degree in progress')['education'])
        self.assertEqual(self.parse("  Completed education: Bachelor's degree")['education'],["bachelor's degree"])
    def test_docx_headers_cannot_bypass_character_budget(self):
        from test_backend import docx
        original=docx('a'*15000); output=BytesIO()
        with ZipFile(BytesIO(original)) as source,ZipFile(output,'w') as target:
            for entry in source.infolist(): target.writestr(entry,source.read(entry.filename))
            target.writestr('word/header1.xml','<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:t>x</w:t></w:hdr>')
        with self.assertRaises(Invalid): validate_document(output.getvalue(),'resume.docx')


class DeploymentPreparationTests(unittest.TestCase):
    def test_checked_in_arm_matches_generator_and_uses_final_compute(self):
        for name,value in templates().items(): self.assertEqual(json.loads((ROOT/'infra'/name).read_text()),value,name)
        resources=templates()['regional.json']['resources']
        plans=[r for r in resources if r['type']=='Microsoft.Web/serverfarms']
        self.assertEqual(len(plans),1); self.assertEqual(plans[0]['sku']['name'],'B1'); self.assertEqual(plans[0]['sku']['capacity'],1)
        sites=[r for r in resources if r['type']=='Microsoft.Web/sites']
        self.assertEqual(len(sites),2)
        for site in sites:
            self.assertTrue(site['properties']['siteConfig']['alwaysOn'])
            flags={p['name']:p['value'] for p in site['properties']['siteConfig']['appSettings']}
            for flag in ['EMERALD_SERVING_ENABLED','EMERALD_WORKERS_ENABLED','EMERALD_SUPPORT_ENABLED','EMERALD_RELEASE_ACCESS_READY']: self.assertEqual(flags[flag],'false')
        self.assertNotIn('Microsoft.Compute/virtualMachines',str(resources))
    def test_front_door_readiness_and_manual_sql_recovery(self):
        group=next(r for r in templates()['global.json']['resources'] if r['type']=='Microsoft.Cdn/profiles/originGroups')
        self.assertEqual(group['properties']['healthProbeSettings'],{'probePath':'/health/ready','probeRequestType':'HEAD','probeProtocol':'Https','probeIntervalInSeconds':30})
        self.assertEqual(group['properties']['loadBalancingSettings']['successfulSamplesRequired'],3)
        self.assertEqual(group['properties']['loadBalancingSettings']['sampleSize'],4)
        self.assertEqual(templates()['failover.json']['resources'][0]['properties']['readWriteEndpoint']['failoverPolicy'],'Manual')
    def test_recovery_requires_recent_approval_and_no_forced_failback(self):
        now=datetime(2026,10,26,tzinfo=timezone.utc)
        evidence={'approved':True,'operation':'recover','operator':'Abdela','verifiedUtc':now.isoformat(),'currency':'CAD','totalBudget':283.31,'maximumDeployedDays':30,'predictedLifecycleCost':100,'forecastTeardownCad':240,'costControlsAgreed':True,'creditExpiryVerified':True,'billingCurrencyVerified':True,'currentCreditValueVerified':True,'forecastIncludesTaxAndCleanup':True,'budgetedContinuationApproved':True,'creditStopUtc':'2026-11-22T00:00:00Z','lifecycleCompletionUtc':'2026-11-21T00:00:00Z','lifecycleStartedUtc':now.isoformat(),'checks':dict.fromkeys(['identity','sameSigningSecret','storage','scanGate','extraction','sqlPermissions','application','unfinishedWorkReviewed'],True)}
        validate_evidence(evidence,'recover',now=now)
        for changes in [{'verifiedUtc':(now-timedelta(hours=2)).isoformat()},{'forceSql':True},{'predictedLifecycleCost':240},{'totalBudget':383.31},{'costControlsAgreed':False}]:
            with self.assertRaises(ValueError): validate_evidence({**evidence,**changes},'recover',now=now)
        with self.assertRaises(ValueError): validate_evidence({**evidence,'operation':'failback','databaseSynchronized':True,'forceSql':True,'acceptUnreplicatedDataLoss':True},'failback',now=now)



class WorkerIsolationTests(unittest.TestCase):
    def test_unknown_workflow_does_not_block_other_cases(self):
        from test_backend import WorkflowTests
        helper=WorkflowTests(); backend=helper.backend()
        backend.rules={'boards_state_map':{'Closed':'Closed'}}
        helper.repo.cases_to_sync.return_value=[{'RequestId':'first','BoardItemId':1,'BoardRevision':0},{'RequestId':'second','BoardItemId':2,'BoardRevision':0}]
        helper.boards.state_changes.side_effect=[([{'revision':1,'state':'Unmapped','changed_at':'2026-01-01T00:00:00Z'}],1),([{'revision':1,'state':'Closed','changed_at':'2026-01-02T00:00:00Z'}],1)]
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'true'}):
            with self.assertRaises(Unavailable): backend.sync_support()
        helper.repo.note_sync_attempt.assert_called_once_with('first')
        self.assertEqual(helper.repo.support_state.call_args.args[0],'second')
        helper.repo.synced_revision.assert_called_once_with('second',1)
    def test_poison_requires_durable_receipt_before_ack_and_retries_failure(self):
        from azure_functions.function_app import poison_alert
        message=Mock(id='isolated-message-id'); message.get_body.return_value=b'{"id":"00000000-0000-0000-0000-000000000001"}'
        backend=Mock()
        with patch('azure_functions.function_app.get_backend',return_value=backend):
            poison_alert(message)
            backend.repo.record_poison.assert_called_once()
            backend.repo.record_poison.side_effect=Unavailable('isolated SQL failure')
            with self.assertRaisesRegex(RuntimeError,'Poison receipt requires retry'): poison_alert(message)
    def test_malformed_poison_body_is_not_stored_or_logged(self):
        from azure_functions.function_app import poison_alert
        message=Mock(id='isolated-id'); message.get_body.return_value=b'private-content-isolated-test'
        backend=Mock()
        with patch('azure_functions.function_app.get_backend',return_value=backend),self.assertLogs('emerald.metrics',logging.WARNING) as logs:
            poison_alert(message)
        self.assertIsNone(backend.repo.record_poison.call_args.args[1])
        self.assertNotIn('private-content',' '.join(logs.output))
    def test_source_delete_failure_does_not_relabel_completed_processing(self):
        from test_backend import WorkflowTests,pdf
        helper=WorkflowTests(); backend=helper.backend(); data=pdf()
        helper.repo.claim_processing.return_value={'name':'a','etag':'e','sha256':hashlib.sha256(data).hexdigest(),'extension':'.pdf','lease_token':'lease','expires_at':datetime.now(timezone.utc)+timedelta(hours=1)}
        helper.blobs.read_clean.return_value=data; helper.read.extract.return_value='Isolated test only'; helper.repo.jobs.return_value=[]
        helper.blobs.delete.side_effect=Unavailable('isolated deletion failure')
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'true'}): self.assertTrue(backend.process('id'))
        helper.repo.complete.assert_called_once(); helper.repo.fail_processing.assert_not_called()
    def test_original_region_deletion_cannot_ack_wrong_account(self):
        from emerald.azure_adapters import BlobAdapter
        adapter=BlobAdapter.__new__(BlobAdapter)
        adapter.settings=Mock(blob_endpoint='https://east.blob.core.windows.net',quarantine='quarantine',released_container='released')
        with self.assertRaises(Denied): adapter.require_local('https://central.blob.core.windows.net/quarantine/id.pdf','id.pdf','quarantine')
    def test_lost_lease_is_not_rescheduled_or_acknowledged(self):
        from test_backend import WorkflowTests
        helper=WorkflowTests(); backend=helper.backend()
        helper.repo.claim_outbox.side_effect=[[{'id':'id','lease_token':'expired'}],[]]
        backend.transfer=Mock(side_effect=LeaseLost('isolated stale lease'))
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'true'}):
            with self.assertRaises(Unavailable): backend.pump()
        helper.repo.ack_outbox.assert_not_called(); helper.repo.retry_outbox.assert_not_called()
    def test_inactive_bindings_and_timers_cannot_process(self):
        from azure_functions.function_app import deliver_outbox,hourly_cleanup,synchronize_support
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'false'}),patch('azure_functions.function_app.get_backend') as factory:
            for handler in [deliver_outbox,hourly_cleanup,synchronize_support]: handler(Mock())
        factory.assert_not_called()
    def test_closed_public_gate_does_not_invent_processing_completion(self):
        from azure_functions.function_app import resume_worker
        message=Mock(); message.get_body.return_value=b'{"id":"00000000-0000-0000-0000-000000000001"}'
        backend=Mock(); backend.process.return_value=False
        with patch('azure_functions.function_app.get_backend',return_value=backend),patch('azure_functions.function_app.event_log') as log:
            resume_worker(message)
        log.assert_not_called()
