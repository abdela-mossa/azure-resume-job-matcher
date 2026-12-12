targetScope = 'resourceGroup'
param prefix string
param notificationEmail string
param webResourceId string
param functionsResourceId string
resource workspaces 'Microsoft.OperationalInsights/workspaces@2023-09-01' = [for (region,i) in ['westcentralus','westus2']: {
  name: '${prefix}-${i}-logs'
  location: region
  properties: { sku: { name: 'PerGB2018' }, retentionInDays: 30 }
}]
resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: '${prefix}-shared-insights'
  location: 'westus2'
  kind: 'web'
  properties: { Application_Type: 'web', WorkspaceResourceId: workspaces[1].id }
}
resource action 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: '${prefix}-ops'
  location: 'global'
  properties: {
    groupShortName: 'RSJMOps'
    enabled: true
    emailReceivers: [{ name: 'operator', emailAddress: notificationEmail, useCommonAlertSchema: true }]
  }
}
resource errors 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: '${prefix}-web-http-errors'
  location: 'global'
  properties: {
    description: 'Investigate HTTP 5xx; this notification does not activate regional recovery.'
    severity: 2
    enabled: true
    scopes: [webResourceId]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT5M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [{ name: 'Http5xx', metricName: 'Http5xx', metricNamespace: 'Microsoft.Web/sites', operator: 'GreaterThan', threshold: 5, timeAggregation: 'Total', criterionType: 'StaticThresholdCriterion' }]
    }
    actions: [{ actionGroupId: action.id }]
  }
}
resource functionErrors 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: '${prefix}-function-http-errors'
  location: 'global'
  properties: {
    description: 'Host HTTP failures; business failure stages are checked in application telemetry.'
    severity: 2
    enabled: true
    scopes: [functionsResourceId]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT5M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [{ name: 'Http5xx', metricName: 'Http5xx', metricNamespace: 'Microsoft.Web/sites', operator: 'GreaterThan', threshold: 5, timeAggregation: 'Total', criterionType: 'StaticThresholdCriterion' }]
    }
    actions: [{ actionGroupId: action.id }]
  }
}
output insightsId string = insights.id
output actionGroupId string = action.id
