"""Isolated maintenance tests and SQL contracts; never execute against Azure SQL."""
import json
from pathlib import Path
from unittest.mock import Mock
import unittest
from emerald.errors import Invalid
from emerald.jobs import validate_maintenance
from emerald.repository import SqlRepository

JOB={'job_id':'reviewed-test-only','title':'Analyst','company':'Isolated fixture',
     'location':'Canada','source_url':'https://example.org/posting','url':'https://example.org/apply',
     'required_skills':None,'preferred_skills':None,'required_months':None,'education_requirement':None}

class ReviewedJobTests(unittest.TestCase):
    def test_missing_null_blank_and_overlong_ids_rejected_before_sql(self):
        for identity in (None,'',' ','\t','\u00a0',' leading','trailing ','x'*121,'x\ny'):
            with self.subTest(identity=identity):
                with self.assertRaises(Invalid): validate_maintenance({**JOB,'job_id':identity})
        absent=dict(JOB); absent.pop('job_id')
        with self.assertRaises(Invalid): validate_maintenance(absent)

    def test_activation_requires_both_reviews_and_explicit_requirement_fields(self):
        for requirements,availability in ((False,False),(True,False),(False,True)):
            with self.assertRaises(Invalid): validate_maintenance(JOB,True,requirements,availability)
        missing=dict(JOB); missing.pop('education_requirement')
        with self.assertRaises(Invalid): validate_maintenance(missing,True,True,True)
        self.assertEqual(validate_maintenance(JOB,True,True,True),JOB)
        for active in ('true',1,0):
            with self.assertRaises(Invalid): validate_maintenance(JOB,active)

    def test_unknown_draft_requirements_and_optional_employer_id_remain_distinct(self):
        self.assertNotIn('employer_job_id',validate_maintenance(JOB))
        job={**JOB,'employer_job_id':None,'required_skills':['C++'],'preferred_skills':['C#'],
             'required_months':12,'experience_rule':{'reviewed':False}}
        result=validate_maintenance(job,True,True,True)
        self.assertIsNone(result['employer_job_id'])
        self.assertEqual(result['required_skills'],['C++'])
        self.assertEqual(result['preferred_skills'],['C#'])
        self.assertEqual(result['required_months'],12)
        for replacement in ({'required_months':{'minimum':12}}, {'education_requirement':{'either':'degree'}}):
            with self.assertRaises(Invalid): validate_maintenance({**JOB,**replacement},True,True,True)

    def test_repository_uses_parameterized_procedure_and_no_implicit_activation(self):
        connection=Mock(); repo=SqlRepository(lambda:connection)
        repo.add_reviewed_jobs([JOB])
        statement,parameters=connection.cursor.return_value.execute.call_args.args
        self.assertIn('EXEC dbo.SaveReviewedJob',statement)
        self.assertNotIn(JOB['job_id'],statement)
        self.assertEqual(parameters[0],JOB['job_id'])
        self.assertEqual(json.loads(parameters[1]),JOB)
        self.assertEqual(parameters[2:5],(None,False,False))
        self.assertEqual(parameters[5:],(False,None,None,None,None))
        repo.add_reviewed_jobs([JOB],active=True,requirements_reviewed=True,availability_verified=True)
        self.assertEqual(connection.cursor.return_value.execute.call_args.args[1][2:5],(True,True,True))

    def test_failed_review_never_opens_database_connection(self):
        connect=Mock(); repo=SqlRepository(connect)
        with self.assertRaises(Invalid): repo.add_reviewed_jobs([JOB],active=True)
        connect.assert_not_called()

    def test_maintenance_sql_failure_rolls_back_without_local_fallback(self):
        connection=Mock(); connection.cursor.return_value.execute.side_effect=[None,RuntimeError('isolated SQL failure')]
        with self.assertRaises(RuntimeError): SqlRepository(lambda:connection).add_reviewed_jobs([JOB])
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()

    def test_sql_rejects_null_and_exact_identity_mismatches_explicitly(self):
        sql=Path('sql/012_job_authority.sql').read_text(encoding='utf-8').replace("''","'")
        for text in ('@RecordId nvarchar(max)','@RecordId IS NULL','@JobDetails IS NULL',
                     '@idCount<>1','@idType<>1','@payloadId IS NULL',
                     'DATALENGTH(@payloadId)<>DATALENGTH(@RecordId)',
                     '@payloadId COLLATE Latin1_General_100_BIN2<>@RecordId',
                     '@Active bit=NULL','COALESCE(@Active,@existing,0)',
                     '@RequirementsReviewed','@AvailabilityVerified',
                     "IN (N'required_skills',N'preferred_skills',N'required_months',N'education_requirement')"):
            self.assertIn(text,sql)
        self.assertNotIn("'$.employer_job_id') IS NULL",sql)

