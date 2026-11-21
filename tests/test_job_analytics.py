"""SQL doubles/static contracts and route fixtures only; no real database/services."""
from datetime import datetime,timezone,timedelta
from pathlib import Path
import os
import unittest
from unittest.mock import Mock,patch

from app import app
from emerald.analytics import JOB_COUNTS_SQL,job_count_report
from emerald.errors import Unavailable
from emerald.repository import SqlRepository

NOW=datetime(2026,10,22,12,30,tzinfo=timezone.utc)


def aggregates():
    # Artificial aggregate rows are confined to this automated test module.
    return [{'kind':'total','label':None,'count':4},{'kind':'stored_total','label':None,'count':7},{'kind':'inactive_total','label':None,'count':3},
            {'kind':'category','label':'Reviewed category','count':3},
            {'kind':'category','label':'Unknown','count':1},
            {'kind':'country','label':'Canada','count':1},
            {'kind':'country','label':'Canada & United States','count':1},
            {'kind':'country','label':'United States','count':1},
            {'kind':'country','label':'Unknown','count':1}]


class AggregateContractTests(unittest.TestCase):
    def test_real_aggregate_contract_and_retrieval_time(self):
        report=job_count_report(aggregates(),NOW)
        self.assertEqual(report['active_total'],4)
        self.assertEqual(report['last_updated'],'2026-10-22T12:30:00Z')
        self.assertEqual(report['retrieved_at_display'],'2026-10-22 12:30:00')
        self.assertEqual(report['state'],'ready')
        self.assertEqual(sum(row['count'] for row in report['country_counts']),4)
        self.assertEqual(sum(row['count'] for row in report['category_counts']),4)
        self.assertNotIn('daily',report); self.assertNotIn('sessions',report)

    def test_genuine_zero_requires_actual_total_row(self):
        report=job_count_report([{'kind':k,'label':None,'count':0} for k in ('total','stored_total','inactive_total')],NOW)
        self.assertEqual(report['state'],'zero')
        self.assertEqual(report['active_total'],0)
        self.assertEqual(report['country_counts'],[])
        with self.assertRaises(Unavailable): job_count_report([],NOW)

    def test_rejects_partial_negative_duplicate_or_inconsistent_rows(self):
        cases=[aggregates()[1:],aggregates()[:-1],aggregates()+[aggregates()[0]],
               aggregates()+[aggregates()[1]], [{'kind':'total','label':None,'count':-1}],
               [{'kind':'total','label':None,'count':False}],
               [{'kind':'total','label':None,'count':'0'}],
               [{'kind':'total','label':None,'count':0},{'kind':'category','label':'Unknown','count':0}]]
        invalid=aggregates(); invalid[-1]['label']='Inferred country'; cases.append(invalid)
        for rows in cases:
            with self.subTest(rows=rows),self.assertRaises(Unavailable): job_count_report(rows,NOW)
        with self.assertRaises(Unavailable): job_count_report(aggregates(),NOW.replace(tzinfo=None))

    def test_observation_is_normalized_to_utc(self):
        instant=datetime(2026,10,22,8,30,tzinfo=timezone(timedelta(hours=-4)))
        self.assertEqual(job_count_report(aggregates(),instant)['last_updated'],'2026-10-22T12:30:00Z')


