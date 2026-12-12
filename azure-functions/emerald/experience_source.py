"""Source durations: minima, recency windows and optional pay paths are distinct.

Used by the offline workbook importer. Never interprets a résumé or a job ID.
"""
import re
from decimal import Decimal

NUMBER=r'\d+(?:\.\d+)?'
DURATION=re.compile(r'(?P<low>'+NUMBER+r')(?:\s*(?:[-–—�]|to(?: less than)?)\s*'+NUMBER+r')?\+?\s*(?P<unit>years?|months?)\b',re.I)
WORDS={'one':'1','two':'2','three':'3','four':'4','five':'5','six':'6','seven':'7','eight':'8','nine':'9','ten':'10'}

def parse_experience(text):
    s=text.strip();notes=[]
    for word,number in WORDS.items():
        s=re.sub(r'\b'+word+r'\s*\('+number+r'\)',number,s,flags=re.I)
        s=re.sub(r'\b'+word+r'(?=\s+(?:years?|months?)\b)',number,s,flags=re.I)
    # Preferred durations, upper bounds and pay-placement exceptions do not
    # assert another mandatory minimum. An absent numeric minimum stays unknown.
    if re.match(r'^preferred\s*:',s,re.I) or re.search(r'\bno required minimum\b|\bprior full.time experience not required\b',s,re.I):
        return 0,None,None,['No mandatory experience minimum; preference preserved in source']
    if re.match(r'^up to\s+\d',s,re.I):
        return 0,None,None,['Upper experience bound is not a minimum; other skills remain required']
    parts=re.split(r';\s*(?=candidates with less than)|(?<=\.)\s*(?=If not available)',s,maxsplit=1,flags=re.I)
    if len(parts)>1:
        notes.append('Lower-experience developmental-pay consideration preserved; not an additional minimum')
        s=parts[0]
    # Explicit equivalency paths must not be silently converted into a second
    # mandatory duration. Keep an interpretable primary minimum, but note that
    # an unquantified alternative is not automatically awarded full credit.
    alternative=re.split(r',?\s+or equivalent\b',s,maxsplit=1,flags=re.I)
    if len(alternative)>1:
        notes.append('Unquantified experience/education alternative retained in source, not automatically credited')
        s=alternative[0]
    if re.search(r'\b(approximately|typically|summary|instead|replace|additional|equivalent)\b|Bachelor|Master|PhD|CPA',s,re.I):
        return None,None,None,['Conditional/approximate or post-qualification experience left unknown']
    matches=list(DURATION.finditer(s));windows=[];minimums=[]
    for m in matches:
        value=Decimal(m['low'])*(12 if m['unit'].lower().startswith('year') else 1)
        if value!=value.to_integral_value() or not 0<=value<=1200:
            return None,None,None,['Minimum outside supported month contract']
        # A lookback is a window, never years of accumulated employment.
        prefix=s[max(0,m.start()-45):m.start()]
        if re.search(r'\b(?:within|in)\s+(?:(?:the\s+)?(?:past|last)\s+)?$',prefix,re.I):windows.append((m,int(value)))
        else:minimums.append((m,int(value)))
    if not minimums:return None,None,None,['No explicit unambiguous minimum']
    if len(minimums)>1 and re.search(r'\bor\b',s,re.I):return None,None,None,['Alternative experience minima left unknown']
    if len(windows)>1:return None,None,None,['Multiple recency windows require review']
    pieces=[]
    for i,(m,minimum) in enumerate(minimums):
        end=minimums[i+1][0].start() if i+1<len(minimums) else len(s)
        domain=s[m.end():end]
        for window,_ in windows:
            # Remove the window wording while preserving the actual domain and
            # any explicit "also considered" relevance alternative.
            token=s[window.start():window.end()]
            domain=re.sub(r'\(?\s*(?:within|in)\s+(?:(?:the\s+)?(?:past|last)\s+)?'+re.escape(token)+r'\s*\)?','',domain,flags=re.I)
        domain=domain.strip(' +;,.');domain=re.sub(r'\s+(?:AND\s+(?:minimum\s*)?|including)\s*$','',domain,flags=re.I)
        domain=re.sub(r'^(?:of\s+|in\s+|with\s+)','',domain,flags=re.I)
        # A semicolon introducing background populations is not an alternative
        # to the required clinical setting (e.g. "poverty" alone is not work).
        sections=domain.split(';');primary=sections[0].strip()
        anchors=[primary]
        anchors += [re.sub(r'\s+(?:will\s+)?(?:also\s+)?be\s+considered\.?$|\s+also considered\.?$','',p.strip(),flags=re.I) for p in sections[1:] if re.search(r'\bconsidered\b',p,re.I)]
        if len(sections)==1:
            anchors=[p.strip(' ,.') for p in re.split(r',|\bor\b',primary,flags=re.I)]
        anchors=[a for a in anchors if a and len(a)<=200 and not re.fullmatch(r'(?:related|relevant|technical|professional|work|industry)?\s*(?:experience|work)',a,re.I)]
        clause={'minimum_months':minimum,'accepted_title_phrases':[],'duty_rules':[{'phrase':a,'context_all':[]} for a in anchors]}
        if re.search(r'\bpost[ -]graduat',domain,re.I):clause['post_qualification']=True
        if windows:clause['lookback_months']=windows[0][1];notes.append('Recency window is separate from required months')
        pieces.append(clause)
    if len(pieces)==1:
        c=pieces[0]
        rule={'reviewed':True,'accepted_title_phrases':[],'duty_rules':c['duty_rules']}
        if 'lookback_months' in c:rule['lookback_months']=c['lookback_months']
        if c.get('post_qualification'):rule['post_qualification']=True
        return c['minimum_months'],rule if c['duty_rules'] else None,None,notes
    if any(not c['duty_rules'] and c['minimum_months'] for c in pieces):return None,None,None,['Compound experience has unclear scope']
    return None,None,{'reviewed':True,'all':pieces},notes
