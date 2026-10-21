"""Documented count semantics only; no default public scope/window is invented."""
from .errors import Invalid

def processing_counts(events,start,end):
    if start is None or end is None or start>=end: raise Invalid('Explicit reporting window required')
    counts={'completed':0,'failed':0}
    for event in events:
        if start<=event['time']<end and event['state'] in counts:
            counts[event['state']]+=1
    # Completed with no matches still counts completed. Pending is not a failure.
    return counts
