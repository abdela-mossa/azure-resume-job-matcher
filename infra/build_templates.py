"""Deterministic ARM authoring only. No Azure SDK, credentials or network calls.

Run locally to regenerate the checked-in JSON. ARM validation/what-if is separate
and requires a later approved Azure milestone.
"""
import json
from pathlib import Path

SCHEMA='https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#'


def template(parameters,resources,variables=None,outputs=None):
    return {'$schema':SCHEMA,'contentVersion':'1.0.0.0','parameters':parameters,
            'variables':variables or {},'resources':resources,'outputs':outputs or {}}


def param(kind='string',default=None,**extra):
    return {'type':kind,**({'defaultValue':default} if default is not None else {}),**extra}


def resource(rtype,name,properties,*,api='2023-01-01',**extra):
    return {'type':rtype,'apiVersion':api,'name':name,'properties':properties,**extra}


def regional():
    p={'prefix':param(minLength=3,maxLength=12),'region':param(allowedValues=['canadacentral','canadaeast']),
       'code':param(allowedValues=['cc','ce']),'tenantId':param(),'dbAdminObjectId':param(),
       'dbAdminName':param(),'frontDoorId':param('string',''),
       'primaryDatabaseId':param('string',''),'sqlListener':param(),'operatorCidrs':param('array',[]),
       'sqlFirewallIps':param('array',[]),'owner':param(),'standbyReadEndpoint':param('string',''),'readAvailabilityVerified':param('bool',False)}
    v={k:"[concat(parameters('prefix'),'-',parameters('code'),'"+suffix+"')]" for k,suffix in
       [('plan','-plan'),('web','-web'),('worker','-worker'),('sql','-sql'),('read','-read'),('vault','-vault'),('logs','-logs'),('insights','-insights'),('vnet','-vnet'),('nsg','-nsg'),('topic','-scan')]}
    v['storage']="[concat(parameters('prefix'),parameters('code'),'storage')]"
    v['regionalNetworks']={
        'canadacentral':{'vnet':'10.60.0.0/24','integration':'10.60.0.0/26'},
        'canadaeast':{'vnet':'10.61.0.0/24','integration':'10.61.0.0/26'}}
    v['tags']={'company':'Emerald RSJM','workload':'resume-job-matcher','environment':'project','owner':"[parameters('owner')]",'region':"[parameters('region')]"}
    loc="[parameters('region')]"; tags="[variables('tags')]"
    def r(rtype,key,props,api='2023-01-01',**kw):
        return resource(rtype,"[variables('"+key+"')]",props,api=api,location=loc,tags=tags,**kw)
    rs=[r('Microsoft.Web/serverfarms','plan',{'reserved':True,'perSiteScaling':False},sku={'name':'B1','tier':'Basic','capacity':1},kind='linux'),
        r('Microsoft.Network/networkSecurityGroups','nsg',{'securityRules':[{'name':'HttpsDependencies','properties':{'priority':100,'direction':'Outbound','access':'Allow','protocol':'Tcp','sourcePortRange':'*','destinationPortRange':'443','sourceAddressPrefix':'*','destinationAddressPrefix':'Internet'}},{'name':'SqlProxy','properties':{'priority':110,'direction':'Outbound','access':'Allow','protocol':'Tcp','sourcePortRange':'*','destinationPortRange':'1433','sourceAddressPrefix':'*','destinationAddressPrefix':'Sql'}},{'name':'AzureDns','properties':{'priority':120,'direction':'Outbound','access':'Allow','protocol':'*','sourcePortRange':'*','destinationPortRange':'53','sourceAddressPrefix':'*','destinationAddressPrefix':'AzurePlatformDNS'}},{'name':'DenyOtherOutbound','properties':{'priority':4096,'direction':'Outbound','access':'Deny','protocol':'*','sourcePortRange':'*','destinationPortRange':'*','sourceAddressPrefix':'*','destinationAddressPrefix':'*'}}]},api='2023-11-01'),
        r('Microsoft.Network/virtualNetworks','vnet',{'addressSpace':{'addressPrefixes':["[variables('regionalNetworks')[parameters('region')].vnet]"]},'subnets':[{'name':'integration','properties':{ 'addressPrefix':"[variables('regionalNetworks')[parameters('region')].integration]",'delegations':[{'name':'app-service','properties':{'serviceName':'Microsoft.Web/serverFarms'}}],'networkSecurityGroup':{'id':"[resourceId('Microsoft.Network/networkSecurityGroups',variables('nsg'))]"}}}]},api='2023-11-01',dependsOn=["[resourceId('Microsoft.Network/networkSecurityGroups',variables('nsg'))]"]),
        r('Microsoft.Storage/storageAccounts','storage',{'minimumTlsVersion':'TLS1_2','supportsHttpsTrafficOnly':True,'allowBlobPublicAccess':False,'allowSharedKeyAccess':False,'publicNetworkAccess':'Enabled','networkAcls':{'defaultAction':'Deny','bypass':'AzureServices','ipRules':[],'virtualNetworkRules':[{'id':"[resourceId('Microsoft.Network/virtualNetworks/subnets',variables('vnet'),'integration')]",'action':'Allow'}]}},api='2023-05-01',sku={'name':'Standard_LRS'},kind='StorageV2',dependsOn=["[resourceId('Microsoft.Network/virtualNetworks',variables('vnet'))]"]),
        r('Microsoft.OperationalInsights/workspaces','logs',{'sku':{'name':'PerGB2018'},'retentionInDays':30,'workspaceCapping':{'dailyQuotaGb':0.1},'features':{'enableLogAccessUsingOnlyResourcePermissions':False}},api='2023-09-01'),
        r('Microsoft.Insights/components','insights',{'Application_Type':'web','WorkspaceResourceId':"[resourceId('Microsoft.OperationalInsights/workspaces',variables('logs'))]",'DisableLocalAuth':True},api='2020-02-02',kind='web',dependsOn=["[resourceId('Microsoft.OperationalInsights/workspaces',variables('logs'))]"]),
        r('Microsoft.KeyVault/vaults','vault',{'tenantId':"[parameters('tenantId')]",'sku':{'family':'A','name':'standard'},'enableRbacAuthorization':True,'enableSoftDelete':True,'softDeleteRetentionInDays':7,'publicNetworkAccess':'Enabled','networkAcls':{'defaultAction':'Deny','bypass':'AzureServices','ipRules':[],'virtualNetworkRules':[{'id':"[resourceId('Microsoft.Network/virtualNetworks/subnets',variables('vnet'),'integration')]"}]}},api='2023-07-01',dependsOn=["[resourceId('Microsoft.Network/virtualNetworks',variables('vnet'))]"]),
        r('Microsoft.Sql/servers','sql',{'version':'12.0','minimalTlsVersion':'1.2','publicNetworkAccess':'Enabled','administrators':{'administratorType':'ActiveDirectory','principalType':'Group','login':"[parameters('dbAdminName')]",'sid':"[parameters('dbAdminObjectId')]",'tenantId':"[parameters('tenantId')]",'azureADOnlyAuthentication':True}},api='2023-08-01'),
        resource('Microsoft.Sql/servers/databases',"[concat(variables('sql'),'/emerald')]",{'collation':'SQL_Latin1_General_CP1_CI_AS','maxSizeBytes':268435456000,'createMode':"[if(empty(parameters('primaryDatabaseId')),'Default','Secondary')]",'sourceDatabaseId':"[if(empty(parameters('primaryDatabaseId')),json('null'),parameters('primaryDatabaseId'))]",'requestedBackupStorageRedundancy':'Geo'},api='2023-08-01',location=loc,sku={'name':'S0','tier':'Standard','capacity':10},dependsOn=["[resourceId('Microsoft.Sql/servers',variables('sql'))]"]),
        r('Microsoft.EventGrid/topics','topic',{'inputSchema':'EventGridSchema','disableLocalAuth':True},api='2022-06-15',identity={'type':'SystemAssigned'}),
        r('Microsoft.CognitiveServices/accounts','read',{'customSubDomainName':"[variables('read')]",'disableLocalAuth':True,'publicNetworkAccess':'Enabled'},api='2023-05-01',kind='FormRecognizer',sku={'name':'S0'},condition="[and(equals(parameters('region'),'canadacentral'),parameters('readAvailabilityVerified'))]")]
    for policy,props in [('backupShortTermRetentionPolicies',{'retentionDays':7}),('backupLongTermRetentionPolicies',{'weeklyRetention':'PT0S','monthlyRetention':'PT0S','yearlyRetention':'PT0S','weekOfYear':0})]:
        rs.append(resource('Microsoft.Sql/servers/databases/'+policy,"[concat(variables('sql'),'/emerald/default')]",props,api='2023-08-01',dependsOn=["[resourceId('Microsoft.Sql/servers/databases',variables('sql'),'emerald')]"]))
    for table in ('AppTraces','AppServiceConsoleLogs','AzureDiagnostics'):
        rs.append(resource('Microsoft.OperationalInsights/workspaces/tables',"[concat(variables('logs'),'/"+table+"')]",{'retentionInDays':30,'totalRetentionInDays':30},api='2022-10-01',dependsOn=["[resourceId('Microsoft.OperationalInsights/workspaces',variables('logs'))]"]))
    # Service endpoints keep managed services outside the outbound integration subnet.
    rs[2]['properties']['subnets'][0]['properties']['serviceEndpoints']=[{'service':'Microsoft.Storage'},{'service':'Microsoft.KeyVault'}]
    for container in ['quarantine','released','scan-deadletters','ops-locks']:
        rs.append(resource('Microsoft.Storage/storageAccounts/blobServices/containers',"[concat(variables('storage'),'/default/"+container+"')]",{'publicAccess':'None'},api='2023-05-01',dependsOn=["[resourceId('Microsoft.Storage/storageAccounts',variables('storage'))]"]))
    rs.append(resource('Microsoft.Storage/storageAccounts/queueServices/queues',"[concat(variables('storage'),'/default/resumes')]",{},api='2023-05-01',dependsOn=["[resourceId('Microsoft.Storage/storageAccounts',variables('storage'))]"]))
    rs.append(resource('Microsoft.Sql/servers/firewallRules',"[concat(variables('sql'),'/approved-',copyIndex())]",{'startIpAddress':"[parameters('sqlFirewallIps')[copyIndex()]]",'endIpAddress':"[parameters('sqlFirewallIps')[copyIndex()]]"},api='2023-08-01',copy={'name':'sqlAddresses','count':"[length(parameters('sqlFirewallIps'))]"},dependsOn=["[resourceId('Microsoft.Sql/servers',variables('sql'))]" ]))
    # No broad AllowAzureServices SQL firewall rule. No secrets are emitted in outputs.
    for key in ['web','worker']:
        settings={'EMERALD_BACKEND_ENABLED':'false','EMERALD_SERVING_ENABLED':'false','EMERALD_WORKERS_ENABLED':'false','EMERALD_SUPPORT_ENABLED':'false','EMERALD_RELEASE_ACCESS_READY':'false','EMERALD_REGION':loc,'EMERALD_SQL_SERVER':"[parameters('sqlListener')]",'EMERALD_SQL_DATABASE':'emerald','EMERALD_BLOB_ENDPOINT':"[concat('https://',variables('storage'),'.blob.core.windows.net')]",'EMERALD_QUEUE_ENDPOINT':"[concat('https://',variables('storage'),'.queue.core.windows.net')]",'EMERALD_QUARANTINE':'quarantine','EMERALD_RELEASED_CONTAINER':'released','EMERALD_QUEUE':'resumes','EMERALD_READ_ENDPOINT':"[if(equals(parameters('region'),'canadacentral'),concat('https://',variables('read'),'.cognitiveservices.azure.com'),parameters('standbyReadEndpoint'))]",'EMERALD_SCAN_TOPIC':"[resourceId('Microsoft.EventGrid/topics',variables('topic'))]",'EMERALD_SECRET':"[concat('@Microsoft.KeyVault(SecretUri=https://',variables('vault'),'.vault.azure.net/secrets/session-signing/)')]",'APPLICATIONINSIGHTS_CONNECTION_STRING':"[reference(resourceId('Microsoft.Insights/components',variables('insights')),'2020-02-02').ConnectionString]",'APPLICATIONINSIGHTS_AUTHENTICATION_STRING':'Authorization=AAD','SCM_DO_BUILD_DURING_DEPLOYMENT':'true'}
        if key=='worker': settings.update({'ENABLE_ORYX_BUILD':'true','FUNCTIONS_WORKER_RUNTIME':'python','FUNCTIONS_EXTENSION_VERSION':'~4','AzureWebJobsStorage__accountName':"[variables('storage')]",'AzureWebJobsStorage__credential':'managedidentity','ProcessingQueue__queueServiceUri':"[concat('https://',variables('storage'),'.queue.core.windows.net')]",'ProcessingQueue__credential':'managedidentity','AzureWebJobs.resume_worker.Disabled':'true','AzureWebJobs.poison_alert.Disabled':'true','PYTHON_ENABLE_WORKER_EXTENSIONS':'0'})
        restrictions=([{'name':'ThisFrontDoor','ipAddress':'AzureFrontDoor.Backend','tag':'ServiceTag','action':'Allow','priority':100,'headers':{'x-azure-fdid':["[parameters('frontDoorId')]"]}}] if key=='web' else [{'name':'EventGrid','ipAddress':'AzureEventGrid','tag':'ServiceTag','action':'Allow','priority':100}])
        if key=='web': restrictions="[if(empty(parameters('frontDoorId')),json('[]'),createArray(createObject('name','ThisFrontDoor','ipAddress','AzureFrontDoor.Backend','tag','ServiceTag','action','Allow','priority',100,'headers',createObject('x-azure-fdid',createArray(parameters('frontDoorId'))))))]"
        # No operator bypass by default; separate SCM restrictions require explicit approved CIDRs.
        config={'alwaysOn':True,'linuxFxVersion':'PYTHON|3.13','minTlsVersion':'1.2','ftpsState':'Disabled','remoteDebuggingEnabled':False,'http20Enabled':True,'ipSecurityRestrictions':restrictions,'ipSecurityRestrictionsDefaultAction':'Deny','scmIpSecurityRestrictionsDefaultAction':'Deny','scmIpSecurityRestrictions':"[parameters('operatorCidrs')]",'appSettings':[{'name':k,'value':val} for k,val in settings.items()]}
        if key=='web': config['appCommandLine']='gunicorn --config gunicorn.azure.conf.py app:app'
        rs.append(r('Microsoft.Web/sites',key,{'serverFarmId':"[resourceId('Microsoft.Web/serverfarms',variables('plan'))]",'httpsOnly':True,'clientAffinityEnabled':False,'virtualNetworkSubnetId':"[resourceId('Microsoft.Network/virtualNetworks/subnets',variables('vnet'),'integration')]",'vnetRouteAllEnabled':True,'siteConfig':config},identity={'type':'SystemAssigned'},kind='functionapp,linux' if key=='worker' else 'app,linux',dependsOn=["[resourceId('Microsoft.Web/serverfarms',variables('plan'))]","[resourceId('Microsoft.Network/virtualNetworks',variables('vnet'))]","[resourceId('Microsoft.Insights/components',variables('insights'))]","[resourceId('Microsoft.KeyVault/vaults',variables('vault'))]"]))
    rs.append(resource('Microsoft.Insights/diagnosticSettings','emerald-web-console',{'workspaceId':"[resourceId('Microsoft.OperationalInsights/workspaces',variables('logs'))]",'logs':[{'category':'AppServiceConsoleLogs','enabled':True}]},api='2021-05-01-preview',scope="[resourceId('Microsoft.Web/sites',variables('web'))]",dependsOn=["[resourceId('Microsoft.Web/sites',variables('web'))]","[resourceId('Microsoft.OperationalInsights/workspaces',variables('logs'))]"]))
    rs.append(resource('Microsoft.Sql/servers/connectionPolicies',"[concat(variables('sql'),'/default')]",{'connectionType':'Proxy'},api='2023-08-01',dependsOn=["[resourceId('Microsoft.Sql/servers',variables('sql'))]"]))
    rs.append(resource('Microsoft.Authorization/locks','emerald-sql-protection',{'level':'CanNotDelete','notes':'Remove only during authorized project teardown'},api='2016-09-01',scope="[resourceId('Microsoft.Sql/servers/databases',variables('sql'),'emerald')]",dependsOn=["[resourceId('Microsoft.Sql/servers/databases',variables('sql'),'emerald')]"]))
    roles={'blobOwner' :'b7e6dc6d-f1e8-4753-8033-0f276bb0955b','blobContributor':'ba92f5b4-2d11-453d-a403-e96b0029c9fe','queueContributor':'974c5e8b-45b9-4653-ba55-5f855dd0fb88','tableContributor':'0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3','vaultReader':'4633458b-17de-408a-b874-0445c86b69e6','readUser':'a97b65f3-24c7-4388-baec-2e87135dc908','metricsPublisher':'3913510d-42f4-4e42-8a64-420c390055eb'}
    for app,scope,role in [('web','storage','blobContributor'),('worker','storage','blobOwner'),('worker','storage','queueContributor'),('worker','storage','tableContributor'),('worker','read','readUser'),('web','vault','vaultReader'),('worker','vault','vaultReader'),('web','insights','metricsPublisher'),('worker','insights','metricsPublisher')]:
        typ={'storage':'Microsoft.Storage/storageAccounts','vault':'Microsoft.KeyVault/vaults','read':'Microsoft.CognitiveServices/accounts','insights':'Microsoft.Insights/components'}[scope]
        rs.append(resource('Microsoft.Authorization/roleAssignments',"[guid(resourceGroup().id,'"+app+scope+role+"')]",{'roleDefinitionId':"[subscriptionResourceId('Microsoft.Authorization/roleDefinitions','"+roles[role]+"')]",'principalId':"[reference(resourceId('Microsoft.Web/sites',variables('"+app+"')),'2023-01-01','Full').identity.principalId]",'principalType':'ServicePrincipal'},api='2022-04-01',scope="[resourceId('"+typ+"',variables('"+scope+"'))]",condition="[and(equals(parameters('region'),'canadacentral'),parameters('readAvailabilityVerified'))]" if scope=='read' else True,dependsOn=["[resourceId('Microsoft.Web/sites',variables('"+app+"'))]","[resourceId('"+typ+"',variables('"+scope+"'))]"]))
    for assignment in rs:
        if assignment['type']=='Microsoft.Authorization/roleAssignments' and assignment.get('scope')=="[resourceId('Microsoft.Storage/storageAccounts',variables('storage'))]" and "variables('web')" in assignment['properties']['principalId']:
            assignment['scope']="[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers',variables('storage'),'default','quarantine')]"
            assignment['dependsOn'].append("[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers',variables('storage'),'default','quarantine')]")
    rs.append(resource('Microsoft.Security/defenderForStorageSettings','current',{'isEnabled':True,'overrideSubscriptionLevelSettings':True,'malwareScanning':{'onUpload':{'isEnabled':True,'capGBPerMonth':5},'scanResultsEventGridTopicResourceId':"[resourceId('Microsoft.EventGrid/topics',variables('topic'))]"},'sensitiveDataDiscovery':{'isEnabled':False}},api='2025-06-01',scope="[resourceId('Microsoft.Storage/storageAccounts',variables('storage'))]",dependsOn=["[resourceId('Microsoft.Storage/storageAccounts',variables('storage'))]","[resourceId('Microsoft.EventGrid/topics',variables('topic'))]"]))
    return template(p,rs,v,{k:{'type':'string','value':"[variables('"+k+"')]"} for k in ['web','worker','sql','vault','storage','topic']})


