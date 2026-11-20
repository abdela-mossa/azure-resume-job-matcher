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
    if rule is None: return None
    if not isinstance(rule,dict): raise Invalid('Invalid per-job experience rule')
    if rule.get('reviewed') is not True: return None
    job_experience_key(job)
    months=job.get('required_months')
    if type(months) is not int or months<0: raise Invalid('Reviewed explicit required months needed')
    titles=rule.get('accepted_title_phrases'); duties=rule.get('duty_rules')
    if not _phrases(titles) or not isinstance(duties,list) or len(duties)>64:
        raise Invalid('Invalid per-job title or duty configuration')
    for duty in duties:
        if (not isinstance(duty,dict) or not _phrases([duty.get('phrase')],1)
            or not _phrases(duty.get('context_all'),16)):
            raise Invalid('Explicit duty phrase and context list required')
    if months>0 and not titles and not duties: raise Invalid('Reviewed relevance evidence required')
    return rule


def candidate_job_months(profile,job):
    if reviewed_job_rule(job) is None: return None
    return (profile.get('experience_months') or {}).get(job_experience_key(job))
