"""Final deterministic matching. No guesses from job titles or free resume prose."""
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from .errors import Invalid, PolicyRequired
from .experience_rules import candidate_job_months


def term(value):
    return " ".join(value.casefold().split())


def initial_education():
    distinct=['secondary school','certificate','diploma','advanced diploma','associate degree','postgraduate certificate','postgraduate diploma']
    degree_aliases={"bachelor": {"bachelor", "bachelor's", "bachelor’s", "bachelor's degree", "bachelor’s degree"},
                    "master": {"master", "master's", "master’s", "master's degree", "master’s degree"},
                    "doctorate": {"doctorate", "phd", "ph.d."}}
    result={v:{v} for v in distinct}
    result.update({v:set().union(*(degree_aliases[d] for d in list(degree_aliases)[index:]))
                   for index,key in enumerate(degree_aliases) for v in degree_aliases[key]})
    return result


@dataclass(frozen=True)
class Policy:
    aliases: dict = field(default_factory=dict)
    # requirement -> explicit set of completed qualification codes that meet it
    education: dict = field(default_factory=initial_education)
    def skill(self, value):
        key = term(value)
        return self.aliases.get(key, key)


def normalise_profile(value, policy):
    if set(value) - {"skills", "experience_months", "education"}:
        raise Invalid("Unsupported profile fields")
    skills = value.get("skills")
    if skills is not None and (not isinstance(skills, list) or len(skills) > 500 or any(not isinstance(s,str) or len(s)>120 for s in skills)):
        raise Invalid("Invalid skills")
    experience = value.get("experience_months")
    if experience is not None and (not isinstance(experience,dict) or len(experience)>500 or any(type(v) is not int or not 0<=v<=1200 for v in experience.values())):
        raise Invalid("Invalid completed relevant months")
    education = value.get("education")
    if education is not None and (not isinstance(education,list) or len(education)>100 or any(not isinstance(s,str) or len(s)>200 for s in education)):
        raise Invalid("Invalid completed qualifications")
    return {"skill_originals":{} if skills is None else {policy.skill(s):s for s in skills},
            "skills": None if skills is None else sorted(set(policy.skill(s) for s in skills)),
            "experience_months": None if experience is None else {term(k):v for k,v in experience.items()},
            "education": None if education is None else sorted(set(term(s) for s in education))}


def completed_months(intervals):
    """Union of explicit relevant [start,end) calendar-month intervals; no overlap double count."""
    spans=[]
    for start,end in intervals:
        if type(start) is not int or type(end) is not int or start<0 or end<start:
            raise Invalid("Invalid employment interval")
        spans.append((start,end))
    total=0; right=-1
    for start,end in sorted(spans):
        total += max(0,end-max(start,right)); right=max(right,end)
    return total


def score_job(profile, job, policy):
    parts={}; strengths=[]; gaps=[]; flags=[]
    required=job.get("required_skills")
    if required:
        needed=set(policy.skill(s) for s in required)
        found=set(profile.get("skills") or [])
        parts["skills"]=Fraction(100*len(needed & found),len(needed))
        originals={policy.skill(s):s for s in required}
        strengths += ["Required skill identified: "+originals[s]+"; resume wording: "+profile.get('skill_originals',{}).get(s,s) for s in sorted(needed & found)]
        gaps += ["Not identified in the resume: "+originals[s] for s in sorted(needed-found)]
        if profile.get("skills") is None: flags.append("skills_unknown")
    months=job.get("required_months")
    if months is not None:
        if type(months) is not int or months<0: raise Invalid("Invalid required months")
        actual=candidate_job_months(profile,job) if months else None
        parts["experience"]=Fraction(100) if months==0 else Fraction(0) if actual is None else min(Fraction(100),Fraction(100*actual,months))
        if actual is None and months: flags.append("experience_unknown"); gaps.append("Relevant experience not identified in the resume")
        else: strengths.append("Relevant completed experience compared with the recorded requirement")
    minimum=job.get("education_requirement")
    if minimum:
        alternatives=minimum if isinstance(minimum,list) else [minimum]
        keys=[term(v) for v in alternatives]
        if any(key not in policy.education for key in keys): raise PolicyRequired("Ambiguous recorded education requirement")
        qualifications=set(profile.get("education") or [])
        meets=any(bool(qualifications & set(policy.education[key])) for key in keys)
        parts["education"]=Fraction(100 if meets else 0)
        if meets: strengths.append("Completed education meets the recorded minimum")
        else: gaps.append("Required completed education not identified in the resume")
        if profile.get("education") is None: flags.append("education_unknown")
    if not parts: return None
    weights={"skills":60,"experience":25,"education":15}
    raw=sum((parts[k]*weights[k] for k in parts),Fraction(0))/sum(weights[k] for k in parts)
    display=(Decimal(raw.numerator)/Decimal(raw.denominator)).quantize(Decimal("0.1"),rounding=ROUND_HALF_UP)
    label="Excellent Match" if display>90 else "Strong Match" if display>=80 else "Good Match" if display>=70 else "Moderate Match" if display>=60 else "Below threshold"
    return {**job, "raw_score":raw, "score":float(display), "label":label,
            "components":{k:float(v) for k,v in parts.items()},"strengths":strengths,"gaps":gaps,"flags":flags,
            "_skills":parts.get("skills",Fraction(0))}


def match_jobs(profile, jobs, policy):
    records=[]
    for job in jobs:
        if not job.get("active",True): continue
        result=score_job(profile,job,policy)
        if result and result["raw_score"]>=60: records.append(result)
    records.sort(key=lambda r:(-r["raw_score"],-r["_skills"],str(r["job_id"])))
    output=[]
    for record in records[:5]:
        output.append({k:v for k,v in record.items() if k not in {"raw_score","_skills"}})
    return output