def global_resources():
    p={'prefix':param(),'owner':param(),'primaryHost':param(),'standbyHost':param(),'emailReceivers':param('array'),'pushReceivers':param('array'),'rateLimit':param('int',60)}
    names={'profile':"[concat(parameters('prefix'),'-frontdoor')]",'group':"[concat(parameters('prefix'),'-operators')]",'waf':"[concat(parameters('prefix'),'waf')]"}
    rs=[resource('Microsoft.Insights/actionGroups',names['group'],{'groupShortName':'EmeraldOps','enabled':True,'emailReceivers':"[parameters('emailReceivers')]",'azureAppPushReceivers':"[parameters('pushReceivers')]"},api='2023-01-01',location='global'),
        resource('Microsoft.Cdn/profiles',names['profile'],{'originResponseTimeoutSeconds':30},api='2023-05-01',location='global',sku={'name':'Standard_AzureFrontDoor'}),
        resource('Microsoft.Network/frontdoorWebApplicationFirewallPolicies',names['waf'],{'policySettings':{'enabledState':'Enabled','mode':'Prevention'},'customRules':{'rules':[{'name':'RequestRate','priority':100,'enabledState':'Enabled','ruleType':'RateLimitRule','rateLimitDurationInMinutes':1,'rateLimitThreshold':"[parameters('rateLimit')]",'matchConditions':[{'matchVariable':'RemoteAddr','operator':'IPMatch','matchValue':['0.0.0.0/0','::/0']}],'action':'Block'}]},'managedRules':{'managedRuleSets':[]}},api='2022-05-01',location='global',sku={'name':'Standard_AzureFrontDoor'})]
    for item in rs:
        if item['type']=='Microsoft.Cdn/profiles':
            item['apiVersion']='2025-06-01'
            item['properties']['logScrubbing']={'state':'Enabled','scrubbingRules':[{'matchVariable':v,'selectorMatchOperator':'EqualsAny','state':'Enabled'} for v in ('RequestIPAddress','RequestUri')]}
        if item['type']=='Microsoft.Network/frontdoorWebApplicationFirewallPolicies':
            item['apiVersion']='2025-03-01'
            item['properties']['policySettings']['logScrubbing']={'state':'Enabled','scrubbingRules':[{'matchVariable':v,'selectorMatchOperator':'EqualsAny','state':'Enabled'} for v in ('RequestIPAddress','RequestUri','QueryStringArgNames','RequestHeaderNames','RequestCookieNames','RequestBodyPostArgNames','RequestBodyJsonArgNames')]}
    profile=names['profile']; dep="[resourceId('Microsoft.Cdn/profiles',"+profile[1:-1]+")]"
    rs.append(resource('Microsoft.Cdn/profiles/afdEndpoints',"[concat(parameters('prefix'),'-frontdoor/',parameters('prefix'),'-public')]",{'enabledState':'Enabled'},api='2023-05-01',location='global',dependsOn=[dep]))
    group="[concat(parameters('prefix'),'-frontdoor/origins')]"
    rs.append(resource('Microsoft.Cdn/profiles/originGroups',group,{'healthProbeSettings':{'probePath':'/health/ready','probeRequestType':'HEAD','probeProtocol':'Https','probeIntervalInSeconds':30},'loadBalancingSettings':{'sampleSize':4,'successfulSamplesRequired':3,'additionalLatencyInMilliseconds':50},'sessionAffinityState':'Disabled'},api='2023-05-01',dependsOn=[dep]))
    for code,host,priority in [('central','primaryHost',1),('east','standbyHost',2)]:
        rs.append(resource('Microsoft.Cdn/profiles/originGroups/origins',"[concat(parameters('prefix'),'-frontdoor/origins/"+code+"')]",{'hostName':"[parameters('"+host+"')]",'originHostHeader':"[parameters('"+host+"')]",'httpPort':80,'httpsPort':443,'priority':priority,'weight':1000,'enabledState':'Disabled','enforceCertificateNameCheck':True},api='2023-05-01',dependsOn=["[resourceId('Microsoft.Cdn/profiles/originGroups',concat(parameters('prefix'),'-frontdoor'),'origins')]"]))
    rs.append(resource('Microsoft.Cdn/profiles/afdEndpoints/routes',"[concat(parameters('prefix'),'-frontdoor/',parameters('prefix'),'-public/default')]",{'originGroup':{'id':"[resourceId('Microsoft.Cdn/profiles/originGroups',concat(parameters('prefix'),'-frontdoor'),'origins')]"},'supportedProtocols':['Http','Https'],'patternsToMatch':['/*'],'forwardingProtocol':'HttpsOnly','httpsRedirect':'Enabled','linkToDefaultDomain':'Enabled','enabledState':'Enabled'},api='2023-05-01',dependsOn=["[resourceId('Microsoft.Cdn/profiles/afdEndpoints',concat(parameters('prefix'),'-frontdoor'),concat(parameters('prefix'),'-public'))]","[resourceId('Microsoft.Cdn/profiles/originGroups',concat(parameters('prefix'),'-frontdoor'),'origins')]"]))
    rs.append(resource('Microsoft.Cdn/profiles/securityPolicies',"[concat(parameters('prefix'),'-frontdoor/waf')]",{'parameters':{'type':'WebApplicationFirewall','wafPolicy':{'id':"[resourceId('Microsoft.Network/frontdoorWebApplicationFirewallPolicies',concat(parameters('prefix'),'waf'))]"},'associations':[{'domains':[{'id':"[resourceId('Microsoft.Cdn/profiles/afdEndpoints',concat(parameters('prefix'),'-frontdoor'),concat(parameters('prefix'),'-public'))]"}],'patternsToMatch':['/*']}]}},api='2023-05-01',dependsOn=["[resourceId('Microsoft.Cdn/profiles/afdEndpoints',concat(parameters('prefix'),'-frontdoor'),concat(parameters('prefix'),'-public'))]","[resourceId('Microsoft.Network/frontdoorWebApplicationFirewallPolicies',concat(parameters('prefix'),'waf'))]"]))
    rs.append(resource('Microsoft.Insights/activityLogAlerts',"[concat(parameters('prefix'),'-service-health')]",{'enabled':True,'scopes':["[subscription().id]"],'condition':{'allOf':[{'field':'category','equals':'ServiceHealth'}]},'actions':{'actionGroups':[{'actionGroupId':"[resourceId('Microsoft.Insights/actionGroups',concat(parameters('prefix'),'-operators'))]"}]}},api='2020-10-01',location='global',dependsOn=["[resourceId('Microsoft.Insights/actionGroups',concat(parameters('prefix'),'-operators'))]"]))
    rs=[r for r in rs if r['type'] not in {'Microsoft.Insights/actionGroups','Microsoft.Insights/activityLogAlerts'}]
    p.pop('emailReceivers'); p.pop('pushReceivers')
    return template(p,rs,outputs={'frontDoorId':{'type':'string','value':"[reference(resourceId('Microsoft.Cdn/profiles',concat(parameters('prefix'),'-frontdoor')),'2023-05-01').frontDoorId]"},'actionGroupId':{'type':'string','value':"[resourceId('Microsoft.Insights/actionGroups',concat(parameters('prefix'),'-operators'))]"}})


