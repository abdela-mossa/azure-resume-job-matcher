"""M6.4 route/privacy checks; synthetic state doubles, no cloud providers."""
import os
import unittest
from unittest.mock import Mock,patch
from app import app
from emerald.errors import Denied,Unavailable


class AutomaticResultsTests(unittest.TestCase):
    def setUp(self):
        self.backend=Mock()
        self.backend.session.return_value=('synthetic',{'csrf':'synthetic-csrf'})
        self.env=patch.dict(os.environ,{'EMERALD_BACKEND_ENABLED':'true','EMERALD_SECRET':'m64-test-only-'*5})
        self.env.start();self.addCleanup(self.env.stop)
        p=patch('app.get_backend',return_value=self.backend);p.start();self.addCleanup(p.stop)
        self.client=app.test_client()

    def test_completed_processing_redirects_to_existing_owned_results_without_post(self):
        self.backend.status.return_value={'state':'completed'}
        self.backend.results.return_value=({'state':'completed','result_state':'empty'},[])
        response=self.client.get('/processing',follow_redirects=True)
        self.assertEqual(len(response.history),1)
        self.assertEqual(response.history[0].headers['Location'],'/results')
        self.assertIn(b'No qualifying matches',response.data)
        self.assertNotIn(b'View results',response.data)
        self.backend.results.assert_called_once()
        self.backend.upload.assert_not_called()
        self.assertIn('no-store',response.headers['Cache-Control'])

    def test_in_progress_states_poll_only_confirmed_status(self):
        for state in ('waiting','queued','processing'):
            self.backend.status.return_value={'state':state}
            response=self.client.get('/processing')
            self.assertEqual(response.status_code,200)
            self.assertIn(('data-processing-state="'+state+'"').encode(),response.data)
            self.assertIn(b'data-results-url="/results"',response.data)
            self.assertNotIn('Location',response.headers)

    def test_failures_expiry_and_unknown_states_never_redirect_to_success(self):
        for state in ('failed','timed-out','expired','unrecognized'):
            self.backend.status.return_value={'state':state}
            response=self.client.get('/processing')
            self.assertEqual(response.status_code,200)
            self.assertNotIn('Location',response.headers)
            self.assertNotIn(b'View results',response.data)

    def test_second_or_expired_session_cannot_follow_redirect_to_someones_results(self):
        self.backend.status.side_effect=Denied('private')
        self.backend.results.side_effect=Denied('private')
        for path in ('/processing','/results'):
            response=self.client.get(path+'?state=completed&results_confirmed=true')
            self.assertEqual(response.status_code,200)
            self.assertNotIn('Location',response.headers)
            self.assertIn(b'expired',response.data)
            self.assertNotIn(b'private',response.data)

    def test_completion_status_does_not_fabricate_unavailable_results(self):
        self.backend.status.return_value={'state':'completed'}
        self.backend.results.side_effect=Unavailable('private SQL detail')
        response=self.client.get('/processing',follow_redirects=True)
        self.assertIn(b'Results unavailable',response.data)
        self.assertNotIn(b'private SQL detail',response.data)
        self.assertNotIn(b'data-processing-state=',response.data)
        self.assertEqual(len(response.history),1)

    def test_pending_results_page_keeps_its_confirmed_polling_contract(self):
        self.backend.results.return_value=({'state':'queued'},[])
        response=self.client.get('/results')
        self.assertIn(b'data-processing-state="queued"',response.data)
        self.assertIn(b'/static/processing.js',response.data)
        self.backend.upload.assert_not_called()

    def test_status_api_returns_no_results_or_navigation_from_client_parameters(self):
        self.backend.status.return_value={'state':'completed','private':'must not expose'}
        response=self.client.get('/processing/status?results_url=https://example.invalid')
        self.assertEqual(response.json,{'state':'completed'})
        self.assertIn('no-store',response.headers['Cache-Control'])


if __name__=='__main__':unittest.main()
