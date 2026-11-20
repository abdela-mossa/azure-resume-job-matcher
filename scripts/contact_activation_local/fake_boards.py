"""Ignored controlled Boards HTTP transport. No external service/credential."""
import re
from types import SimpleNamespace
from datetime import datetime,timezone,timedelta
class BoardsTransport:
 def __init__(self,audit):self.issues=[];self.audit=audit
 def request(self,method,url,**kw):
  assert kw['allow_redirects'] is False and kw['timeout']==20
  if 'projects/Synthetic?' in url:data={'name':'Synthetic','visibility':'private'}
  elif 'classificationnodes/areas/Helpdesk?' in url:data={'path':'\\Synthetic\\Area\\Helpdesk','structureType':'area'}
  elif 'workitemtypes/Issue/fields?' in url:data={'value':[{'referenceName':'Custom.SupportReference'}]}
  elif 'workitemtypes/Issue?' in url:data={'name':'Issue'}
  elif 'wit/fields/Custom.SupportReference?' in url:data={'referenceName':'Custom.SupportReference','type':'string','readOnly':False,'supportedOperations':[{'referenceName':'SupportedOperations.Equals'}]}
  elif 'wit/wiql?' in url:
   marker=re.search(r"= '([0-9a-f-]{36})'",kw['json']['query']).group(1)
   data={'workItems':[{'id':x['id']} for x in self.issues if x['fields']['Custom.SupportReference']==marker]}
  elif 'workitems/$Issue?' in url:
   fields={p['path'].split('/fields/')[1]:p['value'] for p in kw['json']}
   assert set(fields)=={'System.Title','System.Description','System.AreaPath','Custom.SupportReference'}
   assert fields['System.Title']=='Contact request' and fields['System.AreaPath']=='Synthetic\\Helpdesk'
   bid=101+len(self.issues);when=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()
   self.issues.append({'id':bid,'rev':1,'fields':dict(fields,**{'System.TeamProject':'Synthetic','System.WorkItemType':'Issue'}),'when':when})
   self.audit('boards_created',request_id=fields['Custom.SupportReference'],board_id=bid,field_names=sorted(fields))
   data={'id':bid}
  elif 'wit/workitems/' in url:
   bid=int(re.search(r'workitems/(\d+)',url).group(1));item=next(x for x in self.issues if x['id']==bid)
   if '/updates?' in url:data={'value':[{'rev':1,'fields':{'System.State':{'newValue':'New'},'System.ChangedDate':{'newValue':item['when']}}}]}
   else:data=item
  else:raise AssertionError('Unexpected controlled Boards route')
  return SimpleNamespace(status_code=200,content=b'json',json=lambda:data,raise_for_status=lambda:None)