def operations():
    # Same approved global Action Group and Service Health resources, no Front Door dependency.
    p={'prefix':param(),'emailReceivers':param('array'),'pushReceivers':param('array')}
    group="[concat(parameters('prefix'),'-operators')]"
    return template(p,[
        resource('Microsoft.Insights/actionGroups',group,{'groupShortName':'EmeraldOps','enabled':True,'emailReceivers':"[parameters('emailReceivers')]",'azureAppPushReceivers':"[parameters('pushReceivers')]"},api='2023-01-01',location='global'),
        resource('Microsoft.Insights/activityLogAlerts',"[concat(parameters('prefix'),'-service-health')]",{'enabled':True,'scopes':["[subscription().id]"],'condition':{'allOf':[{'field':'category','equals':'ServiceHealth'}]},'actions':{'actionGroups':[{'actionGroupId':"[resourceId('Microsoft.Insights/actionGroups',concat(parameters('prefix'),'-operators'))]"}]}},api='2020-10-01',location='global',dependsOn=["[resourceId('Microsoft.Insights/actionGroups',concat(parameters('prefix'),'-operators'))]"])
    ],outputs={'actionGroupId':{'type':'string','value':"[resourceId('Microsoft.Insights/actionGroups',concat(parameters('prefix'),'-operators'))]"}})


