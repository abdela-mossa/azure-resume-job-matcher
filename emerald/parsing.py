"""Conservative extraction of explicitly labelled information; unknowns remain unknown."""
import re
from datetime import datetime, timezone
from .documents import bound_extracted_text
from .matching import normalise_profile, term, completed_months

MONTHS={m.lower():i for i,m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],1)}
MONTH_PATTERN=r'(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
RANGE=re.compile(r'\b'+MONTH_PATTERN+r'\s+(\d{4})\s*[-\u2013]\s*(?:'+MONTH_PATTERN+r'\s+(\d{4})|(Present))\b',re.I)


def phrase_in(text,phrase):
    return re.search(r'(?<![\w+#.])'+re.escape(term(phrase))+r'(?![\w+#.])',term(text)) is not None

def parse_profile(text,policy,rules,as_of=None):
    text=bound_extracted_text(text)
    skills=[]; occupied=[]
    terms=sorted({s for canonical,spellings in rules.get('skill_terms',{}).items() for s in [canonical,*spellings]},key=len,reverse=True)
    for skill in terms:
        expression=r'(?<![\w+#.])'+re.escape(term(skill)).replace(r'\ ',r'\s+')+r'(?![\w+#.])'
        for match in re.finditer(expression,text,re.I):
            prefix=text[max(0,match.start()-48):match.start()].split('\n')[-1]
            if re.search(r'\b(?:no|not|without|never)\b[^,;:.]{0,32}$',prefix,re.I): continue
            if any(match.start()<end and match.end()>start for start,end in occupied): continue
            skills.append(match.group()); occupied.append(match.span())
    education=[]
    # Do not mistake an in-progress program, training course or requirement for completed education.
    for line in text.splitlines():
        line=line.strip()
        if line.casefold().startswith('completed education:'):
            value=term(line.split(':',1)[1])
            if value in rules.get('completed_qualification_codes',[]): education.append(value)
    spans={}; sources={}; today=as_of or datetime.now(timezone.utc).date()
    # Relevance comes from an approved mapping, never from a Senior label or date alone.
    for block in text.split('\n\n'):
        for key,phrases in rules.get('experience_relevance_terms',{}).items():
            if not any(phrase_in(block,p) for p in phrases): continue
            for m in RANGE.finditer(block):
                start=int(m[2])*12+MONTHS[m[1][:3].lower()]-1
                end=(today.year*12+today.month-1) if m[5] else int(m[4])*12+MONTHS[m[3][:3].lower()]-1
                if 0<=start<=end<=today.year*12+today.month-1:
                    spans.setdefault(key,[]).append((start,end))
                    sources.setdefault(key,[]).append({'source_dates':m.group(),'precision':'month','derived':True})
    profile={'skills':skills or None,
             'experience_months':{key:completed_months(v) for key,v in spans.items()} or None,
             'education':education or None}
    result=normalise_profile(profile,policy)
    result['experience_sources']=sources
    return result
