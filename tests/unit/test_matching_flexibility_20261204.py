"""Evidence-backed alternative/conjunction and role-local counterexamples."""
from datetime import date
from fractions import Fraction
import unittest
from emerald.matching import Policy,score_job
from emerald.parsing import parse_profile
from emerald.skill_requirements import requirement,evaluate
from emerald.experience_rules import job_experience_key
from emerald.experience_semantics import satisfies,performed
P=Policy()
def parse(text,jobs):return parse_profile(text,P,{},date(2026,12,4),jobs=jobs)
def result(text,expr):
 j={'job_id':'unseen-test-job','required_skills':[expr]};return score_job(parse(text,[j]),j,P)
def role(duties,academic=False):return {'duties':duties,'academic':academic,'title':'Unfamiliar role','period':{}}
class Alternatives(unittest.TestCase):
 def test_python_or_r_either_counts(self):
  for expr in ('Python/R','Python or R','Python and/or R'):
   for s in ('Python','R'):self.assertEqual(result('Skills: '+s,expr)['components']['skills'],100,(expr,s))
 def test_python_and_r_requires_both(self):
  for expr in ('Python and R','both Python and R','both Python/R'):
   self.assertEqual(result('Skills: Python',expr)['components']['skills'],0);self.assertEqual(result('Skills: Python, R',expr)['components']['skills'],100)
 def test_power_bi_or_metabase_either_counts(self):
  for s in ('Power BI','Metabase','Microsoft Power BI'):self.assertEqual(result('Skills: '+s,'Power BI/Metabase or similar analytics tools')['components']['skills'],100)
 def test_explicit_similar_only_bi_family(self):
  self.assertEqual(result('Skills: Tableau','Power BI/Metabase or similar analytics tools')['components']['skills'],100)
  self.assertEqual(result('Skills: Excel','Power BI/Metabase or similar analytics tools')['components']['skills'],0)
  self.assertEqual(result('Skills: Tableau','Power BI/Metabase')['components']['skills'],0)
 def test_power_bi_and_metabase_still_both(self):
  self.assertEqual(result('Skills: Power BI','Power BI and Metabase')['components']['skills'],0)
  self.assertEqual(result('Skills: Power BI, Metabase','Power BI and Metabase')['components']['skills'],100)
 def test_product_and_expression_language_both(self):
  self.assertEqual(result('Skills: Power BI','Power BI/DAX')['components']['skills'],0)
  self.assertEqual(result('Skills: Power BI, DAX','Power BI/DAX')['components']['skills'],100)
 def test_nested_boolean_preserves_and(self):
  self.assertEqual(result('Skills: R, SQL','Python/R and SQL')['components']['skills'],100)
  self.assertEqual(result('Skills: R','Python/R and SQL')['components']['skills'],0)
 def test_protected_slash_abbreviations_are_atomic(self):
  for value in ('CI/CD','TCP/IP','PL/SQL'):self.assertIn('term',requirement(value))
 def test_related_skill_is_not_same_skill(self):
  for a,b in [('SQL','SQL Server'),('Python','PySpark'),('Spark','PySpark'),('Azure','AWS'),('ELT','ETL')]:self.assertEqual(result('Skills: '+a,b)['components']['skills'],0)
 def test_methods_or_vs_and(self):
  self.assertEqual(result('Skills: trend analysis','statistical modeling/trend analysis')['components']['skills'],100)
  self.assertEqual(result('Skills: trend analysis','statistical modeling and trend analysis')['components']['skills'],0)
 def test_negated_or_learning_names_not_counted(self):
  for t in ('Skills: no Python; without R','Learning to use Python; never used R'):self.assertEqual(result(t,'Python/R')['components']['skills'],0)
 def test_display_weights_unchanged(self):
  j={'job_id':'different-test-job','required_skills':['SQL','Python'],'required_months':0,'education_requirement':'master'}
  r=score_job({'skills':['sql'],'education':['master']},j,P);self.assertEqual(r['score'],70)