def failover():
    return template({'primaryServer':param(),'secondaryServerId':param(),'groupName':param()},[
        resource('Microsoft.Sql/servers/failoverGroups',"[concat(parameters('primaryServer'),'/',parameters('groupName'))]",{'readWriteEndpoint':{'failoverPolicy':'Manual'},'partnerServers':[{'id':"[parameters('secondaryServerId')]"}],'databases':["[resourceId('Microsoft.Sql/servers/databases',parameters('primaryServer'),'emerald')]"]},api='2023-08-01')])


def monitoring():
    query="union isfuzzy=true AppTraces, AppServiceConsoleLogs | extend Message=tostring(column_ifexists('Message',column_ifexists('ResultDescription',''))) | where Message startswith 'emerald_metric ' | extend m=parse_json(substring(Message,15)) | where (tostring(m.metric) in ('processing_failed','standby_dependency_failed','poison_received','poison_count','cleanup_failed','boards_sync_failed','outbox_failures','retention_due','retention_holds','waiting_count') and tolong(m.value)>0) | summarize failures=count()"
    return template({'workspaceId':param(),'actionGroupId':param(),'location':param(),'enabled':param('bool',False),'standbyMonitoringEnabled':param('bool',False)},[
        resource('Microsoft.Insights/scheduledQueryRules','emerald-operational-failures',{'enabled':"[parameters('enabled')]",'severity':1,'evaluationFrequency':'PT5M','windowSize':'PT10M','scopes':["[parameters('workspaceId')]"],'criteria':{'allOf':[{'query':query,'timeAggregation':'Total','metricMeasureColumn':'failures','operator':'GreaterThan','threshold':0,'failingPeriods':{'numberOfEvaluationPeriods':1,'minFailingPeriodsToAlert':1}}]},'actions':{'actionGroups':["[parameters('actionGroupId')]"]},'autoMitigate':True,'skipQueryValidation':False},api='2023-12-01',location="[parameters('location')]"),
        resource('Microsoft.Insights/scheduledQueryRules','emerald-standby-observation',{'enabled':"[parameters('standbyMonitoringEnabled')]",'severity':1,'evaluationFrequency':'PT5M','windowSize':'PT15M','scopes':["[parameters('workspaceId')]"],'criteria':{'allOf':[{'query':"AppTraces | where Message startswith 'emerald_metric ' | extend m=parse_json(substring(Message,15)) | where tostring(m.metric)=='standby_observed' and tolong(m.value)==1 | summarize observed=count()",'timeAggregation':'Total','metricMeasureColumn':'observed','operator':'LessThan','threshold':1,'failingPeriods':{'numberOfEvaluationPeriods':1,'minFailingPeriodsToAlert':1}}]},'actions':{'actionGroups':["[parameters('actionGroupId')]" ]},'autoMitigate':True,'skipQueryValidation':False},api='2023-12-01',location="[parameters('location')]")])


