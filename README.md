# azure-resume-job-matcher
Cloud-Based Resume Scanner and Job Matcher — Azure WIP
No license is granted. Reuse, modification or distribution requires prior written permission from the relevant copyright holder(s).

## Final design and implementation status

The supplied Final proposal and corrected Final Azure architecture are authoritative.
See [Final architecture reference](docs/Architecture_Final.md) for selected services,
permissions, recovery and cost limits, and [implementation plan](docs/Implementation_Plan.md)
for remaining work and evidence requirements. The [v06 record](docs/Architecture_v06.md)
is superseded. Documents describe requirements; they do not authorise deployment.

The target is Canada Central primary and Canada East warm standby, each with a
Linux B1 plan shared by App Service and Functions, plus two SQL S0 databases in a
failover group. Malware scanning gates processing and attachment release. Recovery
requires operator approval and validation before the standby can serve visitors.
Scaling is manual. The total lifecycle budget is **$200**, with **30 deployed days
maximum**; the Final proposal selects 21 paid days, subject to billing validation.
Azure provisioning remains paused.

The public website has **no staff sign-in or administrator dashboard** in the Final
design. Staff use Azure tools, SSMS and private Azure Boards. Database Admins have
broad administrative access on both SQL servers, including temporary profiles and
results. Contact Us is planned as a submitted form recorded in SQL and transferred
to Boards; delegated Gmail access is used for staff replies, not visitor submission.

The public UI cleanup removes the obsolete Admin sign-in navigation, route and
template. Contact remains disabled, with fields/copy aligned to the Final planned
workflow. Privacy distinguishes current validation/discard from planned retention
and broad Database Admin access. Historical preview screens are visibly labelled
and remain outside Flask navigation. No extraction, matching or analytics is added.

## Current local milestone — Emerald UI integration

The Flask application now uses the approved Emerald gemstone branding, shared
header/navigation/footer, and responsive white-and-emerald layouts. It includes
Home/upload, How it works, About Us, Contact Us, FAQ and Privacy.

Uploads receive server-side validation only. Extraction, matching, scores, results,
analytics, staff identity integration, SQL, and Azure integration are not implemented.
There is no staff sign-in route or dashboard. Contact fields and sending are
disabled: no message contents are transmitted or saved.

### Run locally on Windows

1. Open this project folder in VS Code and choose **Terminal → New Terminal**.
2. Use PowerShell and run the command below. The existing `.venv` already contains
   Flask; activation and another package installation are unnecessary.

```powershell
# Start the local development server:
.\.venv\Scripts\python.exe app.py
```

3. Open **http://127.0.0.1:5000/** in your browser. Use the header and footer
   links to visit the other pages.
4. Press **Ctrl+C** in that terminal when you want to stop the server. Activation is optional because these commands use the environment's
Python directly. This development server binds only to your computer and runs
without debug mode; it is not a production deployment.

### Files

- `app.py`: upload route, size limits, and basic format validation.
- `templates/base.html`, `_header.html`, `_footer.html`: shared layout and navigation.
- `templates/index.html` and information-page templates: upload and public pages.
- `static/style.css`, `static/emerald.svg`: approved responsive styles and gemstone.
- `design-preview/`: separate static reference, not served by Flask.
- `requirements.txt`: pinned Flask and Linux-only Gunicorn dependencies.
- `tests/test_upload.py`: automated upload acceptance and rejection checks.
- `tests/test_pages.py`: routes/assets, unavailable-feature boundaries, and stream cleanup.

### Validation and privacy

Choose a PDF or DOCX up to 5 MB (5,242,880 bytes). The server rejects missing,
empty, unsupported, oversized, and malformed files. PDF checks verify a header
and end marker. DOCX checks verify the ZIP package, required XML parts and content
type, and bounded decompression. These are basic checks, not full document parsing,
malware scanning, or proof that a file contains a resume. Page and text-character
limits are deferred until extraction is implemented.

