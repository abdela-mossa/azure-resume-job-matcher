"""Compatibility entry point: facts -> reviewed relevance -> normalized profile.

Scoring remains in matching.py, invoked separately by the processing worker.
"""
from .extraction import extract_facts,phrase_in
from .relevance import classify_job_relevance
from .matching import normalise_profile


def parse_profile(text,policy,rules,as_of=None,*,jobs=None):
    facts=extract_facts(text,rules.get('skill_terms',{}),
        rules.get('completed_qualification_codes',list(policy.education)),as_of)
    # Global category terms are never used here, even when no jobs are supplied.
    months,sources=classify_job_relevance(facts['employment'],jobs or [])
    result=normalise_profile({'skills':facts['skills'],'education':facts['education'],
        'experience_months':months},policy)
    result['experience_sources']=sources
    return result
