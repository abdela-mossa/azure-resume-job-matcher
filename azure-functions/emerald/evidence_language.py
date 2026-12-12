"""Reviewed lexical equivalence and performed-duty evidence, not AI inference.

No occupation, resume identity or score appears here. Related products stay
distinct. Compiled patterns are cached; private resume text is never cached.
"""
import re,unicodedata

GROUPS={
 'active directory':['AD','on-premises active directory'],
 'nbasw':['New Brunswick Association of Social Workers'],
 'acsw':['Alberta College of Social Workers'],
 'nscsw':['NS College of Social Workers','Nova Scotia College of Social Workers'],
 'ocswssw':['Ontario College of Social Workers and Social Service Workers'],
 'psychosocial assessment':['psychosocial assessments'],
 'counselling':['counseling'], 'crisis intervention':['crisis response'],
 'trauma-informed care':['trauma informed care','trauma-informed approaches','trauma informed approaches'],
 'discharge planning':['discharge plans'],
 'clinical documentation':['clinical record documentation'],
 'complex discharge':['complex discharge planning','complex discharges'],
 'transitions':['care transitions','transition planning'],
 'harm reduction':['harm-reduction'],
 'group facilitation':['facilitating groups'],
 "driver's licence":["driver’s licence","driver�s licence","driver's license","driver’s license"],
 'root cause analysis':['root-cause analysis','RCA'],
 'analytical ability':['analytical thinking'], 'problem-solving':['problem solving'],
 'power bi':['powerbi','microsoft power bi','ms power bi'], 'statistics':['statistical knowledge'],
 'statistical modeling':['statistical modelling'], 'organization':['organisation','organized','organised'], 'communication':['communications'], 'visualization':['visualizations','visualisation','visualisations'],
 'sql':['structured query language'], 'etl':['extract transform load','extract-transform-load','extract, transform, load','extract transform and load','extract, transform and load'],
 'elt':['extract load transform','extract-load-transform','extract, load, transform'],
 'aws':['amazon web services'], 'azure':['microsoft azure'], 'gcp':['google cloud','google cloud platform'],
 'azure data factory':['adf'], 'azure virtual desktop':['avd'], 'entra id':['microsoft entra id','azure active directory','azure ad'],
 'infrastructure as code':['iac'], 'role-based access control':['rbac','role based access control'], 'single sign-on':['sso','single sign on'],
 'version control':['source control'], 'pull requests':['pull request','prs'],
 'machine learning':['ml'], 'natural language processing':['nlp'], 'generative ai':['generative artificial intelligence','genai','gen ai'],
 'artificial intelligence':['ai'], 'apache spark':['spark'], 'scikit-learn':['scikit learn','sklearn'],
 'microsoft excel':['ms excel','excel'], 'microsoft office':['ms office'], 'microsoft 365':['m365'], 'office 365':['o365'],
 'teamwork':['team working','collaboration','collaborative'],
 'attention to detail':['detail oriented','detail-oriented','meticulousness'],
 'data visualization':['data visualisation','data visualizations','data visualisations'],
 'data modeling':['data modelling'], 'dimensional modeling':['dimensional modelling'],
 'data warehousing':['data warehouse','data warehouses'], 'data pipelines':['data pipeline','data processing pipelines','data processing pipeline'],
 'relational databases':['relational database'], 'nosql databases':['nosql database'],
 'data ingestion pipelines':['data ingestion pipeline','ingestion pipelines','ingestion pipeline'],
 'backend applications':['back-end applications','backend apps','server-side applications','server side applications','server-side apps'],
 'backend services':['back-end services','server-side services','server side services','backend service','server-side service'],
 'software applications':['software application','software apps'], 'dashboards':['dashboard'], 'charts':['chart'], 'runbooks':['runbook'],
 'technical documentation':['technical documents'], 'test plans':['test plan'], 'test scripts':['test script'],
 'incident response':['security incident response'], 'apis':['api'], 'rest apis':['rest api','restful api','restful apis'],
 'rag':['retrieval augmented generation','retrieval-augmented generation'], 'llms':['llm','large language models','large language model'],
 'object-oriented programming':['object oriented programming','oop'],
 'ci/cd':['continuous integration and continuous delivery','continuous integration and continuous deployment','continuous integration/continuous delivery']}
