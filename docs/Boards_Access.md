# Approved Boards integration access amendment

Approved 21 October 2026. This is an offline plan, not evidence of assigned or
verified access. Both regional Functions managed identities may receive Basic,
subject to verifying the organization's actual remaining free Basic capacity.
Preserve the three planned staff Basic assignments. Purchase no licenses and make
no live access changes. If two free slots are unavailable, keep support disabled
and request a decision; do not downgrade staff or purchase access automatically.

This superseded the earlier proposal's integration-identity Stakeholder wording.
Final4, inspected 26 October 2026, already incorporates the conditional two-free-Basic
identity amendment; no further Final4 licensing wording change is outstanding.
Actual free slots and effective permissions still require owner verification.
The Final source documents remain unchanged. The architecture and four staff
groups remain unchanged. Licensing the standby identity does not open its workers:
regional serving and worker gates continue to apply separately.

## Private support project permission plan

Apply the same scope to the two exact managed-identity object IDs. Explicitly add
them to the organization and intended private support project in the appropriate
Entra tenant. Azure subscription RBAC does not grant Boards access. Do not grant
Project Administrator or organization administrator membership.

| Scope | Required access | Boundary |
|---|---|---|
| Private support project | View project-level information | No access to unrelated private projects. |
| Approved support area path | View work items in this node; Edit work items in this node | Create/update cases, query application references and read revisions. Review inherited rights and child areas. |
| Private support project | Permanently delete work items | Only the approved retention process invokes destruction after application checks. Basic alone grants no deletion authority. |
| Private support project | Delete and restore work items | Do not add speculatively. The adapter requests direct permanent deletion with `destroy=true`; verify its effective requirements before activation. |
| Administration, repositories and pipelines | No additional grants | No user/license administration, permission management, process customization, bypass-rules, shared-query management or repository/pipeline administration. |

An administrator prepares required process fields and workflow configuration; the
integration writes case data, not process definitions. Inspect effective rights
and inherited memberships: an unset permission is not proof of denied access.

Permanent deletion is project-scoped, not restricted by permission to closed or
expired cases. Keep this private support project free of unrelated work. Enforce
first-closure deadlines, valid outbox leases and retention eligibility in the
application; do not claim Boards permissions enforce those lifecycle conditions.
This plan does not introduce another staff group or architecture service.

## Release blockers

Record actual free-slot availability and both identities' Basic assignments while
preserving all three staff assignments. Verify each identity's effective rights
with isolated verification cases: create/read, query by application reference,
update, revision retrieval and permanent deletion through the approved retention
process. Verify denied access to unrelated projects and administration, and that
unauthorized identities cannot destroy cases. Do not use personal content in checks.

The original case remains due for deletion within 30 days of first closure;
reopening cannot extend it. Follow-up uses a new linked case without automatically
copying old messages or attachments. Actual licensing, effective permissions and
retention execution remain release blockers until verified. Offline tests prove
none of those live facts. No live verification is authorized by this document.

Microsoft references: [managed identities in Azure DevOps](https://learn.microsoft.com/en-us/azure/devops/integrate/get-started/authentication/service-principal-managed-identity?view=azure-devops),
[Boards deletion prerequisites and Stakeholder restrictions](https://learn.microsoft.com/en-us/azure/devops/boards/backlogs/remove-delete-work-items?view=azure-devops),
and [permission reference](https://learn.microsoft.com/en-us/azure/devops/organizations/security/permissions?view=azure-devops).
