"""Operator-only evidence helpers. Importing this module never contacts Azure."""
from datetime import datetime,timezone,timedelta
from pathlib import Path
import json
import uuid

def checked_approval(path,operation,*,now=None):
    record=json.loads(Path(path).read_text(encoding='utf-8'))
    return validate_approval(record,operation,now=now)

def validate_approval(record,operation,*,now=None):
    now=now or datetime.now(timezone.utc)
    if record.get('approved') is not True or record.get('operator')!='Abdela' or record.get('operation')!=operation:
        raise ValueError('Explicit Abdela operation approval required')
    for key in ('subscriptionId','operatorObjectId'): uuid.UUID(record[key])
    checked=datetime.fromisoformat(record['verifiedUtc'].replace('Z','+00:00'))
    expiry=datetime.fromisoformat(record['expiresUtc'].replace('Z','+00:00'))
    if checked.tzinfo is None or expiry.tzinfo is None or not now-timedelta(hours=1)<=checked<=now<expiry<=checked+timedelta(hours=1):
        raise ValueError('Fresh, bounded operator evidence required')
    return record

def operator_identity(record):
    from scripts.recovery import az
    # Explicit interactive owner login must already exist; no login or permissions changed here.
    actual=az('ad','signed-in-user','show','--query','id','--output','json')
    if actual!=record['operatorObjectId']: raise ValueError('Authenticated operator differs from approval')
    actual_subscription=az('account','show','--query','id','--output','json')
    if actual_subscription!=record['subscriptionId']: raise ValueError('Select the approved subscription manually first')

def write_private_report(path,value):
    # No overwrite and no resume text, cookies, mail contents or tokens in this report.
    with Path(path).open('x',encoding='utf-8') as stream:
        json.dump(value,stream,indent=2); stream.write('\n')