def scan_subscription():
    return template({'topicName':param(),'functionId':param(),'deadLetterStorageId':param(),'blobEndpoint':param()},[
        resource('Microsoft.Authorization/roleAssignments',"[guid(parameters('deadLetterStorageId'),parameters('topicName'),'deadletter')]",{'roleDefinitionId':"[subscriptionResourceId('Microsoft.Authorization/roleDefinitions','ba92f5b4-2d11-453d-a403-e96b0029c9fe')]",'principalId':"[reference(resourceId('Microsoft.EventGrid/topics',parameters('topicName')),'2022-06-15','Full').identity.principalId]",'principalType':'ServicePrincipal'},api='2022-04-01',scope="[parameters('deadLetterStorageId')]"),
        resource('Microsoft.EventGrid/eventSubscriptions','scan-results',{'destination':{'endpointType':'AzureFunction','properties':{'resourceId':"[parameters('functionId')]",'maxEventsPerBatch':1}},'deadLetterWithResourceIdentity':{'identity':{'type':'SystemAssigned'},'deadLetterDestination':{'endpointType':'StorageBlob','properties':{'resourceId':"[parameters('deadLetterStorageId')]",'blobContainerName':'scan-deadletters'}}},'filter':{'includedEventTypes':['Microsoft.Security.MalwareScanningResult'],'advancedFilters':[{'operatorType':'StringBeginsWith','key':'data.blobUri','values':["[concat(parameters('blobEndpoint'),'/quarantine/')]","[concat(parameters('blobEndpoint'),'/released/')]"]}]},'retryPolicy':{'maxDeliveryAttempts':30,'eventTimeToLiveInMinutes':1440}},api='2022-06-15',scope="[resourceId('Microsoft.EventGrid/topics',parameters('topicName'))]",dependsOn=["[extensionResourceId(parameters('deadLetterStorageId'),'Microsoft.Authorization/roleAssignments',guid(parameters('deadLetterStorageId'),parameters('topicName'),'deadletter'))]"])])


