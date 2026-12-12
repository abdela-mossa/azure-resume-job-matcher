targetScope = 'resourceGroup'

@description('Globally unique, lowercase alphanumeric prefix, 3â€“16 characters.')
@minLength(3)
@maxLength(16)
param prefix string
@allowed(['westcentralus', 'westus2'])
param location string
@description('A short regional suffix, e.g. wcus or wus2.')
param suffix string
param operatorIp string
@description('Use the owner-reviewed capacity; Dedicated hosting, not Consumption billing.')
param planSku string = 'B2'

var vnetName = '${prefix}-${suffix}-vnet'
var subnetId = resourceId('Microsoft.Network/virtualNetworks/subnets', vnetName, 'apps')
resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: vnetName
  location: location
  properties: {
    addressSpace: { addressPrefixes: [suffix == 'wcus' ? '10.40.0.0/16' : '10.41.0.0/16'] }
    subnets: [{
      name: 'apps'
      properties: {
        addressPrefix: suffix == 'wcus' ? '10.40.1.0/24' : '10.41.1.0/24'
        delegations: [{ name: 'web'
 properties: { serviceName: 'Microsoft.Web/serverFarms' } }]
        serviceEndpoints: [
          { service: 'Microsoft.Storage.Global' }
          { service: 'Microsoft.Sql' }
          { service: 'Microsoft.KeyVault' }
          { service: 'Microsoft.CognitiveServices' }
        ]
        networkSecurityGroup: { id: nsg.id }
      }
    }]
  }
}
resource nsg 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: '${prefix}-${suffix}-nsg'
  location: location
  properties: { securityRules: [] }
}
resource plan 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: '${prefix}-${suffix}-plan'
  location: location
  kind: 'linux'
  sku: { name: planSku
 capacity: 1 }
  properties: { reserved: true }
}
resource stores 'Microsoft.Storage/storageAccounts@2023-05-01' = [for kind in ['app', 'host']: {
  name: '${prefix}${suffix}${kind}'
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: {
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'AzureServices'
      ipRules: [{ value: operatorIp
 action: 'Allow' }]
      virtualNetworkRules: [{ id: subnetId
 action: 'Allow' }]
    }
  }
  dependsOn: [vnet]
}]
resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: stores[0]
  name: 'default'
  properties: {}
}
resource containers 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = [for name in ['resume-quarantine', 'support-quarantine', 'support-released', 'ops-locks']: {
  parent: blobService
  name: name
  properties: { publicAccess: 'None' }
}]
resource queueService 'Microsoft.Storage/storageAccounts/queueServices@2023-05-01' = {
  parent: stores[0]
  name: 'default'
  properties: {}
}
resource queues 'Microsoft.Storage/storageAccounts/queueServices/queues@2023-05-01' = [for name in ['resume-processing', 'resume-processing-poison']: {
  parent: queueService
  name: name
  properties: {}
}]
resource read 'Microsoft.CognitiveServices/accounts@2023-05-01' = {
  name: '${prefix}-${suffix}-read'
  location: location
  kind: 'FormRecognizer'
  sku: { name: 'S0' }
  properties: {
    customSubDomainName: '${prefix}-${suffix}-read'
    disableLocalAuth: true
    networkAcls: {
      defaultAction: 'Deny'
      ipRules: [{ value: operatorIp }]
      virtualNetworkRules: [{ id: subnetId
 ignoreMissingVnetServiceEndpoint: false }]
    }
  }
  dependsOn: [vnet]
}
resource vault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: '${prefix}-${suffix}-kv'
  location: location
  properties: {
    tenantId: tenant().tenantId
    sku: { family: 'A'
 name: 'standard' }
    enableRbacAuthorization: true
    enablePurgeProtection: true
    softDeleteRetentionInDays: 7
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'AzureServices'
      ipRules: [{ value: operatorIp }]
      virtualNetworkRules: [{ id: subnetId }]
    }
  }
  dependsOn: [vnet]
}
var triggerNames = ['malware_scan_result', 'resume_worker', 'deliver_outbox', 'hourly_cleanup', 'operational_measurements', 'synchronize_support', 'poison_alert', 'standby_observation']
var disabledTriggers = [for name in triggerNames: { name: 'AzureWebJobs.${name}.Disabled'
value: 'true' }]
var common = [
  { name: 'EMERALD_REGION'
 value: location }
  { name: 'EMERALD_BACKEND_ENABLED'
 value: 'false' }
  { name: 'EMERALD_SERVING_ENABLED'
 value: 'false' }
  { name: 'EMERALD_WORKERS_ENABLED'
 value: 'false' }
  { name: 'EMERALD_RESUME_INTAKE_ENABLED'
 value: 'false' }
  { name: 'EMERALD_SUPPORT_ENABLED'
 value: 'false' }
  { name: 'EMERALD_CONTACT_MODE'
 value: 'demo' }
  { name: 'EMERALD_CONTACT_ATTACHMENTS_ENABLED'
 value: 'false' }
  { name: 'EMERALD_RELEASE_ACCESS_READY'
 value: 'false' }
  { name: 'EMERALD_POLICY_FILE'
 value: '/home/site/wwwroot/config/support-policy.json' }
  { name: 'EMERALD_BLOB_ENDPOINT'
 value: stores[0].properties.primaryEndpoints.blob }
  { name: 'EMERALD_QUEUE_ENDPOINT'
 value: stores[0].properties.primaryEndpoints.queue }
  { name: 'EMERALD_READ_ENDPOINT'
 value: 'https://${prefix}-${suffix}-read.cognitiveservices.azure.com' }
  { name: 'EMERALD_RESUME_QUARANTINE'
 value: 'resume-quarantine' }
  { name: 'EMERALD_SUPPORT_QUARANTINE'
 value: 'support-quarantine' }
  { name: 'EMERALD_RELEASED_CONTAINER'
 value: 'support-released' }
  { name: 'EMERALD_QUEUE'
 value: 'resume-processing' }
]
resource web 'Microsoft.Web/sites@2023-12-01' = {
  name: '${prefix}-${suffix}-web'
  location: location
  kind: 'app,linux'
  identity: { type: 'SystemAssigned' }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    virtualNetworkSubnetId: subnetId
    siteConfig: {
      linuxFxVersion: 'PYTHON|3.13'
      alwaysOn: true
      appCommandLine: 'PYTHONPATH=/home/site/wwwroot/.python_packages/lib/site-packages python -m gunicorn -c gunicorn.azure.conf.py app:app'
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      scmIpSecurityRestrictionsUseMain: false
      scmIpSecurityRestrictionsDefaultAction: 'Deny'
      scmIpSecurityRestrictions: [{ name: 'operator'
 action: 'Allow'
 priority: 100
 ipAddress: '${operatorIp}/32' }]
      appSettings: concat(common, [{ name: 'SCM_DO_BUILD_DURING_DEPLOYMENT'
 value: 'false' }, { name: 'ENABLE_ORYX_BUILD'
 value: 'false' }])
    }
  }
  dependsOn: [vnet]
}
resource functions 'Microsoft.Web/sites@2023-12-01' = {
  name: '${prefix}-${suffix}-functions'
  location: location
  kind: 'functionapp,linux'
  identity: { type: 'SystemAssigned' }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    virtualNetworkSubnetId: subnetId
    siteConfig: {
      linuxFxVersion: 'Python|3.13'
      alwaysOn: true
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      scmIpSecurityRestrictionsUseMain: false
      scmIpSecurityRestrictionsDefaultAction: 'Deny'
      scmIpSecurityRestrictions: [{ name: 'operator'
 action: 'Allow'
 priority: 100
 ipAddress: '${operatorIp}/32' }]
      appSettings: concat(common, [
        { name: 'FUNCTIONS_WORKER_RUNTIME'
 value: 'python' }
        { name: 'FUNCTIONS_EXTENSION_VERSION'
 value: '~4' }
        { name: 'AzureWebJobsStorage__accountName'
 value: stores[1].name }
        { name: 'AzureWebJobsStorage__credential'
 value: 'managedidentity' }
        { name: 'ProcessingQueue__queueServiceUri'
 value: stores[0].properties.primaryEndpoints.queue }
        { name: 'ProcessingQueue__credential'
 value: 'managedidentity' }
        { name: 'SCM_DO_BUILD_DURING_DEPLOYMENT'
 value: 'false' }
        { name: 'ENABLE_ORYX_BUILD'
 value: 'false' }
      ], disabledTriggers)
    }
  }
  dependsOn: [vnet]
}
output webName string = web.name
output functionName string = functions.name
output webHost string = web.properties.defaultHostName
output webPrincipal string = web.identity.principalId
output functionPrincipal string = functions.identity.principalId
output appStorage string = stores[0].name
output hostStorage string = stores[1].name
output vaultName string = vault.name
output readName string = read.name
output subnet string = subnetId
