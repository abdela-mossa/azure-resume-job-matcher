# Super administrator guide

Start with the [Azure setup guide](../azure-setup.md) for deployment. This role guide covers responsibilities and operations within that Azure installation.

Own project governance, identity separation, high-impact approvals and data disposition. Group labels do not automatically grant Azure Owner or SQL db_owner.

1. Create security groups for Super, IT, Database and Helpdesk responsibilities; use individual accounts and tenant MFA policy.
2. Give each only its required scopes. Helpdesk needs its private Boards area, viewer membership and mailbox delegation, not infrastructure/SQL administration.
3. Review external access levels/licenses separately from resource permissions. Azure subscription RBAC does not grant Boards rights.
4. Keep recovery single-owner and operator-controlled. New destination writes change rollback into a coordinated reverse transfer.
5. Approve exact publication/asset rights and destructive scope. Verify archives and original lifecycle obligations before resource retirement; review delayed charges afterward.
