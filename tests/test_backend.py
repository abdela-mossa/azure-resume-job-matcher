"""Isolated artificial inputs/fakes only here. No local database and no service calls."""
from datetime import datetime,timedelta,timezone,date
from fractions import Fraction
from io import BytesIO
import hashlib
import json
import os
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
from zipfile import ZipFile
from pypdf import PdfWriter
from PIL import Image
from emerald.errors import Invalid,Denied,Unavailable,PolicyRequired
from emerald.matching import Policy,normalise_profile,score_job,match_jobs,completed_months
from emerald.parsing import parse_profile,phrase_in
from emerald.documents import validate_document,bound_extracted_text
from emerald.jobs import validate_job,years_to_months
from emerald.security import SessionTokens,owns,digest,check_csrf,event_log
from emerald.support import validate_support
from emerald.repository import SqlRepository
from emerald.service import Backend,AwaitingScan
from emerald.azure_adapters import EventGridAdapter,BoardsAdapter
from emerald.analytics import processing_counts
from app import app


def pdf(pages=1):
    writer=PdfWriter()
    for _ in range(pages): writer.add_blank_page(width=100,height=100)
    out=BytesIO(); writer.write(out); return out.getvalue()

def docx(text):
    out=BytesIO()
    with ZipFile(out,'w') as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('word/document.xml','<document xmlns="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><t>'+text+'</t></document>')
    return out.getvalue()

class MatchingTests(unittest.TestCase):
    def setUp(self): self.policy=Policy()
    def test_approved_skill_distinctions_and_wording(self):
        p=normalise_profile({'skills':['  C++  ','AZURE SQL','Python 3.11']},self.policy)
        j={'job_id':'one','required_skills':['C','C++','C#','Azure','Azure SQL','Python 3.10']}
        r=score_job(p,j,self.policy)
        self.assertEqual(r['raw_score'],Fraction(100,3))
        self.assertIn('  C++  ',' '.join(r['strengths']))
        self.assertFalse(phrase_in('C++ Azure SQL','C'))
        self.assertFalse(phrase_in('Python 3.11','Python 3.10'))
    def test_weights_renormalisation_unknown_and_zero(self):
        from emerald.experience_rules import job_experience_key
        j={'job_id':'isolated-reviewed','required_skills':['SQL','Python'],'required_months':24,
           'experience_rule':{'reviewed':True,'accepted_title_phrases':['Recorded title'],'duty_rules':[]},'education_requirement':'bachelor'}
        p=normalise_profile({'skills':['SQL'],'experience_months':{job_experience_key(j):12},'education':['master']},self.policy)
        self.assertEqual(score_job(p,j,self.policy)['raw_score'],Fraction(115,2))
        self.assertEqual(score_job(p,{'required_months':0},self.policy)['raw_score'],100)
        self.assertEqual(score_job(p,{'education_requirement':'bachelor'},self.policy)['raw_score'],100)
        self.assertIsNone(score_job(p,{},self.policy))
        unknown=score_job(normalise_profile({},self.policy),{'required_months':12,'experience_key':'data'},self.policy)
        self.assertEqual(unknown['score'],0); self.assertIn('experience_unknown',unknown['flags'])
    def test_education_hierarchy_and_distinct_alternatives(self):
        for requirement,candidate,expected in [('bachelor','master',100),('master','doctorate',100),('master','bachelor',0),('certificate','diploma',0),('postgraduate diploma','master',0),(['diploma','bachelor'],'diploma',100)]:
            p=normalise_profile({'education':[candidate]},self.policy)
            self.assertEqual(score_job(p,{'education_requirement':requirement},self.policy)['score'],expected)
        with self.assertRaises(PolicyRequired): score_job(p,{'education_requirement':'equivalent experience'},self.policy)
    def test_exact_threshold_ranking_and_maximum(self):
        p=normalise_profile({'skills':['one','two','three']},self.policy)
        jobs=[{'job_id':str(i),'required_skills':['one','two','three','four','five']} for i in range(8)]
        found=match_jobs(p,jobs,self.policy)
        self.assertEqual(len(found),5); self.assertEqual([r['job_id'] for r in found],['0','1','2','3','4'])
        self.assertEqual(found[0]['score'],60)
        self.assertEqual(match_jobs(p,[{'job_id':'bad','required_skills':['one','two','three','four','five','six']}],self.policy),[])
        jobs[0]['active']=False; self.assertEqual(match_jobs(p,jobs,self.policy)[0]['job_id'],'1')
    def test_rounding_does_not_qualify_below_threshold(self):
        skills=[str(i) for i in range(10001)]
        p=normalise_profile({'skills':['a']},self.policy)
        # A component score just below 60 rounds to 60.0 but must be excluded.
        p['skills']=skills[:6000]
        j={'job_id':'x','required_skills':skills}
        r=score_job(p,j,self.policy); self.assertEqual(r['score'],60.0)
        self.assertLess(r['raw_score'],60); self.assertEqual(match_jobs(p,[j],self.policy),[])
    def test_nonoverlapping_completed_months_and_unknowns(self):
        self.assertEqual(completed_months([(0,12),(6,18),(20,22)]),20)
        from emerald.experience_rules import job_experience_key
        job={'job_id':'isolated-reviewed','required_months':24,'experience_rule':{'reviewed':True,'accepted_title_phrases':['data analyst'],'duty_rules':[]}}
        rules={'skill_terms':{'C++':[]}}
        profile=parse_profile('C++\n\nData Analyst Jan 2020 - Jan 2022',self.policy,rules,date(2023,1,1),jobs=[job])
        self.assertEqual(profile['experience_months'][job_experience_key(job)],24)
        self.assertIsNone(profile['education'])
    def test_job_validation_does_not_invent_requirements(self):
        j=validate_job({'job_id':'reviewed','title':'Senior engineer','company':'Employer','location':'CA','source_url':'https://example.invalid/source','url':'https://example.invalid/apply'})
        self.assertNotIn('required_months',j)
        self.assertEqual(years_to_months('1.5'),18)
        self.assertIsNone(years_to_months(None))
        with self.assertRaises(Invalid): years_to_months('Senior')

