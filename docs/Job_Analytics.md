# Approved job analytics — implemented offline, live verification pending

22 October 2026. This implements only the approved active-job counts. No resume,
session, processing-result or user metrics are added to public analytics. No real
or artificial application records are inserted, changed, activated, merged or
deleted by this milestone. The existing production appearance and security gates
are preserved. No new service or dependency is required.

## Approved counts and reviewed metadata

- Count each stable internal `JobId` once where `Jobs.Active=1`. The primary key
  and the single-category foreign-key join produce one row per job. Employer IDs,
  source URLs and collected workbook rows are not counting identities.
- Database Admins maintain one active record per duplicate vacancy collected from
  multiple sources. Distinct employer requisitions stay separate. No automatic
  deduplication, merging, deletion or count offsets are implemented.
- Migration `007_job_analytics.sql` prepares an empty controlled table,
  `AnalyticsCategories(CategoryId,Label)`, and one nullable `Jobs.AnalyticsCategoryId`
  foreign key per posting. Database Admins approve the list and each assignment.
  NULL displays as `Unknown`. The list is separate from experience rules; neither
  the paused 20-category catalogue nor job titles populate it. No labels are seeded.
  `Unknown` is reserved for the missing-category bucket, not a controlled label.
- `Jobs.AnalyticsCountry` accepts exactly `Canada`, `United States`, or
  `Canada & United States`; NULL displays as `Unknown`. A posting explicitly
  covering both countries is counted once in that combined bucket and once overall.
  No Record-ID, title or free-text location inference is performed. Collection and
  launch scope are Canada and the United States only.
- Review category/country directly in these SQL columns, not similarly named JSON
  payload fields. Existing source wording and the collection are preserved.
  Labels use the controlled table's exact stored spelling and binary collation;
  no inferred aliases or case folding merge separate labels.

## Query and application flow

Each analytics-page request uses the configured Azure SQL repository under the
existing regional serving gate. `Backend.job_analytics` delegates to
`SqlRepository.job_analytics`; there is no cache, background refresh or fallback
database. Existing anonymous-session/security middleware remains unchanged.

`emerald.analytics.JOB_COUNTS_SQL` is also supplied as the owner-readable
`sql/analytics_counts.sql`. A single SELECT with GROUPING SETS computes total,
category and country aggregates from the same statement snapshot. It executes
under READ COMMITTED only after verifying READ_COMMITTED_SNAPSHOT is enabled;
the query fails safely if it is not. No SQL isolation setting is changed by the
application or migration. Counts do not combine separate category/country queries.

The application validates nonnegative integer totals, allowed countries, unique
group labels and agreement between both breakdown sums and the overall total.
Missing/partial/inconsistent results are unavailable, not zero. The empty-database
grand total of zero is a genuine SQL aggregate; no zero-valued category rows are
invented. Existing `Cache-Control: no-store` is retained.

After successful retrieval, the application observes UTC time and renders
`Counts retrieved at YYYY-MM-DD HH:MM:SS UTC.` with an ISO-8601 UTC datetime
attribute. This is retrieval time, not employer availability verification or the
maximum job update date. No retrieval timestamp is displayed on failure.

## Owner preparation and data review — nothing executed here

Migration 007 requires initial Jobs/schema/permission preparation (001/002), but
does not depend on pending support migration 006 or any reconciliation decision.
Apply it explicitly during a separately authorized owner-run SQL milestone.
It grants the web role SELECT on the category list; broad Database Admin authority
is unchanged. It does not grant web/worker category-writing rights or activate jobs.

Before real launch data is active:

1. Approve the analytics controlled category labels and assign one reviewed primary
   category per posting. Missing/unclear metadata remains Unknown, not guessed.
2. Review country and use only the three approved labels or NULL for unclear data.
   Do not label outside-scope vacancies as Canadian/US just to include them.
3. Verify original availability and requirements, and maintain one active record
   per duplicated vacancy. Distinct requisitions remain separate. Keep inactive
   collected records for review rather than merging or deleting them automatically.
4. Prepare 30–50 reviewed initial launch jobs. Collection is uncapped and all 128
   recorded postings remain available for review. Complex postings remain outside
   active matching until their representation is explicitly agreed; retain them
   in the collection. Analytics always reports the actual SQL active count, never
   artificially clamps it to 30–50.

## Verification boundary

Automated checks use only isolated aggregate fixtures, route/backend doubles and
static SQL contracts. They cover genuine zero versus unavailable, per-request
reads, failure sanitization, sums, combined-country buckets, serving gates,
timestamp display and no stale fallback. They do not prove SQL Server syntax,
query plans, concurrent-update snapshot behavior or effective permissions.

Later owner-run verification must execute the migration/query on actual Azure SQL,
check RCSI and least-privilege reads, inspect constraints/indexes, compare aggregates
with real reviewed job rows, verify empty-database zero before population and verify
consistency during legitimate job maintenance. Do not populate artificial data to
perform those application checks. Test unavailable responses and Front Door/browser
cache behavior without weakening gates. Support reconciliation remains separately
pending and does not block this implementation.

No live services, provisioning, configuration, deployment, commit or push occurred.
The Final architecture, $200 lifecycle budget, maximum 30 deployed days and Azure
provisioning pause remain unchanged. Real-resume evaluation remains a later parser
improvement, not a prerequisite introduced by analytics.
