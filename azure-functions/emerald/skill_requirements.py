"""Bounded logical interpretation of reviewed skill fields, never job prose."""
import re
from .errors import Invalid

# Exact product-name spellings only; related technologies are not aliases.
from .evidence_language import ALIASES,normalize

def canonical(value):
    return normalize(value)

def requirement(value,depth=0):
    if not isinstance(value,str) or not value.strip() or len(value)>120 or depth>8:
        raise Invalid('Invalid recorded skill expression')
    text=re.sub(r"\band/or\b","or",value.strip(),flags=re.I)
    if re.match(r'^both\s+',text,re.I) and re.search(r'\s+and\s+',text,re.I):text=re.sub(r'^both\s+','',text,flags=re.I)
    # Only balanced outer parentheses and explicit AND/OR in a curated field.
    balance=0;split={'any':[],'all':[]};start=0
    for i,c in enumerate(text):
        if c=='(':balance+=1
        elif c==')':
            balance-=1
            if balance<0:raise Invalid('Unbalanced skill expression')
    if balance:raise Invalid('Unbalanced skill expression')
    if text.startswith('(') and text.endswith(')'):
        balance=0
        for i,c in enumerate(text):
            balance+=(c=='(')-(c==')')
            if balance==0:break
        if i==len(text)-1:return requirement(text[1:-1],depth+1)
    # Oxford lists ending in an explicit connective use that connective.
    for word,kind in [('or','any'),('and','all')]:
        if re.search(r',\s*'+word+r'\s+',text,re.I) and '(' not in text:
            parts=re.split(r',\s*'+word+r'\s+|,\s*',text,flags=re.I)
            return {kind:[requirement(p,depth+1) for p in parts]}
    balance=0;last=0;parts=[]
    for m in re.finditer(r'\(|\)|\s+(or|and)\s+',text,re.I):
        if m[0]=='(':balance+=1
        elif m[0]==')':balance-=1
        elif balance==0:split['any' if m[1].lower()=='or' else 'all'].append(m)
    for kind in ('any','all'):
        if split[kind]:
            parts=[];last=0
            for m in split[kind]:parts.append(text[last:m.start()]);last=m.end()
            parts.append(text[last:])
            # Explicit shared heads in curated technical requirements, e.g.
            # "relational and NoSQL databases" or "object-oriented and
            # asynchronous programming". Never complete arbitrary prose.
            heads={'programming':{'object-oriented','object oriented','asynchronous','functional','procedural','concurrent'},
                   'databases':{'relational','nosql','document','distributed'},
                   'data pipelines':{'batch','streaming'}}
            for head,modifiers in heads.items():
                if any(p.casefold().strip().endswith(' '+head) for p in parts):
                    parts=[p+' '+head if p.casefold().strip() in modifiers else p for p in parts]
            return {kind:[requirement(p,depth+1) for p in parts]}
    from .requirement_language import leaf_expression
    interpreted=leaf_expression(text)
    if interpreted is not None:return interpreted
    # ETL/ELT explicitly denotes alternatives in this reviewed technical field.
    if text.casefold()=='etl/elt':return {'any':[{'term':'ETL'},{'term':'ELT'}]}
    return {'term':text}

def leaves(node):
    if 'term' in node:return [node['term']]
    return [x for part in node.get('any',node.get('all',[])) for x in leaves(part)]

def fingerprint(node,policy):
    if 'term' in node:return ('term',policy.skill(node['term']))
    kind='any' if 'any' in node else 'all'
    return (kind,tuple(sorted(set(fingerprint(part,policy) for part in node[kind]))))

def evaluate(node,found,policy):
    if 'term' in node:
        key=policy.skill(node['term']);return key in found,([key] if key in found else [])
    rows=[evaluate(part,found,policy) for part in node.get('any',node.get('all',[]))]
    passed=any(v[0] for v in rows) if 'any' in node else all(v[0] for v in rows)
    return passed,sorted({key for ok,keys in rows if ok for key in keys})

def vocabulary(terms,jobs,*,aliases=None):
    result={}
    for value,spellings in terms.items():
        node=requirement(value)
        for leaf in leaves(node):result.setdefault(leaf,[])
        if 'term' in node:result[value].extend(spellings)
    for job in jobs:
        for value in job.get('required_skills') or []:
            for leaf in leaves(requirement(value)):result.setdefault(leaf,[])
    for phrase,target in {**ALIASES,**(aliases or {})}.items():
        if any(canonical(k)==canonical(target) for k in result):
            result.setdefault(phrase,[]);result.setdefault(target,[])
    return result
