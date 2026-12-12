"""Bounded facts from Read text. No OCR, occupation catalogue or scoring."""
import re
from datetime import datetime,timezone
from .documents import bound_extracted_text
from .matching import term

MONTHS={name.lower():i for i,name in enumerate(
    ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],1)}
MONTH_NAME=r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
DATE=r'(?:'+MONTH_NAME+r'\.?[ \t,]+\d{4}|(?:0?[1-9]|1[0-2])/\d{4}|\d{4}-(?:0[1-9]|1[0-2]))'
RANGE=re.compile(r'(?<![\w/])(?P<start>'+DATE+r')[ \t]*(?:[-–—]|\bto\b)[ \t]*(?P<end>'+DATE+r'|Present|Current|Now)\b(?![-/]\d)',re.I)
HEADINGS={
    'education':{'education','educations','educations & certifications','education & certifications','education and certifications','academic qualifications','academic background','education & qualifications','qualifications'},
    'employment':{'experience','work experience','professional experience','employment','employment history','work history','career history','relevant experience','professional employment','work experiences'},
    'project':{'academic projects','course projects','student projects','projects','research experience'},
    'other':{'skills','technical skills','core skills','technical proficiencies','skills & technologies',
             'summary','professional summary','profile','objective','certifications','certifications & memberships','certifications and memberships','professional memberships','references','languages','interests'},
}


def phrase_in(text,phrase):
    if not phrase:return False
    if re.search(r'(?<![\w+#.])'+re.escape(term(phrase))+r'(?![\w+#]|\.\w)',term(text)):return True
    from .evidence_language import contains
    return contains(text,phrase)


def month_index(value,today):
    if value.casefold() in {'present','current','now'}: return today.year*12+today.month-1
    if '/' in value: month,year=map(int,value.split('/'))
    elif re.fullmatch(r'\d{4}-\d{2}',value): year,month=map(int,value.split('-'))
    else:
        name,year=value.replace('.','').replace(',',' ').split(); month=MONTHS[name[:3].lower()]; year=int(year)
    return year*12+month-1 if year>=1 else -1


def sections(text):
    """Keep explicit section boundaries; do not guess from typography or job names."""
    kind='unheaded'; lines=[]
    for line in text.splitlines():
        stripped=line.strip(); name,colon,tail=stripped.partition(':')
        heading=next((k for k,names in HEADINGS.items() if term(name) in names),None)
        if heading:
            if lines: yield kind,'\n'.join(lines)
            kind=heading; lines=[tail.strip()] if colon and tail.strip() else []
        else: lines.append(stripped)
    if lines: yield kind,'\n'.join(lines)


