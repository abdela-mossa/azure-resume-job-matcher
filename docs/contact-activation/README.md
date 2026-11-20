# Contact activation publication

This publication records the reviewed, locally tested activation release. The sibling handoff and local-result documents are retained preparation records; their historical “not pushed” statements are superseded by this publication. **Azure execution is still unauthorized and the new Web candidate's Render acceptance is pending owner readback.** The frozen runtime ZIPs and their hashes have not changed.

## Source layout and exact artifact parity

- The existing repository root is the Render/Web application. All **63** runtime files match the frozen Web manifest byte for byte.
- `releases/contact-activation/functions/` is the **33-file exact tested Functions release source**, including its root `function_app.py`, `host.json`, requirements and policy file. Package/deploy from that release root, never the stale repository-root Functions entry point. It is a frozen snapshot of the same existing Function App, not a second app/service or alternate implementation.
- The two accepted apps already carried different revisions of 15 shared `emerald` files. Keeping the Functions release under its own manifest root preserves both frozen candidates; substituting its shared modules into the Web root would create an untested Web candidate.
- Four intended runtime changes per app are listed in `releases/contact-activation/frozen-manifest.json`. Relevant exact diffs and original passed local evidence are alongside it. Tests, helpers and this documentation are excluded from the runtime manifests.
- `.gitattributes` pins only the manifest-controlled paths to exact bytes. Existing Web files whose only change is CRLF preservation have no behavior change; this makes Git objects, Linux checkout and the frozen ZIP identical instead of silently normalizing the accepted package bytes.

Verify committed objects (not merely the working copy):

```powershell
python -B scripts/verify_contact_activation_runtime.py HEAD
```

Expected PASS: **Web 63**, **Functions 33**, all per-file SHA-256 hashes equal the frozen manifest. Before commit use `--staged`. No Azure/service call is made.

| Candidate | SHA-256 |
|---|---|
| `Emerald-RSJM-Web-Contact-Activation-2026-11-19-0fba04e9.zip` | `c3831f899e1e637b8ee228621bf784461f4c483354bde14384eb17861512dc06` |
| `Emerald-RSJM-Functions-Contact-Activation-2026-11-19-384d6ddd.zip` | `35b187b057b62da64ab4095022fcba034e3221b5de6d7129e11c1a519c6e2468` |

Local frozen packages remain in `.artifacts/module5-contact-activation-release/` of the owner workspace; no binaries, private SQL data, tokens, local settings or secret values were committed. The frozen manifest's original publication-status fields are historical preparation metadata, not current GitHub status.

## Scoped tests

Publication rerun: **100 Functions tests and 46 Web tests passed**, zero skips/errors/failures. Only helper locations changed when making the tests portable; assertions and application behavior were preserved. The migrated missing controlled-Boards fixture was added before the successful rerun. Earlier one scheduled isolated-host test and desktop/768px/375px browser evidence are reused; no cloud execution was repeated.

Prerequisites: the already-approved Windows LocalDB instance `EmeraldRSJM_M3_20261115`, the existing disposable Contact fixture databases/schema, and existing project Python dependencies. Fixed-local test factories refuse remote/Azure targets. These test suites reset synthetic rows in their explicitly named disposable databases; never point them to an owner/production database. They do not install tools, provision databases or make cloud calls. If fixtures are absent, stop and prepare the approved disposable setup; do not substitute a live connection.

Run each in a separate Python process from this repository:

```powershell
python -B scripts/contact_activation_local/run_functions.py
python -B scripts/contact_activation_local/run_web.py
```

The Functions runner imports the frozen Functions release root; the Web runner imports the repository root. Results identify which source was exercised. `scripts/contact_activation_local/*/local_route.py` holds fixed no-password LocalDB routes only; `fake_boards.py` is a controlled HTTP double and is not shipped. Local outputs are ignored.

## Owner Render check for this commit

Deploy the exact commit containing this README on the existing Render service; record its full SHA from the Render deployment record. Do not redeploy Azure.

1. Check the approved green logo and Home link at desktop, 768px and 375px; no crop/stretch/overflow or navigation regression.
2. With Contact closed/default `demo`, verify **“Contact requests are temporarily unavailable”**, **Send request disabled**, optional attachment visible/disabled, privacy and required-field guidance preserved. No demo banner or “Check request (demo)” wording should remain.
3. Confirm Message/hint spacing and unchanged public/resume navigation and existing synthetic upload feedback. Render does not prove Azure SQL/Boards delivery, and no successful receipt should be fabricated on a closed or unavailable backend.

Return the exact Render commit and PASS/fail observations. No Azure activation begins until that owner readback and specific activation approval. The accepted earlier Render result applies to the older commit only.

## Azure boundary unchanged

Follow the staged activation handoff only after approval of the frozen release. Contact stays closed for now; `resume_worker` and the six other work Functions remain disabled in Azure, measurements enabled. No state was checked or changed by this Git publication. Successful later activation leaves text-only Contact live and the dispatcher scheduled; attachments/email replies/extended-operation checks stay deferred. Historical requests remain excluded by the fixed UTC boundary, not deleted or replayed.