class SqlAnalyticsTests(unittest.TestCase):
    def test_one_query_uses_active_pk_rows_and_verified_statement_snapshot(self):
        connection=Mock(); cursor=connection.cursor.return_value
        cursor.description=[('kind',),('label',),('count',)]
        cursor.fetchall.return_value=[tuple(row[k] for k in ('kind','label','count')) for row in aggregates()]
        repository=SqlRepository(lambda:connection)
        with patch('emerald.repository.datetime') as clock:
            clock.now.return_value=NOW
            report=repository.job_analytics()
        self.assertEqual(report['active_total'],4)
        self.assertEqual(cursor.execute.call_count,2)  # transaction SET, then one aggregation batch
        self.assertEqual(cursor.execute.call_args.args,(JOB_COUNTS_SQL,()))
        connection.commit.assert_called_once(); connection.close.assert_called_once()
        for text in ['is_read_committed_snapshot_on=1','j.Active=1','COUNT_BIG(*)','GROUPING SETS','COALESCE','AnalyticsCategoryId']:
            self.assertIn(text,JOB_COUNTS_SQL)
        for forbidden in ['dbo.Sessions','dbo.Uploads','dbo.Profiles','SourceUrl','EmployerJobId','PostingDate','MAX(','Record ID']:
            self.assertNotIn(forbidden,JOB_COUNTS_SQL)

    def test_sql_failure_rolls_back_without_zero_fallback(self):
        connection=Mock(); cursor=connection.cursor.return_value
        cursor.execute.side_effect=[None,RuntimeError('private database failure')]
        with self.assertRaises(RuntimeError): SqlRepository(lambda:connection).job_analytics()
        connection.rollback.assert_called_once(); connection.commit.assert_not_called()
        connection.close.assert_called_once()

    def test_reference_query_and_empty_controlled_list_migration(self):
        self.assertEqual(Path('sql/analytics_counts.sql').read_text(),JOB_COUNTS_SQL)
        migration=Path('sql/007_job_analytics.sql').read_text()
        self.assertIn('CREATE TABLE dbo.AnalyticsCategories',migration)
        self.assertIn('FOREIGN KEY(AnalyticsCategoryId)',migration)
        self.assertIn("'Canada & United States'",migration)
        self.assertNotIn('INSERT dbo.AnalyticsCategories',migration)
        self.assertNotIn('UPDATE dbo.Jobs SET Active',migration)
        self.assertNotIn('experience_key',migration)
        self.assertNotIn('GmailReply',migration)


class AnalyticsRouteTests(unittest.TestCase):
    def backend(self):
        backend=Mock(); backend.session.return_value=('id',{'csrf':'isolated-test-csrf'})
        return backend

    def test_each_request_queries_and_never_reuses_stale_counts(self):
        backend=self.backend()
        backend.job_analytics.side_effect=[job_count_report(aggregates(),NOW),
            job_count_report([{'kind':k,'label':None,'count':0} for k in ('total','stored_total','inactive_total')],NOW+timedelta(seconds=1)),
            Unavailable('private provider detail')]
        with patch.dict(os.environ,{'EMERALD_BACKEND_ENABLED':'true','EMERALD_SECRET':'isolated-test-secret-'*3}),patch('app.get_backend',return_value=backend):
            with app.test_client() as client:
                first=client.get('/analytics'); zero=client.get('/analytics'); failed=client.get('/analytics')
        self.assertEqual(backend.job_analytics.call_count,3)
        html=first.get_data(as_text=True)
        self.assertIn('<dd>4</dd>',html)
        self.assertIn('Canada &amp; United States',html)
        self.assertIn('Counts retrieved at',html)
        self.assertIn('2026-10-22 12:30:00',html)
        self.assertIn('UTC.',html)
        self.assertIn('no-store',first.headers['Cache-Control'])
        self.assertIn(b'There are no active job postings',zero.data)
        self.assertIn(b'<dd>0</dd>',zero.data)
        self.assertIn(b'Job statistics unavailable',failed.data)
        self.assertNotIn(b'<dd>0</dd>',failed.data)
        self.assertNotIn(b'private provider detail',failed.data)
        self.assertNotIn(b'Counts retrieved at',failed.data)

    def test_closed_serving_gate_or_missing_configuration_never_queries(self):
        backend=self.backend(); backend.require_serving.side_effect=Unavailable('inactive region')
        with patch.dict(os.environ,{'EMERALD_BACKEND_ENABLED':'true','EMERALD_SECRET':'isolated-test-secret-'*3}),patch('app.get_backend',return_value=backend):
            with app.test_client() as client: response=client.get('/analytics?state=zero')
        backend.job_analytics.assert_not_called()
        self.assertIn(b'Job statistics unavailable',response.data)
        with patch.dict(os.environ,{'EMERALD_BACKEND_ENABLED':'false'}):
            with app.test_client() as client: response=client.get('/analytics')
        self.assertNotIn(b'<dd>0</dd>',response.data)

    def test_backend_reads_only_counts_and_retains_serving_gate(self):
        from test_backend import WorkflowTests
        helper=WorkflowTests(); backend=helper.backend()
        helper.repo.job_analytics.return_value=job_count_report(aggregates(),NOW)
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'true'}):
            self.assertEqual(backend.job_analytics()['active_total'],4)
        helper.repo.job_analytics.assert_called_once_with()
        helper.read.extract.assert_not_called(); helper.repo.jobs.assert_not_called()
        with patch.dict(os.environ,{'EMERALD_SERVING_ENABLED':'false'}):
            with self.assertRaises(Unavailable): backend.job_analytics()
