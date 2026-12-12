"""Conservative Read line reconstruction; preserve content on ambiguous layout."""
from collections import Counter
import math,re
from .documents import bound_extracted_text

def extracted_text(result):
    original=bound_extracted_text(result.content)
    pages=getattr(result,'pages',None)
    if not isinstance(pages,(list,tuple)) or not pages or len(pages)>100:return original
    rendered=[]
    from .extraction import DATE
    date_expression=rf'(?:{DATE}|\d{{4}})(?:\s*[-–—]\s*(?:{DATE}|\d{{4}}|Present))?'
    try:
        for page in pages:
            lines=getattr(page,'lines',None)
            if not isinstance(lines,(list,tuple)) or not lines or len(lines)>10000:return original
            data=[]
            for index,line in enumerate(lines):
                text=line.content;poly=list(line.polygon)
                if not isinstance(text,str) or not text.strip() or len(poly)!=8:return original
                if any(type(v) not in (int,float) or not math.isfinite(v) for v in poly):return original
                xs=poly[::2];ys=poly[1::2];height=max(ys)-min(ys)
                if height<=0:return original
                data.append((sum(ys)/4,min(xs),height,index,text))
            rows=[]
            for item in sorted(data):
                if rows and abs(item[0]-rows[-1][0][0])<=min(item[2],rows[-1][0][2])*.45:rows[-1].append(item)
                else:rows.append([item])
            merged={};suppressed=set()
            for row in rows:
                ordered=sorted(row,key=lambda x:x[1])
                if len(ordered)>1:
                    # Only align a right-hand DATE column with one text line.
                    dates=[bool(re.fullmatch(date_expression,x[4].strip(),re.I)) for x in ordered]
                    if sum(not x for x in dates)==1 and not dates[0] and all(dates[1:]):
                        merged[ordered[0][3]]=' '.join(x[4].strip() for x in ordered)
                        suppressed.update(x[3] for x in ordered[1:])
            # Preserve provider reading order everywhere except a demonstrably
            # aligned date column. Do not reorder two independent text columns.
            rendered.extend(merged.get(x[3],x[4]) for x in sorted(data,key=lambda x:x[3]) if x[3] not in suppressed)
        candidate='\n'.join(rendered)
        # Reordering may not drop or manufacture any recognized tokens.
        if Counter(re.findall(r'\S+',candidate))!=Counter(re.findall(r'\S+',original)):return original
        return bound_extracted_text(candidate)
    except (AttributeError,TypeError,ValueError):return original
