# Regional operation and teardown

## Planned regional transfer

The procedure is operator-controlled. Record source/target, revisions, versions, regional custody, settings, lease evidence and any temporary access.

1. Reuse accepted target readiness; refresh only mutable facts needed for cutover. Confirm SQL replication is ready for planned, no-data-loss promotion.
2. Acquire/confirm a fresh shared recovery lease. Keep the identifier private and preserve its transition record. Busy/unfinished transitions require reconciliation, not a second lease or break operation. Azure Files SMB may not enforce chmod; the original reviewed helper used protected saved-identifier handling rather than assuming 0600 worked.
3. Close intake/new dispatch, drain and account for work, then fence all source business workers. Disable serving in RecoveryControl under expected revision checks.
4. Portal > SQL failover group > target > **Failover**, planned only. Confirm actual primary/secondary. SQL promotion alone grants no processing permission.
5. Run `database/operators/transfer-ownership.sql` against the writable target with the actual expected owner/closed revision. Stop on mismatch; never reset revisions.
6. Verify target app/profile/identity/dependencies, start only its normal workers, then activate target origin/route after readiness. Keep former owner fenced.
7. Verify the narrow normal workflow and final ownership; release the same transition lease. Preserve regional files/queues/provider custody and original deadlines.

Before destination writes a coordinated reversal may restore source. After new writes, close/drain/fence destination and synchronize SQL before reversing ownership/traffic. Never route to a stale or unauthorized old region. SQL does not copy Blob, queues or mailbox state.

The original lease scripts embed owner release/identity/state assumptions. A generalized production lease helper is not included here; review/parameterize that operator tooling for a new environment before a practice switch. Normal operation and local reproduction do not require a switch.

## Preserve before retirement

1. Save necessary source/packages/manifests, nonsecret config descriptions, schema/import tools, runbooks, approved media and evidence outside Azure resources to be deleted. Verify two independent copies.
2. Approve private-data scope and address original holds/deadlines/provider/Boards/mailbox obligations. Do not retain personal documents merely for a portfolio.
3. Make a consistent authorized SQL export/backup and verify required recoverability. A BACPAC is a logical archive, not a native backup or complete regional custody image.
4. Review exact owned resources/dependencies and get destructive-action approval. Close traffic and fence both hosts before deleting only approved resources. Do not delete subscription/tenant/shared identities by association.
5. Verify deletion outcomes. Do not auto-purge vault/soft-deleted data. Inspect failed operations instead of repeating broad deletes.
6. Reconcile delayed charges and retained services, including DevOps billing. Stopped apps do not mean all costs ended. Replace retired live links with recorded-demo links.
