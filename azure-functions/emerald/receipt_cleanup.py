"""Original scoped extraction cleanup with safe, fixed failure boundaries."""
from datetime import datetime,timedelta
import json,logging,uuid
from .errors import Invalid,Unavailable
from .security import utcnow

def run(adapter,*,upload_ids=None,upload_deadlines=None):
    from azure.core import MatchConditions
    stage='RC01_SCOPE'
    try:
        if upload_ids is None or len(upload_ids)>10:raise Invalid('Bounded extraction cleanup scope required')
        allowed={str(uuid.UUID(str(x))) for x in upload_ids}
        if not allowed:return
        if not isinstance(upload_deadlines,dict) or set(upload_deadlines)!=allowed:
            raise Invalid('Original extraction deadlines required')
        count=0;stage='RC02_LIST'
        for item in adapter.journal.list_blobs(name_starts_with='extraction/'):
            from .regional_custody import CLOSED_RECEIPTS,skip_closed_receipt
            if item.name in CLOSED_RECEIPTS:
                skip_closed_receipt(allowed)
                continue
            count+=1
            if count>500:raise Unavailable('Extraction journal enumeration requires reconciliation')
            stage='RC03_READ'
            blob=adapter.journal.get_blob_client(item.name)
            receipt=json.loads(blob.download_blob(etag=item.etag,match_condition=MatchConditions.IfNotModified).readall())
            if receipt.get('upload_id') not in allowed:
                stage='RC02_LIST';continue
            stage='RC04_LIFECYCLE'
            submitted=datetime.fromisoformat(receipt['submitted_at']);expiry=datetime.fromisoformat(receipt['expires_at'])
            if submitted.tzinfo is None or expiry.tzinfo is None:raise Invalid('UTC extraction lifecycle required')
            if expiry!=upload_deadlines[receipt['upload_id']] or submitted>=expiry or submitted>utcnow():
                raise Unavailable('Original extraction lifecycle mismatch')
            stage='RC05_ENDPOINT'
            if receipt.get('endpoint')!=adapter.endpoint:raise Unavailable('Extraction endpoint mismatch')
            stage='RC06_STATE'
            if receipt.get('state') not in ('pending','confirmed','uncertain'):raise Invalid('Unknown extraction cleanup state')
            if receipt['state']!='confirmed' and utcnow()-submitted<timedelta(minutes=5) and expiry>utcnow():
                raise Unavailable('Extraction lease remains active')
            etag=item.etag
            stage='RC07_CONFIRMATION'
            if receipt['state']=='confirmed':
                if not receipt.get('result_id') or not receipt.get('confirmed_at'):raise Unavailable('Extraction confirmation missing')
                uuid.UUID(receipt['result_id']);confirmed=datetime.fromisoformat(receipt['confirmed_at'])
                if confirmed.tzinfo is None or not submitted<=confirmed<=utcnow():raise Invalid('Extraction confirmation time invalid')
            if receipt['state']!='confirmed':
                if not receipt.get('result_id'):raise Unavailable('Uncertain extraction requires reconciliation')
                rid=str(uuid.UUID(receipt['result_id']))
                stage='RC08_VERSION'
                blob.get_blob_properties(etag=etag,match_condition=MatchConditions.IfNotModified)
                stage='RC09_PROVIDER_DELETE'
                adapter.client.delete_analyze_result('prebuilt-read',rid)
                receipt['state']='confirmed';receipt['confirmed_at']=utcnow().isoformat()
                stage='RC10_SAVE_CONFIRMATION'
                result=blob.upload_blob(json.dumps(receipt),overwrite=True,etag=etag,match_condition=MatchConditions.IfNotModified)
                etag=result['etag']
            stage='RC11_JOURNAL_DELETE'
            if expiry<=utcnow():blob.delete_blob(etag=etag,match_condition=MatchConditions.IfNotModified)
            stage='RC02_LIST'
    except Exception as error:
        status=getattr(error,'status_code',None)
        category=('AUTH' if status in (401,403) else 'MISSING' if status==404 else 'VERSION' if status==412
                  else 'TIMEOUT' if isinstance(error,TimeoutError) else 'GUARD' if isinstance(error,(Invalid,Unavailable)) else 'OTHER')
        # Only fixed code plus generated safe reference; never message, input,
        # SQL, provider ID, endpoint, credential or document content.
        logging.getLogger('emerald.cleanup').warning('cleanup_receipt_failed stage=%s reference=%s',stage+'_'+category,str(uuid.uuid4()))
        raise
