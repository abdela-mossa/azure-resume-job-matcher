"""Reviewed per-job rule contracts. No category or occupation equivalence."""
import hashlib
from .errors import Invalid


def job_experience_key(job):
    identity=job.get('job_id')
    if not isinstance(identity,str) or not identity.strip(): raise Invalid('Internal job identity required')
    # Preserve case/punctuation distinctions even though profile keys normalize case.
    return 'job:'+hashlib.sha256(identity.encode('utf-8')).hexdigest()


def _phrases(value,maximum=64):
    return (isinstance(value,list) and len(value)<=maximum and
            all(isinstance(item,str) and 0<len(item.strip())<=200 and
                not any(ord(c)<32 for c in item) for item in value))


def reviewed_job_rule(job):
    rule=job.get('experience_rule')
    # Drafts/missing rules never supply candidate months, even with legacy keys.
    if rule is None and type(job.get('required_months')) is int and job['required_months']>0:
        from .experience_semantics import derive_rule
        rule=derive_rule(job)
    if rule is None: return None
    if not isinstance(rule,dict): raise Invalid('Invalid per-job experience rule')
    if rule.get('reviewed') is not True: return None
    if 'lookback_months' in rule and (type(rule['lookback_months']) is not int or not 1<=rule['lookback_months']<=1200):
        raise Invalid('Bounded positive recency window required')
    if 'post_qualification' in rule and type(rule['post_qualification']) is not bool:raise Invalid('Explicit post-qualification flag required')
    job_experience_key(job)
    months=job.get('required_months')
    if type(months) is not int or months<0: raise Invalid('Reviewed explicit required months needed')
    titles=rule.get('accepted_title_phrases'); duties=rule.get('duty_rules')
    if not _phrases(titles) or not isinstance(duties,list) or len(duties)>64:
        raise Invalid('Invalid per-job title or duty configuration')
    if not _phrases(rule.get('role_scope_any',[]),16):raise Invalid('Invalid explicit role-scope qualifiers')
    for duty in duties:
        if not isinstance(duty,dict) or not _phrases(duty.get('context_all',[]),16):raise Invalid('Explicit duty context required')
        functional='actions_any' in duty or 'objects_any' in duty
        if functional:
            if ('phrase' in duty or not _phrases(duty.get('actions_any'),16) or not duty['actions_any']
                or not _phrases(duty.get('objects_any'),32) or not duty['objects_any']
                or not _phrases(duty.get('context_any',[]),16)):raise Invalid('Explicit action and object alternatives required')
        elif not _phrases([duty.get('phrase')],1) or 'context_all' not in duty:raise Invalid('Explicit duty phrase and context required')
    if months>0 and not titles and not duties: raise Invalid('Reviewed relevance evidence required')
    return rule


def candidate_job_months(profile,job):
    if reviewed_job_rule(job) is None: return None
    return (profile.get('experience_months') or {}).get(job_experience_key(job))

def experience_clauses(job):
    """Explicit reviewed conjunctions and education/experience alternatives."""
    spec=job.get('experience_requirements')
    if spec is None:return []
    if not isinstance(spec,dict) or spec.get('reviewed') is not True:raise Invalid('Reviewed experience expression required')
    common=spec.get('all',[]);alternatives=spec.get('any',[])
    if not isinstance(common,list) or not isinstance(alternatives,list) or len(common)>16 or len(alternatives)>16:raise Invalid('Bounded experience expression required')
    result=[]
    def add(clauses,prefix):
        if not isinstance(clauses,list) or not 1<=len(clauses)<=16:raise Invalid('Experience clauses required')
        for i,clause in enumerate(clauses):
            if not isinstance(clause,dict):raise Invalid('Invalid experience clause')
            if type(clause.get('minimum_months')) is not int or not 0<=clause['minimum_months']<=1200:raise Invalid('Bounded numeric experience requirement needed')
            value={'reviewed':True,'accepted_title_phrases':clause.get('accepted_title_phrases',[]),'duty_rules':clause.get('duty_rules',[]),'role_scope_any':clause.get('role_scope_any',[])}
            if 'lookback_months' in clause:value['lookback_months']=clause['lookback_months']
            if 'post_qualification' in clause:value['post_qualification']=clause['post_qualification']
            reviewed_job_rule(dict(job,required_months=clause.get('minimum_months'),experience_rule=value))
            result.append((job_experience_key(job)+':'+prefix+'.'+str(i),value,clause['minimum_months'],prefix))
    if common:add(common,'all')
    for i,branch in enumerate(alternatives):
        if not isinstance(branch,dict) or not _phrases(branch.get('education'),16) or not branch['education']:raise Invalid('Explicit education alternatives required')
        add(branch.get('all'),'any.'+str(i))
    if not result:raise Invalid('Empty experience expression')
    return result

def experience_component(profile,job,policy):
    from fractions import Fraction
    clauses=experience_clauses(job);spec=job['experience_requirements'];values={};missing={}
    for key,rule,minimum,prefix in clauses:
        actual=(profile.get('experience_months') or {}).get(key)
        score=Fraction(100) if minimum==0 else Fraction(0) if actual is None else min(Fraction(100),Fraction(100*actual,minimum))
        values.setdefault(prefix,[]).append(score);missing.setdefault(prefix,[]).append(actual is None and minimum>0)
    scores=list(values.get('all',[]));unknown=list(missing.get('all',[]));used_near=False
    if spec.get('any'):
        eligible=[];completed=set(profile.get('education') or []);near=set(profile.get('education_near_completion') or []);qualifications=completed|near
        for i,branch in enumerate(spec['any']):
            keys=[' '.join(key.casefold().split()) for key in branch['education']]
            sets=[set(policy.education.get(key,{key})) for key in keys]
            meets=any(qualifications & codes for codes in sets)
            if meets:
                prefix='any.'+str(i);eligible.append((min(values[prefix]),any(missing[prefix]),not any(completed & codes for codes in sets)))
        if eligible:
            best=max(eligible,key=lambda x:(x[0],not x[1],not x[2]));scores.append(best[0]);unknown.append(best[1]);used_near=best[2]
        else:scores.append(Fraction(0));unknown.append(True)
    return min(scores),any(unknown),used_near
