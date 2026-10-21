-- Manual reference for authorised operators; not executed by application startup.
-- Configure the Database Admin security group as Entra administrator on BOTH logical servers.
-- That group has broad administrative access, including profiles/results. Do not restrict it to Jobs.
-- Replace identity names below with the actual system/user-assigned managed identities after provisioning.
-- Entra-only server authentication, firewall, SQL failover group listener and both-server identities are separate settings.
CREATE ROLE emerald_web;
GRANT SELECT ON dbo.Jobs TO emerald_web;
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.Sessions TO emerald_web;
GRANT SELECT,INSERT ON dbo.SupportRequests TO emerald_web;
GRANT SELECT,INSERT ON dbo.Uploads TO emerald_web;
GRANT SELECT,INSERT,UPDATE ON dbo.UsageCounters TO emerald_web;
GRANT SELECT,INSERT ON dbo.Outbox TO emerald_web;
GRANT SELECT ON dbo.Results TO emerald_web;
GRANT SELECT ON dbo.RecoveryControl TO emerald_web;
CREATE ROLE emerald_worker;
GRANT SELECT ON dbo.Jobs TO emerald_worker;
GRANT SELECT,INSERT,UPDATE,DELETE ON dbo.Uploads TO emerald_worker;
GRANT SELECT,INSERT,DELETE ON dbo.ScanEvents TO emerald_worker;
GRANT SELECT,INSERT,DELETE ON dbo.Profiles TO emerald_worker;
GRANT SELECT,INSERT,DELETE ON dbo.Results TO emerald_worker;
GRANT SELECT,UPDATE,DELETE ON dbo.SupportRequests TO emerald_worker;
GRANT SELECT,INSERT,UPDATE ON dbo.Outbox TO emerald_worker;
GRANT SELECT,UPDATE,DELETE ON dbo.Sessions TO emerald_worker;
GRANT SELECT,INSERT,UPDATE ON dbo.UsageCounters TO emerald_worker;
GRANT SELECT ON dbo.RecoveryControl TO emerald_worker;
-- CREATE USER [actual-web-identity] FROM EXTERNAL PROVIDER;
-- ALTER ROLE emerald_web ADD MEMBER [actual-web-identity];
-- CREATE USER [actual-functions-identity] FROM EXTERNAL PROVIDER;
-- ALTER ROLE emerald_worker ADD MEMBER [actual-functions-identity];
-- Helpdesk receives NO SQL user/role and no quarantine access.
-- SSMS administrators maintain reviewed Jobs/JobSkills and Payload together, in a transaction.
