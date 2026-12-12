targetScope = 'resourceGroup'
param prefix string
param wcusHost string
param wus2Host string
resource profile 'Microsoft.Cdn/profiles@2024-02-01' = {
  name: '${prefix}-edge'
  location: 'global'
  sku: { name: 'Standard_AzureFrontDoor' }
}
resource endpoint 'Microsoft.Cdn/profiles/afdEndpoints@2024-02-01' = {
  parent: profile
  name: '${prefix}-public'
  location: 'global'
  properties: { enabledState: 'Enabled' }
}
resource group 'Microsoft.Cdn/profiles/originGroups@2024-02-01' = {
  parent: profile
  name: 'serving-web'
  properties: {
    loadBalancingSettings: { sampleSize: 4
 successfulSamplesRequired: 3
 additionalLatencyInMilliseconds: 50 }
    healthProbeSettings: { probePath: '/health/ready'
 probeProtocol: 'Https'
 probeRequestType: 'HEAD'
 probeIntervalInSeconds: 30 }
  }
}
resource wcus 'Microsoft.Cdn/profiles/originGroups/origins@2024-02-01' = {
  parent: group
  name: 'wcus-web'
  properties: { hostName: wcusHost
 originHostHeader: wcusHost
 httpPort: 80
 httpsPort: 443
 priority: 1
 weight: 1000
 enabledState: 'Enabled'
 enforceCertificateNameCheck: true }
}
resource wus2 'Microsoft.Cdn/profiles/originGroups/origins@2024-02-01' = {
  parent: group
  name: 'wus2-web'
  properties: { hostName: wus2Host
 originHostHeader: wus2Host
 httpPort: 80
 httpsPort: 443
 priority: 2
 weight: 1000
 enabledState: 'Disabled'
 enforceCertificateNameCheck: true }
}
resource route 'Microsoft.Cdn/profiles/afdEndpoints/routes@2024-02-01' = {
  parent: endpoint
  name: 'public-web'
  properties: { originGroup: { id: group.id }
 supportedProtocols: ['Https']
 patternsToMatch: ['/*']
 forwardingProtocol: 'HttpsOnly'
 httpsRedirect: 'Enabled'
 linkToDefaultDomain: 'Enabled'
 enabledState: 'Disabled' }
}
resource waf 'Microsoft.Network/frontdoorWebApplicationFirewallPolicies@2024-02-01' = {
  name: '${prefix}waf'
  location: 'global'
  sku: { name: 'Standard_AzureFrontDoor' }
  properties: {
    policySettings: { enabledState: 'Enabled'
 mode: 'Prevention' }
    customRules: { rules: [{ name: 'RequestRate'
 priority: 100
 ruleType: 'RateLimitRule'
 rateLimitDurationInMinutes: 1
 rateLimitThreshold: 300
 action: 'Block'
 matchConditions: [{ matchVariable: 'RequestUri'
 operator: 'Contains'
 matchValue: ['/'] }] }] }
  }
}
resource association 'Microsoft.Cdn/profiles/securityPolicies@2024-02-01' = {
  parent: profile
  name: 'public-waf'
  properties: { parameters: { type: 'WebApplicationFirewall'
 wafPolicy: { id: waf.id }
 associations: [{ domains: [{ id: endpoint.id }]
 patternsToMatch: ['/*'] }] } }
}
output publicHost string = endpoint.properties.hostName
output frontDoorId string = profile.properties.frontDoorId
