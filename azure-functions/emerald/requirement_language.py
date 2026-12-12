"""Bounded requirement-only shorthand. No candidate/job-ID or score logic."""
import re
from .evidence_language import normalize
FAMILIES={
 'programming languages':{'python','r','go','golang','java','javascript','typescript','kotlin','scala','perl','c++','c#','bash','powershell'},
 'analytics tools':{'power bi','metabase','tableau','qlik','qlik sense','looker','apache superset','ibm cognos','spss'},
 'cloud platforms':{'azure','aws','gcp'},
 'operating systems':{'windows','windows server','linux','ubuntu','debian','macos'},
 'databases':{'postgresql','snowflake','oracle','sql server','bigquery','mysql','db2'},
 'analytics methods':{'statistical modeling','trend analysis'},
 'ml frameworks':{'pytorch','tensorflow','keras'},
 'ci platforms':{'jenkins','github actions','gitlab ci','azure devops'},
 'version control hosts':{'github','gitlab','bitbucket'}}
ATOMIC={'ci/cd','tcp/ip','pl/sql','pl/pgsql','p&c','i/o','ha/dr','ap/ar'}
BOTH_PAIRS={frozenset(('power bi','dax')),frozenset(('sql','plsql')),frozenset(('validation','documentation'))}

def leaf_expression(text):
 value=text.strip();norm=normalize(value)
 # Familiarity/exposure wording names a product, not a new compound product.
 # Do not strip proficiency levels such as "advanced" or "expert".
 m=re.fullmatch(r'(.+?)\s+(?:exposure|fundamentals|basics)',norm)
 if m and m[1] in set().union(*FAMILIES.values()):return {'term':m[1]}
 # A regulator's registered OR eligible route is not two simultaneous statuses.
 m=re.fullmatch(r'(.+?)\s+registration/eligibility',value,re.I)
 if m:return {'any':[{'term':m[1]+' registration'},{'term':m[1]+' eligibility'}]}
 # Operating-system/platform names remain distinct; explicit slash alternatives
 # in these product families accept either, unlike an explicit "and".
 # Generic productivity-suite familiarity can use its current suite name.
 # This does not equate their administration products or individual apps.
 if norm=='microsoft office':return {'any':[{'term':s} for s in ('Microsoft Office','Microsoft 365','Office 365')]}
 if norm in ('analytical problem solving','analytical problem-solving'):return {'all':[{'term':'analytical ability'},{'term':'problem-solving'}]}
 # Similarity is only accepted where the employer explicitly allows it, and
 # only within a named reviewed family. It never makes Python count as R.
 m=re.fullmatch(r'(?:similar|comparable|equivalent)\s+(analytics|visualization|visualisation)\s+tools',norm)
 if m:return {'any':[{'term':s} for s in sorted(FAMILIES['analytics tools'])]}
 # "Such as" gives examples of the named tool class, not extra mandatory
 # products. Only these explicitly supported classes receive this treatment.
 if re.fullmatch(r'(?:analytical|analytics|reporting|analytical/reporting) tools such as .+',norm):return {'any':[{'term':s} for s in sorted(FAMILIES['analytics tools']|{'microsoft excel'})]}
 if norm in ATOMIC or '/' not in value:return None
 mode='any'
 if re.match(r'^both\s+',value,re.I):value=re.sub(r'^both\s+','',value,flags=re.I);mode='all'
 parts=[p.strip() for p in value.split('/')]
 if not 2<=len(parts)<=8 or any(not p for p in parts):return None
 keys=[normalize(p) for p in parts]
 # A shared "scripting" suffix belongs to every named language, not only
 # the final one. Slash-separated language options still accept either.
 if keys[-1].endswith(' scripting') and set(keys[:-1]+[keys[-1][:-10]])<=FAMILIES['programming languages']:
  return {mode:[{'term':p[:-10] if i==len(parts)-1 else p} for i,p in enumerate(parts)]}
 if len(parts)==2 and keys[1] in ('code control','version control','source control') and keys[0] in FAMILIES['version control hosts']:
  return {'any':[{'term':parts[0]},{'term':'version control'},{'term':'Git'}]}
 if frozenset(keys) in BOTH_PAIRS:return {'all':[{'term':p} for p in parts]}
 if any(set(keys)<=family for family in FAMILIES.values()):return {mode:[{'term':p} for p in parts]}
 # A language followed by its general class, e.g. SQL/query languages, records
 # explicit alternatives rather than concatenating them into a fake product.
 if len(parts)==2 and keys[1] in ('query languages','database queries') and keys[0]=='sql':return {'any':[{'term':p} for p in parts]}
 if norm=='data modeling/integration':return {'all':[{'term':'data modeling'},{'term':'data integration'}]}
 # Unknown slash lists are never guessed to be alternatives. Requiring all
 # stated operands lets separately evidenced conjuncts count without relaxing
 # the requirement. Atomic abbreviations were excluded above.
 if len(parts)>=2:return {'all':[{'term':p} for p in parts]}
 return None

def render(node):
 if 'term' in node:return node['term']
 kind='any' if 'any' in node else 'all';word=' or ' if kind=='any' else ' and '
 return '('+word.join(render(v) for v in node[kind])+')'
