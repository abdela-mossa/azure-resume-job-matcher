"""Fresh disposable Windows LocalDB proof; never accepts an Azure hostname."""
from pathlib import Path
import argparse,json,re,uuid
ROOT=Path(__file__).resolve().parents[1]

def main(instance):
    import pyodbc
    if not re.fullmatch(r'[A-Za-z0-9_]+',instance):raise ValueError('LocalDB instance name only')
    database='Emerald_Publication_'+uuid.uuid4().hex
    def connect(db):
        if db not in ('master',database):raise ValueError('Disposable database guard')
        return pyodbc.connect('DRIVER={ODBC Driver 18 for SQL Server};SERVER=(localdb)\\'+instance+';DATABASE='+db+';Trusted_Connection=yes;Encrypt=no',autocommit=True,timeout=15)
    master=connect('master');connection=None
    try:
        master.execute('CREATE DATABASE ['+database+']')
        master.execute('ALTER DATABASE ['+database+'] SET READ_COMMITTED_SNAPSHOT ON')
        connection=connect(database)
        for path in sorted((ROOT/'database/migrations').glob('*.sql')):
            for batch in re.split(r'^\s*GO\s*$',path.read_text(encoding='utf-8-sig'),flags=re.M|re.I):
                if batch.strip():
                    cursor=connection.execute(batch)
                    while cursor.nextset():pass
            print('MIGRATION_PASS',path.name,flush=True)
        versions=[r[0] for r in connection.execute('SELECT Version FROM dbo.SchemaVersions ORDER BY Version')]
        if versions!=list(range(1,18)):raise AssertionError('Incomplete schema')
        # Jobs are synthetic; this invokes the actual guarded maintenance procedure.
        jobs=json.loads((ROOT/'samples/jobs.json').read_text(encoding='utf-8'))
        for job in jobs:
            c=connection.execute('EXEC dbo.SaveReviewedJob @RecordId=?,@JobDetails=?,@Active=?,@RequirementsReviewed=1,@AvailabilityVerified=1',job['job_id'],json.dumps({k:v for k,v in job.items() if k not in ('active','salary_min','salary_max','salary_period','salary_currency')}),int(job['active']))
            while c.nextset():pass
        stored=connection.execute('SELECT COUNT(*),SUM(CONVERT(int,Active)) FROM dbo.Jobs').fetchone()
        if tuple(stored)!=(3,2):raise AssertionError('Synthetic import totals')
        if connection.execute('SELECT COUNT(*) FROM dbo.Jobs WHERE AnalyticsCountry IS NULL OR AnalyticsCategoryId IS NULL').fetchval():raise AssertionError('Analytics incomplete')
        # Read precisely the persisted scoring contract through the current worker adapter.
        import sys
        sys.path.insert(0,str(ROOT/'azure-functions'))
        from emerald.repository import SqlRepository
        from emerald.parsing import parse_profile
        from emerald.matching import Policy,match_jobs
        from datetime import date
        repository=SqlRepository(lambda:connect(database))
        persisted=repository.jobs()
        profile=parse_profile((ROOT/'samples/resume.txt').read_text(),Policy(),{},date(2026,12,7),jobs=persisted)
        matches=match_jobs(profile,persisted,Policy())
        assert [(x['job_id'],x['score']) for x in matches]==[('JOB-SAMPLE-001',100.0),('JOB-SAMPLE-002',75.0)]
        print('SQL_PERSISTED_WORKER_SCORING_PASS',[(x['job_id'],x['score']) for x in matches],flush=True)
        # A no-op replay must preserve counts and matching history.
        for job in jobs:
            c=connection.execute('EXEC dbo.SaveReviewedJob @RecordId=?,@JobDetails=?,@Active=?,@RequirementsReviewed=1,@AvailabilityVerified=1',job['job_id'],json.dumps({k:v for k,v in job.items() if k not in ('active','salary_min','salary_max','salary_period','salary_currency')}),int(job['active']))
            while c.nextset():pass
        assert connection.execute('SELECT COUNT(*) FROM dbo.Jobs').fetchval()==3
        # Execute the same transaction body as SSMS, with its nonce/data preparation.
        import tempfile
        from datetime import date
        sys.path.insert(0,str(ROOT/'database/import'))
        from prepare_ssms_workbook import prepare
        connection.execute("UPDATE dbo.RecoveryControl SET ServingRegion='westcentralus',ServingEnabled=1 WHERE Id=1")
        connection.execute("DELETE dbo.Jobs WHERE JobId='JOB-SAMPLE-003'")
        server=connection.execute("SELECT CONVERT(nvarchar(128),SERVERPROPERTY('ServerName'))").fetchval()
        script=(ROOT/'database/import/SSMS_Update_Jobs_From_Workbook.sql').read_text()
        script=script[script.index('IF @workbookRunNonce IS NULL'):]
        for key,value in [('DatabaseName',database),('ExpectedServer',server),('ServingRegion','westcentralus')]:script=script.replace('$('+key+')',value)
        for attempt in (1,2):
            nonce=uuid.uuid4()
            connection.execute('DROP TABLE IF EXISTS #WorkbookRunNonce; CREATE TABLE #WorkbookRunNonce(Nonce uniqueidentifier NOT NULL)')
            connection.execute('INSERT #WorkbookRunNonce VALUES(?)',str(nonce))
            with tempfile.TemporaryDirectory() as work:
                n=Path(work)/'nonce.txt';n.write_text(str(nonce))
                generated=prepare(ROOT/'samples/jobs.xlsx',date(2026,12,1),date(2026,12,4),n,Path(work)/'data.sql')
            cursor=connection.execute(generated+'\n'+script);results=[]
            while True:
                if cursor.description:results.extend([dict(zip([x[0] for x in cursor.description],row)) for row in cursor.fetchall()])
                if not cursor.nextset():break
            report=next(x for x in results if x.get('Status')=='COMMITTED')
            assert report['StoredRecords']==3 and report['InsertedRecords']==(1 if attempt==1 else 0) and report['ActiveRecords']==3
            if attempt==2:assert report['ExistingStatusChanges']==0
            print('REUSABLE_IMPORT_PASS',attempt,report,flush=True)
        # Selected but unscorable new work must roll back the whole refresh.
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as work:
            workbook=load_workbook(ROOT/'samples/jobs.xlsx')
            workbook.active.append(['JOB-SAMPLE-004','SYNTHETIC','Unclear role','Example','Toronto, Canada','Hybrid','Not stated','Not stated','Not stated','$90,000','Unclear source requirements','2026-12-01','https://example.org/source','https://example.org/apply'])
            path=Path(work)/'unclear.xlsx';workbook.save(path);workbook.close()
            nonce=uuid.uuid4();n=Path(work)/'nonce.txt';n.write_text(str(nonce))
            connection.execute('DELETE #WorkbookRunNonce');connection.execute('INSERT #WorkbookRunNonce VALUES(?)',str(nonce))
            generated=prepare(path,date(2026,12,1),date(2026,12,4),n,Path(work)/'data.sql')
            rejected=False
            try:
                cursor=connection.execute(generated+'\n'+script)
                while cursor.nextset():pass
            except pyodbc.Error:rejected=True
            assert rejected and connection.execute('SELECT COUNT(*) FROM dbo.Jobs').fetchval()==3
            assert connection.execute('SELECT COUNT(*) FROM dbo.Jobs WHERE Active=1').fetchval()==3
            print('UNSCORABLE_ACTIVATION_ROLLBACK_PASS',flush=True)
        print('DISPOSABLE_SQL_PASS; azure_calls=0',flush=True)
    finally:
        if connection:
            try:connection.execute('IF @@TRANCOUNT>0 ROLLBACK')
            finally:connection.close()
        if not re.fullmatch('Emerald_Publication_[a-f0-9]{32}',database):raise ValueError('Drop guard')
        master.execute('ALTER DATABASE ['+database+'] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE ['+database+']')
        master.close()
        print('OWN_DISPOSABLE_DATABASE_REMOVED',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--instance',default='MSSQLLocalDB');main(p.parse_args().instance)
