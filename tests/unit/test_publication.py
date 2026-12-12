from pathlib import Path
from io import BytesIO
import importlib.util,json,os,re,subprocess,sys,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]

class Publication(unittest.TestCase):
    def test_pdf_docx_same_actual_matching(self):
        from tests.support.fixture_app import calculate
        results=[]
        for name in ('resume.pdf','resume.docx'):
            matches=calculate((ROOT/'samples'/name).read_bytes(),name)
            results.append([(j['job_id'],j['score']) for j in matches])
        self.assertEqual(results[0],results[1]);self.assertEqual(results[0],[('JOB-SAMPLE-001',100.0),('JOB-SAMPLE-002',75.0)])
    def test_fixture_session_isolation_csrf_consecutive_and_invalid(self):
        from tests.support.fixture_app import create_app
        app=create_app();a=app.test_client();b=app.test_client()
        page=a.get('/');self.assertEqual(page.status_code,200)
        token=re.search(rb'name="csrf_token" value="([^"]+)"',page.data)[1].decode()
        self.assertEqual(a.post('/',data={'resume':(BytesIO(b'bad'),'bad.pdf')}).status_code,403)
        for name in ('resume.docx','resume.pdf'):
            r=a.post('/',data={'csrf_token':token,'resume':(BytesIO((ROOT/'samples'/name).read_bytes()),name)},follow_redirects=True)
            self.assertEqual(r.status_code,200);self.assertIn(b'Data Analyst',r.data);self.assertIn(b'SYNTHETIC TEST FIXTURE',r.data)
        self.assertNotIn(b'Example Cooperative',b.get('/results').data)
        self.assertEqual(a.post('/',data={'csrf_token':token,'resume':(BytesIO(b'bad'),'bad.docx')}).status_code,400)
        self.assertIn(b'Nothing is saved or sent',a.get('/contact').data)
        self.assertEqual(a.get('/analytics').status_code,200)
    def test_configured_origins_not_guessed(self):
        from emerald.deployment_profile import regional_origins,closed_receipt_mapping,public_origin
        with patch.dict(os.environ,{},clear=True):
            self.assertEqual(regional_origins(),{})
            with self.assertRaises(Exception):closed_receipt_mapping(required=True)
        with patch.dict(os.environ,{'EMERALD_CLOSED_RECEIPT_UPLOADS':'{}'},clear=True):self.assertEqual(closed_receipt_mapping(required=True),{})
        for value in ('http://example.org','https://name:secret@example.org','https://example.org/?token=x'):
            with self.assertRaises(Exception):public_origin(value)
        with patch.dict(os.environ,{'EMERALD_REGIONAL_BLOB_ENDPOINTS':json.dumps({'westcentralus':'https://examplewcus.blob.core.windows.net','westus2':'https://examplewus2.blob.core.windows.net'})}):self.assertEqual(len(regional_origins()),2)
    def test_isolated_final_web_zip_and_boundary(self):
        from tools.package import build
        with tempfile.TemporaryDirectory() as work:
            build('web-app',work)
            import zipfile
            stage=Path(work)/'extract';stage.mkdir()
            with zipfile.ZipFile(Path(work)/'web-app.zip') as z:z.extractall(stage)
            code="import sys;sys.path.insert(0,sys.argv[1]);import app;from emerald.support_boundary import sync_boundary;assert sync_boundary('2026-12-01T00:00:00Z');\nfor x in ['', '2026-12-01', 'bad']:\n try: sync_boundary(x)\n except Exception: pass\n else: raise AssertionError('Invalid boundary accepted')\nassert app.app.test_client().get('/health/ready').status_code==503;assert app.app.test_client().get('/api/staff/attachments/00000000-0000-0000-0000-000000000001').status_code!=200"
            env={k:v for k,v in os.environ.items() if not k.startswith(('EMERALD_','AZURE_','IDENTITY_','MSI_'))}
            completed=subprocess.run([sys.executable,'-I','-B','-c',code,str(stage)],cwd=work,env=env,capture_output=True,text=True)
            self.assertEqual(completed.returncode,0,completed.stderr)
    def test_template_has_independent_details_and_safe_links(self):
        text=(ROOT/'web-app/templates/presentation/_results.html').read_text(encoding='utf-8')
        self.assertIn('<details',text);self.assertIn('noopener noreferrer',text)
        self.assertNotIn(' name=',text)
    def test_importer_generated_data_is_nonce_bound(self):
        sys.path.insert(0,str(ROOT/'database/import'))
        from prepare_ssms_workbook import prepare
        from datetime import date
        import uuid
        with tempfile.TemporaryDirectory() as work:
            n=Path(work)/'nonce.txt';n.write_text(str(uuid.uuid4()))
            out=Path(work)/'data.sql'
            text=prepare(ROOT/'samples/jobs.xlsx',date(2026,12,1),date(2026,12,4),n,out)
            self.assertIn('@expectedRows int=3',text);self.assertIn('@workbookRunNonce',text)
    def test_import_contract_matches_worker(self):
        for p in (ROOT/'database/import/matching_contract').glob('*.py'):
            source=ROOT/'azure-functions/emerald'/p.name
            if source.exists() and p.name!='__init__.py':self.assertEqual(p.read_text(encoding='utf-8').strip(),source.read_text(encoding='utf-8').strip(),p.name)

if __name__=='__main__':unittest.main()