class RetentionAndMigrationTests(unittest.TestCase):
    def commands(self):
        connection=Mock(); SqlRepository(lambda:connection).prepare_cleanup()
        return [call.args[0] for call in connection.cursor.return_value.execute.call_args_list]

    def test_outbox_purge_follows_parent_and_required_acknowledgments(self):
        commands=self.commands()
        purge=next(s for s in commands if s.startswith('DELETE o FROM dbo.Outbox'))
        for part in ('o.CompletedAt IS NOT NULL','o.LeaseUntil IS NULL',
                     'dbo.Uploads','dbo.SupportRequests','pending.CompletedAt IS NULL',
                     'pending.AggregateId=o.AggregateId','UPDLOCK,HOLDLOCK'):
            self.assertIn(part,purge)
        parent=next(i for i,s in enumerate(commands) if s.startswith('DELETE s FROM dbo.SupportRequests'))
        self.assertLess(parent,commands.index(purge))
        self.assertIn('MailDeletionConfirmedAt IS NOT NULL',commands[parent])
        self.assertIn("o.Kind='delete-board'",commands[parent])

    def test_approved_incident_window_and_detachment(self):
        commands=self.commands()
        detach=next(s for s in commands if s.startswith('UPDATE f SET UploadId=NULL'))
        for part in ('u.UploadId IS NULL',"u.Kind='resume'",'u.ExpiresAt<=SYSUTCDATETIME()',
                     's.ClosedAt<=DATEADD(day,-30'):
            self.assertIn(part,detach)
        purge=next(s for s in commands if s.startswith('DELETE FROM dbo.WorkerFailures'))
        self.assertIn('AcknowledgedAt IS NOT NULL',purge)
        self.assertIn('AcknowledgedAt<=DATEADD(day,-7',purge)
        self.assertNotIn('CreatedAt',purge)

    def test_session_access_and_support_ownership_are_separate(self):
        commands=self.commands()
        self.assertTrue(any("SET CsrfToken='' WHERE ExpiresAt<=" in s for s in commands))
        deletion=next(s for s in commands if s.startswith('DELETE s FROM dbo.Sessions'))
        self.assertIn('NOT EXISTS(SELECT 1 FROM dbo.SupportRequests',deletion)
        self.assertTrue(any("DELETE r FROM dbo.Results" in s and "DELETE p FROM dbo.Profiles" in s and "u.State='expired'" in s for s in commands))

    def test_scan_inbox_preserved_and_legacy_runtime_reference_removed(self):
        commands=self.commands()
        self.assertFalse(any('ScanEvents' in s for s in commands))
        inbox=next(s for s in commands if s.startswith('DELETE i FROM dbo.ScanInbox'))
        for part in ('i.ExpiresAt<=SYSUTCDATETIME()',"u.Kind='resume'",'u.ExpiresAt<=',"o.Kind='delete-blob'",'COLLATE Latin1_General_100_BIN2'):
            self.assertIn(part,inbox)
        runtime='\n'.join(p.read_text(encoding='utf-8-sig') for root in ('emerald','azure_functions','scripts') for p in Path(root).glob('*.py'))
        self.assertNotIn('dbo.ScanEvents',runtime)

    def test_final_schema_and_safe_refusal_contract(self):
        sql=Path('sql/009_database_completion.sql').read_text(encoding='utf-8-sig')
        for text in ('IF EXISTS(SELECT 1 FROM dbo.ScanEvents)','THROW 50031',
                     'sys.sql_expression_dependencies','THROW 50032','DROP TABLE dbo.ScanEvents',
                     'DEFAULT(0) FOR Active','Version BETWEEN 1 AND 8','VALUES(9)'):
            self.assertIn(text,sql)
        self.assertLess(sql.index('THROW 50031'),sql.index('DROP TABLE dbo.ScanEvents'))
        self.assertNotIn('UPDATE dbo.Jobs',sql.replace('-- Preserve ALL existing Active values. Never UPDATE Jobs here.',''))
        initial=Path('sql/001_initial.sql').read_text(encoding='utf-8')
        self.assertIn('Active bit NOT NULL DEFAULT 0',initial)
        for version,name in ((2,'permissions'),(3,'save_reviewed_job'),(4,'attachment_constraints')):
            self.assertIn('VALUES('+str(version)+')',Path('sql',f'{version:03}_{name}.sql').read_text(encoding='utf-8-sig'))
        import re
        tables=set()
        for p in sorted(Path('sql').glob('[0-9][0-9][0-9]_*.sql')):
            source=p.read_text(encoding='utf-8-sig')
            tables.update(re.findall(r'CREATE TABLE dbo\.(\w+)',source))
            tables.difference_update(re.findall(r'DROP TABLE dbo\.(\w+)',source))
        self.assertEqual(len(tables),14)
        self.assertIn('ScanInbox',tables)
        self.assertNotIn('ScanEvents',tables)

    def test_manual_followup_config_cannot_enable_runtime_recreation(self):
        config=json.loads(Path('config/support-followup.example.json').read_text(encoding='utf-8-sig'))
        self.assertFalse(config['approved'])
        self.assertTrue(config['manual_only'])
        self.assertFalse(config['copy_content'])
        self.assertFalse(config['recreate_original'])
        adapter=Path('emerald/azure_adapters.py').read_text(encoding='utf-8')
        transfer=adapter.split('    def ensure_case(')[1].split('    @staticmethod')[0]
        self.assertNotIn('/relations',transfer)
        self.assertNotIn('original_case',transfer)

if __name__=='__main__': unittest.main()
