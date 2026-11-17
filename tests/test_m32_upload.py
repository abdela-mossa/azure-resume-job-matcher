"""Focused Web contract checks; real ODBC/Azurite proof is recorded separately."""
from dataclasses import replace
from io import BytesIO
import os,re,unittest
from unittest.mock import patch
from emerald.config import Settings
from emerald.errors import Unavailable
from app import app

class UploadContractTests(unittest.TestCase):
    def settings(self):
        return Settings(**{k:'' for k in Settings.__dataclass_fields__})

    def resume_settings(self):
        return replace(self.settings(),region='westus2',secret='synthetic-local-only-'*4,
            sql_server='fixture.database.windows.net',sql_database='fixture',
            blob_endpoint='https://fixture.blob.core.windows.net',resume_quarantine='resume-quarantine',
            scan_topic='fixture',queue_endpoint='https://fixture.queue.core.windows.net',
            queue='resume-processing',read_endpoint='https://fixture.cognitiveservices.azure.com')

    def test_resume_uses_purpose_container_without_legacy_or_support_settings(self):
        self.resume_settings().validate('resume')

    def test_legacy_container_does_not_substitute_for_resume_configuration(self):
        with self.assertRaises(Unavailable):
            replace(self.resume_settings(),resume_quarantine='',quarantine='legacy-quarantine').validate('resume')

    def test_conflicting_storage_purposes_fail_closed(self):
        with self.assertRaises(Unavailable):
            replace(self.resume_settings(),support_quarantine='resume-quarantine').validate('resume')

    def test_unexpected_validator_failure_returns_safe_reference_and_closes_stream(self):
        with patch.dict(os.environ,{'EMERALD_BACKEND_ENABLED':'false','EMERALD_SECRET':'synthetic-local-only-'*4}):
            with patch('app.validate_format',side_effect=RuntimeError('PRIVATE_SYNTHETIC_MARKER')):
                with self.assertLogs('emerald.upload',level='WARNING') as logs:
                    response=app.test_client().post('/',data={'resume':(BytesIO(b'%PDF-1.4\n%%EOF'),'synthetic.pdf')})
        self.assertEqual(response.status_code,503)
        self.assertIn(b'could not be completed',response.data)
        reference=re.search(rb'Error reference: <strong>([0-9a-f-]{36})</strong>',response.data)
        self.assertIsNotNone(reference)
        self.assertIn(reference[1].decode(),''.join(logs.output))
        self.assertNotIn('PRIVATE_SYNTHETIC_MARKER',''.join(logs.output))
        self.assertNotIn(b'PRIVATE_SYNTHETIC_MARKER',response.data)
