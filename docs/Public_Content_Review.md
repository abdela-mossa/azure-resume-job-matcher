# Public content review

The public website uses brief, task-focused copy. Infrastructure and operating
procedures belong in repository documentation, not public templates or assets.

Reviewed all public templates, shared page elements, browser scripts and route
responses. Simplified Privacy, upload guidance, How it works, FAQ and Contact Us.
About, processing status, match explanations and aggregate job statistics retain
information that helps visitors understand and use the service.

Removed named cloud regions and services, recovery topology, database staff roles,
cleanup schedules and retry/escalation procedures, temporary-storage mechanics,
support-system deletion mechanics and repeated security disclaimers. The upload
page links to Privacy instead of repeating an operational processing notice.

Retained essential disclosures: information use, authorised access, cookies,
24-hour expiry, support retention, backup limitations, possible Canada/United States
processing, provider request metadata and a privacy contact route. File limits,
service availability, result limitations and project attribution remain visible.
The How it works availability notice now follows actual service availability.

This is a copy revision; it does not change processing, access or retention policy.
Detailed operational requirements remain in the existing architecture, policy and
runbook documents. The historical design preview is not served by the Flask app.
Repository documentation is not a confidentiality boundary if the repository is
public; this review concerns the website's rendered public content.

Validation: public-route regression checks reject internal operational phrases,
preserve essential privacy disclosures and confirm internal document, infrastructure
and historical-preview paths are not served by the application.
