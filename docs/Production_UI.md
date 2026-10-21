# Production public UI and release connections

Updated 20 October 2026. The approved Emerald branding, shared graduate banner,
caption, menu and responsive system remain the visual baseline. Production templates
now cover upload, processing, results, aggregate analytics, Contact Us, About, FAQ,
How It Works and Privacy. The previous uncommitted development launcher, fixtures
and preview pages were retired. No extra preview workflow is needed.

## Current implementation

See [backend implementation and release gates](Backend_Implementation.md) for the current behavior, approved matching conventions and configuration. This note supersedes the earlier validation-only status.

Without configured real services, upload/contact return normal unavailable states and never confirm success. With configured gates, uploads create real quarantined records, processing polls session-owned SQL state, results render committed matches, and Contact confirms only a durable SQL receipt. Analytics remains unavailable pending public metric scope/window decisions. No sample records or preview workflow exists in runtime.

Reusable partials under templates/presentation receive server-owned data; browser query parameters cannot assert completion or supply matches. Output escaping, safe HTTP(S) job links, five-card cap and distinct unavailable/empty/error/expired presentations remain. The approved branding, banner/caption, navigation and responsive design are preserved.

Privacy wording describes the intended secure processing lifecycle. Before public release verify exact-file scanning, source deletion, raw-text disposal, 24-hour ownership/expiry, hourly cleanup, support closure/30-day deletion including Boards and delegated Gmail, broad Database Admin access, Helpdesk denials, telemetry exclusions, provider backups and restored expiry. The deployed service must prove these controls; preparation and tests are not production evidence.

Fifty local automated tests pass. Browser rendering, Linux hosting, SQL execution, Azure scanning/extraction, Boards delivery, live retention and regional recovery remain unverified. No provisioning, deployment, commit or push was performed.

## Offline correction status — 21 October 2026

The approved appearance is preserved. Current backend corrections, source comparison,
licensing/first-closure amendments and deployment preparation are recorded in
[Offline_Corrections.md](Offline_Corrections.md). Eighty-one tests pass locally; SQL/Azure
execution, authentication, effective deletion and recovery remain unverified.
Provisioning, deployment, commit and push are paused for this milestone.