def attachment_access():
    condition="((!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'})) OR (@Resource[Microsoft.Storage/storageAccounts/blobServices/containers/blobs/tags:EmeraldRelease<$key_case_sensitive$>] StringEquals 'Clean'))"
    return template({'releasedContainerId':param(),'helpdeskGroupId':param()},[
        resource('Microsoft.Authorization/roleAssignments',"[guid(parameters('releasedContainerId'),parameters('helpdeskGroupId'),'read-clean-only')]",{'roleDefinitionId':"[subscriptionResourceId('Microsoft.Authorization/roleDefinitions','2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')]",'principalId':"[parameters('helpdeskGroupId')]",'principalType':'Group','conditionVersion':'2.0','condition':condition},api='2022-04-01',scope="[parameters('releasedContainerId')]")])


def origin_alert():
    return template({'profileId':param(),'actionGroupId':param(),'enabled':param('bool',False),'activeOriginUrl':param()},[
        resource('Microsoft.Insights/metricAlerts','emerald-active-origin-health',{'enabled':"[parameters('enabled')]",'severity':1,'evaluationFrequency':'PT1M','windowSize':'PT5M','scopes':["[parameters('profileId')]"],'targetResourceType':'Microsoft.Cdn/profiles','targetResourceRegion':'global','criteria':{'odata.type':'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria','allOf':[{'name':'ActiveOriginHealth','metricNamespace':'Microsoft.Cdn/profiles','metricName':'OriginHealthPercentage','timeAggregation':'Average','operator':'LessThan','threshold':75,'dimensions':[{'name':'Origin','operator':'Include','values':["[parameters('activeOriginUrl')]"]}]}]},'actions':[{'actionGroupId':"[parameters('actionGroupId')]"}]},api='2018-03-01',location='global')])


