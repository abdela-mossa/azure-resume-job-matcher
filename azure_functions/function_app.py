"""Dedicated B1 Functions entry points; no HTTP matching endpoint."""
import json
import uuid
import logging
import os
import azure.functions as func
from emerald.runtime import get_backend
from emerald.azure_adapters import EventGridAdapter
from emerald.security import event_log

app=func.FunctionApp()
logger=logging.getLogger('emerald.functions')

@app.event_grid_trigger(arg_name='event')
def malware_scan_result(event: func.EventGridEvent):
    try:
        backend=get_backend(); backend.require_serving()
        EventGridAdapter(backend.settings.scan_topic,backend.repo).handle_authenticated_trigger(event)
    except Exception:
        raise RuntimeError('Scan event rejected; reference '+str(uuid.uuid4())) from None

@app.queue_trigger(arg_name='message',queue_name='%EMERALD_QUEUE%',connection='ProcessingQueue')
def resume_worker(message: func.QueueMessage):
    reference=str(uuid.uuid4())
    try:
        body=json.loads(message.get_body())
        uid=str(uuid.UUID(body['id']))
        get_backend().process(uid)
        event_log(logger,'completed',reference)
    except Exception:
        event_log(logger,'failed',reference)
        # Host receives a safe exception only, not resume/parser/SDK details.
        raise RuntimeError('Processing failed; reference '+reference) from None

@app.timer_trigger(arg_name='timer',schedule='0 */1 * * * *',run_on_startup=False,use_monitor=True)
def deliver_outbox(timer: func.TimerRequest):
    if os.environ.get('EMERALD_SERVING_ENABLED')!='true': return
    try: get_backend().pump()
    except Exception: raise RuntimeError('Outbox delivery needs retry or reconciliation') from None

@app.timer_trigger(arg_name='timer',schedule='0 0 * * * *',run_on_startup=False,use_monitor=True)
def hourly_cleanup(timer: func.TimerRequest):
    if os.environ.get('EMERALD_SERVING_ENABLED')!='true': return
    try: get_backend().cleanup()
    except Exception: raise RuntimeError('Cleanup needs retry') from None

@app.queue_trigger(arg_name='message',queue_name='%EMERALD_QUEUE%-poison',connection='ProcessingQueue')
def poison_alert(message: func.QueueMessage):
    logger.error('Poison work requires operator investigation; reference %s',str(uuid.uuid4()))
    # Acknowledge without recursive poison queues. A configured log alert must notify IT.
