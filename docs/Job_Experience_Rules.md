# Per-job experience review — mechanism implemented, data approval pending

22 October 2026. No job rule or posting is activated by this change. Use the
Azure SQL `Jobs.JobDetails` JSON field after migration 011 (formerly Jobs.Payload);
no new service, dependency or occupation taxonomy is needed for these rules. Each rule belongs only to its stable internal
`job_id`, which the repository checks against the SQL row identity.

## Empty structure

`config/job-relevance.empty.json` is an empty, inactive payload fragment, not a
runtime policy file or job collection. It contains `required_months: null` and an
`experience_rule` with `reviewed: false`, empty `accepted_title_phrases` and empty
`duty_rules`. Real rules are entered only when reviewing actual launch postings.

`required_months` is recorded once on the containing job. It is the explicitly
reviewed duration, not inferred from title, seniority, dates or relevance phrases.
The `reviewed` flag approves the containing duration and relevance evidence as a
unit. A reviewed rule requires a nonnegative integer duration. Each optional duty
rule contains a `phrase` and an explicit `context_all` list. Every listed context
phrase must occur in eligible evidence in the same dated employment entry as the
duty phrase. An empty context list explicitly means the reviewer judged that duty
phrase sufficiently specific without additional context; never omit necessary
context just to increase matches.

Employment may qualify by an accepted title OR a duty phrase with all required
context. Context may use that role's title/duties, never another role, a global
skills list or the job posting itself. Academic/project entries require duty
evidence and duty-based context; their titles alone cannot qualify. Case and
whitespace normalize; punctuation and versions remain meaningful. Negated evidence
is excluded conservatively. Only valid per-entry periods count; overlapping
qualifying periods are merged. Evidence and source dates remain in the existing
profile provenance. Internal experience keys are derived from the exact Job ID,
not a shared category, preventing cross-job/category leakage.

Missing/draft rules leave candidate experience unknown. A known positive
`required_months` still participates in scoring: unknown contributes zero and is
flagged. Do not set duration to null merely because relevance is unreviewed: null
means the job has no recorded scorable duration under the Final missing-value
rule. Explicitly zero required months still scores 100, as already approved.
Malformed reviewed rules fail closed as configuration errors. No score weight,
threshold, ranking or five-result rule changes.

The old `experience_key`/global `experience_relevance_terms` cannot supply production
candidate experience. The worker supplies its real SQL jobs to parsing. The
20-category catalogue remains paused, inactive review material and is not copied
into per-job rules. Re-enter/review any old mappings as individual job evidence;
do not activate them through a compatibility fallback.

## Short SSMS/job-review guide — owner execution later

1. Select 30–50 launch candidates from the retained collection. Check current
   availability and requirements against each original source; record that review.
   Collection stays uncapped. Keep complex postings collected but outside active
   matching until their representation is explicitly agreed.
2. Preserve internal Job ID versus employer ID, source links, required/preferred
   distinctions and missing values. Record the explicit required months; do not
   flatten multiple minima or education-dependent experience alternatives.
3. Review accepted title phrases and optional duty/context pairs against this
   particular posting. Copy the empty fragment into its payload, populate only
   real reviewed evidence and set `reviewed` true only after approval. Record
   review evidence privately with the posting; do not put personal content in logs.
4. Validate the full payload offline with `emerald.jobs.validate_job` before SSMS
   entry. A missing rule is allowed and produces unknown experience; a malformed
   approved rule is rejected. Automated fixtures exercise the mechanism, not real
   posting approval or availability.
5. `dbo.SaveReviewedJob` already accepts nested JSON in `@JobDetails` after 011 (`@Payload` in historical 003) with stable
   `@RecordId`. No schema migration is needed for this rule field. Save reviewed
   preparation data in an owner-controlled transaction and set `Active=0` before
   committing. The existing procedure's insert default is Active=1, so do not call
   it as a standalone draft-import operation. The application/runtime performs no
   import or activation here. Actual SQL procedure execution remains unverified.
6. Separately authorize activation only after requirements, availability and rule
   review are complete. Never use a draft duration/rule, guessed minimum, copied
   catalogue or unknown current availability to activate a launch posting.

No representative-resume evaluation set is required before deployment. Broader
parsing evaluation remains later improvement work. Existing Azure verification,
security, $200 lifecycle budget, maximum 30 deployed days and provisioning pause
remain. No live SQL/Azure operations, provisioning, deployment, commit or push are
authorized or performed in this milestone.

## Safe maintenance and activation

Use the corrected SaveReviewedJob procedure and ordered checklist in
[Database_Corrections.md](Database_Corrections.md). New jobs remain inactive;
explicit activation and edits to active postings require actual requirement and
current-availability review. Exact internal IDs and optional employer IDs remain
distinct. Keep unknown requirements explicit and complex postings inactive.


After 012, the same experience/skill/education requirements remain in JobDetails;
JobSkills is removed only after unique-information guards. Current posting metadata
is assembled from Jobs columns. See [Database_Redundancy.md](Database_Redundancy.md)
for the final procedure contract; no relevance mappings or scoring rules change.
