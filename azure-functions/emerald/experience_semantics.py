"""Source-bound functional experience evidence; no generic title/job equivalence."""
import re
from .evidence_language import functional_hit,contains
RULES={
 'social work':[{'actions_any':['care'],'objects_any':['psychosocial assessment','crisis intervention','caseload','discharge','counselling','case management','care plans','intake assessments','patients','clients']}],
 'clinical social work':[{'actions_any':['care'],'objects_any':['psychosocial assessment','crisis intervention','counselling','care plans','intake assessments'],'context_any':['patients','inpatients','mental health','addiction','clinical','hospital']}],
 'crisis-response social work':[{'actions_any':['care'],'objects_any':['crisis intervention','crisis response']}],
 'acute-care social work':[{'actions_any':['care'],'objects_any':['patients','inpatients','discharge','psychosocial assessment'],'context_any':['hospital','ICU','emergency department','acute-care','inpatient']}],
 'mental health and addictions':[{'actions_any':['care'],'objects_any':['counselling','caseload','case management','assessments'],'context_any':['substance use','addiction','mental health']}],
 'technical support':[{'actions_any':['troubleshoot','operate'],'objects_any':['server','servers','network','networking','infrastructure','systems','cloud','customer support cases','user tickets','user accounts']}],
 'data analysis':[{'actions_any':['analyze'],'objects_any':['data','datasets','SQL queries','schemas','trends','findings']}],
 'data visualization':[{'actions_any':['build','design','write'],'objects_any':['visualization','visualizations','dashboards','charts']}, {'actions_any':['build','design','write'],'objects_any':['reports'],'context_any':['Power BI','Metabase','Tableau','IBM Cognos']}],
 'data engineering':[{'actions_any':['build','operate','ingest'],'objects_any':['ETL','ELT','data pipelines','data ingestion pipelines']}],
 'machine learning':[{'actions_any':['build','design','test','apply'],'objects_any':['machine learning','predictive models','deep learning models','neural networks']}],
 'software engineering':[{'actions_any':['build','design'],'objects_any':['software applications','backend applications','backend services','web applications','APIs','document analysis application']}],
 'cloud engineering':[{'actions_any':['build','design','operate','configure','troubleshoot'],'objects_any':['cloud infrastructure','cloud architecture','cloud applications','application','applications','servers','resources','systems','Kubernetes clusters'],'context_any':['Azure','AWS','GCP','cloud','Kubernetes']}],
 'systems administration':[{'actions_any':['operate','configure'],'objects_any':['servers','operating systems','Microsoft 365','SharePoint','Windows Server','Intune']}],
 'network engineering':[{'actions_any':['configure','operate','design'],'objects_any':['networks','firewalls','VPN','routing','switches','VLAN']}],
 'financial analysis':[{'actions_any':['analyze','write'],'objects_any':['financial statements','financial reporting','financial models','account reconciliation']}],
 'accounting':[{'actions_any':['operate','write'],'objects_any':['general ledger','month-end close','accounts payable','accounts receivable','tax accounting','financial statements']}],
 'human resources':[{'actions_any':['operate','write'],'objects_any':['HRIS','employee records','recruitment','payroll','human resources']}],
 'security engineering':[{'actions_any':['respond','analyze','configure'],'objects_any':['security incidents','vulnerabilities','SIEM','EDR','threat intelligence']}]
}
CUES={
 'social work':r'\bsocial[ -]work(?:er)?\b',
 'clinical social work':r'\b(?:clinical|post.graduate related clinical)\b',
 'crisis-response social work':r'\b(?:crisis[/-](?:response|high)|crisis.response|high.demand social)\b',
 'acute-care social work':r'\b(?:acute[ -]care|hospital setting)\b',
 'technical support':r'\b(?:technical support|infrastructure support|systems engineering|cloud operations|customer support|IT help desk|service desk)\b',
 'mental health and addictions':r'\baddictions?\b.*\bmental[ -]health\b|\bmental[ -]health\b.*\baddictions?\b',
 'data analysis':r'\b(?:data analysis|data analyst|analytics|analytical|business intelligence|BI)\b',
 'data visualization':r'\b(?:visualization|visualisation|dashboards?)\b',
 'data engineering':r'\b(?:data engineering|ETL|ELT|data pipelines|data management|data verification)\b',
 'machine learning':r'\b(?:machine learning|ML|deep learning)\b',
 'software engineering':r'\b(?:software development|software engineering|application development|software/data/integration engineering|full.stack integration)\b',
 'cloud engineering':r'\b(?:cloud|DevOps)\b',
 'systems administration':r'\b(?:systems administration|OS.system|Microsoft 365|desktop engineering|EUC|server administration)\b',
 'network engineering':r'\b(?:network administration|networking|network architecture)\b',
 'financial analysis':r'\bfinancial analysis\b',
 'accounting':r'\b(?:accounting|AP/AR|tax)\b',
 'human resources':r'\b(?:HR coordinator|human resources|HR experience|HR/administrative)\b',
 'security engineering':r'\b(?:application security|product security|security engineering|vulnerability)\b'}
