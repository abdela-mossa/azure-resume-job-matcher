from dataclasses import dataclass
import json
import os
from urllib.parse import urlsplit
from .errors import Unavailable
from .matching import Policy, term, initial_education

@dataclass(frozen=True)
class Settings:
    region: str
    sql_server: str
    sql_database: str
    blob_endpoint: str
    queue_endpoint: str
    read_endpoint: str
    quarantine: str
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
    @classmethod
    def load(cls):
        mapping={k:os.environ.get('EMERALD_'+k.upper(),'') for k in cls.__dataclass_fields__}
        missing=[k for k,v in mapping.items() if not v and k not in {'client_id','policy_file'}]
        if missing: raise Unavailable('Missing configuration: '+','.join(missing))
        if mapping['release_access_ready']!='true': raise Unavailable('Released attachment access controls must be verified')
        if mapping['region'] not in {'canadacentral','canadaeast'} or len(mapping['secret'])<32: raise Unavailable('Invalid region or secret')
        if not mapping['sql_server'].endswith('.database.windows.net') or ';' in mapping['sql_database'] or ';' in mapping['sql_server']: raise Unavailable('Azure SQL listener required')
        for key,suffix in [('blob_endpoint','.blob.core.windows.net'),('queue_endpoint','.queue.core.windows.net'),('read_endpoint','.cognitiveservices.azure.com')]:
            u=urlsplit(mapping[key])
            if u.scheme!='https' or not u.hostname or not u.hostname.endswith(suffix) or u.query or u.username: raise Unavailable('Invalid Azure endpoint')
        return cls(**mapping)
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
