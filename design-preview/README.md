# Emerald RSJM historical design preview

Emerald RSJM — Resume Scanner and Job Matcher. This static prototype has no job
records, match scores, resume profiles, or measured analytics. Resume processing
and Microsoft sign-in are not connected yet.

## Final design precedence

Updated 20 October 2026: the [Final architecture](../docs/Architecture_Final.md)
and [current UI notes](../docs/UI_Design.md) supersede conflicting layouts here.
The public website has no staff sign-in or administrator dashboard. Simulated
sign-in, jobs, operations and settings screens are historical references, not
requirements to implement. Staff use Azure tools, SSMS and private Azure Boards.
Database Admins administer both SQL servers and have broad database access,
including temporary profiles/results; the older no-profile-access statement is
superseded. Helpdesk cannot access SQL, resumes or quarantine.

Final Contact Us is a submitted form recorded in SQL and transferred by Functions
to Boards, with clean-scan-gated attachments and delegated Gmail staff replies.
The preview's contact fields/local validation do not implement that workflow.
Public layouts remain useful references. A persistent historical notice is now
visible above the preview content; the preview JavaScript is unchanged.
No preview interaction demonstrates extraction, scoring, support integration or
Azure recovery. The following inventory describes existing historical files.

## View locally

Open design-preview/index.html in a modern browser, or run from the project folder:

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory design-preview
```

Visit http://127.0.0.1:5500. Ctrl+C stops the static server. No packages required.

## Navigation and data

- Public: Upload → Processing → Matches and Analytics. No job-seeker account.
  File selection checks filename and size metadata only; contents are never read
  or sent. Continue manually from the processing layout to the empty results page.
- Header: How it works, About Us, Contact Us, Admin sign-in. Footer: Privacy and FAQ.
  No preview control row or role/state selectors.
- One simulated Microsoft sign-in opens the admin layout for job management,
  aggregate operational analytics, and application settings. No credentials collected.
- Jobs: empty table, search/status controls, and add/edit form structure retained.
  Form submission does not create or save records. Status/delete confirmation
  structure remains as historical reference; no fake records are seeded.
- Analytics: counters show unavailable (—), not measured zero. Daily processing
  and match-category chart areas remain visible as empty surfaces. Date filters
  validate their range but cannot produce metrics without a data connection.
- Settings: threshold defaults to the agreed 60%; daily limit is unconfigured.
  Local form validation does not save backend settings. Values reset on refresh.
- Accounts and roles: Microsoft Entra ID. Resources and bills: Azure.
  Historical restriction superseded: Database Admins have broad SQL access to
  temporary profiles/results for administration; see the Final reference.

The previous fictional datasets were removed from source. The prototype never
used browser persistent storage, so there was no stored sample data to clear.
No unrelated browser storage is touched.

## Retained layouts

- index.html: Emerald RSJM header/footer, normal navigation, confirmation dialog, and
  inert templates for job cards, circular overall indicators, three alignment bars,
  daily chart bars, and match-category chart rows. Templates contain no data and
  are not presented as real results.
- emerald.svg: faceted gemstone in emerald shades; header logo and compact favicon.
- styles.css: responsive white/emerald/pale-green design and visible focus styles.
- preview.js: navigation, empty states, forms, and metadata-only picker checks.

Scores will indicate requirements alignment, not hiring probability. Future
results show up to five qualifying jobs ordered by score. Overall weights:
60% skills, 25% experience, 15% education. Labels: above 90% Excellent;
80–90% Strong; 70–below 80% Good; 60–below 70% Moderate.

Direct review layouts (outside normal navigation) remain available:
#home?state=missing, #home?state=empty, #home?state=type, #home?state=large,
#home?state=format, #home?state=quota, #processing?state=failed,
#results?state=expired, #signin?state=failed, #signin?state=denied.
Results include distinct awaiting-connection, no qualifying matches, no active postings, and expired layouts. All analytics remain unavailable until real data exists.

Privacy describes the future source-file deletion after extraction/profile
storage, 24-hour session/profile/result expiry, and backup-retention limitations.
The Flask app, its validation fixtures, and Word documents are separate.

## Final UI review routes

Processing stages: #processing?state=reading, #processing?state=identifying,
#processing?state=matching. Failure: #processing?state=failed.
Results: #results (awaiting connection), #results?state=none (no qualifying
matches), #results?state=nojobs (no active postings), #results?state=expired.
Public analytics surfaces stay within results, without invented measurements.
Admin form layouts: #jobs?state=add and #jobs?state=edit. Confirmation layouts:
#jobs?state=delete and #jobs?state=deactivate. These URLs add no controls to navigation.

Overall display: one decimal place, full match label derived from that rounded
value. Qualification/ranking use the unrounded score, initially at least 60%.
No sample scores are populated. See ../docs/UI_Design.md for the full inventory.

## Information pages

#about identifies Emerald RSJM and its individual student author honestly. #contact validates
required fields and email locally; no contents are transmitted or stored, and no
success-delivery claim is made. #faq explains the public flow and planned privacy.
Future contact delivery needs a real destination and retention policy; see the UI
design document. Header navigation wraps to a two-column grid on narrow screens.
