"""Owner-run read-only resource inventory; no settings, credentials, logs or content exported."""
import argparse
import csv
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.operator_common import checked_approval,operator_identity

GROUPS=('rg-emerald-rsjm-canadacentral','rg-emerald-rsjm-canadaeast','rg-emerald-rsjm-eastus','rg-emerald-rsjm-global')
PURPOSES={
 'Microsoft.Web/serverfarms':'Shared regional Linux B1 compute',
 'Microsoft.Web/sites':'Public Flask app or private Functions worker; verify role by name',
 'Microsoft.Sql/servers':'Entra-only regional SQL logical server',
 'Microsoft.Sql/servers/databases':'Reviewed jobs, sessions, results and support; S0 replica pair',
 'Microsoft.Sql/servers/databases/backupShortTermRetentionPolicies':'Verify seven-day PITR independently',
 'Microsoft.Sql/servers/databases/backupLongTermRetentionPolicies':'Verify LTR disabled independently',
 'Microsoft.OperationalInsights/workspaces/tables':'Verify 30-day total retention without archive',
 'Microsoft.Sql/servers/failoverGroups':'Manual SQL regional failover and stable listener',
 'Microsoft.Sql/servers/firewallRules':'Approved explicit SQL source addresses',
 'Microsoft.Sql/servers/connectionPolicies':'SQL Proxy connectivity',
 'Microsoft.Storage/storageAccounts':'Regional independent LRS private Blob/Queue storage',
 'Microsoft.Storage/storageAccounts/blobServices/containers':'Private quarantine/released/deadletter/operations container',
 'Microsoft.Storage/storageAccounts/queueServices/queues':'Opaque processing references',
 'Microsoft.Security/defenderForStorageSettings':'On-upload malware scanning',
 'Microsoft.EventGrid/topics':'Authenticated scan-result routing',
 'Microsoft.EventGrid/eventSubscriptions':'Scan delivery, retries and deadletter configuration',
 'Microsoft.CognitiveServices/accounts':'Document Intelligence Read extraction',
 'Microsoft.KeyVault/vaults':'Regional signing-secret protection',
 'Microsoft.Network/virtualNetworks':'Regional outbound integration network',
 'Microsoft.Network/networkSecurityGroups':'Outbound network controls',
 'Microsoft.Cdn/profiles':'Front Door Standard public entry',
 'Microsoft.Cdn/profiles/afdEndpoints':'Front Door HTTPS endpoint',
 'Microsoft.Cdn/profiles/originGroups':'Readiness sampling and regional priorities',
 'Microsoft.Cdn/profiles/originGroups/origins':'Fenced Central/East app origins',
 'Microsoft.Cdn/profiles/afdEndpoints/routes':'HTTPS application routing',
 'Microsoft.Cdn/profiles/securityPolicies':'Custom WAF association',
 'Microsoft.Network/frontdoorWebApplicationFirewallPolicies':'Custom rate/IP firewall',
 'Microsoft.OperationalInsights/workspaces':'Sanitized operational measurements',
 'Microsoft.Insights/components':'Application Insights telemetry',
 'Microsoft.Insights/actionGroups':'Email/mobile operational notification',
 'Microsoft.Insights/activityLogAlerts':'Service Health notification',
 'Microsoft.Insights/scheduledQueryRules':'Operational or standby observation alert',
 'Microsoft.Insights/metricAlerts':'Active origin health alert',
 'Microsoft.Insights/diagnosticSettings':'Console diagnostic delivery',
 'Microsoft.Authorization/roleAssignments':'Scoped managed-identity/staff permissions',
 'Microsoft.Authorization/locks':'Authorized SQL deletion protection',
}

