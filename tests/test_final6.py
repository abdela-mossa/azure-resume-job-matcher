"""Artificial cleanup/restore scenarios. No accounts, network or live SQL."""
from datetime import datetime,timezone,timedelta
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
from emerald.azure_adapters import ReadAdapter
from emerald.errors import Unavailable
from infra.build_templates import templates
from scripts.restore_review import review_record

UID='00000000-0000-0000-0000-000000000001'


class Final6Tests(unittest.TestCase):
    def adapter(self):
        adapter=object.__new__(ReadAdapter)
        adapter.endpoint='https://artificial.cognitiveservices.azure.com'
        adapter.client=Mock(); adapter.journal=Mock()
        adapter.journal.list_blobs.return_value=[]
        poller=adapter.client.begin_analyze_document.return_value
        poller.details={'operation_id':UID}
        poller.result.return_value.content='Artificial text'
        return adapter

    def test_cleanup_intent_precedes_submission_and_confirmation(self):
        a=self.adapter(); calls=[]
        a.journal.get_blob_client.return_value.upload_blob.side_effect=lambda data,**kw:calls.append(json.loads(data)['state'])
        a.client.begin_analyze_document.side_effect=lambda *args,**kw:(calls.append('submit') or Mock(details={'operation_id':UID},result=Mock(return_value=SimpleNamespace(content='Artificial text'))))
        self.assertEqual(a.extract(b'artificial',upload_id=UID,expires_at=datetime.now(timezone.utc)+timedelta(hours=1)),'Artificial text')
        self.assertEqual(calls,['uncertain','submit','pending','confirmed'])
        a.client.delete_analyze_result.assert_called_once_with('prebuilt-read',UID)

    def test_endpoint_failure_never_records_confirmation(self):
        a=self.adapter(); a.client.delete_analyze_result.side_effect=Unavailable('Artificial outage')
        with self.assertRaises(Unavailable): a.extract(b'artificial',upload_id=UID,expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        states=[json.loads(c.args[0])['state'] for c in a.journal.get_blob_client.return_value.upload_blob.call_args_list]
        self.assertEqual(states,['uncertain','pending'])

    def test_unknown_submission_prevents_repeat_paid_processing(self):
        a=self.adapter(); a.journal.list_blobs.return_value=[SimpleNamespace(name='extraction/artificial.json')]
        a.journal.get_blob_client.return_value.download_blob.return_value.readall.return_value=json.dumps({'upload_id':UID,'state':'uncertain'})
        with self.assertRaises(Unavailable): a.extract(b'artificial',upload_id=UID,expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        a.client.begin_analyze_document.assert_not_called()

    def test_not_found_is_not_assumed_to_confirm_a_pending_result_deletion(self):
        from azure.core.exceptions import ResourceNotFoundError
        a=self.adapter(); a.client.delete_analyze_result.side_effect=ResourceNotFoundError('Artificial missing result')
        with self.assertRaises(ResourceNotFoundError):
            a.extract(b'artificial',upload_id=UID,expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
        self.assertEqual(a.journal.get_blob_client.return_value.upload_blob.call_count,2)

    def test_recovery_updates_origin_and_suppresses_transition_standby_alarms(self):
        from scripts.recovery import update_monitoring
        metric='/subscriptions/artificial/providers/Microsoft.Insights/metricAlerts/origin'
        rule='/subscriptions/artificial/providers/Microsoft.Insights/scheduledQueryRules/standby'
        data={'activeOriginAlertId':metric,'apps':{region:{'originUrl':region+'.invalid','standbyAlertId':rule+region} for region in ('canadacentral','canadaeast')}}
        current={'properties':{'criteria':{'allOf':[{'metricName':'OriginHealthPercentage','dimensions':[{'name':'Origin','values':['old.invalid']}]}]}}}
        with patch('scripts.recovery.az',return_value=current) as az:
            update_monitoring(data,'canadaeast')
        update=az.call_args_list[1].args
        body=json.loads(update[update.index('--body')+1])
        self.assertEqual(body['properties']['criteria']['allOf'][0]['dimensions'][0]['values'],['canadaeast.invalid'])
        self.assertTrue(body['properties']['enabled'])
        for call in az.call_args_list[2:]:
            args=call.args
            self.assertFalse(json.loads(args[args.index('--body')+1])['properties']['enabled'])

    def test_cleanup_retries_known_receipt_without_changing_original_deadline(self):
        a=self.adapter(); now=datetime.now(timezone.utc)
        receipt={'upload_id':UID,'endpoint':a.endpoint,'result_id':UID,'state':'pending','submitted_at':(now-timedelta(hours=1)).isoformat(),'expires_at':(now-timedelta(minutes=1)).isoformat()}
        a.journal.list_blobs.return_value=[SimpleNamespace(name='extraction/artificial.json')]
        blob=a.journal.get_blob_client.return_value
        blob.download_blob.return_value.readall.return_value=json.dumps(receipt)
        a.cleanup()
        saved=json.loads(blob.upload_blob.call_args.args[0])
        self.assertEqual(saved['expires_at'],receipt['expires_at'])
        self.assertEqual(saved['state'],'confirmed'); blob.delete_blob.assert_called_once()

    def test_restore_expiry_and_post_restore_point_closure_never_reopen(self):
        now=datetime(2026,11,20,tzinfo=timezone.utc)
        resume={'id':UID,'kind':'resume','expires_at':now-timedelta(days=1)}
        outcome=review_record(resume,{'history_complete':True,'expires_at':resume['expires_at']},now)
        self.assertEqual(outcome['action'],'delete'); self.assertFalse(outcome['replay_allowed'])
        case={'id':UID,'kind':'support','first_closed_at':None}
        closure=now-timedelta(days=31)
        outcome=review_record(case,{'history_complete':True,'first_closed_at':closure},now)
        self.assertEqual(outcome['deadline'],closure+timedelta(days=30))
        self.assertEqual(outcome['action'],'delete'); self.assertFalse(outcome['reopen_allowed'])
        self.assertEqual(review_record(case,None,now)['action'],'hold')
        self.assertEqual(review_record(case,{'history_complete':True,'deleted':True},now)['action'],'delete')

    def test_templates_keep_two_regions_explicit_backups_and_diagnostics_closed(self):
        t=templates(); regional=t['regional.json']['resources']
        db=next(r for r in regional if r['type']=='Microsoft.Sql/servers/databases')
        self.assertEqual(db['properties']['requestedBackupStorageRedundancy'],'Geo')
        self.assertEqual(next(r for r in regional if r['type'].endswith('/backupShortTermRetentionPolicies'))['properties']['retentionDays'],7)
        self.assertEqual(next(r for r in regional if r['type'].endswith('/backupLongTermRetentionPolicies'))['properties']['yearlyRetention'],'PT0S')
        read=next(r for r in regional if r['type']=='Microsoft.CognitiveServices/accounts')
        self.assertIn('canadacentral',read['condition'])
        self.assertEqual(t['extraction-standby.json']['resources'][0]['location'],'eastus')
        self.assertFalse(t['frontdoor-diagnostics.json']['parameters']['maskingVerified']['defaultValue'])
        budget=t['budgets.json']['resources'][0]
        self.assertEqual(budget['name'],'Emerald-RSJM-Project-Budget')
        self.assertEqual(budget['properties']['timeGrain'],'Quarterly')
        self.assertEqual([n['threshold'] for n in budget['properties']['notifications'].values()],[35.29,61.76,79.41,84.71])


if __name__=='__main__': unittest.main()
