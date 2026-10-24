"""Advertised salary fixtures only; SQL contracts are not real SQL execution."""
from datetime import datetime,timezone,timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from unittest.mock import Mock,patch
import json
import unittest
from flask import render_template
from app import app
from emerald.salary import salary_values,salary_display
from emerald.jobs import validate_maintenance
from emerald.matching import Policy,score_job,match_jobs
from emerald.repository import SqlRepository
from emerald.errors import Invalid

JOB={'job_id':'salary-fixture-only','title':'Isolated role','company':'Isolated employer',
 'location':'Canada','source_url':'https://example.invalid/source','url':'https://example.invalid/apply',
 'required_skills':['Python'],'preferred_skills':None,'required_months':0,'education_requirement':'bachelor'}

class SalaryTests(unittest.TestCase):
    def test_optional_and_partial_values(self):
        self.assertEqual(salary_values({}),dict(salary_min=None,salary_max=None,salary_period=None,salary_currency=None))
        self.assertEqual(salary_display({}),'Salary not provided.')
        self.assertEqual(salary_display({'salary_currency':'CAD','salary_period':'annual'}),'Salary not provided.')
        for values,expected in [({'salary_min':35},'35'),
            ({'salary_min':35,'salary_currency':'USD'},'USD 35'),
            ({'salary_min':35,'salary_period':'hourly'},'35 per hour'),
            ({'salary_min':70000,'salary_max':90000,'salary_period':'annual','salary_currency':'CAD'},'CAD 70,000–90,000 per year'),
            ({'salary_min':35,'salary_period':'hourly','salary_currency':'USD'},'USD 35 per hour')]:
            self.assertEqual(salary_display(values),expected)
        self.assertIsNone(salary_values({'salary_min':'','salary_period':' ','salary_currency':''})['salary_min'])

    def test_decimals_zero_and_formatting(self):
        for value,expected in [('35.5000','35.50'),('35.1250','35.125'),('0.0001','0.0001'),
                               (0,'0'),('-0.0000','0'),('70000.25','70,000.25'),
                               (Decimal('999999999999999.9999'),'999,999,999,999,999.9999')]:
            self.assertEqual(salary_display({'salary_min':value}),expected)
        value=salary_values({'salary_min':Decimal('35.1250'),'salary_max':Decimal('45.5000')})
        self.assertIsInstance(value['salary_min'],str)
        self.assertEqual(Decimal(value['salary_min']),Decimal('35.1250'))
        self.assertEqual(salary_display(value),'35.125–45.50')

    def test_invalid_amounts_cannot_be_rounded_or_guessed(self):
        for value in (-1,'-0.0001',True,'NaN','Infinity','-Infinity','35.12345',
                      '1000000000000000',[],{},'$35','35,000'):
            with self.subTest(value=repr(value)):
                with self.assertRaises(Invalid): salary_values({'salary_min':value})
        for values in ({'salary_min':40,'salary_max':35},{'salary_max':35},
                       {'salary_min':35,'salary_period':'weekly'},
                       {'salary_min':35,'salary_currency':'$'},
                       {'salary_min':35,'salary_currency':'<script>'}):
            with self.assertRaises(Invalid): salary_values(values)
        self.assertEqual(salary_display({'salary_min':'bad'}),'Salary unavailable.')

    def test_country_cannot_supply_currency_or_convert_period(self):
        values={**JOB,'salary_min':35,'salary_period':'hourly'}
        reviewed=validate_maintenance(values,True,True,True)
        self.assertIsNone(reviewed['salary_currency'])
        self.assertEqual(reviewed['salary_min'],'35')
        self.assertEqual(salary_display(reviewed),'35 per hour')
        self.assertEqual(validate_maintenance(JOB,True,True,True),JOB)

    def test_salary_does_not_change_weights_threshold_or_ties(self):
        policy=Policy(); profile={'skills':['python'],'education':['bachelor'],'experience_months':None}
        baseline=score_job(profile,JOB,policy)
        rich=score_job(profile,{**JOB,'salary_min':'999999.1234'},policy)
        self.assertEqual(baseline['raw_score'],rich['raw_score'])
        weighted={**JOB,'required_skills':['a','b','c','d','e']}
        partial={'skills':['a','b','c'],'education':None,'experience_months':None}
        self.assertEqual(score_job(partial,weighted,policy)['raw_score'],Fraction(61))
        self.assertEqual(score_job(partial,{**weighted,'salary_min':'1000000'},policy)['raw_score'],Fraction(61))
        for field in ('score','components','strengths','gaps','flags','_skills'):
            self.assertEqual(baseline[field],rich[field])
        low={**JOB,'job_id':'a','salary_min':'1'}; high={**JOB,'job_id':'b','salary_min':'999999'}
        self.assertEqual([m['job_id'] for m in match_jobs(profile,[high,low],policy)],['a','b'])
        # Existing exact threshold: 60% skills only qualifies regardless of salary.
        job={**JOB,'required_skills':['a','b','c','d','e'],'required_months':None,'education_requirement':None}
        for skills,qualifies in [(['a','b','c'],True),(['a','b'],False)]:
            profile={'skills':skills,'education':None,'experience_months':None}
            self.assertEqual(bool(match_jobs(profile,[job],policy)),qualifies)
            self.assertEqual(bool(match_jobs(profile,[{**job,'salary_min':'1000000'}],policy)),qualifies)