def explicit_skills(text,skill_terms,*,evidence=None):
    found=[]; occupied=[];seen=set()
    terms=sorted({s for canonical,spellings in skill_terms.items() for s in [canonical,*spellings]},key=lambda s:(-len(s),s))
    from .evidence_language import ACTIONS,plain
    from bisect import bisect_right
    contexts=[];offset=0;skill_section=False
    union=re.compile('|'.join(re.escape(term(s)).replace(r'\ ',r'\s+') for s in terms),re.I) if terms else None
    for raw in text.splitlines(keepends=True):
        line=raw.strip();name=line.partition(':')[0];heading=next((k for k,names in HEADINGS.items() if term(name) in names),None)
        if heading:skill_section=bool(re.search(r'\b(skills?|technologies|proficiencies|competencies)\b',name,re.I))
        listed=bool(union and not union.sub('',line).strip(' ,;|/·&:+.-'))
        claim=bool(re.search(r'\b(proficient|proficiency|experienced|experience|expertise|knowledge|skilled|competent|strong|familiar|trained|learned|studied|certified)\b',line,re.I))
        words=set(re.findall(r'[a-z]+',plain(line)));actions=any(words & values for values in ACTIONS.values())
        nonclaim=bool(re.search(r'\b(seeking|aspiring|interested in|requires|required|preferred|requirements?|wanted)\b',line,re.I))
        inline=bool(re.search(r'\b(skills?|languages?|tools|technologies|proficiencies)\s*:',line,re.I))
        contexts.append((offset,offset+len(raw),(skill_section or inline or listed or claim or actions) and not nonclaim))
        offset+=len(raw)
    starts=[x[0] for x in contexts]
    for skill in terms:
        if term(skill) in seen:continue
        expression=r'(?<![\w+#.])'+re.escape(term(skill)).replace(r'\ ',r'\s+')+r'(?![\w+#]|\.\w)'
        for match in re.finditer(expression,text,re.I):
            index=bisect_right(starts,match.start())-1
            if index<0 or not contexts[index][2]:continue
            prefix=text[max(0,match.start()-48):match.start()].split('\n')[-1]
            from .evidence_language import negation_view
            if re.search(r'\b(?:no|not|without|never)\b[^,;:.]{0,32}$',negation_view(prefix),re.I): continue
            if re.search(r'\b(?:learning|learn|interested in|heard about|attended a talk on|requirements?\s*:)\s*(?:\w+\s+){0,3}$',prefix,re.I):continue
            if skill.casefold()=='r' and re.match(r'\s*(?:&\s*d\b|-\s*squared\b|squared\b|and\s+d\b)',text[match.end():],re.I):continue
            from .skill_requirements import canonical
            if canonical(skill)=='active directory' and match.group().casefold()=='ad' and (match.group()!='AD' or re.match(r'\s+hoc\b',text[match.end():],re.I)):continue
            if canonical(skill)=='sql' and (re.match(r'\s+Server\b',text[match.end():],re.I) or re.search(r'Azure\s*$',prefix,re.I) and re.match(r'\s+Database\b',text[match.end():],re.I)):continue
            if canonical(skill)=='azure' and re.match(r'\s+(?:Data Factory|DevOps|SQL Database|Virtual Desktop|AI Search)\b',text[match.end():],re.I):continue
            if canonical(skill)=='artificial intelligence' and re.search(r'generative\s*$',prefix,re.I):continue
            if canonical(skill)=='accuracy' and re.search(r'\b(?:model|classification|prediction|training)\s*$',prefix,re.I):continue
            if canonical(skill)=='communication' and re.search(r'\b(?:network|radio|wireless|serial|satellite)\s*$',prefix,re.I):continue
            if canonical(skill)=='microsoft excel' and re.match(r'\s+in\b',text[match.end():],re.I):continue
            if any(match.start()<end and match.end()>start for start,end in occupied): continue
            occupied.append(match.span())
            if term(match.group()) not in seen:
                found.append(match.group());seen.add(term(match.group()))
                if evidence is not None:evidence.append({'wording':match.group(),'start':match.start(),'end':match.end()})
            break
    return found or None


