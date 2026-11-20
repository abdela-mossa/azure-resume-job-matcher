"""Approved public job counts; processing counts below are operational only."""
from datetime import timezone
from .errors import Invalid,Unavailable


JOB_COUNTS_SQL="""-- One SELECT under verified RCSI: all branches share its statement snapshot.
IF NOT EXISTS(SELECT 1 FROM sys.databases WHERE database_id=DB_ID() AND is_read_committed_snapshot_on=1)
 THROW 50020,'Consistent analytics snapshot unavailable',1;
;WITH active_jobs AS (
 SELECT j.JobId,COALESCE(c.Label,N'Unknown') AS CategoryLabel,
        COALESCE(j.AnalyticsCountry,'Unknown') AS CountryLabel
 FROM dbo.Jobs AS j
 LEFT JOIN dbo.AnalyticsCategories AS c ON c.CategoryId=j.AnalyticsCategoryId
 WHERE j.Active=1
)
SELECT 'total' AS kind,CAST(NULL AS nvarchar(120)) AS label,COUNT_BIG(*) AS count
FROM active_jobs
UNION ALL
SELECT CASE WHEN GROUPING(CategoryLabel)=0 THEN 'category'
            WHEN GROUPING(CountryLabel)=0 THEN 'country' ELSE 'total' END AS kind,
       CASE WHEN GROUPING(CategoryLabel)=0 THEN CategoryLabel
            WHEN GROUPING(CountryLabel)=0 THEN CountryLabel ELSE NULL END AS label,
       COUNT_BIG(*) AS count
FROM active_jobs
GROUP BY GROUPING SETS ((CategoryLabel),(CountryLabel))
ORDER BY kind,label;
"""


def job_count_report(records,retrieved_at):
    """Validate real SQL aggregates, never substitute counts on errors/missing data."""
    total=None; groups={'category':[],'country':[]}; seen=set()
    if retrieved_at.tzinfo is None: raise Unavailable('UTC observation unavailable')
    for record in records:
        kind=record.get('kind'); label=record.get('label'); count=record.get('count')
        if type(count) is not int or count<0 or kind not in {'total','category','country'}:
            raise Unavailable('Job statistics unavailable')
        if kind=='total':
            if total is not None or label is not None: raise Unavailable('Job statistics unavailable')
            total=count
        else:
            if not isinstance(label,str) or not label.strip() or count==0 or (kind,label) in seen:
                raise Unavailable('Job statistics unavailable')
            if kind=='country' and label not in {'Canada','United States','Canada & United States','Unknown'}:
                raise Unavailable('Job statistics unavailable')
            seen.add((kind,label)); groups[kind].append({'label':label,'count':count})
    if total is None or any(sum(row['count'] for row in value)!=total for value in groups.values()):
        raise Unavailable('Inconsistent job statistics')
    instant=retrieved_at.astimezone(timezone.utc)
    return {'state':'zero' if total==0 else 'ready','analytics_confirmed':True,
        'active_total':total,'category_counts':groups['category'],'country_counts':groups['country'],
        'last_updated':instant.isoformat(timespec='seconds').replace('+00:00','Z'),
        'retrieved_at_display':instant.strftime('%Y-%m-%d %H:%M:%S')}

def processing_counts(events,start,end):
    if start is None or end is None or start>=end: raise Invalid('Explicit reporting window required')
    counts={'completed':0,'failed':0}
    for event in events:
        if start<=event['time']<end and event['state'] in counts:
            counts[event['state']]+=1
    # Completed with no matches still counts completed. Pending is not a failure.
    return counts
