"""M5.4: real disposable SQL; controlled Boards transport, never live Boards."""
import importlib.util,json,os,uuid,unittest
from pathlib import Path
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from unittest.mock import Mock,patch
from emerald.config import Settings
from emerald.repository import SqlRepository
from emerald.service import Backend
from emerald.azure_adapters import BoardsAdapter
from emerald.matching import Policy
from emerald.errors import Denied,Invalid,Unavailable,LeaseLost

TASK=Path(__file__).resolve().parents[1]/'scripts/contact_activation_local/delivery'

class BoardsTransport:
    def __init__(self):
        self.issues=[];self.creates=0;self.mode='ok';self.after_create=None;self.history=[];self.rev=1
    def request(self,method,url,**kw):
        assert kw['allow_redirects'] is False and kw['timeout']==20
        if 'projects/Synthetic?' in url: data={'name':'Synthetic','visibility':'private'}
        elif 'classificationnodes/areas/Helpdesk?' in url: data={'path':'\\Synthetic\\Area\\Helpdesk','structureType':'area'}
        elif 'workitemtypes/Issue/fields?' in url: data={'value':[{'referenceName':'Custom.SupportReference'}]}
        elif 'workitemtypes/Issue?' in url: data={'name':'Issue'}
        elif 'wit/fields/Custom.SupportReference?' in url: data={'referenceName':'Custom.SupportReference','type':'string','readOnly':False,'supportedOperations':[{'referenceName':'SupportedOperations.Equals'}]}
        elif 'wit/wiql?' in url:
            data={'workItems':[{'id':x['id']} for x in self.issues]}
        elif 'workitems/$Issue?' in url:
            self.creates+=1
            if self.mode=='timeout-before': raise TimeoutError('SYNTHETIC_PRIVATE_MARKER')
            fields={p['path'].split('/fields/')[1]:p['value'] for p in kw['json']}
            self.issues.append({'id':101,'fields':dict(fields,**{'System.TeamProject':'Synthetic','System.WorkItemType':'Issue'})})
            if self.after_create:self.after_create()
            if self.mode=='timeout-after':raise TimeoutError('SYNTHETIC_PRIVATE_MARKER')
            data={'id':101}
        elif '/updates?' in url:data={'value':self.history}
        elif 'wit/workitems/' in url:
            data=dict(self.issues[0],rev=self.rev)
        else:raise AssertionError('Unexpected controlled transport route')
        return SimpleNamespace(status_code=200,content=b'json',json=lambda:data,raise_for_status=lambda:None)