class DocumentTests(unittest.TestCase):
    def test_pdf_page_limit_and_encryption(self):
        self.assertEqual(validate_document(pdf(5),'resume.pdf')['pages'],5)
        with self.assertRaises(Invalid): validate_document(pdf(6),'resume.pdf')
        w=PdfWriter(); w.add_blank_page(100,100); w.encrypt('test-only'); b=BytesIO(); w.write(b)
        with self.assertRaises(Invalid): validate_document(b.getvalue(),'file.pdf')
    def test_docx_limits_and_external_content(self):
        self.assertEqual(validate_document(docx('a'*15000),'resume.docx')['characters'],15000)
        with self.assertRaises(Invalid): validate_document(docx('a'*15001),'resume.docx')
        with self.assertRaises(Invalid): validate_document(docx('<!DOCTYPE x>'),'resume.docx')
    def test_attachment_types_signatures_and_size(self):
        b=BytesIO(); Image.new('RGB',(2,2)).save(b,format='PNG')
        self.assertEqual(validate_document(b.getvalue(),'a.png',resume=False)['type'],'image')
        for data,name in [(b'not an image','a.png'),(docx('text'),'a.docx'),(b'x'*(5*1024*1024+1),'a.pdf')]:
            with self.assertRaises(Invalid): validate_document(data,name,resume=False)
    def test_text_bounds_and_profile_shape(self):
        with self.assertRaises(Invalid): bound_extracted_text('a'*100001)
        with self.assertRaises(Invalid): normalise_profile({'name':'personal'},Policy())

