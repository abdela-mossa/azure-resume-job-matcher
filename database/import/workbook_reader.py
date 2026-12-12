"""Offline workbook -> self-contained guarded SSMS SQL. Never connects to Azure."""
from pathlib import Path
from datetime import date,datetime
from decimal import Decimal
import csv,hashlib,json,re,openpyxl
from io import BytesIO
O=Path(__file__).resolve().parent
SOURCE=O.parents[1]/'samples'/'jobs.xlsx'
START=date(2026,11,21);END=date(2026,12,4)
HEADERS=['Record ID','Job ID','Job title','Company','Location','Work arrangement','Required & Preferred Skills','Experience level','Education requirement','Salary (if available)','Job Description & Duties','Posting date','Source URL','Application URL']
def verified_date(value):
 if isinstance(value,datetime):return value.date() if value.tzinfo is None else None
 if isinstance(value,date):return value
 if isinstance(value,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',value.strip()):
  try:return date.fromisoformat(value.strip())
  except ValueError:pass
 return None

def amount_tokens(s):
 # Preserve existing valid-number recognition, but identify malformed WHOLE
 # numeric tokens first so $125,00 cannot become $125 or $00.
 number=r'(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)[kK]?'
 candidate=r'(?<![\w.,])\d[\d,]*(?:\.\d+)?[kK]?(?![\w,.])'
 def explicit(m):
  before=s[max(0,m.start()-6):m.start()];after=s[m.end():m.end()+18];t=m[0]
  return bool(re.search(r'[$€£�]\s*$',before)) or ',' in t or t.lower().endswith('k') or bool(re.match(r'\s*(?:/\s*(?:hour|hr|year|day)|per\s+(?:hour|year|annum|day)|hourly|annually)',after,re.I))
 malformed=[];tokens=[]
 for m in re.finditer(candidate,s):
  if m[0].endswith(','):continue # prose punctuation, not a malformed range endpoint
  if not re.fullmatch(number,m[0]) and explicit(m):malformed.append(m.span());tokens.append((m.start(),None))
 for m in re.finditer(r'(?<![\w.])'+number+r'(?![\w,.])',s):
  if any(m.start()<end and m.end()>start for start,end in malformed):continue
  if not explicit(m):continue
  n=Decimal(m[0].rstrip('kK').replace(',',''))*(1000 if m[0].lower().endswith('k') else 1)
  if n>0:tokens.append((m.start(),str(n)))
 return [value for _,value in sorted(tokens)]

def salary_evidence(value):
 s=str(value or '').strip()
 if not s or re.search(r'\b(unable to verify|unverifiable)\b',s,re.I):return False,'blank_or_unverifiable',[]
 tokens=amount_tokens(s);hits=[x for x in tokens if x is not None]
 if hits:return True,'explicit_numeric_salary',hits
 return False,'malformed_amount' if tokens else 'no_explicit_numeric_salary',[]

def read_records(source=SOURCE, start_date=START, end_date=END):
 assert start_date<=end_date, "Start date must not follow end date"
 raw=source.read_bytes();digest=hashlib.sha256(raw).hexdigest();wb=openpyxl.load_workbook(BytesIO(raw),read_only=True,data_only=True);ws=wb['Job Postings'];values=list(ws.values);wb.close()
 assert list(values[0][:14])==HEADERS,'Header mapping changed'
 formula=openpyxl.load_workbook(BytesIO(raw),read_only=True,data_only=False)
 assert not any(getattr(c,'data_type',None)=='f' for row in formula['Job Postings'] for c in row[:14]),'Formula cells require separate cached-value review'
 records=[];audit=[];seen=set()
 for n,vals in enumerate(values[1:],2):
  vals=tuple(vals)+(None,)*max(0,14-len(vals))
  if not any(x is not None and str(x).strip() for x in vals[:14]):continue
  rid=str(vals[0] or '')
  assert re.fullmatch(r'JOB-[A-Z0-9-]+',rid) and rid.casefold() not in seen,'Missing, invalid or duplicate Record ID';seen.add(rid.casefold())
  raw={h:(v.isoformat() if isinstance(v,(date,datetime)) else str(v) if v is not None else '') for h,v in zip(HEADERS,vals)}
  for key,maxlen in [('Job title',300),('Company',300),('Location',300),('Source URL',2000),('Application URL',2000)]:
   assert raw[key].strip() and len(raw[key].encode('utf-16-le'))<=maxlen*2,(rid,key)
  d=verified_date(vals[11]);ok,why,amounts=salary_evidence(vals[9]);eligible=bool(d and start_date<=d<=end_date and ok)
  reason='eligible' if eligible else 'posting_date_unverified' if not d else 'outside_date_window' if not start_date<=d<=end_date else why
  details={'required_skills':None,'preferred_skills':None,'required_months':None,'education_requirement':None,'experience_rule':None,'skills_source_text':raw[HEADERS[6]],'education_source_text':raw[HEADERS[8]],'experience_level':raw[HEADERS[7]],'salary_source_text':raw[HEADERS[9]],'job_description_and_duties':raw[HEADERS[10]],'work_arrangement':raw[HEADERS[5]],'source_record':raw,'import_review':{'batch':'jobs-20261204-'+digest[:8],'source_workbook_sha256':digest,'worksheet':'Job Postings','worksheet_row':n,'requirements_reviewed':False,'availability_verified':False,'activation_rule':f'verified workbook date {start_date}..{end_date} Toronto and explicit numeric salary; no live URL verification'}}
  # Preserve multi-currency/multi-period/ambiguous salary facts as original text,
  # rather than inventing a single normalized range or currency.
  record={'id':rid,'employer_id':None if raw['Job ID'].strip().casefold() in ('','not stated','n/a','unknown') else raw['Job ID'],'title':raw['Job title'],'company':raw['Company'],'location':raw['Location'],'source_url':raw['Source URL'],'application_url':raw['Application URL'],'posting_date':d.isoformat() if d else None,'eligible':eligible,'details':details}
  assert record['employer_id'] is None or len(record['employer_id'].encode('utf-16-le'))<=400
  from urllib.parse import urlsplit
  if urlsplit(record['application_url']).scheme not in ('http','https'):
   record['application_url']=record['source_url']
   record['details']['import_review']['application_link_policy']='Known posting Source URL used because Application URL is not an HTTP(S) link; original retained in source_record'
  first=raw['Salary (if available)'].split(';')[0]
  _,_,numbers=salary_evidence(first)
  currencies=set(re.findall(r'\b(?:CAD|USD|EUR|GBP|AUD|NZD|CHF)\b',first))
  periods=set()
  if re.search(r'\b(?:hourly|per hour)\b|/hour|/hr',first,re.I):periods.add('hourly')
  if re.search(r'\b(?:annually|annual base salary|per year|per annum)\b|/year|/annum',first,re.I):periods.add('annual')
  valid_numbers=bool(amount_tokens(first)) and amount_tokens(first)[0] is not None and 1<=len(numbers)<=2 and all(Decimal(x).as_tuple().exponent>=-4 for x in numbers) and (len(numbers)==1 or Decimal(numbers[0])<=Decimal(numbers[1]))
  record.update(salary_min=numbers[0] if valid_numbers else None,salary_max=numbers[1] if valid_numbers and len(numbers)==2 else None,salary_period=next(iter(periods)) if valid_numbers and len(periods)==1 else None,salary_currency=next(iter(currencies)) if valid_numbers and len(currencies)==1 else None)
  from requirements_mapper import enrich
  enrich(record)
  records.append(record);audit.append({'record_id':rid,'worksheet_row':n,'posting_date':record['posting_date'],'salary_source':raw[HEADERS[9]],'eligible':int(eligible),'reason':reason})
 assert records
 formula.close()
 return records,digest
