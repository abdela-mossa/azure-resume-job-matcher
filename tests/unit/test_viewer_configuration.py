from pathlib import Path
from unittest.mock import patch
import importlib.util,os,sys,time,unittest,uuid

ROOT=Path(__file__).resolve().parents[2]
ENV={'EMERALD_STAFF_VIEWER_ENABLED':'true','EMERALD_STAFF_VIEWER_ACCESS_READY':'true',
     'EMERALD_STAFF_VIEWER_TENANT_ID':'11111111-1111-1111-1111-111111111111',
     'EMERALD_STAFF_VIEWER_HELPDESK_GROUP_ID':'22222222-2222-2222-2222-222222222222',
     'EMERALD_STAFF_VIEWER_CLIENT_ID':'33333333-3333-3333-3333-333333333333',
     'EMERALD_STAFF_VIEWER_ORIGIN':'https://staff.example.org'}

def load():
    name='emerald.test_public_viewer'
    spec=importlib.util.spec_from_file_location(name,ROOT/'web-app/emerald/staff_viewer.py')
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return module

class ViewerConfiguration(unittest.TestCase):
    def test_new_deployment_configuration_and_invalid_values(self):
        with patch.dict(os.environ,ENV,clear=True):
            module=load();config=module.configuration()
            self.assertEqual(config.tenant,ENV['EMERALD_STAFF_VIEWER_TENANT_ID'])
            self.assertEqual(config.origin,ENV['EMERALD_STAFF_VIEWER_ORIGIN'])
            self.assertEqual(config.redirect_uri,'https://staff.example.org/staff/attachment-callback')
        for key,value in [('EMERALD_STAFF_VIEWER_TENANT_ID','bad'),('EMERALD_STAFF_VIEWER_HELPDESK_GROUP_ID','bad'),('EMERALD_STAFF_VIEWER_ORIGIN','https://staff.example.org/evil'),('EMERALD_STAFF_VIEWER_ACCESS_READY','false')]:
            with patch.dict(os.environ,dict(ENV,**{key:value}),clear=True):
                module=load()
                with self.assertRaises(Exception):module.configuration()
    def test_valid_token_and_wrong_group_tenant_scope_audience(self):
        import jwt
        from cryptography.hazmat.primitives.asymmetric import rsa
        private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        with patch.dict(os.environ,ENV,clear=True):
            module=load();config=module.configuration();now=int(time.time())
            claims={'exp':now+120,'nbf':now-1,'iat':now-1,'iss':'https://login.microsoftonline.com/'+config.tenant+'/v2.0',
                    'aud':config.client_id,'tid':config.tenant,'oid':str(uuid.uuid4()),'azp':config.client_id,'scp':'Attachment.Read',
                    'groups':[ENV['EMERALD_STAFF_VIEWER_HELPDESK_GROUP_ID']],'ver':'2.0'}
            def encoded(values):return 'Bearer '+jwt.encode(values,private,algorithm='RS256',headers={'kid':'synthetic-local-key'})
            self.assertEqual(module.authenticate(encoded(claims),config,key_lookup=lambda _:private.public_key())['tid'],config.tenant)
            for key,value in [('groups',[]),('tid',str(uuid.uuid4())),('aud',str(uuid.uuid4())),('scp','Other.Read'),('exp',now-30)]:
                with self.assertRaises(Exception):module.authenticate(encoded(dict(claims,**{key:value})),config,key_lookup=lambda _:private.public_key())

if __name__=='__main__':unittest.main()
