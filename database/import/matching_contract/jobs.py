"""Validate reviewed SQL job records; never infer requirements from prose or level labels."""
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit
from .errors import Invalid
from .experience_rules import reviewed_job_rule,experience_clauses
from .salary import SALARY_FIELDS,salary_values


def validate_job(job):
    result=dict(job)
    for key in ('job_id','title','company','location','source_url','url'):
        if not isinstance(result.get(key),str) or not result[key].strip(): raise Invalid('Missing recorded '+key)
    if len(result['job_id'].encode('utf-16-le'))>240 or result['job_id']!=result['job_id'].strip() or any(ord(c)<32 for c in result['job_id']):
        raise Invalid('Invalid internal job identity')
    for key in ('source_url','url'):
        u=urlsplit(result[key])
        if u.scheme not in {'http','https'} or not u.hostname or u.username or any(ord(c)<32 for c in result[key]): raise Invalid('Invalid recorded link')
    for key in ('required_skills','preferred_skills'):
        value=result.get(key)
        if value is not None and (not isinstance(value,list) or any(not isinstance(s,str) or not s.strip() or len(s)>120 for s in value)):
            raise Invalid('Invalid recorded skills')
    if result.get('required_months') is not None and (type(result['required_months']) is not int or result['required_months']<0): raise Invalid('Invalid recorded minimum experience')
    reviewed_job_rule(result)
    if result.get('experience_requirements') is not None:experience_clauses(result)
    education=result.get('education_requirement')
    if education is not None and not (isinstance(education,str) or isinstance(education,list) and all(isinstance(v,str) for v in education)):
        raise Invalid('Invalid recorded education alternatives')
    if result.get('education_rule') is not None:
        from .education_logic import validate_rule
        from .matching import Policy
        validate_rule(result['education_rule'],Policy())
    if any(key in result for key in SALARY_FIELDS): result.update(salary_values(result))
    return result


def years_to_months(value):
    if value is None: return None
    try:
        months=Decimal(str(value))*12
        if months<0 or months!=months.to_integral_value(): raise Invalid('Explicit experience does not resolve to whole months')
        return int(months)
    except InvalidOperation: raise Invalid('Explicit numeric experience required') from None


def validate_maintenance(job,active=None,requirements_reviewed=False,availability_verified=False):
    """Reviewed maintenance contract; activation is always explicit, never inferred."""
    value=validate_job(job)
    if active is not None and type(active) is not bool: raise Invalid('Explicit activation boolean required')
    if active is True:
        if requirements_reviewed is not True or availability_verified is not True:
            raise Invalid('Requirements and current availability must be reviewed')
        if not {'required_skills','preferred_skills','required_months','education_requirement'}<=value.keys():
            raise Invalid('Review every requirement field; preserve unknown values explicitly')
    return value
