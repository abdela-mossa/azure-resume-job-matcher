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
                if not {'[Content_Types].xml','word/document.xml'}.issubset(names): raise Invalid("Invalid DOCX.")
                characters=0
                for n in names:
                    if n.endswith(('.xml','.rels')):
                        xml=z.read(n)
                        if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper(): raise Invalid("Unsafe XML.")
                        node=ET.fromstring(xml)
                        if n.startswith('word/'):
                            characters+=sum(len(e.text or '') for e in node.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
                        if n.endswith('.rels') and any(e.get('TargetMode')=='External' for e in node): raise Invalid("External document content is not supported.")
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
            if image.format not in {'PNG','JPEG'} or image.width*image.height>25_000_000 or getattr(image,'n_frames',1)!=1:
                raise Invalid("Unsupported image.")
            image.verify()
        return {"type":"image"}
    except Invalid: raise
    except Exception: raise Invalid("The file is damaged or unsupported.") from None


def bound_extracted_text(text):
    if not isinstance(text,str) or len(text)>100000: raise Invalid("Extracted text exceeds processing limits.")
    return text
