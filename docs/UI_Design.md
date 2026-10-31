# Emerald public UI design and current status

Updated 20 October 2026. The [Final architecture reference](Architecture_Final.md),
based on the supplied Final proposal and corrected Azure architecture, supersedes
older UI requirements. This document preserves useful public design decisions and
labels historical layouts separately. See the [implementation plan](Implementation_Plan.md)
for remaining work and acceptance evidence.

## Branding and layout

Always use **Emerald RSJM** (or **EMERALD RSJM** in uppercase copy) for the company
name in public text, page titles, accessibility labels and future updates. Do not
shorten the company name to Emerald. Technical identifiers and gemstone/color
descriptions retain their existing names.

Emerald is the individual Resume Scanner and Job Matcher student project by Abdela Ahmed Mossa. Keep the faceted emerald gemstone, white backgrounds, dark emerald
(`#047857`) actions/header, pale-green surfaces, readable dark text and visible
keyboard focus. Do not imply an established recruitment business or endorsement.

The approved full-width header keeps the gemstone and full company name. Desktop
links remain visible at the right. At 1,000px or below, a labelled Menu button and
hamburger toggle a vertical panel with aria-expanded/aria-controls, visible focus
and Escape-to-close. Hidden links are not focusable. A shared compact graduate
banner appears below navigation on every public page; its CTA targets the homepage
upload section. The 32/68 desktop split stacks image then text at narrow widths.
Branding, image, disclosure and responsive appearance are the final visual baseline.
Actual browser/zoom/keyboard verification remains pending.

Final public navigation: Home via logo, How it works, About Us, Contact Us; footer
Privacy and FAQ. **No website staff sign-in or administrator dashboard.** The obsolete
Admin sign-in link, route and template have been removed. Staff use Entra admin center, Azure Portal,
Cloud Shell/CLI, SSMS and private Azure Boards, not a website Admin area.

## Planned public experience

Anonymous Home/upload -> processing -> up to five qualifying jobs and visual
analytics. Resume files are PDF/DOCX, up to 5 MB (5,242,880 bytes); Final processing
limits also require at most five PDF pages or 15,000 DOCX text characters.
Page/character checks, malware gating and extraction are not implemented today.

Processing shows real stage updates with no invented percentages or countdowns.
The browser polls with increasing intervals; the queue worker performs extraction,
parsing and matching. Keep distinct invalid/oversized input, processing failure,
awaiting-connection, no active jobs, no qualifying matches, fewer-than-five matches
and expired-session states. An unconnected service is not a measured empty result.

Results use real qualifying postings with title, company, location, posting date
(or date unavailable), application link, circular overall percentage, strengths,
gaps and skills/experience/education alignment bars. Say "not identified in the
resume" rather than asserting a person lacks a skill. Scores express alignment,
not hiring probability. Include Upload another resume; never add filler records.

Matching weights remain 60% skills, 25% relevant experience and 15% completed
education. Missing job requirements renormalise remaining weights; unknown candidate
values score zero for required components and are flagged. Exclude unscorable jobs.
Apply 60% qualification to raw scores; sort by overall score, skills score, Job ID.
The retained UI presentation uses one decimal place and derives labels from that
rounded display: above 90 Excellent, 80-90 Strong, 70-below 80 Good, 60-below 70
Moderate. Rounding must never admit a raw score below the threshold. Presentation
helpers in the preview do not compute or verify matching scores.

About Us explains purpose/student authorship and links Home. FAQ explains files,
anonymous use, score meaning and planned expiry, separating future behaviour from
the current validation-only demo.

## Planned Contact Us

Use a submitted form with required email, category, subject and message; optional
name and error reference. Up to two PDF/PNG/JPEG attachments, each 5 MB, require
validation and an authenticated clean scan of the exact file before release.
Accessible labels, field errors, keyboard focus and an honest status summary remain
useful design requirements. Warn against resumes and unnecessary sensitive details.

SQL records the request before receipt is confirmed. Functions transfers to private
Azure Boards with bounded retries/duplicate prevention and an authorised managed
identity. Visitors have no Boards access. Helpdesk uses Boards case states and
individual delegated Gmail access for replies. This replaces both the old local
contact-preview design and the v06 mailto plan. Sending, scanning, SQL, Boards and
mailbox integration remain unimplemented/unverified; no destination is invented.
Closed records, attachments and emails are deleted within 30 days, including Boards
permanent deletion/email Trash, subject to disclosed backup/soft-delete limits.

## Privacy and staff access

Planned source deletion follows extraction/profile storage; raw text is discarded
after parsing. Anonymous sessions/profiles/results become inaccessible at 24 hours,
with hourly cleanup and retried deletion. Restores enforce original expiry. Live
deletion does not immediately erase backups. Operational logs/aggregate analytics
exclude resume content, profiles, personal details, cookies and secrets.

