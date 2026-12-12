"""Unseen wording and counterexamples; no cloud calls or private résumé text."""
from datetime import date
import unittest
from emerald.parsing import parse_profile
from emerald.matching import Policy,score_job
from emerald.experience_source import parse_experience
from emerald.experience_rules import job_experience_key,reviewed_job_rule
from emerald.errors import Invalid
from emerald.education_logic import requirement_from_source

TODAY=date(2026,12,7)
def parse(text,job):return parse_profile(text,Policy(),{},TODAY,jobs=[job])
def skill(text,wanted):
    j={'job_id':'unseen','required_skills':[wanted]}
    return score_job(parse(text,j),j,Policy())['components']['skills']
def job(source,education=None):
    months,rule,spec,_=parse_experience(source)
    return {'job_id':'unseen','required_months':months,'experience_rule':rule,'experience_requirements':spec,'education_source_text':education or 'Not stated'}
def role(duties,start='Jan 2023',end='Present',title='Social Worker'):
    return f'EXPERIENCE\n{title}\n{start} - {end}\n{duties}\n'

class SocialCloud(unittest.TestCase):
    def test_window_not_a_second_minimum(self):
        j=job('At least one (1) year recent urban acute-care experience within the past three years; relevant fast-paced crisis-response social-work experience also considered.')
        self.assertEqual(j['required_months'],12);self.assertIsNone(j['experience_requirements'])
        self.assertEqual(j['experience_rule']['lookback_months'],36)
    def test_recency_clips_old_months(self):
        j=job('1 year social work experience within 3 years')
        p=parse(role('Provided psychosocial assessments for patients.','Jan 2022','Jan 2025'),j)
        self.assertEqual(p['experience_months'][job_experience_key(j)],13)
        p=parse(role('Provided psychosocial assessments for patients.','Jan 2015','Jan 2020'),j)
        self.assertIsNone(p['experience_months'])
    def test_crisis_alternative_but_not_urban_inference(self):
        j=job('1 year recent urban acute-care experience within 3 years; relevant fast-paced crisis-response social-work experience also considered.')
        p=parse(role('Delivered crisis intervention and psychosocial assessments for emergency department patients.'),j)
        self.assertEqual(p['experience_months'][job_experience_key(j)],36)
        only=job('1 year urban acute-care experience within 3 years')
        p=parse(role('Provided psychosocial assessments for hospital patients.'),only)
        self.assertIsNone(p['experience_months'])
    def test_social_work_not_any_patient_care(self):
        j=job('1 year social work experience')
        self.assertIsNone(parse(role('Provided care plans for patients.',title='Registered Nurse'),j)['experience_months'])
    def test_developmental_pay_not_second_mandatory_minimum(self):
        j=job('2 years post-graduate related clinical experience; candidates with less than 2 years may be considered at the developmental pay scale.')
        self.assertEqual(j['required_months'],24);self.assertIsNone(j['experience_requirements'])
        self.assertTrue(j['experience_rule']['post_qualification'])
    def test_post_qualification_months_need_degree_and_dates(self):
        j=job('2 years post-graduate related clinical experience','Bachelor of Social Work required')
        body=role('Provided counselling and care plans for hospital patients.','Jan 2020')
        self.assertIsNone(parse(body,j)['experience_months'])
        p=parse(body+'EDUCATION\nBSW, Example University, 2024\n',j)
        self.assertEqual(p['experience_months'][job_experience_key(j)],24)
    def test_upper_bound_and_preference_not_minimum(self):
        for source in ['Up to 2 years hands-on AWS experience','Preferred: 2+ years IT Help Desk; no required minimum years stated','Recent graduates welcome; prior full-time experience not required.']:
            self.assertEqual(job(source)['required_months'],0)
        self.assertIsNone(job('Proven commercial support experience; years not stated')['required_months'])
    def test_invalid_windows_refused(self):
        for value in [0,-1,True,'36',1201]:
            j=job('1 year social work experience');j['experience_rule']['lookback_months']=value
            with self.assertRaises(Invalid):reviewed_job_rule(j)
    def test_work_dates_not_summary_years(self):
        j=job('3 years technical support')
        self.assertIsNone(parse('SUMMARY\n10 years technical support experience\n',j)['experience_months'])
        p=parse(role('Resolved server performance issues and diagnosed network outages.',title='Platform Service Specialist'),j)
        self.assertEqual(p['experience_months'][job_experience_key(j)],47)
    def test_ad_and_active_directory_same_but_not_entra(self):
        for wording in ['AD','Active Directory']:
            self.assertEqual(skill('Skills: '+wording,'AD'),100)
        self.assertEqual(skill('Skills: Active Directory','Entra ID'),0)
        self.assertEqual(skill('Skills: Entra ID','Active Directory'),0)
        self.assertEqual(skill('Skills: ad hoc reporting','Active Directory'),0)
    def test_clinical_documentation_from_duty_not_any_document(self):
        self.assertEqual(skill(role('Documented assessments and care plans in the electronic medical record.'),'clinical documentation'),100)
        self.assertEqual(skill(role('Wrote technical documentation for servers.',title='Engineer'),'clinical documentation'),0)
    def test_registration_acronym_full_name_and_claim_context(self):
        for text in ['Registered Social Worker (RSW), NBASW','Registered Social Worker, New Brunswick Association of Social Workers']:
            self.assertEqual(skill(text,'NBASW registration'),100)
            self.assertEqual(skill(text,'New Brunswick Association of Social Workers membership in good standing'),0)
            self.assertEqual(skill(text,'ACSW registration'),0)
    def test_good_standing_is_explicit(self):
        self.assertEqual(skill('Member in good standing, NBASW','New Brunswick Association of Social Workers membership in good standing'),100)
        self.assertEqual(skill('Membership pending, NBASW','NBASW registration'),0)
        self.assertEqual(skill('Formerly registered Social Worker, ACSW','active ACSW registration'),0)
    def test_registered_or_eligible_not_both_and_province_stays(self):
        self.assertEqual(skill('Eligible for registration with ACSW','ACSW registration/eligibility'),100)
        self.assertEqual(skill('Registered Social Worker, NBASW','ACSW registration/eligibility'),0)
    def test_clearance_not_inferred_from_it_work(self):
        self.assertEqual(skill(role('Administered Active Directory and cloud infrastructure.',title='Cloud Engineer'),'Secret-clearance eligibility'),0)
    def test_bsw_msw_fields_and_completion(self):
        j={'job_id':'unseen','education_source_text':'Bachelor of Social Work required'}
        for text in ['BSW, Example University, 2021','MSW, Example University, 2021','Bachelor of Social Work, Example University, 2021']:
            p=parse('EDUCATION\n'+text,j);self.assertEqual(score_job(p,j,Policy())['components']['education'],100)
        for text in ['BSc Computer Science, Example University, 2021','MSW in progress, Example University, expected 2028']:
            self.assertEqual(score_job(parse('EDUCATION\n'+text,j),j,Policy())['components']['education'],0)
    def test_os_language_options_and_conjunctions(self):
        self.assertEqual(skill('Skills: Linux','Windows/Linux'),100)
        self.assertEqual(skill('Skills: Linux','Windows and Linux'),0)
        self.assertEqual(skill('Skills: Python','Python/Bash/PowerShell scripting'),100)
        self.assertEqual(skill('Skills: Python','Python and PowerShell'),0)
    def test_required_and_preferred_stay_separate(self):
        import sys
        from pathlib import Path
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'database/import'))
        from requirements_mapper import skills
        required,preferred,_=skills('Required: AD; Python and SQL. Preferred: Power BI.')
        self.assertEqual(required,['AD','(Python and SQL)']);self.assertEqual(preferred,['Power BI'])

if __name__=='__main__':unittest.main(verbosity=2)