def budgets():
    policy=json.loads((Path(__file__).resolve().parents[1]/'config/deployment-controls.json').read_text(encoding='utf-8'))
    from decimal import Decimal
    amount=Decimal(str(policy['plannedBudget']))
    notifications={}
    for value,percentage in zip(policy['actualCostAlerts'],policy['actualCostThresholdPercentages'],strict=True):
        notifications['Actual'+str(value)]={'enabled':True,'operator':'GreaterThanOrEqualTo','threshold':percentage,'thresholdType':'Actual','contactEmails':"[parameters('emails')]"}
    notifications['CalendarForecast']={'enabled':True,'operator':'GreaterThanOrEqualTo','threshold':84.71,'thresholdType':'Forecasted','contactEmails':"[parameters('emails')]"}
    # Calendar forecast is notification only; no automatic closeout/action group.
    t=template({'startDate':param('string','2026-10-01'),'endDate':param('string','2026-12-31'),'emails':param('array'),
                'ownerRequestsBudgetCreation':param('bool',False)},[
        resource('Microsoft.Consumption/budgets','Emerald-RSJM-Project-Budget',{'category':'Cost','amount':float(amount),'timeGrain':'Quarterly','timePeriod':{'startDate':"[parameters('startDate')]",'endDate':"[parameters('endDate')]"},'notifications':notifications},api='2023-05-01',condition="[parameters('ownerRequestsBudgetCreation')]")])
    t['$schema']='https://schema.management.azure.com/schemas/2018-05-01/subscriptionDeploymentTemplate.json#'
    return t


