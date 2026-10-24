"""Isolated signed-lifecycle tests; SDK edges mocked, no live Blob/SQL access."""
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from unittest.mock import Mock,patch
from pathlib import Path
import hashlib
import unittest
from azure.core.exceptions import ResourceNotFoundError,ResourceModifiedError,HttpResponseError
from emerald.scan import issue_lifecycle,read_lifecycle
from emerald.azure_adapters import BlobAdapter,EventGridAdapter
from emerald.repository import SqlRepository
from emerald.errors import Denied,Invalid,Unavailable

SECRET='isolated-lifecycle-test-key-'*3
URI='https://isolated.blob.core.windows.net/quarantine/00000000-0000-0000-0000-000000000001.pdf'
SHA=hashlib.sha256(b'isolated fixture').hexdigest()

class LifecycleTests(unittest.TestCase):
    def proof(self,kind='resume',owner=None):
        return issue_lifecycle(SECRET,URI,kind,SHA,owner or datetime.now(timezone.utc)+timedelta(hours=1))

    def test_original_bound_survives_delayed_read_and_never_restarts(self):
        token,value=self.proof()
        created=datetime.fromisoformat(value['created_at']); deadline=datetime.fromisoformat(value['scan_deadline'])
        first=read_lifecycle(SECRET,token,URI,now=created+timedelta(minutes=1))
        later=read_lifecycle(SECRET,token,URI,now=created+timedelta(minutes=9))
        self.assertEqual(first['scan_deadline'],deadline)
        self.assertEqual(later['scan_deadline'],deadline)
        self.assertIsNone(read_lifecycle(SECRET,token,URI,now=deadline))
        self.assertIsNone(read_lifecycle(SECRET,token,URI,now=created+timedelta(days=2)))

    def test_session_near_expiry_bounds_original_scan_window(self):
        expiry=datetime.now(timezone.utc)+timedelta(seconds=30)
        token,value=self.proof(owner=expiry)
        read=read_lifecycle(SECRET,token,URI)
        self.assertEqual(read['scan_deadline'],expiry)
        self.assertEqual(read['expires_at'],expiry)
        with self.assertRaises(Denied): self.proof(owner=datetime.now(timezone.utc)-timedelta(seconds=1))

    def test_unknown_forged_other_file_or_wrong_signing_key_never_supplies_deadline(self):
        token,_=self.proof()
        for bad in (None,'',token+'modified','unsupported'):
            self.assertIsNone(read_lifecycle(SECRET,bad,URI))
        self.assertIsNone(read_lifecycle('different-isolated-key-'*3,token,URI))
        self.assertIsNone(read_lifecycle(SECRET,token,URI+'changed'))
        with self.assertRaises(Invalid): issue_lifecycle(SECRET,URI,'resume',SHA)

    def blob_adapter(self,token,etag='"version"'):
        adapter=BlobAdapter.__new__(BlobAdapter)
        adapter.settings=SimpleNamespace(secret=SECRET,blob_endpoint='https://isolated.blob.core.windows.net',quarantine='quarantine',released_container='released')
        adapter.client=Mock()
        adapter.client.get_blob_client.return_value.get_blob_properties.return_value=SimpleNamespace(etag=etag,metadata={'emerald_scan_lifecycle':token})
        return adapter

    def test_exact_version_conditional_probe_preserves_unknown_and_authentication_boundaries(self):
        token,_=self.proof(); adapter=self.blob_adapter(token)
        self.assertIsNotNone(adapter.scan_lifecycle(URI,'version'))
        probe=adapter.client.get_blob_client.return_value.get_blob_properties
        self.assertEqual(probe.call_args.kwargs['etag'],'"version"')
        self.assertIn('match_condition',probe.call_args.kwargs)
        for failure in (ResourceNotFoundError(),ResourceModifiedError()):
            probe.side_effect=failure
            self.assertIsNone(adapter.scan_lifecycle(URI,'version'))
        probe.side_effect=HttpResponseError('isolated access denied')
        with self.assertRaises(HttpResponseError): adapter.scan_lifecycle(URI,'version')
        probe.side_effect=None; probe.return_value.etag='"changed"'
        self.assertIsNone(adapter.scan_lifecycle(URI,'version'))

    def test_initial_upload_puts_signed_metadata_in_the_same_write(self):
        adapter=self.blob_adapter(None)
        blob=adapter.client.get_blob_client.return_value; blob.url=URI
        blob.upload_blob.return_value={'etag':'version'}
        expiry=datetime.now(timezone.utc)+timedelta(hours=1)
        record=adapter.put('file.pdf',b'isolated fixture',kind='resume',owner_expires_at=expiry)
        kwargs=blob.upload_blob.call_args.kwargs
        self.assertFalse(kwargs['overwrite'])
        proof=read_lifecycle(SECRET,kwargs['metadata']['emerald_scan_lifecycle'],URI)
        self.assertEqual(proof['expires_at'],expiry)
        self.assertEqual(record['scan_deadline'],proof['scan_deadline'])
        self.assertNotIn('isolated fixture',kwargs['metadata']['emerald_scan_lifecycle'])

    def test_existing_released_copy_does_not_get_a_new_clock_on_retry(self):
        from azure.core.exceptions import ResourceExistsError
        released=URI.replace('/quarantine/','/released/')
        token,_=issue_lifecycle(SECRET,released,'support',SHA)
        adapter=self.blob_adapter(token)
        adapter.read_clean=Mock(return_value=b'isolated fixture')
        blob=adapter.client.get_blob_client.return_value; blob.url=released
        blob.upload_blob.side_effect=ResourceExistsError()
        blob.download_blob.return_value.readall.return_value=b'isolated fixture'
        first=adapter.release('file.pdf','version')
        second=adapter.release('file.pdf','version')
        self.assertEqual(first['scan_deadline'],second['scan_deadline'])
        blob.get_blob_properties.return_value.metadata={}
        with self.assertRaises(Unavailable): adapter.release('file.pdf','version')

    def test_application_upload_passes_existing_session_expiry_not_a_fresh_period(self):
        from test_backend import WorkflowTests,pdf
        helper=WorkflowTests(); backend=helper.backend()
        expiry=datetime.now(timezone.utc)+timedelta(minutes=5)
        backend.session=Mock(return_value=('owner',{'csrf':'isolated-csrf','expires_at':expiry}))
        helper.blobs.put.return_value={'id':'file','name':'file.pdf','etag':'version','uri':URI}
        import os
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'true'}):
            backend.upload('cookie','isolated-csrf',pdf(),'resume.pdf')
        self.assertEqual(helper.blobs.put.call_args.kwargs['owner_expires_at'],expiry)
        self.assertEqual(helper.blobs.put.call_args.kwargs['kind'],'resume')
        helper.repo.create_upload.assert_called_once()

    def test_unknown_or_expired_receipt_never_calls_sql_or_creates_upload(self):
        repo=Mock(); blobs=Mock(); blobs.scan_lifecycle.return_value=None
        settings=SimpleNamespace(blob_endpoint='https://isolated.blob.core.windows.net',quarantine='quarantine',released_container='released')
        event=SimpleNamespace(topic='topic',event_type='Microsoft.Security.MalwareScanningResult',id='event',get_json=lambda:{'blobUri':URI,'eTag':'version','scanResultType':'No threats found'})
        self.assertFalse(EventGridAdapter('topic',repo,settings,blobs).handle_authenticated_trigger(event))
        repo.scan_result.assert_not_called(); repo.create_upload.assert_not_called()
        event.topic='forged'
        with self.assertRaises(Denied): EventGridAdapter('topic',repo,settings,blobs).handle_authenticated_trigger(event)

    def test_sql_discards_expired_receipt_before_opening_connection(self):
        connect=Mock(); repo=SqlRepository(connect)
        self.assertFalse(repo.scan_result('event',URI,'version',True,datetime.now(timezone.utc)-timedelta(seconds=1)))
        connect.assert_not_called()
        with self.assertRaises(Invalid): repo.scan_result('event',URI,'version',True,None)

    def test_sql_race_expiring_during_connection_cannot_insert(self):
        connection=Mock(); cursor=connection.cursor.return_value
        cursor.fetchone.side_effect=[None,None]
        repo=SqlRepository(lambda:connection)
        self.assertFalse(repo.scan_result('event',URI,'version',True,datetime.now(timezone.utc)+timedelta(minutes=1)))
        statement=cursor.execute.call_args.args[0]
        self.assertIn('WHERE ?>SYSUTCDATETIME()',statement)
        self.assertNotIn('INSERT dbo.Uploads',str(cursor.execute.call_args_list))

    def test_registration_uses_original_dates_not_sql_registration_time(self):
        connection=Mock(); repo=SqlRepository(lambda:connection); c=connection.cursor.return_value
        now=datetime.now(timezone.utc); created=now-timedelta(minutes=2)
        record={'id':'file','session_hash':'owner','kind':'resume','uri':URI,'name':URI.rsplit('/',1)[-1],'etag':'version',
                'sha256':SHA,'size':1,'extension':'.pdf','created_at':created,
                'scan_deadline':created+timedelta(minutes=10),'expires_at':now+timedelta(minutes=30)}
        with repo.transaction() as cursor: repo.add_upload(cursor,record)
        statement,values=c.execute.call_args.args
        self.assertNotIn('DATEADD',statement)
        self.assertEqual(values[-4:-1],(created,record['scan_deadline'],record['expires_at']))
        record['scan_deadline']=now-timedelta(seconds=1)
        with self.assertRaises(Denied): repo.add_upload(c,record)

    def test_cleanup_and_migration_have_no_receipt_time_reset_or_unknown_backfill(self):
        connection=Mock(); SqlRepository(lambda:connection).prepare_cleanup()
        inbox=[call.args[0] for call in connection.cursor.return_value.execute.call_args_list if 'DELETE i FROM dbo.ScanInbox' in call.args[0]][0]
        self.assertIn('i.ExpiresAt<=SYSUTCDATETIME()',inbox)
        self.assertNotIn('ReceivedAt',inbox)
        migration=Path('sql/010_scan_lifecycle.sql').read_text(encoding='utf-8-sig')
        self.assertIn('IF EXISTS(SELECT 1 FROM dbo.ScanInbox)',migration)
        self.assertIn('THROW 50041',migration)
        self.assertIn('ExpiresAt datetime2 NOT NULL',migration)
        self.assertNotIn('UPDATE dbo.ScanInbox',migration)

if __name__=='__main__': unittest.main()
