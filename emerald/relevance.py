"""Reviewed relevance evidence and interval union, independent of score weights."""
import re
from .extraction import phrase_in
from .matching import completed_months
from .experience_rules import reviewed_job_rule,job_experience_key


def classify_relevance(records,reviewed_terms):
    intervals={}; sources={}
    for record in records:
        period=record['period']
        if period is None: continue
        evidence=[('duties',value) for value in record['duties']]
        if record['title'] and not record['academic']: evidence.insert(0,('title',record['title']))
        for key,phrases in reviewed_terms.items():
            matched=[{'kind':kind,'wording':value} for kind,value in evidence
                if not re.search(r'\b(no|not|without|never)\b',value,re.I)
                and any(phrase_in(value,phrase) for phrase in phrases)]
            if matched:
                intervals.setdefault(key,[]).append((period['start_month'],period['end_month']))
                sources.setdefault(key,[]).append({k:v for k,v in period.items() if k not in {'start_month','end_month'}}|{'relevance_evidence':matched})
    months={key:completed_months(value) for key,value in intervals.items()}
    # The existing profile contract bounds completed relevant experience at 100
    # years. Out-of-contract periods stay unknown, never truncated or fabricated.
    for key in list(months):
        if months[key]>1200: del months[key]; sources.pop(key,None)
    return months or None,sources


def classify_job_relevance(records,jobs):
    """A match and every required context phrase must belong to the same role.

    Only SQL job payloads supply these rules. The catalogue/global category terms
    are deliberately not inputs to this production path.
    """
    months={}; sources={}
    for job in jobs:
        rule=reviewed_job_rule(job)
        if rule is None: continue
        key=job_experience_key(job); periods=[]; evidence_sources=[]
        for record in records:
            period=record.get('period')
            if not period: continue
            start=period.get('start_month'); end=period.get('end_month')
            if type(start) is not int or type(end) is not int or not 0<=start<=end: continue
            clean=lambda value: isinstance(value,str) and not re.search(r'\b(no|not|without|never)\b',value,re.I)
            duties=[v for v in record.get('duties',[]) if clean(v)]
            title=record.get('title'); academic=record.get('academic',False)
            context=duties+([title] if title and not academic and clean(title) else [])
            matched=[]
            if title and not academic and clean(title) and any(phrase_in(title,p) for p in rule['accepted_title_phrases']):
                matched.append({'kind':'title','wording':title})
            for duty_rule in rule['duty_rules']:
                hits=[value for value in duties if phrase_in(value,duty_rule['phrase'])]
                if hits and all(any(phrase_in(value,p) for value in context) for p in duty_rule['context_all']):
                    matched.extend({'kind':'duties','wording':value} for value in hits)
                    matched.extend({'kind':'context','wording':value} for value in context
                        if any(phrase_in(value,p) for p in duty_rule['context_all']))
            if matched:
                periods.append((start,end))
                evidence_sources.append({k:v for k,v in period.items() if k not in {'start_month','end_month'}}|
                    {'relevance_evidence':matched})
        if periods:
            total=completed_months(periods)
            if total<=1200: months[key]=total; sources[key]=evidence_sources
    return months or None,sources
