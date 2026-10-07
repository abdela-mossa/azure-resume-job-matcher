# Emerald UI design

Approved design record · 6 October 2026

This document describes the intended website and separately records what works
today. A design preview demonstrates layouts; it is not a working matching
system. The latest decisions below take precedence over conflicting older UI
descriptions. The static prototype remains the design reference. The approved public-page UI
integration into Flask is complete; later functionality still requires approval.

## Branding and layout

- Company: **Emerald**. Product description: **Resume Scanner and Job Matcher**.
- Logo: an emerald-green faceted gemstone beside “Emerald”; gemstone alone for
  compact icons. The prototype uses `design-preview/emerald.svg`.
- Main pages use white backgrounds, emerald-green accents, pale-green supporting surfaces,
  readable dark text, responsive layouts, and visible keyboard focus. Primary
  buttons and links use dark emerald (`#047857`).
- The shared full-width header uses `#047857` with white company name, subtitle,
  and navigation links. The gemstone stays emerald-colored on a small white
  rounded background. Underlined hover states and white keyboard-focus outlines
  remain visible. The header uses a viewport-wide flex layout with space-between:
  brand at the far left, navigation at the far right, and 40px horizontal desktop
  padding. It is independent of the centered main-content container. At 1,000px
  and below it stacks with 20px padding; at 540px and below padding is 16px and
  navigation remains an always-visible two-column grid. No hidden menu is needed.
  Current-page links (including the Home brand) are visibly marked and use aria-current.
- The logo/name links Home. Header navigation: How it works, About Us, Contact Us,
  and Admin sign-in. Footer navigation: Privacy and FAQ. No Preview Controls row
  or role/state selectors. At narrow widths, header links form a two-column grid.
- Shared body text is 16px with comfortable line spacing, restrained content widths,
  readable helper text, consistent subtle borders/shadows, and spacious touch targets.
  Cards and form fields stack on mobile; long text wraps without widening the page.
- Home has a reduced header-to-hero gap so more of the upload card is visible.
  Only Home spacing changes; the centered content and upload-card design remain intact.

## Users and access

Job seekers use the public website anonymously, without registration or sign-in.
One website **Admin** area contains the dashboard, jobs, aggregate operational
analytics, and application settings. It has no user-management or registration
page. Administrators cannot view uploaded resumes or individual candidate profiles.

Administrator accounts and role assignments are managed through **Microsoft
Entra ID**. Website Admin access does not automatically grant Azure resource
permissions. Cloud operators use **Azure** for resources and billing, with no
separate cloud-operator website page. A shared Admin area does not replace
server-side permission checks in the future application.

## Public experience

**Home/upload → processing → results with visual analytics.**

Home says “Find jobs that match your skills and experience,” accepts PDF and DOCX
resumes up to **5 MB**, and provides a **Find Matching Jobs** button. The current
file-size convention is 5,242,880 bytes. Job seekers need no account.

Processing shows the current stage: reading the resume; identifying skills,
relevant experience, and completed education; then matching jobs. Use a loading
indicator without invented progress percentages or completion countdowns.

Results show up to five qualifying jobs ranked by overall score. Each card has
title, company, location, posting date, application link, circular overall
percentage, match label, strengths, gaps, and visual skills/experience/education
alignment bars. Use “posting date unavailable” when the source has no date.
Describe gaps cautiously, for example **“not identified in the resume”**, rather
than claiming a person lacks a skill. Scores describe alignment with job
requirements, **not the probability of being hired**. Include Upload another resume.

Provide distinct states for missing/empty/invalid/oversized uploads, processing
failure, successful processing with no qualifying matches, fewer than five
matches, and expired sessions. Missing data or an unconnected service is a
different state from a measured empty result or processing failure.

## About Us, Contact Us, and FAQ

**About Us** explains comparing resumes against curated job requirements across
skills, relevant experience, and completed education. It honestly identifies
Emerald as the student Work Integrated Project by Abdela Ahmed Mossa and Michael
Zewde, without claiming an established recruitment business, employer affiliation,
or college endorsement. Get started links back to Home/upload.

