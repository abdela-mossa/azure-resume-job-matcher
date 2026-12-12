targetScope = 'resourceGroup'
param prefix string
param databaseName string = 'emerald-rsjm'
param adminGroupName string
param adminGroupObjectId string
param operatorIp string
param wcusSubnetId string
param wus2SubnetId string
resource primary 'Microsoft.Sql/servers@2023-08-01' = {
  name: '${prefix}-sql-wcus'
  location: 'westcentralus'
  properties: {
    version: '12.0'
    minimalTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
    administrators: {
      administratorType: 'ActiveDirectory'
      principalType: 'Group'
      login: adminGroupName
      sid: adminGroupObjectId
      tenantId: tenant().tenantId
      azureADOnlyAuthentication: true
    }
  }
}
resource secondary 'Microsoft.Sql/servers@2023-08-01' = {
  name: '${prefix}-sql-wus2'
  location: 'westus2'
  properties: {
    version: '12.0'
    minimalTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
    administrators: {
      administratorType: 'ActiveDirectory'
      principalType: 'Group'
      login: adminGroupName
      sid: adminGroupObjectId
      tenantId: tenant().tenantId
      azureADOnlyAuthentication: true
    }
  }
}
resource database 'Microsoft.Sql/servers/databases@2023-08-01' = {
  parent: primary
  name: databaseName
  location: 'westcentralus'
  sku: { name: 'S0', tier: 'Standard' }
  properties: { requestedBackupStorageRedundancy: 'Geo' }
}
resource pit 'Microsoft.Sql/servers/databases/backupShortTermRetentionPolicies@2023-08-01' = {
  parent: database
  name: 'default'
  properties: { retentionDays: 7 }
}
resource pIp 'Microsoft.Sql/servers/firewallRules@2023-08-01' = {
  parent: primary
  name: 'operator'
  properties: { startIpAddress: operatorIp, endIpAddress: operatorIp }
}
resource sIp 'Microsoft.Sql/servers/firewallRules@2023-08-01' = {
  parent: secondary
  name: 'operator'
  properties: { startIpAddress: operatorIp, endIpAddress: operatorIp }
}
resource pSubnets 'Microsoft.Sql/servers/virtualNetworkRules@2023-08-01' = [for (id,i) in [wcusSubnetId,wus2SubnetId]: {
  parent: primary
  name: 'apps-${i}'
  properties: { virtualNetworkSubnetId: id, ignoreMissingVnetServiceEndpoint: false }
}]
resource sSubnets 'Microsoft.Sql/servers/virtualNetworkRules@2023-08-01' = [for (id,i) in [wcusSubnetId,wus2SubnetId]: {
  parent: secondary
  name: 'apps-${i}'
  properties: { virtualNetworkSubnetId: id, ignoreMissingVnetServiceEndpoint: false }
}]
resource failover 'Microsoft.Sql/servers/failoverGroups@2023-08-01' = {
  parent: primary
  name: '${prefix}-sql-fg'
  properties: {
    partnerServers: [{ id: secondary.id }]
    databases: [database.id]
    readWriteEndpoint: { failoverPolicy: 'Manual' }
    readOnlyEndpoint: { failoverPolicy: 'Disabled' }
  }
}
output listener string = '${failover.name}.database.windows.net'
output primaryName string = primary.name
output secondaryName string = secondary.name
