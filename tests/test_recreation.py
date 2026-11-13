"""Local artifact integrity/freshness checks, not Azure or SQL recreation tests."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import unittest
from zipfile import ZipFile

from scripts.recreation import ROOT,selected_paths,read_sources,validate_examples,zipped,app_package,parameter_examples,git_context,build,verify

class RecreationTests(unittest.TestCase):
    def test_allowlist_excludes_data_private_inputs_receipts_and_fixtures(self):
        paths=selected_paths()
        for name in paths:
            self.assertNotIn('.artifacts/',name)
            self.assertNotIn('tests/',name)
            self.assertNotIn('uploads/',name)
            self.assertNotIn('.private.',name)
            self.assertNotIn('.evidence.',name)
            self.assertFalse(name.endswith(('.pdf','.docx','.xlsx','.bacpac','.bak','.db')))
        self.assertIn('sql/operator_fresh_database_check.sql',paths)
        self.assertEqual(len([n for n in paths if n.startswith('sql/0')]),13)
        self.assertIn('config/job-relevance.empty.json',paths)

    def test_application_packages_only_contain_their_actual_sources(self):
        sources=read_sources()
        for target,required in [('Web','app.py'),('Functions','function_app.py')]:
            package=app_package(sources,target)
            with ZipFile(BytesIO(package)) as archive:
                self.assertIn(required,archive.namelist())
                self.assertIn('requirements.txt',archive.namelist())
                self.assertFalse(any(n.startswith(('scripts/','sql/','config/','docs/')) for n in archive.namelist()))
                for name in archive.namelist(): self.assertEqual(archive.read(name),sources[name])
        with ZipFile(BytesIO(app_package(sources,'Functions'))) as archive:
            self.assertIn('azure_functions/function_app.py',archive.namelist())

    def test_examples_leave_access_closed_and_do_not_point_to_previous_database(self):
        examples=parameter_examples()
        primary=examples['regional-primary.parameters.example.json']['parameters']
        standby=examples['regional-standby.parameters.example.json']['parameters']
        self.assertEqual(primary['primaryDatabaseId']['value'],'')
        self.assertEqual(primary['frontDoorId']['value'],'')
        self.assertEqual(primary['operatorCidrs']['value'],[])
        self.assertFalse(primary['readAvailabilityVerified']['value'])
        self.assertIn('<fresh-',standby['primaryDatabaseId']['value'])
        self.assertEqual(standby['region']['value'],'canadaeast')
        self.assertFalse(examples['budgets.parameters.example.json']['parameters']['ownerRequestsBudgetCreation']['value'])
        self.assertNotIn('secret',primary)

    def test_pending_tree_cannot_be_misrepresented_as_final_commit(self):
        with patch('scripts.recreation.subprocess.check_output',side_effect=['a'*40,' M app.py']):
            with self.assertRaises(ValueError): git_context(ROOT,'a'*40)
        with patch('scripts.recreation.subprocess.check_output',side_effect=['a'*40,'']):
            with self.assertRaises(ValueError): git_context(ROOT,'b'*40)
        with patch('scripts.recreation.subprocess.check_output',side_effect=['a'*40,' M app.py']):
            candidate=git_context(ROOT)
        self.assertIsNone(candidate['releaseCommit'])
        self.assertEqual(candidate['status'],'candidate-not-a-release')

    def test_finalization_records_only_the_exact_clean_tracked_release(self):
        with patch('scripts.recreation.subprocess.check_output',side_effect=['a'*40,'','\n'.join(selected_paths())]):
            release=git_context(ROOT,'a'*40)
        self.assertEqual(release['releaseCommit'],'a'*40)
        self.assertFalse(release['workingTreeDirty'])
        self.assertEqual(release['status'],'finalized-source-release')
        with patch('scripts.recreation.subprocess.check_output',side_effect=['a'*40,'','app.py']):
            with self.assertRaises(ValueError): git_context(ROOT,'a'*40)

    def test_populated_examples_and_windows_archive_escape_are_rejected(self):
        examples={'config/azure.env.example':b'EMERALD_SECRET=not-permitted-even-as-a-short-value',
                  'config/job-relevance.empty.json':json.dumps({'required_months':None,'experience_rule':{'reviewed':False,'accepted_title_phrases':[],'duty_rules':[]}}).encode()}
        with self.assertRaises(ValueError): validate_examples(examples)
        examples['config/azure.env.example']=b'EMERALD_SECRET=\n'
        examples['config/job-relevance.empty.json']=b'{"job_id":"isolated-test-only"}'
        with self.assertRaises(ValueError): validate_examples(examples)
        for name in ('../outside','C:/outside','source\\..\\outside'):
            with self.assertRaises(ValueError): zipped({name:b'isolated'})

    def test_candidate_bundle_hashes_tamper_detection_and_no_overwrite(self):
        # The ignored fixture parent must also exist in a fresh checkout.
        (ROOT/'.artifacts').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT/'.artifacts') as folder:
            output=Path(folder)/'candidate'
            result=build(output)
            self.assertIsNone(result['releaseCommit'])
            record=json.loads((output/'release-record.json').read_text())
            archive_path=output/'FreshRecreation.zip'
            manifest=verify(archive_path,expected_sha256=record['bundleSha256'])
            self.assertFalse(record['liveRecreationVerified'])
            self.assertTrue(manifest['freshDatabaseRequired'])
            with ZipFile(archive_path) as archive:
                self.assertEqual(sha256(archive.read('Web.zip')).hexdigest(),record['webPackageSha256'])
                self.assertEqual(sha256(archive.read('Functions.zip')).hexdigest(),record['functionsPackageSha256'])
                contents={n:archive.read(n) for n in archive.namelist()}
            contents['source/app.py']+=b'\n# isolated tamper\n'
            bad=Path(folder)/'tampered.zip'; bad.write_bytes(zipped(contents))
            with self.assertRaises(ValueError): verify(bad,expected_sha256=record['bundleSha256'])
            with self.assertRaises(ValueError): verify(bad)
            with self.assertRaises(ValueError): build(output)

    def test_fresh_database_check_is_opt_in_read_only_and_checks_only_initialization(self):
        sql=Path('sql/operator_fresh_database_check.sql').read_text(encoding='utf-8')
        self.assertIn('@OwnerApprovedFreshCheck bit=0',sql)
        for table in ('Jobs','AnalyticsCategories','Sessions','Uploads','Profiles','Results','SupportRequests','SupportStateEvents','ScanInbox','Outbox','WorkerFailures','UsageCounters'):
            self.assertIn('EXISTS(SELECT 1 FROM dbo.'+table+')',sql)
        self.assertIn('ServingRegion IS NULL AND Revision=0',sql)
        for operation in ('INSERT ','UPDATE ','DELETE ','RESTORE ','BACKUP '): self.assertNotIn(operation,sql)
        self.assertIn('BETWEEN 1 AND 13',sql)

if __name__=='__main__': unittest.main()
