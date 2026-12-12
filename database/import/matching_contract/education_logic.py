"""Shared conservative education requirements and evidence. No candidate-specific rules."""
import re
FIELDS={
 'social work':r'\b(?:social work|BSW|MSW|B\.?S\.?W\.?|M\.?S\.?W\.?)\b',
 'computer science':r'\b(?:computer science|computing|CS|C\.S\.)\b',
 'information technology':r'\b(?:information technology|computer technology|IT)\b',
 'information systems':r'\b(?:information systems|MIS)\b',
 'software engineering':r'\bsoftware engineering\b',
 'computer engineering':r'\bcomputer engineering\b',
 'electrical engineering':r'\belectrical engineering\b',
 'engineering':r'\bengineering\b',
 'mathematics':r'\b(?:mathematics|applied mathematics|maths?)\b',
 'statistics':r'\b(?:statistics|biostatistics)\b',
 'data science':r'\bdata science\b',
 'data analytics':r'\bdata analytics\b',
 'artificial intelligence':r'\b(?:artificial intelligence|AI|machine learning|ML)\b',
 'accounting':r'\baccounting\b', 'finance':r'\b(?:finance|financial)\b',
 'economics':r'\beconomics\b','business':r'\bbusiness\b',
 'human resources':r'\b(?:human resources|HR)\b','public administration':r'\bpublic administration\b',
 'healthcare':r'\b(?:healthcare|public health|health economics|biomedical informatics)\b',
 'robotics':r'\brobotics\b'}
RELATED=[{'computer science','information technology','information systems','software engineering','computer engineering','data science','data analytics','artificial intelligence'}, {'engineering','electrical engineering','computer engineering','software engineering','robotics'}, {'business','finance','accounting','economics'}, {'mathematics','statistics','data analytics','data science'}]
LEVELS={'doctorate':r'\b(?:ph\.?d\.?|doctorate|doctoral|doctor of philosophy)\b','master':r"\b(?:master(?:['’�]s)?|msc|m\.sc\.?|ms|msw|m\.s\.w\.?)\b",'bachelor':r"\b(?:bachelor(?:['’�]s)?|bsc|b\.sc\.?|bs|ba|bsw|b\.s\.w\.?)\b",'associate degree':r"\bassociate(?:['’�]s)?\b",'postgraduate diploma':r'\bpost[ -]?graduate diploma\b','postgraduate certificate':r'\b(?:post[ -]?graduate|graduate) certificate\b','diploma':r'\b(?:diploma|CEGEP)\b','certificate':r'\bcertificate\b','secondary school':r'\b(?:high[ -]school|secondary school|GED)\b'}

def field_names(text):
 names=[key for key,rx in FIELDS.items() if re.search(rx,text,re.I)]
 # The generic engineering label is not an additional degree/subject.
 if any(k in names for k in ('software engineering','electrical engineering','computer engineering')):names=[n for n in names if n!='engineering']
 return names

def level_names(text):
 found=[k for k,rx in LEVELS.items() if re.search(rx,text,re.I)]
 if 'secondary school' in found:found=[k for k in found if k!='diploma']
 if 'postgraduate diploma' in found:found=[k for k in found if k!='diploma']
 if 'postgraduate certificate' in found:found=[k for k in found if k!='certificate']
 return found

def credential_evidence(block,level,basis,as_of):
    current=basis=='owner_current_month_near_completion'
    result={'qualification':level,'fields':field_names(block),'status':'near_completion' if current else 'completed','basis':basis,'externally_verified':False,'as_of':as_of}
    years=[int(y) for y in re.findall(r'\b((?:19|20)\d{2})\b',block)]
    if years and not current:
        # Year-only graduation is bounded at December, rather than inventing
        # January and crediting unverifiable pre-graduation work.
        result['completion_month']=max(years)*12+11
    return result