class SecurityTests(unittest.TestCase):
    def test_signatures_and_exact_expiry(self):
        tokens=SessionTokens('test-only-secret-'*3); sid,cookie=tokens.issue()
        self.assertEqual(tokens.read(cookie),sid)
        with self.assertRaises(Denied): tokens.read(cookie+'tampered')
        now=datetime.now(timezone.utc)
        self.assertEqual(owns({'session_hash':digest(sid),'expires_at':now+timedelta(seconds=1)},sid,now)['session_hash'],digest(sid))
        for row in [{'session_hash':digest('another'),'expires_at':now+timedelta(days=1)},{'session_hash':digest(sid),'expires_at':now}]:
            with self.assertRaises(Denied): owns(row,sid,now)
    def test_csrf_and_safe_logs(self):
        check_csrf('test-only','test-only')
        with self.assertRaises(Denied): check_csrf('test-only','other')
        logger=Mock(); event_log(logger,'failed','secret-not-a-uuid',password='never',count=1)
        text=str(logger.info.call_args)
        self.assertNotIn('secret-not-a-uuid',text); self.assertNotIn('never',text)
    def test_web_csrf_cookie_and_missing_service_fail_closed(self):
        with patch.dict(os.environ,{'EMERALD_SECRET':'test-only-secret-'*3,'EMERALD_BACKEND_ENABLED':'false'}):
            c=app.test_client(); page=c.get('/').get_data(as_text=True)
            import re
            token=re.search('name="csrf_token" value="([^"]+)"',page)[1]
            r=c.post('/contact',data={'csrf_token':'wrong'})
            self.assertEqual(r.status_code,400)
            r=c.post('/contact',data={'csrf_token':token})
            self.assertEqual(r.status_code,503); self.assertNotIn(b'Your request has been received',r.data)
            self.assertEqual(c.head('/health/ready').status_code,503)

class RepositoryTests(unittest.TestCase):
    def connection(self):
        c=Mock(); c.cursor.return_value=Mock(); return c
    def test_parameters_and_commit(self):
        c=self.connection(); repo=SqlRepository(lambda:c)
        repo.query_write('UPDATE dbo.Jobs SET Title=? WHERE JobId=?',"a'; DROP TABLE x;--",'id')
        args=c.cursor.return_value.execute.call_args[0]
        self.assertEqual(args[0],'UPDATE dbo.Jobs SET Title=? WHERE JobId=?')
        self.assertIn('DROP TABLE',args[1][0]); c.commit.assert_called_once(); c.close.assert_called_once()
    @patch("emerald.repository.require_support_schema", return_value=None)
    def test_rollback_and_no_receipt_on_failure(self, _schema):
        c=self.connection(); c.cursor.return_value.execute.side_effect=RuntimeError('test-only SQL failure')
        repo=SqlRepository(lambda:c)
        with self.assertRaisesRegex(RuntimeError, '^test-only SQL failure$'):
            repo.support_receipt('owner','key',{},[])
        c.rollback.assert_called_once(); c.commit.assert_not_called(); c.close.assert_called_once()
    # Exercise the retained transaction algorithm with fake SQL only. The real
    # release refusal is tested separately without patching this boundary.
    @patch("emerald.repository.require_support_schema", return_value=None)
    def test_duplicate_support_returns_existing_after_commit(self, _schema):
        c=self.connection(); c.cursor.return_value.fetchone.return_value=('existing-receipt','same')
        result=SqlRepository(lambda:c).support_receipt('owner','key',{'_request_hash':'same'},[])
        self.assertEqual(result,'existing-receipt'); c.commit.assert_called_once()
        self.assertFalse(any('INSERT dbo.SupportRequests' in str(call) for call in c.cursor.return_value.execute.call_args_list))
    def test_scan_correlation_and_late_scan_sql_gate(self):
        c=self.connection(); c.cursor.return_value.fetchone.side_effect=[None,('event',),None]
        repo=SqlRepository(lambda:c)
        self.assertTrue(repo.scan_result('event','https://example.invalid/a','etag',True,datetime.now(timezone.utc)+timedelta(minutes=5)))
        calls=str(c.cursor.return_value.execute.call_args_list)
        self.assertIn("COLLATE Latin1_General_100_BIN2=?",calls); self.assertIn("INSERT dbo.ScanInbox",calls)
        self.assertNotIn('INSERT dbo.Outbox',calls)
    def test_processing_cas_requires_clean_expiry_and_lease(self):
        repo=SqlRepository(lambda:None); repo.query=Mock(return_value=[])
        self.assertIsNone(repo.claim_processing('id'))
        sql=repo.query.call_args[0][0]
        for part in ("ScanState='Clean'","ExpiresAt>SYSUTCDATETIME()","LeaseToken=NEWID()","Attempts<?"):
            self.assertIn(part,sql)

