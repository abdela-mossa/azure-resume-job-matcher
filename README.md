# Emerald Resume Scanner & Job Matcher

**Emerald RSJM** is a completed academic Azure project built by Abdela Mossa. Visitors upload a PDF or DOCX résumé and receive up to five saved job matches with scores, explanations, salary information and application links. Analytics explores the catalogue. Contact requests are saved in SQL and delivered to private Azure Boards; authorized staff can view scanned attachments and manage the support workflow.

Matching is deterministic: **skills 60%, experience 25%, education 15%, with a 60% qualifying cutoff**. A posting with no education requirement gives full credit to education at its existing weight. Catalogue classifications are Analytics-only.

## Architecture

[![Final architecture: WCUS primary, WUS2 warm standby](docs/media/architecture.png)](docs/media/architecture.png)

**West Central US is primary; West US 2 is warm standby.** Front Door routing, SQL writability and processing ownership are separate controls. SQL replication does not copy regional files, queues or provider custody. [Design choices](docs/architecture.md).

### Deployment Screenshot

![Azure Portal showing the three Emerald RSJM resource groups](docs/media/azure-resource-groups.png)

The Azure Portal shows one shared resource group and two regional resource groups in West Central US and West US 2.

**Azure Front Door after the planned regional switch**

![Azure Front Door origin table showing West Central US enabled and West US 2 disabled](docs/media/azure-front-door-origins.png)

After the planned switch, West Central US was enabled and West US 2 was disabled. West US 2 retained priority 1 while disabled.


### Resources Deployed by Resource Group

#### Global — Shared Services
![Azure Portal inventory of the Emerald RSJM global resource group](docs/media/azure-global-resources.png)

Shared services include Azure Front Door, its web application firewall policy, the Action Group, and Azure Monitor alert rules.

#### West Central US — Primary Region
![Azure Portal inventory of the Emerald RSJM West Central US resource group](docs/media/azure-west-central-us-resources.png)

This resource group shows the services deployed for the primary region.

#### West US 2 — Warm Standby
![Azure Portal inventory of the Emerald RSJM West US 2 resource group](docs/media/azure-west-us-2-resources.png)

This resource group contains the warm-standby services and both SQL server resources. The Location column shows the region where each server is deployed.

### Identity and Access Management

![Microsoft Entra ID showing the four Emerald RSJM administrator groups](docs/media/entra-admin-groups.png)

I created four Microsoft Entra ID groups to organize staff access by role: Super Admins, IT Admins, Database Admins, and Helpdesk Admins.

### Azure Cost Management

**Quarterly budget and alerts**

![Emerald RSJM quarterly Azure budget and spending alert thresholds](docs/media/zure-cost-management-budget.png)

I configured a CA$280.75 quarterly budget with alerts for actual and forecast spending.

**Spending and forecast**

![Azure subscription overview showing current cost, forecast, and costs by resource](docs/media/azure-cost-management-spending.png)

On December 13, 2026, Azure showed CA$63.69 in current costs and a CA$147.52 forecast. The resource breakdown showed where the subscription spend was going.


### Azure Boards Support Workflow

![Azure Boards work item created from a test Contact Us submission in Emerald RSJM](docs/media/azure-boards-support-work-item.png)

A test submission from the Contact Us page became an Azure Boards work item that Helpdesk staff could track.

### Azure SQL Failover Group

![Azure SQL failover group showing the primary and secondary server roles after the planned regional switch](docs/media/azure-sql-failover-group.png)

After the planned regional switch, West Central US was the primary SQL server and West US 2 was the secondary.

## Website Screenshots

**Home**
![Emerald RSJM home page with the résumé upload area](docs/media/emerald-home-page.png)

**About Us**
![Emerald RSJM About Us page](docs/media/emerald-about-us.png)

**How It Works**
![Emerald RSJM How It Works page](docs/media/emerald-how-it-works.png)

**Contact Us**
![Emerald RSJM Contact Us page with a blank support form](docs/media/emerald-contact-us.png)

**Privacy**
![Emerald RSJM Privacy page](docs/media/emerald-privacy.png)

**FAQ**
![Emerald RSJM Frequently Asked Questions page](docs/media/emerald-faq.png)


### Résumé Matching Results

![Emerald RSJM showing ranked job matches and match scores for a synthetic résumé](docs/media/resume-matching-results.png)

Emerald RSJM ranks saved job postings by how closely they match the skills, experience, and education in a sample résumé.


### Analytics Dashboard

![Emerald RSJM dashboard showing job postings by country and category](docs/media/emerald-analytics.png)

The dashboard shows how the saved job postings are distributed by country and category.


## Deploy to Azure

Follow the **[Azure setup guide](docs/azure-setup.md)**. It is the single deployment path, written in dependency order with commands, manual steps and expected results. An Azure subscription, tenant permissions and billable resources are required.

1. Prepare your subscription, tools, resource names and administrator identities.
2. Create regional resources, separate host/application storage, replicated SQL and the global edge.
3. Install the database and map application identities to its roles.
4. Configure permissions, scanning, Boards, staff sign-in and application settings.
5. Build Linux packages and deploy Web before Functions, with intake and workers closed.
6. Verify the deployment, authorize one processing region and enable the agreed workflows.

Use your own resources; publishing this repository does not change the original live deployment. Fresh-subscription deployment of the generalized setup remains to be verified. There is no local website deployment or offline quickstart.

Until review and merge, use the [review branch](docs/review/publication-status.md). The repository name remains `azure-resume-job-matcher` to preserve existing links and integrations.

## Repository map

| Folder | Purpose |
|---|---|
| `web-app/` | Flask website, secure staff viewer, templates and assets |
| `azure-functions/` | Eight Functions, processing/matching and support |
| `infrastructure/` | Azure Bicep resources and Linux build environment |
| `database/` | Ordered migrations, guarded SQL and reusable SSMS import |
| `samples/` | Synthetic résumés, job workbook and JSON for verification |
| `config/` | Policy and closed-by-default example settings |
| `tests/` | Automated matching, importer, session and packaging checks |
| `tools/` | Packaging, source verification, privacy/link review and disposable SQL checks |
| `docs/` | Azure setup, role guides, operations and verification |

Each app packages independently. Importer requirement modules are checked against the worker. [Automated verification instructions](docs/testing.md) retain synthetic samples and regression tests without starting a local website.

## Administrator guides

Begin with the [Azure setup guide](docs/azure-setup.md), then use the guide for your role:

- [IT administrator](docs/guides/it-admin-guide.md): deployment and regional operations.
- [Database administrator](docs/guides/database-admin-guide.md): schema, imports and protected evidence.
- [Helpdesk administrator](docs/guides/helpdesk-admin-guide.md): Boards, replies and secure attachment access.
- [Super administrator](docs/guides/super-admin-guide.md): governance and approvals.

Use [deployment verification](docs/deployment-verification.md) for Azure acceptance and [operations/teardown](docs/operations-and-teardown.md) for maintenance and eventual cleanup. Save records/backups and resolve lifecycle obligations before approved resource deletion. Stopping apps does not end every charge.

## Security and license

[Security](docs/security.md) · [Source provenance](docs/review/source-provenance.md) · [Verification record](docs/review/verification.md) · [Asset notices](THIRD_PARTY_NOTICES.md) · [MIT](LICENSE).

The public working tree uses placeholders and synthetic examples. Existing history is retained by owner instruction. Do not put credentials, real résumés or personal data in issues.