@unittest.skipUnless(os.environ.get('EMERALD_M54_LOCAL')=='1','Requires explicit disposable SQL opt-in')
class SupportDeliveryGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('m54route',TASK/'local_route.py')
        cls.route=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.route)
        assert cls.route.DATABASE=='EmeraldRSJM_M54_Disposable_20261117'
    def sql(self,text,*args):
        c=self.route.connect(autocommit=True)
        try:
            cur=c.cursor();cur.execute(text,*args)
            return [tuple(x) for x in cur.fetchall()] if cur.description else []
        finally:c.close()
    def setUp(self):
        self.sql('DELETE dbo.ScanInbox; DELETE dbo.Outbox; DELETE dbo.Uploads; DELETE dbo.SupportStateEvents; DELETE dbo.SupportRequests; DELETE dbo.Sessions; DELETE dbo.UsageCounters;')
        self.repo=SqlRepository(self.route.connect)
        values={k:'' for k in Settings.__dataclass_fields__}
        values.update(region='westus2',sql_server='synthetic.database.windows.net',sql_database='synthetic',secret='M54_SYNTHETIC_ONLY_'*3,
            boards_org='synthetic',boards_project='Synthetic',boards_type='Issue',boards_marker='Custom.SupportReference',boards_area_path='Synthetic\\Helpdesk')
        self.settings=Settings(**values);self.transport=BoardsTransport()
        cred=Mock();cred.get_token.return_value=SimpleNamespace(token='LOCAL_TEST_DOUBLE_ONLY')
        self.boards=BoardsAdapter(self.settings,cred,self.transport)
        self.queue=Mock();self.blobs=Mock()
        self.backend=Backend(self.settings,self.repo,self.blobs,self.queue,Mock(),self.boards,Policy(),{'boards_state_map':{'New':'New','Active':'In progress','Waiting':'Waiting for requester','Closed':'Closed'}})
        e=patch.dict(os.environ,{'EMERALD_SUPPORT_ENABLED':'true','EMERALD_SERVING_ENABLED':'true','EMERALD_WORKERS_ENABLED':'true'})
        e.start();self.addCleanup(e.stop)
        self.cookie,self.csrf=self.backend.new_session()
        self.fields={'category':'technical','email':'synthetic@example.invalid','subject':'Synthetic <subject>','message':'PRIVATE_SYNTHETIC_MESSAGE <script>unsafe</script>'}
        self.rid=self.backend.contact(self.cookie,self.csrf,uuid.uuid4().hex,self.fields,[])
    def pump(self):self.backend.pump(support_only=True)
    def row(self):return self.repo.query('SELECT * FROM dbo.Outbox WHERE AggregateId=?',self.rid)[0]
    def due(self):self.sql("UPDATE dbo.Outbox SET AvailableAt=DATEADD(minute,-1,SYSUTCDATETIME()),LeaseUntil=NULL,LeaseToken=NULL WHERE AggregateId=?",self.rid)
    def assert_ack(self):
        self.assertIsNotNone(self.row()['CompletedAt'])
        self.assertEqual(self.sql('SELECT BoardItemId FROM dbo.SupportRequests WHERE RequestId=?',self.rid)[0][0],101)
    def test_one_issue_ack_and_duplicate_no_new_post_or_private_log(self):
        with self.assertLogs('emerald.support',level='WARNING') as log:self.pump()
        self.assert_ack();self.pump();self.assertEqual(self.transport.creates,1)
        sent=self.transport.issues[0]['fields']
        self.assertEqual(set(sent),{'System.Title','System.Description','System.AreaPath','Custom.SupportReference','System.TeamProject','System.WorkItemType'})
        self.assertEqual(sent['Custom.SupportReference'],self.rid.lower())
        self.assertIn('&lt;script&gt;',sent['System.Description']);self.assertNotIn('<script>',sent['System.Description'])
        self.assertNotIn(self.fields['message'],str(log.output));self.assertNotIn(self.fields['email'],str(log.output))
        self.assertIn(self.rid.lower(),str(log.output));self.assertNotIn('PRIVATE_SYNTHETIC_MESSAGE',self.row()['Payload'])
        self.queue.send.assert_not_called()
    def test_timeout_after_create_adopts_one_marker_without_second_post(self):
        self.transport.mode='timeout-after'
        with self.assertRaises(Unavailable):self.pump()
        latch=self.row()['BoardsCreateStartedAt'];self.assertIsNotNone(latch);self.assertIsNone(self.row()['CompletedAt'])
        self.due();self.pump();self.assert_ack();self.assertEqual(self.transport.creates,1);self.assertEqual(self.row()['BoardsCreateStartedAt'],latch)
    def test_timeout_without_visible_issue_stops_no_second_post(self):
        self.transport.mode='timeout-before'
        for _ in range(2):
            with self.assertRaises(Unavailable):self.pump()
            self.due()
        self.assertEqual(self.transport.creates,1);self.assertIsNone(self.row()['CompletedAt'])
    def test_lost_lease_after_create_cannot_ack_then_reconciles(self):
        self.transport.after_create=lambda:self.sql('UPDATE dbo.Outbox SET LeaseToken=NEWID() WHERE AggregateId=?',self.rid)
        with self.assertRaises(Unavailable):self.pump()
        self.assertIsNone(self.row()['CompletedAt']);self.assertIsNone(self.sql('SELECT BoardItemId FROM dbo.SupportRequests WHERE RequestId=?',self.rid)[0][0])
        self.transport.after_create=None;self.due();self.pump();self.assert_ack();self.assertEqual(self.transport.creates,1)
    def test_crash_after_latch_before_http_never_recreates(self):
        original=self.repo.renew_outbox;calls=0
        def fail(*a):
            nonlocal calls
            calls+=1
            if calls==2:raise LeaseLost('local test')
            return original(*a)
        with patch.object(self.repo,'renew_outbox',side_effect=fail):
            with self.assertRaises(Unavailable):self.pump()
        self.assertIsNotNone(self.row()['BoardsCreateStartedAt']);self.due()
        with self.assertRaises(Unavailable):self.pump()
        self.assertEqual(self.transport.creates,0)
    def test_uncertain_latch_commit_sends_no_post_and_cannot_reset(self):
        original=self.repo.begin_board_create
        def unknown(*a):original(*a);raise RuntimeError('commit acknowledgement lost')
        with patch.object(self.repo,'begin_board_create',side_effect=unknown):
            with self.assertRaises(Unavailable):self.pump()
        self.assertIsNotNone(self.row()['BoardsCreateStartedAt']);self.due()
        with self.assertRaises(Unavailable):self.pump()
        self.assertEqual(self.transport.creates,0)
        with self.assertRaises(Exception):self.sql('UPDATE dbo.Outbox SET BoardsCreateStartedAt=NULL WHERE AggregateId=?',self.rid)
        self.assertIsNotNone(self.row()['BoardsCreateStartedAt'])
    def test_multiple_or_wrong_scope_matches_stop_without_create(self):
        valid={'System.TeamProject':'Synthetic','System.WorkItemType':'Issue','System.AreaPath':'Synthetic\\Helpdesk','Custom.SupportReference':self.rid}
        for issues in [[{'id':101,'fields':valid},{'id':102,'fields':valid}],[{'id':101,'fields':dict(valid,**{'System.AreaPath':'Other'})}]]:
            self.transport.issues=issues
            with self.assertRaises(Unavailable):self.pump()
            self.assertIsNone(self.row()['CompletedAt']);self.due()
        self.assertEqual(self.transport.creates,0)
    def test_corrupt_payload_stops_before_boards(self):
        self.sql('UPDATE dbo.Outbox SET Payload=? WHERE AggregateId=?',json.dumps({'id':str(uuid.uuid4())}),self.rid)
        with self.assertRaises(Unavailable):self.pump()
        self.assertEqual(self.transport.creates,0);self.assertIsNone(self.row()['BoardsCreateStartedAt'])
    def test_duplicate_claim_and_stale_ack_cannot_take_current_lease(self):
        first=self.repo.claim_outbox(include_support=True,support_only=True)[0]
        self.assertEqual(self.repo.claim_outbox(include_support=True,support_only=True),[])
        self.sql('UPDATE dbo.Outbox SET LeaseToken=NEWID() WHERE AggregateId=?',self.rid)
        with self.assertRaises(LeaseLost):self.repo.ack_outbox(str(first['id']),str(first['lease_token']))
        self.assertIsNone(self.row()['CompletedAt']);self.assertEqual(self.transport.creates,0)
    def test_acknowledgement_commit_uncertain_never_logs_false_acceptance_or_recreates(self):
        original=self.repo.ack_outbox
        def unknown(*a):original(*a);raise RuntimeError('synthetic lost acknowledgement')
        with patch.object(self.repo,'ack_outbox',side_effect=unknown),self.assertNoLogs('emerald.support',level='WARNING'):
            with self.assertRaises(Unavailable):self.pump()
        self.assert_ack();self.pump();self.assertEqual(self.transport.creates,1)
    def test_recorded_board_id_survives_lost_ack_without_new_create(self):
        with patch.object(self.repo,'ack_outbox',side_effect=LeaseLost('synthetic lost lease')):
            with self.assertRaises(Unavailable):self.pump()
        self.assertIsNone(self.row()['CompletedAt'])
        self.assertEqual(self.sql('SELECT BoardItemId FROM dbo.SupportRequests')[0][0],101)
        self.due();self.pump();self.assert_ack();self.assertEqual(self.transport.creates,1)
    def test_dispatch_entrypoint_preserves_modes_and_redacts_failure(self):
        import azure_functions.function_app as functions
        entry=functions.deliver_outbox.build().get_user_function()
        backend=Mock()
        for mode,expected in [('all',{}),('resume-process-only',{'resume_only':True}),('support-only',{'support_only':True})]:
            backend.reset_mock()
            with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':mode}),patch.object(functions,'get_backend',return_value=backend):entry(None)
            backend.pump.assert_called_once_with(**expected)
        backend.pump.side_effect=RuntimeError('SYNTHETIC_PRIVATE_MARKER')
        with patch.dict(os.environ,{'EMERALD_OUTBOX_MODE':'support-only'}),patch.object(functions,'get_backend',return_value=backend):
            with self.assertRaisesRegex(RuntimeError,'^Outbox delivery needs retry or reconciliation$') as error:entry(None)
        self.assertNotIn('SYNTHETIC_PRIVATE_MARKER',str(error.exception));self.assertTrue(error.exception.__suppress_context__)
    def test_support_only_preserves_resume_and_delete_intents(self):
        for kind in ['process','delete-blob','delete-board']:
            self.sql('INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(?,?,?,?)',str(uuid.uuid4()),kind,str(uuid.uuid4()),'{}')
        before=self.sql("SELECT * FROM dbo.Outbox WHERE Kind<>'support' ORDER BY Kind")
        # A resume awaiting an expired scan must also remain untouched by support reconciliation.
        self.sql("INSERT dbo.Uploads(UploadId,SessionHash,Kind,ContentHash,ContentBytes,Extension,BlobUri,ETag,CreatedAt,ScanDeadline,ExpiresAt) SELECT NEWID(),SessionHash,'resume',REPLICATE('a',64),10,'.pdf','https://synthetic.blob.core.windows.net/resume-quarantine/local.pdf','etag',DATEADD(minute,-20,SYSUTCDATETIME()),DATEADD(minute,-1,SYSUTCDATETIME()),DATEADD(day,1,SYSUTCDATETIME()) FROM dbo.SupportRequests WHERE RequestId=?",self.rid)
        uploads=self.sql("SELECT * FROM dbo.Uploads WHERE Kind='resume'")
        self.pump();self.assert_ack()
        self.assertEqual(before,self.sql("SELECT * FROM dbo.Outbox WHERE Kind<>'support' ORDER BY Kind"));self.assertEqual(uploads,self.sql("SELECT * FROM dbo.Uploads WHERE Kind='resume'"))
        self.queue.send.assert_not_called();self.blobs.delete.assert_not_called();self.blobs.delete_released.assert_not_called()
    def test_disabled_support_and_missing_schema_claim_nothing(self):
        before=self.row()
        with patch.dict(os.environ,{'EMERALD_SUPPORT_ENABLED':'false'}):self.pump()
        self.assertEqual(before,self.row())
        with patch.object(self.repo,'support_schema_ready',return_value=False):self.assertEqual(self.repo.claim_outbox(include_support=True,support_only=True),[])
        self.assertEqual(before,self.row())
    def test_conflicting_or_unrelated_scope_refused(self):
        with self.assertRaises(Invalid):self.backend.pump(resume_only=True,support_only=True)
        with self.assertRaises(Invalid):self.repo.claim_outbox(resume_only=True,support_only=True)
        with self.assertRaises(Invalid):self.repo.reconcile_scans(resume_only=True,support_only=True)
        with self.assertRaises(Denied):self.backend.transfer({'kind':'delete-board'},support_only=True)
    def history(self,state,revision):
        self.transport.rev=revision;when=(datetime.now(timezone.utc)-timedelta(seconds=5)).isoformat()
        self.transport.history.append({'rev':revision,'fields':{'System.State':{'newValue':state},'System.ChangedDate':{'newValue':when}}})
        return when
    def test_state_mapping_duplicates_unknown_and_first_closure_protection(self):
        self.pump();self.history('Active',1);self.backend.sync_support()
        self.assertEqual(self.sql('SELECT State FROM dbo.SupportRequests')[0][0],'In progress')
        self.history('Resolved',2);self.backend.sync_support();self.assertEqual(self.sql('SELECT State FROM dbo.SupportRequests')[0][0],'In progress')
        self.history('Closed',3)
        with self.assertRaises(Unavailable):self.backend.sync_support()
        row=self.repo.query('SELECT * FROM dbo.SupportRequests')[0];anchor=row['ClosedAt']
        self.assertEqual(row['State'],'In progress');self.assertIsNotNone(anchor);self.assertIsNone(row['ValidClosedAt'])
        for k in ['GmailReplyConfirmedAt','HandlingCompletedAt','ReplyEvidenceRecordedAt']:self.assertIsNone(row[k])
        count=self.sql('SELECT COUNT(*) FROM dbo.SupportStateEvents')[0][0]
        self.backend.sync_support();self.assertEqual(count,self.sql('SELECT COUNT(*) FROM dbo.SupportStateEvents')[0][0])
        self.history('Active',4)
        with self.assertRaises(Unavailable):self.backend.sync_support()
        self.assertEqual(anchor,self.repo.query('SELECT ClosedAt FROM dbo.SupportRequests')[0]['ClosedAt'])
        self.assertTrue(self.repo.query('SELECT RetentionHold FROM dbo.SupportRequests')[0]['RetentionHold'])
        self.history('UNMAPPED',5)
        with self.assertRaises(Unavailable):self.backend.sync_support()
        self.assertTrue(self.repo.query('SELECT ReconciliationRequired FROM dbo.SupportRequests')[0]['ReconciliationRequired'])
        self.assertEqual(self.transport.creates,1)
