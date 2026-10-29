"""Offline, allowlisted fresh-recreation source/package builder and verifier.

Never queries Azure/SQL or exports data. Finalization requires a clean release checkout.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path,PurePosixPath,PureWindowsPath
import re
import subprocess
import sys
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

TOP=('README.md','app.py','function_app.py','requirements.txt','host.json','gunicorn.azure.conf.py')
SCRIPTS=('azure-common.ps1','central_proof.py','deploy.ps1','early_cleanup.py','export_inventory.py',
         'maintenance.py','operator_common.py','package.ps1','publish.ps1','recovery.py','restore_review.py','recreation.py','teardown.ps1')
DOCS=('Fresh_Recreation.md','Azure_Runbook.md','Owner_Proof_Closeout_and_Recording.md','Owner_Azure_Readiness_2026-10-26.md',
      'Completion_and_Database_Review.md','Database_Corrections.md','Database_Redundancy.md','Boards_Access.md',
      'Support_Reconciliation.md','Homepage_Image.md','Branding_Assets.md','Final6_Alignment.md','SQL_Restore.md','WAF_Pricing_Review.md')
CONFIG=('azure.env.example','deployment-controls.json','recreation-inputs.example.json','job-relevance.empty.json','support-followup.example.json')
OPERATORS=('analytics_counts.sql','operator_serving_gate.sql','operator_support_reply_evidence.sql','operator_early_cleanup.sql','operator_fresh_database_check.sql')
STATIC=('assistant-avatar.svg','assistant.js','contact.js','emerald-rsjm-original-green.webp','emerald-gem-original-green.webp',
        'graduates-george-brown-small.webp','graduates-george-brown.webp','navigation.js','processing.js','style.css')

def selected_paths(root=ROOT):
    from infra.build_templates import templates
    paths=list(TOP)+['scripts/'+p for p in SCRIPTS]+['docs/'+p for p in DOCS]+['config/'+p for p in CONFIG]
    paths+=['infra/build_templates.py']+['infra/'+name for name in templates()]
    paths += ['sql/'+p.name for p in sorted((root/'sql').glob('[0-9][0-9][0-9]_*.sql'))]
    if len([p for p in paths if re.fullmatch(r'sql/\d{3}_.*\.sql',p)])!=13: raise ValueError('Review the exact migration allowlist before changing release format')
    paths += ['sql/'+p for p in OPERATORS]
    paths += ['static/'+p for p in STATIC]
    for folder,suffixes in [('emerald',{'.py'}),('azure_functions',{'.py'}),('templates',{'.html'})]:
        paths += [p.relative_to(root).as_posix() for p in (root/folder).rglob('*') if p.is_file() and p.suffix in suffixes and '__pycache__' not in p.parts]
    return sorted(set(paths))

def read_sources(root=ROOT):
    sources={}
    forbidden=re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AccountKey=[A-Za-z0-9+/]{30,}|Bearer eyJ[A-Za-z0-9_.-]{30,}')
    for name in selected_paths(root):
        path=root/name
        if path.is_symlink() or path.resolve()!=path.absolute() or not path.resolve().is_relative_to(root.resolve()): raise ValueError('Source escaped approved root or uses an alias')
        data=path.read_bytes()
        if path.suffix!='.webp' and forbidden.search(data.decode('utf-8-sig')): raise ValueError('Credential-like content found; review source without printing it')
        sources[name]=data
    validate_examples(sources)
    return sources

def validate_examples(sources):
    allowed={key:'false' for key in ('EMERALD_BACKEND_ENABLED','EMERALD_SERVING_ENABLED','EMERALD_WORKERS_ENABLED','EMERALD_SUPPORT_ENABLED','EMERALD_RELEASE_ACCESS_READY')}
    allowed.update({'AzureWebJobs.resume_worker.Disabled':'true','AzureWebJobs.poison_alert.Disabled':'true',
                    'AzureWebJobsStorage__credential':'managedidentity','ProcessingQueue__credential':'managedidentity','FUNCTIONS_WORKER_RUNTIME':'python'})
    for line in sources['config/azure.env.example'].decode('utf-8-sig').splitlines():
        line=line.strip()
        if not line or line.startswith('#') or '=' not in line: continue
        key,value=line.split('=',1)
        if value and value!=allowed.get(key):
            raise ValueError('Populated environment example; never archive actual configuration/secrets')
    empty=json.loads(sources['config/job-relevance.empty.json'])
    if empty!={'required_months':None,'experience_rule':{'reviewed':False,'accepted_title_phrases':[],'duty_rules':[]}}:
        raise ValueError('Per-job configuration must remain an empty example, not previous job data')

def zipped(files):
    output=BytesIO()
    with ZipFile(output,'w',compression=ZIP_DEFLATED,compresslevel=9) as archive:
        for name,data in sorted(files.items()):
            path=PurePosixPath(name)
            if path.is_absolute() or '..' in path.parts or '\\' in name or PureWindowsPath(name).drive: raise ValueError('Unsafe archive member')
            item=ZipInfo(name,(1980,1,1,0,0,0)); item.compress_type=ZIP_DEFLATED; item.external_attr=0o100644<<16
            archive.writestr(item,data)
    return output.getvalue()

def app_package(sources,target):
    shared=('emerald/',)
    top={'requirements.txt'}
    if target=='Web': top|={'app.py','gunicorn.azure.conf.py'}; shared+=('templates/','static/')
    elif target=='Functions': top|={'function_app.py','host.json'}; shared+=('azure_functions/',)
    else: raise ValueError('Unknown package')
    return zipped({name:data for name,data in sources.items() if name in top or name.startswith(shared)})

def parameter_examples():
    from infra.build_templates import templates
    examples={}
    for name,template in templates().items():
        values={}
        for key,spec in template['parameters'].items():
            value=spec.get('defaultValue')
            if value is None:
                value=[] if spec['type']=='array' else ('<fresh-'+key+'>' if spec['type']=='string' else False)
            if key=='region': value='canadacentral'
            if key=='code': value='cc'
            values[key]={'value':value}
        examples[name.replace('.json','.parameters.example.json')]={'$schema':'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#','contentVersion':'1.0.0.0','parameters':values}
    primary=examples.pop('regional.parameters.example.json')
    examples['regional-primary.parameters.example.json']=primary
    standby=json.loads(json.dumps(primary))
    standby['parameters']['region']['value']='canadaeast'; standby['parameters']['code']['value']='ce'
    standby['parameters']['standbyReadEndpoint']={'value':'<verified-East-US-custom-endpoint>'}
    standby['parameters']['primaryDatabaseId']['value']='<fresh-primary-database-resource-id>'
    examples['regional-standby.parameters.example.json']=standby
    return examples

def git_context(root,release_commit=None):
    def git(*args): return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
    head=git('rev-parse','HEAD'); dirty=bool(git('status','--porcelain=v1','--untracked-files=all'))
    if release_commit is not None:
        if not re.fullmatch(r'[0-9a-f]{40}',release_commit) or release_commit!=head or dirty:
            raise ValueError('Finalize only at the exact full HEAD commit in a clean release checkout')
        tracked=set(git('ls-files').splitlines())
        if not set(selected_paths(root))<=tracked: raise ValueError('Release sources must be versioned')
    return {'baseCommit':head,'workingTreeDirty':dirty,'releaseCommit':release_commit,
            'status':'finalized-source-release' if release_commit else 'candidate-not-a-release'}

def build(output,*,root=ROOT,release_commit=None):
    # No destination cleanup/overwrite. Private files/evidence/data folders are never inputs.
    if output.exists(): raise ValueError('Choose a new output directory')
    context=git_context(root,release_commit)
    sources=read_sources(root)
    inventory={name:sha256(data).hexdigest() for name,data in sorted(sources.items())}
    source_digest=sha256(json.dumps(inventory,sort_keys=True).encode()).hexdigest()
    web=app_package(sources,'Web'); functions=app_package(sources,'Functions')
    payload={'source/'+name:data for name,data in sources.items()}
    payload.update({'Web.zip':web,'Functions.zip':functions})
    payload.update({'parameters/'+name:(json.dumps(data,indent=2)+'\n').encode() for name,data in parameter_examples().items()})
    payload['START_HERE.md']=b'Fresh recreation only. Read source/docs/Fresh_Recreation.md. No application data or secrets. Gates start closed. Candidate packages are not finalized releases.\n'
    manifest={**context,'formatVersion':1,'sourceDigest':source_digest,'containsApplicationData':False,
              'freshDatabaseRequired':True,'migrations':list(range(1,14)),
              'files':{name:sha256(data).hexdigest() for name,data in sorted(payload.items())}}
    payload['manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    bundle=zipped(payload); digest=sha256(bundle).hexdigest()
    output.mkdir(parents=True,exist_ok=False)
    (output/'FreshRecreation.zip').write_bytes(bundle)
    (output/'release-record.json').write_text(json.dumps({**context,'sourceDigest':source_digest,'bundleSha256':digest,
        'webPackageSha256':sha256(web).hexdigest(),'functionsPackageSha256':sha256(functions).hexdigest(),
        'manifestSha256':sha256(payload['manifest.json']).hexdigest(),'liveRecreationVerified':False},indent=2)+'\n',encoding='utf-8')
    verify(output/'FreshRecreation.zip',expected_sha256=digest)
    return context

def verify(path,*,expected_sha256=None):
    raw=Path(path).read_bytes()
    if expected_sha256 is not None and sha256(raw).hexdigest()!=expected_sha256: raise ValueError('Bundle hash mismatch')
    with ZipFile(BytesIO(raw)) as archive:
        names=archive.namelist()
        if len(names)!=len(set(names)) or sum(i.file_size for i in archive.infolist())>100*1024*1024:
            raise ValueError('Unexpected archive size/duplicates')
        if any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n or PureWindowsPath(n).drive for n in names): raise ValueError('Unsafe member')
        if any((i.external_attr>>16)&0o170000==0o120000 for i in archive.infolist()): raise ValueError('Archive symlink not allowed')
        manifest=json.loads(archive.read('manifest.json'))
        if set(names)!=(set(manifest['files'])|{'manifest.json'}): raise ValueError('Unexpected/missing member')
        for name,digest in manifest['files'].items():
            if sha256(archive.read(name)).hexdigest()!=digest: raise ValueError('Member hash mismatch')
        source_inventory={name.removeprefix('source/'):digest for name,digest in manifest['files'].items() if name.startswith('source/')}
        if sha256(json.dumps(source_inventory,sort_keys=True).encode()).hexdigest()!=manifest['sourceDigest']:
            raise ValueError('Source digest mismatch')
        if not manifest.get('freshDatabaseRequired') or manifest.get('containsApplicationData') is not False:
            raise ValueError('Not a fresh-only recreation archive')
        if manifest.get('migrations')!=list(range(1,14)): raise ValueError('Unexpected migration history')
        if manifest.get('status')=='finalized-source-release':
            if not re.fullmatch(r'[0-9a-f]{40}',manifest.get('releaseCommit') or '') or manifest.get('workingTreeDirty'):
                raise ValueError('Invalid finalized release metadata')
        elif manifest.get('status')!='candidate-not-a-release' or manifest.get('releaseCommit') is not None:
            raise ValueError('Candidate must not claim a finalized release')
        sources={name.removeprefix('source/'):archive.read(name) for name in manifest['files'] if name.startswith('source/')}
        for target in ('Web','Functions'):
            expected=app_package(sources,target)
            # Compare unpacked members, not zlib output bytes across operating systems.
            with ZipFile(BytesIO(expected)) as want,ZipFile(BytesIO(archive.read(target+'.zip'))) as actual:
                if set(want.namelist())!=set(actual.namelist()) or len(actual.namelist())!=len(set(actual.namelist())):
                    raise ValueError('Application package allowlist mismatch')
                for name in want.namelist():
                    if want.read(name)!=actual.read(name): raise ValueError('Application package does not match source')
    return manifest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',action='store_true'); parser.add_argument('--output-directory')
    parser.add_argument('--finalize',action='store_true'); parser.add_argument('--release-commit')
    parser.add_argument('--verify'); parser.add_argument('--expected-sha256')
    args=parser.parse_args()
    try:
        if args.verify:
            verify(args.verify,expected_sha256=args.expected_sha256); print('Local archive hashes verified; no live recreation claim.'); return
        if not args.build:
            print('PREPARATION ONLY: allowlisted fresh source/ARM/SQL/packages; no application data, secret or service access.'); return
        if args.finalize!=bool(args.release_commit): raise ValueError('Finalize requires an explicit full release commit')
        result=build(Path(args.output_directory),release_commit=args.release_commit if args.finalize else None)
        print('Built '+result['status']+'. Save and verify outside Azure; no live recreation performed.')
    except Exception:
        raise SystemExit('Recreation preparation stopped. Preserve source/evidence and review locally; no release/recreation success claimed.') from None

if __name__=='__main__': main()
