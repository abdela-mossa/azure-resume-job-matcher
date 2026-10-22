"""Boards API contract fixtures only; no live organization or work items."""
from types import SimpleNamespace
from unittest.mock import Mock
import json
import unittest
import requests
from emerald.azure_adapters import BoardsAdapter
from emerald.errors import Denied,Unavailable,Invalid

PID='00000000-0000-0000-0000-000000000001'
AREA='00000000-0000-0000-0000-000000000002'
RID='00000000-0000-0000-0000-000000000003'
LIVE={'id':7,'fields':{'System.TeamProject':'Support','Custom.Reference':RID}}

def error(status,kind='WorkItemNotFoundException'):
    response=requests.Response(); response.status_code=status
    response._content=json.dumps({'typeKey':kind}).encode()
    return requests.HTTPError('isolated API failure',response=response)

class BoardsDeletionTests(unittest.TestCase):
    def adapter(self):
        value=BoardsAdapter(SimpleNamespace(boards_org='isolated',boards_project='Support',boards_marker='Custom.Reference'),Mock(),Mock())
        value._deletion_scope=Mock(return_value='Support')
        return value

    def test_missing_reference_cannot_delete_an_unmarked_item(self):
        adapter=self.adapter(); adapter._request=Mock()
        for reference in (None,'','not-a-case'):
            with self.assertRaises(Invalid): adapter.delete_case(7,reference)
        adapter._request.assert_not_called()

    def test_lost_destroy_response_requires_fresh_permission_and_dual_absence_proof(self):
        adapter=self.adapter()
        adapter._request=Mock(side_effect=[LIVE,[],requests.Timeout('isolated lost response'),error(404),[]])
        adapter.delete_case(7,RID)
        adapter._deletion_scope.assert_any_call()
        self.assertEqual(adapter._deletion_scope.call_count,2)
        delete_calls=[c for c in adapter._request.call_args_list if c.args[0]=='DELETE']
        self.assertEqual(delete_calls[0].args,('DELETE','wit/workitems/7?destroy=true&api-version=7.1'))
        self.assertIn('wit/recyclebin?ids=7',adapter._request.call_args_list[-1].args[1])

    def test_retry_after_deleted_item_and_lost_sql_ack_does_not_recreate(self):
        adapter=self.adapter(); adapter._request=Mock(side_effect=[error(404),{'count':0,'value':[]}])
        adapter.delete_case(7,RID)
        self.assertTrue(all(call.args[0]=='GET' for call in adapter._request.call_args_list))

    def test_recycle_bin_presence_requires_permanent_destroy_and_verification(self):
        adapter=self.adapter(); adapter._request=Mock(side_effect=[error(404),[{'id':7,'code':200}],
            {'id':7,'resource':LIVE},None,error(404),[{'id':7,'code':404}]])
        adapter.delete_case(7,RID)
        self.assertIn(('DELETE','wit/recyclebin/7?api-version=7.1'),[call.args for call in adapter._request.call_args_list])
        self.assertEqual(adapter._deletion_scope.call_count,2)

    def test_soft_deleted_response_never_counts_as_finished(self):
        adapter=self.adapter(); adapter._request=Mock(side_effect=[LIVE,[],None,
            error(404),[{'id':7,'code':200}],{'resource':LIVE},None,error(404),[]])
        adapter.delete_case(7,RID)
        self.assertEqual(len([c for c in adapter._request.call_args_list if c.args[0]=='DELETE']),2)

    def test_permission_auth_generic_404_and_transient_probe_failure_never_prove_absence(self):
        for failure in (error(401),error(403),error(500),error(404,'GenericException'),requests.Timeout()):
            adapter=self.adapter(); adapter._request=Mock(side_effect=failure)
            with self.subTest(failure=type(failure).__name__):
                with self.assertRaises((requests.RequestException,Unavailable)): adapter.delete_case(7,RID)
            self.assertEqual(adapter._request.call_count,1)

    def test_delete_permission_failure_does_not_get_reinterpreted_as_success(self):
        for status in (401,403):
            adapter=self.adapter(); adapter._request=Mock(side_effect=[LIVE,[],error(status)])
            with self.assertRaises(requests.HTTPError): adapter.delete_case(7,RID)
            self.assertEqual(adapter._request.call_count,3)

    def test_lost_response_followed_by_failed_recycle_probe_stays_unacknowledged(self):
        adapter=self.adapter(); adapter._request=Mock(side_effect=[LIVE,[],requests.Timeout(),error(404),error(403)])
        with self.assertRaises(requests.HTTPError): adapter.delete_case(7,RID)

    def test_unknown_recycle_response_or_foreign_case_is_not_deleted(self):
        for references in (None,{'value':[],'count':1},[{'id':7,'code':403}],[{'id':8,'code':200}], [{'id':7}],):
            adapter=self.adapter(); adapter._request=Mock(side_effect=[error(404),references])
            with self.assertRaises(Unavailable): adapter.delete_case(7,RID)
        for fields in ({'System.TeamProject':'Other','Custom.Reference':RID},
                       {'System.TeamProject':'Support','Custom.Reference':'other'}):
            adapter=self.adapter(); adapter._request=Mock(side_effect=[{'id':7,'fields':fields},[]])
            with self.assertRaises(Denied): adapter.delete_case(7,RID)
            self.assertTrue(all(call.args[0]=='GET' for call in adapter._request.call_args_list))

    def test_successful_null_or_malformed_live_response_is_not_missing(self):
        for value in (None,[],{}, {'id':8,'fields':{}}):
            adapter=self.adapter(); adapter._request=Mock(return_value=value)
            with self.assertRaises(Unavailable): adapter.delete_case(7,RID)

    def test_explicit_missing_or_permission_message_is_not_automatic_absence(self):
        missing=error(404)
        missing.response._content=json.dumps({'typeKey':'WorkItemNotFoundException',
            'message':'Item does not exist or you do not have permission to read it'}).encode()
        adapter=self.adapter(); adapter._request=Mock(side_effect=missing)
        with self.assertRaises(Unavailable): adapter.delete_case(7,RID)
        self.assertEqual(adapter._request.call_count,1)

