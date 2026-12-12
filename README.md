# Emerald Resume Scanner & Job Matcher

**Emerald RSJM** is a completed academic cloud project built by Abdela Mossa. Visitors upload a PDF or DOCX résumé and receive up to five saved job matches with scores, explanations, salary information and application links. Analytics explores the catalogue. Contact requests are saved in SQL and delivered to private Azure Boards; authorized staff can view scanned attachments and manage the support workflow.

Matching is deterministic: **skills 60%, experience 25%, education 15%, with a 60% qualifying cutoff**. A posting with no education requirement gives full credit to education at its existing weight. Catalogue classifications are Analytics-only.

## Architecture

[![Final architecture: WCUS primary, WUS2 warm standby](docs/media/architecture.png)](docs/media/architecture.png)

**West Central US is primary; West US 2 is warm standby.** Front Door routing, SQL writability and processing ownership are separate controls. A planned regional switch coordinates them. SQL replication does not copy regional files, queues or provider custody.

[Design choices](docs/architecture.md) · [Local quickstart](docs/getting-started.md) · [Deploy to Azure](docs/azure-setup.md)

## Repository map

| Folder | Purpose |
|---|---|
| `web-app/` | Flask website, secure staff viewer, templates and assets |
| `azure-functions/` | Eight Functions, processing/matching and support |
| `infrastructure/` | Bicep resources and Linux build environment |
| `database/` | Ordered migrations, guarded SQL and reusable SSMS import |
| `samples/` | Synthetic PDF/DOCX, job workbook/JSON and offline demo |
| `config/` | Policy and closed-by-default example settings |
| `tests/` | Synthetic matching, importer, session and packaging checks |
| `tools/` | Packaging, source verification, privacy/link review and local SQL proof |
| `docs/` | Setup, role guides, operations and verification |

Each app keeps the modules from its respective accepted release and packages independently of sibling folders. Importer requirement modules are checked against the worker.

## 1. Prerequisites — local, no Azure subscription needed

Install **Python 3.13**, Git and a browser. The quickstart needs no SQL server, cloud credentials or real résumé. Windows PowerShell commands follow; on Linux/macOS substitute `.venv/bin/python`.

```powershell
git clone https://github.com/abdela-mossa/azure-resume-job-matcher.git
cd azure-resume-job-matcher
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r samples/requirements.txt
```

Success: Flask, pypdf and openpyxl install. Until owner review/merge, use the [review-branch clone](docs/review/publication-status.md). The repository name is retained to preserve existing links/integrations.

## 2. Run the demonstration

```powershell
.venv/Scripts/python.exe samples/run_demo.py
```

Open **http://127.0.0.1:5051**. Upload `samples/resume.docx` or `samples/resume.pdf`. Both display the synthetic Data Analyst at **100%** and Cloud Support Engineer at **75%**. Open details independently. The inactive security role is excluded; example.org application links are illustrations, not vacancies.

This labelled offline demo uses production validation/parsing/scoring and Results/Analytics templates. Local PDF/XML extraction substitutes for Document Intelligence. It does **not** mark files Clean, contact Azure, use real identity, save to SQL, send messages or create Boards items. Use synthetic files only; memory results disappear on shutdown. [Local versus cloud behavior](docs/getting-started.md).

## 3. Test and package

```powershell
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe tools/test.py
.venv/Scripts/python.exe tools/verify_links.py
.venv/Scripts/python.exe tools/package.py web-app
.venv/Scripts/python.exe tools/package.py azure-functions
```

Success: tests report `OK`, links pass and ZIPs/SHA-256 manifests appear in ignored `dist/`. These are **source ZIPs**, not prebuilt Linux deployment packages. Optional Windows LocalDB proof: [database guide](docs/guides/database-admin-guide.md). [Verified commands](docs/review/verification.md).

## 4. Deploy your own Azure environment

This requires your own subscription, tenant permissions and billable services. Use new names/groups, never the original live resources. Follow [numbered Azure setup](docs/azure-setup.md):

1. Prepare staff identities/names and template previews.
2. Create regional resources, separate host/application storage, replicated SQL and global edge.
3. Install schema and map regional app identities to SQL roles.
4. Configure service access, scanning, Boards, viewer sign-in and settings.
5. Build Linux packages; deploy Web before Functions with intake/workers closed.
6. Verify source/dependencies, authorize one owner, open traffic and verify normal synthetic workflows.

Each step explains manual configuration and expected results. Pushing this repository does not deploy Azure. Fresh-subscription setup and generalized publication settings still need live verification; the completed deployment is untouched.

## 5. Verify, operate and clean up

[Deployment verification](docs/deployment-verification.md) · [IT guide](docs/guides/it-admin-guide.md) · [Database guide](docs/guides/database-admin-guide.md) · [Helpdesk guide](docs/guides/helpdesk-admin-guide.md).

Follow [operations/teardown](docs/operations-and-teardown.md): save approved records/backups, resolve lifecycle/hold obligations, close intake and drain/fence workers before approved resource deletion. Stopping apps does not end every charge. Budgets notify rather than automatically shutting services down.

## Security and license

[Security](docs/security.md) · [Provenance](docs/review/source-provenance.md) · [Asset notices](THIRD_PARTY_NOTICES.md) · [MIT](LICENSE).

No private workbook, real résumé, cloud credential or deployment archive is needed locally. Existing history is retained by owner instruction; the current tree is sanitized separately. Do not upload personal data in issues.