class FunctionalEvidence(unittest.TestCase):
 def test_actions_and_tools_not_title_or_exact_sentence(self):
  a=role(['Analyzed datasets to identify trends.','Created dashboards using Power BI.'])
  self.assertTrue(satisfies('analytics and visualization tools',a))
 def test_both_domains_required_same_role(self):
  self.assertFalse(satisfies('analytics and visualization tools',role(['Analyzed datasets.'])))
  self.assertFalse(satisfies('analytics and visualization tools',role(['Created Power BI dashboards.'])))
 def test_summary_tools_cannot_supply_months(self):
  j={'job_id':'experience-role-test','required_months':24,'experience_rule':{'reviewed':True,'accepted_title_phrases':[],'duty_rules':[{'phrase':'analytics and visualization tools','context_all':[]}]}}
  p=parse('Skills: Power BI, SQL\nEmployment\nCoordinator Jan 2020 - Jan 2023\nAnalyzed datasets.',[j]);self.assertIsNone((p['experience_months'] or {}).get(job_experience_key(j)))
 def test_separate_roles_cannot_supply_conjunction(self):
  j={'job_id':'experience-role-test','required_months':24,'experience_rule':{'reviewed':True,'accepted_title_phrases':[],'duty_rules':[{'phrase':'analytics and visualization tools','context_all':[]}]}}
  p=parse('Employment\nCoordinator Jan 2020 - Jan 2023\nAnalyzed datasets.\n\nWriter Jan 2016 - Jan 2019\nCreated dashboards using Power BI.',[j]);self.assertIsNone((p['experience_months'] or {}).get(job_experience_key(j)))
 def test_named_title_with_unrelated_duties_not_enough(self):self.assertFalse(satisfies('analytics and visualization tools',role(['Watered plants.'])))
 def test_teaching_and_learning_do_not_become_professional_months(self):
  for duties in (['Taught students to analyze datasets and build dashboards using Power BI.'],['Studied data analytics and visualization.']):self.assertFalse(satisfies('analytics and visualization tools',role(duties)))
  self.assertFalse(satisfies('analytics and visualization tools',role(['Analyzed datasets.','Built dashboards using Power BI.'],True)))
 def test_specific_industry_not_discarded(self):
  a=role(['Analyzed datasets.'])
  self.assertFalse(satisfies('data analysis',a,source_scope='Data Analyst in P&C insurance'))
  self.assertTrue(satisfies('data analysis',role(['Analyzed insurance datasets. P&C reporting.']),source_scope='Data Analyst in P&C insurance'))
 def test_explicit_noun_duty_with_tool_counts(self):
  self.assertTrue(satisfies('analytics and visualization tools',role(['Analyzed datasets.','Reports and visualizations using IBM Cognos and Excel.'])))
  self.assertFalse(satisfies('analytics and visualization tools',role(['Analyzed datasets.','Viewed reports using Power BI.'])))
 def test_model_accuracy_not_personal_accuracy(self):self.assertEqual(result('Achieved 90% model accuracy.','accuracy')['components']['skills'],0)
 def test_supported_data_validation_counts(self):
  self.assertEqual(result('Employment\nReviewer Jan 2020 - Jan 2023\nValidated data against source records.','accuracy')['components']['skills'],100)
 def test_compound_claim_needs_both_qualities(self):
  self.assertEqual(result('Strong analytical thinking and problem-solving skills.','analytical problem solving')['components']['skills'],100)
  self.assertEqual(result('Strong analytical thinking.','analytical problem solving')['components']['skills'],0)
 def test_no_agentic_work_from_chatgpt_mention(self):self.assertEqual(result('Skills: ChatGPT','agentic optimized workflows')['components']['skills'],0)
 def test_no_generic_technical_years_from_gardening(self):self.assertFalse(satisfies('cloud engineering',role(['Maintained a garden.'])))
 def test_production_is_not_inferred_from_model_project(self):
  self.assertFalse(satisfies('machine learning',role(['Built predictive models.']),source_scope='Five years production ML development'))
  self.assertTrue(satisfies('machine learning',role(['Built predictive models in production.']),source_scope='Five years production ML development'))
 def test_suite_equivalence_does_not_invent_individual_apps(self):
  self.assertEqual(result('Skills: Microsoft 365','Microsoft Office')['components']['skills'],100)
  self.assertEqual(result('Skills: Microsoft 365','PowerPoint')['components']['skills'],0)
 def test_examples_are_not_additional_mandatory_products(self):
  self.assertEqual(result('Skills: IBM Cognos','analytical/reporting tools such as SPSS')['components']['skills'],100)
  self.assertEqual(result('Skills: IBM Cognos','SPSS')['components']['skills'],0)
 def test_specific_host_or_code_control_accepts_git_not_any_tool(self):
  self.assertEqual(result('Skills: Git','GitHub/code control')['components']['skills'],100)
  self.assertEqual(result('Skills: Excel','GitHub/code control')['components']['skills'],0)
 def test_work_evidence_supports_reasoning_and_detail(self):
  text='Employment\nUnfamiliar role Jan 2020 - Jan 2022\nInterpreted datasets to identify trends.\nVerified data against source records.'
  for value in ('analytical ability','attention to detail','data quality'):
   self.assertEqual(result(text,value)['components']['skills'],100)
  self.assertEqual(result('Viewed a dataset.','analytical ability')['components']['skills'],0)
 def test_noun_data_validation_not_model_accuracy(self):
  text='Employment\nUnfamiliar role Jan 2020 - Jan 2022\nSupported ETL, including data ingestion and validation.'
  self.assertEqual(result(text,'accuracy')['components']['skills'],100)
  self.assertEqual(result('Achieved 95% model accuracy.','accuracy')['components']['skills'],0)
 def test_unknown_slash_requires_all_not_one(self):
  self.assertEqual(result('Skills: Terraform','Terraform/Ansible/CloudFormation')['components']['skills'],0)
  self.assertEqual(result('Skills: Terraform, Ansible, CloudFormation','Terraform/Ansible/CloudFormation')['components']['skills'],100)
 def test_modeling_and_integration_are_not_one_skill(self):
  self.assertEqual(result('Skills: Data Modeling','data modeling/integration')['components']['skills'],0)
  self.assertEqual(result('Skills: Data Modeling, Data Integration','data modeling/integration')['components']['skills'],100)
if __name__=='__main__':unittest.main()
