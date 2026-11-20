from pathlib import Path
import hashlib,json,subprocess,sys
root=Path(__file__).resolve().parents[1]
revision=':' if '--staged' in sys.argv else (sys.argv[1] if len(sys.argv)>1 else 'HEAD')
manifest_path='releases/contact-activation/frozen-manifest.json'
def blob(path):
 spec=revision+path if revision==':' else revision+':'+path
 p=subprocess.run(['git','-C',str(root),'show',spec],capture_output=True)
 if p.returncode:raise SystemExit('FAIL: missing Git blob '+path)
 return p.stdout
m=json.loads(blob(manifest_path))
results={}
for app in ('web','functions'):
 prefix='' if app=='web' else 'releases/contact-activation/functions/'
 failures=[]
 for entry in m['packages'][app]['files']:
  path=prefix+entry['path']
  if hashlib.sha256(blob(path)).hexdigest()!=entry['sha256']:failures.append(path)
 if failures:raise SystemExit('FAIL: '+json.dumps(failures))
 results[app]={'matching_committed_runtime_files':len(m['packages'][app]['files']),'package_sha256':m['packages'][app]['sha256'],'repository_root':prefix or '.'}
print(json.dumps({'revision':revision,'runtime_manifest_match':'PASS','apps':results},indent=2))