def completed_education(chunks,codes,today,*,near_completion=False,evidence=None):
    result=[]; codes=sorted(set(codes),key=lambda s:(-len(s),s))
    # Expand exact degree abbreviations for recognition, not completion.
    abbreviations={r'\bdoctor of philosophy\b':'doctorate',r'\bdoctoral degree\b':'doctorate',
                   r'\bM\.?\s?Sc\.?\b':'master',r'\bM\.?S\.?\b':'master',
                   r'\bM\.?S\.?W\.?\b':'master in social work',r'\bB\.?S\.?W\.?\b':'bachelor in social work',
                   r'\bB\.?\s?Sc\.?\b':'bachelor',r'\bB\.?S\.?\b':'bachelor',
                   r'\bM\.?Eng\.?\b':'master',r'\bM\.?Tech\.?\b':'master',r'\bMBA\b':'master',
                   r'\bB\.?Eng\.?\b':'bachelor',r'\bB\.?Tech\.?\b':'bachelor',
                   r'\bJ\.?D\.?\b':'juris doctor',
                   r'\bPh\.?\s?D\.?\b':'doctorate'}
    for kind,content in chunks:
        content=re.sub(r'\b(?:post[ -]?graduate|graduate)\s+certificate\b|\bPGCert\b','postgraduate certificate',content,flags=re.I)
        content=re.sub(r'\bpost[ -]?graduate\s+diploma\b|\bPGDip\b','postgraduate diploma',content,flags=re.I)
        content=re.sub(r'\bM\.?S\.?\s+(Office|Excel|Azure|Word|SQL)\b',r'Microsoft \1',content,flags=re.I)
        for expression,replacement in abbreviations.items():content=re.sub(expression,replacement,content,flags=re.I)
        units=[]
        for block in re.split(r'\n[ \t]*\n',content):
            lines=block.splitlines()
            explicit=[line for line in lines if re.match(r'completed education\s*:',line,re.I)]
            units.extend(explicit)
            if kind=='education':
                remaining=[line for line in lines if line not in explicit]
                starts=[i for i,line in enumerate(remaining) if any(phrase_in(line,code) for code in codes)]
                if len(starts)>1:
                    units.extend('\n'.join(remaining[start:end]) for start,end in zip(starts,starts[1:]+[len(remaining)]))
                elif remaining: units.append('\n'.join(remaining))
        for block in units:
            explicit=bool(re.match(r'completed education\s*:',block,re.I))
            if kind!='education' and not explicit: continue
            if re.search(r'\b(preferred|required|requirements?|planning|intend)\b',block,re.I):continue
            if re.search(r'\b(incomplete|withdrawn|not|never|without|no)\b',block,re.I):continue
            ongoing=bool(re.search(r'\b(in progress|expected|pursuing|enrolled|candidate|coursework)\b',block,re.I))
            completed=explicit or bool(re.search(r'\b(completed|graduated|awarded|conferred)\b',block,re.I))
            # Owner clarification 2026-12-02: a named degree with a past
            # education date is a completion statement, absent contrary text.
            # A current/future month is not yet past; certificates stay distinct.
            past_date=False
            dated=list(re.finditer(DATE,block,re.I))
            if dated and any(month_index(x.group(),today)<0 for x in dated):continue
            if dated and month_index(dated[-1].group(),today)>today.year*12+today.month-1:continue
            current_month=bool(dated and month_index(dated[-1].group(),today)==today.year*12+today.month-1)
            if near_completion:
                if not current_month or completed:continue
            elif ongoing:continue
            if dated:past_date=month_index(dated[-1].group(),today)<today.year*12+today.month-1
            elif re.search(r'\b(?:19|20)\d{2}\b',block):
                past_date=max(map(int,re.findall(r'\b(?:19|20)\d{2}\b',block)))<today.year
            dated_qualification=any(phrase_in(block,c) for c in codes) and past_date
            # A named degree paired with an institution in Education is also a
            # declared credential, even when the CV omits dates. Do not infer a
            # missing date or treat a course/certificate as a degree.
            declared_degree=(not dated and not re.search(r'\b(?:19|20)\d{2}\b',block)
                and bool(re.search(r'\b(university|college|polytechnic|institute|school)\b',block,re.I))
                and any(phrase_in(block,c) for c in ('master','bachelor','doctorate',"master's", "bachelor's",'phd','ph.d.','juris doctor')))
            if not completed and not dated_qualification and not declared_degree and not near_completion:continue
            if any(int(year)>today.year for year in re.findall(r'\b(?:19|20)\d{2}\b',block)): continue
            matches=[]; spans=[]
            for code in codes:
                for m in re.finditer(r'(?<![\w])'+re.escape(term(code))+r'(?![\w])',term(block)):
                    if not any(m.start()<end and m.end()>start for start,end in spans):
                        matches.append(code); spans.append(m.span())
            # Do not apply one graduation statement to multiple qualifications.
            # A degree written in full and again as an abbreviation is one
            # credential, not two. Distinct degree levels still stay separate.
            def level(code):
                return next((v for v in ('master','bachelor','doctorate') if v in code),code)
            unique={level(code) for code in matches}
            if len(unique)==1 and not (matches[0]=='diploma' and re.search(r'\b(high school|secondary school)\b',block,re.I)):
                result.append(matches[0])
                if evidence is not None:
                    from .education_logic import credential_evidence
                    basis='owner_current_month_near_completion' if near_completion else 'explicit_completion' if completed else 'past_education_date' if dated_qualification else 'declared_degree_with_institution'
                    evidence.append(credential_evidence(block,matches[0],basis,today.isoformat()))
    return result or None