# These qualifiers may not be discarded when admitting functional evidence.
SCOPES=['P&C','insurance','banking','capital markets','post-secondary','manufacturing','healthcare','federal','DoD','executive','CxO','production','Databricks','Apama','Oracle','Windows','Linux','AWS','Azure','GCP','Python','SQL','GitLab','Terraform','PowerShell']

def noun_visualization_claim(value):
 from .evidence_language import clean
 if not clean(value) or re.search(r'\b(viewed|watched|observed|attended|course|tutorial)\b',value,re.I):return False
 return bool(re.match(r'^(?:reports?\s+and\s+)?visuali[sz]ations?\b.*\busing\b',value,re.I) or re.match(r'^(?:reports?|dashboards?|charts?)\b.*\busing\b.*(?:Power BI|Tableau|Metabase|IBM Cognos)',value,re.I))

def performed(record):
 if record.get('academic'):return set()
 duties=record.get('duties',[]);out=set()
 for key,rules in RULES.items():
  context=duties+([record['title']] if record.get('title') else [])
  if key.endswith('social work') and not any(contains(v,'social worker') or contains(v,'social work') for v in context):continue
  # Context may come from the same dated role header; never another job.
  if any(functional_hit(d,dict(r,context_any=[]),context) and (not r.get('context_any') or any(contains(v,p) for p in r['context_any'] for v in context)) for r in rules for d in duties):out.add(key)
 if any(noun_visualization_claim(d) for d in duties):out.add('data visualization')
 return out

def satisfies(phrase,record,capabilities=None,source_scope=None):
 wanted=[key for key,cue in CUES.items() if re.search(cue,phrase,re.I)]
 if not wanted:return False
 caps=performed(record) if capabilities is None else capabilities
 # Explicit OR alternatives may satisfy one; conjunction/default requires each
 # detected domain. Same-role evidence only, never skills borrowed from elsewhere.
 if re.search(r'\bor\b',phrase,re.I):okay=bool(set(wanted)&caps)
 else:okay=set(wanted)<=caps
 if not okay:return False
 duties=record.get('duties',[])
 context=duties+([record['title']] if record.get('title') else [])
 if re.search(r'\burban\b',phrase,re.I) and not any(contains(v,'urban') for v in context):return False
 if re.search(r'\b(?:fast.paced|high.demand)\b',phrase,re.I) and not any(re.search(r'\b(?:fast.paced|high.demand|emergency department|ICU|crisis|on.call)\b',v,re.I) for v in context):return False
 for qualifier in SCOPES:
  relevant=contains(phrase,qualifier) or (qualifier in ('P&C','insurance','banking','capital markets','post-secondary','manufacturing','healthcare','federal','DoD','executive','CxO','production') and source_scope and contains(source_scope,qualifier))
  if relevant and qualifier=='post-secondary' and source_scope and re.search(r'post-secondary\s*(?:/|or)\s*administrative',source_scope,re.I):
   if 'data analysis' in caps and any(re.search(r'\b(?:operational|administrative|internal)\b',d,re.I) for d in duties):continue
  if relevant and not any(contains(d,qualifier) for d in duties):return False
 return True


def derive_rule(job,allow_explicit_equivalent=False):
 """A vague 'relevant experience' gets its domain from the recorded job title,
 while candidate months still require performed dated duties, never a title alone.
 """
 if not allow_explicit_equivalent and not re.search(r'\b(?:relevant|related|technical)\s+experience\b',str(job.get('experience_level') or ''),re.I):return None
 title=job.get('title') or '';domains=[]
 for domain,cue in CUES.items():
  if re.search(cue,title,re.I):domains.append(domain)
 if not domains and re.search(r'\bdata analyst\b',title,re.I):domains=['data analysis']
 if not domains and re.search(r'\b(?:system administrator|systems administrator)\b',title,re.I):domains=['systems administration']
 if not domains:return None
 return {'reviewed':True,'accepted_title_phrases':[],'duty_rules':[{'phrase':d,'context_all':[]} for d in domains]}
