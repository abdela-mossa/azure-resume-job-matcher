# Start locally

| Path | Dependencies | What it proves |
|---|---|---|
| Offline demo | Loopback Flask, memory, local PDF/XML extraction | Actual bounds, parsing/scoring and template presentation on synthetic examples |
| Deployed Web/Functions | SQL, Storage, Defender/Event Grid, Read, Entra, Boards | Real identity, Clean gate, durable processing and support |

The demo is excluded from production packages. It never substitutes a fake Clean event for scanning. Production code remains closed without its services.

1. Install Python 3.13; create `.venv` and install `samples/requirements.txt` as in the README.
2. Run `samples/run_demo.py`. Keep its loopback binding; do not expose the development server publicly.
3. Upload the supplied PDF and DOCX: JOB-SAMPLE-001 100%, JOB-SAMPLE-002 75%. Another session cannot retrieve these in-memory results.
4. Analytics shows 3 stored/2 active/1 inactive fixtures. Contact is unavailable and nothing is sent. These are not the original deployment's totals.
5. Stop with Ctrl+C. Results disappear. All example people/employers and example.org links are synthetic.

`python tools/generate_samples.py` regenerates the original fixtures. The workbook has the SSMS reader's exact headers; use December 1–4, 2026 for its example import window. Change source/dates deliberately, never alter real dates just to activate jobs.

For regressions install `requirements-dev.txt` and run `python tools/test.py`. The database guide adds optional Windows LocalDB/ODBC verification. LocalDB authentication is not Azure managed identity; local extraction is not an Azure Read request. Azurite cannot establish real Defender or Entra behavior.
