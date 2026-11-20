"""Bounded facts from Read text. No OCR, occupation catalogue or scoring."""
import re
from datetime import datetime,timezone
from .documents import bound_extracted_text
from .matching import term

MONTHS={name.lower():i for i,name in enumerate(
    ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],1)}
MONTH_NAME=r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
DATE=r'(?:'+MONTH_NAME+r'\.?[ \t]+\d{4}|(?:0?[1-9]|1[0-2])/\d{4}|\d{4}-(?:0[1-9]|1[0-2]))'
RANGE=re.compile(r'(?<![\w/])(?P<start>'+DATE+r')[ \t]*(?:[-–—]|\bto\b)[ \t]*(?P<end>'+DATE+r'|Present)\b(?![-/]\d)',re.I)
HEADINGS={
    'education':{'education','academic qualifications','academic background','education & qualifications','qualifications'},
    'employment':{'experience','work experience','professional experience','employment','employment history','work history'},
    'project':{'academic projects','course projects','student projects','projects','research experience'},
    'other':{'skills','technical skills','core skills','technical proficiencies','skills & technologies',
             'summary','professional summary','profile','objective','certifications','references','languages','interests'},
}


def phrase_in(text,phrase):
    return bool(phrase and re.search(r'(?<![\w+#.])'+re.escape(term(phrase))+r'(?![\w+#.])',term(text)))


def month_index(value,today):
    if value.casefold()=='present': return today.year*12+today.month-1
    if '/' in value: month,year=map(int,value.split('/'))
    elif re.fullmatch(r'\d{4}-\d{2}',value): year,month=map(int,value.split('-'))
    else:
        name,year=value.replace('.','').split(); month=MONTHS[name[:3].lower()]; year=int(year)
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


def explicit_skills(text,skill_terms):
    found=[]; occupied=[]
    terms=sorted({s for canonical,spellings in skill_terms.items() for s in [canonical,*spellings]},key=lambda s:(-len(s),s))
    for skill in terms:
        expression=r'(?<![\w+#.])'+re.escape(term(skill)).replace(r'\ ',r'\s+')+r'(?![\w+#.])'
        for match in re.finditer(expression,text,re.I):
            prefix=text[max(0,match.start()-48):match.start()].split('\n')[-1]
            if re.search(r'\b(?:no|not|without|never)\b[^,;:.]{0,32}$',prefix,re.I): continue
            if any(match.start()<end and match.end()>start for start,end in occupied): continue
            found.append(match.group()); occupied.append(match.span())
    return found or None


def completed_education(chunks,codes,today):
    result=[]; codes=sorted(set(codes),key=lambda s:(-len(s),s))
    for kind,content in chunks:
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
            if re.search(r'\b(in progress|expected|pursuing|enrolled|candidate|coursework|incomplete|withdrawn|not|never|without|no)\b',block,re.I): continue
            if not explicit and not re.search(r'\b(completed|graduated|awarded|conferred)\b',block,re.I): continue
            if any(int(year)>today.year for year in re.findall(r'\b(?:19|20)\d{2}\b',block)): continue
            matches=[]; spans=[]
            for code in codes:
                for m in re.finditer(r'(?<![\w])'+re.escape(term(code))+r'(?![\w])',term(block)):
                    if not any(m.start()<end and m.end()>start for start,end in spans):
                        matches.append(code); spans.append(m.span())
            # Do not apply one graduation statement to multiple qualifications.
            if len(matches)==1 and not (matches[0]=='diploma' and re.search(r'\b(high school|secondary school)\b',block,re.I)):
                result.append(matches[0])
    return result or None


def role_record(block,kind,today):
    dates=list(RANGE.finditer(block)); title=None; duties=[]; collecting=False; ambiguous=False
    academic=kind=='project' or bool(re.search(r'\b(academic|coursework|course project|student project|university project)\b',block,re.I))
    for index,line in enumerate(block.splitlines()):
        line=line.strip()
        labelled=re.match(r'^(title|role|duties|responsibilities)\s*:\s*(.*)$',line,re.I)
        if labelled:
            label,value=labelled.groups()
            if label.casefold() in {'title','role'}:
                if title is not None: title=None; ambiguous=True; break
                match=RANGE.search(value)
                title=(value[:match.start()] if match else value).strip(' |,—–-') or None; collecting=False
                if title and re.search(r'\b(skills?|skillset|competencies)\b',title,re.I): title=None
            else:
                collecting=True
                if value: duties.append(value)
        elif (collecting or kind in {'employment','project'}) and re.match(r'^[-•*]\s+',line):
            value=re.sub(r'^[-•*]\s+','',line)
            if not re.match(r'^(skills?|technical skills|tools|technologies|qualifications|requirements|education)\s*:',value,re.I):
                duties.append(value)
        elif collecting and line and not RANGE.search(line): duties.append(line)
        elif index==0 and not re.match(r'^(skills?|skillset|education|qualifications?|academic|course|project|dates?)\b',line,re.I):
            match=RANGE.search(line); candidate=line[:match.start()].strip(' |,—–-') if match else line
            if candidate and ':' not in candidate and not re.search(r'\b(skills?|skillset|competencies|knowledge)\b',candidate,re.I): title=candidate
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
        for block in re.split(r'\n[ \t]*\n',content.strip()):
            if not block: continue
            lines=block.splitlines(); starts=[]
            # Split adjacent roles only at clear boundaries in a named section.
            if kind in {'employment','project'}:
                for i,line in enumerate(lines):
                    match=RANGE.search(line)
                    if match and line[:match.start()].strip() and not re.match(r'^dates?\s*:',line,re.I): starts.append(i)
                    elif re.match(r'^(title|role)\s*:',line,re.I): starts.append(i)
            if len(starts)>1 and all(len(list(RANGE.finditer('\n'.join(lines[start:end]))))==1
                for start,end in zip(starts,starts[1:]+[len(lines)])):
                blocks=['\n'.join(lines[start:end]) for start,end in zip(starts,starts[1:]+[len(lines)])]
            else: blocks=[block]
            records.extend(role_record(part,kind,today) for part in blocks)
    return records


def extract_facts(text,skill_terms,qualification_codes,as_of=None):
    text=bound_extracted_text(text).replace('\r\n','\n').replace('\r','\n')
    today=as_of or datetime.now(timezone.utc).date(); chunks=list(sections(text))
    return {'skills':explicit_skills(text,skill_terms),
            'education':completed_education(chunks,qualification_codes,today),
            'employment':employment_records(chunks,today)}