ALIASES={v:k for k,vs in GROUPS.items() for v in [k,*vs]}
def plain(value):return ' '.join(unicodedata.normalize('NFKC',value).casefold().replace('’',"'").split())
LOOKUP={plain(k):v for k,v in ALIASES.items()}
TOKEN=r'(?<![\w+#.])(?:'+ '|'.join(re.escape(k).replace(r'\ ',r'\s+') for k in sorted(LOOKUP,key=lambda x:(-len(x),x)))+r')(?![\w+#]|\.\w)'
EQUIVALENTS=re.compile(TOKEN,re.I)
def normalize(value):
    value=plain(value)
    return EQUIVALENTS.sub(lambda m:m[0] if plain(m[0])=='ad' and re.match(r'\s+hoc\b',value[m.end():]) else LOOKUP[plain(m[0])],value)
def contains(text,phrase):
    a=normalize(text);b=normalize(phrase)
    return bool(b and re.search(r'(?<![\w+#.])'+re.escape(b)+r'(?![\w+#]|\.\w)',a))

ACTIONS={
 'build':{'build','built','building','develop','developed','developing','create','created','creating','implement','implemented','implementing','construct','constructed','engineered'},
 'operate':{'operate','operated','operating','maintain','maintained','maintaining','administer','administered','administering','support','supported','supporting','orchestrate','orchestrated'},
 'design':{'design','designed','designing','architect','architected'},
 'write':{'write','wrote','written','author','authored','draft','drafted','document','documented','prepare','prepared'},
 'analyze':{'analyze','analyzed','analysed','analyzing','analysing','analyse','investigate','investigated','queried','interpreted','identified'},
 'test':{'test','tested','testing','verify','verified','validate','validated','validating'},
 'respond':{'respond','responded','contain','contained','remediate','remediated'},
 'care':{'provide','provided','providing','deliver','delivered','delivering','complete','completed','conduct','conducted','facilitate','facilitated','coordinate','coordinated','carry','carried','counsel','counselled','counseled','support','supported','arrange','arranged'},
 'troubleshoot':{'troubleshoot','troubleshooting','troubleshot','resolve','resolved','diagnose','diagnosed','debug','debugged','triage','triaging','triaged','monitor','monitored','monitoring'},
 'optimize':{'optimize','optimized','optimise','optimised','tune','tuned'},
 'configure':{'configure','configured','configuring'},
 'apply':{'apply','applied','applying'},
 'collaborate':{'collaborate','collaborated','collaborating'},
 'communicate':{'communicate','communicated','present','presented','explain','explained','translate','translated'},
 'ingest':{'ingest','ingested','ingesting','import','imported'}}
def clean(value):
    return isinstance(value,str) and not re.search(r'\b(no|not|without|never|teach|taught|teaching|lectured|instructed|studied|coursework|learning to|learned to|interested in|delivered a course|trained students|trained staff|training on)\b',negation_view(value),re.I)

def negation_view(value):
    # These negate a bad outcome, not the capability. Preserve all other
    # negatives, including a second negative in the same sentence.
    return re.sub(r'\b(?:not only|without (?:data loss|downtime|errors)|no (?:data loss|downtime|errors))\b','',value,flags=re.I)

def functional_hit(value,rule,context=()):
    if not clean(value):return False
    words=set(re.findall(r'[a-z]+',normalize(value)))
    if not any(words & ACTIONS.get(action,{action}) for action in rule['actions_any']):return False
    if not any(contains(value,obj) for obj in rule['objects_any']):return False
    all_context=list(context) or [value]
    if not all(any(contains(v,p) for v in all_context if clean(v)) for p in rule.get('context_all',[])):return False
    if rule.get('context_any') and not any(contains(value,p) for p in rule['context_any']):return False
    return True