The four groups are Super Admins, IT Admins, Database Admins and Helpdesk Admins.
Database Admins are Entra administrator on both SQL logical servers and can access
all database data, including temporary profiles/results, for administration.
Helpdesk has no SQL, resume or quarantine access; only clean released support
attachments. Do not promise that all administrators cannot see profiles. The
Privacy template now explains this planned access and the current discard-only demo. Permissions are planned, not established by group names.

## Verified current application

Twenty current local checks passed on
20 October 2026 with ResourceWarning
treated as an error. Tests cover routes/assets, disabled features, upload validation,
size/multipart regressions and cleanup; no live cloud or browser test was performed.

| Route / area | Current behaviour |
|---|---|
| `/` | GET Home; POST performs bounded PDF/DOCX validation and discards data; no processing redirect |
| `/how-it-works`, `/about`, `/faq` | Public information pages; planned functionality is not runtime evidence |
| `/contact` | Disabled Final-aligned field layout/copy, no sending handler; POST 405; no support integration |
| `/privacy` | Current discard-only notice, two-region plan, broad Database Admin access and planned retention |
| `/admin/sign-in` | Removed; GET and POST return 404 |
| `/dashboard`, `/admin`, `/admin/sign-in` | Absent (404) |
| `/processing`, `/results`, `/analytics` | Public production presentation with unavailable defaults; confirmed backend data required for other states |
| Uploads | Basic signatures/package/XML/size checks; bounded decompression; explicit stream closure, including exceptions |
| Hosting | Render-specific YAML and Linux Gunicorn preparation; no live host verified here |

Format-check copy: **"Your file passed the format check. Job matching is currently
unavailable. Your file was not retained."** Larger multipart files
may use OS temporary storage cleaned up with the request. Basic checks do not prove
safe content or a genuine resume. Preserve the multipart buffer fix and tests.

No extraction, profile storage, scoring, results, measured analytics, SQL, scan gate,
Entra service integration, support transfer or Azure recovery is verified.

## Production public presentation

The current public templates and routes are documented in
[Production UI](Production_UI.md). Processing/results/analytics use unavailable
defaults until real backend status/data is supplied. Their reusable partials support
loading, empty, failure, expiry and confirmed records without fixture data.
The previous local-only launcher has been retired. The approved branding, menu,
banner and responsive layout remain. Contact retains seven categories and a 2,000-
character limit plus two optional PDF/PNG/JPEG attachments, 5 MB each, with submission
disabled. All development/temporary-hosting notices are kept in project documentation.
`/processing`, `/results` and `/analytics` serve user-facing unavailable states.

## Historical static preview

`design-preview/` is separate from Flask. Its public layout/state references remain
useful: `#home`, `#processing?state=reading|identifying|matching|failed`, `#results`
(awaiting connection) and `#results?state=none|nojobs|expired`, plus information pages.
Each `state` value is a separate URL, not literal pipe syntax. Job-card/circle/bar/
chart templates are inert. The picker checks metadata only, never document content.

The simulated `#signin`, `#dashboard`, `#jobs`, `#analytics` and `#settings` screens,
job mutation/confirmation forms and website Admin permission assumptions are
**superseded historical layouts, not implementation requirements**. Their simulated
sign-in proves no authentication. `#contact` demonstrates older local-only form
validation, not the Final schema or delivery. Preview operational counters are
unavailable, not measured zeros. A persistent historical notice now labels the preview HTML. Preview JavaScript is unchanged.

## References

- [Project README](../README.md)
- [Final architecture and source locations](Architecture_Final.md)
- [Implementation plan and evidence](Implementation_Plan.md)
- [Static preview viewing instructions](../design-preview/README.md)

## Backend milestone update — 21 October 2026

The earlier validation-only and dependency restrictions above are historical. The user approved offline Azure-targeted backend implementation and necessary dependencies. See [current implementation, policies and evidence](Backend_Implementation.md). Fifty tests pass locally; actual SQL/Azure behavior remains unverified. No spreadsheet dependency or seed records are introduced. The production appearance and architecture are preserved; provisioning/deployment/commit/push remain paused.

## Offline correction status — 21 October 2026

The approved appearance is preserved. Current backend corrections, source comparison,
licensing/first-closure amendments and deployment preparation are recorded in
[Offline_Corrections.md](Offline_Corrections.md). Eighty-one tests pass locally; SQL/Azure
execution, authentication, effective deletion and recovery remain unverified.
Provisioning, deployment, commit and push are paused for this milestone.
