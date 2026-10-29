# Front Door Standard WAF pricing correction

Public Microsoft sources checked October 28, 2026. No subscription, calculator account, deployed resource or invoice was accessed. Owner-led implementation remains paused. This review changes operational wording only; it does not change the approved Standard tier, architecture, funding or historical export.

## Finding and estimate correction

The earlier Final6 alignment report incorrectly said Standard custom policy/rule charges were separate. Microsoft lists **no additional charge for a Standard custom WAF policy, custom rules or WAF-specific request processing**. Standard still bills its normal profile, requests and traffic. A WAF-blocked request incurs the ordinary Front Door request and response-traffic charges, although it is not forwarded to the origin. Managed WAF rule sets remain outside the approved Standard design.

The separate US$5/policy/month, US$1/custom-rule/month and US$0.60/million custom-rule requests on Microsoft's WAF pricing page belong to its **Front Door (classic)/CDN (classic)** section. They must not be added to modern `Standard_AzureFrontDoor`. A Retail Prices API row with `skuName=Standard` alone is insufficient: Classic records can also have that SKU label. Select the modern `productName=Azure Front Door`, correct meter, zone, currency and usage tier.

Consequently, **additional custom-WAF surcharge to add to this estimate is CA$0**. Preserve the October 27 Front Door historical line CA$50.43 and the dated CA$227.95 provisional planning total. Do not subtract the entire Front Door line: it already prices ordinary Front Door service. No revised overall quote is established here. If a separate working worksheet added Classic WAF charges following the incorrect alignment sentence, remove only those duplicate/inapplicable add-ons in a new reconciliation entry, preserving the historical export unchanged.

## Applicable meters and public CAD rates

The following are the public Retail Prices API's modern Standard **Zone 1 / North America**, Consumption, CAD rows retrieved October 28. Rates are public list prices, not a subscription quote; actual zone mix, duration, usage, applicable tax and credit eligibility still require owner confirmation. Edge location determines traffic/request zone, rather than the Canadian origin's region alone. Values below are the initial usage tier (`tierMinimumUnits=0`); higher-volume bands differ.

| Component | Public CAD rate | Meter ID or charging distinction |
|---|---:|---|
| Standard custom WAF policy | No additional charge | No separate Classic policy surcharge for this tier. |
| Standard custom WAF rules | No additional charge | No separate per-rule surcharge for this tier. |
| Standard WAF-specific request processing | No additional charge | Ordinary Standard Requests still applies. |
| Standard Base Fees | 49.5793 / month | `7e3eab72-0b95-5524-984a-d1697f73feee`; service bills deployed hours or partial hours. |
| Standard Requests | 0.0127 / 10,000 requests | `10455c17-0774-5e4c-be93-0f3c32b1beda`; initial band, first 250 million requests. |
| Standard Data Transfer Out | 0.1169 / GB | `79b4d346-f8f7-55fe-8375-5943ea4e697c`; edge to client, initial band. |
| Standard Data Transfer In | 0.0283 / GB | `a8fabff3-de14-5440-ba8d-3021353603b3`; edge to origin. |
| Origin to Front Door | No Front Door transfer charge | Azure-origin egress to Front Door is also free under the documented conditions. |

For illustration only, one full month, 5 GB to clients and 5 GB to origins gives CA$50.3053 **before ordinary requests and tax** at these public initial-band rates. Add `0.0127 × (Zone 1 requests / 10,000)` plus the appropriate rates for requests/traffic in other zones. This illustrates reconciliation; it does not infer or overwrite the historical export's request quantity, duration or rounding. Edge Actions and Premium CAPTCHA are not selected and are not new estimate items. WAF log ingestion and additional alerts are separate monitoring costs, covered by measured lifecycle forecasting and the existing CA$20 shared allowance.

## Planning and Architecture handoff

Please retain Front Door Standard with custom rate/IP rules. Replace any statement that modern Standard requires separate WAF policy/rule/custom-request fees with: **“Custom WAF policy, rules and WAF-specific processing have no additional charge in Front Door Standard; ordinary Front Door base, request and transfer charges still apply, including blocked requests.”** The earlier assumption that custom WAF was included was correct for the selected tier; the contrary alignment-report wording was an implementation-report error. No proposal/architecture source was edited. If source wording needs clarification, Planning & Architecture owns that coordinated revision.

Keep CA$283.31 funding, CA$227.95 dated provisional estimate, CA$20 shared allowance, CA$240 inclusive lifecycle trigger, CA$43.31 reserve, unexpected-only contingency, 30-day maximum and credit expiry unchanged. Subscription-specific tax/credit treatment, East US extraction quantity and priced temporary restore resources remain separate owner checks.

## Sources and reproducibility

- [Microsoft Front Door tier pricing comparison](https://learn.microsoft.com/en-us/azure/frontdoor/understanding-pricing): comparison table and Standard custom-WAF example distinguish zero additional WAF charges from Classic. Its example prices are illustrative.
- [Microsoft Front Door billing](https://learn.microsoft.com/en-us/azure/frontdoor/billing): normal billable components, hourly base charging, zone selection and blocked-request billing.
- [Microsoft Front Door price page](https://azure.microsoft.com/en-us/pricing/details/frontdoor/): Standard request/traffic price structure.
- [Microsoft WAF price page](https://azure.microsoft.com/en-us/pricing/details/web-application-firewall/): the separately priced policy/rule/request rows are under the Classic heading.
- [Microsoft public Retail Prices API query](https://prices.azure.com/api/retail/prices?currencyCode=%27CAD%27&%24filter=serviceName%20eq%20%27Azure%20Front%20Door%20Service%27%20and%20productName%20eq%20%27Azure%20Front%20Door%27%20and%20skuName%20eq%20%27Standard%27%20and%20armRegionName%20eq%20%27Zone%201%27%20and%20priceType%20eq%20%27Consumption%27): exact CAD meter rows, units, thresholds and effective dates. A local public-data research snapshot is saved at `.artifacts/frontdoor-standard-cad-public-prices.json`; it is not private portal evidence.