# Only explicit performed capabilities. Viewing a chart, importing a software
# library, or a title alone does not satisfy these predicates.
CAPABILITIES={
 'clinical documentation':{'actions_any':['write','operate'],'objects_any':['assessments','care plans','clinical records','documentation','client contacts'],'context_any':['clinical','medical record','ACSW','college standards','risk assessment']},
 'community collaboration':{'actions_any':['care','collaborate'],'objects_any':['community agencies','community partners','community referrals']},
 'team practice':{'actions_any':['care','collaborate'],'objects_any':['interdisciplinary team','interdisciplinary rounds','multidisciplinary team','teams']},
 'case management':{'actions_any':['care'],'objects_any':['caseload','case coordination','care coordination','case management']},
 'technical customer support':{'actions_any':['troubleshoot','operate'],'objects_any':['customer support cases','customer issues','customers'],'context_any':['server','Linux','cloud','technical','network']},
 'analytical troubleshooting':{'actions_any':['troubleshoot'],'objects_any':['server','servers','network','infrastructure','systems','application','performance','issues']},
 'analytical ability':{'actions_any':['analyze'],'objects_any':['data','datasets','findings','trends']},
 'analysis':{'actions_any':['analyze'],'objects_any':['data','datasets','findings','trends']},
 'critical thinking':{'actions_any':['test'],'objects_any':['models','results','findings']},
 'predictive modeling':{'actions_any':['build','apply'],'objects_any':['predictive models','predictive analysis','machine learning']},
 'attention to detail':{'actions_any':['test'],'objects_any':['data','datasets','source records']},
 'data quality':{'actions_any':['test'],'objects_any':['data','datasets','source records']},
 'data integration':{'actions_any':['build','operate','ingest'],'objects_any':['ETL','data pipelines','data ingestion pipelines'],'context_all':['data']},
 'teamwork':{'actions_any':['collaborate'],'objects_any':['teams','colleagues','cross-functional']},
 'documentation':{'actions_any':['write'],'objects_any':['technical documentation','technical concepts','runbooks']},
 'validation':{'actions_any':['test'],'objects_any':['data','datasets','models','source records']},
 'analytics using robust data assets':{'actions_any':['analyze'],'objects_any':['datasets'],'context_all':['data']},
 'accuracy':{'actions_any':['test'],'objects_any':['data','datasets','source records']},
 'visualization':{'actions_any':['build','design','write'],'objects_any':['visualizations','dashboards','charts']},
 'trend analysis':{'actions_any':['analyze'],'objects_any':['trends']},
 'data modeling':{'actions_any':['build','design'],'objects_any':['data models','database schemas']},
 'statistics':{'actions_any':['analyze','apply'],'objects_any':['statistical analysis','statistical modeling','regression','hypothesis testing']},
 'communication':{'actions_any':['communicate'],'objects_any':['findings','insights','concepts','stakeholders']},
 'collaboration':{'actions_any':['collaborate'],'objects_any':['teams','colleagues','cross-functional']},
 'data visualization':{'actions_any':['build','write'],'objects_any':['dashboards','data visualization','charts']},
 'data pipelines':{'actions_any':['build','operate'],'objects_any':['etl','elt','data ingestion pipelines'],'context_all':['sql']},
 'data ingestion pipelines':{'actions_any':['build','operate'],'objects_any':['etl','elt','data ingestion pipelines'],'context_all':['sql']},
 'sql development':{'actions_any':['build','write'],'objects_any':['SQL queries','stored procedures'],'context_all':['SQL']},
 'query optimization':{'actions_any':['optimize'],'objects_any':['SQL queries','database queries','query performance']},
 'data ingestion':{'actions_any':['ingest'],'objects_any':['data','datasets','records']},
 'technical documentation':{'actions_any':['write'],'objects_any':['technical documentation','runbooks','technical specifications']}}

def supported_capabilities(records,wanted):
    found=[]
    for code,rule in CAPABILITIES.items():
        if code not in wanted:continue
        for record in records:
            for duty in record.get('duties',[]):
                if functional_hit(duty,rule,record.get('duties',[])):
                    found.append({'skill':code,'wording':duty[:500],'kind':'performed_duty','excerpted':len(duty)>500})
                    break
            if found and found[-1]['skill']==code:break
    from .experience_semantics import noun_visualization_claim
    for record in records:
        if record.get('academic'):continue
        for duty in record.get('duties',[]):
            if noun_visualization_claim(duty):
                for code in ('visualization','data visualization'):
                    if code in wanted and code not in {x['skill'] for x in found}:found.append({'skill':code,'wording':duty[:500],'kind':'asserted_employment_duty','excerpted':len(duty)>500})
    # A positively asserted pipeline stage is still work evidence when written
    # as a noun. It must refer to data validation, not model accuracy percentages.
    for record in records:
        if record.get('academic'):continue
        for duty in record.get('duties',[]):
            if clean(duty) and re.search(r'\bdata\b.*\bvalidation\b|\bvalidation\b.*\bdata\b',duty,re.I):
                for code in ('accuracy','attention to detail','data quality','validation'):
                    if code in wanted and code not in {x['skill'] for x in found}:found.append({'skill':code,'wording':duty[:500],'kind':'asserted_employment_duty','excerpted':len(duty)>500})
    return found
