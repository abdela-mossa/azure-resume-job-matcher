"""Reviewed relevance evidence and interval union, independent of score weights."""
import re
from .extraction import phrase_in
from .matching import completed_months
from .experience_rules import reviewed_job_rule,job_experience_key,experience_clauses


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


def classify_job_relevance(records,jobs,as_of=None,qualifications=()):
    """A match and every required context phrase must belong to the same role.

    Only SQL job payloads supply these rules. The catalogue/global category terms
    are deliberately not inputs to this production path.
    """
    months={}; sources={}
    from datetime import datetime,timezone
    today=as_of or datetime.now(timezone.utc).date()
    current_month=today.year*12+today.month-1
    from .experience_semantics import performed,satisfies
    semantic_cache={id(r):performed(r) for r in records}
    for job in jobs:
        if job.get('experience_requirements') is not None:
            # Reuse the exact same role-local relevance/interval union logic
            # for each explicit clause. No requirement borrows another's months.
            for key,clause,minimum,prefix in experience_clauses(job):
                sub=dict(job,experience_requirements=None,required_months=minimum,experience_rule=clause)
                m,s=classify_job_relevance(records,[sub],today,qualifications);oldkey=job_experience_key(job)
                if m and oldkey in m:months[key]=m[oldkey];sources[key]=s[oldkey]
            continue
        rule=reviewed_job_rule(job)
        if rule is None: continue
        key=job_experience_key(job); periods=[]; evidence_sources=[]
        for record in records:
            period=record.get('period')
            if not period: continue
            start=period.get('start_month'); end=period.get('end_month')
            if type(start) is not int or type(end) is not int or not 0<=start<=end: continue
            if rule.get('lookback_months'):
                start=max(start,current_month-rule['lookback_months'])
                end=min(end,current_month)
                if end<=start:continue
            if rule.get('post_qualification'):
                from .education_logic import requirement_from_source,level_meets,field_meets
                from .matching import Policy
                education=requirement_from_source(job)
                eligible=[q['completion_month'] for q in qualifications if q.get('status')=='completed' and type(q.get('completion_month')) is int and education and any(level_meets(q['qualification'],v,Policy()) for v in education['levels']) and field_meets(q.get('fields',[]),education.get('fields',[]),education.get('allow_related_fields'))]
                if not eligible:continue
                start=max(start,min(eligible))
                if end<=start:continue
            from .evidence_language import clean,functional_hit
            duties=[v for v in record.get('duties',[]) if clean(v)]
            title=record.get('title'); academic=record.get('academic',False)
            context=duties+([title] if title and not academic and clean(title) else [])
            if rule.get('role_scope_any') and not any(phrase_in(value,p) for value in context for p in rule['role_scope_any']):continue
            matched=[]
            if title and not academic and clean(title) and any(phrase_in(title,p) for p in rule['accepted_title_phrases']):
                matched.append({'kind':'title','wording':title})
            for duty_rule in rule['duty_rules']:
                if 'actions_any' in duty_rule:
                    hits=[value for value in duties if functional_hit(value,duty_rule,context)]
                else:
                    hits=[value for value in duties if phrase_in(value,duty_rule['phrase'])]
                    if not hits and satisfies(duty_rule['phrase'],record,semantic_cache[id(record)],job.get('experience_level')):
                        hits=[value for value in duties if value] # evidence stays inside this dated role
                if hits and all(any(phrase_in(value,p) for value in context) for p in duty_rule.get('context_all',[])):
                    matched.extend({'kind':'duties','wording':value} for value in hits)
                    matched.extend({'kind':'context','wording':value} for value in context
                        if any(phrase_in(value,p) for p in duty_rule.get('context_all',[])))
            if matched:
                periods.append((start,end))
                evidence_sources.append({k:v for k,v in period.items() if k not in {'start_month','end_month'}}|
                    {'relevance_evidence':matched})
        if periods:
            total=completed_months(periods)
            if total<=1200: months[key]=total; sources[key]=evidence_sources
    return months or None,sources
