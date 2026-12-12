"""Dedicated-plan Functions entry points; no HTTP matching endpoint."""
import json
import uuid
import logging
import os
import azure.functions as func
from emerald.runtime import get_backend
from emerald.azure_adapters import EventGridAdapter
from emerald.security import event_log
from emerald.telemetry import measurement
from emerald.outbox_diagnostics import outbox_attempt,outbox_stage

app=func.FunctionApp()
logger=logging.getLogger('emerald.functions')

@app.event_grid_trigger(arg_name='event')
def malware_scan_result(event: func.EventGridEvent):
    try:
        backend=get_backend(); backend.require_worker(); backend.require_component('scan')
        EventGridAdapter(backend.settings.scan_topic,backend.repo,backend.settings,backend.blobs).handle_authenticated_trigger(event)
    except Exception:
        raise RuntimeError('Scan event rejected; reference '+str(uuid.uuid4())) from None

@app.queue_trigger(arg_name='message',queue_name='%EMERALD_QUEUE%',connection='ProcessingQueue')
def resume_worker(message: func.QueueMessage):
    reference=str(uuid.uuid4())
    try:
        body=json.loads(message.get_body())
        uid=str(uuid.UUID(body['id']))
        backend=get_backend()
        from emerald.origin import require_queue_binding
        require_queue_binding(backend.settings,os.environ)
        if backend.process(uid): event_log(logger,'completed',reference)
    except Exception:
        event_log(logger,'failed',reference)
        # Host receives a safe exception only, not resume/parser/SDK details.
        raise RuntimeError('Processing failed; reference '+reference) from None

@app.timer_trigger(arg_name='timer',schedule='0 */1 * * * *',run_on_startup=False,use_monitor=True)
def deliver_outbox(timer: func.TimerRequest):
    if os.environ.get('EMERALD_WORKERS_ENABLED')!='true': return
    with outbox_attempt():
        try:
            mode=os.environ.get('EMERALD_OUTBOX_MODE','all')
            scopes={'resume-process-only':{'resume_only':True},
                    'support-only':{'support_only':True},
                    'support-text-only':{'support_text_only':True},'all':{}}
            if mode=='support-final-only':
                from emerald.final_support import request_id
                scopes[mode]={'final_request_id':request_id(os.environ.get('EMERALD_SUPPORT_REQUEST_ID'))}
            if mode=='support-active-text-only':
                from emerald.final_support import activation_utc
                boundary=os.environ.get('EMERALD_SUPPORT_ACCEPT_FROM_UTC')
                activation_utc(boundary)
                scopes[mode]={'accept_from_utc':boundary}
            if mode=='resume-and-active-support':
                from emerald.dispatch import resume_and_active_support
                from emerald.final_support import activation_utc
                boundary=os.environ.get('EMERALD_SUPPORT_ACCEPT_FROM_UTC')
                activation_utc(boundary)
                outbox_stage('OD01')
                resume_and_active_support(get_backend(),boundary)
                return
            if mode=='resume-and-active-text-only':
                from emerald.dispatch import resume_and_active_text
                from emerald.final_support import activation_utc
                boundary=os.environ.get('EMERALD_SUPPORT_ACCEPT_FROM_UTC')
                activation_utc(boundary)  # Fail closed before backend composition.
                outbox_stage('OD01')
                resume_and_active_text(get_backend(),boundary)
                return
            if mode not in scopes:raise RuntimeError('Invalid outbox mode')
            outbox_stage('OD01')
            get_backend().pump(**scopes[mode])
        except Exception: raise RuntimeError('Outbox delivery needs retry or reconciliation') from None

@app.timer_trigger(arg_name='timer',schedule='0 0 * * * *',run_on_startup=False,use_monitor=True)
def hourly_cleanup(timer: func.TimerRequest):
    if os.environ.get('EMERALD_WORKERS_ENABLED')!='true': return
    try: get_backend().cleanup()
    except Exception:
        measurement('cleanup_failed',1)
        raise RuntimeError('Cleanup needs retry') from None

@app.queue_trigger(arg_name='message',queue_name='%EMERALD_QUEUE%-poison',connection='ProcessingQueue')
def poison_alert(message: func.QueueMessage):
    import hashlib
    reference=str(uuid.UUID(bytes=hashlib.sha256(message.id.encode()).digest()[:16]))
    try:
        backend=get_backend(); backend.require_worker()
        try: uid=str(uuid.UUID(json.loads(message.get_body())['id']))
        except (ValueError,KeyError,TypeError): uid=None
        backend.repo.record_poison(reference,uid)
        measurement('poison_received',1)
    except Exception:
        raise RuntimeError('Poison receipt requires retry; reference '+reference) from None

@app.timer_trigger(arg_name='timer',schedule='0 */5 * * * *',run_on_startup=False,use_monitor=True)
def synchronize_support(timer: func.TimerRequest):
    if os.environ.get('EMERALD_WORKERS_ENABLED')!='true' or os.environ.get('EMERALD_SUPPORT_ENABLED')!='true': return
    try: get_backend().sync_support()
    except Exception:
        measurement('boards_sync_failed',1)
        raise RuntimeError('Support state synchronization requires attention') from None

@app.timer_trigger(arg_name='timer',schedule='0 */5 * * * *',run_on_startup=False,use_monitor=True)
def operational_measurements(timer: func.TimerRequest):
    if os.environ.get('EMERALD_WORKERS_ENABLED')!='true': return
    stage='M01'
    try:
        backend=get_backend()
        stage='M02'
        backend.require_worker()
        stage='M03'
        counts=backend.repo.operational_counts()
        stage='M04'
        for name,value in counts.items(): measurement(name,int(value))
    except Exception:
        # Identify the failed boundary without logging SDK details, SQL or settings.
        reference=str(uuid.uuid4())
        logger.error('operational_measurements_failed stage=%s reference=%s',stage,reference)
        raise RuntimeError('Operational measurements unavailable; reference '+reference+'; stage '+stage) from None

@app.timer_trigger(arg_name='timer',schedule='0 */5 * * * *',run_on_startup=False,use_monitor=True)
def standby_observation(timer: func.TimerRequest):
    if os.environ.get('EMERALD_BACKEND_ENABLED')!='true' or os.environ.get('EMERALD_WORKERS_ENABLED')=='true': return
    try:
        backend=get_backend()
        backend.repo.query('SELECT 1 AS available')
        backend.queue.get_properties()
        measurement('standby_observed',1)
    except Exception: measurement('standby_dependency_failed',1)
