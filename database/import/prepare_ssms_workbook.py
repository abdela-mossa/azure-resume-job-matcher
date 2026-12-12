"""Offline XLSM reader for SSMS SQLCMD. No credentials or database connection."""
from pathlib import Path
from datetime import date
import argparse,hashlib,json,re,uuid
from workbook_reader import read_records
from requirements_mapper import VERSION,usable

def read_nonce(path):
 raw=path.read_bytes()
 # SSMS output may be UTF-16 LE with/without BOM, or UTF-8.
 encoding='utf-16' if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-16-le' if b'\x00' in raw[:100] else 'utf-8-sig'
 values=re.findall(r'\b[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\b',raw.decode(encoding))
 if len(values)!=1:raise ValueError('One fresh SSMS execution nonce is required')
 return uuid.UUID(values[0])
def prepare(workbook,start,end,nonce_file,output):
 nonce=read_nonce(nonce_file);rows,digest=read_records(source=workbook,start_date=start,end_date=end)
 payload=json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode('utf-16-le')
 # Hex is DATA, not executable SQL text; source content cannot become SQLCMD commands/variables.
 text="-- GENERATED DATA ONLY; overwritten from the local workbook on each run.\n"
 text+="DECLARE @workbookRunNonce uniqueidentifier='"+str(nonce)+"';\n"
 text+="DECLARE @source nvarchar(max)=CONVERT(nvarchar(max),0x"+payload.hex()+");\n"
 text+="DECLARE @expectedRows int="+str(len(rows))+",@expectedEligible int="+str(sum(x['eligible'] for x in rows))+";\n"
 text+="DECLARE @payloadHash varchar(64)='"+hashlib.sha256(payload).hexdigest()+"';\n"
 text+="DECLARE @startDate date='"+start.isoformat()+"',@endDate date='"+end.isoformat()+"';\n"
 tmp=output.with_name(output.name+'.'+uuid.uuid4().hex+'.tmp');tmp.write_text(text,encoding='utf-8-sig');tmp.replace(output)
 print(json.dumps({'offline_workbook_read':'PASS','workbook':str(workbook),'workbook_sha256':digest,'records':len(rows),'eligible':sum(x['eligible'] for x in rows),'database_connections':0,'reader_version':VERSION,'source_selected_scorable':sum(usable(x['details']) for x in rows if x['eligible']),'source_selected_without_requirements':[x['id'] for x in rows if x['eligible'] and not usable(x['details'])]}))
 return text
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--workbook',type=Path,required=True);p.add_argument('--start-date',type=date.fromisoformat,required=True);p.add_argument('--end-date',type=date.fromisoformat,required=True);p.add_argument('--nonce-file',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 prepare(a.workbook,a.start_date,a.end_date,a.nonce_file,a.output)
