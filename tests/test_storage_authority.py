"""Storage contracts and isolated worker fixtures; no SQL server or Azure execution."""
from datetime import datetime,timezone,timedelta,date
from pathlib import Path
from unittest.mock import Mock,patch
import json
import unittest
from emerald.repository import SqlRepository
from emerald.errors import Denied,Invalid,LeaseLost
from emerald.service import Backend,AwaitingScan

class StorageAuthorityTests(unittest.TestCase):
    def source(self):
        return {'UploadId':'source','BlobUri':'https://fixture.invalid/quarantine/file.pdf','ETag':'"v1"'}

    def copy(self):
        now=datetime.now(timezone.utc)
        return dict(id='copy',session_hash='owner',kind='support',uri='https://fixture.invalid/released/file.pdf',name='file.pdf',etag='v2',sha256='sha',size=12,extension='.pdf',container_role='released',released_copy=True,created_at=now,scan_deadline=now+timedelta(minutes=10),expires_at=None)

    def connection(self,answers):
        con=Mock(); con.cursor.return_value.fetchone.side_effect=answers
        return SqlRepository(lambda:con),con,con.cursor.return_value

    def original(self):
        return ('case','owner','sha',12,'.pdf',self.source()['BlobUri'],'"v1"')

    def test_jobs_columns_override_stale_json_but_requirements_are_preserved(self):
        row=dict(JobId='real-id',EmployerJobId=None,Title='Reviewed title',Company='Employer',Location='Recorded location',SourceUrl='https://example.invalid/source',ApplicationUrl='https://example.invalid/apply',PostingDate=date(2026,10,1),SalaryMin=None,SalaryMax=None,SalaryPeriod=None,SalaryCurrency=None,JobDetails=json.dumps(dict(job_id='stale',title='stale',required_skills=['C++'],preferred_skills=['C#'],required_months=None,education_requirement=None)))
        repo=SqlRepository(lambda:None); repo.query=Mock(return_value=[row])
        result=repo.jobs()[0]
        self.assertEqual(result['job_id'],'real-id'); self.assertEqual(result['title'],'Reviewed title')
        self.assertEqual(result['posting_date'],'2026-10-01')
        self.assertEqual(result['required_skills'],['C++']); self.assertEqual(result['preferred_skills'],['C#'])
        self.assertNotIn('JobSkills',repo.query.call_args.args[0])

    def test_release_registration_links_copy_without_duplicate_uri_marker(self):
        repo,con,c=self.connection([('lease',),self.original(),None])
        repo.add_release_copy(self.source(),self.copy(),'outbox','lease')
        insert=next(call for call in c.execute.call_args_list if call.args[0].startswith('INSERT dbo.Uploads'))
        self.assertIn('SourceUploadId',insert.args[0]); self.assertNotIn('BlobName',insert.args[0])
        self.assertEqual(insert.args[1][-1],'source')
        self.assertNotIn('ReleasedUri',str(c.execute.call_args_list))
        self.assertNotIn("ScanState='Clean'",insert.args[0])  # Copy starts Pending, never inherits a scan.
        con.commit.assert_called_once()

    def test_duplicate_release_is_idempotent_and_changed_copy_is_rejected(self):
        for etag,allowed in [('"v2"',True),('"changed"',False)]:
            repo,con,c=self.connection([('lease',),self.original(),(self.copy()['uri'],etag)])
            if allowed: repo.add_release_copy(self.source(),self.copy(),'outbox','lease')
            else:
                with self.assertRaises(Denied): repo.add_release_copy(self.source(),self.copy(),'outbox','lease')
                con.rollback.assert_called_once()
            self.assertNotIn('INSERT dbo.Uploads',str(c.execute.call_args_list))

    def test_release_requires_current_lease_and_existing_exact_clean_source(self):
        for answers,error in [([None],LeaseLost),([('lease',),None],Denied),([('lease',),(*self.original()[:-1],'"changed"')],Denied)]:
            repo,con,c=self.connection(answers)
            with self.assertRaises(error): repo.add_release_copy(self.source(),self.copy(),'outbox','lease')
            con.rollback.assert_called_once()
            self.assertNotIn('INSERT dbo.Uploads',str(c.execute.call_args_list))

    def test_release_content_and_owner_cannot_change(self):
        for key,value in [('sha256','other'),('session_hash','other'),('size',13),('container_role','quarantine')]:
            repo,con,c=self.connection([('lease',),self.original(),None])
            with self.assertRaises(Denied): repo.add_release_copy(self.source(),{**self.copy(),key:value},'outbox','lease')
            con.rollback.assert_called_once()

    def test_uri_is_authority_and_mismatching_name_is_rejected_before_insert(self):
        repo,con,c=self.connection([])
        with self.assertRaises(Invalid): repo.add_upload(c,{**self.copy(),'name':'other.pdf'},'case')
        c.execute.assert_not_called()

    def test_processing_and_deletion_derive_name_keep_full_uri_etag_and_acknowledgments(self):
        repo=SqlRepository(lambda:None); repo.query=Mock(return_value=[])
        repo.claim_processing('file',3)
        query=repo.query.call_args.args[0]
        self.assertIn("RIGHT(inserted.BlobUri,CHARINDEX('/',REVERSE(inserted.BlobUri))-1)",query)
        self.assertIn('inserted.ETag',query); self.assertIn("ScanState='Clean'",query)
        con=Mock(); SqlRepository(lambda:con).prepare_cleanup()
        commands=[call.args[0] for call in con.cursor.return_value.execute.call_args_list]
        deletion=next(s for s in commands if s.startswith('INSERT dbo.Outbox') and "'delete-blob'" in s)
        for text in ('u.BlobUri AS blob_uri','u.ETag AS etag',"RIGHT(u.BlobUri,CHARINDEX('/',REVERSE(u.BlobUri))-1)"):
            self.assertIn(text,deletion)
        purge=next(s for s in commands if s.startswith('DELETE u FROM dbo.Uploads'))
        self.assertIn('source.UploadId=u.SourceUploadId',purge)
        self.assertIn('o.CompletedAt IS NOT NULL',purge)
        self.assertIn('SourceUploadId IS NULL',purge)

    def test_attachment_queries_use_copy_existence_not_original_clean_as_copy_proof(self):
        repo=SqlRepository(lambda:None); repo.query=Mock(return_value=[])
        repo.released_attachments('case'); query=repo.query.call_args.args[0]
        self.assertIn('r.SourceUploadId=u.UploadId',query)
        self.assertIn("u.ScanState='Clean'",query)
        self.assertIn("u.State='completed'",query)
        self.assertNotIn('ReleasedUri',query)

    def worker(self,rows):
        backend=Backend.__new__(Backend)
        backend.require_worker=Mock(); backend.require_component=Mock()
        backend.repo=Mock(); backend.blobs=Mock(); backend.boards=Mock()
        backend.repo.support.return_value={'ClosedAt':None,'BoardItemId':123}
        backend.repo.pending_attachments.return_value=False
        backend.repo.released_attachments.return_value=rows
        return backend,dict(id='work',lease_token='lease',aggregate_id='case',payload='{}',kind='support',attempt=1)

    def attachment(self,copy=False,registered=False):
        return dict(UploadId='copy' if copy else 'source',SessionHash='owner',Extension='.pdf',ContentBytes=12,
                    IsReleaseCopy=copy,HasReleaseCopy=registered,BlobUri=self.copy()['uri'] if copy else self.source()['BlobUri'],
                    BlobName='file.pdf',ETag='"v2"' if copy else '"v1"')

    # Exercise the retained scan algorithm behind the closed release boundary.
    @patch("emerald.service.require_support_schema", return_value=None)
    def test_new_copy_waits_for_its_own_scan_instead_of_publishing_original(self, _schema):
        backend,item=self.worker([self.attachment()])
        backend.blobs.release.return_value=self.copy()
        from test_backend import pdf
        backend.blobs.read_clean.return_value=pdf()
        with self.assertRaises(AwaitingScan): backend.transfer(item)
        backend.repo.add_release_copy.assert_called_once()
        backend.blobs.publish.assert_not_called(); backend.boards.ensure_case.assert_not_called()

    @patch("emerald.service.require_support_schema", return_value=None)
    def test_registered_failed_copy_is_not_recreated_and_clean_copy_publishes_its_own_etag(self, _schema):
        backend,item=self.worker([self.attachment(registered=True)])
        backend.transfer(item)
        backend.blobs.release.assert_not_called(); backend.blobs.publish.assert_not_called()
        backend.repo.released_attachments.return_value=[self.attachment(registered=True),self.attachment(copy=True)]
        backend.transfer(item)
        backend.blobs.release.assert_not_called()
        backend.blobs.publish.assert_called_once_with('file.pdf','"v2"')

    def test_blob_delete_retries_keep_original_provenance_and_fail_without_acknowledgment(self):
        backend,item=self.worker([])
        item.update(kind='delete-blob',payload=json.dumps(dict(blob_uri=self.copy()['uri'],name='file.pdf',etag='"v2"',container_role='released')))
        backend.blobs.delete_released.side_effect=Denied('Changed file or permission denied')
        with self.assertRaises(Denied): backend.transfer(item)
        backend.blobs.require_local.assert_called_once_with(self.copy()['uri'],'file.pdf','released')
        backend.blobs.delete_released.assert_called_once_with('file.pdf','"v2"')
        backend.repo.ack_outbox.assert_not_called()

    def test_saved_results_remain_snapshots_without_current_job_lookup(self):
        snapshot=dict(job_id='old',title='Previous posting',salary_min='35.1250',salary_period='hourly')
        repo=SqlRepository(lambda:None); repo.query=Mock(return_value=[{'Payload':json.dumps(snapshot)}])
        self.assertEqual(repo.results('file','owner'),[snapshot])
        self.assertNotIn('JOIN dbo.Jobs',repo.query.call_args.args[0])
        self.assertIn('u.SessionHash=?',repo.query.call_args.args[0])
        self.assertIn('u.ExpiresAt>SYSUTCDATETIME()',repo.query.call_args.args[0])

    def test_jobs_migration_refuses_loss_and_keeps_history_and_analytics(self):
        sql=Path('sql/012_job_authority.sql').read_text(encoding='utf-8')
        for text in ('TABLOCKX,HOLDLOCK','DATALENGTH(p.value)','JobSkills contains unique information','Posting metadata conflict','Salary amount conflict','sys.sql_expression_dependencies','CK_JobDetails_NoCurrentFacts','@storedDetails','Version BETWEEN 1 AND 11','VALUES(12)'):
            self.assertIn(text,sql)
        self.assertLess(sql.index('JobSkills contains unique information'),sql.index('DROP TABLE dbo.JobSkills'))
        self.assertNotIn('dbo.Results',sql); self.assertNotIn('DROP TABLE dbo.AnalyticsCategories',sql)
        final_proc=sql.split("EXEC(N'CREATE OR ALTER PROCEDURE",1)[1].split("END;');",1)[0]
        self.assertNotIn('JobSkills',final_proc)
        self.assertIn('JobDetails=@storedDetails',final_proc)
        self.assertIn('SalaryMin=CASE WHEN @SalaryProvided=1',final_proc)

    def test_file_migration_preserves_exact_identity_and_refuses_ambiguous_links(self):
        sql=Path('sql/013_file_authority.sql').read_text(encoding='utf-8')
        for text in ('Blob URI/name conflict','Released marker lacks an exact matching copy','Multiple originals claim one released copy','relationship is ambiguous','r.ContentHash=s.ContentHash','r.SupportId=s.SupportId','UX_Uploads_ReleaseSource','SourceUploadId<>UploadId','Version BETWEEN 1 AND 12','VALUES(13)'):
            self.assertIn(text,sql)
        self.assertLess(sql.index('relationship is ambiguous'),sql.index('DROP COLUMN'))
        self.assertNotIn('FOREIGN KEY',sql)
        self.assertNotIn('DELETE FROM',sql)

if __name__=='__main__': unittest.main()
