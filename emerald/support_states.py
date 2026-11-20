"""Approved support reconciliation. No email content or external service calls."""
from datetime import datetime, timezone
from .errors import Invalid, PolicyRequired

STATES={'New','In progress','Waiting for requester','Closed'}


def state_updates(changes,mappings):
    result=[]
    for change in changes:
        revision=change['revision']
        if type(revision) is not int or revision<1: raise Invalid('Invalid state revision')
        source=change['state']
        # Approved exception; actual process names and all other mappings stay explicit.
        state=mappings.get(source,'In progress' if source=='Resolved' else None)
        if state not in STATES or (source=='Resolved' and state!='In progress'):
            raise PolicyRequired('Review Boards state mapping')
        try: when=datetime.fromisoformat(change['changed_at'].replace('Z','+00:00'))
        except (ValueError,AttributeError): raise Invalid('Invalid state transition time') from None
        if when.tzinfo is None or when>datetime.now(timezone.utc): raise Invalid('Invalid state transition time')
        result.append({'state':state,'revision':revision,'changed_at':when.astimezone(timezone.utc),'source_state':source})
    # Delivery order is not history order. Conflicting revisions are retained for reconciliation.
    return sorted(result,key=lambda event:event['revision'])


def reconcile(current,state,revision,changed_at,conflict=False):
    """Pure decision logic; called under a SQL parent-row lock for a NEW event only.

    ClosedAt is the earliest observed closure, never a claim of verified handling.
    ReplyEvidenceRecordedAt is server-generated, preventing retroactive validation.
    """
    result=dict(current)
    closed=current['ClosedAt']
    if state=='Closed':
        result['ClosedAt']=min(closed,changed_at) if closed else changed_at
    stale=revision<=current['BoardRevision']
    backwards=current['BoardStateChangedAt'] is not None and changed_at<current['BoardStateChangedAt']
    if conflict or stale or backwards:
        if conflict and current['State']=='Closed': result['State']='In progress'
        result['HistoryIssue']=True
        result['ReconciliationRequired']=True
        result['BoardRevision']=max(revision,current['BoardRevision'])
        return result,False
    if current['DeletionStartedAt'] is not None:
        return result,False  # Never resurrect a case already being deleted.
    eligible=state=='Closed' and all(current[name] is not None and current[name]<=changed_at
        for name in ('GmailReplyConfirmedAt','HandlingCompletedAt','ReplyEvidenceRecordedAt'))
    result['BoardRevision']=revision
    result['BoardStateChangedAt']=changed_at
    if state=='Closed':
        result['State']='Closed' if eligible else 'In progress'
        result['PrematureClosure']=not eligible
        if eligible: result['ValidClosedAt']=changed_at
    else:
        result['State']=state
        if closed is not None: result['RetentionHold']=True
    result['ReconciliationRequired']=bool(result['PrematureClosure'] or result['HistoryIssue'] or result['RetentionHold'])
    return result,eligible
