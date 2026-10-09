# azure-resume-job-matcher
Cloud-Based Resume Scanner and Job Matcher — Azure WIP
No license is granted. Reuse, modification or distribution requires prior written permission from the relevant copyright holder(s).

## Current local milestone — Emerald UI integration

The Flask application now uses the approved Emerald gemstone branding, shared
header/navigation/footer, and responsive white-and-emerald layouts. It includes
Home/upload, How it works, About Us, Contact Us, FAQ, Privacy, and Admin sign-in.

Uploads receive server-side validation only. Extraction, matching, scores, results,
analytics, administrator authentication, SQL, and Azure integration are not implemented.
Admin sign-in is disabled with no dashboard access. Contact fields and sending are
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
- `requirements.txt`: Flask dependency.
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

Hosting configuration is prepared; deployment and account billing verification
are pending. This does not change the proposed Canada Central Azure architecture.
Use synthetic documents only, with no real names, contact details or personal
resume content. The application still validates and discards uploads only.

`render.yaml` explicitly requests one Free Python web service in Ohio, USA,
Python 3.13.16, no database or persistent disk, and manual deployments.
Gunicorn is pinned for Linux hosts; it is not installed or run on Windows.
The build command is `pip install -r requirements.txt`; the start command is
`gunicorn --config gunicorn.conf.py app:app`. The configuration reads Render's
PORT variable, limits simultaneous work to two threads in one worker, and
disables Gunicorn access logging. Provider metadata logs are separate.

Before deployment, verify Free ($0), the workspace billing/usage settings and
the reviewed source revision. Stop if payment, an upgrade or a paid resource is
required. Do not attach a payment method for this no-charge demo. Free services
sleep after 15 idle minutes and may take about a minute to wake; usage limits can
suspend service/builds. Temporary files do not persist across service restarts.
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