class WorkflowTests(unittest.TestCase):
    def backend(self):
        settings=SimpleNamespace(secret='test-only-secret-'*3,region='canadacentral',validate=Mock())
        self.repo=Mock(); self.blobs=Mock(); self.queue=Mock(); self.read=Mock(); self.boards=Mock()
        b=Backend(settings,self.repo,self.blobs,self.queue,self.read,self.boards,Policy(),{})
        return b
    def test_no_processing_without_claimed_clean_row(self):
        b=self.backend(); self.repo.claim_processing.return_value=None
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'true','EMERALD_WORKERS_ENABLED':'true'}): self.assertFalse(b.process('id'))
        self.blobs.read_clean.assert_not_called(); self.read.extract.assert_not_called()
    def test_gate_closed_stops_worker(self):
        b=self.backend()
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'false','EMERALD_WORKERS_ENABLED':'false'}):
            with self.assertRaises(Unavailable): b.process('id')
        self.repo.claim_processing.assert_not_called()
    def test_changed_file_never_extracts(self):
        b=self.backend(); self.repo.claim_processing.return_value={'name':'a','etag':'e','sha256':'incorrect','extension':'.pdf','lease_token':'lease','expires_at':datetime.now(timezone.utc)+timedelta(hours=1)}
        self.blobs.read_clean.return_value=pdf()
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'true','EMERALD_WORKERS_ENABLED':'true'}):
            with self.assertRaises(Denied): b.process('id')
        self.read.extract.assert_not_called(); self.repo.complete.assert_not_called(); self.repo.fail_processing.assert_called_once()
    def test_authenticated_event_topic_and_exact_reference(self):
        repo=Mock(); blobs=Mock(); deadline=datetime.now(timezone.utc)+timedelta(minutes=5)
        blobs.scan_lifecycle.return_value={'scan_deadline':deadline}
        adapter=EventGridAdapter('expected-topic',repo,None,blobs)
        event=SimpleNamespace(topic='wrong',event_type='Microsoft.Security.MalwareScanningResult',id='event',get_json=lambda:{'blobUri':'uri','eTag':'etag','scanResultType':'No threats found'})
        with self.assertRaises(Denied): adapter.handle_authenticated_trigger(event)
        repo.scan_result.assert_not_called()
        event.topic='expected-topic'; adapter.handle_authenticated_trigger(event)
        repo.scan_result.assert_called_with('event','uri','"etag"',True,deadline)
        event.get_json=lambda:{'blobUri':'uri','eTag':'etag','scanResultType':'Not scanned'}
        adapter.handle_authenticated_trigger(event); repo.scan_result.assert_called_with('event','uri','"etag"',False,deadline)
    # Isolate pending-scan behavior behind the closed production support gate.
    @patch("emerald.service.require_support_schema", return_value=None)
    def test_pending_or_release_copy_does_not_reach_boards(self, _schema):
        b=self.backend(); self.repo.support.return_value={'BoardItemId':None}; self.repo.pending_attachments.return_value=True
        item={'id':'outbox','lease_token':'lease','kind':'support','aggregate_id':'id','payload':'{}','attempt':1}
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'true','EMERALD_WORKERS_ENABLED':'true'}):
            with self.assertRaises(AwaitingScan): b.transfer(item)
        self.boards.ensure_case.assert_not_called()
    def test_outbox_failures_retry_not_ack(self):
        b=self.backend(); self.repo.claim_outbox.side_effect=[[{'id':'id','lease_token':'lease','expires_at':datetime.now(timezone.utc)+timedelta(hours=1)}],[]]
        b.transfer=Mock(side_effect=Unavailable('test-only'))
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'true','EMERALD_WORKERS_ENABLED':'true'}):
            with self.assertRaises(Unavailable): b.pump()
        self.repo.retry_outbox.assert_called_once_with('id','lease'); self.repo.ack_outbox.assert_not_called()
    def test_ambiguous_boards_delivery_never_recreates(self):
        settings=SimpleNamespace(boards_org='org',boards_project='project',boards_marker='Custom.EmeraldId')
        adapter=BoardsAdapter(settings,Mock(),Mock()); adapter._request=Mock(return_value={'workItems':[]})
        with self.assertRaises(Unavailable): adapter.ensure_case('00000000-0000-0000-0000-000000000001',{},[],allow_create=False)
        self.assertEqual(adapter._request.call_count,1)
    def test_support_limits_and_documented_counts(self):
        fields={'category':'privacy','email':'a@example.invalid','subject':'question','message':'x'*2000}
        self.assertEqual(validate_support(fields,[])['message'],fields['message'])
        with self.assertRaises(Invalid): validate_support({**fields,'message':'x'*2001},[])
        with self.assertRaises(Invalid): validate_support(fields,[1,2,3])
        with self.assertRaises(Invalid): validate_support({**fields,'category':'invented'},[])
        now=datetime.now(timezone.utc)
        events=[{'time':now,'state':'completed'},{'time':now,'state':'waiting'}]
        self.assertEqual(processing_counts(events,now,now+timedelta(days=1)),{'completed':1,'failed':0})

    def test_successful_worker_uses_real_adapter_contract_then_deletes_source(self):
        b=self.backend(); data=pdf()
        self.repo.claim_processing.return_value={'name':'a','etag':'e','sha256':hashlib.sha256(data).hexdigest(),'extension':'.pdf','lease_token':'lease','expires_at':datetime.now(timezone.utc)+timedelta(hours=1)}
        self.blobs.read_clean.return_value=data
        self.read.extract.return_value='Explicit test-only input'
        self.repo.jobs.return_value=[]
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'true','EMERALD_WORKERS_ENABLED':'true'}):
            self.assertTrue(b.process('id'))
        self.repo.complete.assert_called_once()
        self.assertEqual(self.repo.complete.call_args.kwargs,{'no_jobs':True})
        self.blobs.delete.assert_called_once_with('a','e')
        self.repo.fail_processing.assert_not_called()
    def test_database_lookup_failure_never_deletes_orphan(self):
        b=self.backend(); self.repo.claim_outbox.return_value=[]
        self.blobs.orphan_candidates.return_value=[{'uri':'uri','etag':'e','role':'quarantine','name':'a'}]
        self.repo.has_blob.side_effect=Unavailable('test-only failure')
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'true','EMERALD_WORKERS_ENABLED':'true'}):
            with self.assertRaises(Unavailable): b.cleanup()
        self.blobs.delete.assert_not_called()
    @patch("emerald.repository.require_support_schema", return_value=None)
    def test_different_content_cannot_reuse_receipt_key(self, _schema):
        c=RepositoryTests().connection()
        c.cursor.return_value.fetchone.return_value=('receipt','original-hash')
        with self.assertRaises(Invalid):
            SqlRepository(lambda:c).support_receipt('owner','key',{'_request_hash':'changed'},[])
        c.rollback.assert_called_once(); c.commit.assert_not_called()
