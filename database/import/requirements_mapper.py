"""Conservative source-to-existing-matcher fields. No resume/job-ID special cases."""
import re
from decimal import Decimal
from matching_contract.jobs import validate_job
from matching_contract.matching import Policy,score_job
from matching_contract.skill_requirements import requirement
from matching_contract.requirement_language import render
from matching_contract.education_logic import requirement_state
VERSION='source-requirements-2026-12-07-v5'
FIELDS=('required_skills','preferred_skills','required_months','education_requirement','experience_rule','experience_requirements','education_rule','education_requirement_status')

def clauses(s):
 parts=[];depth=0;start=0
 for i,c in enumerate(s):
  if c=='(':depth+=1
  elif c==')':depth=max(0,depth-1)
  elif c in ',;' and depth==0:parts.append(s[start:i]);start=i+1
 parts.append(s[start:]);return [x.strip(' .\t\r\n') for x in parts if x.strip(' .\t\r\n')]

def skills(text):
 labels=list(re.finditer(r'\b(required(?:/equivalent)?|preferred(?: field)?|desired|nice to have)\s*:',text,re.I));found={'required':[],'preferred':[]};unknown=[]
 for i,m in enumerate(labels):
  label='required' if m[1].lower().startswith('required') else 'preferred'
  # "Preferred field" describes education, not a skill list.
  if m[1].lower()=='preferred field':continue
  section=text[m.end():labels[i+1].start() if i+1<len(labels) else len(text)].strip()
  # Stop explicitly separate authorisation/environment notes; source remains intact.
  section=re.split(r'\.\s+(?:Source also|Role environment|US (?:work )?authori|No employment|Quebec:)',section,flags=re.I)[0]
  expanded=[]
  for part in clauses(section):
   m=re.fullmatch(r'([^()]+)\(([^()]+)\)',part)
   if m and not re.search(r'\b(?:e\.g|for example|such as|similar)\b',m[2],re.I):expanded += [m[1].strip(),*clauses(m[2])]
   else:expanded.append(part)
  for value in expanded:
   if re.fullmatch(r'(?:not stated|none|n/?a)',value,re.I):continue
   # Parenthetical examples don't make every example mandatory. Keep the named skill.
   value=re.sub(r'\s*\((?:e\.g\.|for example|such as)\b.*?\)','',value,flags=re.I).strip()
   if not value or len(value)>120 or any(ord(c)<32 for c in value):unknown.append(value);continue
   try:requirement(value)
   except Exception:unknown.append(value);continue
   normalized=render(requirement(value))
   if len(normalized)<=120:value=normalized
   if value.casefold() not in {v.casefold() for v in found[label]}:found[label].append(value)
 return found['required'] or None,found['preferred'] or None,unknown

def education(text):
 s=text.casefold().replace('�',"'").replace('’',"'")
 if re.search(r'\b(highly preferred|preferred|desired|an asset)\b',s) and not re.search(r'\b(required|minimum|must)\b',s.split(';')[0]):
  # A semicolon can clearly separate the required first credential from preference.
  if ';' not in s:return None
 s=re.split(r';|\b(?:preferred|desired)\b',s)[0]
 if re.search(r'\b(equivalent|comparable|combination|instead of|alternative)\b',s):return None
 if 'post-secondary' in s or 'postsecondary' in s:return None
 codes=[]
 for code,pattern in [('doctorate',r'\b(?:ph\.?d\.?|doctorate|doctoral)\b'),('master',r"\b(?:master(?:'s)?|msc|m\.sc\.?|ms)\b"),('bachelor',r"\b(?:bachelor(?:'s)?|bsc|b\.sc\.?|bs|ba)\b"),('associate degree',r"\bassociate(?:'s)?\b"),('secondary school',r'\b(?:high school|high-school|ged|secondary school)\b'),('postgraduate certificate',r'\bpostgraduate certificate\b'),('postgraduate diploma',r'\bpostgraduate diploma\b'),('diploma',r'\bdiploma\b')]:
  if re.search(pattern,s):codes.append(code)
 if 'secondary school' in codes:codes=[c for c in codes if c!='diploma']
 if re.search(r'\bdegree\b',s) and not any(c in codes for c in ('bachelor','master','doctorate','associate degree')):return None
 if not codes:return None
 return codes[0] if len(codes)==1 else codes

def experience(text):
 from matching_contract.experience_source import parse_experience
 return parse_experience(text)


def mapped_fields(details):
 required,preferred,unknown=skills(details.get('skills_source_text') or '')
 months,rule,spec,notes=experience(details.get('experience_level') or '')
 fields=dict(required_skills=required,preferred_skills=preferred,required_months=months,experience_rule=rule,education_requirement=education(details.get('education_source_text') or ''),experience_requirements=spec)
 state,education_rule=requirement_state(dict(details,education_requirement=fields['education_requirement']))
 fields['education_rule']=education_rule
 fields['education_requirement_status']=state
 if state=='unclear':notes.append('Education wording unclear; original source retained; no free education credit')
 if unknown:notes.append('Unclear/overlong skill clauses retained only as source text')
 return fields,notes

def usable(details):
 return bool(details.get('required_skills') or details.get('education_requirement') or (details.get('education_rule') or {}).get('levels') or details.get('required_months')==0 or (details.get('required_months') is not None and details.get('experience_rule')) or details.get('experience_requirements'))

def enrich(record):
 fields,notes=mapped_fields(record['details']);record['details'].update(fields)
 record['details']['import_review']['requirement_mapping_version']=VERSION
 # This is source parsing, not a claim of externally verified vacancy availability.
 job=dict(record['details'],job_id=record['id'],title=record['title'],company=record['company'],location=record['location'],source_url=record['source_url'],url=record['application_url'])
 if record['eligible']:
  validate_job(job)
  if usable(job):
   checked=score_job({'skills':[],'education':[],'experience_months':{}},job,Policy())
   if checked is None:raise ValueError('Usable requirements failed scorer: '+record['id'])
 return fields,notes