The application does not save uploads or log their contents. Validation uses
bounded memory; larger multipart uploads may be spooled by Werkzeug to an
operating-system temporary file, which is closed and removed at request cleanup.
Successful validation states: “File validation passed. Resume extraction and job
matching are not implemented yet. Your uploaded file has been discarded.” There
is no redirect to processing or results. The 24-hour profile/result expiry described
on Privacy is planned; the application currently creates no profiles or results.

Run checks without uploading personal resumes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Approved UI design

See [Emerald UI design](docs/UI_Design.md) for the approved screens, access rules,
matching and privacy decisions, verified implementation status, and remaining work.

### Reference preview and fresh setup

The separate design reference can be viewed by opening `design-preview/index.html`.
It contains layout-only processing and admin screens that are not functional Flask
features. Do not use its simulated sign-in as evidence of authentication.

For a future fresh machine, create a virtual environment and install the recorded
dependencies before launching (not needed for this project's existing environment):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If port 5000 is busy, stop the older server in its terminal with Ctrl+C and run the
launch command again. If a page looks cached after a change, refresh with Ctrl+F5.

## Temporary Render demonstration preparation

Render-specific hosting configuration is prepared. Live deployment and account billing
state were not inspected in this task; no public URL has been verified here. Render
remains temporary and does not replace the Final two-region Azure architecture.
Use synthetic documents only, with no real names, contact details or personal
resume content. The application still validates and discards uploads only.

`render.yaml` explicitly requests one Free Python web service in Ohio, USA,
Python 3.13.16, no database or persistent disk, and manual deployments.
Gunicorn is pinned for Linux hosts; it is not installed or run on Windows.
The build command is `pip install -r requirements.txt`; the start command is
`gunicorn --config gunicorn.conf.py app:app`. The configuration reads Render's
PORT variable, uses one worker with two threads and a 30-second timeout, and
disables Gunicorn access logging. Provider metadata logs are separate.

Keep `render.yaml` Render-specific. Preserve the multipart upload-validation fix,
regression tests, pinned Linux Gunicorn and useful production-server preparation.
Before Azure deployment, review Gunicorn bind/port, workers, threads, timeout,
logging and startup settings against Azure hosting and memory constraints; the
Render configuration is not an approved Azure startup configuration. Long-running
extraction belongs in the planned queue worker, not a longer web request.

Before deployment, verify Free ($0), the workspace billing/usage settings and
the reviewed source revision. Stop if payment, an upgrade or a paid resource is
required. Do not attach a payment method for this no-charge demo. Recheck current Render free-service sleep, wake-up and usage limits before a
later deployment; these provider conditions are not verified by local tests. Temporary files do not persist across service restarts.
There is no application upload-rate limiter; this is a small synthetic-file demo,
not a service for real candidate data or sustained public traffic.

After deployment, verify every page, styles/logo, synthetic valid/rejected
uploads and the unavailable admin/contact behavior over the assigned HTTPS URL.
No public URL has been verified yet. To remove the demo, delete its web service
from Render Settings and remove any Blueprint management/link if applicable;
disable automatic Blueprint syncing first to prevent recreation. Confirm that
the service is gone and no related resources remain. No removal was performed.

References: [Render Free limits](https://render.com/docs/free) and
[Blueprint fields](https://render.com/docs/blueprint-spec).

## Verification recorded 20 October 2026

All **13 existing unittest methods passed**, with ResourceWarning treated as an
error, using the existing virtual environment. This checks routes/assets, disabled
features, stream cleanup, upload rejection/acceptance and multipart boundaries,
including simulated production-stream handling. It does not run a Linux Gunicorn
server, verify browser layout, inspect Render, or establish Azure readiness.
The UI cleanup changes public templates, removes the obsolete sign-in route/template
and updates page tests. Upload-validation code/tests, CSS, dependencies and hosting
configuration are unchanged. No browser was exposed for desktop/mobile rendering.
Render dashboard/CLI access was unavailable; live deployment remains unverified.
See [manual Render update steps](docs/Render_Update.md).