**Contact Us** has required name, email, subject, and message fields, explicit
labels, per-field errors, invalid-field semantics, and a keyboard-focusable status
summary. No attachments. It warns visitors not to include resumes or sensitive
personal information and states that sending is not connected. Review message
validates locally; valid input receives an honest **nothing sent or saved** notice,
never a delivery confirmation. No request, storage, logging, or echo of the entered
contents is performed. Values exist only in the current form DOM and are discarded
when navigating away or refreshing; browser-level autofill behavior is outside the
prototype's control. The form uses no field names that could serialize personal
input into a fallback URL. No contact address or account has been invented.

Before contact delivery is implemented, decide the real recipient/destination,
message-retention and deletion policy, who can access messages, and privacy notice.
No contact backend, registration, chatbot, newsletter, or other feature is added.

**FAQ** uses native keyboard-accessible expandable questions on supported PDF/DOCX
files and 5 MB size, anonymous use, score meaning, up to five qualifying matches,
and planned 24-hour expiry. It explicitly separates planned privacy behavior from
the static preview: file contents are not read/uploaded, and no profiles or result
records exist. Backup-retention limitations remain explained in Privacy and FAQ.

Developer guidance lives here rather than in visitor copy: qualification/ranking
uses raw scores; overall display/labels use the rounded one-decimal value; only
real qualifying records may fill the retained templates, with no filler cards.
Processing limits and Entra/backend configuration remain implementation decisions.

## Matching and score display

Initial weights: **skills 60%, relevant experience 25%, completed education 15%**.
Initial configurable qualifying threshold: **60%**.

| Rounded displayed score | Label |
|---|---|
| Above 90% | Excellent Match |
| 80% through 90% | Strong Match |
| 70% to below 80% | Good Match |
| 60% to below 70% | Moderate Match |
| Below 60% | Below initial threshold (not a qualifying match label) |

Display the overall score to **one decimal place**, including a trailing decimal
zero. Assign the full match label from that same rounded value; the circular
indicator must agree with the displayed score. `scorePresentation` in the
prototype centralizes this presentation rule without computing any resume scores.
Qualification and ranking use the **unrounded** score, with an initial qualifying
threshold of 60%. Apply qualification before formatting: rounding cannot make an
ineligible score qualify. Distinct raw scores may share a displayed percentage;
keep their original ranking. This resolves the previous display-precision question.
Scores below 60% before rounding are excluded even if their display would round to 60.0%.

The proposal additionally specifies removing a component with no recorded job
requirement and redistributing its weight; unknown candidate information scores
zero for a required component. Preserve the distinction between unknown and an
explicit requirement of zero. These matching rules are not implemented today.

## Administration

- **Dashboard:** entry to Job Management, Operational Analytics, and Application
  Settings after Microsoft sign-in.
- **Job Management:** search, add, edit, deactivate, reactivate, and delete with
  confirmation. Deactivated jobs remain stored but are excluded from matching.
  Fields: title, company, location, description, required skills, minimum relevant
  experience, education requirement, posting date, and application URL. The
  preview expresses experience in months.
- **Operational Analytics:** aggregate upload attempts, completed and failed
  processing, active postings, daily processing, match categories, average
  processing time, and date filters. Successful processing with no qualifying
  matches counts as a success, not a failure. No personal profiles or resume
  content. Unavailable metrics must not appear as measured zero activity.
- **Application Settings:** validated processing limits and matching threshold.
  Persist and enforce them on the server in the future application.

## Privacy and data

Use private temporary resume storage. Delete source resumes after successful
extraction and profile storage; discard raw extracted text after parsing.
Anonymous sessions, candidate profiles, and results expire within **24 hours**.
Block access at expiry and retry failed cleanup. Job postings persist separately.

Operational logs must contain no resume content or personal information. Live
deletion does not immediately erase retained backups; copies may remain for
their configured retention period. Restored data must retain original expiry
rules. These are future requirements, not claims about deployed infrastructure.

## Verified current status

Inspected: root README, both Word documents in `docs/`, the prototype README,
HTML/CSS/JavaScript/SVG, Flask routes/templates/styles, requirements, and upload
tests. There was no existing `UI_Design.md`.

Verification on 6 October 2026: all six upload-validation methods and three
meaningful UI-integration methods passed (nine total), with resource warnings
treated as errors. The success-message assertion was updated to the approved copy.

