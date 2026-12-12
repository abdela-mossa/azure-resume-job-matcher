"""Bounded full-document validation; never a replacement for the scan gate."""
from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile, BadZipFile
import xml.etree.ElementTree as ET
from .errors import Invalid

MAX_BYTES=5*1024*1024
MAX_XML=20*1024*1024


def validate_upload(data, filename, *, resume=True):
    """Pre-scan checks only: bounded bytes, extension and basic magic signatures."""
    if not data or len(data)>MAX_BYTES: raise Invalid('Choose a file of 5 MB or less with content.')
    ext=PurePosixPath(filename).suffix.lower()
    allowed={'.pdf','.docx'} if resume else {'.pdf','.png','.jpg','.jpeg'}
    if ext not in allowed: raise Invalid('Unsupported file type.')
    if ext=='.pdf' and (not data.startswith(b'%PDF-') or b'%%EOF' not in data[-1024:]):
        raise Invalid('This file does not look like a valid PDF. Export it as PDF and try again.')
    if ext=='.docx' and not data.startswith(b'PK\x03\x04'):
        raise Invalid('This DOCX signature is damaged or unsupported.')
    if ext=='.png' and not data.startswith(b'\x89PNG\r\n\x1a\n'): raise Invalid('Invalid PNG signature.')
    if ext in {'.jpg','.jpeg'} and not data.startswith(b'\xff\xd8\xff'): raise Invalid('Invalid JPEG signature.')
    # No ZIP/XML/image/PDF parser, decompression, page counting or OCR here.


def inert_hyperlink(element):
    from urllib.parse import urlsplit
    value=element.get('Target','')
    if element.get('Type')!='http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink':return False
    if not value or len(value)>8192 or any(ord(c)<32 or ord(c)==127 for c in value):return False
    try:
        parsed=urlsplit(value)
        if parsed.scheme.lower() in ('http','https'):
            return bool(parsed.hostname) and parsed.username is None and parsed.password is None
        return parsed.scheme.lower()=='mailto' and bool(parsed.path) and not parsed.netloc
    except ValueError:return False


