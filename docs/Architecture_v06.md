# Emerald architecture v06 supersession record

The 15 October 2026 v06 notes are superseded by the supplied Final proposal and
corrected Final Azure architecture, reconciled on 20 October 2026 in the
[Final architecture reference](Architecture_Final.md).

Do not use the former v06 decisions to restrict Database Admins to Jobs/JobSkills,
to deny their access to temporary profiles/results, or to implement Contact Us as
a visitor email link. The Final design gives that group broad administration on
both SQL servers and uses a submitted form, SQL record, Functions transfer to
private Azure Boards and delegated Gmail replies.

The Final documents also establish two shared regional Linux B1 plans, two SQL S0
databases with a failover-group listener, a malware-scan gate, explicit Front Door
readiness settings and controlled recovery/failback. Their implementation and
verification remain future work. The no-dashboard decision, temporary Render
separation, $200 total budget and maximum 30 deployed days remain in force.

See the [implementation plan](Implementation_Plan.md) for current evidence and
remaining work. This filename is retained so older repository links still resolve;
it is not the current design authority.
