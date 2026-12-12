# IT administrator guide

Start with the [Azure setup guide](../azure-setup.md) for deployment. This role guide covers responsibilities and operations within that Azure installation.

Use the [Azure setup](../azure-setup.md) for a new environment. Keep human staff groups, managed identities, SQL roles, Boards permissions and mailbox delegation separate.

Activate only the intended normal Functions in the processing owner: scan result, résumé worker, outbox, cleanup, measurements and support sync. Keep poison/standby observation disabled unless separately scoped. The warm-standby Function App remains stopped, worker gate false. Healthy telemetry alone does not prove completed business work.

Each app package contains its complete module closure/policy. Deploy Web before Functions using Linux-compatible packages. Never deploy the repository ZIP or a Windows virtual environment. Verify the exact manifest rather than a similarly named old package.

SCM rules are separate from main-site restrictions. Use a current allowed operator IP and record/remove only temporary rules you created. Public origins should permit AzureFrontDoor.Backend with the exact X-Azure-FDID; do not broaden networking to make a diagnostic succeed.

Regional switches coordinate lease, drain, source fencing, planned SQL promotion, RecoveryControl, target startup and Front Door. Do not run business workers in both regions. A timed-out request needs exact state reconciliation before any retry.

Monitor safe stages/references, queue delay, completion/failure metrics and provider health. Content, credentials and provider identifiers stay out of shared telemetry. Budgets notify; they do not automatically stop costs or activate recovery.
