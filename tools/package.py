"""Package one application from this repository, never operator files or samples."""
from pathlib import Path
import argparse,hashlib,json,zipfile

ROOT=Path(__file__).resolve().parents[1]

def build(app,output):
    source=ROOT/app
    if app not in ('web-app','azure-functions'):raise ValueError('Unknown app')
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True)
    entries={}
    for p in sorted(source.rglob('*')):
        rel=p.relative_to(source)
        if not p.is_file() or any(x in ('__pycache__','.python_packages','.venv') for x in rel.parts):continue
        if p.name=='local.settings.json' or p.suffix in ('.pyc','.log') or p.name.startswith('.env'):continue
        entries[rel.as_posix()]=p.read_bytes()
    # Each app contains its complete import closure and the approved policy.
    entries['config/support-policy.json']=(ROOT/'config/support-policy.json').read_bytes()
    manifest={n:hashlib.sha256(v).hexdigest() for n,v in entries.items()}
    path=output/(app+'.zip')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for n,v in entries.items():
            info=zipfile.ZipInfo(n,(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,v)
    with zipfile.ZipFile(path) as z:
        if z.testzip():raise ValueError('ZIP integrity failure')
        if any(hashlib.sha256(z.read(n)).hexdigest()!=h for n,h in manifest.items()):raise ValueError('Manifest mismatch')
    result={'app':app,'kind':'source-only; Linux dependency build required','file_count':len(entries),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'files':manifest}
    (output/(app+'-manifest.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='files'}))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('app',choices=['web-app','azure-functions']);p.add_argument('--output',default='dist');a=p.parse_args();build(a.app,a.output)
