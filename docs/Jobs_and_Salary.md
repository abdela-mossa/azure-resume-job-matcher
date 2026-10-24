# Jobs.JobDetails and advertised salary — 24 October 2026

## Scope and source authority

Salary is optional employer-supported information only. It never changes matching
weights (skills 60%, experience 25%, education 15%), the 60% threshold, ranking,
explanations, tie-breaking or five-result maximum. No salary is inferred from a job's
country/location, converted between hourly/annual periods or extracted from old JSON
hints automatically. Real postings remain subject to staff review; no records are
loaded, activated or rewritten by this milestone. Final architecture, two regional
S0 databases/failover group, UI branding and security remain unchanged.

## Migration and preservation

Owner-only future execution with serving/worker gates closed:

1. Follow the complete ordered checklist for **001–010**, including real Entra
   permissions, version/object checks and existing refusal safeguards.
2. Apply **011_jobs_details_salary.sql** before deploying this application version.
   It requires versions 1–10, rejects unexpected old/new column collisions or existing
   salary columns, and uses the schema-migration lock and a transaction.
3. `sp_rename` changes **only dbo.Jobs.Payload -> JobDetails**. Existing JSON text is
   not parsed, copied, rewritten or migrated into salary columns. Profiles.Payload,
   Results.Payload and Outbox.Payload keep their names and behavior. Initial scripts
   001/003 intentionally describe the historical Payload schema before 011; do not
   edit or skip them for a fresh database, or reinstall 003 over the final procedure.
4. Four nullable columns are added; existing records receive NULL salary values.
   Existing IDs, Active values, job JSON, category/country assignments and saved
   result JSON are preserved. No INSERT/UPDATE of application data runs during the
   migration: its UPDATE text is inside the procedure definition, not invoked.
5. The same transaction installs the final SaveReviewedJob procedure with
   `@JobDetails`, salary parameters and existing review/activation guards, then writes
   version 11. Dynamic DDL/procedure compilation sees the renamed/added columns;
   failure must roll back the upgrade. No startup migration/fallback to old Payload
   is added. The new application fails safely until the schema is prepared.

Before/after live verification should compare Jobs row counts, IDs, Active values
and private binary SHA-256 digests of the old/new JSON column; verify NULL salary
columns on old rows, ISJSON constraint behavior, permissions, procedure execution,
transaction rollback and rerun behavior. SQL checks here are static/test doubles,
not execution on SQL Server. Do not claim that a migration has succeeded from tests.

## Columns and contracts

| SQL column | Type | Application/result key | Meaning |
|---|---|---|---|
| JobDetails | nvarchar(max), NOT NULL | Existing structured job object | Renamed original JSON, unchanged contents |
| SalaryMin | decimal(19,4), NULL | salary_min | Single advertised amount or range lower amount |
| SalaryMax | decimal(19,4), NULL | salary_max | Optional advertised range upper amount |
| SalaryPeriod | varchar(6), NULL, binary collation | salary_period | hourly or annual only |
| SalaryCurrency | varchar(3), NULL, binary collation | salary_currency | Reviewed three-letter uppercase code, e.g. CAD or USD |

Amounts support up to 15 integer and four fractional decimal digits. Application
and procedure inputs reject non-finite, negative, overflow and nonzero precision
beyond four places instead of silently rounding. The SQL columns/checks enforce
nonnegative stored values and a maximum >= minimum; a maximum without a minimum
is rejected. A single amount belongs in SalaryMin with SalaryMax NULL. Missing
amount/currency/period remains NULL. Unknown currency symbols are not mapped to a
code; staff must have employer evidence. Canonical code casing/whitespace is cleaned,
not guessed. A three-letter syntax check is not proof the employer advertised it.

Use the prepared maintenance procedure for validated inputs. Direct ad-hoc casts
into a fixed-scale SQL decimal can round before a CHECK sees the value; the procedure
uses wide text inputs and checks precision before conversion. Database Admins retain
their approved broad permissions and responsibility for accurate reviewed data.

## Maintenance: preserve, set, clear

Final procedure parameters keep @RecordId, @Active, @RequirementsReviewed and
@AvailabilityVerified, rename the JSON input to **@JobDetails**, and add:

- `@SalaryProvided bit=0`: omitted/default preserves existing salary on edits; new
  jobs keep salary NULL. Salary is not required for activation.
- `@SalaryProvided=1`: explicit set or clear, with @SalaryMin, @SalaryMax,
  @SalaryPeriod and @SalaryCurrency supplied as recorded values or NULL.
  All four NULL explicitly clears salary. Unspecified fields within an explicit
  salary update are NULL; provide the full reviewed salary tuple to preserve them.
