# Emerald implementation plan and evidence

Updated 20 October 2026 against the [Final architecture](Architecture_Final.md).
The supplied Final documents govern scope. The public UI cleanup is complete locally. Later processing/cloud stages remain
planned and require separate authorisation. Azure provisioning remains paused.

## What is verified locally

The existing virtual environment ran:

```powershell
.\.venv\Scripts\python.exe -W error::ResourceWarning -m unittest discover -s tests -v
```

All 13 existing test methods passed on 20 October 2026. They cover route/assets and
navigation, disabled contact/sign-in boundaries, stream closure including exceptions,
basic PDF/DOCX validation, missing/empty/unsupported/oversized files, exact 5 MB
boundaries, malformed archives/XML and multipart safety limits. The multipart fix
keeps 128 KiB form-parser buffer headroom without raising the 5 MB file limit;
regression cases cross parser chunks and simulate `wsgi.input_terminated` streams.
This is not a live Linux Gunicorn, Render, browser or Azure test.

Current uploads are validated then discarded. No profiles, jobs database or results
are created. Werkzeug may spool larger uploads to OS temporary files cleaned up
with the request. Basic format validation is not full parsing or malware scanning.
The page/character limits remain planned until document reading is implemented.

## Known repository gaps

| Current evidence | Final requirement / remaining work |
|---|---|
| Admin link/route/template removed; old URL returns 404 | Complete locally; no website dashboard |
| Disabled Contact Us fields; POST returns 405 | Final submitted support form, SQL receipt, clean attachments, managed-identity Boards transfer and delegated Gmail replies all remain planned |
| Privacy now distinguishes current demo and Final planned access/retention/two regions | Complete locally; cloud controls remain planned; synthetic files only |
| No extraction, matching, SQL/Entra integration, scan gate or Azure telemetry in application | Implement and validate in stages; simulated preview is not evidence |
| No ARM JSON resources, readiness route, serving gate or recovery script in repository | Prepare against the fixed Final topology; deployment and drills require later authorisation |
| Render YAML and small Gunicorn configuration exist | Preserve temporary hosting preparation and upload tests; review Azure startup settings separately |

## Completed public UI cleanup milestone

**Approved by the user and completed locally on 20 October 2026.**

Removed the Admin sign-in link, route and template. Updated Contact Us, Privacy,
FAQ, About Us and footer wording, preserving branding/layout/CSS and upload handling.
Contact stays disabled with no form submission or simulated delivery. The separate
static preview now carries a persistent historical notice and is not served by Flask.

All 13 local test methods passed with ResourceWarning treated as an error. Tests
verify the removed route returns 404, no staff links appear, contact POST stays 405,
preview is outside Flask, and upload boundaries/cleanup regressions still pass.
Browser inventory exposed no browser, so desktop/mobile rendering and keyboard
checks could not be performed. CSS and logo assets are unchanged. No Render CLI,
credential environment variable or dashboard browser was available; deployment and
live settings are unverified. See [manual update steps](Render_Update.md).
No dependency installation, Azure provisioning or Final source-document changes.

## Later agreed stages

1. **Local processing preparation:** specify schema/migrations, session ownership,
   status transitions and duplicate handling; implement testable parsing/matching
   rules and curate 30-50 real reviewed postings with source/record IDs. Use at least
   ten consented or purpose-written resumes and known answers; test scanned PDFs,
   missing values, overlapping dates, missing requirements, threshold/tie ordering,
   no/fewer/more-than-five matches and encrypted/unsupported files. Do not label local
   fixtures as Document Intelligence integration evidence.
2. **Primary cloud proof after approval:** ARM JSON in Canada Central; verify web
   and Functions sharing B1, Always On, queue triggers, managed-identity host storage,
   firewalls, SQL identity access and exact-file clean-scan gating before standby.
   First validate subscription SKU support and actual prices within the same $200
   lifecycle budget. Review Gunicorn port/bind, worker/thread count, memory, timeout,
   logging and startup for Azure; `render.yaml` remains Render-specific.
3. **Full Final topology after proof:** Canada East standby and global services,
   separately configured SQL servers and broad Database Admin permissions, compatible
   secrets, least service permissions, private Boards transfer and released-only
   support attachment access. Test Helpdesk denials for SQL/quarantine/resumes and
   Database Admin administrative access on both servers. Verify positive and negative
   session ownership, CSRF, expiry, cleanup, telemetry exclusion and support deletion.
4. **Operational validation:** all blocked scan states, exact-version correlation,
   late events, duplicates, bounded retries/poison queue, quota refusal and alert
   delivery. Measure five concurrent sessions: latency, queue age, failures, memory,
   DTUs. Reforecast before a short manual two-instance test; autoscaling stays off.
5. **Recovery and closure:** lock/approval, website-only versus regional failure,
   planned versus forced SQL switch with loss acceptance, all-origins-unhealthy
   refusal, gate/readiness, compatible sessions and controlled failback. Measure
   the 60-minute recovery and five-minute SQL-loss objectives, including operator
   response. Export sanitised evidence/costs, remove authorised locks, tear down
   within budget/days and record any remaining backup/soft-delete retention.

## Release and evidence rules

A successful file-validation message is not successful extraction or matching.
A SQL receipt is not successful Boards transfer, and neither proves an email reply.
A passing readiness unit test is not an Azure recovery drill. Record commands,
expected/actual results, environment, dates and limitations with each milestone.
Rendered desktop/mobile and keyboard checks are still required; local route tests
do not prove layout. No live deployment URL was verified by this task.

Render remains a temporary synthetic-file demonstration. Keep the upload fix,
tests, pinned Linux Gunicorn and production-server preparation. No live Render
billing state is asserted. Do not migrate Render settings blindly to Azure.
Budget alerts cannot enforce the $200 ceiling; every chargeable test counts toward
it and the 30 deployed-day maximum. The selected main paid window is 21 days,
subject to validated costs and dates.

## Proposed Contact Us form limits and shared banner

Local public UI update, 20 October 2026: all public pages include one shared
`_graduate_banner.html` below navigation. The CTA always links to `/#resume-upload`.
The existing campus image, disclosure, responsive menu and banner proportions remain.

The disabled Contact Us preview now proposes a required message of at most 2,000
characters, a linked limit label and polite live character counter. Required category
choices: General enquiry; Resume upload issue; Job matches or results; Website or
technical issue; Privacy or data concern; Feedback or suggestion; Other. One optional
attachment is shown for PDF, DOCX, PNG or JPEG, at most 5 MB (5,242,880 bytes).

These are proposed UI limits, not a change to the Final architecture. In particular,
the Final proposal specifies up to two PDF/PNG/JPEG support attachments, 5 MB each;
the proposed single-file DOCX-inclusive preview must be reconciled before enabling
submission. The Final source and architecture reference remain unchanged.

The entire fieldset stays disabled, no form submits, Contact POST remains 405,
and no attachment is selected, accepted, stored or scanned. The counter script only
updates text locally; disabled fields prevent normal input. No support integration
or successful malware scanning is claimed. Future submission must enforce message,
category, file count, size, extension, signature and safe structure server-side,
with consistent character-count semantics, independent of browser hints. The Final
authenticated exact-file malware-scan gate must block all non-clean/pending/failed/
timed-out/unscanned states before processing or attachment release. DOCX support
requires appropriate structure/decompression checks; an accept attribute is not
validation. Retain the Final support receipt, transfer, permissions and retention
requirements. Do not enable this preview merely because client limits are present.