def collect(record,az):
    result=[]; groups=[]; unresolved=0
    for group in GROUPS:
        exists=az('group','exists','--name',group,'--subscription',record['subscriptionId'],'--output','json')
        if type(exists) is not bool: raise ValueError('Unverified group existence')
        groups.append({'group':group,'created':exists})
        if not exists: continue
        location=az('group','show','--name',group,'--subscription',record['subscriptionId'],'--query','location','--output','json')
        result.append({'name':group,'type':'Microsoft.Resources/resourceGroups','group':group,'region':location or 'Unverified','sku':'Not applicable','purpose':'Approved project resource grouping','verification':'Resource read'})
        # Deployment operation targets supplement generic resource listing for child/extension resources.
        listed=az('resource','list','--resource-group',group,'--subscription',record['subscriptionId'],'--query','[].id','--output','json')
        if not isinstance(listed,list): raise ValueError('Unrecognized resource inventory')
        ids=set(listed)
        deployments=az('deployment','group','list','-g',group,'--subscription',record['subscriptionId'],'--query','[].name','--output','json')
        for deployment in deployments:
            targets=az('deployment','operation','group','list','-g',group,'--name',deployment,'--subscription',record['subscriptionId'],'--query','[?properties.targetResource.id != null].properties.targetResource.id','--output','json')
            if not isinstance(targets,list): raise ValueError('Incomplete deployment targets')
            ids.update(targets)
        for rid in sorted(ids):
            # Do not retrieve/list secrets, app settings, identity tokens, SQL rows or blob/mail contents.
            if not isinstance(rid,str) or not rid.lower().startswith('/subscriptions/'+record['subscriptionId'].lower()+'/resourcegroups/'+group.lower()+'/'):
                raise ValueError('Inventory target outside the exact approved groups')
            if '/secrets/' in rid.lower() or '/config/' in rid.lower():
                # No secret/configuration GET even when a deployment operation mentions it.
                unresolved+=1
                result.append({'name':'Private configuration resource','type':'Metadata review only','group':group,'region':'Owner review','sku':'Not applicable','purpose':'Verify metadata without exporting secret/configuration contents','verification':'Unresolved'})
                continue
            try:
                row=az('resource','show','--ids',rid,'--subscription',record['subscriptionId'],'--query','{name:name,type:type,region:location,sku:sku.name,vaultSku:properties.sku.name}','--output','json')
                if not isinstance(row,dict) or not row.get('name') or not row.get('type'): raise ValueError('Incomplete resource shape')
                purpose=PURPOSES.get(row['type'])
                sku=row.get('sku') or row.get('vaultSku')
                sku_needed=row['type'] in {'Microsoft.Web/serverfarms','Microsoft.Sql/servers/databases','Microsoft.Storage/storageAccounts','Microsoft.CognitiveServices/accounts','Microsoft.Cdn/profiles','Microsoft.KeyVault/vaults'}
                needs_review=purpose is None or (sku_needed and not sku)
                if needs_review: unresolved+=1
                result.append({'name':row['name'],'type':row['type'],'group':group,'region':row.get('region') or 'Not reported; verify scope','sku':sku or 'Not reported; inspect parent if applicable','purpose':purpose or 'Owner must confirm purpose','verification':'Resource read; purpose/SKU review needed' if needs_review else 'Resource read'})
            except Exception:
                # A stale operation target or permission failure is not proof of absence.
                unresolved+=1
                result.append({'name':rid.rsplit('/',1)[-1],'type':'Unverified target','group':group,'region':'Unverified','sku':'Unverified','purpose':'Resolve actual existence/type/API/permissions before recording','verification':'Unresolved'})
    budget_name=record.get('portalBudgetName')
    if budget_name:
        inventory=az('rest','--method','get','--url','/subscriptions/'+record['subscriptionId']+'/providers/Microsoft.Consumption/budgets?api-version=2023-05-01','--output','json')
        if not isinstance(inventory,dict) or inventory.get('nextLink') or not isinstance(inventory.get('value'),list): raise ValueError('Incomplete budget metadata inventory')
        found=[r for r in inventory['value'] if r.get('name')==budget_name]
        if len(found)!=1: raise ValueError('Exact owner portal budget not verified')
        result.append({'name':budget_name,'type':'Microsoft.Consumption/budgets','group':'Subscription scope','region':'Subscription scope','sku':'Not applicable','purpose':'Approved cost notifications; not an automatic spending cap','verification':'Resource read'})
    return {'capturedUtc':datetime.now(timezone.utc).isoformat(),'groups':groups,'resources':result,'unresolvedCount':unresolved,'completeArchitectureVerified':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true'); parser.add_argument('--approval-file'); parser.add_argument('--output-directory')
    args=parser.parse_args()
    if not args.execute:
        print('PREPARATION ONLY: read-only owner export of names/types/groups/regions/SKUs/purposes. No Azure call.'); return
    try:
        record=checked_approval(args.approval_file,'export-inventory'); operator_identity(record)
        from scripts.recovery import az
        outcome=collect(record,az)
        output=Path(args.output_directory); output.mkdir(parents=True,exist_ok=False)
        with (output/'resource-inventory.json').open('x',encoding='utf-8') as stream: json.dump(outcome,stream,indent=2)
        with (output/'resource-inventory.csv').open('x',encoding='utf-8',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=['name','type','group','region','sku','purpose','verification'])
            writer.writeheader(); writer.writerows(outcome['resources'])
        print('Inventory exported. Resolve unknowns, verify both regions/global and compare against reviewed deployments before recording/submission.')
    except Exception:
        raise SystemExit('Inventory export stopped; no complete resource-list claim. No live settings changed.') from None

if __name__=='__main__': main()
