"""M4.4 SSR/API gate on the accepted Web checkout and disposable SQL/Blob.

Opt in only from the project root with EMERALD_M44_LOCAL=true and prepared
ignored .artifacts/module4-m44-local/local_app.py. No browser PASS is claimed.
"""
from pathlib import Path
from io import BytesIO
import importlib.util
import json
import os
import re
import unittest

ROOT=Path.cwd()
OUT=ROOT/'.artifacts/module4-m44-local'


@unittest.skipUnless(os.environ.get('EMERALD_M44_LOCAL')=='true',
                     'Explicit prepared disposable Web route required')
class ResultsWebGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('m44_web_harness',OUT/'local_app.py')
        cls.h=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.h)
        cls.results=[]
    @classmethod
    def tearDownClass(cls):
        if not hasattr(cls,'results'):return
        (OUT/'case-results.json').write_text(json.dumps({'cases':cls.results,
            'web_source':str(cls.h.WEB),'database':cls.h.route.DATABASE,'real_sql_blob':True,
            'browser_gate':'PENDING owner checks','azure_calls':False,'worker_calls':False},indent=2))
        cls.h.client.close()
    def setUp(self):
        self.h.unavailable=False;self.h.jobs();self.client=self.h.app.test_client()
    def get(self,path,**kwargs):return self.client.get(path,base_url='https://localhost',**kwargs)
    def scenario(self,name):return self.get('/__local/m44/scenario/'+name,follow_redirects=True)

    def test_01_honest_confirmed_states(self):
        for name,heading in [('waiting','Waiting for security checks'),('queued','In the queue'),
                ('processing','Processing your resume'),('ready','Your job matches'),
                ('failed','We could not complete your request'),('timed-out','Your request timed out'),
                ('empty','No qualifying matches'),('no-jobs','No active job postings'),
                ('expired','Your results have expired'),('unavailable','Request unavailable')]:
            with self.subTest(state=name):
                response=self.scenario(name);self.assertEqual(response.status_code,200)
                self.assertIn(heading,response.get_data(as_text=True))
                if name not in {'ready'}:self.assertNotIn(b'M44 Synthetic full vacancy',response.data)
        self.results.append({'case':'waiting/queued/processing/completed/failed/timeout/empty/no-jobs/expired/unavailable','pass':True})

    def test_02_loading_results_revalidate_and_show_exact_saved_matches(self):
        self.scenario('queued')
        response=self.get('/results');self.assertIn(b'data-processing-state="queued"',response.data)
        self.assertIn(b'/static/processing.js',response.data)
        self.get('/__local/m44/advance/ready')
        response=self.get('/results');body=response.get_data(as_text=True)
        with self.h.app.test_request_context('/'):
            # Ownership cookie is read by the real request; inspect the current
            # stored completed rows only for comparison, never manufacture HTML.
            rows=self.h.repo.query("SELECT TOP(1) UploadId,SessionHash FROM dbo.Uploads WHERE State='completed' ORDER BY CompletedAt DESC")
        saved=self.h.repo.results(str(rows[0]['UploadId']),rows[0]['SessionHash'])
        self.assertEqual([m['score'] for m in saved],[100.0,70.0])
        for match in saved:
            for text in [match['title'],f"{match['score']:.1f}%",*match['strengths'],*match['gaps']]:
                self.assertIn(text,body)
            self.assertIn('href="'+match['url']+'"',body)
        self.assertEqual(body.count('aria-labelledby="job-'),2)
        self.assertIn('CAD 42.50',body);self.assertIn('per hour',body)
        self.assertIn('Salary not provided.',body)
        self.assertIn('rel="noopener noreferrer"',body)
        self.assertNotIn('data-processing-state=',body)
        self.results.append({'case':'loading results to actual saved matches, scores/explanations/salary/links','pass':True,
            'scores':[100.0,70.0]})

    def test_03_second_session_and_expiry_deny_results(self):
        self.scenario('ready')
        owner=self.get('/results');self.assertIn(b'M44 Synthetic full vacancy',owner.data)
        stranger=self.h.app.test_client()
        self.assertNotIn(b'M44 Synthetic full vacancy',stranger.get('/results',base_url='https://localhost').data)
        self.assertNotIn(b'M44 Synthetic full vacancy',stranger.get('/results?state=ready&results_confirmed=1',base_url='https://localhost').data)
        expired=self.scenario('expired');self.assertNotIn(b'M44 Synthetic full vacancy',expired.data)
        self.assertEqual(self.get('/processing/status').status_code,410)
        self.results.append({'case':'second session/query-state forgery/expired upload','pass':True})

    def test_04_unavailable_status_is_not_completion_and_can_recover(self):
        self.scenario('queued')
        self.get('/__local/m44/availability/off')
        response=self.get('/processing/status');self.assertEqual(response.status_code,503)
        self.assertEqual(response.json,{'state':'unavailable'})
        self.assertIn(b'Try loading status again',self.get('/processing').data)
        self.assertIn(b'Try loading results again',self.get('/results').data)
        self.get('/__local/m44/availability/on')
        self.assertEqual(self.get('/processing/status').json,{'state':'queued'})
        self.results.append({'case':'unavailable does not imply success; session preserved on recovery','pass':True})

    def test_05_analytics_matches_actual_disposable_sql(self):
        self.h.jobs()
        counts=self.h.repo.job_analytics()
        self.assertEqual(counts['active_total'],2)
        self.assertEqual(counts['country_counts'],[{'label':'Canada','count':1},{'label':'United States','count':1}])
        response=self.get('/analytics');body=response.get_data(as_text=True)
        self.assertIn('<dd>2</dd>',body);self.assertIn('Canada',body);self.assertIn('United States',body)
        self.assertIn(counts['category_counts'][0]['label'],body)
        self.h.jobs(False)
        self.assertIn(b'There are no active job postings.',self.get('/analytics').data)
        self.h.unavailable=True
        self.assertIn(b'Job statistics unavailable',self.get('/analytics').data)
        self.results.append({'case':'actual SQL analytics/zero/unavailable distinct','pass':True,'active_total':2})

    def test_06_m3_upload_and_contact_demo_preserved(self):
        response=self.get('/')
        csrf=re.search(rb'name="csrf_token" value="([^"]+)"',response.data).group(1).decode()
        response=self.client.post('/',base_url='https://localhost',data={
            'csrf_token':csrf,'resume':(BytesIO(self.h.PDF),'synthetic.pdf')},content_type='multipart/form-data')
        self.assertEqual(response.status_code,303)
        self.assertIn(b'Waiting for security checks',self.get('/processing').data)
        contact=self.get('/contact');self.assertIn(b'data-demo="true"',contact.data)
        self.assertIn(b'No request or attachment will be sent.',contact.data)
        self.results.append({'case':'real private upload remains waiting; Contact demo unchanged','pass':True})


class ResultsWebMessageTests(unittest.TestCase):
    def test_no_match_copy_is_exact_and_distinct_from_no_active_jobs(self):
        from flask import render_template
        from app import app
        message=('No jobs met the qualifying threshold this time. Thanks for giving Emerald RSJM a try! '
                 'You can upload an updated resume or come back anytime.')
        with app.test_request_context('/'):
            empty=render_template('presentation/_results.html',state='empty',results_confirmed=True,matches=[])
            no_jobs=render_template('presentation/_results.html',state='no-jobs',results_confirmed=True,matches=[])
        self.assertIn(message,empty)
        self.assertNotIn('No active job postings',empty)
        self.assertIn('No active job postings',no_jobs)
        self.assertNotIn(message,no_jobs)
        self.assertNotIn('No jobs met the qualifying threshold for this request.',empty)


if __name__=='__main__':unittest.main()