def validate_document(data, filename, *, resume=True):
    if not data or len(data)>MAX_BYTES: raise Invalid("Choose a file of 5 MB or less with content.")
    ext=PurePosixPath(filename).suffix.lower()
    allowed={".pdf",".docx"} if resume else {".pdf",".png",".jpg",".jpeg"}
    if ext not in allowed: raise Invalid("Unsupported file type.")
    try:
        if ext==".pdf":
            import subprocess,sys,json
            if not data.startswith(b'%PDF-'): raise Invalid('Invalid PDF.')
            result=subprocess.run([sys.executable,'-B','-m','emerald.pdf_inspect'],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8,check=False)
            if result.returncode or len(result.stdout)>4096: raise Invalid('The PDF is encrypted, damaged, active or exceeds safe processing limits.')
            info=json.loads(result.stdout)
            if resume and info['pages']>5: raise Invalid('Resume PDFs must have at most five pages.')
            return info
        if ext==".docx":
            with ZipFile(BytesIO(data)) as z:
                entries=z.infolist(); names=[e.filename for e in entries]
                if len(entries)>1000 or len(set(names))!=len(names) or sum(e.file_size for e in entries)>MAX_XML:
                    raise Invalid("Unsafe document structure.")
                if any(e.flag_bits&1 or e.filename.startswith('/') or '..' in PurePosixPath(e.filename).parts for e in entries):
                    raise Invalid("Unsafe document structure.")
                if any('vba' in n.lower() or n.startswith(('word/embeddings/','word/activeX/')) for n in names): raise Invalid("Active document content is not supported.")
                if not {'[Content_Types].xml','_rels/.rels','word/document.xml'}.issubset(names): raise Invalid("Invalid DOCX.")
                rels=ET.fromstring(z.read('_rels/.rels'))
                nsrel='{http://schemas.openxmlformats.org/package/2006/relationships}'
                if rels.tag!=nsrel+'Relationships': raise Invalid('Invalid DOCX package relationships.')
                main=[e for e in rels if e.get('Type')=='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument']
                if len(main)!=1 or main[0].get('Target') not in ('word/document.xml','/word/document.xml') or main[0].get('TargetMode')=='External':
                    raise Invalid('Invalid DOCX main document relationship.')
                characters=0
                for n in names:
                    if n.endswith(('.xml','.rels')):
                        xml=z.read(n)
                        if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper(): raise Invalid("Unsafe XML.")
                        node=ET.fromstring(xml)
                        if n.startswith('word/'):
                            import re
                            word='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
                            instructions=' '.join(e.text or '' for e in node.iter(word+'instrText'))
                            instructions+=' '+' '.join(e.get(word+'instr','') for e in node.iter(word+'fldSimple'))
                            if re.search(r'\b(?:DDEAUTO|DDE|INCLUDETEXT|INCLUDEPICTURE|LINK)\b',instructions,re.I):
                                raise Invalid('External document fields are not supported.')
                            characters+=sum(len(e.text or '') for e in node.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
                        if n.endswith('.rels') and any(e.get('TargetMode')=='External' and not inert_hyperlink(e) for e in node): raise Invalid("External document content is not supported.")
                types=ET.fromstring(z.read('[Content_Types].xml'))
                if types.tag!='{http://schemas.openxmlformats.org/package/2006/content-types}Types' or not any(e.get('PartName')=='/word/document.xml' and e.get('ContentType')=='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml' for e in types): raise Invalid('Invalid DOCX content type.')
                node=ET.fromstring(z.read('word/document.xml'))
                ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
                if node.tag!=ns+'document': raise Invalid('Invalid DOCX structure.')
                text=''.join(e.text or '' for e in node.iter(ns+'t'))
                if characters>15000: raise Invalid("DOCX resumes must have at most 15,000 text characters.")
                return {"type":"docx","characters":characters}
        from PIL import Image
        with Image.open(BytesIO(data)) as image:
            if image.format not in {'PNG','JPEG'} or image.width*image.height>25_000_000 or image.n_frames!=1:
                raise Invalid("Unsupported image.")
            image.verify()
        return {"type":"image"}
    except Invalid: raise
    except Exception: raise Invalid("The file is damaged or unsupported.") from None


def bound_extracted_text(text):
    if not isinstance(text,str) or len(text)>100000: raise Invalid("Extracted text exceeds processing limits.")
    return text


def extraction_document(data,filename):
    """Strip external hyperlink targets/field instructions from a validated copy.

    Does not fetch anything, modify the registered original, or bypass its hash,
    Clean or structural gates. Visible text and character bounds are unchanged.
    """
    info=validate_document(data,filename)
    if info.get('type')!='docx':return data
    from xml.dom import minidom
    relns='http://schemas.openxmlformats.org/package/2006/relationships'
    word='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    output=BytesIO();before=[];after=[]
    with ZipFile(BytesIO(data)) as source,ZipFile(output,'w') as destination:
        for item in source.infolist():
            content=source.read(item.filename)
            if item.filename.endswith(('.xml','.rels')):
                node=ET.fromstring(content);changed=False
                document=minidom.parseString(content)
                if item.filename.endswith('.rels'):
                    for element in list(document.getElementsByTagNameNS(relns,'Relationship')):
                        if element.getAttribute('TargetMode')=='External':
                            # Validation above has already accepted only inert hyperlinks.
                            element.parentNode.removeChild(element);changed=True
                elif item.filename.startswith('word/'):
                    before.extend(e.text or '' for e in node.iter(word+'t'))
                    ns=word[1:-1]
                    for tag in ('hyperlink','fldSimple'):
                        for element in list(document.getElementsByTagNameNS(ns,tag)):
                            parent=element.parentNode
                            while element.firstChild:parent.insertBefore(element.firstChild,element)
                            parent.removeChild(element);changed=True
                    for tag in ('instrText','fldChar'):
                        for element in list(document.getElementsByTagNameNS(ns,tag)):
                            element.parentNode.removeChild(element);changed=True
                # Preserve original namespace declarations (including mc:Ignorable
                # prefixes). ET serialization would discard unused declarations.
                if changed:content=document.toxml(encoding='utf-8')
                if item.filename.startswith('word/') and not item.filename.endswith('.rels'):
                    after.extend(e.text or '' for e in ET.fromstring(content).iter(word+'t'))
                document.unlink()
            destination.writestr(item,content)
    safe=output.getvalue()
    if before!=after or validate_document(safe,filename)!=info:
        raise Invalid('Document text changed during safe extraction preparation.')
    return safe