class SalaryIntegrationTests(unittest.TestCase):
    def test_reader_uses_relational_salary_and_job_details_without_old_json_backfill(self):
        repo=SqlRepository(lambda:None)
        row={'JobId':JOB['job_id'],'JobDetails':json.dumps({**JOB,'salary_min':'999999','salary_currency':'CAD'}),
             'EmployerJobId':None,'Title':JOB['title'],'Company':JOB['company'],'Location':JOB['location'],'SourceUrl':JOB['source_url'],'ApplicationUrl':JOB['url'],'PostingDate':None,'SalaryMin':Decimal('35.1250'),'SalaryMax':None,'SalaryPeriod':'hourly','SalaryCurrency':None}
        repo.query=Mock(return_value=[row])
        job=repo.jobs()[0]
        self.assertEqual(job['salary_min'],'35.1250')
        self.assertIsNone(job['salary_currency'])
        self.assertEqual(salary_display(job),'35.125 per hour')
        self.assertIn('JobDetails,SalaryMin,SalaryMax,SalaryPeriod,SalaryCurrency',repo.query.call_args.args[0])
        self.assertNotIn('Payload',repo.query.call_args.args[0])
        row.update(SalaryMin=None,SalaryPeriod=None)
        self.assertEqual(salary_display(repo.jobs()[0]),'Salary not provided.')

    def test_maintenance_omitted_salary_preserves_values_and_explicit_null_clears(self):
        connection=Mock(); repo=SqlRepository(lambda:connection)
        repo.add_reviewed_jobs([JOB]); statement,parameters=connection.cursor.return_value.execute.call_args.args
        self.assertIn('@JobDetails=?',statement)
        self.assertNotIn('@Payload',statement)
        self.assertEqual(parameters[5:],(False,None,None,None,None))
        repo.add_reviewed_jobs([{**JOB,'salary_min':None}])
        self.assertEqual(connection.cursor.return_value.execute.call_args.args[1][5:],(True,None,None,None,None))
        repo.add_reviewed_jobs([{**JOB,'salary_min':Decimal('35.1250'),'salary_period':'hourly'}])
        self.assertEqual(connection.cursor.return_value.execute.call_args.args[1][5:],(True,'35.1250',None,'hourly',None))
        self.assertNotIn('salary_min',json.loads(connection.cursor.return_value.execute.call_args.args[1][1]))

    def test_actual_snapshot_storage_and_result_card_preserve_decimal_salary(self):
        policy=Policy(); matches=match_jobs({'skills':['python'],'education':['bachelor'],'experience_months':None},
            [validate_maintenance({**JOB,'salary_min':Decimal('35.1250'),'salary_currency':'USD','salary_period':'hourly'})],policy)
        connection=Mock(); cursor=connection.cursor.return_value; cursor.fetchone.return_value=('file',)
        repo=SqlRepository(lambda:connection); repo.complete('file','lease',{},matches)
        writes=[c for c in cursor.execute.call_args_list if c.args[0].startswith('INSERT dbo.Results')]
        saved=writes[0].args[1][-1]
        self.assertEqual(json.loads(saved)['salary_min'],'35.1250')
        repo.query=Mock(return_value=[{'Payload':saved}])
        loaded=repo.results('file','owner')
        with app.test_request_context('/'):
            html=render_template('presentation/_results.html',state='ready',results_confirmed=True,matches=loaded)
        self.assertIn('USD 35.125 per hour',html)
        self.assertIn('100.0%',html)
        self.assertIn(JOB['url'],html)
        self.assertIn('r.Payload',repo.query.call_args.args[0])

    def test_old_saved_results_without_salary_render_safely(self):
        legacy={**JOB,'score':85,'strengths':[],'gaps':[]}
        with app.test_request_context('/'):
            html=render_template('presentation/_results.html',state='ready',results_confirmed=True,matches=[legacy])
        self.assertIn('Salary not provided.',html)
        self.assertIn('85.0%',html)
        with app.test_request_context('/'):
            html=render_template('presentation/_results.html',state='ready',results_confirmed=True,matches=[{**legacy,'salary_min':35,'salary_currency':'<script>'}])
        self.assertNotIn('<script>',html)
        self.assertIn('Salary unavailable.',html)

class SalaryMigrationTests(unittest.TestCase):
    def test_jobs_only_metadata_rename_no_row_rewrite_or_other_payload_rename(self):
        sql=Path('sql/011_jobs_details_salary.sql').read_text(encoding='utf-8')
        schema=sql.split("EXEC(N'CREATE OR ALTER PROCEDURE")[0]
        self.assertIn("@objname=N'dbo.Jobs.Payload',@newname=N'JobDetails'",schema)
        self.assertNotIn('UPDATE dbo.Jobs',schema)
        self.assertNotIn('JSON_MODIFY',sql)
        for other in ('Profiles','Results','Outbox'):
            self.assertNotIn('ALTER TABLE dbo.'+other,sql)
            self.assertNotIn('dbo.'+other+'.Payload',sql)
        for text in ('Version=11','Version BETWEEN 1 AND 10','VALUES(11)',"COL_LENGTH('dbo.Jobs','JobDetails') IS NOT NULL",
                     'SalaryMin decimal(19,4) NULL','SalaryMax decimal(19,4) NULL',
                     'CK_Jobs_SalaryRange','SalaryMax>=SalaryMin','SalaryProvided',
                     '@JobDetails nvarchar(max)','JobDetails=@JobDetails','ELSE SalaryMin END'):
            self.assertIn(text,sql)
        self.assertNotIn('CREATE TABLE',sql)
        self.assertLess(sql.index('EXEC sys.sp_rename'),sql.index("EXEC(N'CREATE OR ALTER"))
        self.assertLess(sql.index("EXEC(N'CREATE OR ALTER"),sql.index('VALUES(11)'))
        # Existing history intentionally still creates the old name before 011.
        self.assertIn('Payload nvarchar(max)',Path('sql/001_initial.sql').read_text())

if __name__=='__main__': unittest.main()