def additional_in_progress(chunks,as_of):
 out=[]
 for kind,text in chunks:
  if kind!='education':continue
  lines=text.splitlines();starts=[i for i,l in enumerate(lines) if level_names(l)]
  for pos,i in enumerate(starts):
   end=starts[pos+1] if pos+1<len(starts) else len(lines);block='\n'.join(lines[i:end])
   ongoing=bool(re.search(r'\b(in progress|expected|pursuing|enrolled|candidate|currently completing)\b',block,re.I))
   rejected=bool(re.search(r'\b(incomplete|withdrawn|not completed|never completed)\b',block,re.I))
   if ongoing or rejected:
    for level in level_names(lines[i]):out.append({'qualification':level,'fields':field_names(block),'status':'not_completed' if rejected else 'in_progress','basis':'explicit_ongoing_statement','externally_verified':False,'as_of':as_of})
 return out

def requirement_from_source(job):
 explicit=job.get('education_rule')
 if explicit is not None:return explicit
 raw=job.get('education_source_text')
 if not isinstance(raw,str) or not raw.strip() or re.fullmatch(r'\s*(?:not stated|unknown|n/a|none)\.?\s*',raw,re.I):return None
 source=raw.strip();first=source.split(';')[0]
 if re.search(r'\b(?:preferred|desired|an asset)\b',first,re.I) and not re.search(r'\b(?:required|minimum|must)\b',first,re.I):return None
 base=re.split(r';|\b(?:preferred|desired)\b',source,maxsplit=1,flags=re.I)[0]
 levels=level_names(base)
 if not levels and re.search(r'\bpost[ -]?secondary\b',base,re.I):levels=['certificate','diploma','associate degree','bachelor','master','doctorate']
 if re.search(r'\bdegree\b',base,re.I) and not any(x in levels for x in ('associate degree','bachelor','master','doctorate')):levels=list(dict.fromkeys([*levels,'associate degree','bachelor','master','doctorate']))
 if not levels:return None
 equiv=bool(re.search(r'\b(?:equivalent|comparable|combination)\b.*\b(?:experience|work)\b|\bexperience alternative\b',base,re.I))
 months=None
 if equiv:
  context=source+'; '+str(job.get('experience_level') or '')
  m=re.search(r'(\d+(?:\.\d+)?)\s*(?:years?|yrs?)\s+(?:(?:of\s+)?(?:relevant\s+)?(?:work\s+)?experience\s+)?(?:can replace|(?:instead|in lieu) of|instead of degree)',context,re.I)
  if m:
   from decimal import Decimal
   value=Decimal(m[1])*12
   if value==value.to_integral_value() and 0<=value<=1200:months=int(value)
 fields=field_names(base)
 if not fields and re.search(r'\b(?:related|relevant)\s+(?:technical\s+)?field\b',base,re.I):fields=['unspecified relevant field']
 if not fields and re.search(r'\btechnical\s+(?:degree|diploma|education)\b',base,re.I):fields=['technical']
 return {'version':'education-source-2026-12-04','levels':levels,'fields':fields,'allow_related_fields':bool(re.search(r'\b(?:related|technical field|technical discipline)\b',base,re.I)),'explicit_completion_required':bool(re.search(r'\b(?:completed|graduated|awarded)\b',base,re.I)),'equivalent_experience':{'accepted':equiv,'minimum_months':months},'source_text':raw}

def requirement_state(job):
 rule=requirement_from_source(job)
 if rule is not None:return 'specified',rule
 minimum=job.get('education_requirement')
 if minimum:return 'legacy',None
 raw=job.get('education_source_text')
 if raw is None or not str(raw).strip() or re.fullmatch(r'\s*(?:not stated|none|no education requirement(?: stated)?|not required)\.?\s*',str(raw),re.I):return 'none',None
 first=str(raw).split(';')[0]
 if re.search(r'\b(?:preferred|desired|an asset)\b',first,re.I) and not re.search(r'\b(?:required|minimum|must)\b',first,re.I):return 'none',None
 return 'unclear',None

