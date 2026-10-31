# Approved policy amendments and pending proposals

21 October 2026. Offline only. The Final proposal and Professor Submission DOCX
were re-read for matching, jobs, analytics and support; the matching Final PDF is
the architecture reference. No Final source file or dataset was changed. These
user-approved application policy amendments do not change the Azure topology,
scoring weights, $200 lifecycle budget, maximum 30 deployed days or provisioning
pause. The owner personally performs all later Azure operations.

## Experience relevance — approved rule and evidence proposal

Count employment whose title or duties explicitly support the reviewed job's
experience category. Relevant academic duties may count. Skills alone are not
experience evidence. Merge relevant intervals across employment and academic work;
never double-count overlapping months. Unknown/ambiguous relevance or dates remain
unknown under the Final missing-value rule. Existing month arithmetic is unchanged.

The conservative parser now accepts an explicit title or labelled Duties/
Responsibilities in a single dated role block; rejects skills-only, negated and
ambiguous multi-role blocks; and preserves source wording/date provenance. Academic
titles alone do not establish relevant academic duties. Blank-line record separation
and labelled duties are parsing limitations, not new requirements on job seekers.
Broader natural resume layouts remain later improvements. A representative-resume evaluation set is not a deployment prerequisite under the 22 October approval. No proposed
category/phrase below is loaded into configuration or activated.

Current source correction: the owner identified the current dataset on Google
Drive. Read-only inspection found 128 recorded postings in the XLSM workbook; the
local XLSX below is only an empty template. See [current dataset evidence and
inactive mappings](Dataset_Relevance_Review.md) for 20 evidence-backed proposals,
exact worksheet rows, recorded source links and remaining data-review decisions.
The target-role-only table below is retained as the earlier proposal, not an
assertion that the current dataset is empty.

Local sources originally inspected read-only:

- `D:/GBP/WIP/Resume Scanner/Dataset/job postions.docx`: the two named target-role
  columns contain ten roles each. Positions below refer to that table's numbered
  rows and first/second target-role columns.
- `D:/GBP/WIP/Resume Scanner/Dataset/Job_Postings_Dataset.xlsx`, `Job Postings`:
  row 1 contains 14 headers; rows 2–51 contain no posting values. It is a blank
  template, not evidence of real vacancies. No runtime application data was loaded.
- Final proposal, Dataset paragraph: Canadian/US reviewed records must retain
  employer/original links, dates, duties, skills, experience and education.

Every row below is **proposed, inactive, target-role evidence only**. The phrase
is a candidate exact title phrase (case/whitespace normalization, word boundaries);
it is not a skill alias. That earlier title-only proposal is now supplemented by the inactive
posting-derived duty phrases in the linked Drive dataset review. Evidence column uses
the target-role document, not an employer claim. Keys are provisional category names,
not the approved public analytics taxonomy.

| Proposed category | Candidate title phrase | Target-table evidence | Explicit exclusions |
|---|---|---|---|
| data_science | Data Scientist | First column, row 1 | Data/AI skills lists; analyst title alone |
| data_analysis | Data Analyst | First column, row 2 | Excel/SQL skill alone; scientist title alone |
| data_engineering | Data Engineer | First column, row 3 | Database use alone; analyst title alone |
| machine_learning | ML Engineer | First column, row 4 | ML coursework title/skills without relevant duties |
| ai_engineering | AI Engineer | First column, row 5 | AI tool use alone; ML equivalence unapproved |
| devops | DevOps Engineer | First column, row 6 | Cloud skills alone; infrastructure title alone |
| software_engineering | Software Engineer | First column, row 7 | Programming skill/course title alone |
| database_administration | Database Administrator | First column, row 8 | SQL use alone; data engineering title alone |
| it_support | IT Support Specialist | First column, row 9 | Personal troubleshooting/skills alone |
| bank_branch_management | Bank Branch Manager | First column, row 10 | Generic management; bank customer experience |
| microsoft_365_administration | Microsoft 365 Administrator | Second column, row 1 | Microsoft 365 user skills alone |
| cloud_administration | Cloud Administrator | Second column, row 2 | Cloud course/skills alone; architect equivalence |
| cloud_architecture | Cloud Solution Architect | Second column, row 3 | Cloud administration alone |
| cloud_engineering | Cloud Engineer | Second column, row 4 | Cloud skills alone; support equivalence |
| cloud_support | Cloud Support Engineer | Second column, row 5 | Generic support title alone |
| network_administration | Network Administrator | Second column, row 6 | Network skills alone; cloud title alone |
| cybersecurity_analysis | Cybersecurity Analyst | Second column, row 7 | Security awareness/skills alone |
| accounting | Accountant | Second column, row 8 | Spreadsheet use alone; banking title alone |
| human_resources_coordination | Human Resource Coordinator | Second column, row 9 | General coordination; interviewing alone |
| marketing_coordination | Marketing Coordinator | Second column, row 10 | General coordination; social media use alone |

Before activation: approve keys and accepted title/duties phrases per real posting,
record stable internal Job ID, source URL and exact supporting duties/qualifications,
record exclusions, and add positive/negative parsing expectations. Do not infer
cross-role relevance, synonyms or required months. The runtime approved-policy file
remains empty by default; this Markdown proposal is never a runtime policy file.

## Public analytics — approved 22 October 2026; implemented offline