def role_record(block,kind,today):
    dates=[m for m in RANGE.finditer(block) if not re.match(r'^[-•*●▪◦‣]|^(duties|responsibilities)\s*:',block[block.rfind('\n',0,m.start())+1:m.start()].strip(),re.I)]
    title=None; duties=[]; collecting=False; ambiguous=False;bullet_active=False
    def continuation(value):
        return bool(bullet_active and duties and not re.search(r'[.!?;:]$',duties[-1])
                    and (value[:1].islower() or value.split()[0].isupper()))
    academic=kind=='project' or bool(re.search(r'\b(academic|coursework|course project|student project|university project)\b',block,re.I))
    for index,line in enumerate(block.splitlines()):
        line=line.strip()
        labelled=re.match(r'^(title|role|duties|responsibilities)\s*:\s*(.*)$',line,re.I)
        if labelled:
            label,value=labelled.groups()
            if label.casefold() in {'title','role'}:
                if title is not None: title=None; ambiguous=True; break
                match=RANGE.search(value)
                title=(value[:match.start()] if match else value).strip(' |,—–-') or None; collecting=False;bullet_active=False
                if title and re.search(r'\b(skills?|skillset|competencies)\b',title,re.I): title=None
            else:
                collecting=True
                if value: duties.append(value)
        elif (collecting or kind in {'employment','project'}) and re.match(r'^[-•*●▪◦‣]\s*',line):
            value=re.sub(r'^[-•*●▪◦‣]\s*','',line)
            if not re.match(r'^(skills?|technical skills|tools|technologies|qualifications|requirements|education)\s*:',value,re.I):
                duties.append(value);bullet_active=True
        elif collecting and line and not RANGE.search(line):
            if continuation(line):duties[-1]+=' '+line
            else:duties.append(line);bullet_active=False
        elif index==0 and not re.match(r'^(skills?|skillset|education|qualifications?|academic|course|project|dates?)\b',line,re.I):
            match=RANGE.search(line); candidate=line[:match.start()].strip(' |,—–-') if match else line
            if candidate and ':' not in candidate and not re.search(r'\b(skills?|skillset|competencies|knowledge)\b',candidate,re.I): title=candidate
        elif kind=='employment' and line and not RANGE.search(line):
            # PDF/Read paragraphs and DOCX formatting bullets do not necessarily
            # carry a textual bullet. Bind them only inside one dated role.
            if re.search(r'\b(analyst|engineer|developer|instructor|lecturer|consultant|administrator|specialist|manager|scientist)\b',line,re.I) and len(line.split())<=10 and not re.search(r'[.;:]|\b(developed|built|managed|analysed|analyzed|maintained)\b',line,re.I):
                if dates and title and RANGE.search(block.splitlines()[0]):title=line
                elif title is None:title=line
            elif not re.match(r'^(skills?|technical skills|tools|technologies|qualifications|requirements|education)\s*:',line,re.I):
                if continuation(line):duties[-1]+=' '+line
                else:duties.append(line);bullet_active=False
    period=None
    if len(dates)==1 and not ambiguous:
        start=month_index(dates[0]['start'],today); end=month_index(dates[0]['end'],today)
        if 0<=start<=end<=today.year*12+today.month-1:
            period={'start_month':start,'end_month':end,'source_dates':dates[0].group(),'precision':'month','derived':True}
    return {'title':title,'duties':duties,'academic':academic,'period':period}


def employment_records(chunks,today):
    records=[]
    for kind,content in chunks:
        if kind not in {'employment','project','unheaded'}: continue
        # Named employment sections may contain blank paragraph separators
        # inside a role. Date-bearing headers are the role boundaries instead.
        blocks=[content.strip()] if kind=='employment' else re.split(r'\n[ \t]*\n',content.strip())
        for block in blocks:
            if not block: continue
            lines=block.splitlines(); starts=[]
            # Split adjacent roles only at clear boundaries in a named section.
            if kind in {'employment','project'}:
                for i,line in enumerate(lines):
                    match=RANGE.search(line)
                    if match and re.match(r'^[-•*●▪◦‣]|^(duties|responsibilities)\s*:',line,re.I):continue
                    if match and line[:match.start()].strip() and not re.match(r'^dates?\s*:',line,re.I): starts.append(i)
                    elif match and not re.match(r'^dates?\s*:',line,re.I):
                        previous=lines[i-1].strip() if i else ''
                        header=(previous and len(previous.split())<=12 and not re.match(r'^[-•*●▪◦‣]',previous)
                                and not re.search(r'[.;:]|\b(built|managed|developed|implemented|maintained)\b',previous,re.I))
                        starts.append(i-1 if header else i)
                    elif re.match(r'^(title|role)\s*:',line,re.I): starts.append(i)
            starts=sorted(set(starts))
            if len(starts)>1 and all(len(list(RANGE.finditer('\n'.join(lines[start:end]))))==1
                for start,end in zip(starts,starts[1:]+[len(lines)])):
                blocks=['\n'.join(lines[start:end]) for start,end in zip(starts,starts[1:]+[len(lines)])]
            else: blocks=[block]
            records.extend(role_record(part,kind,today) for part in blocks)
    return records


def extract_facts(text,skill_terms,qualification_codes,as_of=None):
    text=bound_extracted_text(text).replace('\r\n','\n').replace('\r','\n')
    today=as_of or datetime.now(timezone.utc).date(); chunks=list(sections(text))
    skills=[];education=[];near=[]
    result={'skills':explicit_skills(text,skill_terms,evidence=skills),
            'education':completed_education(chunks,qualification_codes,today,evidence=education),
            'education_near_completion':completed_education(chunks,qualification_codes,today,near_completion=True,evidence=near),
            'employment':employment_records(chunks,today)}
    from .education_logic import additional_in_progress
    qualifications=education+near
    for q in additional_in_progress(chunks,today.isoformat()):
        if not any(x['qualification']==q['qualification'] and x.get('fields')==q.get('fields') for x in qualifications):qualifications.append(q)
    result.update(skill_evidence=skills,education_evidence=education+near,qualifications=qualifications)
    return result
