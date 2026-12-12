"""Compatibility entry point: facts -> reviewed relevance -> normalized profile.

Scoring remains in matching.py, invoked separately by the processing worker.
"""
from .extraction import extract_facts,phrase_in
from .relevance import classify_job_relevance
from .matching import normalise_profile


def parse_profile(text,policy,rules,as_of=None,*,jobs=None):
    from .skill_requirements import vocabulary,leaves,requirement as skill_requirement
    qualification_codes=set(rules.get('completed_qualification_codes',list(policy.education)))
    for job in jobs or []:
        for branch in (job.get('experience_requirements') or {}).get('any',[]):qualification_codes.update(branch.get('education',[]))
    facts=extract_facts(text,vocabulary(rules.get('skill_terms',{}),jobs or [],aliases=policy.aliases),qualification_codes,as_of)
    # Global category terms are never used here, even when no jobs are supplied.
    months,sources=classify_job_relevance(facts['employment'],jobs or [],as_of,facts.get('qualifications',[]))
    result=normalise_profile({'skills':facts['skills'],'education':facts['education'],
        'experience_months':months},policy)
    result['experience_sources']=sources
    result['education_near_completion']=facts.get('education_near_completion')
    result['matching_revision']='2026-12-07-social-cloud'
    result['skill_evidence']=[dict(x,skill=policy.skill(x['wording'])) for x in facts.get('skill_evidence',[])]
    from .evidence_language import supported_capabilities
    from .registration_evidence import supported_registrations
    wanted={policy.skill(v) for job in jobs or [] for expression in job.get('required_skills') or [] for v in leaves(skill_requirement(expression))}
    for item in supported_capabilities(facts['employment'],wanted)+supported_registrations(text,wanted):
        key=policy.skill(item['skill'])
        if key not in (result['skills'] or []):
            result['skills']=sorted([*(result['skills'] or []),key]);result['skill_originals'][key]=item['wording'];result['skill_evidence'].append(item)
    import re
    from .evidence_language import clean
    if 'analytical problem solving' in wanted and 'analytical problem solving' not in (result['skills'] or []):
        for line in text.splitlines():
            if clean(line) and not re.search(r'\b(required|preferred|wanted|seeking|aspiring|interested in)\b',line,re.I) and re.search(r'\banalytical\s+(?:thinking|ability|skills)\b',line,re.I) and re.search(r'\bproblem[ -]solving\b',line,re.I):
                result['skills']=sorted([*(result['skills'] or []),'analytical problem solving']);result['skill_originals']['analytical problem solving']=line[:500];result['skill_evidence'].append({'skill':'analytical problem solving','wording':line[:500],'kind':'explicit_combined_claim','excerpted':len(line)>500});break
    result['education_evidence']=facts.get('education_evidence',[])
    result['qualifications']=facts.get('qualifications',[])
    from .education_logic import equivalent_months
    result['education_equivalent_months']=equivalent_months(facts['employment'],jobs or [])
    return result
