# Current Drive dataset — inactive relevance proposal

Read-only inspection on 21 October 2026 using the Google Drive connector. This
corrects the evidence boundary in the earlier local-template inspection. The
current source is [Job_Postings_Dataset.xlsm](https://drive.google.com/file/d/1oHYR4doayIKixln7dtgb2dy1b1U6LrRO/view),
in the project's Dataset folder, modified 17 October 2026 at 19:51:11.560 UTC.
Downloaded reference SHA-256:
`3ce57fe8d40d0b66fc5effcd9eabde2661f65e514b847abd9ae7b79d523b7794`.

The `Job Postings` sheet has 128 populated posting rows (2–129), 128 distinct
recorded internal Record IDs and 13 named headers. The blank local `.xlsx` is a
different template, not the current source. Source and application databases were
not edited or populated; macros were not executed. The downloaded reference is
under ignored `.artifacts/reference`, outside runtime packages. No runtime Drive
connection or spreadsheet import tooling was added. Azure SQL remains the runtime
job database, maintained through SSMS by Database Admins.

## How to read the evidence

Column A = internal Record ID; B = employer Job ID; C = recorded title; D = company;
G = combined required/preferred skills; H = recorded experience; I = education;
J = description/duties; K = posting date; L/M = original source/application links.
Use A, not B, as stable identity. Each evidence row below identifies the exact
worksheet row and points to the recorded original source. Employer pages were
not accessed or revalidated; a recorded posting is not proof it is still active.
No source links or reviewed required months were invented.

All category keys and phrases below are **proposed and inactive**. Title and duty
phrases are candidate evidence alternatives within the indicated category, not
semantic skill aliases or automatic cross-category equivalences. Approval must
bind a real posting's experience requirement to its reviewed category. Exact
source wording is retained; no mapping is copied into a runtime policy file.

## Evidence-backed candidate mapping table

| Proposed category | Recorded evidence (title / duty phrase) | Posting and exact sheet row | Exclusions / review boundary |
|---|---|---|---|
| `data_science` | Title: Data Scientist; duty: Evaluate and improve classification | [JOB-028](https://ca.linkedin.com/jobs/view/data-scientist-generative-ai-remote-at-techedin-4474360125) — Techedin; row 29, C/J (experience H, source L) | Generic analysis or AI-tool use alone |
| `data_analysis` | Title: Data Analyst; duty: Cleanse and enrich data | [JOB-040](https://www.teppek.com/canada/jobs) — Export Development Canada; row 41, C/J (experience H, source L) | Excel/SQL skills alone; business coordination alone |
| `data_engineering` | Title: Data Engineer; duty: Design and code end-to-end data systems | [JOB-US-004](https://www.capitalonecareers.com/job/mclean/sr-staff-data-engineer-remote-eligible/1732/101415554816) — Capital One; row 58, C/J (experience H, source L) | Data consumption alone; multiple minima need separate review |
| `machine_learning` | Title: Machine Learning Engineer; duty: Build, train and deploy models | [JOB-001](https://ca.linkedin.com/jobs/view/machine-learning-engineer-at-wave-hq-4474761953) — Wave HQ; row 2, C/J (experience H, source L) | ML skills/course title alone; AWS minimum is not implied |
| `ai_engineering` | Title: AI Engineer; duty: Develop Python applications and agent workflows | [JOB-006](https://www.jobs.ca/raise/jobs/ai-engineer-brampton-on-ea28e38b34b7) — Raise; row 7, C/J (experience H, source L) | Python skills alone; dual minima must not be flattened |
| `devops` | Title: DevOps Software Engineer; duty: Develop consistent build, test and deployment environments | [JOB-005](https://talentapply.io/jobs/devops-software-engineer-member-of-technical-staff-mda-canada-738620) — MDA Canada; row 6, C/J (experience H, source L) | Cloud skills alone; no inferred software-development equivalence |
| `software_engineering` | Title: Software Engineer; duty: Own design, testing and deployment | [JOB-061](https://joboffer.com/jobs/Software-Engineer-02a841dad3bdcf1f) — Insight; row 76, C/J (experience H, source L) | Programming skills alone; years not stated stays missing |
| `database_administration` | Title: System Architecture (DBA); duty: Install, configure, patch and upgrade database platforms | [JOB-019](https://jobs.bce.ca/bell/job/Toronto-Specialist,-System-Architecture-(DBA)-ON/1436313200/) — Bell; row 20, C/J (experience H, source L) | SQL use alone; years not stated cannot be invented |
| `it_support` | Title: IT Support Specialist; duty: Resolve user hardware, software, network and account issues | [JOB-US-002](https://www.apexsystems.com/job/3054572_usa/it-support-specialist) — Everforth Apex Systems; row 56, C/J (experience H, source L) | Personal technical skills alone |
| `bank_branch_management` | Title: Branch Manager; duty: leads branch operations | [JOB-047](https://www.peelhaltonworkforce.com/industry/naics52/naics522/naics5221/naics52211/naics522111/?wdt-page=active-job-posts) — Shinhan Bank Canada; row 48, C/J (experience H, source L) | Generic branch manager outside banking; duties/employer context required |
| `microsoft_365_administration` | Title: AI Administrator, M365; duty: Maintain Entra ID roles and tenant-level AI policies | [JOB-039](https://ca.linkedin.com/jobs/view/ai-administrator-m365-copilot-platform-en-328-at-export-development-canada-exportation-et-développement-canada-4475012054) — Export Development Canada; row 40, C/J (experience H, source L) | Copilot user skills alone; platform administration evidence required |
| `cloud_administration` | Title: Cloud Administrator; duty: Operate secure Azure/AWS and virtual infrastructure | [JOB-US-052](https://himalayas.app/companies/nuvemrx/jobs/cloud-administrator?ref=https://www.remotebackendjobs.com) — NuvemRx; row 128, C/J (experience H, source L) | Cloud course/skills alone; network minimum separate |
| `cloud_architecture` | Duties only; no direct target-title evidence; duty: Lead infrastructure projects from architecture through delivery | [JOB-050](https://jobera.com/job/euna-cloud-engineer-3621f145/) — Euna Solutions; row 51, C/J (experience H, source L) | No exact Cloud Solution Architect title found; do not treat every Cloud Engineer role as architecture |
| `cloud_engineering` | Title: Cloud Engineer; duty: Design cloud infrastructure | [JOB-050](https://jobera.com/job/euna-cloud-engineer-3621f145/) — Euna Solutions; row 51, C/J (experience H, source L) | Cloud skills alone; architect/support interchangeability unapproved |
| `cloud_support` | Title: Cloud Support Engineer; duty: Own support cases from triage through follow-up | [JOB-US-010](https://www.choppingblock.ai/jobs/staff-cloud-support-engineer-at-snowflake) — Snowflake; row 64, C/J (experience H, source L) | Generic nontechnical customer service alone; use cloud posting context |
| `network_administration` | Title: Network Administrator; duty: Activate/configure Cisco equipment | [JOB-US-018](https://www.apexsystems.com/job/3049433_usa/network-administrator) — Everforth Apex Systems; row 80, C/J (experience H, source L) | Networking skills alone |
| `cybersecurity_analysis` | Title: Cybersecurity Analyst; duty: Assess technology, cloud and AI risks | [JOB-US-030](https://www.remotesource.com/jobs/h-y2Z8YlfrygMX1tsAHay-cybersecurity-analyst-v-remote-at-csaa-insurance-group) — CSAA Insurance Group; row 92, C/J (experience H, source L) | Do not infer SOC/incident-response equivalence from a risk-focused role |
| `accounting` | Title: Accountant; duty: Support forensic accounting engagements | [JOB-057](https://www.mdd.com/openings/senior-accountant-london-on/) — MDD Forensic Accountants; row 72, C/J (experience H, source L) | Spreadsheet use alone; forensic/general accounting equivalence needs job review |
| `human_resources_coordination` | Title: Human Resources Coordinator; duty: Maintain accurate personnel records and HR data | [JOB-026](https://ca.linkedin.com/jobs/view/human-resources-coordinator-at-modern-technical-staffing-inc-4474789060) — Modern Technical Staffing Inc.; row 27, C/J (experience H, source L) | Generic coordination or interviewing alone |
| `marketing_coordination` | Title: Marketing Coordinator; duty: Publish approved campaigns | [JOB-027](https://ca.linkedin.com/jobs/view/marketing-coordinator-at-triumph-group-of-companies-4473397106) — Triumph Group of Companies; row 28, C/J (experience H, source L) | General coordination/social-media use alone |

## Interpretation and population blockers

- `JOB-001` records both ML engineering and AWS minima; `JOB-006` records software
  development and agentic AI/LLM minima; `JOB-US-004` records several mandatory
  domain-specific minima; `JOB-US-024` records education-dependent experience
  alternatives. Do not reduce these to one guessed `required_months`, add years
  together or infer satisfaction from a generic title. The current scorer accepts
  one reviewed experience requirement per job: confirm how these complex postings
  should be represented/evaluated, or keep them out of active matching until reviewed.
  Changing that contract requires an explicit policy decision, not a weight change.
- Column G combines required and preferred skills. Review and separate them using
  source evidence before preparing SQL payloads. No automatic all-required conversion.
- Nine experience cells, 38 education cells and seven posting-date cells are blank
  or exactly `Not stated`. These are missing recorded values, not candidate zeroes
  or permission to infer dates/requirements from a seniority label. Preserve the
  Final missing-value rules. Employer Job ID is missing/`Not stated` on 54 records;
  the internal Record IDs remain distinct.
- There are no separate reviewed category or country columns. Locations contain
  place names and mixed formats; the US Record-ID prefix alone is not a reviewed
  country field. Analytics metadata still needs data review. The approved buckets are Unknown
  and Canada & United States; see [Job analytics](Job_Analytics.md). Do not fabricate category/country totals from these labels.
- Title/duty evidence in some postings supports more than one possible target
  category. Approve relevant duties per actual experience requirement rather than
  assigning every role in that category. Academic work needs explicit relevant
  duties and valid periods; skills/course titles alone still do not count.
- Initial launch preparation retains 30-50 reviewed postings. Collection is
  uncapped and all 128 recorded postings remain available for review. Check
  requirements and current availability before activation. Complex postings stay
  collected but outside active matching until representation is explicitly agreed;
  do not delete or flatten them.

## Planning-chat correction — ready to paste

The current dataset is the Google Drive `Job_Postings_Dataset.xlsm`, not the blank
local XLSX template. Read-only inspection found 128 recorded postings with distinct
internal IDs. The relevance proposal now includes concrete title/duty evidence,
worksheet rows, original source links and exclusions, but remains inactive. Actual
posting activity and completeness require review; complex experience minima and
education alternatives must not be flattened into invented rules. Required versus
preferred skills and category/country metadata need review before SSMS population.
Retain 30-50 reviewed launch postings, uncapped collection and all 128 records;
complex postings remain inactive until representation is explicitly agreed.
Application runtime remains Azure SQL only: no Drive/Excel dependency, imports,
live Azure operations, source-document edits, deployments, commits or pushes were
performed. All prior budget, lifecycle and provisioning-pause decisions remain.
