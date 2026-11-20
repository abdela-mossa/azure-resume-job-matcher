"""Bounded numeric operational measurements; never personal data or SDK exceptions."""
import json
import logging

NAMES = {'processing_completed','processing_failed','processing_duration_ms','queue_delay_ms',
         'outbox_lease_lost','waiting_count','outbox_failures','retention_due','retention_holds',
         'standby_observed','standby_dependency_failed','request_duration_ms','poison_count','cleanup_failed','boards_sync_failed','poison_received'}


def measurement(name,value):
    if name not in NAMES or type(value) is not int or not 0<=value<=2**53:
        raise ValueError('Invalid operational measurement')
    # Warning survives host.json's privacy-conscious default warning log level.
    logging.getLogger('emerald.metrics').warning('emerald_metric %s',json.dumps({'metric':name,'value':value},separators=(',',':')))
