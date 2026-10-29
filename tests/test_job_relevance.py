"""Isolated per-job rules and artificial text; no services or application data."""
from datetime import datetime,timezone,timedelta,date
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from emerald.experience_rules import job_experience_key,reviewed_job_rule
from emerald.relevance import classify_job_relevance
from emerald.parsing import parse_profile
from emerald.matching import Policy,score_job
from emerald.jobs import validate_job
from emerald.errors import Invalid

TODAY=date(2026,10,22)


def job(identity='isolated-one',titles=None,duties=None):
    return {'job_id':identity,'required_months':24,'experience_rule':{'reviewed':True,
        'accepted_title_phrases':['Recorded role'] if titles is None else titles,
        'duty_rules':duties or []}}


class JobRelevanceTests(unittest.TestCase):
    def profile(self,text,jobs,rules=None):
        return parse_profile(text,Policy(),rules or {},TODAY,jobs=jobs)

    def test_empty_structure_is_a_draft_without_any_rules_or_postings(self):
        empty=json.loads(Path('config/job-relevance.empty.json').read_text())
        self.assertIsNone(empty['required_months'])
        self.assertIs(reviewed_job_rule(empty),None)
        self.assertEqual(empty['experience_rule']['accepted_title_phrases'],[])
        self.assertEqual(empty['experience_rule']['duty_rules'],[])

    def test_reviewed_title_matches_only_its_job_and_merges_overlaps(self):
        first=job(); second=job('isolated-two',['Other role'])
        text='Employment\nRecorded role 01/2020 - 01/2022\n\nRecorded role 01/2021 - 01/2023'
        profile=self.profile(text,[first,second])
        self.assertEqual(profile['experience_months'],{job_experience_key(first):36})
        self.assertIn('experience_unknown',score_job(profile,second,Policy())['flags'])

    def test_duty_requires_all_context_in_the_same_entry(self):
        rule=job(titles=[],duties=[{'phrase':'maintained backups','context_all':['database','production']}])
        text='Experience\nAssistant 01/2020 - 01/2022\nDuties: Maintained backups for production database'
        profile=self.profile(text,[rule])
        self.assertEqual(profile['experience_months'][job_experience_key(rule)],24)
        for value in [text.replace('production ',''),
                      'Experience\nAssistant 01/2020 - 01/2022\nDuties: Maintained backups\n\nOther 01/2020 - 01/2022\nDuties: production database',
                      'Experience\nAssistant 01/2020 - 01/2022\nDuties: Maintained backups\nSkills: production database']:
            self.assertIsNone(self.profile(value,[rule])['experience_months'])

    def test_context_from_employment_title_is_allowed_but_not_project_title(self):
        rule=job(titles=[],duties=[{'phrase':'maintained backups','context_all':['database']}])
        text='Experience\nDatabase assistant 01/2020 - 01/2022\n• Maintained backups'
        self.assertIsNotNone(self.profile(text,[rule])['experience_months'])
        self.assertIsNone(self.profile(text.replace('Experience','Academic Projects'),[rule])['experience_months'])

    def test_academic_title_alone_never_qualifies_but_relevant_duties_can(self):
        rule=job(duties=[{'phrase':'analysed datasets','context_all':[]}])
        text='Academic Projects\nRecorded role 01/2020 - 01/2022'
        self.assertIsNone(self.profile(text,[rule])['experience_months'])
        self.assertEqual(self.profile(text+'\n• Analysed datasets',[rule])['experience_months'][job_experience_key(rule)],24)

    def test_missing_draft_and_non_boolean_review_cannot_use_legacy_categories(self):
        for draft in [None,{}, {'reviewed':False},{'reviewed':'true'},{'reviewed':1}]:
            record={'job_id':'isolated','required_skills':['SQL'],'required_months':24,'experience_key':'legacy'}
            if draft is not None: record['experience_rule']=draft
            profile=self.profile('Employment\nRecorded role 01/2020 - 01/2022',[record],
                {'experience_relevance_terms':{'legacy':['Recorded role']}})
            self.assertIsNone(profile['experience_months'])
            profile['skills']=['sql']
            # Even stale/manually supplied legacy months cannot bypass rule approval.
            profile['experience_months']={'legacy':999,job_experience_key(record):999}
            scored=score_job(profile,record,Policy())
            self.assertEqual(scored['components']['experience'],0)
            self.assertEqual(scored['raw_score'],Fraction(6000,85))
            self.assertIn('experience_unknown',scored['flags'])

    def test_global_catalogue_never_activates_with_or_without_jobs(self):
        for jobs in [None,[]]:
            profile=parse_profile('Recorded role Jan 2020 - Jan 2022',Policy(),
                {'experience_relevance_terms':{'legacy':['Recorded role']}},TODAY,jobs=jobs)
            self.assertIsNone(profile['experience_months'])

    def test_valid_zero_months_is_distinct_from_unknown(self):
        rule=job()
        profile=self.profile('Employment\nRecorded role Jan 2020 - Jan 2020',[rule])
        self.assertEqual(profile['experience_months'][job_experience_key(rule)],0)
        self.assertNotIn('experience_unknown',score_job(profile,rule,Policy())['flags'])
        self.assertIn('experience_unknown',score_job(self.profile('No dates',[rule]),rule,Policy())['flags'])

    def test_explicit_no_experience_required_remains_100_without_rule(self):
        self.assertEqual(score_job({}, {'required_months':0},Policy())['components']['experience'],100)
        self.assertNotIn('experience',score_job({}, {'required_skills':['SQL']},Policy())['components'])

    def test_malformed_approved_rules_fail_closed(self):
        for change in [{'required_months':None},{'required_months':True},
                       {'experience_rule':{'reviewed':True,'accepted_title_phrases':[''],'duty_rules':[]}},
                       {'experience_rule':{'reviewed':True,'accepted_title_phrases':[],'duty_rules':[{'phrase':'backup'}]}},
                       {'experience_rule':{'reviewed':True,'accepted_title_phrases':[],'duty_rules':[]}}]:
            value=job(); value.update(change)
            with self.assertRaises(Invalid): reviewed_job_rule(value)

    def test_job_validation_retains_known_duration_without_relevance_rule(self):
        value={'job_id':'isolated','title':'Recorded title','company':'Recorded employer','location':'Recorded location',
               'source_url':'https://example.invalid/source','url':'https://example.invalid/apply','required_months':24}
        self.assertEqual(validate_job(value)['required_months'],24)
        self.assertNotIn('experience_rule',validate_job(value))

    def test_invalid_dates_skills_lists_and_negation_do_not_qualify(self):
        rule=job(duties=[{'phrase':'maintained backups','context_all':['database']}])
        for text in ['Skills: Recorded role Jan 2020 - Jan 2022',
                     'Employment\nRecorded role 2020 - 2022',
                     'Employment\nRecorded role Jan 2027 - Present',
                     'Employment\nAssistant Jan 2020 - Jan 2022\n• Skills: Recorded role',
                     'Employment\nAssistant Jan 2020 - Jan 2022\nDuties: never maintained backups for database']:
            self.assertIsNone(self.profile(text,[rule])['experience_months'])

    def test_internal_identity_keys_keep_case_and_punctuation_distinct(self):
        self.assertNotEqual(job_experience_key(job('ID-A')),job_experience_key(job('id-a')))
        self.assertNotEqual(job_experience_key(job('ID-A')),job_experience_key(job('ID A')))

    def test_worker_uses_sql_job_rules_and_ignores_global_catalogue(self):
        from test_backend import WorkflowTests,pdf
        helper=WorkflowTests(); backend=helper.backend(); data=pdf()
        backend.rules={'experience_relevance_terms':{'legacy':['Recorded role']}}
        helper.repo.claim_processing.return_value={'name':'file','etag':'version','sha256':hashlib.sha256(data).hexdigest(),
            'extension':'.pdf','lease_token':'lease','expires_at':datetime.now(timezone.utc)+timedelta(hours=1)}
        helper.blobs.read_clean.return_value=data
        helper.read.extract.return_value='Employment\nRecorded role Jan 2020 - Jan 2022'
        helper.repo.jobs.return_value=[{'job_id':'isolated','required_months':24}]
        with patch.dict(os.environ,{'EMERALD_WORKERS_ENABLED':'true'}): self.assertTrue(backend.process('id'))
        self.assertIsNone(helper.repo.complete.call_args.args[2]['experience_months'])
        self.assertEqual(helper.repo.complete.call_args.args[3],[])


if __name__=='__main__': unittest.main()
