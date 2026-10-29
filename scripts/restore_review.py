"""Offline reconciliation decisions only. Never connects, restores, deletes or reopens."""
from datetime import timedelta


def review_record(restored, surviving, now):
    """Require a surviving authoritative history outside the restored database.

    Output is a review plan, not deletion confirmation or permission to replay work.
    A missing ledger entry cannot establish that an old record is still live.
    """
    result={'id':restored['id'],'replay_allowed':False,'reopen_allowed':False}
    if not surviving or surviving.get('history_complete') is not True:
        return {**result,'action':'hold','reason':'Surviving history incomplete'}
    if surviving.get('deleted') is True:
        return {**result,'action':'delete','reason':'Previously deleted; suppress restored work'}
    if restored['kind']=='resume':
        expiry=restored['expires_at']
        if surviving.get('expires_at') is None:
            return {**result,'action':'hold','reason':'Original expiry unverified'}
        expiry=min(expiry,surviving['expires_at'])
        return {**result,'deadline':expiry,'action':'delete' if expiry<=now else 'review'}
    closures=[v for v in (restored.get('first_closed_at'),surviving.get('first_closed_at')) if v is not None]
    if surviving.get('closure_conflict') is True:
        return {**result,'action':'hold','reason':'Closure conflict'}
    if closures:
        deadline=min(closures)+timedelta(days=30)
        return {**result,'deadline':deadline,'action':'delete' if deadline<=now else 'review'}
    return {**result,'action':'review','reason':'Complete surviving history reports open case'}
