-- One SELECT under verified RCSI: all branches share its statement snapshot.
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
