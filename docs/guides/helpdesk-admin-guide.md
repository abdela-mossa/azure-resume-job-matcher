# Helpdesk administrator guide

Start with the [Azure setup guide](../azure-setup.md) for deployment. This role guide covers responsibilities and operations within that Azure installation.

Use your individual Entra account/MFA and approved Helpdesk membership. A public session or request UUID grants no file access. Never share passwords or ask for storage/SQL keys.

1. Open the private **Emerald RSJM Support** Boards project, Issue type, Helpdesk area. The protected Support Reference identifies its SQL request; do not change it to adopt another case.
2. Triage with To Do / Doing / Done. The policy maps these to approved application states. Done does not override closure evidence, holds or reconciliation guards.
3. Select **View attachment** and sign into the tenant viewer. Only the associated independently scanned released copy can display. Expired, held, unclean or missing content must remain unavailable; do not browse quarantine or request public SAS links.
4. Reply using your individual delegation to the support mailbox. The request receipt does not automatically send email. Have the authorized Database Admin record actual required evidence; scheduled synchronization reconciles staff state/history.
5. Escalate infrastructure/app issues to IT and SQL/catalogue issues to Database Admins. Keep message content/private screenshots out of public issues. Reopening does not reset first-closure retention.

The viewer is inside the existing Web app, not another public case-listing service. Helpdesk needs neither container listing nor broad Azure administration.