class EffectivePermissionTests(unittest.TestCase):
    def adapter(self,denied=None,truncated=False):
        value=BoardsAdapter(SimpleNamespace(boards_org='isolated',boards_project='Support',boards_marker='Custom.Reference'),Mock(),Mock())
        calls=[]
        def reply(method,path,**kwargs):
            calls.append((method,path,kwargs))
            if path.startswith('projects/'):
                return {'id':PID,'name':'Support','visibility':'private'}
            if path.startswith('securitynamespaces/'):
                nid=path.split('/')[1].split('?')[0]
                name='Project' if nid.startswith('52d39943') else 'CSS'
                actions=({'GENERIC_READ':1,'WORK_ITEM_DELETE':8192,'WORK_ITEM_PERMANENTLY_DELETE':32768}
                         if name=='Project' else {'GENERIC_READ':1,'WORK_ITEM_READ':16})
                return {'count':1,'value':[{'name':name,'namespaceId':nid,'actions':[{'name':k,'bit':v} for k,v in actions.items()]}]}
            if path.startswith('permissions/'):
                is_area='83e28ad4' in path
                return {'count':1,'value':[not (denied=='area' and is_area or denied=='project' and not is_area)]}
            if path.startswith('wit/classificationnodes/'):
                return {'identifier':AREA,'hasChildren':truncated}
            raise AssertionError('Unexpected fixture API call')
        value._request=Mock(side_effect=reply)
        return value,calls

    def test_positive_permission_proof_uses_actual_private_project_and_effective_actions(self):
        adapter,calls=self.adapter(); self.assertEqual(adapter._deletion_scope(),'Support')
        permissions=[path for _,path,_ in calls if path.startswith('permissions/')]
        self.assertEqual(len(permissions),2)
        self.assertTrue(all('alwaysAllowAdministrators=false' in path for path in permissions))
        self.assertTrue(all(kwargs.get('organization_scope') for _,path,kwargs in calls if path.startswith('permissions/')))
        self.assertIn('40961',permissions[0])

    def test_project_or_area_read_denial_stops_before_absence_probe(self):
        for denied in ('project','area'):
            adapter,calls=self.adapter(denied=denied)
            with self.assertRaises(Denied): adapter.delete_case(7,RID)
            self.assertFalse(any(path.startswith('wit/workitems/') for _,path,_ in calls))

    def test_truncated_area_tree_cannot_hide_denied_descendants(self):
        adapter,calls=self.adapter(truncated=True)
        with self.assertRaises(Unavailable): adapter.delete_case(7,RID)
        self.assertFalse(any(path.startswith('wit/workitems/') for _,path,_ in calls))

if __name__=='__main__': unittest.main()
