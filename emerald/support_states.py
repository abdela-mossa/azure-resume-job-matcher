"""Only Final state names are automatic; other Boards workflow names require review."""
from datetime import datetime,timezone
from .errors import Invalid,PolicyRequired

STATES={'New','In Progress','Waiting for User','Resolved','Closed'}


def state_updates(changes,mappings):
    result=[]; previous=0; previous_time=None
    for change in changes:
        revision=change['revision']
        if type(revision) is not int or revision<=previous: raise Invalid('Invalid state revision order')
        previous=revision
        source=change['state']; state=mappings.get(source,source)
        if state not in STATES: raise PolicyRequired('Review Boards state mapping: '+source)
        try: when=datetime.fromisoformat(change['changed_at'].replace('Z','+00:00'))
        except (ValueError,AttributeError): raise Invalid('Invalid state transition time') from None
        if when.tzinfo is None or when>datetime.now(timezone.utc): raise Invalid('Invalid state transition time')
        if previous_time is not None and when<previous_time:
            raise Invalid('State transition times move backwards')
        previous_time=when
        result.append({'state':state,'revision':revision,'changed_at':when.astimezone(timezone.utc)})
    return result
