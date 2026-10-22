"""Isolated approved-policy fixtures; no application records or service calls."""
from datetime import date,datetime,timezone
from pathlib import Path
from unittest.mock import Mock
import unittest

from emerald.errors import Invalid,PolicyRequired
from emerald.matching import Policy
from emerald.parsing import parse_profile
from emerald.repository import SqlRepository
from emerald.support_states import state_updates
from emerald.experience_rules import job_experience_key

JOB={'job_id':'isolated-reviewed','required_months':24,'experience_rule':{'reviewed':True,
    'accepted_title_phrases':['data analyst'],'duty_rules':[{'phrase':'analysed datasets','context_all':[]}]}}


class ExperiencePolicyTests(unittest.TestCase):
    def parse(self,text):
        return parse_profile(text,Policy(),{},date(2026,10,21),jobs=[JOB])

    def test_skills_list_and_ambiguous_multi_role_dates_cannot_qualify(self):
        for text in ['Skills: data analyst Jan 2020 - Jan 2022',
                     'Assistant Jan 2020 - Jan 2022\nSkills: data analyst',
                     'Data analyst Jan 2020 - Jan 2022\nUnrelated role Jan 2010 - Jan 2020',
                     'Academic project: data analyst Jan 2020 - Jan 2022',
                     'Academic work Jan 2020 - Jan 2022\nRole: Data analyst',
                     'Skillset: data analyst Jan 2020 - Jan 2022',
                     'Assistant Jan 2020 - Jan 2022\nDuties: no analysed datasets']:
            with self.subTest(text=text):
                self.assertIsNone(self.parse(text)['experience_months'])

    def test_relevant_academic_duties_merge_with_employment(self):
        result=self.parse('Data analyst Jan 2020 - Jan 2022\n\nAcademic project Jan 2021 - Jan 2023\nDuties: Analysed datasets')
        self.assertEqual(result['experience_months'],{job_experience_key(JOB):36})
        evidence=result['experience_sources'][job_experience_key(JOB)][1]['relevance_evidence'][0]
        self.assertEqual(evidence,{'kind':'duties','wording':'Analysed datasets'})

    def test_no_configured_categories_means_unknown(self):
        result=parse_profile('Data analyst Jan 2020 - Jan 2022',Policy(),{},date(2026,10,21))
        self.assertIsNone(result['experience_months'])


class SupportPolicyTests(unittest.TestCase):
    def test_every_source_state_requires_reviewed_mapping(self):
        change={'revision':1,'state':'New','changed_at':'2026-01-01T00:00:00Z'}
        with self.assertRaises(PolicyRequired): state_updates([change],{})
        self.assertEqual(state_updates([change],{'New':'New'})[0]['state'],'New')
        with self.assertRaises(PolicyRequired): state_updates([change],{'New':'Resolved'})

    def test_resolved_remains_in_progress(self):
        change={'revision':1,'state':'Resolved','changed_at':'2026-01-01T00:00:00Z'}
        self.assertEqual(state_updates([change],{})[0]['state'],'In progress')
        with self.assertRaises(PolicyRequired): state_updates([change],{'Resolved':'Closed'})

    def test_migration_maps_resolved_and_protects_evidence(self):
        sql=Path('sql/006_approved_support_stages.sql').read_text(encoding='utf-8')
        self.assertIn("WHEN 'Resolved' THEN 'In progress'",sql)
        self.assertIn('DENY UPDATE',sql)
        self.assertIn('Waiting for requester',sql)


if __name__=='__main__': unittest.main()
