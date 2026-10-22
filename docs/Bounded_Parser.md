# Bounded parser implementation — 22 October 2026

Approved scope: improve the smallest deterministic parser within the existing
Final flow. Document Intelligence Read still performs extraction using
`prebuilt-read`; there is no second OCR pipeline or added Azure service.
Existing upload validation, exact-file clean scan, session security, processing,
retention, production UI and job-data source remain unchanged.

## Separate responsibilities

1. `emerald/extraction.py` turns bounded Read text into factual skills, explicit
   completed qualification codes and role records: title line, duties, project
   context and an explicit month-level period. It does not assign occupations,
   infer relevance, score or contact services. Facts remain transient during parsing.
2. `emerald/relevance.py` checks role evidence against separately approved mappings,
   excludes skills-list-only evidence and requires relevant duties for academic/
   project records. It merges overlapping accepted intervals and preserves wording,
   source dates and derived-month provenance. No mappings means unknown experience.
3. `emerald/parsing.py` keeps the existing `parse_profile` interface, composes these
   two steps and normalizes the profile. The processing worker separately calls
   the unchanged scoring functions in `emerald/matching.py`.

The 20-category catalogue is paused, inactive review material. It is neither
expanded nor loaded. No runtime policy file is generated or activated. Required/
preferred distinctions, original job requirements and complex-posting exclusions
remain. Azure SQL is still the only runtime job database; no spreadsheet is loaded.

## Supported bounded patterns

- Case-insensitive common employment headings: Experience, Work Experience,
  Professional Experience, Employment, Employment History and Work History.
  Academic Projects, Course Projects, Student Projects, Projects and Research
  Experience establish project context; a project title alone cannot qualify.
- Explicit `Title:` / `Role:` fields or a leading title line; `Duties:` /
  `Responsibilities:` fields and clearly attributed bullets in named role sections.
  Blank lines separate records. Adjacent records in a named section can also split
  at clear title-plus-date lines or explicit title labels with one range per role.
  Multi-role blocks without those boundaries remain unknown.
- Month/year ranges such as `January 2020 – January 2022`, `Jan. 2020 to Jan. 2022`,
  `01/2020 - 01/2022`, `2020-01 — 2022-01`, and endpoints of `Present`. Invalid,
  reversed or future periods, full day-level dates and year-only ranges remain
  unknown. Present uses the UTC processing month and excludes the partial month.
  Same-month experience is zero; end months are not added inclusively. Overlaps
  across relevant employment/projects are unioned, not summed twice.
- Education, Academic Background, Academic Qualifications, Qualifications and
  Education & Qualifications headings, plus the existing `Completed education:`
  field. An approved explicit qualification needs completion evidence such as
  completed, graduated, awarded or conferred; a past year alone is insufficient.
  In-progress, expected, negated or ambiguous completion remains unknown. Separate
  qualification records are assessed separately. No new abbreviation/equivalence
  dictionary, credential-level conversion or field-of-study inference is added.
- Recorded job skill names retain case-insensitive/whitespace-normalized matching,
  meaningful punctuation and version boundaries. Existing conservative negation
  filtering remains. No semantic aliases, related skills or proficiency inference.

Weights remain 60% skills, 25% relevant experience and 15% education. Unknown
candidate values contribute zero to required components with flags; absent job
requirements omit the component and renormalize. Threshold, ranking and five-match
maximum are unchanged. Out-of-contract experience totals are unknown, not truncated.

## Evidence and limits

Automated text fixtures exercise common headings, numeric/named month ranges,
Present, adjacent role boundaries, explicit completion, distinct qualifications,
academic duties, skills-list exclusions, unknowns and separation from scoring.
Existing security, upload and matching regressions remain. An adapter test checks
the existing `prebuilt-read` request contract using a double, not a live OCR call.
No fixture or artificial record is exposed through routes or loaded into a database.

Later improvements include multi-column/reading-order handling, role/company
disambiguation, blank lines inside a role, unlabeled prose, mixed date formats,
unrecognized degree abbreviations and subtle negation. A title line can include
employer wording; the parser does not infer a separate employer entity. Full-text
skill mentions do not establish proficiency. Conservative unknowns can reduce
recall. These automated cases do not establish general resume accuracy or live
Read reliability.

The owner explicitly approved proceeding without a representative-resume evaluation
set before deployment. Real-resume/consented evaluation is a later improvement,
not a deployment prerequisite. This does not waive actual Azure authentication,
SQL, scan-gate, hosting, permissions, cost or controlled-recovery verification.
For the planning chat: this approval supersedes the earlier representative-resume
release gate. The Final proposal's testing paragraph describing at least ten
consented/purpose-written resumes needs a later approved wording clarification;
its source text is not edited here. Automated isolated fixtures remain in use.
Source documents remain unchanged. Provisioning stays paused; the owner performs
later Azure operations. Preserve the $200 lifecycle budget and maximum 30 deployed
days. No provisioning, deployment, commit or push is part of this milestone.

## Per-job relevance completion

[Job experience rules](Job_Experience_Rules.md) supersedes the earlier generic
mapping input for production processing. Factual extraction is unchanged. The
worker now supplies real SQL jobs; parsing and scoring use only each job's reviewed
rule and its explicitly recorded required months. Global category terms are never
used by `parse_profile`, even when no jobs are supplied. The catalogue stays paused.
The mechanism is implemented; real rule approval remains launch-data preparation.