def validate_rule(rule,policy):
 if not isinstance(rule,dict) or not isinstance(rule.get('levels'),list) or not rule['levels'] or any(x not in policy.education for x in rule['levels']):
  from .errors import Invalid
  raise Invalid('Invalid education rule')
 if not isinstance(rule.get('fields',[]),list) or any(not isinstance(x,str) or not x.strip() for x in rule.get('fields',[])):
  from .errors import Invalid
  raise Invalid('Invalid education fields')
 alternate=rule.get('equivalent_experience') or {}
 if not isinstance(alternate,dict) or type(alternate.get('accepted',False)) is not bool or (alternate.get('minimum_months') is not None and (type(alternate['minimum_months']) is not int or not 0<=alternate['minimum_months']<=1200)):
  from .errors import Invalid
  raise Invalid('Invalid equivalent-experience rule')
 return rule

def field_meets(actual,wanted,allow_related):
 if not wanted:return True
 if set(actual)&set(wanted):return True
 if 'technical' in wanted and set(actual)&set().union(*RELATED[:2]):return True
 return bool(allow_related and any(set(actual)&group and set(wanted)&group for group in RELATED))

def level_meets(actual,minimum,policy):
 # A minimum general secondary-school qualification is met by a completed
 # university degree; this does not substitute CS for an accounting degree,
 # nor an arbitrary certificate for a required vocational diploma.
 if minimum=='secondary school' and actual in ('associate degree','bachelor','master','doctorate'):return True
 return actual in policy.education[minimum]

def evaluate(profile,job,policy):
 state,rule=requirement_state(job)
 if state=='none':return {'score':100,'path':'no_requirement','reason':'No education requirement stated','rule':None}
 if state=='legacy':return None
 if state=='unclear':return {'score':0,'path':'unclear','reason':'Education requirement unclear; original posting wording could not be safely interpreted','rule':None}
 validate_rule(rule,policy)
 wanted=rule.get('fields',[]);facts=profile.get('qualifications') or []
 if not facts:
  # Compatibility with historical/manual profiles: do not invent a field.
  facts=[{'qualification':x,'fields':[],'status':'completed'} for x in profile.get('education') or []]
  facts +=[{'qualification':x,'fields':[],'status':'near_completion'} for x in profile.get('education_near_completion') or []]
 for fact in facts:
  status=fact.get('status');level=fact.get('qualification')
  if status not in ('completed','near_completion') or status=='near_completion' and rule.get('explicit_completion_required'):continue
  if any(level_meets(level,minimum,policy) for minimum in rule['levels']) and field_meets(fact.get('fields',[]),wanted,rule.get('allow_related_fields')):
   return {'score':100,'path':'near_completion' if status=='near_completion' else 'qualification','reason':'Qualification level and stated field satisfy the posting','rule':rule}
 alternate=rule.get('equivalent_experience') or {}
 if alternate.get('accepted'):
  from .experience_rules import job_experience_key
  months=(profile.get('education_equivalent_months') or {}).get(job_experience_key(job));minimum=alternate.get('minimum_months')
  if minimum is not None and months is not None and months>=minimum:return {'score':100,'path':'equivalent_experience','reason':'Dated relevant work satisfies the posting\'s explicit equivalent-experience minimum','rule':rule}
  return {'score':0,'path':'unverified_alternative','reason':'Degree/field not demonstrated; equivalent experience is accepted but its duration or relevant evidence is unspecified','rule':rule}
 return {'score':0,'path':'not_demonstrated','reason':'Required qualification level, field or completion is not demonstrated','rule':rule}

def equivalent_months(records,jobs):
 from .experience_semantics import derive_rule
 from .relevance import classify_job_relevance
 from .experience_rules import job_experience_key
 out={}
 for job in jobs:
  rule=requirement_from_source(job);alt=(rule or {}).get('equivalent_experience') or {};minimum=alt.get('minimum_months')
  if not alt.get('accepted') or minimum is None:continue
  probe=dict(job,required_months=minimum,experience_requirements=None,experience_rule=None)
  derived=derive_rule(probe,allow_explicit_equivalent=True)
  if derived is None:continue
  probe['experience_rule']=derived;m,_=classify_job_relevance(records,[probe]);key=job_experience_key(job)
  if m and key in m:out[key]=m[key]
 return out