See [Job analytics](Job_Analytics.md) for the implementation and live verification
boundary. Count one internal Job ID where Active=1. Database Admins maintain one
active duplicate vacancy; distinct employer requisitions remain separate. No
automatic merging or deletion. Use one reviewed primary category from an empty
controlled list, with missing categories displayed as Unknown, independently of
experience relevance. Countries are Canada, United States, Canada & United States
(counted once), or Unknown for missing/unclear values; never infer from Record IDs.
Query per page request using a verified consistent SQL statement snapshot. Show
"Counts retrieved at ... UTC" for retrieval time, not availability verification.
Real zero and unavailable are distinct. Public resume/session metrics are excluded.
Actual category-list values and posting metadata are data-review tasks; the counting,
refresh, country and timestamp conventions are no longer unresolved decisions.

## Support — approved stages and configurable Boards mapping

| Application stage | Approved meaning | Boards source state |
|---|---|---|
| New | Durable SQL receipt; awaiting Helpdesk review | Requires actual process confirmation |
| In progress | Helpdesk or assigned specialist handling the case | Requires actual process confirmation |
| Waiting for requester | More information needed | Requires actual process confirmation |
| Closed | Delegated Gmail reply sent and handling completed | Requires actual process confirmation and reply evidence |

The actual private project's process/type/states have not been accessed.
`boards_state_map` remains explicit for every actual source name except the
approved `Resolved -> In progress` rule. No unconfirmed process is selected.

[Support reconciliation](Support_Reconciliation.md) implements the approved
22 October rules: first observed closure anchors deletion even without evidence;
premature closure flags staff review; later evidence cannot validate that earlier
transition. Helpdesk supplies verified Gmail reply/completion evidence and a
Database Admin records it using `dbo.RecordSupportReplyEvidence` through SSMS.
A subsequent valid closure is separate from the original retention deadline.
Web/worker identities cannot execute the procedure or write protected evidence.
Actual Boards delivery never proves a Gmail reply.

Migration 006 maps legacy Resolved to In progress and prepares four application
stages/evidence fields. Migration 008 adds durable event receipts, server-recorded
evidence, reconciliation and an independent history cursor. Legacy Closed cases
retain deadlines and require workflow/evidence review. No evidence is fabricated.
All SQL execution, locking and effective permissions still require verification.

First-closure retention, new linked follow-ups without copying, day-27 cleanup
and deletion within 30 days remain unchanged. Reconciliation and reopening never
block timely deletion. Actual Boards mapping, Basic licensing/permissions, manual
Gmail cleanup, external deletion and backup/soft-delete responsibilities remain
operational verification requirements, not unresolved offline policy choices.

## Planning-chat handoff — ready to paste

Approved application amendments: relevant employment titles/duties and relevant
academic duties may count, overlapping months merge, skills alone never prove
experience. Twenty target-role title mappings are proposed but inactive; the local
XLSX is blank, but the current Drive XLSM has 128 recorded postings. The linked
dataset review now supplies title/duty evidence; activity and selection of the 30–50 reviewed launch jobs
are still required; collection remains uncapped and all 128 records are retained. Public analytics
is limited to actual active SQL job totals/by category/by country. Counting,
country, per-request snapshot and UTC retrieval-time conventions are approved and
implemented offline; actual metadata review and live SQL verification remain. Support now uses New, In progress, Waiting for requester and Closed;
Closed means a real delegated Gmail reply and completed handling, not Boards
delivery. Resolved maps to In progress. Premature closure persists the original
deletion deadline and reconciliation flag. Helpdesk supplies evidence and Database
Admins record it through the SSMS procedure; later evidence cannot validate an
earlier closure. Staff may perform a subsequent valid closure without resetting
retention. Actual process-state mapping and effective permissions need verification. First-closure 30-day deletion, no retention reset on reopening and
new linked follow-up cases remain unchanged. Update the latest Final proposal's
five-state paragraph and clarify these approved policies later; do not edit source
documents in this milestone. Retain the previously approved conditional Basic
licenses for two Functions identities. Azure topology, $200 total budget, maximum
30 deployed days and owner-only Azure execution/provisioning pause remain unchanged.

## Launch collection decision — confirmed 21 October 2026

Retain 30–50 reviewed jobs for initial launch preparation. All 128 collected
records remain available for review; collection is not capped. Check each
posting's requirements and current availability before activation. Complex postings
remain outside active matching until their representation is explicitly agreed;
this is not permission to delete them. No activation or source-workbook edit is
performed by this documentation update. Azure SQL remains the only runtime job
database; required/preferred distinctions and missing values remain intact.

## Bounded parser approval — 22 October 2026

See [Bounded parser](Bounded_Parser.md). Factual extraction, relevance and scoring
are separated. Common headings and explicit month/year ranges are supported;
qualification/scoring/missing-value rules remain unchanged. The 20-category
catalogue is paused, inactive review material, with no expansion or activation.
Real-resume evaluation is later improvement work, not a prerequisite to deployment.

## Approved database corrections — 22 October 2026

[Database_Corrections.md](Database_Corrections.md) records explicit job-ID validation,
inactive defaults/reviewed activation, completed-outbox cleanup, approved seven-day
acknowledged-incident retention, expired upload-link detachment, manual Boards
follow-up links and the complete fresh/upgrade SQL checklist through 009. Final
schema is 14 application/operational tables plus SchemaVersions (15 total), with
legacy ScanEvents removed only when empty/dependency-free. ScanInbox/authentication
remain; expired resume profiles/results are distinct from support ownership hashes.
Late uncorrelated scan receipts and failed external cleanup remain explicit retention
risks. No live SQL execution, provisioning, deployment, commit or push occurred.
Final topology, approved UI, $200 lifecycle budget and 30-day maximum are unchanged.
