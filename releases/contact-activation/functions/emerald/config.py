from dataclasses import dataclass
import json
import os
from urllib.parse import urlsplit
from .errors import Unavailable
from .schema_compat import require_support_schema
from .matching import Policy, term, initial_education

@dataclass(frozen=True)
class Settings:
    region: str
    sql_server: str
    sql_database: str
    blob_endpoint: str
    queue_endpoint: str
    read_endpoint: str
    resume_quarantine: str
    support_quarantine: str
    queue: str
    scan_topic: str
    secret: str
    policy_file: str
    boards_org: str
    boards_project: str
    boards_type: str
    boards_marker: str
    released_container: str
    release_access_ready: str
    client_id: str = ''
    boards_area_path: str = ''
    @classmethod
    def load(cls):
        mapping={k:os.environ.get('EMERALD_'+k.upper(),'') for k in cls.__dataclass_fields__}
        value=cls(**mapping)
        value.validate('web')
        return value
    def validate(self,component,*,schema_check=None):
        if component=='support': require_support_schema(schema_check)
        required={'web':{'region','sql_server','sql_database','secret'},
                  'queue':{'queue_endpoint','queue'},
                  'support_attachment':{'blob_endpoint','support_quarantine','scan_topic','released_container','release_access_ready'},
                  'scan':{'blob_endpoint','resume_quarantine','support_quarantine','released_container','scan_topic'},
                  'resume':{'blob_endpoint','resume_quarantine','scan_topic','queue_endpoint','queue','read_endpoint'},
                  'support':{'boards_org','boards_project','boards_type','boards_marker','boards_area_path'},
                  'boards':{'boards_org','boards_project','boards_type','boards_marker','boards_area_path'}}
        if component not in required: raise Unavailable('Unknown component')
        if component in {'resume','scan','support_attachment'}:
            from .storage_paths import container_for
            paths=[('resume','quarantine')] if component=='resume' else [('support','quarantine'),('support','released')]
            if component=='scan': paths.append(('resume','quarantine'))
            for kind,role in paths: container_for(self,kind,role)
            if component=='support_attachment' and self.release_access_ready!='true': raise Unavailable('Private release access has not been verified')
        keys=required['web'] | required[component]
        if any(not getattr(self,k) for k in keys): raise Unavailable('Component configuration is incomplete')
        if self.region not in {'westus2','westcentralus'} or len(self.secret)<32: raise Unavailable('Invalid region or secret')
        import re
        if not re.fullmatch(r'[a-z0-9-]+\.database\.windows\.net',self.sql_server) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',self.sql_database): raise Unavailable('Azure SQL listener required')
        for key,suffix in [('blob_endpoint','.blob.core.windows.net'),('queue_endpoint','.queue.core.windows.net'),('read_endpoint','.cognitiveservices.azure.com')]:
            if key not in keys: continue
            u=urlsplit(getattr(self,key))
            if u.scheme!='https' or not u.hostname or not u.hostname.endswith(suffix) or u.query or u.username or u.port or u.path not in {'','/'}: raise Unavailable('Invalid Azure endpoint')
        if component in {'boards','support'} and not re.fullmatch(r'Custom\.[A-Za-z0-9]+',self.boards_marker): raise Unavailable('Reviewed Boards reference field required')
        if component in {'boards','support'}:
            validate_boards_route(self)
        return self
    def policy(self):
        if not self.policy_file:
            return Policy(), {'skill_terms':{},'experience_relevance_terms':{},'completed_qualification_codes':list(initial_education())}
        try:
            with open(self.policy_file,encoding='utf-8') as f: data=json.load(f)
            if data.get('approved') is not True: raise ValueError()
            aliases={term(k):term(v) for k,v in data.get('skill_aliases',{}).items()}
            education=initial_education()
            education.update({term(k):{term(v) for v in values} for k,values in data.get('education_equivalence',{}).items()})
            return Policy(aliases,education),data
        except Exception: raise Unavailable('Approved matching policy required') from None

def validate_boards_route(settings):
    import re
    area=settings.boards_area_path
    if (settings.boards_type!='Issue' or not re.fullmatch(r'Custom\.[A-Za-z0-9]+',settings.boards_marker)
        or not area.startswith(settings.boards_project+'\\') or area.split('\\')[-1]!='Helpdesk'
        or any(not p.strip() or p!=p.strip() or any(c in p for c in '<>\r\n') for p in area.split('\\'))):
        raise Unavailable('Verified Issue/Helpdesk routing required')