- Amount inputs accept plain decimal text without grouping separators or currency
  symbols, e.g. 35.1250. Optional period/currency are not required to save an amount.
- Salary values without @SalaryProvided=1 are rejected, preventing silently ignored
  edits. Existing requirements/current-availability review and inactive defaults
  remain unchanged; no activation is implied by a salary edit.

The parameterized Python maintenance helper follows the same contract: no salary
keys means preserve; presence of any salary key is an explicit full salary update.
It validates values before SQL. This does not authorize entering invented salaries
or activating collected postings. No live maintenance action has occurred.

## Runtime data path and display

`SqlRepository.jobs()` reads JobDetails plus the four relational salary columns.
Columns are authoritative, overriding similarly named JSON hints. Decimal amounts
are carried as exact fixed-decimal **strings**, so matching's unchanged job-copy
behavior carries salary into Results.Payload without float serialization loss.
No generic serialization behavior or other Payload columns are changed.

Results remain snapshots: old saved results are not retroactively joined to current
job salaries or rewritten. Existing snapshots with no salary render safely. The
actual public result-card partial uses the shared salary display filter:

- CAD 70,000–90,000 per year
- USD 35 per hour
- USD 35.50 per hour; USD 35.125 per hour; USD 35.0001 per hour
- 35 per hour if no currency is recorded; CAD 70,000 if no period is recorded;
  70,000 if neither is recorded.
- **Salary not provided.** when no amount exists, including currency/period-only
  metadata or legacy snapshots lacking all salary keys.

Nonzero fractions retain meaningful digits up to four places; ordinary fractional
amounts display at least two decimal places, while whole amounts omit .00. Malformed
legacy salary data shows Salary unavailable. rather than inventing a number or
breaking the whole card. Currency/period text is validated and HTML remains escaped.
No salary filter, score adjustment, conversion or UI redesign is added.

## Offline checks and remaining verification

Tests cover Jobs-only metadata rename/static preservation, missing/partial/single/
range/zero salaries, decimal precision/overflow/negative rejection, formatting,
optional activation, explicit clearing/preservation, authoritative SQL columns,
actual match snapshot serialization/loading/card rendering, legacy snapshots and
unchanged scores, weights, threshold and stable-ID ties. Fixtures stay in tests.
The full existing suite plus these checks passes **194 tests**; `pip check` reports
no broken requirements and `git diff --check` passes.

Actual SQL rename/data/constraint preservation, procedure inputs and transactions,
ODBC decimal transport, geo-replication and deployed rendering remain live
verification. No SQL/Azure service, dependency installation, provisioning, deployment,
commit or push occurred. No new Azure service, table or index is introduced. Preserve
$200 total lifecycle budget, maximum 30 deployed days and provisioning pause.

## Planning & Architecture handoff

Approved database amendment: rename only Jobs.Payload to Jobs.JobDetails without
rewriting existing JSON; all other Payload columns remain. Add optional SalaryMin/
SalaryMax decimal(19,4), SalaryPeriod hourly/annual and employer-supported currency.
Single amounts use SalaryMin; missing values remain NULL, negative/reversed ranges
are rejected, and no currency or annual equivalent is inferred. Existing rows keep
NULL salary; edits preserve it unless explicitly updated. New match snapshots carry
salary to public cards, with safe legacy-result fallback. Salary is informational
and changes no scoring/ranking rule. The salary-only schema at 011 has 15 logical tables replicated
across the two regional S0 databases at migration 011; migration 011 follows 001–010. The subsequent consolidation in 012 reduces this to 14 tables. SQL execution,
replication and deployed behavior still require verification. Do not edit Final
source documents in this milestone; preserve architecture, budget and deployment pause.


## Superseding consolidation in 012/013

This document records 011's nonrewriting rename/salary upgrade. Continue through
012 then 013 before deploying current code. [Database_Redundancy.md](Database_Redundancy.md)
supersedes duplicated-metadata maintenance guidance: current metadata and salary
are stored only in Jobs columns; JobDetails holds requirements and nonduplicate
source details. The Python helper sends salary as explicit parameters, not JSON;
SaveReviewedJob rejects salary/activation JSON fields and strips posting metadata
from its full validated input before storing JobDetails. 012 compares any legacy
salary/metadata duplicates and refuses conflicts before stripping them. It never
infers or backfills salary. Existing Results.Payload snapshots are not stripped.
JobSkills removal produces 14 tables and eight SQL FKs. Matching and displayed
salary behavior remain unchanged. Historical 011 and earlier scripts stay intact.
