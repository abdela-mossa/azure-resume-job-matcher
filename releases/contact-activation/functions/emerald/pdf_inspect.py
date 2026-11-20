"""Bounded child-process PDF inspection; bytes use stdin, never a saved resume file."""
import json
import sys


def inspect(data):
    import re,zlib
    from io import BytesIO
    from pypdf import PdfReader
    budget=20*1024*1024
    for stream in re.finditer(rb'stream\r?\n(.*?)\r?\nendstream',data,re.S):
        content=stream[1]
        if len(content)>2 and content[0]==0x78:
            try:
                expanded=zlib.decompressobj().decompress(content,budget+1)
                budget-=len(expanded)
                if budget<0: raise ValueError('Expanded content limit')
            except zlib.error: pass
    if any(marker in data for marker in (b'/ASCII85Decode',b'/LZWDecode',b'/RunLengthDecode')):
        raise ValueError('Unsupported encoded content')
    reader=PdfReader(BytesIO(data),strict=True)
    if reader.is_encrypted: raise ValueError('Encrypted files are not supported')
    if len(reader.xref)>10000 or sum(len(v) for v in reader.xref.values())>10000: raise ValueError('Object limit')
    pages=len(reader.pages)
    if pages>100: raise ValueError('Document inspection page limit')
    root=reader.trailer['/Root']
    if any(k in root for k in ('/OpenAction','/AA')) or '/EmbeddedFiles' in root.get('/Names',{}): raise ValueError('Active content')
    for page in reader.pages:
        if any(k in page for k in ('/AA','/JavaScript')): raise ValueError('Active content')
    if any(k in data for k in (b'/JavaScript',b'/Launch',b'/RichMedia',b'/EmbeddedFile')): raise ValueError('Active content')
    return {'type':'pdf','pages':pages}

if __name__=='__main__':
    try:
        if sys.platform!='win32':
            import resource
            resource.setrlimit(resource.RLIMIT_AS,(384*1024**2,384*1024**2))
            resource.setrlimit(resource.RLIMIT_CPU,(5,5))
        data=sys.stdin.buffer.read(5*1024*1024+1)
        if len(data)>5*1024*1024: raise ValueError('File limit')
        print(json.dumps(inspect(data)))
    except Exception:
        print(json.dumps({'error':'The PDF is encrypted, damaged, active or exceeds safe processing limits.'}))
        sys.exit(1)
