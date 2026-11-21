# M6.4 — Web journey and final-logo local gate

20 November 2026. **Local automated and browser gates PASS; GitHub publication follows this reviewed record. Owner Render acceptance is required before M6.4 closes. M6.5 has not started.**

## Change

Continue the existing accepted Contact-activation Web commit `0260923bc94b0c81f60d580c20d9cc6ee546b498`. A confirmed completed GET `/processing` redirects to the existing session-owned `/results` route. Pending-page polling navigates there automatically when confirmed complete; a pending results page refreshes its own saved-results route. Polling remains GET-only, same-origin, no-store, bounded/backed off, and stops after navigation. There is no second upload POST, inferred success, new route, queue/worker change, or change to saved-result ownership enforcement. No-match/no-active-jobs remain distinct; errors, expiry and unavailable data remain honest. No-JavaScript completed GET also redirects.

The exact supplied `logo_final.png` is copied as `static/logo-final.png`: SHA-256 `9ef0de0f616e3ec56511ad8ac30465124bdea3b827e2fa4fdddcb2806c1c7c51`, 79,919 bytes, 2936×204. Only existing proportional sizing is used; original pixels, colors and artwork are unchanged. The Home link and alternative text remain. No CSS, navigation, hero or Contact behavior changed.

Integrates M6.3's exact tested Analytics implementation/template and SQL reference: actual stored, active-matching and inactive counts; category/country breakdowns remain active-only, unavailable reports never fabricate zero. It neither imports jobs nor changes active IDs. Production counts are not claimed here.

## Local evidence

- **43 automated checks PASS, zero failures/errors/skips**: seven new automatic-results/privacy route tests plus existing public-page, Contact, Analytics, distinct outcome and upload checks. Existing logo expectations updated only for the new exact asset. Analytics fixtures supply the three totals from M6.3's contract.
- Existing JavaScript behavior harness PASS: pending/terminal guards, outage/retry, expiry, malformed/network failures, automatic GET-only completion transition, timer stop. `tests/processing_status_behavior.cjs` is a controlled DOM test, not the browser-layout evidence.
- **Real installed Edge headless/CDP browser PASS at 1440px, 768px, 375px**, with screenshots inspected: exact image ratio/no crop/filter, Home link, overflow-free affected layouts, keyboard Enter/Escape menu, automatic owned saved matches, scores 100/70, explanations, CAD hourly salary/unknown salary, safe links, SQL-derived Analytics, and live text-only Contact with disabled attachment/blank-required refusal. No extra upload POST/SQL upload was created during polling; polling stopped on results.
- Actual private local Azurite Blob properties and dedicated Windows LocalDB `EmeraldRSJM_M64_Web_Disposable_20261120` supply synthetic upload/session/result fixtures. The ignored harness explicitly simulates completion with deterministic synthetic text and existing repository completion. **No real scan, parsing/OCR provider, worker host, Function invocation, Boards delivery or Azure identity validation is claimed.** Their integration belongs to M6.5/later accepted cloud gates.
- Browser outage/recovery, already-completed GET, second-session/query-forgery denial, expiry/failure/time-out and distinct no-match/no-jobs PASS. Contact regression tests confirm saved-only receipt, refusal/error privacy and no false email/delivery claim. Browser made zero Contact submissions.
- Routine local harness issues were corrected before PASS: explicit UTF-8/newline handling, test-helper import path, correct ignored fixture route/DOM selectors, and keyboard navigation readiness. No speculative service/configuration correction was made.

Commands from the publication checkout (using the existing project virtual environment):

```text
python -B -m unittest tests.test_web_auto_results tests.test_pages tests.test_contact_web_gate tests.test_job_analytics tests.test_results_web_gate.ResultsWebMessageTests tests.test_upload
node tests/processing_status_behavior.cjs
```

The real-browser harness and disposable resources stay ignored/local; summaries and runtime file hashes are recorded alongside this report. The original dirty root tracked diff is byte-preserved. Contact runtime, its fixed UTC eligibility boundary, Functions snapshot/settings and unrelated work are untouched. No Azure changes, deployment, production SQL import or new ZIP.

## Owner Render acceptance for the exact published commit

1. Deploy/select the supplied M6.4 GitHub commit on the existing Render service. Confirm startup and public navigation.
2. At desktop, 768px and 375px, confirm final logo proportions/Home link, menu, no horizontal overflow, and the three clearly labelled Analytics totals (or honest unavailable state if Render lacks SQL access).
3. Confirm live-capable Contact says Send request, attachments stay disabled, required fields validate and unavailable intake stays disabled. Do not send a real request or use Render to claim Azure Boards acceptance.
4. Where the existing Render environment actually has a synthetic completed owned request, confirm saved results open automatically with no View results click; otherwise record that environment limit. The integrated synthetic journey and privacy were verified locally, and Azure resume activation remains a later gate.

**Stop before M6.5 until owner acceptance of the exact commit. Portal Setup III has no action now.** Attachments, email replies, staff synchronization and extended-operation testing remain deferred. Previously accepted M1–M5 evidence/limitations are reused.
