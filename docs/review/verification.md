# Publication verification — December 11, 2026

This is local publication/reproduction work. No Azure resource, production SQL, live intake, worker, route, permission or data lifecycle was changed.

## Completed local checks

| Check | Command/result |
|---|---|
| Accepted source identities | SHA-256 checked for December 5 Web and December 7 Functions before extraction |
| Synthetic regressions | `python tools/test.py` — 77 tests PASS on Windows Python 3.13.16 |
| PDF/DOCX | Both synthetic formats validate and return JOB-SAMPLE-001 100%, JOB-SAMPLE-002 75% |
| Viewer | Configurable tenant/group/origin; signed synthetic token accepted; wrong group/tenant/audience/scope/expiry rejected |
| Isolated Web ZIP | Extracted outside source tree, imports app and shared boundary helper; invalid boundaries rejected; unconfigured readiness/viewer remain closed |
| Disposable SQL | `python tools/test_sql.py --instance ...` — versions 001–017 install; synthetic jobs persist; actual worker reads/scores them; disposable database removed |
| Reusable import | Actual SSMS transaction body runs locally with nonce-bound generated workbook data and preservation checks; replay is tested |
| Bicep | All four templates compile with Bicep CLI 0.49.2; compilation is not Azure resource validation |
| Privacy | Current public files: no checked patterns; 2,164 history blobs scanned; owner-approved history retained |
| Dependencies | Documented development requirements install into a fresh Python environment, including newly resolved transitive versions |

Fresh-install SQL corrections address invalid EXEC/QUOTENAME syntax, new-column references in the same compiled batch and the original JSON constraint blocking column rename. No final constraint or protected-field denial was removed.

## Clean-checkout proof

Historical clean-checkout evidence from source commit `c0a8a2c`: a fresh checkout without private outputs passed synthetic PDF/DOCX, session and Analytics fixture checks. With `requirements-dev.txt`, all **77 tests passed**, `pip check` found no broken requirements, all **eight Functions** indexed through import, and relative documentation links passed. The former standalone demonstration has since been removed; its synthetic fixture logic is retained only under `tests/support/` for automated verification.

The clean checkout built both source packages. Their hashes matched the main working tree:

| Package | Files | SHA-256 |
|---|---:|---|
| Web source | 69 | `370b90cf01d2e6deb1b01507adc13895a9417f6ecb741ce88b16392643c03ca7` |
| Functions source | 50 | `8e59d37cc95142473b40793908ca3c8f818a3f542d467552a911f779e585ec24` |

The complete disposable SQL test also verified a missing-row insert, zero-change repeated refresh and atomic rejection of an unscorable activation. A workbook-reader file-handle issue found during Windows cleanup was fixed; the final test exited successfully and removed its own test database. No workbook content was used from the private employer catalogue.

The Azure-only documentation update removed the standalone demonstration and moved its fixture logic into tests/support without a server entrypoint. Reverification passed: 77 automated tests, 34 relative links, and 207 current text files with no checked privacy patterns. Both runtime package identities above remain unchanged. See the Portal handoff for publication gates.

## Not newly executed

- No new-subscription Azure deployment, managed-identity/provider call or live business request.
- No Docker/Linux build of the generalized public candidate: Docker is not available in this session. The documented Linux path and target ODBC/native import proof must pass before any new Azure deployment.
- Browser screenshot automation was unavailable. HTTP/template/session tests passed, but no new visual desktop/mobile acceptance is claimed. The owner can provide reviewed public-safe screenshots from existing Azure evidence.
- Existing completion evidence is reused; private historical lifecycle records are preserved, not reopened or represented as passing retention observations.

Current publication ZIPs are source-only with separate SHA-256 manifests. They are not approved replacements for the working live deployment.