| Area | What works today | What is not implemented |
|---|---|---|
| Flask application (`app.py`) | Shared Emerald templates and seven public routes; server-side missing/empty/extension/5 MB validation; basic PDF and DOCX checks; exact approved validation message | Extraction, profiles, processing stages, matching, results, administrator access/dashboard, analytics, Entra sign-in, SQL/Azure |
| Upload handling | Reads bounded data for validation, closes the upload, and saves no application-owned resume file; larger multipart requests may use temporary OS files cleaned up with the request | Private Azure storage and extraction/profile retention lifecycle |
| Emerald prototype (`design-preview/`) | Static navigation, metadata-only picker checks, current-stage/failure layouts, distinct result states and public analytics surfaces, admin/contact forms, local validation, About Us/FAQ/privacy layouts | Real upload/content validation, processing, scoring, authentication, authorization, job persistence, measured analytics |
| Retained UI structures | Inert job-card, overall-circle, alignment-bar, and chart templates; admin form and confirmation helpers | Populating these structures with real data and wiring record actions |

Flask is pinned to 3.1.3. Its existing six automated test methods cover the page,
accepted PDF/DOCX-shaped inputs, rejection cases, exact size limits, and DOCX
structure/decompression limits. Test documents are synthetic validation fixtures,
not proof of extraction accuracy, full document validity, or malware detection.

**Sample-data audit:** no fictional job records, sample match scores, or fabricated
analytics remain in `design-preview`. Counters display “Not available” and charts
are empty. No browser persistent storage is used. Remaining numeric examples are
design rules (weights, thresholds, size and validation ranges), not measurements.
Synthetic PDF/DOCX inputs remain in `tests/test_upload.py` intentionally. Proposal
version 0.3 still contains a scoring example; the Word documents were not changed.

## Integrated Flask pages

The approved design is now served by shared `base.html`, `_header.html`, and
`_footer.html` templates. Current-page semantics, full-width emerald header,
gemstone, comfortable edge padding, centered Home content, responsive navigation,
white backgrounds, focus styles, and the latest badge-free Home are preserved.
The static `design-preview` remains separate and was not changed during integration.

| Flask route | Current behavior |
|---|---|
| `/` | GET Home; POST validates and discards uploads; errors remain in the Emerald layout |
| `/how-it-works` | Describes planned extraction/matching and current validation-only behavior |
| `/about` | Purpose, student authorship, honest project boundaries, Get started |
| `/contact` | Approved form is disabled; no submit action, handler, or delivery claim |
| `/faq` | Anonymous use, files, score meaning, future matches, and current versus planned retention |
| `/privacy` | Actual validation/discard behavior first; extraction/profile deletion and 24-hour expiry explicitly planned |
| `/admin/sign-in` | Microsoft authentication unavailable; disabled button, no credential fields or dashboard link |

A valid upload displays: **“File validation passed. Resume extraction and job
matching are not implemented yet. Your uploaded file has been discarded.”** It
does not redirect to processing or results. No fictional records or metrics are
introduced. Admin/contact POST requests are not accepted; dashboard, processing,
and results routes do not exist in Flask. Contact is intentionally more restrictive
than the reference form's local-validation demonstration: all fields are disabled.
No JavaScript is needed by the integrated pages.

The existing request-size, file-size, multipart and basic-format checks remain.
The upload is closed on success, ordinary rejection, and validation exceptions;
blank filenames now also enter the explicit cleanup block. Werkzeug may spool
multipart files temporarily, with request cleanup closing those streams. Tests
cover the existing validation cases plus tracked stream closure, all linked pages
and static assets, and prevention of simulated admin/contact access.

Rendered desktop/mobile inspection remains pending: no browser was connected.
Responsive CSS and contrast were inspected, and test-client checks verified routes,
active-page navigation, logo/CSS loading, and unavailable-feature boundaries.

## Separate design-preview screen and state inventory

Review routes are URL fragments on the static preview. They are not testing
controls in website navigation. No fictional jobs, scores, or analytics are used.

