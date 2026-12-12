"""Create original synthetic examples; no credentials, provider calls or real CVs."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
import json

ROOT = Path(__file__).resolve().parents[1]
HEADERS = ['Record ID','Job ID','Job title','Company','Location','Work arrangement',
           'Required & Preferred Skills','Experience level','Education requirement',
           'Salary (if available)','Job Description & Duties','Posting date','Source URL','Application URL']
TEXT = """Alex Example
Synthetic demonstration resume; no real person or employer.
SKILLS
Python, SQL, Power BI, Excel, Active Directory, Azure, Linux, technical support.
EXPERIENCE
Data Analyst, Example Cooperative
Jan 2022 - Dec 2025
Built dashboards, analysed datasets using Python and SQL, and automated reports in Power BI.
Cloud Support Engineer, Example Systems
Jan 2020 - Dec 2021
Resolved Azure and Linux incidents, managed Active Directory users, and documented troubleshooting.
EDUCATION
Bachelor of Science in Computer Science, Example University, 2019
"""

def docx(text):
    from io import BytesIO
    out = BytesIO()
    parts = {
        '[Content_Types].xml': '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
        '_rels/.rels': '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        'word/document.xml': '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join('<w:p><w:r><w:t xml:space="preserve">'+escape(line)+'</w:t></w:r></w:p>' for line in text.splitlines())+'</w:body></w:document>',
    }
    with ZipFile(out, 'w', ZIP_DEFLATED) as z:
        for name, value in parts.items(): z.writestr(name, value)
    return out.getvalue()

def pdf(text):
    # Original single-page PDF with a standard font, selectable text and valid xref.
    lines = ['BT /F1 10 Tf 40 750 Td 14 TL']
    for line in text.splitlines():
        line = line.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
        lines.append('('+line+') Tj T*')
    stream = ('\n'.join(lines)+'\nET').encode('ascii')
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
    out = bytearray(b'%PDF-1.4\n'); offsets = [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out)); out.extend(f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n')
    start = len(out); out.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for offset in offsets[1:]: out.extend(f'{offset:010d} 00000 n \n'.encode())
    out.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    return bytes(out)

def main():
    import sys
    sys.path.insert(0, str(ROOT/'database/import'))
    from requirements_mapper import mapped_fields
    from openpyxl import Workbook
    definitions = [
        ('JOB-SAMPLE-001','Data Analyst','Toronto, Canada','Required: Python or R; SQL; Power BI or Metabase. Preferred: Excel.','1 year data analysis experience','Bachelor of Science in Computer Science required','Built dashboards and automated analytical reports.'),
        ('JOB-SAMPLE-002','Cloud Support Engineer','Seattle, United States','Required: Azure; Active Directory; Linux. Preferred: PowerShell.','1 year cloud support experience','Not stated','Troubleshoot cloud incidents and maintain technical documentation.'),
        ('JOB-SAMPLE-003','Senior Security Engineer','London, United Kingdom','Required: security clearance; penetration testing. Preferred: Python.','5 years security engineering experience','Master of Science in Cybersecurity required','Lead penetration testing and secure operations.'),
    ]
    jobs=[]; wb=Workbook(); sheet=wb.active; sheet.title='Job Postings'; sheet.append(HEADERS)
    for ident,title,location,skills,experience,education,duties in definitions:
        facts={'skills_source_text':skills,'experience_level':experience,'education_source_text':education,'job_description_and_duties':duties}
        fields,_=mapped_fields(facts)
        job=dict(facts,**fields,job_id=ident,title=title,company='Example Cooperative',location=location,
                 source_url='https://example.org/jobs/'+ident,url='https://example.org/jobs/'+ident,
                 active=ident!='JOB-SAMPLE-003',salary_min='90000',salary_max='110000',salary_currency='CAD',salary_period='annual',posting_date='2026-12-01')
        jobs.append(job)
        sheet.append([ident,ident,title,'Example Cooperative',location,'Hybrid',skills,experience,education,'CAD $90,000 - $110,000 per year',duties,'2026-12-01',job['source_url'],job['url']])
    out=ROOT/'samples';out.mkdir(exist_ok=True)
    (out/'resume.txt').write_text(TEXT,encoding='utf-8')
    (out/'resume.docx').write_bytes(docx(TEXT));(out/'resume.pdf').write_bytes(pdf(TEXT))
    (out/'jobs.json').write_text(json.dumps(jobs,indent=2)+'\n',encoding='utf-8')
    wb.save(out/'jobs.xlsx')
    print('SYNTHETIC_SAMPLES_CREATED; real_records=0; service_calls=0')

if __name__=='__main__':main()
