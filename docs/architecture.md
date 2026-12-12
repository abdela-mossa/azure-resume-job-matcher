# Final architecture

![Owner-approved main architecture](media/architecture.png)

WCUS is primary; WUS2 is warm standby. Reproduce final controls, not superseded region naming.

| Component | Why it is used |
|---|---|
| Front Door Standard/custom WAF | HTTPS entry, readiness routing, custom request controls |
| Flask Web | Anonymous sessions, upload/status/results, Analytics, Contact, staff viewer/API |
| Dedicated Linux B2 plans | Web/worker compute, not Consumption billing |
| Functions | Scan, queued résumé work, outbox, cleanup, staff sync and monitoring |
| Private application/host Storage | Objects, reference queues and journals separate from host runtime |
| Defender/Event Grid | Timely exact-file Clean evidence before extraction/release |
| Document Intelligence S0 Read | Extraction; matching itself is deterministic code |
| SQL S0/failover group | Catalogue, sessions, durable results/support/outbox and ownership |
| Entra/managed identities | Individual staff access and separate service permissions |
| Key Vault | Controlled signing-secret access, compatible across regions |
| VNet/NSGs/service restrictions | Outbound connectivity and protected data/deployment access |
| Private Boards/delegated mailbox | Triage, human replies, guarded evidence and secure file links |
| Monitor/Insights/Log Analytics | Safe telemetry and configured notifications |
| Budgets | Spending visibility; no automatic shutdown claim |

Eight Functions: `malware_scan_result`, `resume_worker`, `deliver_outbox`, `hourly_cleanup`, `synchronize_support`, `operational_measurements`, `poison_alert`, `standby_observation`. Only approved services run in the owner. The design shares WUS2 Application Insights across regions and retains regional monitoring responsibilities.

SQL replication does not move Blob/queue/provider/mailbox custody. A regional transfer coordinates a lease, drain/fencing, planned SQL promotion, guarded ownership and traffic. Readiness alone never authorizes another worker.

The publication makes the original tenant/group/hostname, storage accounts and historical receipt mapping explicit deployment inputs. Missing/malformed settings remain closed. Existing environments preserve their original dates/mappings; a new installation explicitly declares no inherited records. See [provenance](review/source-provenance.md).

The owner approved the final logo/diagram; private campus photos are replaced with an original neutral illustration. This does not change the live website.
