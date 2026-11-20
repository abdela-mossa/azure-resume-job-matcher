> Pre-publication preparation record. Publication and Render status are superseded by this directory’s README; runtime hashes are unchanged.

# Text-only Contact activation — local result and frozen release

19 November 2026 ET. **Local implementation, focused checks and release integrity PASS. Azure activation has not been performed or authorized by preparation approval.**

## Implemented scope

Existing project and accepted deployed runtime snapshots were used; unrelated working-tree changes were preserved. Changes are isolated under `.artifacts/module5-contact-activation-local/`, not mixed into the dirty root or pushed to GitHub.

Functions runtime changes (four files):

- `azure_functions/function_app.py`: strict `support-active-text-only` mode and fixed UTC boundary validation.
- `emerald/final_support.py`: whole-second UTC boundary parser; existing serving-read retry budget retained.
- `emerald/repository.py`: parameter-bound request **and** intent cutover checks at claim, handoff and atomic create latch.
- `emerald/service.py`: propagate eligibility through transfer, lease callback and latch; keep attachment/deletion/resume work out of this mode.

Web runtime changes (four files):

- `app.py`: concise unavailable refusal and correct unavailable state after intake failure.
- `templates/contact.html`: “Send request,” no demo copy, saved-only receipt, visible disabled optional attachment, caption spacing and accessible unavailable notice.
- `static/contact.js`: submit only when available; duplicate-click guard; no disabled file serialization or pageshow re-enable of closed intake.
- `static/style.css`: only Contact hint spacing and disabled-button presentation.

No logo bytes/header, resume flow, matching, schema, SQL permissions, Boards security or unrelated Function bodies were changed. Other Web route/Function ASTs were compared against accepted runtime ZIPs. Header/logo remain exact accepted assets; logo SHA-256 `063fb9f874b23cefcc25a381617f64c65f1d3349aa776b7c86e0e16832c0357c`.

Exact runtime diffs: `.artifacts/module5-contact-activation-release/functions-changes.diff` and `web-changes.diff`. New focused test: `tests/test_support_activation_gate.py`; Web checks use isolated copies of existing test suites. Tests are excluded from runtime ZIPs.

## Checks and observed results

| Command / check | Result |
|---|---|
| `.venv/Scripts/python.exe -B .artifacts/module5-contact-activation-local/run_checks.py` | **100 passed**, zero failures/errors/skips; real disposable SQL, controlled Boards transport; boundary, historical custody, lease/latch, diagnostics and existing final-only regressions |
| `.venv/Scripts/python.exe -B .artifacts/module5-contact-activation-local/run_web_checks.py` | **46 passed**, zero failures/errors/skips; synthetic Contact intake, unavailable/receipt/attachment UI, public pages/upload compatibility |
| `.venv/Scripts/python.exe -B .artifacts/module5-contact-activation-local/integration.py` | **PASS**: real isolated Functions host, isolated Azurite and disposable SQL; one real scheduled dispatcher case, **zero manual invocations**, one saved acknowledgement, old custody unchanged |
| Existing Node + headless Edge `browser_checks.cjs` | **PASS** at 1440px, 768px and 375px: proportional logo/no overflow; keyboard/disabled attachment; live, closed and unavailable UI; saved receipt/one POST; Home/resume preservation |
| `freeze_release.py`, `verify-packages.py`, `qa_packet.py` | **PASS**: exact 33/63 path allowlists, ZIP CRC, all file hashes, four intended runtime changes each, tested host source equality, source checkers and Python/Bash syntax |

The final minor unavailable-notice/ARIA adjustment was followed by the 46 Web checks; no full browser rerun was claimed for that notice-only adjustment. Earlier browser live/closed/layout results remain recorded.

Disposable SQL: `EmeraldRSJM_M5_Activation_Disposable_20261119` (and existing disposable M52 for unchanged receipt regressions). No production SQL or Azure calls. Local host case request `addddfed-6ac8-4f69-9661-521d7350d9d0`, Outbox `cb04e064-7ba0-462e-a3a3-13be12be837d`, invocation `21c3f627-9c37-4749-8ba3-417ef38e451f`, timer `2026-11-20T01:14:00Z` (19 November 20:14 EST). Terminal Succeeded; one controlled Boards issue 101; Attempts=1, latch and completion set, lease clear, uploads=0. This **does not** prove Azure identity access or live Boards delivery for the new candidate.

Owned local host, Azurite, Web fixture and headless Edge processes were stopped after validation; disposable evidence/databases retained. No further business invocation is needed locally.

## Frozen candidates and fallback

Directory: `D:\GBP\WIP\Resume Scanner\azure-resume-job-matcher-github\azure-resume-job-matcher\.artifacts\module5-contact-activation-release`.

| App | ZIP | SHA-256 |
|---|---|---|
| Functions, 33 entries | `Emerald-RSJM-Functions-Contact-Activation-2026-11-19-384d6ddd.zip` | `35b187b057b62da64ab4095022fcba034e3221b5de6d7129e11c1a519c6e2468` |
| Web, 63 entries | `Emerald-RSJM-Web-Contact-Activation-2026-11-19-0fba04e9.zip` | `c3831f899e1e637b8ee228621bf784461f4c483354bde14384eb17861512dc06` |

`contact-activation-manifest.json` records full file lists, sizes, per-file hashes, source fingerprints and fallback provenance. Functions and Web fallback ZIPs are unchanged copies of the accepted deployed `e9f74a4f…` and `8165b74e…` packages, not rebuilt from live files. Full hashes/deployment IDs and restore commands are in the handoff.

Source-fingerprint suffixes are not Git commit IDs. GitHub remains unchanged; new Web UI **has not been verified on Render**. Owner-verified earlier Render acceptance applies only to `1c1448045f99345fbcd3c9bf8395ff3cbef32928`, not this new candidate. Resolve that promotion gate explicitly before cloud execution; do not call it passed.

## Next step and limitations

Review `Module_5_Text_Only_Contact_Activation_Handoff_2026-11-19.md` and the exact release manifest. One specific Azure activation approval is still required. The handoff supplies deployment/configuration/source-proof/observation/restoration commands, groups Portal work one task/window at a time, and has no manual Function invocation or queue operations. On successful activation it leaves text-only Contact live and minute dispatch active; failure closes intake and disables dispatch while preserving all records and the immutable boundary.

A missing/invalid boundary fails closed. Historical pending/uncertain text and PNG work is preserved/excluded rather than replayed. Do not roll the boundary forward once new requests are accepted. Existing lifecycle quota of 100 Contact requests remains unchanged. This is not universal exactly-once delivery or continuous-service certification; existing marker/latch reconciliation remains necessary for uncertain outcomes.

Attachments/scan delivery, email replies, staff synchronization and extended-operation testing remain deferred. Module 4 accepted exceptions and disabled `resume_worker` are unchanged. The observed Azure Monitor package warning and historical intermittent readiness failures remain recorded; no causal resolution is claimed by these local tests. No Azure deployment/settings/permissions, Git commit/push, secret rotation or cloud business request was performed.
