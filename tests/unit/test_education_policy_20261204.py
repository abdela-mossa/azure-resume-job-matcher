from datetime import date
import unittest
from emerald.education_logic import evaluate, requirement_state
from emerald.matching import Policy,score_job
from emerald.parsing import parse_profile
P=Policy()
def profile(level='master',field='computer science',status='completed'):
 return {'skills':['python'],'qualifications':[{'qualification':level,'fields':[field],'status':status}],'education':[level] if status=='completed' else []}
class EducationPolicy(unittest.TestCase):
 def test_no_requirement_full_component_and_exact_explanation(self):
  for raw in (None,'','Not stated','None','No education requirement stated'):
   r=score_job({'skills':['python'],'education':[]},{'required_skills':['Python','SQL'],'education_source_text':raw},P)
   self.assertEqual(r['components']['education'],100)
   self.assertEqual(r['score'],60)
   self.assertIn('No education requirement stated',r['strengths'])
 def test_default_does_not_make_empty_job_scorable(self):self.assertIsNone(score_job({'skills':[]},{},P))
 def test_unparsed_is_unclear_not_absent(self):
  for raw in ('Unknown','N/A','Appropriate qualifications are essential'):
   r=score_job(profile(),{'required_skills':['Python'],'education_source_text':raw},P)
   self.assertEqual(r['components']['education'],0);self.assertIn('education_unclear',r['flags'])
 def test_preferred_only_is_not_mandatory(self):self.assertEqual(requirement_state({'education_source_text':'Bachelor preferred'})[0],'none')
 def test_higher_completed_degree_same_subject(self):
  self.assertEqual(evaluate(profile(),{'education_source_text':'BSc in Computer Science required'},P)['score'],100)
 def test_degree_meets_general_secondary_minimum_not_vocational_subject(self):
  self.assertEqual(evaluate(profile(),{'education_source_text':'High School Diploma/GED required; Bachelor preferred'},P)['score'],100)
  self.assertEqual(evaluate(profile(),{'education_source_text':'Diploma in Accounting required'},P)['score'],0)
 def test_equivalent_formal_names(self):
  for raw in ('BSc in Computer Science','Bachelor of Science in Computer Science'):
   self.assertEqual(evaluate(profile('bachelor'),{'education_source_text':raw},P)['score'],100)
 def test_unrelated_subject_not_awarded(self):self.assertEqual(evaluate(profile(),{'education_source_text':'Bachelor in Accounting required'},P)['score'],0)
 def test_unknown_subject_not_invented(self):
  self.assertEqual(evaluate({'education':['master']},{'education_source_text':'Bachelor in Accounting'},P)['score'],0)
 def test_in_progress_does_not_meet_completed(self):self.assertEqual(evaluate(profile(status='in_progress'),{'education_source_text':'Completed BSc in Computer Science required'},P)['score'],0)
 def test_current_month_distinct_from_completed(self):
  p=profile(status='near_completion')
  self.assertEqual(evaluate(p,{'education_source_text':'BSc in Computer Science'},P)['path'],'near_completion')
  self.assertEqual(evaluate(p,{'education_source_text':'Completed BSc in Computer Science'},P)['score'],0)
 def test_related_field_only_when_allowed(self):
  p=profile(field='information systems')
  self.assertEqual(evaluate(p,{'education_source_text':'BSc in Computer Science'},P)['score'],0)
  self.assertEqual(evaluate(p,{'education_source_text':'BSc in Computer Science or related field'},P)['score'],100)
 def test_unspecified_equivalent_work_not_automatic_credit(self):
  self.assertEqual(evaluate(profile(field='accounting'),{'job_id':'unspecified-equivalence','education_source_text':'Computer Science degree or equivalent experience'},P)['score'],0)
 def test_explicit_equivalent_work_path(self):
  from emerald.experience_rules import job_experience_key
  j={'job_id':'education-alternative','education_source_text':'Computer Science degree or equivalent experience; 4 years can replace degree'}
  p=profile(field='accounting');p['education_equivalent_months']={job_experience_key(j):48}
  self.assertEqual(evaluate(p,j,P)['path'],'equivalent_experience')
  p['education_equivalent_months']={job_experience_key(j):47};self.assertEqual(evaluate(p,j,P)['score'],0)
 def test_equivalent_work_is_computed_only_from_dated_relevant_entries(self):
  j={'job_id':'equivalence-dated','title':'Data Analyst','education_source_text':'Computer Science degree or equivalent experience; 4 years can replace degree'}
  text='Employment\nAnalyst Jan 2020 - Jan 2024\nAnalyzed structured datasets and interpreted findings.'
  p=parse_profile(text,P,{},date(2026,12,4),jobs=[j]);self.assertEqual(evaluate(p,j,P)['path'],'equivalent_experience')
  text='Employment\nAnalyst 2020 - 2024\nAnalyzed structured datasets and interpreted findings.'
  p=parse_profile(text,P,{},date(2026,12,4),jobs=[j]);self.assertEqual(evaluate(p,j,P)['score'],0)
 def test_unseen_resume_qualification_abbreviation(self):
  j={'education_source_text':'Bachelor of Science in Computer Science required'}
  p=parse_profile('Education\nMSc Computer Science, awarded June 2020',P,{},date(2026,12,4),jobs=[j])
  self.assertEqual(evaluate(p,j,P)['score'],100)
 def test_results_page_no_requirement_and_unclear_labels(self):
  from pathlib import Path
  from jinja2 import Environment,FileSystemLoader,select_autoescape
  env=Environment(loader=FileSystemLoader(Path(__file__).resolve().parents[2]/'web-app/templates'),autoescape=select_autoescape())
  env.filters['job_link']=lambda s:s;env.filters['salary_display']=lambda j:'Not specified'
  template=env.get_template('presentation/_results.html')
  for raw,expected in [('Not stated','No education requirement stated'),('Appropriate qualification essential','Education (unclear)')]:
   j={'job_id':'display-check','required_skills':['Python'],'education_source_text':raw,'title':'Example','company':'Example','url':''}
   r=score_job(profile(),j,P);html=template.render(matches=[dict(j,**r)],state='ready',results_confirmed=True,url_for=lambda s:'/'+s)
   self.assertIn(expected,html)
if __name__=='__main__':unittest.main()