def extraction_standby():
    return template({'name':param(),'owner':param(),'workerPrincipalId':param(),'eligibilityVerified':param('bool',False)},[
        resource('Microsoft.CognitiveServices/accounts',"[parameters('name')]",{'customSubDomainName':"[parameters('name')]",'disableLocalAuth':True,'publicNetworkAccess':'Enabled'},api='2023-05-01',location='eastus',kind='FormRecognizer',sku={'name':'S0'},condition="[parameters('eligibilityVerified')]"),
        resource('Microsoft.Authorization/roleAssignments',"[guid(resourceGroup().id,parameters('workerPrincipalId'),'read')]",{'roleDefinitionId':"[subscriptionResourceId('Microsoft.Authorization/roleDefinitions','a97b65f3-24c7-4388-baec-2e87135dc908')]",'principalId':"[parameters('workerPrincipalId')]",'principalType':'ServicePrincipal'},api='2022-04-01',scope="[resourceId('Microsoft.CognitiveServices/accounts',parameters('name'))]",condition="[parameters('eligibilityVerified')]",dependsOn=["[resourceId('Microsoft.CognitiveServices/accounts',parameters('name'))]"])])


def frontdoor_diagnostics():
    return template({'profileId':param(),'canadaEastWorkspaceId':param(),'maskingVerified':param('bool',False)},[
        resource('Microsoft.Insights/diagnosticSettings','emerald-rsjm-waf',{'workspaceId':"[parameters('canadaEastWorkspaceId')]",'logs':[{'category':'FrontDoorWebApplicationFirewallLog','enabled':"[parameters('maskingVerified')]"},{'category':'FrontDoorAccessLog','enabled':False},{'category':'FrontDoorHealthProbeLog','enabled':False}]},api='2021-05-01-preview',scope="[parameters('profileId')]")])


def templates():
    return {'extraction-standby.json':extraction_standby(),'frontdoor-diagnostics.json':frontdoor_diagnostics(),'regional.json':regional(),'operations.json':operations(),'global.json':global_resources(),'failover.json':failover(),'monitoring.json':monitoring(),'budgets.json':budgets(),'scan-subscription.json':scan_subscription(),'attachment-access.json':attachment_access(),'origin-alert.json':origin_alert()}


if __name__=='__main__':
    for name,data in templates().items():
        Path(__file__).with_name(name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
