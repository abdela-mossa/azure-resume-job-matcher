"""Explicit regulator/status evidence. Provinces and good standing stay distinct."""
import re
from .evidence_language import contains

REGULATORS={
 'alberta':['ACSW','Alberta College of Social Workers'],
 'ontario':['OCSWSSW','Ontario College of Social Workers and Social Service Workers'],
 'nova scotia':['NSCSW','NS College of Social Workers','Nova Scotia College of Social Workers'],
 'new brunswick':['NBASW','New Brunswick Association of Social Workers'],
}

def supported_registrations(text,wanted):
    found=[]
    for requirement in sorted(wanted):
        regulators=[k for k,aliases in REGULATORS.items() if any(contains(requirement,a) for a in aliases)]
        if len(regulators)!=1:continue
        if not re.search(r'\b(?:registration|registered|membership|eligible|eligibility)\b',requirement,re.I):continue
        for line in text.splitlines():
            if not any(contains(line,a) for a in REGULATORS[regulators[0]]):continue
            if re.search(r'\b(?:expired|suspended|pending|not|unregistered|seeking|applying|intend|lapsed|formerly)\b',line,re.I):continue
            registered=bool(re.search(r'\bregistered\b|\bactive registration\b|\bcurrent registration\b',line,re.I))
            membership=registered or bool(re.search(r'\bmember(?:ship)?\b',line,re.I))
            eligible=registered or bool(re.search(r'\b(?:eligible|eligibility)\b',line,re.I))
            if re.search(r'\bgood standing\b',requirement,re.I) and not re.search(r'\bgood standing\b',line,re.I):continue
            if re.search(r'\b(?:eligible|eligibility)\b',requirement,re.I):okay=eligible
            elif re.search(r'\bmembership\b',requirement,re.I):okay=membership
            else:okay=registered
            if okay:
                found.append({'skill':requirement,'wording':line[:500],'kind':'explicit_regulator_and_status','excerpted':len(line)>500})
                break
    return found
