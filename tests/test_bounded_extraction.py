"""Artificial text is confined to these automated tests; no OCR/service calls."""
from datetime import date
import unittest
from unittest.mock import Mock
from emerald.extraction import extract_facts
from emerald.relevance import classify_relevance
from emerald.parsing import parse_profile
from emerald.matching import Policy,initial_education
from emerald.errors import Invalid
from emerald.azure_adapters import ReadAdapter

TODAY=date(2026,10,22)


class BoundedExtractionTests(unittest.TestCase):
    def facts(self,text):
        return extract_facts(text,{'C++':[],'C#':[],'Python':[]},list(initial_education()),TODAY)

    def test_common_headings_preserve_facts_without_classification(self):
        for heading in ['WORK EXPERIENCE','Professional Experience','Employment History','Work History']:
            facts=self.facts(heading+'\nTitle: Recorded role\nDates: Jan 2020 – Jan 2022\nResponsibilities:\n• Maintained recorded systems')
            role=facts['employment'][0]
            self.assertEqual(role['title'],'Recorded role')
            self.assertEqual(role['duties'],['Maintained recorded systems'])
            self.assertEqual(role['period']['end_month']-role['period']['start_month'],24)
            self.assertEqual(classify_relevance(facts['employment'],{}),(None,{}))

    def test_clear_numeric_named_dates_and_present(self):
        for value in ['01/2020 – 01/2022','2020-01 — 2022-01','January 2020 to January 2022','Jan. 2020 - Jan. 2022']:
            period=self.facts('Employment\nRecorded role '+value)['employment'][0]['period']
            self.assertEqual(period['end_month']-period['start_month'],24)
            self.assertEqual(period['source_dates'],value)
        period=self.facts('Employment\nRecorded role 01/2026 - Present')['employment'][0]['period']
        self.assertEqual(period['end_month']-period['start_month'],9)

    def test_ambiguous_invalid_and_full_day_dates_stay_unknown(self):
        for value in ['2020 - 2022','01/02/2020 - 01/02/2022','2020-01-15 - 2022-01-15',
                      '13/2020 - 01/2022','Janitor 2020 - Jan 2022','Jan 2022 - Jan 2020',
                      'Jan 0000 - Jan 2020','Nov 2026 - Present']:
            with self.subTest(value=value):
                self.assertIsNone(self.facts('Employment\nRecorded role '+value)['employment'][0]['period'])

    def test_adjacent_roles_split_only_with_clear_named_section_boundaries(self):
        facts=self.facts('Experience\nFirst role Jan 2020 - Jan 2022\n• First duty\nSecond role Jan 2022 - Jan 2023\n• Second duty')
        self.assertEqual([r['title'] for r in facts['employment']],['First role','Second role'])
        self.assertEqual([r['duties'] for r in facts['employment']],[['First duty'],['Second duty']])
        ambiguous=self.facts('First role Jan 2020 - Jan 2022\nSecond role Jan 2022 - Jan 2023')
        self.assertIsNone(ambiguous['employment'][0]['period'])

    def test_section_boundaries_prevent_skills_from_becoming_duties(self):
        facts=self.facts('Employment\nRole: Assistant\n01/2020 - 01/2022\nSkills: data analyst\nEducation\nBachelor degree (in progress)')
        self.assertEqual(facts['employment'][0]['duties'],[])
        self.assertEqual(classify_relevance(facts['employment'],{'data':['data analyst']}),(None,{}))
        for details in ['• Skills: data analyst','Responsibilities:\n• Technical skills: data analyst']:
            facts=self.facts('Employment\nAssistant Jan 2020 - Jan 2022\n'+details)
            self.assertEqual(classify_relevance(facts['employment'],{'data':['data analyst']}),(None,{}))

    def test_academic_bullets_require_explicit_relevant_duties(self):
        facts=self.facts('Academic Projects\nData analyst Jan 2020 - Jan 2022\n• Analysed datasets')
        self.assertEqual(classify_relevance(facts['employment'],{'data':['analysed datasets']})[0],{'data':24})
        self.assertEqual(classify_relevance(facts['employment'],{'data':['data analyst']})[0],None)

    def test_multiple_role_labels_are_ambiguous_without_date_boundaries(self):
        facts=self.facts('Experience\nRole: First\nRole: Second\nJan 2020 - Jan 2022\nDuties: Analysed datasets')
        self.assertEqual(classify_relevance(facts['employment'],{'data':['analysed datasets']}),(None,{}))

    def test_common_education_sections_and_explicit_completion(self):
        for heading in ['Education','ACADEMIC BACKGROUND','Academic Qualifications','Education & Qualifications']:
            facts=self.facts(heading+"\nBachelor's degree in Computing\nUniversity\nGraduated May 2022")
            self.assertEqual(facts['education'],["bachelor's degree"])
        self.assertEqual(self.facts("Education: Master of Science, awarded 2022")['education'],['master'])

    def test_education_does_not_infer_completion_or_equivalence(self):
        for value in ["Bachelor's degree, 2022", "Bachelor's degree expected 2027", "Bachelor's degree not completed",
                      'BSc, graduated 2022','High school diploma, completed 2022',
                      'Bachelor and Master, graduated 2022']:
            with self.subTest(value=value):
                self.assertIsNone(self.facts('Education\n'+value)['education'])

    def test_separate_qualification_records_do_not_share_completion(self):
        facts=self.facts("Education\nMaster's degree in progress\nBachelor's degree, graduated 2020")
        self.assertEqual(facts['education'],["bachelor's degree"])
        self.assertEqual(self.facts('Academic Qualifications\nAdvanced diploma, awarded 2020')['education'],['advanced diploma'])

    def test_legacy_explicit_completion_and_exact_skill_names(self):
        facts=self.facts("Technical Skills: C++, C#\nCompleted education: Bachelor's degree")
        self.assertEqual(set(facts['skills']),{'C++','C#'})
        self.assertEqual(facts['education'],["bachelor's degree"])

    def test_text_bound_and_existing_profile_contract(self):
        with self.assertRaises(Invalid): self.facts('x'*100001)
        profile=parse_profile('Employment\nData analyst 01/2020 - 01/2022',Policy(),{},TODAY)
        self.assertIsNone(profile['experience_months'])
        self.assertEqual(profile['experience_sources'],{})

    def test_existing_read_adapter_remains_the_only_text_extraction_call(self):
        adapter=object.__new__(ReadAdapter); adapter.client=Mock(); adapter.endpoint='https://example.cognitiveservices.azure.com'; adapter.journal=Mock(); adapter.journal.list_blobs.return_value=[]
        adapter.client.begin_analyze_document.return_value.details={'operation_id':'00000000-0000-0000-0000-000000000001'}
        adapter.client.begin_analyze_document.return_value.result.return_value.content='Recorded text'
        self.assertEqual(adapter.extract(b'isolated test bytes',upload_id='00000000-0000-0000-0000-000000000002',expires_at=__import__('datetime').datetime.now(__import__('datetime').timezone.utc)+__import__('datetime').timedelta(hours=1)),'Recorded text')
        call=adapter.client.begin_analyze_document.call_args
        self.assertEqual(call.args,('prebuilt-read',))
        self.assertEqual(call.kwargs['body'].getvalue(),b'isolated test bytes')
        adapter.client.begin_analyze_document.return_value.result.assert_called_once_with(timeout=120)


if __name__=='__main__': unittest.main()