| Screen or state | Direct route | Design behavior |
|---|---|---|
| Home/upload | `#home` | PDF/DOCX picker, 5 MB copy, anonymous flow |
| Upload errors | `#home?state=missing`, `empty`, `type`, `large`, `format`, `quota` | Specific error and upload action; each state uses its own `state=` value |
| Processing: reading | `#processing` or `#processing?state=reading` | Reading is marked as current |
| Processing: identifying | `#processing?state=identifying` | Skills, experience, education stage is current |
| Processing: matching | `#processing?state=matching` | Matching stage is current |
| Processing failure | `#processing?state=failed` | Clear failure message and Try again |
| Results awaiting connection | `#results` | Explicitly says matching is not connected and no search completed |
| No qualifying matches | `#results?state=none` | No jobs met current threshold; Upload another resume |
| No active postings | `#results?state=nojobs` | Jobs currently unavailable |
| Expired results | `#results?state=expired` | Results/session expired; new upload action |
| Future populated results | Inert `public-results-template` and `match-card-template` | Up to five real qualifying jobs, ordered by raw score; fewer jobs leave no filler cards |
| Public visual analytics | Part of result-state layouts | Skills/experience/education comparison and overall alignment by job; unavailable surfaces until real results exist |
| Admin sign-in | `#signin`; `?state=failed` or `?state=denied` | One Microsoft entry, error states, no credential collection |
| Dashboard | `#dashboard` | Jobs, operations, settings navigation |
| Job Management | `#jobs` | Honest empty table, search and status filter |
| Add/edit form | `#jobs?state=add` or `#jobs?state=edit` | Blank fields; no records created or edited |
| Delete confirmation | `#jobs?state=delete` | Delete removes a posting; deactivation retains it and excludes it from matching; no mutation in preview |
| Deactivation confirmation | `#jobs?state=deactivate` | Explains retention and matching exclusion |
| Operational Analytics | `#analytics` | Unavailable metrics, empty charts, date validation; no fabricated statistics |
| Application Settings | `#settings` | Local validation only; unconfigured daily limit, initial 60% threshold |
| Information | `#how`, `#privacy` | How it works and retention/access boundaries |
| About Us | `#about` | Purpose, student authorship, honest project boundaries, Get started |
| Contact Us | `#contact` | Required-field/email validation only; no sending or persistence |
| FAQ | `#faq` | Five expandable questions; planned versus current behavior clearly distinguished |

The processing preview does not advance on a timer or claim real processing.
The current-stage layouts are representations of future status updates. There is
no separate extracted-information review step. Confirmation dialogs are reviewable
without inserting fake job records. Full match labels are used throughout.

## Verification and later implementation decisions

- Checked all 13 screen routes, contact required-field/email validation and honest
  unavailable-send feedback, preserved result states, and presentation boundaries using JavaScript
  execution with DOM stubs, not a real browser. Inspected desktop/mobile CSS rules,
  long-text wrapping, labels, focus styles, and retained templates. Primary white
  on dark-emerald contrast is 5.48:1. No connected browser was available for rendered
  desktop/mobile screenshots or actual keyboard interaction; those checks remain
  necessary before further integration or release. No claim of pixel-perfect visual verification.
- **Production processing limits remain undecided:** daily volume, reset timezone,
  quotas, retries, concurrency, and permitted settings ranges. The preview's
  1–1,000 daily limit and 60–100% threshold range are layout constraints, not a
  production policy. The hard-coded posting-date maximum was removed.
- **Entra configuration remains future work:** tenant/app registration, app roles,
  permitted administrators, and server-side enforcement. Website Admin permission
  does not grant Azure RBAC permissions. The older proposal's website account
  management description is superseded by Entra-managed accounts/roles.
- Future implementation must implement extraction,
  real asynchronous status, session ownership/24-hour expiry, matching, real jobs,
  persistence, privacy cleanup, and aggregate measurements. A successful request
  with no qualifying matches counts as completed processing, not failure.
- Still settle education equivalence and supported experience/skill normalization
  during matching implementation. The proposal has additional job metadata beyond
  the UI form; map that data model before persistence work.

No visual-design decision about score precision remains open. The outstanding
questions concern production limits, identity configuration, matching semantics,
contact destination/message retention, and rendered browser verification. The public-page Flask integration is complete. No further backend functionality is included.

## References

- [Project README](../README.md)
- [Prototype notes and viewing instructions](../design-preview/README.md)
- [Proposal version 0.3](Resume_Scanner_Job_Matcher_Proposal.docx)
- [Azure architecture submission](Azure_Architecture_Professor_Submission.docx)
